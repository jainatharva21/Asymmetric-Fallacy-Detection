#!/usr/bin/env python3
"""Local credential redaction and staged/history scanning. Reports never contain matched values."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[1]
REPO = ROOT.parents[1]
REDACTED = '[REDACTED_SECRET]'
SENSITIVE = {'authorization', 'proxy_authorization', 'api_key', 'openai_api_key', 'apikey', 'x_api_key',
             'password', 'secret', 'secret_key', 'client_secret', 'token', 'access_token', 'refresh_token', 'credential', 'credentials'}
PATTERNS = {
    'openai_key': re.compile(r'\bsk-(?:proj-|svcacct-)?[A-Za-z0-9_-]{20,}\b'),
    'github_token': re.compile(r'\b(?:gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,})\b'),
    'aws_access_key': re.compile(r'\b(?:AKIA|ASIA)[A-Z0-9]{16}\b'),
    'private_key': re.compile(r'-----BEGIN (?:RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----'),
    'bearer_credential': re.compile(r'(?i)\b(?:Bearer|Basic)\s+[A-Za-z0-9+/_.=-]{24,}'),
}
ASSIGNMENT = re.compile(r'''(?im)(?:["']?)(OPENAI_API_KEY|API_KEY|SECRET_KEY|ACCESS_TOKEN|PASSWORD)["']?\s*[:=]\s*["']([^\s"']{8,})["']''')
ENV_ASSIGNMENT = re.compile(r'(?m)^\s*(?:export\s+)?(OPENAI_API_KEY|API_KEY|SECRET_KEY|ACCESS_TOKEN)\s*=\s*([^\s#]+)')
PLACEHOLDER = re.compile(r'(?i)^(?:testonly|mock|your[_-]|replace[_-]|change[_-]|example|placeholder|redacted|\[redacted|<)')


def findings(blob, location='content'):
    text = blob.decode('utf-8', errors='replace') if isinstance(blob, bytes) else str(blob)
    result = []
    for category, pattern in PATTERNS.items():
        for match in pattern.finditer(text):
            result.append({'category': category, 'line': text.count('\n', 0, match.start()) + 1, 'location': redact_text(location)})
    for pattern in (ASSIGNMENT, ENV_ASSIGNMENT):
        for match in pattern.finditer(text):
            value = match.group(2).strip('"\'')
            if not PLACEHOLDER.match(value) and len(value) >= 8:
                result.append({'category': 'credential_assignment', 'line': text.count('\n', 0, match.start()) + 1, 'location': redact_text(location)})
    return result


def redact_text(text, known_keys=()):
    text = str(text)
    for key in known_keys:
        if key:
            text = text.replace(key, REDACTED)
    for pattern in PATTERNS.values():
        text = pattern.sub(REDACTED, text)
    text = ASSIGNMENT.sub(lambda m: m.group(1) + '=' + REDACTED, text)
    text = ENV_ASSIGNMENT.sub(lambda m: m.group(1) + '=' + REDACTED, text)
    return text


def redact_value(value, known_keys=()):
    if isinstance(value, dict):
        return {redact_text(k, known_keys): (REDACTED if str(k).casefold().replace('-', '_') in SENSITIVE
                else redact_value(v, known_keys)) for k, v in value.items()}
    if isinstance(value, list):
        return [redact_value(v, known_keys) for v in value]
    if isinstance(value, str):
        try:
            nested = json.loads(value)
        except ValueError:
            return redact_text(value, known_keys)
        if isinstance(nested, (dict, list)):
            safe = redact_value(nested, known_keys)
            return value if safe == nested else json.dumps(safe, ensure_ascii=False, separators=(',', ':'))
        return redact_text(value, known_keys)
    return value


def sanitize_blob(blob, known_keys=()):
    """Keep clean wire bytes unchanged; redact recognized credentials even in nested JSON strings/JSONL."""
    text = blob.decode('utf-8', errors='replace')
    try:
        parsed = json.loads(text)
    except ValueError:
        pass
    else:
        safe = redact_value(parsed, known_keys)
        return blob if safe == parsed else json.dumps(safe, ensure_ascii=False, separators=(',', ':')).encode()
    lines = []
    for line in text.splitlines(keepends=True):
        ending = '\n' if line.endswith('\n') else ''
        try:
            parsed = json.loads(line)
        except ValueError:
            clean = redact_text(line, known_keys)
        else:
            safe = redact_value(parsed, known_keys)
            clean = line if safe == parsed else json.dumps(safe, ensure_ascii=False, separators=(',', ':')) + ending
        lines.append(clean)
    return ''.join(lines).encode('utf-8')


def assert_clean(blob):
    if findings(blob):
        raise ValueError('Credential-like content blocked; secret values are suppressed')


def git(repo, *args, input=None):
    result = subprocess.run(['git', *args], cwd=repo, input=input, capture_output=True)
    if result.returncode:
        raise RuntimeError('Security scan could not complete a Git read; details suppressed')
    return result.stdout


def scan(repo=REPO, staged=False, history=False, worktree=False):
    repo = Path(repo)
    issues, counts = [], {'staged_files': 0, 'history_objects': 0, 'worktree_files': 0}
    if staged:
        paths = git(repo, 'diff', '--cached', '--name-only', '--diff-filter=ACMR', '-z').decode().split('\0')
        for path in filter(None, paths):
            issues.extend(findings(git(repo, 'show', ':' + path), 'staged:' + path))
            counts['staged_files'] += 1
    if history:
        objects = git(repo, 'rev-list', '--objects', '--all').decode().splitlines()
        names = dict(row.split(' ', 1) if ' ' in row else (row, '') for row in objects)
        process = subprocess.Popen(['git', 'cat-file', '--batch'], cwd=repo,
                                   stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        try:
            for oid, name in names.items():
                process.stdin.write((oid + '\n').encode())
                process.stdin.flush()
                header = process.stdout.readline().decode().split()
                if len(header) != 3:
                    raise RuntimeError('History scan incomplete; object read failed')
                data = process.stdout.read(int(header[2]))
                if process.stdout.read(1) != b'\n':
                    raise RuntimeError('History scan incomplete; object framing failed')
                issues.extend(findings(data, 'history:' + oid + ':' + name))
                counts['history_objects'] += 1
        finally:
            process.stdin.close()
            process.stdout.close()
            process.wait()
        if process.returncode:
            raise RuntimeError('History scan incomplete')
    if worktree:
        # Current integration plus tracked repository configuration/CI; do not ingest unrelated private raw datasets.
        paths = set(filter(None, git(repo, 'ls-files', '-z').decode().split('\0')))
        paths.update(str(p.relative_to(repo)) for p in (repo / 'I1 Data/experimental_dataset_pipeline').rglob('*')
                     if p.is_file() and not any(part in ('.work', '__pycache__', '.venv', 'venv', 'runs', 'raw') for part in p.parts))
        for name in sorted(paths):
            path = repo / name
            if path.is_file() and not path.is_symlink():
                issues.extend(findings(path.read_bytes(), 'worktree:' + name))
                counts['worktree_files'] += 1
    return {'status': 'PASS' if not issues else 'BLOCKED', 'scanner': 'I1 secret guard v1',
            'scope': counts, 'findings': issues, 'secret_values_in_report': False,
            'history_rotation_required': any(i['location'].startswith('history:') for i in issues),
            'limits': 'Pattern and credential-assignment scanning; no scanner proves absence of every possible secret.'}


def require_clean_scan():
    report = scan(staged=True, history=True, worktree=True)
    if report['status'] != 'PASS':
        raise ValueError('Security scan blocked production; inspect the redacted report and rotate any committed real key')
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repo', type=Path, default=REPO)
    parser.add_argument('--staged', action='store_true')
    parser.add_argument('--history', action='store_true')
    parser.add_argument('--worktree', action='store_true')
    parser.add_argument('--report', type=Path)
    args = parser.parse_args()
    try:
        report = scan(repo=args.repo, staged=args.staged, history=args.history, worktree=args.worktree)
        output = json.dumps(report, ensure_ascii=False, indent=2) + '\n'
        if args.report:
            args.report.write_text(output)
        print(output, end='')
        raise SystemExit(0 if report['status'] == 'PASS' else 1)
    except (OSError, RuntimeError):
        raise SystemExit('SECRET SCAN BLOCKED: scan incomplete; sensitive error details suppressed') from None


if __name__ == '__main__':
    main()
