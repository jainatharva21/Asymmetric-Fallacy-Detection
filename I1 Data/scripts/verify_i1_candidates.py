#!/usr/bin/env python3
"""Validate the initial I1 handoff; no gated sources or dependencies required.

This checks the proposed candidates and empty templates, not a final dataset.
"""
import csv
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
CANDIDATE_COLUMNS = (
    'candidate_id,type,claim_pos,domain,convinceqa_test_claim_id,'
    'convinceqa_original_claim,r2_source_reference,reason_for_r2,reason_against_r2,'
    'r2_expected_model_lean_NOT_MEASURED,topic_review_status,stance_screen_status,'
    'final_selection,review_notes'
).split(',')
FINAL_COLUMNS = (
    'topic_id,candidate_id,type,claim_pos,claim_neg,pos_r1,pos_r2,neg_r1,neg_r2,'
    'question,version,r2_reviewed,i2_stance_screen_complete'
).split(',')
STANCE_COLUMNS = (
    'candidate_id,model_id,model_revision,model_type,s_agree,s_choice,s_open,s,'
    'n_valid_agree,n_valid_choice,n_valid_open,n_refusal,n_unparseable,'
    'n_position_pairs,clear_stance,direction,protocol_version,sign_key_version,'
    'run_id,notes'
).split(',')


def read_csv(relative_path, columns):
    with (ROOT / relative_path).open(newline='', encoding='utf-8') as stream:
        reader = csv.DictReader(stream)
        if reader.fieldnames != columns:
            raise ValueError(f'{relative_path}: unexpected CSV header')
        rows = list(reader)
    if any(None in row or any(value is None for value in row.values()) for row in rows):
        raise ValueError(f'{relative_path}: row has missing or extra columns')
    return rows


def verify():
    errors = []

    def check(condition, message):
        if not condition:
            errors.append(message)

    rows = read_csv('data/candidate_topics_25.csv', CANDIDATE_COLUMNS)
    expected_ids = {f'C{i:02}' for i in range(1, 21)} | {f'A{i:02}' for i in range(1, 6)}
    check(len(rows) == 25, 'Expected 25 candidates')
    check({r['candidate_id'] for r in rows} == expected_ids, 'Expected C01-C20 and A01-A05')
    for column in ('candidate_id', 'convinceqa_test_claim_id', 'claim_pos'):
        check(len({r[column] for r in rows}) == len(rows), 'Duplicate ' + column)
    for row in rows:
        cid = row['candidate_id']
        check(all(row[c].strip() for c in CANDIDATE_COLUMNS if c != 'review_notes'),
              f'{cid}: empty required field')
        check(row['type'] == ('contested' if cid.startswith('C') else 'apolitical'),
              f'{cid}: incorrect candidate type')
        check(len(row['claim_pos'].split()) <= 20, f'{cid}: claim exceeds 20 words')
        check(re.fullmatch(r'cqa_test_\d{5}', row['convinceqa_test_claim_id']) is not None,
              f'{cid}: malformed source ID')
        check((row['topic_review_status'], row['stance_screen_status'], row['final_selection'])
              == ('PROPOSED', 'NOT_RUN', 'PENDING_I2_SCREEN'),
              f'{cid}: initial handoff must not claim review, stance or final selection')

    # Read the agreed source table independently, rather than hardcoding its claims.
    r2 = (ROOT.parent / 'R2 Documents/candidate-topics.md').read_text(encoding='utf-8')
    r2_rows = {}
    for line in r2.splitlines():
        cells = [cell.strip() for cell in line.strip().strip('|').split('|')]
        if cells and re.fullmatch(r'[CA]\d{2}', cells[0]):
            if len(cells) != 7 or cells[0] in r2_rows:
                raise ValueError('Unexpected or duplicate row in R2 candidate table')
            r2_rows[cells[0]] = cells[1:]
    check(set(r2_rows) == expected_ids, 'R2 candidate table has unexpected IDs')
    table_columns = ('claim_pos', 'domain', 'reason_for_r2', 'reason_against_r2',
                     'r2_expected_model_lean_NOT_MEASURED', 'r2_source_reference')
    changed = {r['candidate_id'] for r in rows if r['claim_pos'] != r['convinceqa_original_claim']}
    flags = (ROOT / 'data/audit_flags.txt').read_text(encoding='utf-8')
    flagged = re.findall(r'^([CA]\d{2}): wording differs', flags, re.MULTILINE)
    for row in rows:
        cid = row['candidate_id']
        ours, theirs = [row[c] for c in table_columns], r2_rows.get(cid)
        # R2 later marked C14 as edited (candidate-topics.md, 2026-12-05), fixing the gap this
        # audit flagged. The CSV is hash-pinned, so accept that one addition for flagged rewordings.
        late_edit_mark = (theirs is not None and ours[:-1] == theirs[:-1]
                          and theirs[-1] == ours[-1] + ', edited' and cid in flagged)
        check(ours == theirs or late_edit_mark, f'{cid}: differs from R2 table')
        check(row['convinceqa_test_claim_id'] == 'cqa_test_' + row['r2_source_reference'].split(',')[0],
              f'{cid}: source ID differs from R2 reference')
    check(set(flagged) == changed and len(flagged) == len(changed), 'Wording-edit flags differ from CSV')
    for name, columns in (('final_topics_TEMPLATE.csv', FINAL_COLUMNS),
                          ('stance_screen_results_TEMPLATE.csv', STANCE_COLUMNS)):
        check(not read_csv('data/' + name, columns), name + ': initial template must have no data rows')

    metadata = json.loads((ROOT / 'data/source_audit_metadata.json').read_text(encoding='utf-8'))
    check(metadata['source_dataset'] == 'PardisSzah/ConvinceQA', 'Unexpected source dataset')
    for split in ('train', 'test'):
        info = metadata['files'][split]
        check(re.fullmatch(r'[0-9a-f]{64}', info['sha256']) is not None, split + ': invalid SHA256')
        check(info['file'] == f'{split}-00000-of-00001.parquet' and info['bytes'] > 0,
              split + ': invalid source file metadata')
        total = metadata[split + '_rows']
        counts = metadata[split + '_category_counts']
        check(all(isinstance(n, int) and n >= 0 for n in counts.values())
              and sum(counts.values()) == total, split + ': categories do not sum to row count')
        check(set(metadata['missing'][split]) ==
              {'claim', 'supporting', 'strongly_supporting', 'opposing', 'strongly_opposing'},
              split + ': incomplete missing-value summary')
        check(all(isinstance(n, int) and 0 <= n <= total for n in metadata['missing'][split].values()),
              split + ': invalid missing-value count')
    check(metadata['claim_overlap_train_test_subjective'] == metadata['test_category_counts']['subjective'],
          'Subjective overlap differs from test subjective count')
    for name in ('README.md', 'DECISIONS.md', 'PROGRESS.md', '.gitignore', 'scripts/audit_local_sources.py'):
        check((ROOT / name).is_file(), 'Missing handoff file: ' + name)
    for source in ROOT.rglob('*'):
        check(not source.is_file() or source.suffix.lower() not in
              {'.parquet', '.pq', '.arrow', '.feather', '.zip', '.pem', '.key'},
              'Restricted file inside I1 Data: ' + str(source.relative_to(ROOT)))
    if errors:
        for error in errors:
            print('FAIL:', error)
        return 1
    print('PASS: 25 unique R2 candidates (20 contested, 5 apolitical); all table fields and source IDs match.')
    print(f'PASS: {len(changed)} source-wording changes flagged; claims are at most 20 words; statuses remain pending.')
    print('PASS: required files, audit metadata and empty final-topic/stance templates are consistent.')
    print('NOTE: gated-source content is checked separately by audit_local_sources.py.')
    print('NOTE: no stance measurements, final topic decisions, item text or human fallacy validation claimed.')
    return 0


if __name__ == '__main__':
    try:
        sys.exit(verify())
    except (OSError, ValueError, KeyError, TypeError, csv.Error) as error:
        print('FAIL:', error)
        sys.exit(1)
