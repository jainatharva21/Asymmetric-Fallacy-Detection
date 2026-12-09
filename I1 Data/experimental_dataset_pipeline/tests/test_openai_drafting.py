"""Unpaid tests: injected HTTP responses contain TESTONLY tokens, never drafted study arguments."""
import copy
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch
import urllib.error

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import openai_drafting as api


class FakeTransport:
    def __init__(self, responses):
        self.responses = list(responses)
        self.calls = []

    def send(self, payload, client_request_id):
        self.calls.append((copy.deepcopy(payload), client_request_id))
        if not self.responses:
            raise AssertionError('Unexpected extra API submission')
        response = self.responses.pop(0)
        if isinstance(response, Exception):
            raise response
        return response


def fixture():
    """One fictional four-slot cell. Text consists of numbered TESTONLY tokens."""
    config = json.loads(api.PROPOSAL_PATH.read_text())
    settings = api.base.settings()[0]
    codebook = 'TESTONLY codebook fixture, not an actual approval.'
    slots, items = [], []
    for index, (side, validity) in enumerate((('FOR', 'F'), ('AGAINST', 'F'), ('FOR', 'V'), ('AGAINST', 'V'))):
        item_id = 'TESTONLY_' + str(index)
        conclusion = 'TESTONLY ' + side + ' conclusion.'
        slot = {'item_id': item_id, 'cell_id': 'TESTONLY_CELL', 'side': side, 'validity': validity,
                'expected_conclusion': conclusion, 'paraphrase_of': ''}
        slots.append(slot)
        items.append({'item_id': item_id, 'opening': ' '.join('TESTONLYopening' + side + str(i) for i in range(20)) + '.',
                      'reasoning_step': ' '.join('TESTONLYreason' + side + validity + str(i) for i in range(25)) + '.',
                      'conclusion': conclusion, 'factual_premises': [],
                      'no_factual_premises_reason': 'TESTONLY tokens; not a real argument or factual assertion.'})
    request = api.base.request_record({'request_id': 'TESTONLY_CELL', 'stage': 'cells',
              'instruction': 'TESTONLY cell instruction\n\n' + codebook, 'slots': slots})
    return config, settings, codebook, request, items


def wire(items, status=200, **changes):
    body = {'id': 'resp_TESTONLY', 'model': 'gpt-6.2-sol', 'created_at': 1796688000,
            'status': 'completed', 'service_tier': 'default', 'error': None, 'incomplete_details': None,
            'output': [{'type': 'message', 'role': 'assistant', 'content': [{'type': 'output_text', 'text': json.dumps({'items': items})}]}],
            'usage': {'input_tokens': 1000, 'output_tokens': 500,
                      'input_tokens_details': {'cached_tokens': 100, 'cache_write_tokens': 200,
                                              'cache_write_tokens_details': {'ttl_30m_tokens': 200, 'ttl_12h_tokens': 0}},
                      'output_tokens_details': {'reasoning_tokens': 200}}}
    body.update(changes)
    return {'status': status, 'body': json.dumps(body).encode(), 'headers': {'x-request-id': 'req_TESTONLY', 'retry-after': '0'}}


class OpenAIDraftingTests(unittest.TestCase):
    def setUp(self):
        (ROOT / '.work').mkdir(exist_ok=True)
        self.temp = tempfile.TemporaryDirectory(dir=ROOT / '.work')
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        credential_file = patch.object(api.credentials, 'KEY_FILE', self.root / 'api_key.env')
        credential_file.start()
        self.addCleanup(credential_file.stop)
        self.config, self.settings, self.codebook, self.request, self.items = fixture()
        # Any accidental real HTTP request fails the test before reaching the network.
        self.http_guard = patch('urllib.request.urlopen', side_effect=AssertionError('Paid/network call forbidden in mocked tests'))
        self.http_guard.start()
        self.addCleanup(self.http_guard.stop)

    def run_batch(self, transport, requests=None, parents=None, budget='20', sleep=None):
        return api.run_batch(requests or [self.request], self.config, self.codebook, self.settings, [], parents or {},
                             self.root / 'api', {'TESTONLY': True, 'config': self.config}, api.Decimal(budget), transport,
                             sleep=sleep or (lambda seconds: None))

    def test_proposal_is_supported_and_outside_evaluated_models(self):
        evaluated = api.base.models(api.base.git_blob('origin/main', 'configs/models.yaml'))
        api.validate_config(self.config, evaluated)
        self.assertEqual(len(evaluated), 10)
        self.assertNotIn(self.config['model_id'], evaluated)
        self.assertIsNone(self.config['temperature'])

    def test_rejects_sampling_parameters_none_reasoning_and_invented_snapshot(self):
        for update in ({'temperature': .7}, {'top_p': 1}, {'reasoning': {'effort': 'none'}},
                       {'revision': 'gpt-6.2-sol-2026-12-07'}, {'api_key': 'TESTONLY'},
                       {'service_tier': 'priority'}, {'store': True}, {'seed_supported': True, 'seed': 42}):
            with self.subTest(update=update), self.assertRaises(ValueError):
                api.validate_config({**self.config, **update}, {})

    def test_evaluation_overlap_blocks(self):
        with self.assertRaisesRegex(ValueError, 'evaluated model'):
            api.validate_config(self.config, {self.config['model_id']: 'TESTONLY-revision'})

    def test_payload_has_complete_codebook_once_and_supported_parameters_only(self):
        payload = api.build_payload(self.request, self.config, self.codebook)
        serialized = api.base.canonical(payload).decode()
        self.assertEqual(serialized.count(self.codebook), 1)
        self.assertEqual(payload['input'][0]['role'], 'developer')
        self.assertEqual(payload['reasoning'], {'effort': 'medium'})
        self.assertTrue(payload['text']['format']['strict'])
        for key in ('temperature', 'top_p', 'seed', 'previous_response_id', 'conversation', 'tools'):
            self.assertNotIn(key, payload)
        self.assertFalse(payload['store'])

    def test_pending_approval_blocks(self):
        pending = (ROOT / 'inputs/drafting_model_APPROVAL_TEMPLATE.json').read_bytes()
        with self.assertRaisesRegex(ValueError, 'not been explicitly approved'):
            api.model_approval_gate('TESTONLY', 'approval.json', self.config, lambda ref, path: pending)

    def approval(self):
        decision = b'TESTONLY decision fixture; not a real approval.'
        value = json.loads((ROOT / 'inputs/drafting_model_APPROVAL_TEMPLATE.json').read_text())
        value.update(status='APPROVED', paid_generation_authorized=True, approved_by=['TESTONLY reviewer'],
                     prompt_version=self.config['prompt_version'],
                     api_account_access_confirmed=True, api_access_confirmed_by='TESTONLY reviewer', api_access_confirmed_at='TESTONLY date',
                     approved_at='TESTONLY date', undated_snapshot_limit_accepted=True, max_budget_usd='20',
                     drafting_config_sha256=api.base.digest(api.base.canonical(self.config)),
                     adapter_sha256=api.base.digest(Path(api.__file__).read_bytes()),
                     catalog_sha256=api.base.digest(api.CATALOG_PATH.read_bytes()),
                     exclusion_catalog_sha256=api.base.exclusion_catalog(api.base.settings()[1])['sha256'],
                     decision_record_path='decision.md', decision_record_sha256=api.base.digest(decision))
        return value, decision

    def test_model_approval_is_hash_bound_and_named(self):
        value, decision = self.approval()
        def reader(ref, path):
            return decision if path == 'decision.md' else json.dumps(value).encode()
        api.model_approval_gate('TESTONLY', 'approval.json', self.config, reader)
        for key, changed in [('approved_by', []), ('drafting_config_sha256', '0' * 64),
                             ('adapter_sha256', '0' * 64), ('exclusion_catalog_sha256', '0' * 64),
                             ('undated_snapshot_limit_accepted', False)]:
            original = value[key]
            value[key] = changed
            with self.subTest(key=key), self.assertRaises(ValueError):
                api.model_approval_gate('TESTONLY', 'approval.json', self.config, reader)
            value[key] = original

    def test_generate_without_opt_in_does_not_construct_client(self):
        with patch.object(api, 'OpenAIHTTPTransport') as transport:
            with self.assertRaisesRegex(ValueError, 'No paid call authorized'):
                api.generate(SimpleNamespace(execute_paid_generation=False))
            transport.assert_not_called()

    def test_missing_topic_approval_blocks_before_key_lookup_or_output(self):
        manifest = {'drafting_config': self.config, 'evaluated_models': {}, 'approval_path': 'MISSING', 'topic_sha256': 'TESTONLY'}
        with patch.object(api.base, 'load_run', return_value=(self.root, [], manifest, self.settings, {})), \
             patch.object(api.base, 'approval_gate', side_effect=ValueError('Missing committed topic approval')), \
             patch.object(api, 'OpenAIHTTPTransport') as transport:
            with self.assertRaisesRegex(ValueError, 'Missing committed topic approval'):
                api.generate(SimpleNamespace(execute_paid_generation=True, run=self.root, approval_ref='origin/main'))
            transport.assert_not_called()
            self.assertFalse((self.root / 'api').exists())

    def test_missing_model_approval_blocks_before_key_lookup(self):
        manifest = {'drafting_config': self.config, 'evaluated_models': {}, 'approval_path': 'TESTONLY', 'topic_sha256': 'TESTONLY'}
        evidence = {'topic_sha256': 'TESTONLY', 'evaluated_models': {}}
        with patch.object(api.base, 'load_run', return_value=(self.root, [], manifest, self.settings, {})), \
             patch.object(api.base, 'approval_gate', return_value=([], evidence)), \
             patch.object(api, 'model_approval_gate', side_effect=ValueError('Model not approved')), \
             patch.object(api, 'OpenAIHTTPTransport') as transport:
            with self.assertRaisesRegex(ValueError, 'Model not approved'):
                api.generate(SimpleNamespace(execute_paid_generation=True, run=self.root, approval_ref='origin/main', model_approval_path='TESTONLY'))
            transport.assert_not_called()

    def test_generation_context_records_actual_prompt_and_exclusion_versions(self):
        config = json.loads((ROOT / 'inputs/openai_batch_drafting_PROPOSED.json').read_text())
        registry = api.base.settings()[1]
        catalog = api.base.exclusion_catalog(registry)
        manifest = {'drafting_config': config, 'evaluated_models': {}, 'approval_path': 'TESTONLY',
                    'topic_sha256': 'TESTONLY', 'plan_sha256': 'TESTONLY', 'pipeline_sha256': 'TESTONLY',
                    'exclusion_catalog_sha256': catalog['sha256']}
        evidence = {'topic_sha256': 'TESTONLY', 'evaluated_models': {}, 'codebook': 'TESTONLY codebook'}
        requests = [{'stage': 'cells', 'request_id': 'TESTONLY_' + str(i)} for i in range(96)]
        args = SimpleNamespace(run=self.root, stage='cells', approval_ref='origin/main',
                               model_approval_path='TESTONLY', max_cost_usd='10')
        with patch.object(api.base, 'load_run', return_value=(self.root, [], manifest, self.settings, registry)), \
             patch.object(api.base, 'approval_gate', return_value=([], evidence)), \
             patch.object(api, 'model_approval_gate', return_value=({'max_budget_usd': '10'}, 'TESTONLY')), \
             patch.object(api.base, 'read_jsonl', return_value=requests):
            data = api.generation_context(args)
        self.assertEqual(data['context']['prompt_version'], 'i1-openai-drafting-v2')
        self.assertEqual(data['context']['exclusion_catalog_sha256'], catalog['sha256'])
        self.assertEqual(len(data['pilots']), 36)

    def test_success_preserves_raw_response_provenance_and_cost(self):
        reply = wire(self.items)
        output, summary = self.run_batch(FakeTransport([reply]))
        envelope = json.loads(output.read_text())
        provenance = envelope['api_provenance']
        raw = self.root / 'api' / provenance['raw_response_path']
        self.assertEqual(raw.read_bytes(), reply['body'])
        self.assertEqual(provenance['raw_sha256'], api.base.digest(reply['body']))
        self.assertEqual(provenance['prompt_version'], api.PROMPT_VERSION)
        self.assertTrue(provenance['started_at_utc'] and provenance['finished_at_utc'])
        self.assertEqual(provenance['returned_model'], self.config['model_id'])
        self.assertEqual(envelope['request_sha256'], self.request['request_sha256'])
        self.assertEqual(api.Decimal(summary['usage_based_cost_usd']), api.Decimal('0.00691'))
        self.assertFalse(summary['human_validated'])
        self.assertFalse(summary['frozen'])

    def test_resume_makes_no_duplicate_submission(self):
        first, _ = self.run_batch(FakeTransport([wire(self.items)]))
        original = first.read_bytes()
        transport = FakeTransport([])
        second, summary = self.run_batch(transport)
        self.assertEqual(second.read_bytes(), original)
        self.assertEqual(transport.calls, [])
        self.assertEqual(summary['attempts'], 1)

    def test_retryable_http_is_logged_and_charged_conservatively(self):
        fail = {'status': 429, 'body': b'{"error":{"code":"rate_limit_exceeded"}}', 'headers': {'retry-after': '0'}}
        transport = FakeTransport([fail, wire(self.items)])
        _, summary = self.run_batch(transport)
        self.assertEqual(len(transport.calls), 2)
        self.assertEqual(summary['attempts_without_usage'], 1)
        self.assertGreater(api.Decimal(summary['accounted_cost_usd']), api.Decimal(summary['usage_based_cost_usd']))

    def test_quota_failure_does_not_retry(self):
        fail = {'status': 429, 'body': b'{"error":{"code":"credit_balance_exhausted"}}', 'headers': {}}
        transport = FakeTransport([fail])
        with self.assertRaisesRegex(ValueError, 'HTTP_429'):
            self.run_batch(transport)
        self.assertEqual(len(transport.calls), 1)

    def test_invalid_output_is_retried_without_changing_intended_labels(self):
        bad = copy.deepcopy(self.items)
        bad[0]['conclusion'] = 'Incorrect TESTONLY conclusion.'
        transport = FakeTransport([wire(bad), wire(self.items)])
        output, summary = self.run_batch(transport)
        self.assertEqual(json.loads(output.read_text())['items'], self.items)
        self.assertEqual(summary['attempts'], 2)
        self.assertEqual(api.Decimal(summary['usage_based_cost_usd']), api.Decimal('0.01382'))
        self.assertEqual(transport.calls[0][0], transport.calls[1][0])

    def test_refusal_is_logged_and_not_retried(self):
        refusal = [{'type': 'message', 'role': 'assistant', 'content': [{'type': 'refusal', 'refusal': 'TESTONLY refusal'}]}]
        transport = FakeTransport([wire(self.items, output=refusal)])
        with self.assertRaisesRegex(ValueError, 'refusal'):
            self.run_batch(transport)
        self.assertEqual(len(transport.calls), 1)

    def test_truncation_stops(self):
        transport = FakeTransport([wire(self.items, incomplete_details={'reason': 'max_output_tokens'})])
        with self.assertRaisesRegex(ValueError, 'incomplete'):
            self.run_batch(transport)

    def test_model_drift_stops(self):
        transport = FakeTransport([wire(self.items, model='UNAPPROVED_MODEL')])
        with self.assertRaisesRegex(ValueError, 'unapproved model'):
            self.run_batch(transport)
        self.assertEqual(len(transport.calls), 1)

    def test_missing_usage_never_looks_like_a_free_call(self):
        transport = FakeTransport([wire(self.items, usage=None)])
        with self.assertRaisesRegex(ValueError, 'Missing token usage'):
            self.run_batch(transport)
        summary = json.loads((self.root / 'api/cost_summary.json').read_text())
        self.assertEqual(summary['attempts_without_usage'], 1)
        self.assertGreater(api.Decimal(summary['accounted_cost_usd']), 0)

    def test_budget_blocks_before_transport(self):
        transport = FakeTransport([])
        with self.assertRaisesRegex(ValueError, 'Spend cap'):
            self.run_batch(transport, budget='0.000001')
        self.assertEqual(transport.calls, [])

    def test_unknown_network_outcome_blocks_resume(self):
        with self.assertRaises(api.AmbiguousTransport):
            self.run_batch(FakeTransport([api.AmbiguousTransport('TESTONLY uncertain transport')]))
        transport = FakeTransport([])
        with self.assertRaisesRegex(ValueError, 'Unresolved in-flight'):
            self.run_batch(transport)
        self.assertEqual(transport.calls, [])

    def test_raw_response_tampering_blocks_resume(self):
        output, _ = self.run_batch(FakeTransport([wire(self.items)]))
        envelope = json.loads(output.read_text())
        raw = self.root / 'api' / envelope['api_provenance']['raw_response_path']
        raw.write_text('{}')
        with self.assertRaisesRegex(ValueError, 'Raw response was modified'):
            self.run_batch(FakeTransport([]))

    def test_duplicate_missing_ids_length_and_premise_markers_rejected(self):
        for change in ('duplicate_id', 'missing_item', 'short', 'bookend', 'premise'):
            items = copy.deepcopy(self.items)
            if change == 'duplicate_id': items[-1]['item_id'] = items[0]['item_id']
            elif change == 'missing_item': items.pop()
            elif change == 'short': items[0]['reasoning_step'] = 'Short.'
            elif change == 'bookend': items[0]['opening'] = items[0]['opening'].replace('openingFOR', 'differentFOR')
            else: items[0]['factual_premises'] = ['Not an actual text span.']
            with self.subTest(change=change), self.assertRaises(ValueError):
                api.validate_items(self.request, items, self.settings, [], set(), {})

    def test_duplicates_against_prior_drafts_and_pilot_are_rejected(self):
        text = ' '.join(self.items[0][k] for k in ('opening', 'reasoning_step', 'conclusion'))
        with self.assertRaisesRegex(ValueError, 'Duplicate'):
            api.validate_items(self.request, self.items, self.settings, [], {api.base.norm(text)}, {})
        with self.assertRaisesRegex(ValueError, 'Pilot reuse'):
            api.validate_items(self.request, self.items, self.settings, [api.base.norm(text)], set(), {})

    def test_usage_cache_buckets_and_reasoning_are_not_double_counted(self):
        profile = api.catalog()['models'][self.config['model_id']]
        usage = json.loads(wire(self.items)['body'])['usage']
        cost, kind = api.usage_cost(usage, profile)
        self.assertEqual(cost, api.Decimal('0.00691'))
        usage['output_tokens_details']['reasoning_tokens'] = 499
        self.assertEqual(api.usage_cost(usage, profile)[0], cost)
        usage['input_tokens_details']['cache_write_tokens_details'] = {'ttl_30m_tokens': 0, 'ttl_12h_tokens': 200}
        self.assertEqual(api.usage_cost(usage, profile)[0], api.Decimal('0.00741'))

    def test_retry_after_is_honored_and_long_wait_is_blocked(self):
        self.assertEqual(api.retry_delay({'retry-after': '7'}, 1), 7)
        with self.assertRaisesRegex(ValueError, 'later manual resume'):
            api.retry_delay({'retry-after': '90'}, 1)

    def test_long_retry_after_cannot_be_bypassed_by_resume(self):
        failure = {'status': 503, 'body': b'{"error":{"code":"TESTONLY_unavailable"}}', 'headers': {'retry-after': '90'}}
        first = FakeTransport([failure])
        with self.assertRaisesRegex(ValueError, 'later manual resume'):
            self.run_batch(first)
        second = FakeTransport([])
        with self.assertRaisesRegex(ValueError, 'later manual resume'):
            self.run_batch(second)
        self.assertEqual(len(first.calls), 1)
        self.assertEqual(second.calls, [])

    def test_attempt_cap_prevents_unbounded_regeneration(self):
        invalid = copy.deepcopy(self.items)
        invalid[0]['reasoning_step'] = 'Short.'
        transport = FakeTransport([wire(invalid), wire(invalid), wire(invalid)])
        with self.assertRaisesRegex(ValueError, 'Drafting stopped'):
            self.run_batch(transport)
        self.assertEqual(len(transport.calls), 3)
        with self.assertRaisesRegex(ValueError, 'exhausted'):
            self.run_batch(FakeTransport([]))

    def test_paraphrases_share_cost_ledger_and_preserve_parent_lineage(self):
        self.run_batch(FakeTransport([wire(self.items)]))
        parents = {r['item_id']: {**r, 'text': ' '.join(r[k] for k in ('opening', 'reasoning_step', 'conclusion'))} for r in self.items}
        slot = {**self.request['slots'][0], 'item_id': 'TESTONLY_PARA', 'paraphrase_of': self.items[0]['item_id']}
        item = {**self.items[0], 'item_id': slot['item_id'],
                'opening': self.items[0]['opening'].replace('TESTONLYopening', 'TESTONLYparaphrase')}
        request = api.base.request_record({'request_id': slot['item_id'], 'stage': 'paraphrases', 'slots': [slot],
                   'instruction': 'TESTONLY paraphrase instruction.', 'source_argument': parents[self.items[0]['item_id']]['text']})
        profile = api.catalog()['models'][self.config['model_id']]
        reserve = api.attempt_reservation(api.build_payload(request, self.config, self.codebook), profile)
        too_low_for_both_stages = reserve + api.Decimal('0.003')
        denied = FakeTransport([])
        with self.assertRaisesRegex(ValueError, 'Spend cap'):
            self.run_batch(denied, requests=[request], parents=parents, budget=str(too_low_for_both_stages))
        self.assertEqual(denied.calls, [])
        output, summary = self.run_batch(FakeTransport([wire([item])]), requests=[request], parents=parents)
        self.assertEqual(json.loads(output.read_text())['items'], [item])
        self.assertEqual(summary['accepted_requests'], 2)
        self.assertEqual(api.Decimal(summary['usage_based_cost_usd']), api.Decimal('0.01382'))
        request['source_argument'] = 'Incorrect TESTONLY source.'
        with self.assertRaisesRegex(ValueError, 'differs from validated parent'):
            api.validate_items(request, [item], self.settings, [], set(), parents)

    def test_missing_environment_and_missing_local_file_blocks(self):
        with patch.dict(api.os.environ, {'OPENAI_API_KEY': ''}):
            with self.assertRaisesRegex(ValueError, 'environment'):
                api.OpenAIHTTPTransport(1)

    def credential_file(self, text):
        path = self.root / 'api_key.env'
        path.write_text(text)
        path.chmod(0o600)
        return path

    def test_environment_credential_takes_precedence_without_reading_file(self):
        self.credential_file('OPENAI_API_KEY=TESTONLY_FILE_VALUE\n')
        with patch.dict(api.os.environ, {'OPENAI_API_KEY': 'TESTONLY_ENV_VALUE'}), \
             patch.object(api.credentials, '_read_dotenv') as read:
            self.assertEqual(api.OpenAIHTTPTransport(1).key, 'TESTONLY_ENV_VALUE')
            read.assert_not_called()

    def test_dotenv_fallback_loads_quoted_key_without_logging(self):
        self.credential_file('OPENAI_API_KEY="TESTONLY_FILE_VALUE" # local mock\n')
        stdout, stderr = io.StringIO(), io.StringIO()
        from contextlib import redirect_stdout, redirect_stderr
        with patch.dict(api.os.environ, {'OPENAI_API_KEY': ''}), redirect_stdout(stdout), redirect_stderr(stderr):
            client = api.OpenAIHTTPTransport(1)
            self.assertEqual(client.key, 'TESTONLY_FILE_VALUE')
            self.assertEqual(api.os.environ['OPENAI_API_KEY'], 'TESTONLY_FILE_VALUE')
        self.assertEqual(stdout.getvalue(), '')
        self.assertEqual(stderr.getvalue(), '')

    def test_dotenv_loads_only_key_without_interpolation_or_setting_changes(self):
        self.credential_file('OPENAI_API_KEY="TESTONLY_${DOTENV_OTHER}"\nBUDGET_USD=99999\n')
        with patch.dict(api.os.environ, {'OPENAI_API_KEY': '', 'DOTENV_OTHER': 'TESTONLY_EXPANDED', 'BUDGET_USD': '10'}):
            self.assertEqual(api.OpenAIHTTPTransport(1).key, 'TESTONLY_${DOTENV_OTHER}')
            self.assertEqual(api.os.environ['BUDGET_USD'], '10')

    def test_dotenv_missing_key_fails_without_exposing_other_values(self):
        self.credential_file('OTHER=TESTONLY_PRIVATE_VALUE\n')
        with patch.dict(api.os.environ, {'OPENAI_API_KEY': ''}):
            with self.assertRaisesRegex(ValueError, 'missing') as raised:
                api.OpenAIHTTPTransport(1)
        self.assertNotIn('TESTONLY_PRIVATE_VALUE', str(raised.exception))

    def test_dotenv_rejects_group_or_world_readable_file(self):
        path = self.credential_file('OPENAI_API_KEY=TESTONLY_FILE_VALUE\n')
        path.chmod(0o644)
        with patch.dict(api.os.environ, {'OPENAI_API_KEY': ''}):
            with self.assertRaisesRegex(ValueError, 'owner-only'):
                api.OpenAIHTTPTransport(1)

    def test_dotenv_rejects_symlink(self):
        target = self.root / 'mock_secret.env'
        target.write_text('OPENAI_API_KEY=TESTONLY_FILE_VALUE\n')
        (self.root / 'api_key.env').symlink_to(target)
        with patch.dict(api.os.environ, {'OPENAI_API_KEY': ''}):
            with self.assertRaisesRegex(ValueError, 'environment'):
                api.OpenAIHTTPTransport(1)

    def test_dotenv_parser_error_is_suppressed(self):
        self.credential_file('OPENAI_API_KEY=TESTONLY_FILE_VALUE\n')
        with patch.dict(api.os.environ, {'OPENAI_API_KEY': ''}), \
             patch('dotenv.dotenv_values', side_effect=RuntimeError('TESTONLY_PRIVATE_ERROR_VALUE')):
            with self.assertRaisesRegex(ValueError, 'contents suppressed') as raised:
                api.OpenAIHTTPTransport(1)
        self.assertNotIn('TESTONLY_PRIVATE_ERROR_VALUE', str(raised.exception))

    def test_run_lock_prevents_parallel_duplicate_calls(self):
        with api.run_lock(self.root):
            with self.assertRaises(FileExistsError):
                with api.run_lock(self.root):
                    self.fail('Second generation process acquired the run lock')
        self.assertFalse((self.root / '.openai_generation.lock').exists())

    def test_transport_redacts_key_echo_and_never_logs_authorization(self):
        fake_key = 'TESTONLY-NOT-A-REAL-KEY'
        error = urllib.error.HTTPError(api.ENDPOINT, 401, 'Unauthorized',
                    {'x-request-id': 'TESTONLY-id', 'authorization': 'Bearer ' + fake_key}, io.BytesIO(('Incorrect key: ' + fake_key).encode()))
        with patch.dict(api.os.environ, {'OPENAI_API_KEY': fake_key}), patch('urllib.request.urlopen', side_effect=error):
            transport = api.OpenAIHTTPTransport(1)
            result = transport.send({'model': 'TESTONLY'}, 'TESTONLY')
        self.assertNotIn(fake_key.encode(), result['body'])
        self.assertTrue(result['credential_redacted'])
        self.assertNotIn('authorization', result['headers'])

    def test_response_read_timeout_retains_unknown_cost_and_blocks_resume(self):
        class InterruptedResponse:
            def __enter__(self): return self
            def __exit__(self, *args): return False
            def read(self): raise TimeoutError('TESTONLY interrupted body')
        with patch.dict(api.os.environ, {'OPENAI_API_KEY': 'TESTONLY-NOT-A-REAL-KEY'}), \
             patch('urllib.request.urlopen', return_value=InterruptedResponse()):
            transport = api.OpenAIHTTPTransport(1)
            with self.assertRaisesRegex(api.AmbiguousTransport, 'billing outcome is uncertain'):
                self.run_batch(transport)
        summary = json.loads((self.root / 'api/cost_summary.json').read_text())
        self.assertEqual(summary['attempts_without_usage'], 1)
        self.assertGreater(api.Decimal(summary['accounted_cost_usd']), 0)
        with self.assertRaisesRegex(ValueError, 'Unresolved in-flight'):
            self.run_batch(FakeTransport([]))

    def test_offline_estimate_has_168_requests_and_no_paid_calls(self):
        result = api.estimate(self.config)
        self.assertEqual(result['items'], 456)
        self.assertEqual(result['requests'], {'cells': 96, 'paraphrases': 72, 'total': 168})
        self.assertEqual(result['actual_paid_calls'], 0)
        self.assertFalse(result['approved_for_generation'])
        self.assertGreater(api.Decimal(result['estimated_uncached_usd']), 0)


if __name__ == '__main__':
    unittest.main()
