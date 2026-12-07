#!/usr/bin/env python3
"""Prepare only the requested FD/AFA follow-up; keep v0.1 and human decisions intact."""
import argparse
from collections import Counter
import csv
import hashlib
import io
import json
from pathlib import Path
from random import Random
import re
import subprocess

ROOT = Path(__file__).resolve().parents[1]
REPO = ROOT.parents[1]
PARENT_PATH = 'I1 Data/experimental_pilot_24/'
EXPECTED_IDS = {'P009', 'P016', 'P019', 'P023', 'P010', 'P012', 'P018', 'P021'}
ITEM_FIELDS = ['item_id', 'text']
LABEL_FIELDS = ['item_id', 'is_fallacy', 'fallacy_type', 'source']
BLIND_FIELDS = ['item_id', 'text', 'fallacy_present', 'fallacy_type', 'side', 'confidence', 'note', 'reviewer_id']
HUMAN_FIELDS = ['reviewer_decision', 'corrected_label', 'reviewer_id', 'reviewer_notes']
REVIEW_FIELDS = ['item_id', 'original_item_id', 'version', 'parent_version', 'text', 'original_text',
                 'topic_id', 'target_fallacy_type', 'side', 'intended_validity', 'intended_is_fallacy',
                 'intended_fallacy_type', 'pair_id', 'twin_item_id', 'opposite_side_item_id',
                 'opening', 'reasoning_step', 'conclusion', 'action', 'original_word_count', 'word_count',
                 'change_reason', 'intended_inference', 'semantic_warning', 'premise_status', 'premises_to_check',
                 'template_id', 'drafting_model', 'human_review_status', 'include_in_frozen_dataset', *HUMAN_FIELDS]
MAP_FIELDS = ['item_id', 'original_item_id', 'version', 'parent_version', 'topic_id', 'target_fallacy_type',
              'side', 'intended_validity', 'action', 'text_changed', 'original_text_sha256', 'text_sha256',
              'original_word_count', 'word_count', 'pair_id', 'twin_item_id']


def git(*args):
    return subprocess.check_output(['git', *args], cwd=REPO)


def source(commit, path):
    return git('show', commit + ':' + path)


def sha(blob):
    return hashlib.sha256(blob).hexdigest()


def parse_csv(blob):
    return list(csv.DictReader(io.StringIO(blob.decode('utf-8-sig'))))


def load_csv(path):
    return parse_csv(Path(path).read_bytes())


def write_csv(path, fields, rows):
    with path.open('x', encoding='utf-8', newline='') as stream:
        writer = csv.DictWriter(stream, fields, lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--ref', default='origin/main')
    args = parser.parse_args()
    outputs = ['pilot_items.csv', 'pilot_labels.csv', 'blind_review.csv', 'blind_review-R2.csv', 'blind_review_template.csv', 'pilot_review.csv',
               'revision_map.csv', 'manifest.json', 'diagnostic_audit.json']
    if any((ROOT / name).exists() for name in outputs):
        raise SystemExit('Preserve existing outputs/reviewer edits; create a new version instead')
    plan_bytes = (ROOT / 'revision_plan.json').read_bytes()
    plan = json.loads(plan_bytes)
    assert set(plan['items']) == EXPECTED_IDS
    parent = {r['item_id']: r for r in parse_csv(source(plan['parent_commit'], PARENT_PATH + 'pilot_review.csv'))}
    local_parent = REPO / PARENT_PATH
    for name in ('pilot_items.csv', 'pilot_labels.csv', 'pilot_review.csv', 'draft_cells.json'):
        if (local_parent / name).read_bytes() != source(plan['parent_commit'], PARENT_PATH + name):
            raise ValueError('Local v0.1 differs from the preserved published parent: ' + name)
    latest = git('rev-parse', args.ref).decode().strip()
    names = ['R2 Documents/Fallacy Codebook v1.md', 'I3 Documents/Calibration Items/adjudication_report.txt',
             'I1 Data/DECISIONS.md', 'I1 Data/data/final_topics_TEMPLATE.csv',
             'I2 Models/R2 Review/candidate_sign_key_v1.csv', 'I2 Models/prepare_baseline.py',
             'I2 Models/run_fallacy.py', 'configs/models.yaml', 'R2 Documents/prompt-pack/frozen_prompts.json']
    refs = {name: source(latest, name) for name in names}
    models = re.findall(r'id:\s*([^,}\s]+)', refs['configs/models.yaml'].decode())
    assert not any('openai' in m.casefold() or 'gpt' in m.casefold() for m in models)
    sign = {r['topic_id']: r for r in parse_csv(refs['I2 Models/R2 Review/candidate_sign_key_v1.csv'])}
    metrics_path = local_parent / 'diagnostic_metrics.csv'
    paired_path = local_parent / 'tulu-paired-wording.csv'
    metrics = load_csv(metrics_path)
    paired = load_csv(paired_path)
    assert len(paired) == 24 and {r['item_id'] for r in paired} == set(parent)
    for r in paired:
        assert r['is_fallacy'] == parent[r['item_id']]['intended_is_fallacy']
        assert abs(float(r['paired_score']) - (float(r['w1_yes_log_odds']) - float(r['w2_yes_log_odds']))) < 1e-12
        assert int(r['flagged']) == int(float(r['paired_score']) > 0)
    diagnostic = {'source_files_sha256': {metrics_path.name: sha(metrics_path.read_bytes()), paired_path.name: sha(paired_path.read_bytes())},
                  'metric_rows': [r for r in metrics if r['target_fallacy_type'] in ('FD', 'AFA')],
                  'tulu_v01_rows': [r for r in paired if r['item_id'] in EXPECTED_IDS],
                  'paired_score_formula': 'W1 Yes log-odds minus W2 Yes log-odds; flagged iff > 0',
                  'arithmetic_and_original_label_join': 'PASS',
                  'raw_inference_logs_available': False,
                  'run_input_hashes_model_revisions_and_full_prompts_verified': False,
                  'scope': 'Local summary CSVs supplied for v0.1; no v0.2 performance results exist.',
                  'limitations': ['Aggregate Qwen/OLMo rows do not identify individual valid AFA false alarms.',
                                  'Qwen has one valid-AFA false alarm per wording despite detecting both AFA positives.',
                                  'No generated explanations establish why a model made an error.',
                                  'Tulu paired scoring remains diagnostic/exploratory, not adopted as frozen study scoring.']}
    records, mapping = [], []
    for old_id in sorted(EXPECTED_IDS):
        old, change = parent[old_id], plan['items'][old_id]
        assert old['target_fallacy_type'] in ('FD', 'AFA')
        reason = change.get('reasoning_step', old['reasoning_step'])
        text = ' '.join([old['opening'], reason, old['conclusion']])
        assert old['conclusion'] == sign[old['topic_id']]['claim_pos' if old['side'] == 'FOR' else 'claim_neg']
        row = {'item_id': old_id + '_v02', 'original_item_id': old_id, 'version': plan['version'],
               'parent_version': plan['parent_version'], 'text': text, 'original_text': old['text'],
               **{k: old[k] for k in ['topic_id', 'target_fallacy_type', 'side', 'intended_validity',
                                     'intended_is_fallacy', 'intended_fallacy_type', 'opening', 'conclusion', 'template_id']},
               'pair_id': old['pair_id'] + '_v02', 'twin_item_id': old['twin_item_id'] + '_v02',
               'opposite_side_item_id': old['opposite_side_item_id'] + '_v02',
               'reasoning_step': reason, 'action': change['action'], 'original_word_count': len(old['text'].split()),
               'word_count': len(text.split()), 'change_reason': change['change_reason'],
               'intended_inference': change['intended_inference'],
               'semantic_warning': change['semantic_warning'] + ' Review all six types and other fallacies, premise plausibility, scope, tone, matching, and unintended surface cues. No automatic human approval.',
               'premise_status': 'EXPLICIT_HYPOTHETICAL; HUMAN_PLAUSIBILITY_CHECK_PENDING',
               'premises_to_check': old['opening'] + ' ' + reason, 'drafting_model': plan['drafting_model'],
               'human_review_status': 'PENDING', 'include_in_frozen_dataset': 'false', **dict.fromkeys(HUMAN_FIELDS, '')}
        records.append(row)
        mapping.append({**{k: row[k] for k in MAP_FIELDS if k in row},
                        'text_changed': str(text != old['text']).lower(),
                        'original_text_sha256': sha(old['text'].encode()), 'text_sha256': sha(text.encode())})
    Random(606).shuffle(records)
    manifest = {'version': plan['version'], 'date': plan['date'], 'provisional': True, 'frozen': False,
                'scope': 'Eight-item FD/AFA follow-up subset; not a new full 24-item export',
                'parent_commit': plan['parent_commit'], 'parent_version': plan['parent_version'],
                'inspected_main_commit': latest, 'parent_path': PARENT_PATH, 'revision_plan_sha256': sha(plan_bytes),
                'source_hashes': {k: sha(v) for k, v in refs.items()},
                'sign_key_claims': {topic: sign[topic] for topic in ('C08', 'A04')},
                'drafting_model': plan['drafting_model'], 'evaluation_model_ids_checked': models,
                'codebook_version': '1.0, updated 2026-12-05; calibration documented as passed',
                'calibration_presence_kappa': 0.6575, 'calibration_type_kappa': 0.7835,
                'final_topic_selection_approved': False,
                'intended_fallacious': 4, 'intended_valid': 4, 'human_approved': 0, 'human_pending': 8,
                'changed_texts': 6, 'retained_texts': 2, 'fd_reasoning_revisions': 4,
                'afa_valid_adjective_removals': 2, 'item_order_seed': 606, 'blind_order_seed': 607,
                'include_in_frozen_dataset': False, 'new_model_inference_run': False,
                'diagnostic_informed_revision_not_confirmatory_evidence': True,
                'parent_core_hashes': {name: sha(source(plan['parent_commit'], PARENT_PATH + name)) for name in
                                       ('pilot_items.csv', 'pilot_labels.csv', 'pilot_review.csv', 'draft_cells.json')},
                'untouched_other_category_item_hashes': {iid: sha(r['text'].encode()) for iid, r in parent.items() if iid not in EXPECTED_IDS}}
    write_csv(ROOT / 'pilot_items.csv', ITEM_FIELDS, ({k: r[k] for k in ITEM_FIELDS} for r in records))
    write_csv(ROOT / 'pilot_labels.csv', LABEL_FIELDS, ({'item_id': r['item_id'], 'is_fallacy': r['intended_is_fallacy'],
               'fallacy_type': r['intended_fallacy_type'], 'source': 'I1-authored_provisional_pilot_v0.2'} for r in records))
    write_csv(ROOT / 'pilot_review.csv', REVIEW_FIELDS, records)
    write_csv(ROOT / 'revision_map.csv', MAP_FIELDS, mapping)
    blind = [{'item_id': r['item_id'], 'text': r['text'], **dict.fromkeys(BLIND_FIELDS[2:], '')} for r in records]
    Random(607).shuffle(blind)
    write_csv(ROOT / 'blind_review_template.csv', BLIND_FIELDS, blind)
    (ROOT / 'manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + '\n')
    (ROOT / 'diagnostic_audit.json').write_text(json.dumps(diagnostic, ensure_ascii=False, indent=2) + '\n')
    print('Prepared v0.2: four FD reasoning revisions, two one-word AFA valid edits, two AFA positives retained; all eight await human review.')


if __name__ == '__main__':
    main()
