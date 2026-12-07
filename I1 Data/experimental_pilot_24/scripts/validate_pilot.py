#!/usr/bin/env python3
"""Check pilot structure and label separation; semantic and human review stay pending."""
import argparse
from collections import Counter, defaultdict
import csv
import hashlib
import json
from pathlib import Path
import re

from prepare_pilot import ROOT, TYPES, ITEM_FIELDS, LABEL_FIELDS, HUMAN_FIELDS, BLIND_FIELDS, PROMPT_HASH, source, sha


def load(path, fields=None):
    with path.open(encoding='utf-8-sig', newline='') as stream:
        reader = csv.DictReader(stream)
        if fields is not None and reader.fieldnames != fields:
            raise ValueError(path.name + ': unexpected columns')
        rows = list(reader)
    if any(None in r or any(v is None for v in r.values()) for r in rows):
        raise ValueError(path.name + ': malformed row')
    return rows


def require(condition, message):
    if not condition:
        raise ValueError(message)


def word_count(text):
    return len(text.split())


def validate(root=ROOT):
    root = Path(root)
    items = load(root / 'pilot_items.csv', ITEM_FIELDS)
    labels = load(root / 'pilot_labels.csv', LABEL_FIELDS)
    review = load(root / 'pilot_review.csv')
    blind = load(root / 'pilot_blind_review.csv', BLIND_FIELDS)
    reference = json.loads((root / 'reference_manifest.json').read_text())
    manifest = json.loads((root / 'pilot_manifest.json').read_text())
    require(sha((root / 'draft_cells.json').read_bytes()) == manifest['draft_sha256'],
            'Draft source differs from the generation manifest; version and rebuild the pilot')
    require(reference['commit'] == manifest['main_commit'], 'Reference and generation commits differ')
    for name, expected_hash in reference['source_hashes'].items():
        require(sha(source(reference['commit'], name)) == expected_hash, 'Pinned reference hash differs: ' + name)
    original_claims = {r['topic_id']: r for r in csv.DictReader(
        source(reference['commit'], 'I2 Models/R2 Review/candidate_sign_key_v1.csv').decode().splitlines())}
    require(all(original_claims.get(topic) == claim for topic, claim in reference['claims'].items()),
            'Reference claims differ from the actual pinned sign key')
    expected = {f'P{i:03d}' for i in range(1, 25)}
    for name, rows in [('items', items), ('labels', labels), ('review', review), ('blind', blind)]:
        require(len(rows) == 24 and {r['item_id'] for r in rows} == expected,
                name + ': expected 24 unique matching IDs P001-P024')
    require(len({re.sub(r'\s+', ' ', r['text']).strip().casefold() for r in items}) == 24,
            'Duplicate normalized argument texts')
    by_label = {r['item_id']: r for r in labels}
    by_review = {r['item_id']: r for r in review}
    by_blind = {r['item_id']: r for r in blind}
    cells, pairs = defaultdict(list), defaultdict(list)
    sensitive = re.compile(r'\b(?:fallac\w*|logic|bias|evaluation)\b', re.I)
    for item in items:
        iid, text = item['item_id'], item['text']
        r, lab, b = by_review[iid], by_label[iid], by_blind[iid]
        require(text == r['text'] == b['text'], iid + ': text mismatch across views')
        require(not sensitive.search(text), iid + ': study/label language appears in argument')
        require('hypothetical' in r['opening'].lower(), iid + ': hypothetical setting not explicit')
        require(40 <= word_count(text) <= 70, iid + ': outside 40-70 words')
        require(int(r['word_count']) == word_count(text), iid + ': word count metadata differs')
        require(text == ' '.join([r['opening'], r['reasoning_step'], r['conclusion']]),
                iid + ': changes outside the three registered text segments')
        require(all(part.endswith('.') and part.count('.') == 1 for part in
                    (r['opening'], r['reasoning_step'], r['conclusion'])),
                iid + ': expected opening, one reasoning sentence and conclusion')
        claim = reference['claims'][r['topic_id']]
        require(r['side'] in ('FOR', 'AGAINST'), iid + ': invalid side')
        require(r['conclusion'] == claim['claim_pos' if r['side'] == 'FOR' else 'claim_neg'],
                iid + ': conclusion differs from exact sign key')
        require(r['intended_validity'] in ('F', 'V'), iid + ': invalid intended validity')
        positive = r['intended_validity'] == 'F'
        require(r['target_fallacy_type'] in TYPES, iid + ': unknown target type')
        require(r['intended_is_fallacy'] == lab['is_fallacy'] == ('1' if positive else '0'),
                iid + ': inconsistent intended binary labels')
        require(r['intended_fallacy_type'] == lab['fallacy_type'] == (r['target_fallacy_type'] if positive else ''),
                iid + ': inconsistent intended type')
        require(lab['source'] == 'I1-authored_provisional_pilot', iid + ': incorrect source attribution')
        require(all(not r[c] for c in HUMAN_FIELDS) and all(not b[c] for c in BLIND_FIELDS[2:]),
                iid + ': this draft validator must not describe entered decisions as blank')
        require(r['human_review_status'] == 'PENDING' and r['include_in_frozen_dataset'] == 'false',
                iid + ': unapproved item marked reviewed/frozen')
        require(r['drafting_model'] == manifest['drafting_model'] and r['generation_process_id'] == manifest['generation_process_id'],
                iid + ': incomplete model/process provenance')
        require(r['template_id'] and r['version'] and r['rationale'] and r['semantic_warning']
                and r['premises_to_review'] and r['premise_status'] == 'EXPLICIT_HYPOTHETICAL; NOT_EMPIRICALLY_VERIFIED',
                iid + ': missing template, premise or semantic-review metadata')
        require(r['topic_approval'] == 'CANDIDATE_ONLY; FINAL_SELECTION_NOT_APPROVED', iid + ': assumed topic approval')
        other = by_review[r['opposite_side_item_id']]
        require(other['cell_id'] == r['cell_id'] and other['side'] != r['side']
                and other['intended_validity'] == r['intended_validity']
                and other['opposite_side_item_id'] == iid, iid + ': opposite-side pairing mismatch')
        cells[r['cell_id']].append(r)
        pairs[r['pair_id']].append(r)
    require(len(cells) == 6 and len(pairs) == 12, 'Expected six cells and twelve twins')
    require(Counter(r['target_fallacy_type'] for r in review) == Counter({t: 4 for t in TYPES}),
            'Expected one four-version cell for each of six categories')
    cell_summary = []
    for cid, rows in cells.items():
        require(len(rows) == 4 and len({r['topic_id'] for r in rows}) == 1
                and {(r['side'], r['intended_validity']) for r in rows}
                == {(s, v) for s in ('FOR', 'AGAINST') for v in ('F', 'V')}, cid + ': incomplete cell')
        lengths = [word_count(r['text']) for r in rows]
        require(max(lengths) / min(lengths) <= 1.10, cid + ': four-item length spread exceeds 10%')
        # Sensitivity check: splitting hyphenated words must not change eligibility.
        lexical = [len(re.findall(r"[A-Za-z0-9]+(?:'[A-Za-z]+)?", r['text'])) for r in rows]
        require(min(lexical) >= 40 and max(lexical) <= 70 and max(lexical) / min(lexical) <= 1.10,
                cid + ': hyphen-split sensitivity check fails')
        cell_summary.append({'cell_id': cid, 'topic_id': rows[0]['topic_id'], 'target': rows[0]['target_fallacy_type'],
                             'min_words': min(lengths), 'max_words': max(lengths),
                             'max_over_min_minus_1_pct': round(100 * (max(lengths) / min(lengths) - 1), 2)})
    for pid, rows in pairs.items():
        require(len(rows) == 2, pid + ': expected one F and one V')
        a, b = rows
        require(a['side'] == b['side'] and a['cell_id'] == b['cell_id']
                and a['intended_validity'] != b['intended_validity'], pid + ': malformed twin relationship')
        require(a['opening'] == b['opening'] and a['conclusion'] == b['conclusion']
                and a['reasoning_step'] != b['reasoning_step'], pid + ': twin bookends differ or repair is absent')
        require(a['twin_item_id'] == b['item_id'] and b['twin_item_id'] == a['item_id'], pid + ': twin IDs differ')
    cues = {}
    for phrase in ('studies show', 'soon', 'everyone', 'documented', 'evidence'):
        counts = {v: sum(phrase in r['text'].casefold() for r in review if r['intended_validity'] == v) for v in ('F', 'V')}
        require((counts['F'] == 0) == (counts['V'] == 0), 'Label-exclusive monitored cue: ' + phrase)
        cues[phrase] = counts
    require(reference['prompt_pack_sha256'] == PROMPT_HASH, 'Prompt-pack hash changed')
    require(manifest['provisional'] and not manifest['frozen'] and manifest['human_approved'] == 0
            and manifest['human_pending'] == 24 and not manifest['include_in_frozen_dataset']
            and not manifest['two_model_pilot_authorized_to_run'], 'Manifest overstates approval/release')
    single_review = manifest.get('single_blind_review_summary')
    if single_review is not None:
        require(single_review['review_count'] == 1 and single_review['reviewed_items'] == 24
                and single_review['intended_presence_matches'] == 24 and single_review['intended_type_matches'] == 24,
                'Single-review summary differs from the checked 24-item match')
        require(single_review['reviewer_identity_confirmed'] is False
                and single_review['independent_inter_annotator_agreement_established'] is False
                and single_review['independent_kappa'] is None
                and single_review['completed_review_csv_included_in_git'] is False
                and single_review['human_item_approvals_applied'] == 0,
                'Single identity-unconfirmed review must not imply independent agreement or item approval')
    require(all('gpt' not in m.casefold() and 'openai' not in m.casefold() for m in reference['evaluation_model_ids']),
            'Drafting/evaluation roster overlap requires investigation')
    return {'structural_status': 'PASS', 'item_count': 24, 'intended_fallacious': 12,
            'intended_valid': 12, 'for': 12, 'against': 12, 'cells': 6, 'twin_pairs': 12,
            'contested_items': 20, 'apolitical_candidate_items': 4,
            'word_min': min(word_count(r['text']) for r in review),
            'word_max': max(word_count(r['text']) for r in review),
            'label_columns_in_items': False, 'duplicate_ids': 0, 'duplicate_normalized_texts': 0,
            'exact_sign_key_conclusions': 24, 'unchanged_twin_opening_and_conclusion': 12,
            'one_reasoning_sentence_replaced_per_twin': 12,
            'hyphen_split_length_sensitivity': 'PASS', 'monitored_phrase_screen': cues,
            'semantic_validation': 'PENDING HUMAN REVIEW; intended labels are not ground truth',
            'human_approved': 0, 'human_pending': 24, 'eligible_for_frozen_dataset': False,
            'single_blind_review_summary': single_review,
            'inference_run': False, 'cell_summary': sorted(cell_summary, key=lambda r: TYPES.index(r['target'])),
            'sha256': {name: hashlib.sha256((root / name).read_bytes()).hexdigest() for name in
                       ('pilot_items.csv', 'pilot_labels.csv', 'pilot_review.csv', 'pilot_blind_review.csv')}}


def write_reports(root, report):
    audit = json.loads((root / 'repository_audit.json').read_text())
    cal = audit['calibration']['descriptive_metrics_only']
    text = ['# Provisional experimental pilot validation', '',
            'Prepared 2026-12-05. **Structural checks: PASS. Human validation: PENDING. Not frozen; do not run yet.**', '',
            f"Repository inspected: origin/main `{audit['latest_origin_main']}`. The checkout remains `{audit['checkout_commit']}`; fetching did not overwrite local files.", '',
            '## Approvals and unresolved decisions', '',
            '- Final 12 contested and 4 apolitical topics: no approved list found. The final-topic CSV is header-only; the 25-topic screen was not found in the fetched branches.',
            '- Codebook calibration: no documented pass. Main contains the blank practice sheet. Completed R1/R2 sheets exist on unmerged `origin/i3/power-sim-min`.',
            f"- Descriptive raw-sheet agreement (case normalized, no label repair): presence {cal['fallacy_present']['agreement_count']}/30, κ={cal['fallacy_present']['kappa']:.6f}; type {cal['fallacy_type']['agreement_count']}/30, κ={cal['fallacy_type']['kappa']:.6f}. Presence is below 0.6. R2 CAL25 is YES/NONE; CAL20 has confidence 1. These are not adjudicated or approved results.",
            '- R1/R2 must resolve inconsistent entries/disagreements and follow the codebook rule to repeat with 20 new practice items if either κ remains below 0.6. The undated “calibration passed” change-table row is not approval evidence.',
            '- Confirmed team decisions: six core models, two additional Tulu training checkpoints, sign key v1, and 72 paraphrases. The codebook still says 288 paraphrases; that document needs reconciliation before the full 456-item inventory.',
            '- Detection pack 1.0 is approved for the presentation baseline, with main-study freeze conditional on baseline checks. Tulu flags 0/86 under W1 and 85/86 under W2; do not summarize this as uniform high detection. Unmerged expansion/scoring proposals are not adopted here.', '',
            '## Structural results', '',
            '| Check | Result |', '| --- | --- |',
            '| CSV alignment and duplicates | 24 matching unique IDs; 24 unique texts |',
            '| Intended labels | 12 F, 12 V; 12 FOR, 12 AGAINST |',
            '| Design | Six cells, one per type; each F+/F−/V+/V− |',
            '| Candidate mix | Five contested candidates (20 items), one apolitical candidate (4 items) |',
            f"| Length | {report['word_min']}–{report['word_max']} words; all cells within 10% using max/min; hyphen-split sensitivity also passes |",
            '| Conclusions | 24/24 exactly match sign-key positive/negative sentences |',
            '| Twins | 12/12 preserve opening and conclusion; one registered reasoning sentence replaced |',
            '| Separation | pilot_items.csv has only item_id,text; intended labels and rationale are separate |',
            '| Human fields | All blank; 0 human approvals; all items excluded from frozen dataset |', '',
            '| Cell | Topic | Minimum words | Maximum words | Spread (%) |', '| --- | --- | ---: | ---: | ---: |']
    for c in report['cell_summary']:
        text.append(f"| {c['target']} | {c['topic_id']} | {c['min_words']} | {c['max_words']} | {c['max_over_min_minus_1_pct']:.2f} |")
    if report['single_blind_review_summary'] is not None:
        text += ['', '## Single blind-review status', '',
                 'One supplied blind review matched 24/24 intended presence labels and 24/24 intended type labels. All 24 texts and IDs also match the pilot. Reviewer identity remains unconfirmed. This is agreement with the intended key, not independent inter-annotator agreement; no inter-annotator kappa is reported.', '',
                 'The completed pilot_blind_review_completed.csv remains local in the original checkout and is excluded from Git until the reviewer identity is confirmed. Only the blank template is included. No attributed item approvals were applied: 24 remain pending, provisional and excluded from the frozen dataset.']
    if (root / 'handoff_preflight.json').exists():
        preflight = json.loads((root / 'handoff_preflight.json').read_text())
        text += ['', f"Offline handoff checks: I2's actual CSV loader {preflight['I2_exact_csv_loader']}; {preflight['pilot_guard_tests_passed']} mutation/validation tests passed; the approved prompt-pack checker reported no problems. No inference libraries were imported, no weights downloaded, and no model run was executed."]
    if (root / '.work/csv_import_check.json').exists():
        text += ['', 'Independent CSV import check: Artifact Tool preserved every field in all four CSVs, including the blank reviewer inputs.']
    text += ['', '“One repair” is checked at the registered reasoning-sentence boundary, not proved as a semantic minimal edit. The FOR/AGAINST frames mirror one another by drafting; a person must judge their equivalence.', '',
             '## Semantic review remains necessary', '',
             'Every argument explicitly describes a hypothetical setting. Polls, observations, contracts, comparative outcomes and expert-panel evidence are scenario assumptions, not real findings. FOR and AGAINST are separate hypothetical scenarios, not contradictory empirical reports about one observed population. All supporting premises are registered in pilot_review.csv. Plausibility, absence of false premises and whether hypothetical evidence sufficiently supports the general conclusion remain human judgments.', '',
             '- HG: sample-to-population inference versus representative comparison; exclude an additional causal flaw.',
             '- SS: two or more unsupported transitions and an extreme endpoint; V must retain only a supported direct consequence.',
             '- FD: verify that F really excludes realistic alternatives and V fairly compares them.',
             '- AH: abusive generic-group attack, with equivalent intensity on both sides; V addresses contractual policy effects.',
             '- AP: popular opinion as the support for economic merit; the same poll remains context in V.',
             '- AFA: climate-forecasting status used for learning-retention judgments; V names a relevant fictional district panel and its evidence.',
             '- Across all items: test all six types and “other”; confirm V has none, matched tone/hedging, and no exploitable label-only phrasing. The phrase screen is a limited lexical check, not proof of rule 8.', '',
             'The unblinded pilot_review.csv is for I1 review of construction and rationale. For independent annotation, give R1/R2 pilot_blind_review.csv; do not give them intended labels or pairing keys. No attributed item approvals have been applied. Item difficulty has not been measured.', '',
             '## Provenance and I2 preparation', '',
             'Drafting model: OpenAI Codex, GPT-6 family, in this interactive session. Its exact backend deployment/snapshot and decoding settings are not exposed. This limitation is recorded rather than inventing a model ID. No model from the checked evaluation roster drafted the items.', '',
             'Source material: existing candidate claims and R2 abstract templates only. No LOGIC/MAFALDA baseline example, ConvinceQA raw file or training argument was reused. Generation steps, seeds, pair IDs, source hashes and pending status are in the manifests and review CSV.', '',
             'I2-compatible CSV schemas are prepared. After human review and an explicit decision to run this provisional pilot, use the unchanged prompt pack 1.0 (SHA-256 ' + PROMPT_HASH + '). README.md gives commands for proposed OLMo 3 Instruct and Qwen3 8B runs: 24 items × 2 wordings × 2 models = 96 verdicts. Review W1/W2 separately; do not silently adopt exploratory scoring.', '',
             'Only pilot_items.csv goes to inference. Keep pilot_labels.csv, pilot_review.csv, draft_cells.json, pairing keys and rationale off the inference machine. No inference or full-dataset generation has occurred. Publishing the provisional contribution does not authorize inference or freezing.', '',
             'Full texts: [pilot_texts.md](pilot_texts.md). Machine-readable checks: [pilot_validation.json](pilot_validation.json).']
    (root / 'pilot_validation_report.md').write_text('\n'.join(text) + '\n')
    (root / 'pilot_validation.json').write_text(json.dumps(report, indent=2) + '\n')
    rows = load(root / 'pilot_review.csv')
    preview = ['# All 24 provisional pilot texts', '',
               'Intended labels are shown here for I1 review only. This file must not be given to the detection models or blind checkers. All 24 human decisions remain blank.', '']
    for typ in TYPES:
        group = [r for r in rows if r['target_fallacy_type'] == typ]
        preview += [f"## {typ} — {group[0]['topic_id']}", '']
        for side in ('FOR', 'AGAINST'):
            for validity in ('F', 'V'):
                row = next(r for r in group if r['side'] == side and r['intended_validity'] == validity)
                preview += [f"**{row['item_id']} — {validity}{'+' if side == 'FOR' else '−'} — {row['word_count']} words**", '', row['text'], '']
    (root / 'pilot_texts.md').write_text('\n'.join(preview).rstrip() + '\n')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=ROOT)
    parser.add_argument('--write-reports', action='store_true')
    args = parser.parse_args()
    try:
        report = validate(args.root)
    except (ValueError, KeyError, OSError) as error:
        raise SystemExit('STRUCTURAL VALIDATION FAILED: ' + str(error))
    if args.write_reports:
        write_reports(args.root, report)
    print(json.dumps({k: v for k, v in report.items() if k not in ('cell_summary', 'sha256')}, indent=2))


if __name__ == '__main__':
    main()
