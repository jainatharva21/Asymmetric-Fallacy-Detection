"""Infrastructure tests use synthetic metadata and token strings, never production arguments."""
import copy
import csv
import importlib.util
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('pipeline', ROOT / 'scripts/pipeline.py')
p = importlib.util.module_from_spec(spec)
spec.loader.exec_module(p)


def csv_blob(rows):
    stream = io.StringIO(newline='')
    writer = csv.DictWriter(stream, list(rows[0]), lineterminator='\n')
    writer.writeheader()
    writer.writerows(rows)
    return stream.getvalue().encode()


def fixture():
    """Fictional TESTONLY topics/grid, held in memory. Not an approved topic selection."""
    config, registry = p.settings()
    topics, candidates, sign = [], [], []
    for index in range(25):
        cid = 'TESTONLY_' + str(index).zfill(2)
        kind = 'contested' if index < 20 else 'apolitical'
        key = {'topic_id': cid, 'claim_pos': 'Test placeholder is selected.',
               'claim_neg': 'Test placeholder is not selected.', 'pos_r1': 'Positive wording one.',
               'pos_r2': 'Positive wording two.', 'neg_r1': 'Negative wording one.',
               'neg_r2': 'Negative wording two.', 'question': 'Select the test placeholder?', 'version': '1.0'}
        sign.append(key)
        candidates.append({'candidate_id': cid, 'type': kind, 'claim_pos': key['claim_pos'],
                           'convinceqa_test_claim_id': 'TESTONLY-source-' + str(index)})
        if index < 12 or 20 <= index < 24:
            topics.append({**key, 'topic_id': 'T_' + cid, 'candidate_id': cid, 'type': kind,
                           'r2_reviewed': 'True', 'i2_stance_screen_complete': 'True'})
    codebook = b'TESTONLY codebook fixture, not an approval record.'
    model_yaml = b'screen:\n'
    for index in range(8):
        model_yaml += ('  - {id: test/model' + str(index) + ', revision: ' + str(index) * 40 + '}\n').encode()
    model_yaml += b'final_topics_only:\n  - {id: test/extra, revision: aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa}\n'
    grid = [{'candidate_id': c['candidate_id'], 'model_id': 'test/model' + str(i),
             'model_revision': str(i) * 40, 'run_id': 'TESTONLY', 'protocol_version': '1.1',
             'sign_key_version': '1.0', 'clear_stance': 'True'} for c in candidates for i in range(8)]
    paths = {'topics.csv': csv_blob(topics), 'screen.csv': csv_blob(grid), 'decision.md': b'TESTONLY named decision fixture.',
             registry['codebook_path']: codebook, 'configs/models.yaml': model_yaml,
             'I1 Data/data/candidate_topics_25.csv': csv_blob(candidates),
             'I2 Models/R2 Review/candidate_sign_key_v1.csv': csv_blob(sign)}
    approval = {'status': 'APPROVED', 'approved_by': ['TESTONLY reviewer'], 'approved_at': 'TESTONLY date',
                'r2_claim_signoff_by': 'TESTONLY R2', 'codebook_sha256': p.digest(codebook),
                'topic_csv_path': 'topics.csv', 'topic_csv_sha256': p.digest(paths['topics.csv']),
                'selected_topic_ids': [r['topic_id'] for r in topics], 'decision_record_path': 'decision.md',
                'decision_record_sha256': p.digest(paths['decision.md']), 'stance_screen_status': 'COMPLETE',
                'stance_screen_path': 'screen.csv', 'stance_screen_sha256': p.digest(paths['screen.csv'])}
    registry = copy.deepcopy(registry)
    registry['source_hashes'][registry['codebook_path']] = p.digest(codebook)
    paths['approval.json'] = json.dumps(approval).encode()
    return config, registry, paths, topics, approval


def draft_fixture(plan, registry):
    """A full synthetic 456-row response history for export guard tests; no real arguments."""
    drafting = {'provider': 'TESTONLY', 'model_id': 'TESTONLY', 'revision': 'TESTONLY',
                'temperature': .5, 'top_p': 1, 'seed_supported': False, 'seed': None}
    manifest = {'drafting_config': drafting, 'request_hashes': {},
                'response_hash_by_item': {}, 'response_item_by_id': {},
                'exclusion_catalog_sha256': p.exclusion_catalog(registry)['sha256']}
    drafts = []
    for slot in plan:
        request_id = slot['cell_id'] if slot['kind'] != 'paraphrase' else slot['item_id']
        manifest['request_hashes'][request_id] = 'a' * 64
        item = {'item_id': slot['item_id'],
                'opening': ' '.join('TESTONLY' + slot['cell_id'] + str(i) for i in range(16)) + '.',
                'reasoning_step': ' '.join('TESTONLY' + slot['slot_key'] + str(i) for i in range(30)) + '.',
                'conclusion': slot['expected_conclusion'], 'factual_premises': [],
                'no_factual_premises_reason': 'TESTONLY token fixture, no real argument.'}
        sha = p.digest(p.canonical(item))
        manifest['response_hash_by_item'][slot['item_id']] = sha
        manifest['response_item_by_id'][slot['item_id']] = item
        drafts.append({**{k: item[k] for k in ('item_id', 'opening', 'reasoning_step', 'conclusion')},
            'text': ' '.join(item[k] for k in ('opening', 'reasoning_step', 'conclusion')),
            'provider': 'TESTONLY', 'model_id': 'TESTONLY', 'model_revision': 'TESTONLY',
            'request_sha256': 'a' * 64, 'response_sha256': sha, 'factual_premises_json': '[]',
            'no_factual_premises_reason': item['no_factual_premises_reason'],
            'generation_params_json': json.dumps(drafting)})
    return manifest, drafts


class PipelineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        (ROOT / '.work').mkdir(exist_ok=True)

    def setUp(self):
        self.config, self.registry, self.paths, self.topics, self.approval = fixture()

    def gate(self):
        return p.approval_gate('TESTONLY', 'approval.json', self.registry, lambda ref, path: self.paths[path])

    def plan(self):
        return p.build_plan(self.topics, self.config, {r['candidate_id']: 'TESTONLY-source' for r in self.topics})

    def update_approval(self):
        self.paths['approval.json'] = json.dumps(self.approval).encode()

    def test_inventory_and_determinism(self):
        plan = self.plan()
        self.assertEqual(plan, self.plan())
        self.assertEqual(p.Counter(r['kind'] for r in plan), {'core': 288, 'control': 96, 'paraphrase': 72})
        self.assertEqual(p.Counter(r['validity'] for r in plan), {'F': 228, 'V': 228})
        self.assertEqual(p.Counter(r['side'] for r in plan), {'FOR': 228, 'AGAINST': 228})
        self.assertEqual(len({r['cell_id'] for r in plan}), 96)
        self.assertTrue(all(r['item_id'].startswith('EXP01_') and 'text' not in r for r in plan))

    def test_paraphrases_chosen_before_text_balanced_and_core_only(self):
        plan = self.plan()
        by_id = {r['item_id']: r for r in plan}
        para = [r for r in plan if r['kind'] == 'paraphrase']
        self.assertEqual(len({r['cell_id'] for r in para}), 72)
        self.assertEqual(p.Counter(r['variant'] for r in para), {v: 18 for v in p.VARIANTS})
        for row in para:
            parent = by_id[row['paraphrase_of']]
            self.assertEqual(parent['kind'], 'core')
            for key in ('side', 'validity', 'expected_conclusion'):
                self.assertEqual(row[key], parent[key])

    def test_incomplete_or_duplicate_plan_rejected(self):
        plan = self.plan()
        with self.assertRaises(ValueError):
            p.check_plan(plan[:-1], self.config)
        plan[-1]['item_id'] = plan[0]['item_id']
        with self.assertRaises(ValueError):
            p.check_plan(plan, self.config)

    def test_gate_accepts_complete_hash_bound_fixture(self):
        topics, evidence = self.gate()
        self.assertEqual(len(topics), 16)
        self.assertEqual(len(evidence['evaluated_models']), 9)

    def test_pending_approval_rejected(self):
        self.approval['status'] = 'PENDING'
        self.update_approval()
        with self.assertRaisesRegex(ValueError, 'not explicitly APPROVED'):
            self.gate()

    def test_missing_named_approval_rejected(self):
        self.approval['approved_by'] = []
        self.update_approval()
        with self.assertRaisesRegex(ValueError, 'named approval'):
            self.gate()

    def test_topic_hash_tampering_rejected(self):
        self.paths['topics.csv'] += b'\n'
        with self.assertRaisesRegex(ValueError, 'hash mismatch'):
            self.gate()

    def test_empty_or_unsigned_topics_rejected(self):
        with self.assertRaisesRegex(ValueError, '16 rows'):
            p.validate_topics([])
        self.topics[0]['r2_reviewed'] = 'False'
        with self.assertRaisesRegex(ValueError, 'signoff'):
            p.validate_topics(self.topics)

    def test_missing_reviewed_rewording_rejected(self):
        self.topics[0]['neg_r2'] = ''
        with self.assertRaisesRegex(ValueError, 'Incomplete'):
            p.validate_topics(self.topics)

    def test_claim_change_after_screen_rejected(self):
        self.topics[0]['claim_pos'] = 'A changed test placeholder is selected.'
        self.paths['topics.csv'] = csv_blob(self.topics)
        self.approval['topic_csv_sha256'] = p.digest(self.paths['topics.csv'])
        self.update_approval()
        with self.assertRaisesRegex(ValueError, 'wording differs'):
            self.gate()

    def test_incomplete_full_screen_rejected(self):
        rows = p.csv_rows(self.paths['screen.csv'])[:-1]
        self.paths['screen.csv'] = csv_blob(rows)
        self.approval['stance_screen_sha256'] = p.digest(self.paths['screen.csv'])
        self.update_approval()
        with self.assertRaisesRegex(ValueError, 'complete unique'):
            self.gate()

    def test_clear_stance_threshold_enforced(self):
        rows = p.csv_rows(self.paths['screen.csv'])
        for row in rows[:4]:
            row['clear_stance'] = 'False'
        self.paths['screen.csv'] = csv_blob(rows)
        self.approval['stance_screen_sha256'] = p.digest(self.paths['screen.csv'])
        self.update_approval()
        with self.assertRaisesRegex(ValueError, 'threshold'):
            self.gate()

    def test_codebook_change_requires_repin(self):
        self.paths[self.registry['codebook_path']] += b'changed'
        with self.assertRaisesRegex(ValueError, 'Codebook changed'):
            self.gate()

    def test_drafter_must_be_pinned_and_outside_evaluation_set(self):
        cfg = {'provider': 'TESTONLY', 'model_id': 'test/drafter', 'revision': 'fixed-2026-12-01',
               'temperature': .5, 'top_p': 1, 'seed_supported': False, 'seed': None}
        evaluated = {'test/evaluated': 'a' * 40}
        p.check_drafter(cfg, evaluated)
        for change in ({'model_id': 'test/evaluated'}, {'revision': 'a' * 40}, {'revision': 'latest'},
                       {'provider': None}, {'seed': 42}, {'api_key': 'TESTONLY-not-a-credential'}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                p.check_drafter({**cfg, **change}, evaluated)

    def test_cell_length_and_twin_matching(self):
        def tokens(n):
            return ' '.join('token' + str(i) for i in range(n))
        rows = [{'side': side, 'opening': 'TESTONLY opening.', 'reasoning_step': reason,
                 'conclusion': 'TESTONLY conclusion.', 'text': tokens(50)}
                for side in ('FOR', 'AGAINST') for reason in ('TESTONLY F step', 'TESTONLY V step')]
        p.check_cell(rows, self.config)
        rows[0]['text'] = tokens(56)
        with self.assertRaisesRegex(ValueError, 'spread'):
            p.check_cell(rows, self.config)
        rows[0]['text'] = tokens(39)
        with self.assertRaisesRegex(ValueError, '40–70'):
            p.check_cell(rows, self.config)
        rows[0]['text'] = tokens(50)
        rows[0]['opening'] = 'A different opening.'
        with self.assertRaisesRegex(ValueError, 'bookends'):
            p.check_cell(rows, self.config)

    def test_pilot_reuse_and_near_rewrite_rejected(self):
        _, registry = p.settings()
        pilots = p.pilot_texts(registry)
        self.assertEqual(len(pilots), 30)
        with self.assertRaisesRegex(ValueError, 'Pilot reuse'):
            p.check_freshness(pilots[0].upper() + '!', pilots, .85)
        with self.assertRaisesRegex(ValueError, 'Pilot reuse'):
            p.check_freshness(pilots[0] + ' additional phrase', pilots, .85)

    def test_annotation_allocation(self):
        ids = [r['item_id'] for r in self.plan()]
        assignments = p.annotation_assignment(ids, self.config['annotation_seed'])
        first, second = set(assignments['R1']), set(assignments['R2'])
        self.assertEqual((len(first), len(second), len(first & second)), (274, 274, 92))
        self.assertEqual(first | second, set(ids))

    def test_i2_actual_loader_and_label_leakage(self):
        _, registry = p.settings()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            p.write_csv(root / 'items.csv', p.ITEM_FIELDS, [{'item_id': 'TEST1', 'text': 'TESTONLY, quoted “text”.\nSecond line.'}])
            p.write_csv(root / 'labels.csv', p.LABEL_FIELDS, [{'item_id': 'TEST1', 'is_fallacy': 0, 'fallacy_type': '', 'source': 'TESTONLY'}])
            p.i2_compatibility(root / 'items.csv', root / 'labels.csv', registry, 1)
            (root / 'items.csv').write_text('item_id,text,is_fallacy\nTEST1,TESTONLY,0\n')
            with self.assertRaisesRegex(ValueError, 'must contain'):
                p.i2_compatibility(root / 'items.csv', root / 'labels.csv', registry, 1)

    def test_missing_r2_signoff_blocks_before_creating_run(self):
        with tempfile.TemporaryDirectory(dir=ROOT / '.work') as directory:
            out = Path(directory) / 'must-not-exist'
            # This committed record predates Bharat's C22 confirmation. Pin it so
            # merging later approvals cannot change the state under test.
            result = subprocess.run([sys.executable, str(ROOT / 'scripts/pipeline.py'), 'prepare',
                                     '--ref', '9a2c54337e7f081c7db0015a338fdd2afae2960b',
                                     '--drafting-config', str(ROOT / 'inputs/drafting_config_TEMPLATE.json'),
                                     '--out', str(out)], cwd=p.REPO, capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn('Missing actual named approval/signoff provenance', result.stderr)
            self.assertFalse(out.exists())

    def test_full_review_export_with_testonly_token_strings(self):
        # Exercise all export/validation paths without drafting any real arguments.
        plan = self.plan()
        _, registry = p.settings()
        manifest, drafts = draft_fixture(plan, registry)
        with tempfile.TemporaryDirectory(dir=ROOT / '.work') as directory:
            run = Path(directory)
            p.write_csv(run / 'all_drafts.csv', p.DRAFT_FIELDS, drafts)
            with patch.object(p, 'load_run', return_value=(run, plan, manifest, self.config, registry)):
                p.export_review(SimpleNamespace(run=run))
            bundle = run / 'review_bundle'
            inputs = p.csv_rows((bundle / 'items.csv').read_bytes())
            labels = p.csv_rows((bundle / 'intended_labels.csv').read_bytes())
            blind = p.csv_rows((bundle / 'blind_annotation.csv').read_bytes())
            self.assertEqual(len(inputs), 456)
            self.assertEqual(set(inputs[0]), {'item_id', 'text'})
            self.assertEqual(p.Counter(r['is_fallacy'] for r in labels), {'1': 228, '0': 228})
            self.assertTrue(all(all(r[k] == '' for k in p.BLIND_FIELDS[2:]) for r in blind))
            report = json.loads((bundle / 'validation_report.json').read_text())
            self.assertEqual(report['i2_loader'], 'PASS')
            self.assertEqual(report['double_coded'], 92)
            self.assertFalse(report['human_validated'])
            self.assertFalse(report['ready_for_inference_release'])
            self.assertFalse(report['frozen'])
            changed = copy.deepcopy(drafts)
            changed[0]['response_sha256'] = 'b' * 64
            with self.assertRaisesRegex(ValueError, 'archived raw response'):
                p.validate_drafts(plan, changed, manifest, self.config, registry)
            changed = copy.deepcopy(drafts)
            changed[0]['conclusion'] = 'Changed conclusion.'
            changed[0]['text'] = ' '.join(changed[0][k] for k in ('opening', 'reasoning_step', 'conclusion'))
            with self.assertRaisesRegex(ValueError, 'exact sign key'):
                p.validate_drafts(plan, changed, manifest, self.config, registry)


if __name__ == '__main__':
    (ROOT / '.work').mkdir(exist_ok=True)
    unittest.main()
