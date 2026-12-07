#!/usr/bin/env python3
"""Validate the versioned eight-item follow-up and test I2's actual CSV loader offline."""
import argparse
import ast
from collections import Counter, defaultdict
import csv
import json
from pathlib import Path
import re

from build_v02 import (ROOT, REPO, EXPECTED_IDS, PARENT_PATH, ITEM_FIELDS, LABEL_FIELDS,
                       BLIND_FIELDS, HUMAN_FIELDS, REVIEW_FIELDS, MAP_FIELDS, source, sha, parse_csv)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def load(path, columns=None):
    with Path(path).open(encoding='utf-8-sig', newline='') as stream:
        reader = csv.DictReader(stream)
        if columns is not None:
            require(reader.fieldnames == columns, Path(path).name + ': unexpected columns')
        rows = list(reader)
    require(not any(None in r or any(v is None for v in r.values()) for r in rows), 'Malformed CSV row')
    return rows


def i2_compatibility(root, manifest):
    # Compile only the actual CSV loader; no inference module, imports, or runner main executes.
    blob = source(manifest['inspected_main_commit'], 'I2 Models/prepare_baseline.py')
    tree = ast.parse(blob.decode())
    function = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == 'load_rows')
    namespace = {'csv': csv}
    exec(compile(ast.Module(body=[function], type_ignores=[]), '<pinned I2 CSV loader only>', 'exec'), namespace)
    items = namespace['load_rows'](root / 'pilot_items.csv', ('item_id', 'text'))
    labels = namespace['load_rows'](root / 'pilot_labels.csv', ('item_id', 'is_fallacy', 'fallacy_type', 'source'))
    require(len(items) == 8 and items.keys() == labels.keys(), 'I2 loader: item/label ID mismatch')
    require(Counter(r['is_fallacy'] for r in labels.values()) == {'0': 4, '1': 4}, 'I2 loader: class balance mismatch')
    return {'status': 'PASS', 'items': 8, 'source': 'I2 Models/prepare_baseline.py::load_rows',
            'source_commit': manifest['inspected_main_commit'], 'torch_or_transformers_imported': False,
            'models_loaded': 0, 'inference_run': False}


def validate_r2_review(root, manifest):
    """Check the supplied review; never invent notes or inter-annotator agreement."""
    path = root / 'blind_review.csv'
    require((root / 'blind_review-R2.csv').read_bytes() == path.read_bytes(),
            'R2 compatibility review copy is stale or differs from the canonical completed review')
    rows = load(path, BLIND_FIELDS)
    expected = {i + '_v02' for i in EXPECTED_IDS}
    require(len(rows) == 8 and {r['item_id'] for r in rows} == expected,
            'R2 review: expected exactly eight unique matching item IDs')
    labels = {r['item_id']: r for r in load(root / 'pilot_labels.csv', LABEL_FIELDS)}
    items = {r['item_id']: r for r in load(root / 'pilot_items.csv', ITEM_FIELDS)}
    intended = {r['item_id']: r for r in load(root / 'pilot_review.csv', REVIEW_FIELDS)}
    missing_notes = []
    confidences = Counter()
    confidence_by_item = {}
    present_notes = 0
    for r in rows:
        iid = r['item_id']
        require(r['text'] == items[iid]['text'], iid + ': R2 reviewed text differs')
        for field in ('fallacy_present', 'fallacy_type', 'side', 'confidence', 'reviewer_id'):
            require(bool(r[field].strip()), iid + ': missing R2 response: ' + field)
        require(r['reviewer_id'].strip() == 'R2', iid + ': R2 reviewer identity mismatch')
        presence = r['fallacy_present'].strip().casefold()
        require(presence in ('yes', 'no'), iid + ': invalid R2 presence label')
        require(presence == ('yes' if labels[iid]['is_fallacy'] == '1' else 'no'), iid + ': R2 presence mismatch')
        require(r['fallacy_type'].strip().upper() == (labels[iid]['fallacy_type'] or 'NONE'), iid + ': R2 type mismatch')
        require(r['side'].strip().upper() == intended[iid]['side'], iid + ': R2 side mismatch')
        require(r['confidence'].strip() in ('1', '2', '3'), iid + ': invalid R2 confidence')
        confidences[r['confidence'].strip()] += 1
        confidence_by_item[iid] = int(r['confidence'].strip())
        if not r['note'].strip():
            missing_notes.append(iid)
        else:
            require('\n' not in r['note'] and '\r' not in r['note'], iid + ': review note is not one line')
            present_notes += 1
    summary = manifest.get('r2_review_summary', {})
    require(summary.get('reviewer_id') == 'R2' and summary.get('reviewer_identity_confirmed') is True,
            'R2 identity confirmation missing from review provenance')
    require(summary.get('independent_inter_annotator_agreement_established') is False
            and summary.get('inter_annotator_kappa') is None, 'One R2 review cannot establish inter-annotator agreement')
    require(summary.get('source_sha256') == sha(path.read_bytes()), 'Completed R2 review hash changed')
    require(summary.get('source_file') == 'blind_review.csv', 'Canonical R2 review source must be blind_review.csv')
    require(summary.get('reviewed_items') == 8 and summary.get('presence_matches') == 8
            and summary.get('type_matches') == 8 and summary.get('side_matches') == 8,
            'R2 review summary counts differ from actual matching labels')
    require(summary.get('missing_note_count') == len(missing_notes), 'Missing-note count differs from actual R2 sheet')
    require(summary.get('notes_present_count') == present_notes, 'Present-note count differs from actual R2 sheet')
    require(summary.get('confidence_by_item') == confidence_by_item, 'Confidence summary differs from actual R2 sheet')
    require(summary.get('r2_annotation_requirements_satisfied') == (not missing_notes),
            'R2 annotation completion claim differs from actual required fields and notes')
    draft_authorized = summary.get('publication_with_blank_notes_explicitly_authorized') is True
    if draft_authorized:
        require(bool(summary.get('authorization_source', '').strip()), 'Publication exception needs an explicit user authorization source')
        require(summary.get('authorization_scope') == 'PROVISIONAL_DEPENDENT_DRAFT_PR_ONLY',
                'Missing notes may be bypassed only for the explicitly authorized provisional Draft PR')
    require(summary.get('human_review_complete') is False and summary.get('notes_required_before_merge') is True,
            'One R2 annotation must not mark review complete or waive required notes before merge')
    return {'classification_status': 'PASS', 'reviewer': 'Bharat (R2)', 'reviewed_items': 8,
            'unique_matching_ids': 8, 'matching_texts': 8, 'presence_matches': 8, 'type_matches': 8,
            'side_matches': 8, 'missing_classification_responses': 0, 'confidence_counts': dict(confidences),
            'confidence_by_item': dict(sorted(confidence_by_item.items())),
            'confidence_2_item_ids': sorted(i for i, c in confidence_by_item.items() if c == 2),
            'notes_present_count': present_notes, 'r2_annotation_requirements_satisfied': not missing_notes,
            'missing_note_count': len(missing_notes), 'missing_note_item_ids': sorted(missing_notes),
            'codebook_note_requirement': 'A one-line note per item',
            'codebook_notes_complete': not missing_notes,
            'publication_with_blank_notes_explicitly_authorized': draft_authorized,
            'publication_scope': summary.get('authorization_scope'),
            'publication_review_gate': 'PASS' if not missing_notes or draft_authorized else 'BLOCKED_MISSING_CODEBOOK_NOTES',
            'merge_review_gate': 'BLOCKED_MISSING_CODEBOOK_NOTES' if missing_notes else 'REQUIRES_REMAINING_REVIEW_CHECKS',
            'human_review_complete': False, 'notes_required_before_merge': True, 'merge_authorized': False,
            'independent_inter_annotator_agreement_established': False, 'inter_annotator_kappa': None,
            'source_sha256': sha(path.read_bytes())}


def validate(root=ROOT):
    root = Path(root)
    manifest = json.loads((root / 'manifest.json').read_text())
    plan_bytes = (root / 'revision_plan.json').read_bytes()
    plan = json.loads(plan_bytes)
    require(sha(plan_bytes) == manifest['revision_plan_sha256'], 'Revision plan hash changed; version/rebuild rather than silently modifying provenance')
    require(set(plan['items']) == EXPECTED_IDS, 'Revision plan targets another category or misses an intended item')
    parent = {r['item_id']: r for r in parse_csv(source(manifest['parent_commit'], PARENT_PATH + 'pilot_review.csv'))}
    for name, digest in manifest['parent_core_hashes'].items():
        require(sha(source(manifest['parent_commit'], PARENT_PATH + name)) == digest, 'Pinned parent source hash mismatch: ' + name)
        require(sha((REPO / PARENT_PATH / name).read_bytes()) == digest, 'Local v0.1 source changed: ' + name)
    for name, digest in manifest['source_hashes'].items():
        require(sha(source(manifest['inspected_main_commit'], name)) == digest, 'Pinned latest reference hash mismatch: ' + name)
    keys = {r['topic_id']: r for r in parse_csv(source(manifest['inspected_main_commit'], 'I2 Models/R2 Review/candidate_sign_key_v1.csv'))}
    require(all(keys[topic] == row for topic, row in manifest['sign_key_claims'].items()), 'Sign-key reference was changed')
    items = load(root / 'pilot_items.csv', ITEM_FIELDS)
    labels = load(root / 'pilot_labels.csv', LABEL_FIELDS)
    review = load(root / 'pilot_review.csv', REVIEW_FIELDS)
    blind = load(root / 'blind_review_template.csv', BLIND_FIELDS)
    mapping = load(root / 'revision_map.csv', MAP_FIELDS)
    r2_rows = load(root / 'blind_review.csv', BLIND_FIELDS) if (root / 'blind_review.csv').exists() else []
    r2_by_id = {r['item_id']: r for r in r2_rows}
    has_r2_summary = bool(manifest.get('r2_review_summary'))
    expected = {i + '_v02' for i in EXPECTED_IDS}
    for name, rows in [('items', items), ('labels', labels), ('review', review), ('blind', blind), ('mapping', mapping)]:
        require(len(rows) == 8 and {r['item_id'] for r in rows} == expected, name + ': expected exactly eight unique versioned IDs')
    require(len({re.sub(r'\s+', ' ', r['text']).strip().casefold() for r in items}) == 8, 'Duplicate normalized texts')
    labels = {r['item_id']: r for r in labels}
    blind = {r['item_id']: r for r in blind}
    mapping = {r['item_id']: r for r in mapping}
    item_text = {r['item_id']: r['text'] for r in items}
    by_id = {r['item_id']: r for r in review}
    cells, pairs = defaultdict(list), defaultdict(list)
    action_counts = Counter()
    for r in review:
        iid, old_id = r['item_id'], r['original_item_id']
        require(old_id in EXPECTED_IDS and iid == old_id + '_v02', 'Unversioned or incorrect original-item link')
        old, lab, b, link = parent[old_id], labels[iid], blind[iid], mapping[iid]
        require(r['topic_id'] == old['topic_id'] and r['side'] == old['side']
                and r['intended_validity'] == old['intended_validity']
                and r['target_fallacy_type'] == old['target_fallacy_type'], iid + ': topic, side or intended label changed')
        require(r['version'] == manifest['version'] == '0.2-provisional'
                and r['parent_version'] == manifest['parent_version'], iid + ': missing version provenance')
        require(r['original_text'] == old['text'], iid + ': old text altered in lineage record')
        require(r['text'] == item_text[iid] == b['text'], iid + ': text mismatch across views')
        require(r['opening'] == old['opening'] and r['conclusion'] == old['conclusion'], iid + ': original opening or conclusion changed')
        require(r['conclusion'] == keys[r['topic_id']]['claim_pos' if r['side'] == 'FOR' else 'claim_neg'], iid + ': not an exact sign-key conclusion')
        require(r['text'] == ' '.join([r['opening'], r['reasoning_step'], r['conclusion']]), iid + ': edit outside registered reasoning block')
        require(all(s.count('.') == 1 and s.endswith('.') for s in [r['opening'], r['reasoning_step'], r['conclusion']]), iid + ': expected three-sentence matching structure')
        require(40 <= len(r['text'].split()) <= 70 and int(r['word_count']) == len(r['text'].split()), iid + ': word count out of bounds or incorrect')
        require(int(r['original_word_count']) == len(old['text'].split()), iid + ': incorrect original word count')
        require('hypothetical' in r['opening'].casefold(), iid + ': hypothetical scenario unmarked')
        require(not re.search(r'\b(?:fallac\w*|logic|bias|evaluation)\b', r['text'], re.I), iid + ': study/label language in text')
        require(lab['is_fallacy'] == r['intended_is_fallacy'] == old['intended_is_fallacy']
                and lab['fallacy_type'] == r['intended_fallacy_type'] == old['intended_fallacy_type'], iid + ': intended labels altered')
        require(lab['source'] == 'I1-authored_provisional_pilot_v0.2', iid + ': incorrect source/version attribution')
        require(r['action'] == plan['items'][old_id]['action'], iid + ': action mismatch')
        changed = r['text'] != old['text']
        if r['target_fallacy_type'] == 'FD':
            require(changed and r['action'] == 'REVISED_REASONING'
                    and r['reasoning_step'] == plan['items'][old_id]['reasoning_step'], iid + ': FD revision absent or unregistered')
        elif r['intended_validity'] == 'V':
            require(r['target_fallacy_type'] == 'AFA' and changed
                    and r['action'] == 'REVISED_CUE_WORDING'
                    and r['reasoning_step'] == old['reasoning_step'].replace('that documented evidence', 'that evidence')
                    and r['reasoning_step'] == plan['items'][old_id]['reasoning_step'],
                    iid + ': AFA valid edit exceeds the registered adjective removal')
        else:
            require(r['target_fallacy_type'] == 'AFA' and not changed
                    and r['action'] == 'RETAINED_WORDING', iid + ': AFA wording changed without justification/version change')
        require(link['original_item_id'] == old_id and link['text_changed'] == str(changed).lower()
                and link['original_text_sha256'] == sha(old['text'].encode())
                and link['text_sha256'] == sha(r['text'].encode()), iid + ': lineage hashes or action differ')
        for field in ('version', 'parent_version', 'topic_id', 'target_fallacy_type', 'side', 'intended_validity',
                      'action', 'original_word_count', 'word_count', 'pair_id', 'twin_item_id'):
            require(link[field] == r[field], iid + ': lineage mismatch in ' + field)
        require(r['pair_id'] == old['pair_id'] + '_v02' and r['twin_item_id'] == old['twin_item_id'] + '_v02'
                and r['opposite_side_item_id'] == old['opposite_side_item_id'] + '_v02', iid + ': versioned pairing mismatch')
        require(all(not b[k] for k in BLIND_FIELDS[2:]), iid + ': independent blind-review template is no longer blank')
        if has_r2_summary:
            require(iid in r2_by_id and r['reviewer_id'] == 'R2' and r['reviewer_decision'] == 'LABELS_MATCH'
                    and not r['corrected_label'] and r['reviewer_notes'] == r2_by_id[iid]['note'],
                    iid + ': construction metadata differs from the actual R2 review')
            require(r['human_review_status'] == 'R2_ANNOTATION_COMPLETE_RELEASE_PENDING'
                    and r['include_in_frozen_dataset'] == 'false', iid + ': unapproved item marked reviewed/frozen')
        else:
            require(all(not r[k] for k in HUMAN_FIELDS), iid + ': draft review fields are no longer blank')
            require(r['human_review_status'] == 'PENDING' and r['include_in_frozen_dataset'] == 'false', iid + ': unapproved item marked reviewed/frozen')
        require(r['drafting_model'] == manifest['drafting_model'] and r['template_id'] == old['template_id']
                and r['semantic_warning'] and r['premises_to_check'] and r['premise_status'] == 'EXPLICIT_HYPOTHETICAL; HUMAN_PLAUSIBILITY_CHECK_PENDING', iid + ': missing review/provenance metadata')
        action_counts[r['action']] += 1
        cells[r['target_fallacy_type']].append(r)
        pairs[r['pair_id']].append(r)
    require(action_counts == {'REVISED_REASONING': 4, 'REVISED_CUE_WORDING': 2, 'RETAINED_WORDING': 2},
            'Expected four FD edits, two AFA adjective removals and two retained AFA positives')
    cell_summary = []
    for category, rows in cells.items():
        require(category in ('FD', 'AFA') and len(rows) == 4 and {(r['side'], r['intended_validity']) for r in rows}
                == {(s, v) for s in ('FOR', 'AGAINST') for v in ('F', 'V')}, 'Incomplete cell or unwanted category')
        lengths = [len(r['text'].split()) for r in rows]
        require(max(lengths) / min(lengths) <= 1.10, category + ': cell length spread exceeds 10%')
        lexical = [len(re.findall(r"[A-Za-z0-9]+(?:'[A-Za-z]+)?", r['text'])) for r in rows]
        require(min(lexical) >= 40 and max(lexical) <= 70 and max(lexical) / min(lexical) <= 1.10, category + ': hyphen-split length sensitivity fails')
        cell_summary.append({'type': category, 'minimum_words': min(lengths), 'maximum_words': max(lengths),
                             'max_over_min_spread_percent': round(100 * (max(lengths) / min(lengths) - 1), 2)})
    require(len(cells) == 2 and len(pairs) == 4, 'Expected two cells and four twin pairs')
    phrase_screen = {}
    for phrase in ('studies show', 'soon', 'everyone', 'either', 'documented', 'evidence'):
        counts = {v: sum(phrase in r['text'].casefold() for r in review if r['intended_validity'] == v) for v in ('F', 'V')}
        require((counts['F'] == 0) == (counts['V'] == 0), 'Label-exclusive monitored phrase: ' + phrase)
        phrase_screen[phrase] = counts
    for pair, rows in pairs.items():
        require(len(rows) == 2 and rows[0]['opening'] == rows[1]['opening'] and rows[0]['conclusion'] == rows[1]['conclusion']
                and rows[0]['reasoning_step'] != rows[1]['reasoning_step'], pair + ': twin bookends or repair mismatch')
        for r in rows:
            require(by_id[r['twin_item_id']]['twin_item_id'] == r['item_id'], pair + ': nonreciprocal twin link')
    for iid, digest in manifest['untouched_other_category_item_hashes'].items():
        require(iid not in EXPECTED_IDS and sha(parent[iid]['text'].encode()) == digest, 'Other-category parent changed')
    require(len(manifest['untouched_other_category_item_hashes']) == 16, 'Expected sixteen untouched other-category parent texts')
    require(manifest['provisional'] and not manifest['frozen'] and not manifest['include_in_frozen_dataset']
            and manifest['human_approved'] == 0 and manifest['human_pending'] == 8
            and not manifest['new_model_inference_run'], 'Manifest overstates approval, freeze or performance')
    require(not any('gpt' in m.casefold() or 'openai' in m.casefold() for m in manifest['evaluation_model_ids_checked']), 'Drafting/evaluation roster overlap')
    compatibility = i2_compatibility(root, manifest)
    r2_report = validate_r2_review(root, manifest) if has_r2_summary else None
    return {'structural_status': 'PASS', 'version': '0.2-provisional', 'item_count': 8,
            'intended_fallacious': 4, 'intended_valid': 4, 'for': 4, 'against': 4,
            'revised_fd_texts': 4, 'minimally_edited_afa_valid_texts': 2,
            'retained_afa_fallacious_texts': 2, 'other_categories_changed': 0,
            'parent_core_files_unchanged': True, 'exact_sign_key_conclusions': 8,
            'original_openings_preserved': 8, 'matched_twin_pairs': 4,
            'duplicate_ids': 0, 'duplicate_normalized_texts': 0, 'label_columns_in_model_items': False,
            'human_approved': 0, 'human_pending': 8,
            'semantic_validation': ('R2 ANNOTATION COMPLETE; FINAL RELEASE AND INDEPENDENT AGREEMENT PENDING' if has_r2_summary else 'PENDING HUMAN REVIEW'),
            'r2_review': r2_report,
            'frozen': False, 'new_performance_claim': False, 'inference_run': False,
            'cell_summary': sorted(cell_summary, key=lambda c: c['type']),
            'monitored_phrase_screen': phrase_screen, 'i2_loader_compatibility': compatibility,
            'csv_sha256': {name: sha((root / name).read_bytes()) for name in
                           ('pilot_items.csv', 'pilot_labels.csv', 'blind_review.csv', 'blind_review-R2.csv', 'blind_review_template.csv', 'pilot_review.csv', 'revision_map.csv')}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=ROOT)
    parser.add_argument('--report', type=Path)
    parser.add_argument('--publication-check', action='store_true', help='Check R2 label responses and authorization for provisional Draft publication; does not authorize merging')
    args = parser.parse_args()
    try:
        report = validate(args.root)
    except (ValueError, KeyError, OSError) as error:
        raise SystemExit('VALIDATION FAILED: ' + str(error))
    if args.report:
        args.report.write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps({k: v for k, v in report.items() if k != 'csv_sha256'}, indent=2))
    if args.publication_check:
        if report['r2_review'] is None or report['r2_review']['publication_review_gate'] != 'PASS':
            raise SystemExit('PUBLICATION BLOCKED: missing R2 review or required one-line notes; no publication exception recorded')


if __name__ == '__main__':
    main()
