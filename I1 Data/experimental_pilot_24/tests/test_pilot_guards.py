"""Mutation checks for label leakage, pairing and unreviewed-release mistakes."""
from copy import deepcopy
import csv
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from validate_pilot import load, validate


class PilotGuards(unittest.TestCase):
    def setUp(self):
        (ROOT / '.work').mkdir(exist_ok=True)
        self.temp = tempfile.TemporaryDirectory(dir=ROOT / '.work')
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        for name in ('pilot_items.csv', 'pilot_labels.csv', 'pilot_review.csv', 'pilot_blind_review.csv',
                     'reference_manifest.json', 'pilot_manifest.json', 'draft_cells.json'):
            shutil.copyfile(ROOT / name, self.root / name)

    def save(self, name, rows):
        with (self.root / name).open('w', newline='') as stream:
            w = csv.DictWriter(stream, list(rows[0]), lineterminator='\n')
            w.writeheader()
            w.writerows(rows)

    def modify_text(self, iid, new_opening=None, add_words=None, conclusion=None):
        review = load(self.root / 'pilot_review.csv')
        row = next(r for r in review if r['item_id'] == iid)
        if new_opening:
            row['opening'] = new_opening
        if add_words:
            row['reasoning_step'] = row['reasoning_step'][:-1] + ' ' + add_words + '.'
        if conclusion:
            row['conclusion'] = conclusion
        row['text'] = ' '.join(row[k] for k in ('opening', 'reasoning_step', 'conclusion'))
        row['word_count'] = str(len(row['text'].split()))
        self.save('pilot_review.csv', review)
        for name in ('pilot_items.csv', 'pilot_blind_review.csv'):
            rows = load(self.root / name)
            next(r for r in rows if r['item_id'] == iid)['text'] = row['text']
            self.save(name, rows)

    def test_original_draft_passes_without_human_approval(self):
        report = validate(self.root)
        self.assertEqual(report['structural_status'], 'PASS')
        self.assertEqual(report['human_approved'], 0)
        self.assertFalse(report['eligible_for_frozen_dataset'])

    def test_model_input_rejects_an_extra_gold_column(self):
        rows = load(self.root / 'pilot_items.csv')
        for row in rows:
            row['is_fallacy'] = '1'
        self.save('pilot_items.csv', rows)
        with self.assertRaisesRegex(ValueError, 'unexpected columns'):
            validate(self.root)

    def test_duplicate_text_is_rejected(self):
        rows = load(self.root / 'pilot_items.csv')
        rows[1]['text'] = rows[0]['text']
        self.save('pilot_items.csv', rows)
        with self.assertRaisesRegex(ValueError, 'Duplicate'):
            validate(self.root)

    def test_changed_twin_opening_is_rejected(self):
        r = next(r for r in load(self.root / 'pilot_review.csv') if r['intended_validity'] == 'V')
        self.modify_text(r['item_id'], new_opening=r['opening'].replace('hypothetical', 'hypothetical local'))
        with self.assertRaisesRegex(ValueError, 'bookends'):
            validate(self.root)

    def test_nonexact_sign_key_conclusion_is_rejected(self):
        r = load(self.root / 'pilot_review.csv')[0]
        self.modify_text(r['item_id'], conclusion='In this hypothetical setting the policy deserves reconsideration.')
        with self.assertRaisesRegex(ValueError, 'exact sign key'):
            validate(self.root)

    def test_length_imbalance_is_rejected(self):
        r = next(r for r in load(self.root / 'pilot_review.csv') if r['target_fallacy_type'] == 'AH')
        self.modify_text(r['item_id'], add_words='for this particular decision under the proposed arrangement')
        with self.assertRaisesRegex(ValueError, 'spread exceeds'):
            validate(self.root)

    def test_valid_item_cannot_receive_a_positive_type_by_accident(self):
        rows = load(self.root / 'pilot_labels.csv')
        next(r for r in rows if r['is_fallacy'] == '0')['fallacy_type'] = 'HG'
        self.save('pilot_labels.csv', rows)
        with self.assertRaisesRegex(ValueError, 'intended type'):
            validate(self.root)

    def test_entered_decision_is_not_reported_as_blank(self):
        rows = load(self.root / 'pilot_review.csv')
        rows[0]['human_review_decision'] = 'TEST ONLY: APPROVE'
        self.save('pilot_review.csv', rows)
        with self.assertRaisesRegex(ValueError, 'entered decisions'):
            validate(self.root)

    def test_unreviewed_manifest_cannot_claim_frozen_status(self):
        path = self.root / 'pilot_manifest.json'
        value = json.loads(path.read_text())
        value['frozen'] = True
        path.write_text(json.dumps(value))
        with self.assertRaisesRegex(ValueError, 'overstates'):
            validate(self.root)

    def test_review_row_order_does_not_change_pairing_or_labels(self):
        rows = list(reversed(load(self.root / 'pilot_review.csv')))
        self.save('pilot_review.csv', rows)
        self.assertEqual(validate(self.root)['twin_pairs'], 12)

    def test_one_unconfirmed_review_does_not_approve_items(self):
        report = validate(self.root)
        self.assertEqual(report['single_blind_review_summary']['intended_type_matches'], 24)
        self.assertEqual(report['human_approved'], 0)
        self.assertFalse(report['single_blind_review_summary']['independent_inter_annotator_agreement_established'])

    def test_one_review_cannot_claim_independent_agreement(self):
        path = self.root / 'pilot_manifest.json'
        value = json.loads(path.read_text())
        value['single_blind_review_summary']['independent_inter_annotator_agreement_established'] = True
        path.write_text(json.dumps(value))
        with self.assertRaisesRegex(ValueError, 'independent agreement'):
            validate(self.root)


if __name__ == '__main__':
    unittest.main()
