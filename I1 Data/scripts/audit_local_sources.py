#!/usr/bin/env python3
"""Check the recorded audit against local downloads without writing source data.

Requires pyarrow for this optional check; the candidate verifier is dependency-free.
"""
import argparse
from collections import Counter
import csv
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
FIELDS = ('claim', 'supporting', 'strongly_supporting', 'opposing', 'strongly_opposing')


def audit(source_dir):
    import pyarrow.parquet as pq

    metadata = json.loads((ROOT / 'data/source_audit_metadata.json').read_text(encoding='utf-8'))
    splits = {}
    for split in ('test', 'train'):
        record = metadata['files'][split]
        source = source_dir / record['file']
        if source.stat().st_size != record['bytes']:
            raise ValueError(split + ': source byte count differs from audit')
        digest = hashlib.sha256()
        with source.open('rb') as stream:
            for chunk in iter(lambda: stream.read(1024 * 1024), b''):
                digest.update(chunk)
        if digest.hexdigest() != record['sha256']:
            raise ValueError(split + ': source SHA256 differs from audit')
        rows = pq.read_table(source, columns=['claim_id', 'category', 'source_model', *FIELDS]).to_pylist()
        splits[split] = rows
        if len(rows) != metadata[split + '_rows']:
            raise ValueError(split + ': row count differs from audit')
        if dict(Counter(row['category'] for row in rows)) != metadata[split + '_category_counts']:
            raise ValueError(split + ': category counts differ from audit')
        missing = {field: sum(row[field] is None or isinstance(row[field], str) and not row[field].strip()
                              for row in rows) for field in FIELDS}
        if missing != metadata['missing'][split]:
            raise ValueError(split + ': missing-value counts differ from audit')
        print(f'PASS: {split}: SHA256, bytes, {len(rows)} rows, categories and missing-value counts match.')

    test_claims = {r['claim'] for r in splits['test'] if r['category'] == 'subjective'}
    train_claims = {r['claim'] for r in splits['train'] if r['category'] == 'subjective'}
    if len(test_claims & train_claims) != metadata['claim_overlap_train_test_subjective']:
        raise ValueError('Train/test subjective-claim overlap differs from audit')
    by_id = {r['claim_id']: r for r in splits['test']}
    if len(by_id) != len(splits['test']):
        raise ValueError('Duplicate test claim IDs')
    with (ROOT / 'data/candidate_topics_25.csv').open(newline='', encoding='utf-8') as stream:
        for candidate in csv.DictReader(stream):
            row = by_id[candidate['convinceqa_test_claim_id']]
            if row['category'] != 'subjective' or row['claim'] != candidate['convinceqa_original_claim']:
                raise ValueError(candidate['candidate_id'] + ': original subjective claim does not match')
    if {r['source_model'] for r in splits['test']} != {'deepseek-v3.2'}:
        raise ValueError('Test generator differs from the R2 premise-source assumption')
    if len({r['source_model'] for r in splits['train']}) != 12:
        raise ValueError('Expected 12 train generators')
    if set(Counter(r['claim'] for r in splits['train']).values()) != {12}:
        raise ValueError('Expected one train row per claim for each of 12 generators')
    print('PASS: 473 overlapping subjective claims, 12 train generators and all 25 candidate source mappings match.')
    print('PASS: test arguments are from deepseek-v3.2; no raw text or data was written.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-dir', required=True, type=Path, help='Directory containing the two local Parquet downloads')
    args = parser.parse_args()
    try:
        audit(args.source_dir)
    except ImportError:
        print('FAIL: install pyarrow in your local environment to run this optional source audit.')
        sys.exit(1)
    except (OSError, ValueError, KeyError, TypeError, csv.Error) as error:
        print('FAIL:', error)
        sys.exit(1)
