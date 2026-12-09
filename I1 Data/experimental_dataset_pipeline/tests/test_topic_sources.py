"""Mixed sign-key and supplemental-source guards use fictional metadata, never real approvals."""
import copy
import json
import unittest

from test_pipeline import p, fixture, csv_blob


def supplemental_fixture():
    config, registry, paths, topics, approval = fixture()
    supplemental = []
    for cid in ('C21', 'C22', 'C23', 'C24'):
        supplemental.append({'topic_id': cid, 'type': 'contested',
            'claim_pos': 'TESTONLY supplemental ' + cid + ' is selected.',
            'claim_neg': 'TESTONLY supplemental ' + cid + ' is not selected.',
            'pos_r1': 'TESTONLY positive ' + cid + ' one.', 'pos_r2': 'TESTONLY positive ' + cid + ' two.',
            'neg_r1': 'TESTONLY negative ' + cid + ' one.', 'neg_r2': 'TESTONLY negative ' + cid + ' two.',
            'question': 'TESTONLY select ' + cid + '?', 'version': '1.1',
            'convinceqa_test_claim_id': 'TESTONLY-source-' + cid})
    c22 = supplemental[1]
    topics[11] = {k: c22[k] for k in ('topic_id',) + p.SIGN_FIELDS}
    topics[11].update(candidate_id='C22', type='contested', r2_reviewed='True', i2_stance_screen_complete='True')
    paths['topics.csv'] = csv_blob(topics)
    paths['supplemental.csv'] = csv_blob(supplemental)
    grid = p.csv_rows(paths['screen.csv'])
    grid.extend({'candidate_id': cid, 'model_id': 'test/model' + str(i), 'model_revision': str(i) * 40,
                 'run_id': 'TESTONLY', 'protocol_version': '1.1', 'sign_key_version': '1.1', 'clear_stance': 'True'}
                for cid in ('C21', 'C22', 'C23', 'C24') for i in range(8))
    paths['screen.csv'] = csv_blob(grid)
    def pin(path, **extra): return {'path': path, 'sha256': p.digest(paths[path]), **extra}
    approval.update(schema_version=2, topic_csv_sha256=p.digest(paths['topics.csv']),
        stance_screen_sha256=p.digest(paths['screen.csv']), selected_topic_ids=[r['topic_id'] for r in topics],
        selected_candidate_ids=[r['candidate_id'] for r in topics],
        candidate_sources=[pin('I1 Data/data/candidate_topics_25.csv', id_column='candidate_id'),
                           pin('supplemental.csv', id_column='topic_id')],
        sign_key_sources=[pin('I2 Models/R2 Review/candidate_sign_key_v1.csv', version='1.0'),
                          pin('supplemental.csv', version='1.1')])
    return config, registry, paths, topics, approval


class SupplementalTopicTests(unittest.TestCase):
    def setUp(self):
        self.config, self.registry, self.paths, self.topics, self.approval = supplemental_fixture()

    def reader(self, ref, path):
        return json.dumps(self.approval).encode() if path == 'approval.json' else self.paths[path]

    def gate(self):
        return p.approval_gate('TESTONLY-ref', 'approval.json', self.registry, self.reader)

    def update_topics(self):
        self.paths['topics.csv'] = csv_blob(self.topics)
        self.approval['topic_csv_sha256'] = p.digest(self.paths['topics.csv'])

    def update_source(self, path, rows):
        self.paths[path] = csv_blob(rows)
        for key in ('candidate_sources', 'sign_key_sources'):
            for source in self.approval[key]:
                if source['path'] == path: source['sha256'] = p.digest(self.paths[path])

    def test_mixed_versions_accept_c22_with_pinned_supplemental_provenance(self):
        topics, evidence = self.gate()
        self.assertEqual(len(topics), 16)
        self.assertEqual(p.Counter(r['version'] for r in topics), {'1.0': 15, '1.1': 1})
        source = evidence['topic_source_provenance']['C22']
        self.assertEqual(source['source_topic_id'], 'TESTONLY-source-C22')
        self.assertEqual(source['candidate_source']['path'], 'supplemental.csv')
        self.assertEqual(source['sign_source']['commit'], 'TESTONLY-ref')
        self.assertEqual(source['sign_key_version'], '1.1')
        self.assertEqual(len(evidence['source_bundle_sha256']), 64)

    def test_historical_schema_one_still_accepts_original_sign_key(self):
        _, registry, paths, _, _ = fixture()
        topics, _ = p.approval_gate('TESTONLY', 'approval.json', registry, lambda ref, path: paths[path])
        self.assertEqual({r['version'] for r in topics}, {'1.0'})

    def test_c22_without_r2_wording_confirmation_is_not_approved(self):
        self.topics[11]['r2_reviewed'] = 'False'
        self.update_topics()
        with self.assertRaisesRegex(ValueError, 'R2 signoff'):
            self.gate()

    def test_named_r2_approval_is_still_required(self):
        self.approval['r2_claim_signoff_by'] = ''
        with self.assertRaisesRegex(ValueError, 'named approval'):
            self.gate()

    def test_pending_approval_is_not_promoted_by_new_source_support(self):
        self.approval['status'] = 'PENDING'
        with self.assertRaisesRegex(ValueError, 'not explicitly APPROVED'):
            self.gate()

    def test_missing_supplemental_source_list_is_rejected(self):
        self.approval.pop('sign_key_sources')
        with self.assertRaisesRegex(ValueError, 'explicit candidate and sign-key'):
            self.gate()

    def test_duplicate_candidate_or_sign_source_ids_are_rejected(self):
        for role in ('candidate_sources', 'sign_key_sources'):
            approval = copy.deepcopy(self.approval)
            self.approval[role].append(copy.deepcopy(self.approval[role][0]))
            with self.subTest(role=role), self.assertRaisesRegex(ValueError, 'Duplicate topic source path'):
                self.gate()
            self.approval = approval

    def test_duplicate_rows_cannot_silently_override_a_candidate(self):
        rows = p.csv_rows(self.paths['supplemental.csv'])
        rows.append(copy.deepcopy(rows[0]))
        self.update_source('supplemental.csv', rows)
        with self.assertRaisesRegex(ValueError, 'Duplicate candidate/sign-key'):
            self.gate()

    def test_missing_source_provenance_is_rejected(self):
        rows = p.csv_rows(self.paths['supplemental.csv'])
        rows[1]['convinceqa_test_claim_id'] = ''
        self.update_source('supplemental.csv', rows)
        with self.assertRaisesRegex(ValueError, 'source provenance'):
            self.gate()

    def test_source_hash_change_is_rejected(self):
        self.paths['supplemental.csv'] += b'\n'
        with self.assertRaisesRegex(ValueError, 'source hash mismatch'):
            self.gate()

    def test_separate_sign_source_cannot_change_type_or_original_source_id(self):
        original = copy.deepcopy(self.approval)
        for key, value in (('type', 'apolitical'), ('convinceqa_test_claim_id', 'TESTONLY-wrong-source')):
            self.approval = copy.deepcopy(original)
            rows = p.csv_rows(self.paths['supplemental.csv'])
            rows[1][key] = value
            self.paths['sign_only.csv'] = csv_blob(rows)
            self.approval['sign_key_sources'][1].update(path='sign_only.csv', sha256=p.digest(self.paths['sign_only.csv']))
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, 'topic type differs|source provenance differs'):
                self.gate()

    def test_altered_negative_claim_is_rejected_even_after_file_repin(self):
        rows = p.csv_rows(self.paths['supplemental.csv'])
        rows[1]['claim_neg'] = 'TESTONLY changed negative claim.'
        self.update_source('supplemental.csv', rows)
        with self.assertRaisesRegex(ValueError, 'wording differs from screened sign key'):
            self.gate()

    def test_wrong_per_topic_screen_version_is_rejected(self):
        rows = p.csv_rows(self.paths['screen.csv'])
        next(r for r in rows if r['candidate_id'] == 'C22')['sign_key_version'] = '1.0'
        self.paths['screen.csv'] = csv_blob(rows)
        self.approval['stance_screen_sha256'] = p.digest(self.paths['screen.csv'])
        with self.assertRaisesRegex(ValueError, 'stance version'):
            self.gate()

    def test_missing_or_duplicate_supplemental_screen_rows_are_rejected(self):
        original = self.paths['screen.csv']
        for mode in ('missing', 'duplicate'):
            rows = p.csv_rows(original)
            if mode == 'missing': rows.pop()
            else: rows[-1] = copy.deepcopy(rows[-2])
            self.paths['screen.csv'] = csv_blob(rows)
            self.approval['stance_screen_sha256'] = p.digest(self.paths['screen.csv'])
            with self.subTest(mode=mode), self.assertRaisesRegex(ValueError, 'complete unique'):
                self.gate()

    def test_substituted_topic_cannot_replace_approved_c22(self):
        self.topics[11]['candidate_id'] = 'C21'
        self.update_topics()
        with self.assertRaisesRegex(ValueError, 'final candidate IDs differ'):
            self.gate()

    def test_unsupported_sign_source_version_is_rejected(self):
        self.approval['sign_key_sources'][1]['version'] = '1.2'
        with self.assertRaisesRegex(ValueError, 'Unsupported sign source version'):
            self.gate()

    def test_incomplete_or_duplicate_final_manifest_is_rejected(self):
        for rows in (self.topics[:-1], self.topics[:-1] + [copy.deepcopy(self.topics[0])]):
            with self.subTest(count=len(rows)), self.assertRaises(ValueError):
                p.validate_topics(rows)

    def test_full_plan_and_preview_have_identical_ids_and_paraphrase_assignments(self):
        source_ids = {k: v['convinceqa_test_claim_id'] for k, v in p.topic_sources('TESTONLY', self.approval, self.reader)['candidates'].items()}
        production = p.build_plan(self.topics, self.config, source_ids)
        self.topics[11]['r2_reviewed'] = 'False'
        preview = p.build_plan(self.topics, self.config, source_ids, preview=True)
        fields = ('item_id', 'cell_id', 'pair_id', 'twin_item_id', 'opposite_side_item_id', 'paraphrase_of', 'variant')
        self.assertEqual([tuple(r[k] for k in fields) for r in production], [tuple(r[k] for k in fields) for r in preview])
        self.assertEqual(p.Counter(r['kind'] for r in preview), {'core': 288, 'control': 96, 'paraphrase': 72})
        self.assertEqual(p.Counter(r['variant'] for r in preview if r['kind'] == 'paraphrase'), {v:18 for v in p.VARIANTS})

    def test_preview_cannot_be_used_as_production_or_exported(self):
        sources = p.topic_sources('TESTONLY', self.approval, self.reader)
        preview = p.build_plan(self.topics, self.config,
                              {k:v['convinceqa_test_claim_id'] for k,v in sources['candidates'].items()}, preview=True)
        with self.assertRaisesRegex(ValueError, 'Preview-only'):
            p.check_plan(preview, self.config)
        with self.assertRaisesRegex(ValueError, 'Preview-only'):
            p.validate_drafts(preview, [], {}, self.config, self.registry)


if __name__ == '__main__': unittest.main()
