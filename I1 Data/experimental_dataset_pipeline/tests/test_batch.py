"""Batch tests use TESTONLY token strings and injected clients, with real HTTP disabled."""
import copy
import io
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import openai_batch as batch
from test_openai_drafting import fixture, wire


class Client:
    def __init__(self, metadata=None, output=b'', errors=b'', fail_create=False, batch_id='batch_TESTONLY'):
        self.calls = []
        self.metadata, self.output, self.errors = metadata, output, errors
        self.fail_create = fail_create
        self.batch_id = batch_id
        self.listing = {'data': [], 'has_more': False}

    def request(self, method, route, payload=None, body=None, **kwargs):
        self.calls.append((method, route, payload))
        if method == 'POST' and route == '/files': result = {'id': 'file-TESTONLY'}
        elif method == 'POST' and route == '/batches':
            if self.fail_create: raise batch.api.AmbiguousTransport('TESTONLY uncertain create')
            result = {'id': self.batch_id, 'status': 'validating'}
        elif route.startswith('/batches?'): result = self.listing
        elif route.startswith('/batches/'): result = self.metadata
        elif route == '/files/file-OUTPUT/content': return {'status': 200, 'body': self.output, 'headers': {}}
        elif route == '/files/file-ERROR/content': return {'status': 200, 'body': self.errors, 'headers': {}}
        else: raise AssertionError('Unexpected mocked operation')
        return {'status': 200, 'body': json.dumps(result).encode(), 'headers': {}}


class BatchTests(unittest.TestCase):
    def setUp(self):
        (ROOT / '.work').mkdir(exist_ok=True)
        self.temp = tempfile.TemporaryDirectory(dir=ROOT / '.work')
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        config, settings, _, request, items = fixture()
        config = json.loads(batch.CONFIG_PATH.read_text())
        codebook = batch.base.git_blob('origin/main', 'R2 Documents/Fallacy Codebook v1.md').decode()
        self.items = items
        for slot in request['slots']:
            slot.update(version='TESTONLY-v1', topic_id='TESTONLY_TOPIC', source_topic_id='TESTONLY_SOURCE',
                        pair_id='TESTONLY_PAIR_' + slot['side'], target_fallacy_type='FD')
        request = batch.base.request_record({k: v for k, v in request.items() if k != 'request_sha256'})
        run = self.root / 'run'
        run.mkdir()
        self.data = {'run': run, 'config': config, 'settings': settings, 'codebook': codebook,
                     'requests': [request], 'stage': 'cells', 'parents': {}, 'pilots': [],
                     'context': {'TESTONLY': True, 'config': config, 'model_approval_commit': 'TESTONLY'}, 'model_approval_path': 'TESTONLY', 'budget': batch.Decimal('10')}
        self.store = batch.Store(self.root / 'state.sqlite')
        self.addCleanup(self.store.close)
        guard = patch('urllib.request.urlopen', side_effect=AssertionError('No real API requests in Batch tests'))
        guard.start(); self.addCleanup(guard.stop)

    def add_second_cell(self):
        request = copy.deepcopy(self.data['requests'][0])
        request['request_id'] = 'TESTONLY_CELL_SECOND'
        for slot in request['slots']: slot['item_id'] += '_SECOND'
        request = batch.base.request_record({k: v for k, v in request.items() if k != 'request_sha256'})
        self.data['requests'].append(request)
        items = copy.deepcopy(self.items)
        for item in items:
            item['item_id'] += '_SECOND'
            item['opening'] = item['opening'].replace('TESTONLYopening', 'TESTONLYsecond')
        return items

    def prepare_submit(self):
        run_id, jobs = self.store.prepare(self.data)
        self.assertEqual(len(jobs), 1)
        batch.submit(self.store, jobs[0]['id'], self.data['budget'], Client())
        return run_id, jobs[0]['id']

    def results_client(self, job_id, items_by_request, reverse=False, error_for=None, remote_status='completed'):
        job = self.store.row('jobs', job_id)
        output, errors = [], []
        for attempt in self.store.rows('attempts', ' WHERE job_id=?', (job_id,)):
            if attempt['request_id'] == error_for:
                record = {'custom_id': attempt['custom_id'], 'response': None, 'error': {'code': 'batch_expired'}}
                errors.append(record)
            else:
                body = json.loads(wire(items_by_request[attempt['request_id']])['body'])
                record = {'custom_id': attempt['custom_id'], 'response': {'status_code': 200, 'request_id': 'req_TESTONLY', 'body': body}, 'error': None}
                output.append(record)
        if reverse: output.reverse()
        encode = lambda rows: b''.join(batch.base.canonical(r) + b'\n' for r in rows)
        metadata = {'id': job['data']['batch_id'], 'input_file_id': job['data']['file_id'], 'status': remote_status,
                    'output_file_id': 'file-OUTPUT' if output else None, 'error_file_id': 'file-ERROR' if errors else None}
        return Client(metadata, encode(output), encode(errors))

    def test_dry_run_keeps_model_medium_and_has_no_paid_or_generated_items(self):
        report = batch.dry_run()
        self.assertEqual(report['planned_requests'], 168)
        self.assertEqual(report['planned_jobs'], 21)
        self.assertEqual(report['planned_items'], 456)
        self.assertEqual(report['actually_generated_items'], 0)
        self.assertEqual(report['reasoning'], {'effort': 'medium'})
        self.assertEqual(report['configured_budget_usd'], '10.00')
        self.assertEqual(batch.Decimal(report['standard_usd_estimate']) / 2, batch.Decimal(report['batch_usd_estimate']))
        self.assertEqual(report['expected_cache_savings_usd'], '0')
        self.assertFalse(report['production_allowed'])

    def test_collection_rejects_excluded_text_and_preserves_usage_cost(self):
        text = ' '.join(self.items[0][k] for k in ('opening', 'reasoning_step', 'conclusion'))
        self.data['pilots'] = [{'source_kind': 'smoke', **batch.base.text_fingerprint(text)}]
        _, job_id = self.prepare_submit()
        request_id = self.data['requests'][0]['request_id']
        client = self.results_client(job_id, {request_id: self.items})
        batch.collect(self.store, job_id, self.data, client)
        attempt = self.store.rows('attempts', ' WHERE job_id=?', (job_id,))[0]
        self.assertNotEqual(attempt['state'], 'accepted')
        self.assertIn('smoke reuse', attempt['data']['reason'])
        self.assertGreater(batch.Decimal(attempt['accounted']), 0)
        folder = Path(self.store.row('jobs', job_id)['data']['folder'])
        self.assertFalse(list(folder.glob('*.accepted.json')))
        self.assertFalse(any(method == 'POST' for method, _, _ in client.calls))

    def test_profile_preserves_exact_rules_and_six_repairs_without_example_tables(self):
        profile = batch.PROFILE_PATH.read_text()
        book = self.data['codebook']
        self.assertEqual(profile, batch.api.prompt_profile.build_profile(book))
        for line in book.splitlines():
            if line.startswith('- **Test:**') or line.startswith('- **Template:**') or line.startswith('- **Valid twin'):
                self.assertIn(line, profile)
        for number in range(1, 13):
            self.assertTrue(any(line.startswith(str(number) + '. **') for line in profile.splitlines()))
        for example in ('HG-C1', 'SS-C1', 'FD-C1', 'AH-C1', 'AP-C1', 'AFA-C1'):
            self.assertNotIn(example, profile)
        self.assertLess(len(profile), len(book) / 2)

    def test_cache_prefix_and_schema_are_stable_while_item_ids_change(self):
        self.add_second_cell()
        first, second = [batch.batch_body(r, self.data['config'], self.data['codebook']) for r in self.data['requests']]
        self.assertEqual(first['input'][0], second['input'][0])
        self.assertEqual(first['text'], second['text'])
        self.assertNotEqual(first['input'][1], second['input'][1])
        self.assertEqual(first['reasoning'], {'effort': 'medium'})
        self.assertEqual(first['model'], 'gpt-6.2-sol')
        for field in ('temperature', 'top_p', 'seed', 'service_tier'): self.assertNotIn(field, first)

    def test_prepare_jsonl_and_custom_ids_are_stable_without_duplicate_jobs(self):
        run_id, jobs = self.store.prepare(self.data)
        _, again = self.store.prepare(self.data)
        self.assertEqual([j['id'] for j in jobs], [j['id'] for j in again])
        blob = (Path(jobs[0]['data']['folder']) / 'input.jsonl').read_bytes()
        line = json.loads(blob)
        self.assertEqual(line['url'], '/v1/responses')
        self.assertEqual(line['method'], 'POST')
        self.assertEqual(line['body']['model'], 'gpt-6.2-sol')
        self.assertEqual(len(self.store.rows('attempts')), 1)
        self.assertEqual(self.store.total(), 0)

    def test_new_unrelated_approval_ref_does_not_create_duplicate_generation(self):
        _, first = self.store.prepare(self.data)
        self.data['context']['model_approval_commit'] = 'TESTONLY_NEW_UNRELATED_COMMIT'
        _, second = self.store.prepare(self.data)
        self.assertEqual([j['id'] for j in first], [j['id'] for j in second])
        self.assertEqual(len(self.store.rows('attempts')), 1)

    def test_changed_authorization_cannot_repeat_identical_prepared_or_accepted_request(self):
        self.store.prepare(self.data)
        self.data['context']['TESTONLY_POLICY_REVISION'] = 'different approval context'
        with self.assertRaisesRegex(ValueError, 'instead of paying again'):
            self.store.prepare(self.data)
        self.assertEqual(len(self.store.rows('attempts')), 1)

    def test_budget_denial_precedes_all_network_calls(self):
        _, jobs = self.store.prepare(self.data)
        client = Client()
        with self.assertRaisesRegex(ValueError, 'cap'):
            batch.submit(self.store, jobs[0]['id'], batch.Decimal('0.000001'), client)
        self.assertEqual(client.calls, [])
        self.assertEqual(self.store.row('jobs', jobs[0]['id'])['state'], 'prepared')

    def test_project_ledger_and_inflight_holds_block_a_second_job(self):
        self.add_second_cell()
        with patch.object(batch, 'policy', return_value={**batch.policy(), 'requests_per_job': 1}):
            _, jobs = self.store.prepare(self.data)
        reserves = [sum(batch.Decimal(r['data']['cost_projection']['batch_reservation_usd']) for r in self.store.rows('attempts', ' WHERE job_id=?', (j['id'],))) for j in jobs]
        cap = reserves[0] + reserves[1] / 2
        batch.submit(self.store, jobs[0]['id'], cap, Client())
        other = batch.Store(self.root / 'state.sqlite')
        self.addCleanup(other.close)
        client = Client()
        with self.assertRaisesRegex(ValueError, 'cap'):
            batch.submit(other, jobs[1]['id'], cap, client)
        self.assertEqual(client.calls, [])
        self.assertGreater(self.store.total(), 0)

    def test_eighty_percent_warning_includes_reserved_exposure(self):
        _, jobs = self.store.prepare(self.data)
        reserve = batch.Decimal(self.store.rows('attempts')[0]['data']['cost_projection']['batch_reservation_usd'])
        cap = reserve * batch.Decimal('1.1')
        batch.submit(self.store, jobs[0]['id'], cap, Client())
        report = self.store.summary(cap)
        self.assertTrue(report['warning_80_percent'])
        self.assertIn('80%', report['warning_message'])

    def test_duplicate_submission_is_blocked_before_network(self):
        _, job_id = self.prepare_submit()
        client = Client()
        with self.assertRaisesRegex(ValueError, 'Duplicate'):
            batch.submit(self.store, job_id, self.data['budget'], client)
        self.assertEqual(client.calls, [])

    def test_out_of_order_collection_preserves_provenance_and_loader_compatibility(self):
        second = self.add_second_cell()
        run_id, job_id = self.prepare_submit()
        mapping = {self.data['requests'][0]['request_id']: self.items, self.data['requests'][1]['request_id']: second}
        client = self.results_client(job_id, mapping, reverse=True)
        report = batch.collect(self.store, job_id, self.data, client)
        self.assertEqual(report['overall']['accepted'], 2)
        self.assertEqual(batch.Decimal(report['overall']['usage_estimate_usd']), batch.Decimal('0.006910'))
        output = batch.export_stage(self.store, run_id, 'cells', 2)
        envelopes = batch.base.read_jsonl(output)
        all_items, labels = [], []
        for envelope in envelopes:
            provenance = envelope['api_provenance']
            self.assertEqual(provenance['requested_model_id'], provenance['returned_model_id'])
            self.assertEqual(provenance['batch_id'], 'batch_TESTONLY')
            self.assertEqual(provenance['human_annotation_status'], 'PENDING')
            self.assertFalse(provenance['frozen'])
            for slot in provenance['slot_metadata']:
                self.assertTrue(all(slot.get(k) for k in ('version', 'topic_id', 'source_topic_id', 'pair_id', 'side', 'validity')))
            for item in envelope['items']:
                all_items.append({'item_id': item['item_id'], 'text': ' '.join(item[k] for k in ('opening', 'reasoning_step', 'conclusion'))})
                labels.append({'item_id': item['item_id'], 'is_fallacy': 0, 'fallacy_type': '', 'source': 'TESTONLY'})
        batch.base.write_csv(self.root / 'items.csv', batch.base.ITEM_FIELDS, all_items)
        batch.base.write_csv(self.root / 'labels.csv', batch.base.LABEL_FIELDS, labels)
        batch.base.i2_compatibility(self.root / 'items.csv', self.root / 'labels.csv', batch.base.settings()[1], 8)

    def test_repeat_collection_and_export_do_not_double_charge_or_resubmit(self):
        run_id, job_id = self.prepare_submit()
        client = self.results_client(job_id, {self.data['requests'][0]['request_id']: self.items})
        batch.collect(self.store, job_id, self.data, client)
        first = self.store.total()
        batch.collect(self.store, job_id, self.data, client)
        self.assertEqual(self.store.total(), first)
        self.assertEqual(len([c for c in client.calls if c[1].endswith('/content')]), 1)
        _, jobs = self.store.prepare(self.data)
        self.assertEqual(jobs, [])
        batch.export_stage(self.store, run_id, 'cells', 1)

    def test_tampered_raw_results_cannot_enter_export(self):
        run_id, job_id = self.prepare_submit()
        batch.collect(self.store, job_id, self.data, self.results_client(job_id, {self.data['requests'][0]['request_id']: self.items}))
        job = self.store.row('jobs', job_id)
        (Path(job['data']['folder']) / 'file-OUTPUT.jsonl').write_text('tampered TESTONLY data')
        with self.assertRaisesRegex(ValueError, 'Raw result differs'):
            batch.export_stage(self.store, run_id, 'cells', 1)

    def test_expired_requests_retry_without_repeating_successful_cells(self):
        second = self.add_second_cell()
        _, job_id = self.prepare_submit()
        failed = self.data['requests'][1]['request_id']
        client = self.results_client(job_id, {self.data['requests'][0]['request_id']: self.items, failed: second}, error_for=failed, remote_status='expired')
        batch.collect(self.store, job_id, self.data, client)
        _, too_soon = self.store.prepare(self.data)
        self.assertEqual(too_soon, [])
        _, retry = self.store.prepare(self.data, now=datetime.now(timezone.utc) + timedelta(seconds=60))
        self.assertEqual(len(retry), 1)
        attempts = self.store.rows('attempts', ' WHERE job_id=?', (retry[0]['id'],))
        self.assertEqual([r['request_id'] for r in attempts], [failed])
        self.assertEqual(attempts[0]['data']['attempt'], 2)

    def test_missing_result_keeps_reservation_and_does_not_retry(self):
        _, job_id = self.prepare_submit()
        client = self.results_client(job_id, {self.data['requests'][0]['request_id']: self.items})
        client.output = b''
        batch.collect(self.store, job_id, self.data, client)
        self.assertEqual(self.store.rows('attempts')[0]['state'], 'unknown')
        self.assertGreater(self.store.total(), 0)
        self.assertEqual(self.store.prepare(self.data)[1], [])

    def test_malformed_counts_labels_sides_and_conclusions_never_become_accepted(self):
        _, job_id = self.prepare_submit()
        invalid = copy.deepcopy(self.items)
        invalid[0]['conclusion'] = 'TESTONLY wrong side.'
        client = self.results_client(job_id, {self.data['requests'][0]['request_id']: invalid})
        batch.collect(self.store, job_id, self.data, client)
        attempt = self.store.rows('attempts')[0]
        self.assertEqual(attempt['state'], 'retryable')
        self.assertNotIn('envelope', attempt['data'])
        self.assertGreater(self.store.total(), 0)

    def test_unknown_or_duplicate_custom_id_blocks_reconciliation(self):
        _, job_id = self.prepare_submit()
        client = self.results_client(job_id, {self.data['requests'][0]['request_id']: self.items})
        client.output += client.output
        with self.assertRaisesRegex(ValueError, 'duplicate Batch custom ID'):
            batch.collect(self.store, job_id, self.data, client)
        self.assertEqual(self.store.rows('attempts')[0]['state'], 'in_flight')

    def test_truncated_response_requires_review_not_automatic_regeneration(self):
        _, job_id = self.prepare_submit()
        client = self.results_client(job_id, {self.data['requests'][0]['request_id']: self.items})
        record = json.loads(client.output)
        record['response']['body']['incomplete_details'] = {'reason': 'max_output_tokens'}
        client.output = batch.base.canonical(record) + b'\n'
        batch.collect(self.store, job_id, self.data, client)
        self.assertEqual(self.store.rows('attempts')[0]['state'], 'review_required')

    def test_model_drift_keeps_reservation_and_requires_billing_reconciliation(self):
        _, job_id = self.prepare_submit()
        client = self.results_client(job_id, {self.data['requests'][0]['request_id']: self.items})
        record = json.loads(client.output)
        record['response']['body']['model'] = 'UNAPPROVED_MODEL'
        client.output = batch.base.canonical(record) + b'\n'
        before = self.store.total()
        batch.collect(self.store, job_id, self.data, client)
        attempt = self.store.rows('attempts')[0]
        self.assertEqual(attempt['state'], 'review_required')
        self.assertIsNone(attempt['data']['usage_cost_usd'])
        self.assertEqual(self.store.total(), before)

    def test_paraphrase_stage_reuses_project_costs_and_keeps_source_and_side(self):
        run_id, job_id = self.prepare_submit()
        batch.collect(self.store, job_id, self.data, self.results_client(job_id, {self.data['requests'][0]['request_id']: self.items}))
        parent = self.items[0]
        text = ' '.join(parent[k] for k in ('opening', 'reasoning_step', 'conclusion'))
        self.data['parents'] = {parent['item_id']: {'text': text}}
        source_slot = self.data['requests'][0]['slots'][0]
        slot = {**source_slot, 'item_id': 'TESTONLY_PARA', 'paraphrase_of': parent['item_id']}
        request = batch.base.request_record({'request_id': 'TESTONLY_PARA', 'stage': 'paraphrases',
            'slots': [slot], 'instruction': 'TESTONLY', 'source_argument': text})
        self.data.update(stage='paraphrases', requests=[request])
        again, jobs = self.store.prepare(self.data)
        self.assertEqual(run_id, again)
        batch.submit(self.store, jobs[0]['id'], self.data['budget'], Client(batch_id='batch_PARA'))
        item = {**parent, 'item_id': 'TESTONLY_PARA', 'opening': parent['opening'].replace('TESTONLYopening', 'TESTONLYpara')}
        client = self.results_client(jobs[0]['id'], {request['request_id']: [item]})
        report = batch.collect(self.store, jobs[0]['id'], self.data, client)
        self.assertEqual(report['overall']['accepted'], 2)
        self.assertEqual(report['by_stage']['paraphrases']['accepted'], 1)
        batch.export_stage(self.store, run_id, 'paraphrases', 1)

    def test_missing_exact_batch_approval_blocks_before_security_or_client(self):
        data = {**self.data, 'approval': {'generation_transport': 'standard'}}
        args = type('Args', (), {'stage': 'cells', 'model_approval_path': 'TESTONLY'})()
        with patch.object(batch.api, 'generation_context', return_value=data), patch.object(batch.security, 'require_clean_scan') as scan:
            with self.assertRaisesRegex(ValueError, 'not approved'):
                batch.approved(args)
            scan.assert_not_called()

    def test_uncertain_submit_blocks_duplicates_and_recovers_with_get_only(self):
        _, jobs = self.store.prepare(self.data)
        job_id = jobs[0]['id']
        client = Client(fail_create=True)
        with self.assertRaisesRegex(ValueError, 'uncertain'):
            batch.submit(self.store, job_id, self.data['budget'], client)
        self.assertEqual(self.store.row('jobs', job_id)['state'], 'submission_unknown')
        retry = Client()
        with self.assertRaisesRegex(ValueError, 'Duplicate'):
            batch.submit(self.store, job_id, self.data['budget'], retry)
        self.assertEqual(retry.calls, [])
        job = self.store.row('jobs', job_id)
        retry.listing = {'data': [{'id': 'batch_RECOVERED', 'input_file_id': 'file-TESTONLY', 'status': 'in_progress',
                         'metadata': {'i1_job_id': job_id, 'input_sha256': job['data']['input_sha256']}}], 'has_more': False}
        recovered = batch.recover(self.store, job_id, retry)
        self.assertEqual(recovered['batch_id'], 'batch_RECOVERED')
        self.assertTrue(all(method == 'GET' for method, _, _ in retry.calls))

    def test_absence_in_recovery_does_not_prove_safe_resubmission(self):
        _, jobs = self.store.prepare(self.data)
        job_id = jobs[0]['id']
        with self.assertRaises(ValueError): batch.submit(self.store, job_id, self.data['budget'], Client(fail_create=True))
        with self.assertRaisesRegex(ValueError, 'manual billing reconciliation'):
            batch.recover(self.store, job_id, Client())
        self.assertGreater(self.store.total(), 0)

    def test_submit_cli_without_opt_in_never_constructs_client(self):
        with patch.object(sys, 'argv', ['openai_batch.py', 'submit', '--job-id', 'TESTONLY']), patch.object(batch.api, 'OpenAIHTTPTransport') as transport:
            with self.assertRaisesRegex(SystemExit, 'No API requests allowed'):
                batch.main()
            transport.assert_not_called()

    def test_lower_reasoning_and_model_switch_are_not_optimization_defaults(self):
        for update in ({'reasoning': {'effort': 'low'}}, {'model_id': 'gpt-6.2-astra'}):
            with self.subTest(update=update), self.assertRaisesRegex(ValueError, 'Model/reasoning changes'):
                batch.batch_body(self.data['requests'][0], {**self.data['config'], **update}, self.data['codebook'])


class SecurityTests(unittest.TestCase):
    def test_nested_json_headers_and_model_text_are_redacted(self):
        key = 'sk-' + 'A' * 40  # Construct a mock signature at runtime; never a real credential.
        original = {'headers': {'Authorization': 'Bearer ' + key}, 'password': 'short',
                    'output': [{'text': json.dumps({'api_key': key, 'note': key})}]}
        safe = batch.security.sanitize_blob(json.dumps(original, indent=2).encode(), (key,))
        self.assertNotIn(key.encode(), safe)
        self.assertNotIn(b'short', safe)
        self.assertIn(batch.security.REDACTED.encode(), safe)

    def test_clean_raw_json_is_byte_preserved(self):
        blob = b'{ "output": [{"text": "{\\"items\\": []}"}], "id": "TESTONLY" }'
        self.assertEqual(batch.security.sanitize_blob(blob), blob)

    def test_scanner_reports_location_and_category_without_the_secret(self):
        key = 'sk-' + 'B' * 40
        findings = batch.security.findings(('OPENAI_API_KEY="' + key + '"').encode(), 'TESTONLY.py')
        self.assertTrue(findings)
        self.assertNotIn(key, json.dumps(findings))

    def test_staged_scanning_blocks_mock_secret_without_real_staging(self):
        key = 'sk-' + 'C' * 40
        def git(repo, *args, **kwargs):
            return b'bad.txt\0' if args[0] == 'diff' else key.encode()
        with patch.object(batch.security, 'git', side_effect=git):
            report = batch.security.scan(staged=True)
        self.assertEqual(report['status'], 'BLOCKED')
        self.assertNotIn(key, json.dumps(report))

    def test_history_finding_requires_rotation_and_never_prints_key(self):
        key = 'sk-' + 'E' * 40
        oid = 'a' * 40
        data = key.encode()
        class Process:
            def __init__(self):
                self.stdin = io.BytesIO()
                self.stdout = io.BytesIO((oid + ' blob ' + str(len(data)) + '\n').encode() + data + b'\n')
                self.returncode = 0
            def wait(self): return 0
        with patch.object(batch.security, 'git', return_value=(oid + ' TESTONLY.txt\n').encode()), \
             patch.object(batch.security.subprocess, 'Popen', return_value=Process()):
            report = batch.security.scan(history=True)
        self.assertEqual(report['status'], 'BLOCKED')
        self.assertTrue(report['history_rotation_required'])
        self.assertNotIn(key, json.dumps(report))

    def test_gitignore_blocks_credentials_and_allows_placeholder_example(self):
        paths = ['.env', '.env.production', 'api_key.env', 'credentials.json', 'project_LOCAL.json', 'private.key',
                 'I1 Data/experimental_dataset_pipeline/.env', 'I1 Data/experimental_dataset_pipeline/.env.example']
        result = subprocess.run(['git', 'check-ignore', '--no-index', '--stdin', '-z'], cwd=batch.base.REPO,
                                input=('\0'.join(paths) + '\0').encode(), capture_output=True, check=True)
        ignored = set(result.stdout.decode().split('\0'))
        self.assertTrue(set(paths[:-1]) <= ignored)
        self.assertNotIn(paths[-1], ignored)

    def test_config_and_prompt_secret_is_blocked_before_any_api_call(self):
        key = 'sk-' + 'D' * 40
        config = json.loads(batch.CONFIG_PATH.read_text())
        config['note'] = key
        with self.assertRaisesRegex(ValueError, 'Credential-like'):
            batch.api.validate_config(config, {})


if __name__ == '__main__': unittest.main()
