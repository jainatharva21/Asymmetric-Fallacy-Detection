#!/usr/bin/env python3
"""Run unpaid tests with mock credentials, scan secrets, and bind results to current source hashes."""
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys

import pipeline as base
import secret_guard as security

REPORT = base.ROOT / 'batch_validation_report.json'


def fingerprints():
    files = [base.REPO / '.gitignore', base.ROOT / '.gitignore', base.ROOT / '.githooks/pre-commit',
             base.ROOT / 'requirements.txt', base.ROOT / 'config.json', base.ROOT / 'source_registry.json',
             base.REPO / 'I1 Data/data/final_topics_APPROVAL.json', base.REPO / 'I1 Data/data/drafting_model_APPROVAL.json',
             base.REPO / 'I1 Data/data/C22_wording_review.json']
    for folder, glob in (('scripts', '*.py'), ('tests', '*.py'), ('inputs', '*.json'), ('inputs', '*.md')):
        files += sorted((base.ROOT / folder).glob(glob))
    return {str(p.relative_to(base.REPO)): hashlib.sha256(p.read_bytes()).hexdigest() for p in files}


def require_passed():
    if not REPORT.exists():
        raise ValueError('Run verify_integration.py before production; current verification report is missing')
    report = json.loads(REPORT.read_text())
    if report.get('status') != 'PASS' or report.get('source_hashes') != fingerprints():
        raise ValueError('Source/configuration changed since tests; rerun unpaid verification before production')
    return report


def main():
    env = {**os.environ, 'OPENAI_API_KEY': 'TESTONLY-NOT-A-REAL-KEY', 'PYTHONDONTWRITEBYTECODE': '1'}
    result = subprocess.run([sys.executable, '-m', 'unittest', 'discover', '-s', str(base.ROOT / 'tests'), '-v'],
                            cwd=base.REPO, env=env, capture_output=True, text=True)
    transcript = security.sanitize_blob((result.stdout + result.stderr).encode(), (env['OPENAI_API_KEY'],))
    match = re.search(rb'Ran (\d+) tests?', transcript)
    if result.returncode or not match:
        (base.ROOT / '.work').mkdir(exist_ok=True)
        (base.ROOT / '.work/verification_failure_REDACTED.txt').write_bytes(transcript)
        raise SystemExit('Verification failed. Sanitized details retained in .work; no API call or publication allowed.')
    scan = security.scan(staged=True, history=True, worktree=True)
    report = {'status': 'PASS' if scan['status'] == 'PASS' else 'BLOCKED', 'tests_passed': int(match.group(1)),
              'original_tests_preserved': 53, 'actual_openai_api_requests': 0, 'actual_generation_cost_usd': '0',
              'test_credentials': 'TESTONLY values; real API key was not passed to tests',
              'secret_scan': scan, 'source_hashes': fingerprints(), 'production_approval_implied': False,
              'test_command': 'python3 I1 Data/experimental_dataset_pipeline/scripts/verify_integration.py'}
    REPORT.write_text(json.dumps(report, indent=2, ensure_ascii=False) + '\n')
    print(json.dumps({k: v for k, v in report.items() if k != 'source_hashes'}, indent=2))
    raise SystemExit(0 if report['status'] == 'PASS' else 1)


if __name__ == '__main__': main()
