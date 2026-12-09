"""Check the real coordinator records without inferring independent R2 approval or calling an API."""
import copy
import json
from pathlib import Path
import unittest
from unittest.mock import patch

from test_openai_drafting import api
import openai_batch as batch

p = api.base
TOPIC_PATH = 'I1 Data/data/final_topics_APPROVAL.json'
MODEL_PATH = 'I1 Data/data/drafting_model_APPROVAL.json'


def local_blob(ref, name):
    path = (p.REPO / name).resolve()
    p.need(p.REPO in path.parents, 'Approval source must remain inside the repository')
    return path.read_bytes()


class ApprovalRecordTests(unittest.TestCase):
    def setUp(self):
        self.topic = json.loads(local_blob('WORKTREE', TOPIC_PATH))
        self.model = json.loads(local_blob('WORKTREE', MODEL_PATH))
        self.config = json.loads(batch.CONFIG_PATH.read_text())
        self.guard = patch('urllib.request.urlopen', side_effect=AssertionError('No API access in record validation'))
        self.guard.start(); self.addCleanup(self.guard.stop)

    def test_written_coordinator_authorization_is_recorded_exactly(self):
        for record in (self.topic, self.model):
            self.assertEqual(record['approved_by'], ['Atharva Jain'])
            self.assertEqual(record['approved_at'], '2026-12-09')
            self.assertEqual(record['status'], 'APPROVED')
            self.assertTrue(record['paid_generation_authorized'])
            self.assertTrue(record['undated_snapshot_limit_accepted'])
            self.assertEqual(record['generation_transport'], 'batch')
            self.assertEqual(record['max_budget_usd'], '10.00')
            self.assertEqual(record['reasoning'], {'effort': 'medium'})

    def test_topic_sources_manifest_codebook_and_decision_hashes_are_correct(self):
        sources = p.topic_sources('WORKTREE', self.topic, local_blob)
        blob = local_blob('WORKTREE', self.topic['topic_csv_path'])
        self.assertEqual(p.digest(blob), self.topic['topic_csv_sha256'])
        rows = p.csv_rows(blob)
        p.validate_topics(rows, require_approval=False)
        p.validate_topic_sources(rows, sources)
        self.assertEqual({r['candidate_id'] for r in rows}, set(self.topic['selected_candidate_ids']))
        screen = local_blob('WORKTREE', self.topic['stance_screen_path'])
        self.assertEqual(p.digest(screen), self.topic['stance_screen_sha256'])
        p.validate_stance_screen(p.csv_rows(screen), sources, local_blob('WORKTREE', 'configs/models.yaml'))
        registry = p.settings()[1]
        self.assertEqual(p.digest(local_blob('WORKTREE', registry['codebook_path'])), self.topic['codebook_sha256'])
        self.assertEqual(p.digest(local_blob('WORKTREE', self.topic['decision_record_path'])), self.topic['decision_record_sha256'])

    def test_model_record_passes_the_existing_hash_bound_gate(self):
        approval, sha = api.model_approval_gate('WORKTREE', MODEL_PATH, self.config, local_blob)
        self.assertEqual(sha, p.digest(local_blob('WORKTREE', MODEL_PATH)))
        self.assertEqual(approval['model_id'], 'gpt-6.2-sol')

    def test_batch_adapter_policy_and_prompt_hashes_match(self):
        for key, path in (('batch_adapter_sha256', Path(batch.__file__)),
                          ('batch_policy_sha256', batch.POLICY_PATH), ('prompt_profile_sha256', batch.PROFILE_PATH)):
            self.assertEqual(self.model[key], p.digest(path.read_bytes()))

    def test_coordinator_approval_does_not_replace_r2_claim_signoff(self):
        record = copy.deepcopy(self.topic)
        record['r2_claim_signoff_by'] = None
        def reader(ref, name):
            return p.canonical(record) if name == TOPIC_PATH else local_blob(ref, name)
        with self.assertRaisesRegex(ValueError, 'named approval/signoff'):
            p.approval_gate('WORKTREE', TOPIC_PATH, p.settings()[1], reader)

    def test_topic_gate_honors_the_actual_recorded_review_state(self):
        rows = p.csv_rows(local_blob('WORKTREE', self.topic['topic_csv_path']))
        complete = bool(self.topic['r2_claim_signoff_by']) and all(
            r['r2_reviewed'].casefold() == 'true' and r['i2_stance_screen_complete'].casefold() == 'true' for r in rows)
        if complete:
            p.approval_gate('WORKTREE', TOPIC_PATH, p.settings()[1], local_blob)
        else:
            with self.assertRaises(ValueError):
                p.approval_gate('WORKTREE', TOPIC_PATH, p.settings()[1], local_blob)

    def test_changed_adapter_hash_cannot_use_this_model_approval(self):
        record = copy.deepcopy(self.model)
        record['adapter_sha256'] = '0' * 64
        def reader(ref, name):
            return p.canonical(record) if name == MODEL_PATH else local_blob(ref, name)
        with self.assertRaisesRegex(ValueError, 'Adapter or pricing'):
            api.model_approval_gate('WORKTREE', MODEL_PATH, self.config, reader)

    def test_c22_named_wording_evidence_is_exact_and_hash_bound(self):
        pin = self.topic['r2_claim_signoff_evidence']
        blob = local_blob('WORKTREE', pin['path'])
        self.assertEqual(p.digest(blob), pin['sha256'])
        evidence = json.loads(blob)
        self.assertEqual(evidence['reviewer_identity'], 'Bharat (R2)')
        self.assertEqual(evidence['reviewer_name_as_provided'], 'Bharat')
        self.assertEqual(evidence['confirmation_date'], '2026-12-09')
        self.assertEqual(evidence['verbatim_confirmation'], "C22's wording is correct.")
        self.assertEqual(self.topic['r2_claim_signoff_by'], evidence['reviewer_identity'])
        self.assertEqual(self.topic['r2_claim_signoff_at'], evidence['confirmation_date'])
        self.assertEqual(self.topic['r2_claim_signoff_scope'], ['C22'])
        rows = p.csv_rows(local_blob('WORKTREE', self.topic['topic_csv_path']))
        c22 = next(r for r in rows if r['candidate_id'] == 'C22')
        wording = {key: c22[key] for key in p.SIGN_FIELDS}
        self.assertEqual(wording, evidence['reviewed_wording'])
        self.assertEqual(p.digest(p.canonical(wording)), evidence['reviewed_wording_sha256'])

    def test_c22_confirmation_does_not_claim_smoke_or_other_topic_review(self):
        evidence = json.loads(local_blob('WORKTREE', self.topic['r2_claim_signoff_evidence']['path']))
        self.assertEqual(evidence['authorized_field'], 'r2_reviewed')
        self.assertEqual(evidence['candidate_id'], 'C22')
        self.assertFalse(evidence['other_topic_review_flags_changed'])
        self.assertFalse(evidence['smoke_arguments_approved'])
        self.assertFalse(evidence['smoke_semantic_or_wording_cue_decisions_completed'])
        self.assertFalse(evidence['dataset_frozen'])


if __name__ == '__main__': unittest.main()
