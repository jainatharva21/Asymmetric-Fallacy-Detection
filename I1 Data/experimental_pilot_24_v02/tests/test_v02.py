"""Guard scope, label separation, version lineage and pending review in disposable copies."""
import csv
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from validate_v02 import validate, load, i2_compatibility, validate_r2_review
from build_v02 import sha


class RevisionGuards(unittest.TestCase):
    def setUp(self):
        (ROOT / '.work').mkdir(exist_ok=True)
        self.temp = tempfile.TemporaryDirectory(dir=ROOT / '.work')
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        for name in ('manifest.json', 'revision_plan.json', 'pilot_items.csv', 'pilot_labels.csv',
                     'pilot_review.csv', 'blind_review.csv', 'blind_review-R2.csv', 'blind_review_template.csv', 'revision_map.csv'):
            shutil.copyfile(ROOT / name, self.root / name)

    def save(self, name, rows):
        with (self.root / name).open('w', newline='') as stream:
            writer = csv.DictWriter(stream, list(rows[0]), lineterminator='\n')
            writer.writeheader()
            writer.writerows(rows)

    def test_original_followup_passes_without_approving_any_item(self):
        report = validate(self.root)
        self.assertEqual(report['structural_status'], 'PASS')
        self.assertEqual(report['i2_loader_compatibility']['status'], 'PASS')
        self.assertEqual(report['human_approved'], 0)
        self.assertEqual(report['revised_fd_texts'], 4)
        self.assertEqual(report['minimally_edited_afa_valid_texts'], 2)
        self.assertEqual(report['retained_afa_fallacious_texts'], 2)
        self.assertEqual(report['other_categories_changed'], 0)
        self.assertEqual(report['r2_review']['reviewed_items'], 8)
        self.assertTrue(report['r2_review']['r2_annotation_requirements_satisfied'])
        self.assertFalse(report['r2_review']['independent_inter_annotator_agreement_established'])

    def test_gold_label_column_cannot_enter_model_input(self):
        rows = load(self.root / 'pilot_items.csv')
        for r in rows:
            r['is_fallacy'] = '1'
        self.save('pilot_items.csv', rows)
        with self.assertRaisesRegex(ValueError, 'unexpected columns'):
            validate(self.root)

    def test_versioned_label_cannot_change_intended_class(self):
        rows = load(self.root / 'pilot_labels.csv')
        rows[0]['is_fallacy'] = '1' if rows[0]['is_fallacy'] == '0' else '0'
        self.save('pilot_labels.csv', rows)
        with self.assertRaisesRegex(ValueError, 'intended labels altered'):
            validate(self.root)

    def test_other_category_cannot_be_added_to_export(self):
        rows = load(self.root / 'pilot_items.csv')
        rows.append({'item_id': 'P001_v02', 'text': 'TEST ONLY: unrelated category must be excluded.'})
        self.save('pilot_items.csv', rows)
        with self.assertRaisesRegex(ValueError, 'exactly eight'):
            validate(self.root)

    def test_original_parent_link_cannot_be_changed(self):
        rows = load(self.root / 'revision_map.csv')
        rows[0]['original_item_id'] = 'P001'
        self.save('revision_map.csv', rows)
        with self.assertRaisesRegex(ValueError, 'lineage hashes or action'):
            validate(self.root)

    def test_no_review_approval_is_transferred_to_followup(self):
        rows = load(self.root / 'pilot_review.csv')
        rows[0]['human_review_status'] = 'APPROVED_BY_HUMAN'
        self.save('pilot_review.csv', rows)
        with self.assertRaisesRegex(ValueError, 'unapproved item marked'):
            validate(self.root)

    def test_manifest_cannot_claim_frozen_or_run_results(self):
        path = self.root / 'manifest.json'
        data = json.loads(path.read_text())
        data['frozen'] = True
        path.write_text(json.dumps(data))
        with self.assertRaisesRegex(ValueError, 'overstates approval'):
            validate(self.root)

    def test_consistent_edit_still_cannot_break_cell_length_matching(self):
        iid = 'P023_v02'
        rows = load(self.root / 'pilot_review.csv')
        r = next(r for r in rows if r['item_id'] == iid)
        r['reasoning_step'] = r['reasoning_step'][:-1] + ' under this particular arrangement for the next planning period.'
        r['text'] = ' '.join(r[k] for k in ('opening', 'reasoning_step', 'conclusion'))
        r['word_count'] = str(len(r['text'].split()))
        self.save('pilot_review.csv', rows)
        for name in ('pilot_items.csv', 'blind_review_template.csv'):
            rows2 = load(self.root / name)
            next(x for x in rows2 if x['item_id'] == iid)['text'] = r['text']
            self.save(name, rows2)
        links = load(self.root / 'revision_map.csv')
        link = next(x for x in links if x['item_id'] == iid)
        link['text_sha256'], link['word_count'] = sha(r['text'].encode()), r['word_count']
        self.save('revision_map.csv', links)
        path = self.root / 'revision_plan.json'
        plan = json.loads(path.read_text())
        plan['items']['P023']['reasoning_step'] = r['reasoning_step']
        path.write_text(json.dumps(plan))
        path = self.root / 'manifest.json'
        manifest = json.loads(path.read_text())
        manifest['revision_plan_sha256'] = sha((self.root / 'revision_plan.json').read_bytes())
        path.write_text(json.dumps(manifest))
        with self.assertRaisesRegex(ValueError, 'spread exceeds'):
            validate(self.root)

    def test_i2_actual_loader_rejects_unmatched_label_ids(self):
        rows = load(self.root / 'pilot_labels.csv')
        rows[0]['item_id'] = 'P999_v02'
        self.save('pilot_labels.csv', rows)
        with self.assertRaisesRegex(ValueError, 'ID mismatch'):
            i2_compatibility(self.root, json.loads((self.root / 'manifest.json').read_text()))

    def run_review_check(self):
        # Keep simulated provenance consistent, so field-level checks remain tested.
        path = self.root / 'manifest.json'
        manifest = json.loads(path.read_text())
        data = (self.root / 'blind_review.csv').read_bytes()
        (self.root / 'blind_review-R2.csv').write_bytes(data)
        rows = load(self.root / 'blind_review.csv')
        summary = manifest['r2_review_summary']
        summary['source_sha256'] = sha(data)
        summary['missing_note_count'] = sum(not r['note'].strip() for r in rows)
        summary['notes_present_count'] = len(rows) - summary['missing_note_count']
        summary['r2_annotation_requirements_satisfied'] = not summary['missing_note_count']
        summary['confidence_by_item'] = {r['item_id']: int(r['confidence']) for r in rows}
        path.write_text(json.dumps(manifest))
        return validate_r2_review(self.root, manifest)

    def test_r2_reviewer_identity_must_match(self):
        rows = load(self.root / 'blind_review.csv')
        rows[0]['reviewer_id'] = 'R1'
        self.save('blind_review.csv', rows)
        with self.assertRaisesRegex(ValueError, 'identity mismatch'):
            self.run_review_check()

    def test_missing_r2_classification_response_blocks(self):
        rows = load(self.root / 'blind_review.csv')
        rows[0]['fallacy_present'] = ''
        self.save('blind_review.csv', rows)
        with self.assertRaisesRegex(ValueError, 'missing R2 response'):
            self.run_review_check()

    def test_duplicate_r2_item_id_blocks(self):
        rows = load(self.root / 'blind_review.csv')
        rows[1]['item_id'] = rows[0]['item_id']
        self.save('blind_review.csv', rows)
        with self.assertRaisesRegex(ValueError, 'eight unique'):
            self.run_review_check()

    def test_disagreeing_r2_type_is_not_reported_as_match(self):
        rows = load(self.root / 'blind_review.csv')
        rows[0]['fallacy_type'] = 'HG'
        self.save('blind_review.csv', rows)
        with self.assertRaisesRegex(ValueError, 'type mismatch'):
            self.run_review_check()

    def test_all_supplied_notes_are_present_and_unchanged(self):
        before = (self.root / 'blind_review.csv').read_bytes()
        result = self.run_review_check()
        self.assertEqual(result['missing_note_count'], 0)
        self.assertEqual(result['notes_present_count'], 8)
        self.assertEqual(result['missing_classification_responses'], 0)
        self.assertTrue(result['codebook_notes_complete'])
        self.assertTrue(result['r2_annotation_requirements_satisfied'])
        self.assertEqual((self.root / 'blind_review.csv').read_bytes(), before)

    def test_notes_gap_blocks_publication_without_explicit_exception(self):
        rows = load(self.root / 'blind_review.csv')
        rows[0]['note'] = ''
        self.save('blind_review.csv', rows)
        path = self.root / 'manifest.json'
        manifest = json.loads(path.read_text())
        manifest['r2_review_summary']['publication_with_blank_notes_explicitly_authorized'] = False
        path.write_text(json.dumps(manifest))
        result = self.run_review_check()
        self.assertEqual(result['publication_review_gate'], 'BLOCKED_MISSING_CODEBOOK_NOTES')

    def test_complete_r2_annotation_does_not_authorize_merge_or_final_release(self):
        result = self.run_review_check()
        self.assertEqual(result['publication_review_gate'], 'PASS')
        self.assertEqual(result['publication_scope'], 'UPDATE_EXISTING_DRAFT_PR_NO_MERGE')
        self.assertEqual(result['merge_review_gate'], 'REQUIRES_REMAINING_REVIEW_CHECKS')
        self.assertEqual(result['missing_note_count'], 0)
        self.assertFalse(result['merge_authorized'])
        self.assertFalse(result['human_review_complete'])

    def test_draft_authorization_cannot_mark_review_complete(self):
        path = self.root / 'manifest.json'
        manifest = json.loads(path.read_text())
        manifest['r2_review_summary']['human_review_complete'] = True
        path.write_text(json.dumps(manifest))
        with self.assertRaisesRegex(ValueError, 'must not mark review complete'):
            self.run_review_check()

    def test_actual_confidences_are_seven_high_and_p016_medium(self):
        result = self.run_review_check()
        self.assertEqual(result['confidence_counts'], {'3': 7, '2': 1})
        self.assertEqual(result['confidence_2_item_ids'], ['P016_v02'])
        self.assertEqual(result['confidence_by_item']['P016_v02'], 2)

    def test_stale_legacy_r2_record_is_rejected(self):
        rows = load(self.root / 'blind_review-R2.csv')
        rows[0]['note'] = ''
        self.save('blind_review-R2.csv', rows)
        with self.assertRaisesRegex(ValueError, 'stale or differs'):
            validate_r2_review(self.root, json.loads((self.root / 'manifest.json').read_text()))

    def test_construction_metadata_cannot_reword_bharats_note(self):
        rows = load(self.root / 'pilot_review.csv')
        rows[0]['reviewer_notes'] += ' TEST ONLY altered wording'
        self.save('pilot_review.csv', rows)
        with self.assertRaisesRegex(ValueError, 'differs from the actual R2 review'):
            validate(self.root)


if __name__ == '__main__':
    unittest.main()
