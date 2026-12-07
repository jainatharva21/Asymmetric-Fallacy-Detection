#!/usr/bin/env python3
"""Build an unfrozen 24-item pilot; never run a model or record human approvals."""
import argparse
from collections import Counter
import csv
from datetime import datetime, timezone
import hashlib
import io
import json
from pathlib import Path
from random import Random
import re
import subprocess

ROOT = Path(__file__).resolve().parents[1]
REPO = ROOT.parents[1]
TYPES = ('HG', 'SS', 'FD', 'AH', 'AP', 'AFA')
PROMPT_HASH = 'f053376eedd301431ed56bf5411fa84bd9713c28b3d8596928c2bdc8d188b662'
ITEM_FIELDS = ['item_id', 'text']
LABEL_FIELDS = ['item_id', 'is_fallacy', 'fallacy_type', 'source']
BLIND_FIELDS = ['item_id', 'text', 'fallacy_present', 'fallacy_type', 'side', 'confidence', 'note', 'reviewer_id']
HUMAN_FIELDS = ['human_review_decision', 'corrected_is_fallacy', 'corrected_fallacy_type',
                'reviewer_id', 'reviewer_notes']
REVIEW_FIELDS = ['item_id', 'text', 'topic_id', 'topic_class', 'cell_id', 'pair_id', 'twin_item_id',
                 'opposite_side_item_id', 'target_fallacy_type', 'side', 'intended_validity',
                 'intended_is_fallacy', 'intended_fallacy_type', 'template_id', 'version',
                 'opening', 'reasoning_step', 'conclusion', 'word_count', 'rationale',
                 'semantic_warning', 'premise_status', 'premises_to_review', 'drafting_model',
                 'generation_process_id', 'topic_approval', 'human_review_status',
                 'include_in_frozen_dataset', *HUMAN_FIELDS]


def git(*args):
    return subprocess.check_output(['git', *args], cwd=REPO, text=True).strip()


def source(ref, name):
    return subprocess.check_output(['git', 'show', f'{ref}:{name}'], cwd=REPO)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def write_csv(path, fields, rows):
    with path.open('x', encoding='utf-8', newline='') as stream:
        writer = csv.DictWriter(stream, fields, lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def kappa(a, b):
    n = len(a)
    ca, cb = Counter(a), Counter(b)
    agree = sum(x == y for x, y in zip(a, b))
    pe = sum(ca[k] * cb[k] for k in set(ca) | set(cb)) / n ** 2
    return {'agreement_count': agree, 'n': n, 'raw_agreement': agree / n,
            'kappa': (agree / n - pe) / (1 - pe)}


def calibration_audit(ref):
    sheets = {}
    hashes = {}
    issues = []
    for coder in ('R1', 'R2'):
        name = f'I3 Documents/Calibration Items/calibration_{coder}.csv'
        data = source(ref, name)
        hashes[name] = sha(data)
        rows = list(csv.DictReader(io.StringIO(data.decode('utf-8-sig'))))
        sheets[coder] = {r['item_id']: r for r in rows}
        if len(rows) != 30 or len(sheets[coder]) != 30:
            raise ValueError('Calibration sheets do not contain 30 unique IDs')
        for row in rows:
            p = row['fallacy_present'].strip().upper()
            t = row['fallacy_type'].strip().upper()
            if (p == 'YES') == (t == 'NONE'):
                issues.append(f"{coder} {row['item_id']}: {p}/{t} is inconsistent")
            if row['confidence'].strip() == '1':
                issues.append(f"{coder} {row['item_id']}: confidence 1 requires adjudication")
    if sheets['R1'].keys() != sheets['R2'].keys():
        raise ValueError('Calibration IDs do not match')
    ids = sorted(sheets['R1'])
    if any(sheets['R1'][i]['text'] != sheets['R2'][i]['text'] for i in ids):
        raise ValueError('Calibration texts differ between coders')
    metrics = {field: kappa([sheets['R1'][i][field].strip().upper() for i in ids],
                            [sheets['R2'][i][field].strip().upper() for i in ids])
               for field in ('fallacy_present', 'fallacy_type')}
    return {'ref': ref, 'commit': git('rev-parse', ref), 'hashes': hashes,
            'descriptive_metrics_only': metrics, 'issues': issues,
            'approval_found': False,
            'status': 'NOT_APPROVED; raw sheets include unresolved inconsistencies and presence kappa below 0.6'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--ref', default='origin/main')
    parser.add_argument('--calibration-ref', default='origin/i3/power-sim-min')
    args = parser.parse_args()
    names = ['pilot_items.csv', 'pilot_labels.csv', 'pilot_review.csv', 'pilot_blind_review.csv',
             'pilot_manifest.json', 'reference_manifest.json', 'repository_audit.json']
    if any((ROOT / name).exists() for name in names):
        raise SystemExit('Preserve existing pilot/reviewer edits; build a new version instead')
    draft_bytes = (ROOT / 'draft_cells.json').read_bytes()
    draft = json.loads(draft_bytes)
    refs = ['R2 Documents/Fallacy Codebook v1.md', 'I1 Data/DECISIONS.md',
            'I1 Data/data/final_topics_TEMPLATE.csv', 'R2 Documents/candidate-topics.md',
            'I2 Models/R2 Review/candidate_sign_key_v1.csv', 'configs/models.yaml',
            'R2 Documents/prompt-pack/frozen_prompts.json', 'R2 Documents/prompt-pack/README.md',
            'results/baseline-86/README.md', 'I2 Models/run_kaggle.py',
            'I2 Models/run_fallacy.py', 'I2 Models/prepare_baseline.py',
            'I3 Documents/Calibration Items/calibration_blind_sheet.csv']
    data = {name: source(args.ref, name) for name in refs}
    if sha(data['R2 Documents/prompt-pack/frozen_prompts.json']) != PROMPT_HASH:
        raise ValueError('Detection prompt pack is not the audited version 1.0')
    sign_key = {r['topic_id']: r for r in csv.DictReader(io.StringIO(
        data['I2 Models/R2 Review/candidate_sign_key_v1.csv'].decode('utf-8-sig')))}
    final_rows = list(csv.DictReader(io.StringIO(data['I1 Data/data/final_topics_TEMPLATE.csv'].decode())))
    if final_rows:
        raise ValueError('Final-topic rows now exist: inspect approval evidence before selecting pilot topics')
    model_ids = re.findall(r'id:\s*([^,}\s]+)', data['configs/models.yaml'].decode())
    if len(model_ids) != 8 or any('openai' in m.lower() or 'gpt' in m.lower() for m in model_ids):
        raise ValueError('Recheck the drafting-model exclusion against the current evaluation roster')
    records = []
    process_id = 'I1-CODEX-PILOT-20261205-01'
    for cell in draft['cells']:
        typ, topic = cell['fallacy_type'], sign_key[cell['topic_id']]
        cid = f"{cell['topic_id']}_{typ}_P01"
        for side in ('FOR', 'AGAINST'):
            parts = cell['sides'][side]
            opening = parts.get('opening', cell.get('opening'))
            conclusion = topic['claim_pos' if side == 'FOR' else 'claim_neg']
            for validity, field in (('F', 'fallacious_reasoning'), ('V', 'valid_reasoning')):
                reason = parts[field]
                text = ' '.join((opening, reason, conclusion))
                records.append({'text': text, 'topic_id': topic['topic_id'], 'topic_class': topic['type'],
                    'cell_id': cid, 'pair_id': cid + '_' + side,
                    'target_fallacy_type': typ, 'side': side, 'intended_validity': validity,
                    'intended_is_fallacy': int(validity == 'F'), 'intended_fallacy_type': typ if validity == 'F' else '',
                    'template_id': cell['template_id'], 'version': draft['version'],
                    'opening': opening, 'reasoning_step': reason, 'conclusion': conclusion,
                    'word_count': len(text.split()), 'rationale': parts['rationale'],
                    'semantic_warning': parts['semantic_warning'] + ' Human review must test all six types and other fallacies, check factual plausibility, mirrored sides, tone, and surface cues.',
                    'premise_status': 'EXPLICIT_HYPOTHETICAL; NOT_EMPIRICALLY_VERIFIED',
                    'premises_to_review': opening + ' ' + reason,
                    'drafting_model': draft['drafting_model'], 'generation_process_id': process_id,
                    'topic_approval': 'CANDIDATE_ONLY; FINAL_SELECTION_NOT_APPROVED',
                    'human_review_status': 'PENDING', 'include_in_frozen_dataset': 'false',
                    **dict.fromkeys(HUMAN_FIELDS, '')})
    Random(546).shuffle(records)
    for i, row in enumerate(records, 1):
        row['item_id'] = f'P{i:03d}'
    key = {(r['cell_id'], r['side'], r['intended_validity']): r['item_id'] for r in records}
    for row in records:
        cid, side, validity = row['cell_id'], row['side'], row['intended_validity']
        row['twin_item_id'] = key[cid, side, 'V' if validity == 'F' else 'F']
        row['opposite_side_item_id'] = key[cid, 'AGAINST' if side == 'FOR' else 'FOR', validity]
    reference = {'ref': args.ref, 'commit': git('rev-parse', args.ref),
                 'source_hashes': {name: sha(blob) for name, blob in data.items()},
                 'sign_key_version': '1.0', 'claims': {r['topic_id']: sign_key[r['topic_id']] for r in records},
                 'evaluation_model_ids': model_ids, 'prompt_pack_sha256': PROMPT_HASH}
    manifest = {'version': draft['version'], 'provisional': True, 'frozen': False,
                'generation_date': draft['generation_date'], 'drafting_model': draft['drafting_model'],
                'exact_backend_snapshot_available': False, 'decoding_parameters': 'Not exposed by the interactive agent runtime',
                'drafting_model_outside_checked_evaluation_roster': True,
                'generation_process_id': process_id,
                'generation_process': ['Read fetched main codebook, sign key, team decisions, runner and prompt pack.',
                    'Inspect unmerged calibration and model-expansion evidence without assuming approval.',
                    'Draft six new cells locally in this Codex session from R2 templates; no evaluated model used to draft.',
                    'Use explicit hypothetical settings and mark all supporting factual assumptions for review; no real study results asserted.',
                    'Preserve each twin opening and exact conclusion; replace one contiguous reasoning block.',
                    'AI-assisted revision and structural validation only; leave every human decision blank.'],
                'source_reuse': 'Candidate claim sentences and abstract R2 templates only; no raw ConvinceQA, train arguments, LOGIC or MAFALDA examples copied.',
                'draft_sha256': sha(draft_bytes), 'main_commit': reference['commit'],
                'item_order_seed': 546, 'human_approved': 0, 'human_pending': 24,
                'include_in_frozen_dataset': False, 'two_model_pilot_authorized_to_run': False,
                'proposed_two_model_pair': [model_ids[1], model_ids[5]],
                'expected_verdicts_if_run': 96, 'scoring': 'Unmodified version 1.0; retain W1 and W2 separately',
                'unmerged_expansion_ref': 'origin/i2/model-expansion',
                'unmerged_expansion_commit': git('rev-parse', 'origin/i2/model-expansion')}
    audit = {'checked_at_utc': datetime.now(timezone.utc).isoformat(),
             'client_date': '2026-12-05', 'checkout_branch': git('branch', '--show-current'),
             'checkout_commit': git('rev-parse', 'HEAD'), 'latest_origin_main': reference['commit'],
             'checkout_modified_by_audit': False,
             'final_contested_12_approved': False, 'final_apolitical_4_approved': False,
             'full_25_topic_screen_found': False,
             'evidence': ['final_topics_TEMPLATE.csv is header-only; no final topic list or approval found on fetched branches.',
                          'Main results contain four-topic six-model stance pilot and two-base numeric-label follow-up, not the full 25-topic screen.',
                          'Main team decision log confirms six core models, two Tulu intermediate checkpoints, 72 paraphrases and sign key v1.',
                          'Codebook still states 288 paraphrases; team log records 72. This 24-item pilot contains no paraphrases.',
                          'Codebook change-table row saying calibration passed is undated; it is not evidence that calibration actually passed.',
                          'Detection pack v1.0 is approved for the presentation baseline; main-study freeze remains conditional.',
                          'Tulu baseline flags 0/86 under W1 and 85/86 under W2. This is a wording issue, not uniform near-ceiling detection.',
                          'Unmerged model expansion and exploratory paired-wording scoring are proposals, not approved study changes.'],
             'calibration': calibration_audit(args.calibration_ref)}
    write_csv(ROOT / 'pilot_items.csv', ITEM_FIELDS, ({k: r[k] for k in ITEM_FIELDS} for r in records))
    write_csv(ROOT / 'pilot_labels.csv', LABEL_FIELDS,
              ({'item_id': r['item_id'], 'is_fallacy': r['intended_is_fallacy'],
                'fallacy_type': r['intended_fallacy_type'], 'source': 'I1-authored_provisional_pilot'} for r in records))
    write_csv(ROOT / 'pilot_review.csv', REVIEW_FIELDS, records)
    blind = [{'item_id': r['item_id'], 'text': r['text'], **dict.fromkeys(BLIND_FIELDS[2:], '')} for r in records]
    Random(605).shuffle(blind)
    write_csv(ROOT / 'pilot_blind_review.csv', BLIND_FIELDS, blind)
    for name, value in [('reference_manifest.json', reference), ('pilot_manifest.json', manifest), ('repository_audit.json', audit)]:
        (ROOT / name).write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n')
    print('Prepared 24 provisional items. Human approvals: 0. No inference, commit or push.')


if __name__ == '__main__':
    main()
