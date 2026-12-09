#!/usr/bin/env python3
"""Approval-gated Batch extension to openai_drafting. No API access by default."""
import argparse
from datetime import datetime, timedelta, timezone
from decimal import Decimal
import json
import math
import os
from pathlib import Path
import re
import sqlite3
from types import SimpleNamespace
import urllib.parse
import uuid

import openai_drafting as api
import verify_integration

base, security = api.base, api.security
CONFIG_PATH = base.ROOT / 'inputs/openai_batch_drafting_PROPOSED.json'
POLICY_PATH = base.ROOT / 'inputs/batch_policy_PROPOSED.json'
PROFILE_PATH = base.ROOT / 'inputs/r2_generation_profile_v02.md'
TERMINAL = {'completed', 'expired', 'cancelled', 'failed'}
RETRYABLE_HTTP = {408, 409, 429, 500, 502, 503, 504}
NOT_EXECUTED = {'batch_expired', 'batch_cancelled', 'batch_canceled'}


def policy():
    return json.loads(POLICY_PATH.read_text())


def write_once(path, data):
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    if path.exists():
        base.need(path.read_bytes() == data, 'Existing audit artifact changed; no overwrite permitted')
    else:
        api.private_write(path, data)


def batch_body(request, config, codebook):
    base.need(config['model_id'] == 'gpt-6.2-sol' and config['reasoning'] == {'effort': 'medium'}, 'Model/reasoning changes need a quality comparison and a new approved implementation')
    base.need(config['prompt_version'] == api.prompt_profile.VERSION, 'Batch requires the reviewed compact prompt version')
    body = api.build_payload(request, config, codebook)
    body.pop('service_tier')  # Batch endpoint selects Batch processing; do not request a Standard/Fast tier.
    security.assert_clean(base.canonical(body))
    return body


def cost_projection(body, stage, config):
    profile = api.catalog()['models'][config['model_id']]
    incoming = math.ceil(len(base.canonical(body)) / 3)
    prefix = math.ceil(len(body['input'][0]['content'][0]['text'].encode()) / 3)
    visible, reasoning = (1000, 2000) if stage == 'cells' else (250, 1000)
    standard = ((incoming - prefix) * Decimal(profile['input']) + prefix * Decimal(profile['cache_write_30m'])
                + (visible + reasoning) * Decimal(profile['output'])) / 1000000
    return {'input_tokens_estimate': incoming, 'shared_prefix_tokens_estimate': prefix,
            'visible_output_tokens_estimate': visible, 'reasoning_tokens_estimate': reasoning,
            'standard_usd_estimate': str(standard), 'batch_usd_estimate': str(standard * Decimal('0.5')),
            'batch_reservation_usd': str(api.attempt_reservation(body, profile) * Decimal('0.5'))}


def dry_run():
    config = json.loads(CONFIG_PATH.read_text())
    api.validate_config(config, base.models(base.git_blob('origin/main', 'configs/models.yaml')))
    registry = base.settings()[1]
    codebook = base.git_blob('origin/main', registry['codebook_path']).decode()
    placeholder = ' '.join(['APPROVED_CLAIM_PLACEHOLDER'] * 20) + '.'
    tasks = {}
    for stage, count in (('cells', 4), ('paraphrases', 1)):
        slots = [{'item_id': 'DRYRUN_ONLY_' + str(i), 'side': 'FOR' if i % 2 == 0 else 'AGAINST',
                  'validity': 'F' if i < 2 else 'V', 'target_fallacy_type': 'FD',
                  'expected_conclusion': placeholder, 'paraphrase_of': 'DRYRUN_PARENT' if stage == 'paraphrases' else ''} for i in range(count)]
        request = base.request_record({'request_id': 'DRYRUN_METADATA_ONLY', 'stage': stage, 'slots': slots,
                  'instruction': '', 'source_argument': ' '.join(['PARENT_PLACEHOLDER'] * 70) + '.'})
        tasks[stage] = cost_projection(batch_body(request, config, codebook), stage, config)
    total = lambda key: sum(Decimal(tasks[s][key]) * n for s, n in (('cells', 96), ('paraphrases', 72)))
    standard, batch = total('standard_usd_estimate'), total('batch_usd_estimate')
    legacy = api.estimate(json.loads(api.PROPOSAL_PATH.read_text()))
    cap = Decimal(policy()['max_budget_usd'])
    missing = []
    try:
        base.approval_gate('origin/main', base.settings()[0]['production_approval_path'], registry)
    except (ValueError, KeyError, TypeError):
        missing.append('Committed final 12 contested + 4 apolitical topics, exact sign key and full selection evidence.')
    try:
        api.model_approval_gate('origin/main', api.APPROVAL_PATH, config)
    except (ValueError, KeyError, TypeError, ArithmeticError):
        missing.append('Committed exact Batch configuration, model/account-access, snapshot-limit and budget approval.')
    security_report = security.scan(staged=True, history=True, worktree=True)
    try:
        verification = verify_integration.require_passed()
        validation = {'status': 'PASS', 'tests_passed': verification['tests_passed'], 'source_hashes_match': True}
    except (ValueError, OSError):
        validation = {'status': 'MISSING_OR_STALE', 'source_hashes_match': False}
    return {'mode': 'COUNTS_ONLY_DRY_RUN_NO_TOPIC_SELECTION', 'model_id': config['model_id'], 'revision': config['revision'],
            'snapshot_status': config['snapshot_status'], 'reasoning': config['reasoning'], 'prompt_version': config['prompt_version'],
            'planned_requests': 168, 'planned_jobs': 21, 'requests_per_job': policy()['requests_per_job'],
            'requests_by_stage': {'cells': 96, 'paraphrases': 72}, 'planned_items': 456, 'actually_generated_items': 0,
            'estimated_input_tokens': int(total('input_tokens_estimate')), 'estimated_visible_output_tokens': int(total('visible_output_tokens_estimate')),
            'estimated_reasoning_tokens': int(total('reasoning_tokens_estimate')), 'estimated_total_output_tokens': int(total('visible_output_tokens_estimate') + total('reasoning_tokens_estimate')),
            'per_request_estimates': tasks, 'standard_usd_estimate': str(standard), 'batch_usd_estimate': str(batch),
            'batch_with_25_percent_retry_allowance_usd': str(batch * Decimal('1.25')),
            'batch_discount_savings_usd': str(standard - batch), 'batch_discount_percent': 50,
            'legacy_standard_usd_estimate': legacy['estimated_uncached_usd'],
            'expected_cache_savings_usd': '0', 'cache_savings_assumed': False,
            'maximum_prefix_cache_savings_scenario_usd': str(total('shared_prefix_tokens_estimate') * (Decimal('1.25') - Decimal('0.05')) / 1000000),
            'all_requests_simultaneous_reservation_usd': str(total('batch_reservation_usd')),
            'configured_budget_usd': str(cap), 'warning_at_usd': str(cap * Decimal('0.8')),
            'in_flight_charges_warning': 'A cap blocks new submissions; already submitted requests may still incur charges.',
            'missing_approvals': missing + ['Explicit production command; current task prohibits all API requests.'],
            'production_allowed': False, 'actual_api_calls': 0, 'actual_cost_usd': '0',
            'security_scan': security_report, 'validation': validation,
            'assumptions': ['UTF-8 payload bytes/3 is a planning estimate, not tokenizer measurement.',
                'Dry-run placeholders bound claim length; no final topic list or actual drafting request file is produced.',
                'Medium reasoning: 2000 tokens/cell, 1000/paraphrase; visible+metadata: 1000/cell, 250/paraphrase.',
                'No cache reads assumed. Every shared prefix is conservatively charged as a 30m cache write.',
                'Cache upper-savings scenario is not an expected hit rate or a promised discount.',
                '25% retry allowance is a scenario, not observed quality; all estimates exclude taxes/account-specific charges.']}


class Store:
    """One ignored project-wide ledger; reservations and submission state are committed before network I/O."""
    def __init__(self, path, external_cost=lambda: Decimal(0)):
        self.path = base.inside(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(self.path, timeout=30)
        os.chmod(self.path, 0o600)
        self.db.row_factory = sqlite3.Row
        self.external_cost = external_cost
        self.db.executescript('''
          CREATE TABLE IF NOT EXISTS runs(id TEXT PRIMARY KEY, data TEXT NOT NULL);
          CREATE TABLE IF NOT EXISTS jobs(id TEXT PRIMARY KEY, run_id TEXT, stage TEXT, state TEXT, data TEXT);
          CREATE TABLE IF NOT EXISTS attempts(custom_id TEXT PRIMARY KEY, run_id TEXT, request_id TEXT, job_id TEXT,
              state TEXT, accounted TEXT, data TEXT);
        ''')
        self.db.commit()

    def close(self): self.db.close()

    def row(self, table, key):
        column = 'custom_id' if table == 'attempts' else 'id'
        row = self.db.execute('SELECT * FROM ' + table + ' WHERE ' + column + '=?', (key,)).fetchone()
        base.need(row is not None, 'Unknown local ledger identifier')
        return {**dict(row), 'data': json.loads(row['data'])}

    def rows(self, table, where='', args=()):
        return [{**dict(r), 'data': json.loads(r['data'])} for r in self.db.execute('SELECT * FROM ' + table + where, args)]

    def update(self, table, key, state, data, accounted=None):
        security.assert_clean(base.canonical(data))
        column = 'custom_id' if table == 'attempts' else 'id'
        fields, values = 'state=?,data=?', [state, base.canonical(data).decode()]
        if accounted is not None:
            fields += ',accounted=?'
            values.append(str(accounted))
        self.db.execute('UPDATE ' + table + ' SET ' + fields + ' WHERE ' + column + '=?', (*values, key))

    def total(self):
        return self.external_cost() + sum((Decimal(r[0]) for r in self.db.execute('SELECT accounted FROM attempts')), Decimal(0))

    def register(self, data):
        registration = {'run_path': str(data['run']), 'context': data['context'], 'config': data['config'],
                        'approval_ref': data['context']['model_approval_commit'], 'model_approval_path': data['model_approval_path']}
        identity = {k: v for k, v in data['context'].items() if k != 'model_approval_commit'}
        run_id = base.digest(base.canonical(identity))
        existing = self.db.execute('SELECT data FROM runs WHERE id=?', (run_id,)).fetchone()
        if existing:
            original = json.loads(existing[0])['context']
            base.need({k: v for k, v in original.items() if k != 'model_approval_commit'} == identity, 'Registered run context changed')
        else:
            self.db.execute('INSERT INTO runs VALUES(?,?)', (run_id, base.canonical(registration).decode()))
            self.db.commit()
        return run_id

    def prepare(self, data, now=None):
        run_id = self.register(data)
        now = now or datetime.now(timezone.utc)
        pending = []
        for request in data['requests']:
            previous = self.rows('attempts', ' WHERE run_id=? AND request_id=? ORDER BY rowid', (run_id, request['request_id']))
            if previous and previous[-1]['state'] != 'retryable':
                continue
            if previous and previous[-1]['data'].get('retry_not_before_utc'):
                if datetime.fromisoformat(previous[-1]['data']['retry_not_before_utc']) > now:
                    continue
            if len(previous) >= data['config']['max_attempts']:
                continue
            body = batch_body(request, data['config'], data['codebook'])
            payload_hash = base.digest(base.canonical(body))
            for other in self.rows('attempts', ' WHERE request_id=? AND run_id<>?', (request['request_id'], run_id)):
                if (other['data']['payload_sha256'] == payload_hash and other['data']['request']['request_sha256'] == request['request_sha256']
                        and other['state'] in ('prepared', 'in_flight', 'accepted', 'unknown')):
                    raise ValueError('Identical request exists under another authorization context; resume/reconcile that run instead of paying again')
            number = len(previous) + 1
            custom = 'i1-' + base.digest(base.canonical({'run': run_id, 'request': request['request_id'], 'body': body}))[:24] + '-a' + str(number)
            projection = cost_projection(body, request['stage'], data['config'])
            pending.append({'custom_id': custom, 'request': request, 'body': body, 'attempt': number,
                            'payload_sha256': payload_hash, 'cost_projection': projection})
        chunk_size = policy()['requests_per_job']
        for offset in range(0, len(pending), chunk_size):
            chunk = pending[offset:offset + chunk_size]
            job_id = base.digest(base.canonical([r['custom_id'] for r in chunk]))[:32]
            folder = Path(data['run']) / 'api_batch' / job_id
            blob = b''.join(base.canonical({'custom_id': r['custom_id'], 'method': 'POST', 'url': '/v1/responses', 'body': r['body']}) + b'\n' for r in chunk)
            write_once(folder / 'input.jsonl', blob)
            job = {'job_id': job_id, 'folder': str(folder), 'input_sha256': base.digest(blob),
                   'custom_ids': [r['custom_id'] for r in chunk], 'created_at_utc': api.utc_now(), 'file_id': None, 'batch_id': None}
            with self.db:
                self.db.execute('INSERT INTO jobs VALUES(?,?,?,?,?)', (job_id, run_id, data['stage'], 'prepared', base.canonical(job).decode()))
                for row in chunk:
                    self.db.execute('INSERT INTO attempts VALUES(?,?,?,?,?,?,?)',
                        (row['custom_id'], run_id, row['request']['request_id'], job_id, 'prepared', '0', base.canonical(row).decode()))
        return run_id, self.rows('jobs', ' WHERE run_id=? AND stage=? AND state="prepared"', (run_id, data['stage']))

    def reserve(self, job_id, budget):
        self.db.execute('BEGIN IMMEDIATE')
        try:
            job = self.row('jobs', job_id)
            base.need(job['state'] == 'prepared', 'Duplicate/uncertain batch submission blocked; use status or recovery')
            attempts = self.rows('attempts', ' WHERE job_id=?', (job_id,))
            hold = sum((Decimal(r['data']['cost_projection']['batch_reservation_usd']) for r in attempts), Decimal(0))
            base.need(self.total() + hold <= budget, 'Projected exposure exceeds project cap; no API request submitted')
            for row in attempts:
                self.update('attempts', row['custom_id'], 'in_flight', row['data'], row['data']['cost_projection']['batch_reservation_usd'])
            self.update('jobs', job_id, 'uploading', job['data'])
            self.db.commit()
        except Exception:
            self.db.rollback()
            raise

    def summary(self, budget):
        attempts = self.rows('attempts')
        def group(rows):
            return {'requests': len(rows), 'accepted': sum(r['state'] == 'accepted' for r in rows),
                    'accounted_usd': str(sum((Decimal(r['accounted']) for r in rows), Decimal(0))),
                    'usage_estimate_usd': str(sum((Decimal(r['data'].get('usage_cost_usd') or '0') for r in rows), Decimal(0)))}
        total = self.total()
        return {'overall': group(attempts), 'including_historical_standard_usd': str(total),
                'by_stage': {s: group([r for r in attempts if r['data']['request']['stage'] == s]) for s in ('cells', 'paraphrases')},
                'by_job': {j['id']: group([r for r in attempts if r['job_id'] == j['id']]) for j in self.rows('jobs')},
                'budget_usd': str(budget), 'warning_80_percent': total >= budget * Decimal('0.8'),
                'warning_message': ('Accounted spend plus reserved exposure has reached 80% of the budget.' if total >= budget * Decimal('0.8') else None),
                'in_flight_warning': 'Submitted work may still incur charges. A cap blocks new submissions; it does not cancel jobs.',
                'estimated_billing_not_invoice': True, 'frozen': False, 'human_validated': False}


def remote(client, method, route, payload=None, body=None, content_type='application/json', safe_read=False):
    for attempt in range(1, 4):
        try:
            result = client.request(method, route, payload=payload, body=body, content_type=content_type)
        except api.AmbiguousTransport:
            if not safe_read or attempt == 3: raise
            api.time.sleep(api.retry_delay({}, attempt))
            continue
        if safe_read and result['status'] in RETRYABLE_HTTP and attempt < 3:
            api.time.sleep(api.retry_delay(result['headers'], attempt))
            continue
        return result


def decoded(wire):
    base.need(200 <= wire['status'] < 300, 'API operation failed; redacted wire record retained; inspect HTTP status')
    result = json.loads(wire['body'])
    base.need(isinstance(result, dict), 'Malformed API object')
    return result


def submit(store, job_id, budget, client):
    job = store.row('jobs', job_id)
    folder = Path(job['data']['folder'])
    blob = (folder / 'input.jsonl').read_bytes()
    base.need(base.digest(blob) == job['data']['input_sha256'], 'Batch input changed')
    security.assert_clean(blob)
    store.reserve(job_id, budget)  # Durable hold and state change precede all network operations.
    boundary = 'i1-' + uuid.uuid4().hex
    multipart = ('--' + boundary + '\r\nContent-Disposition: form-data; name="purpose"\r\n\r\nbatch\r\n--' + boundary +
                 '\r\nContent-Disposition: form-data; name="file"; filename="' + job_id + '.jsonl"\r\nContent-Type: application/jsonl\r\n\r\n').encode() + blob + ('\r\n--' + boundary + '--\r\n').encode()
    try:
        upload = remote(client, 'POST', '/files', body=multipart, content_type='multipart/form-data; boundary=' + boundary)
        write_once(folder / 'upload_response.json', upload['body'])
        uploaded = decoded(upload)
        base.need(isinstance(uploaded.get('id'), str) and re.fullmatch(r'file[-_A-Za-z0-9]+', uploaded['id']), 'Unexpected upload ID')
        state = {**job['data'], 'file_id': uploaded['id'], 'submitted_at_utc': api.utc_now()}
        state['upload_headers'] = security.redact_value(upload['headers'])
        with store.db: store.update('jobs', job_id, 'submitting', state)
        creation_payload = {'input_file_id': uploaded['id'], 'endpoint': '/v1/responses', 'completion_window': '24h',
                            'metadata': {'i1_job_id': job_id, 'input_sha256': state['input_sha256']}}
        write_once(folder / 'create_request.json', base.canonical(creation_payload))
        created = remote(client, 'POST', '/batches', payload=creation_payload)
        write_once(folder / 'create_response.json', created['body'])
        batch = decoded(created)
        base.need(batch.get('id', '').startswith('batch_'), 'Unexpected Batch ID')
        base.need(not any(j['data'].get('batch_id') == batch['id'] for j in store.rows('jobs') if j['id'] != job_id), 'Remote Batch ID is already associated with another local job')
        state.update(batch_id=batch['id'], remote_status=batch['status'], create_headers=security.redact_value(created['headers']))
        with store.db: store.update('jobs', job_id, 'submitted', state)
        return state
    except (api.AmbiguousTransport, ValueError, KeyError, TypeError):
        latest = store.row('jobs', job_id)
        with store.db: store.update('jobs', job_id, 'submission_unknown', latest['data'])
        raise ValueError('Submission incomplete/uncertain: reservations retained; never POST this job again; use recovery/manual reconciliation') from None


def status(store, job_id, client):
    job = store.row('jobs', job_id)
    base.need(job['data'].get('batch_id'), 'No known Batch ID; use recovery rather than resubmitting')
    wire = remote(client, 'GET', '/batches/' + job['data']['batch_id'], safe_read=True)
    metadata = decoded(wire)
    base.need(metadata.get('id') == job['data']['batch_id'] and metadata.get('input_file_id') == job['data']['file_id'], 'Batch identity mismatch')
    filename = 'status-' + uuid.uuid4().hex + '.json'
    write_once(Path(job['data']['folder']) / filename, wire['body'])
    state = {**job['data'], 'remote_status': metadata['status'], 'remote': metadata, 'checked_at_utc': api.utc_now(),
             'status_headers': security.redact_value(wire['headers'])}
    with store.db: store.update('jobs', job_id, job['state'], state)
    return metadata


def recover(store, job_id, client):
    job = store.row('jobs', job_id)
    base.need(job['state'] in ('submission_unknown', 'uploading', 'submitting'), 'Job does not need submission recovery')
    matches, after = [], None
    for page in range(100):
        route = '/batches?limit=100' + ('' if after is None else '&after=' + urllib.parse.quote(after))
        response = decoded(remote(client, 'GET', route, safe_read=True))
        for batch in response.get('data', []):
            if (batch.get('metadata') or {}).get('i1_job_id') == job_id:
                base.need(batch['metadata'].get('input_sha256') == job['data']['input_sha256'], 'Recovered input hash mismatch')
                matches.append(batch)
        if not response.get('has_more'): break
        base.need(response.get('last_id'), 'Incomplete Batch pagination')
        after = response['last_id']
    else:
        raise ValueError('Recovery search incomplete; no resubmission allowed')
    base.need(len(matches) == 1, 'Recovery did not identify exactly one remote job; keep reservation and obtain manual billing reconciliation')
    batch = matches[0]
    state = {**job['data'], 'batch_id': batch['id'], 'file_id': batch['input_file_id'], 'remote_status': batch['status'], 'recovered_at_utc': api.utc_now()}
    with store.db: store.update('jobs', job_id, 'submitted', state)
    return state


def collect(store, job_id, data, client):
    metadata = status(store, job_id, client)
    base.need(metadata['status'] in TERMINAL, 'Batch is still in flight; poll later without resubmission')
    job = store.row('jobs', job_id)
    attempts = {r['custom_id']: r for r in store.rows('attempts', ' WHERE job_id=?', (job_id,))}
    seen = {base.norm(r['text']) for r in data['parents'].values()}
    for row in store.rows('attempts', ' WHERE state="accepted" AND run_id=?', (job['run_id'],)):
        for item in row['data']['envelope']['items']:
            seen.add(base.norm(' '.join(item[k] for k in ('opening', 'reasoning_step', 'conclusion'))))
    records = {}
    for kind in ('output', 'error'):
        file_id = metadata.get(kind + '_file_id')
        if not file_id: continue
        base.need(isinstance(file_id, str) and re.fullmatch(r'file[-_A-Za-z0-9]+', file_id), 'Unexpected result file ID')
        path = Path(job['data']['folder']) / (file_id + '.jsonl')
        if path.exists():
            blob = path.read_bytes()
            base.need(base.digest(blob) == job['data'].get('downloads', {}).get(file_id), 'Downloaded result changed')
        else:
            wire = remote(client, 'GET', '/files/' + file_id + '/content', safe_read=True)
            base.need(wire['status'] == 200, 'Batch result download failed')
            blob = wire['body']
            write_once(path, blob)
            job['data'].setdefault('downloads', {})[file_id] = base.digest(blob)
            with store.db: store.update('jobs', job_id, job['state'], job['data'])
        for line in blob.splitlines():
            if not line.strip(): continue
            record = json.loads(line)
            custom = record.get('custom_id')
            base.need(custom in attempts and custom not in records, 'Unknown or duplicate Batch custom ID')
            records[custom] = record
    profile = api.catalog()['models'][data['config']['model_id']]
    for custom, attempt in attempts.items():
        if attempt['state'] == 'accepted': continue
        record = records.get(custom)
        result = {**attempt['data'], 'batch_id': job['data']['batch_id'], 'collected_at_utc': api.utc_now(),
                  'validation_status': 'PENDING', 'human_annotation_status': 'PENDING', 'frozen': False}
        state, accounted = 'unknown', Decimal(attempt['accounted'])
        if record is None:
            result['reason'] = 'Missing result; billing unknown; no automatic retry'
            if metadata['status'] == 'failed':
                state, accounted = 'review_required', Decimal(0)
                result['reason'] = 'Batch input validation failed; review configuration before a new version'
        else:
            result['result_record_sha256'] = base.digest(base.canonical(record))
            response = record.get('response') or {}
            error = record.get('error') or {}
            body = response.get('body') or {}
            result.update(api_response_id=body.get('id'), returned_model_id=body.get('model'),
                          server_created_at=body.get('created_at'), usage=body.get('usage'),
                          http_status=response.get('status_code'), api_request_id=response.get('request_id'))
            try:
                cost, kind = api.usage_cost(body.get('usage'), profile)
            except (ValueError, KeyError, TypeError):
                cost, kind = None, 'UNKNOWN_USAGE_RESERVED'
            if cost is not None:
                accounted = cost * Decimal('0.5')
            if response.get('status_code') == 200 and (body.get('model') != data['config']['model_id'] or body.get('service_tier') not in (None, 'default', 'batch')):
                cost, kind = None, 'UNAPPROVED_MODEL_OR_TIER_RECONCILIATION_REQUIRED'
                accounted = Decimal(attempt['accounted'])
            result.update(usage_cost_usd=None if cost is None else str(accounted), cost_kind=kind)
            if error.get('code') in NOT_EXECUTED:
                state, accounted = 'retryable', Decimal(0)
                result['reason'] = error['code'] + ': explicitly not executed'
            elif response.get('status_code') != 200:
                code = error.get('code') or (body.get('error') or {}).get('code')
                retryable = response.get('status_code') in RETRYABLE_HTTP or code in ('server_error', 'request_timeout', 'rate_limit_exceeded')
                state = 'retryable' if retryable and code not in api.QUOTA_ERRORS else 'review_required'
                result['reason'] = 'Failed Batch request; preserve successful requests'
            else:
                try:
                    if security.REDACTED in base.canonical(record).decode():
                        raise api.TerminalResponse('Sensitive response redacted; human security review required')
                    if body.get('service_tier') not in (None, 'default', 'batch'):
                        raise api.TerminalResponse('Unexpected Batch processing tier')
                    items = api.parse_response({**body, 'service_tier': 'default'}, data['config'])
                    base.need(cost is not None, 'Missing usage requires billing reconciliation')
                    rows = api.validate_items(result['request'], items, data['settings'], data['pilots'], seen, data['parents'])
                except api.TerminalResponse as error:
                    state, result['reason'] = 'review_required', str(error)
                except (ValueError, KeyError, TypeError) as error:
                    state = 'retryable' if cost is not None else 'unknown'
                    result['reason'] = security.redact_text(str(error))
                else:
                    provenance = {'batch_id': job['data']['batch_id'], 'custom_id': custom, 'api_response_id': body['id'],
                        'requested_model_id': data['config']['model_id'], 'returned_model_id': body['model'],
                        'revision': data['config']['revision'], 'server_created_at': body.get('created_at'),
                        'collected_at_utc': result['collected_at_utc'], 'endpoint': '/v1/responses', 'processing': 'batch',
                        'prompt_version': data['config']['prompt_version'], 'payload_sha256': result['payload_sha256'],
                        'prompt_prefix_sha256': base.digest(result['body']['input'][0]['content'][0]['text'].encode()),
                        'settings': data['config'], 'usage': body['usage'], 'usage_cost_usd': str(accounted),
                        'exclusion_catalog_sha256': data['context'].get('exclusion_catalog_sha256'),
                        'topic_source_bundle_sha256': data['context'].get('topic_source_bundle_sha256'),
                        'slot_metadata': result['request']['slots'], 'result_record_sha256': result['result_record_sha256'],
                        'raw_result_files': job['data'].get('downloads', {}), 'validation_status': 'STRUCTURAL_PASS',
                        'human_annotation_status': 'PENDING', 'frozen': False}
                    envelope = {'request_id': result['request']['request_id'], 'request_sha256': result['request']['request_sha256'],
                                'provider': 'openai', 'model_id': data['config']['model_id'], 'revision': data['config']['revision'],
                                'items': items, 'api_provenance': provenance}
                    write_once(Path(job['data']['folder']) / (custom + '.accepted.json'), base.canonical(envelope))
                    result.update(envelope=envelope, validation_status='STRUCTURAL_PASS')
                    state = 'accepted'
                    seen.update(base.norm(r['text']) for r in rows)
        if state == 'retryable':
            result['retry_not_before_utc'] = (datetime.now(timezone.utc) + timedelta(seconds=min(2 ** result['attempt'], 30))).isoformat()
        with store.db: store.update('attempts', custom, state, result, accounted)
    with store.db: store.update('jobs', job_id, 'collected', store.row('jobs', job_id)['data'])
    return store.summary(data['budget'])


def export_stage(store, run_id, stage, expected):
    rows = store.rows('attempts', ' WHERE run_id=? AND state="accepted"', (run_id,))
    for row in rows:
        if row['data']['request']['stage'] != stage: continue
        job = store.row('jobs', row['job_id'])
        folder = Path(job['data']['folder'])
        base.need((folder / (row['custom_id'] + '.accepted.json')).read_bytes() == base.canonical(row['data']['envelope']), 'Accepted envelope differs from audit record')
        for file_id, expected_hash in row['data']['envelope']['api_provenance']['raw_result_files'].items():
            base.need(base.digest((folder / (file_id + '.jsonl')).read_bytes()) == expected_hash, 'Raw result differs from recorded hash')
    envelopes = {r['request_id']: r['data']['envelope'] for r in rows if r['data']['request']['stage'] == stage}
    base.need(len(envelopes) == expected, 'Stage incomplete; no model-input/label exports produced')
    run = store.row('runs', run_id)['data']
    path = Path(run['run_path']) / 'api_batch' / (stage + '_responses.jsonl')
    write_once(path, b''.join(base.canonical(envelopes[k]) + b'\n' for k in sorted(envelopes)))
    return path


def approved(args):
    data = api.generation_context(args)
    base.need(data['config']['model_id'] == 'gpt-6.2-sol' and data['config']['reasoning'] == {'effort': 'medium'}, 'Keep the same model and medium reasoning')
    data.update(stage=args.stage, model_approval_path=args.model_approval_path)
    approval = data['approval']
    base.need(approval.get('generation_transport') == 'batch', 'Batch transport/configuration not approved')
    for key, path in (('batch_adapter_sha256', Path(__file__)), ('batch_policy_sha256', POLICY_PATH), ('prompt_profile_sha256', PROFILE_PATH)):
        base.need(approval.get(key) == base.digest(path.read_bytes()), 'Unapproved Batch policy, adapter or prompt profile')
    base.need(data['budget'] <= Decimal(policy()['max_budget_usd']), 'Requested cap exceeds reviewed project policy')
    data['context'].update(batch_adapter_sha256=base.digest(Path(__file__).read_bytes()),
                           batch_policy_sha256=base.digest(POLICY_PATH.read_bytes()), prompt_profile_sha256=base.digest(PROFILE_PATH.read_bytes()))
    security.require_clean_scan()
    verify_integration.require_passed()
    return data


def historical_standard_cost():
    total = Decimal(0)
    for path in (base.ROOT / 'runs').glob('*/api/attempts.jsonl'):
        latest = {r['attempt_id']: r for r in base.read_jsonl(path)}
        total += sum((Decimal(r.get('accounted_cost_usd', r['reservation_usd'])) for r in latest.values()), Decimal(0))
    return total


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    p = commands.add_parser('dry-run'); p.add_argument('--report', type=Path)
    p = commands.add_parser('prepare')
    p.add_argument('--run', type=Path, required=True); p.add_argument('--stage', choices=('cells', 'paraphrases'), required=True)
    p.add_argument('--approval-ref', default='origin/main'); p.add_argument('--model-approval-path', default=api.APPROVAL_PATH)
    p.add_argument('--max-cost-usd', default=policy()['max_budget_usd'])
    for name in ('submit', 'status', 'collect', 'recover'):
        p = commands.add_parser(name); p.add_argument('--job-id', required=True)
        p.add_argument('--allow-api-requests', action='store_true'); p.add_argument('--execute-paid-generation', action='store_true')
    p = commands.add_parser('export'); p.add_argument('--run-id', required=True); p.add_argument('--stage', choices=('cells', 'paraphrases'), required=True)
    commands.add_parser('costs')
    args = parser.parse_args()
    store = None
    try:
        if args.command == 'dry-run':
            report = dry_run()
            if args.report: write_once(base.inside(args.report), base.canonical(report))
            print(json.dumps(report, indent=2)); return
        if args.command == 'prepare':
            data = approved(args)  # Before creating any project ledger or operational artifacts.
        elif args.command in ('submit', 'status', 'collect', 'recover'):
            base.need(args.allow_api_requests, 'No API requests allowed without explicit opt-in')
            if args.command == 'submit': base.need(args.execute_paid_generation, 'Paid Batch submission requires explicit production authorization')
        store = Store(base.ROOT / 'runs/.openai_batch.sqlite', historical_standard_cost)
        budget = Decimal(policy()['max_budget_usd'])
        if args.command == 'prepare':
            run_id, jobs = store.prepare(data)
            print(json.dumps({'run_id': run_id, 'prepared_job_ids': [j['id'] for j in jobs], 'costs': store.summary(data['budget'])}, indent=2))
        elif args.command == 'costs': print(json.dumps(store.summary(budget), indent=2))
        elif args.command == 'export': print(export_stage(store, args.run_id, args.stage, 96 if args.stage == 'cells' else 72))
        else:
            job = store.row('jobs', args.job_id)
            registration = store.row('runs', job['run_id'])['data']
            data = approved(SimpleNamespace(run=Path(registration['run_path']), stage=job['stage'], approval_ref=registration['approval_ref'],
                model_approval_path=registration['model_approval_path'], max_cost_usd=policy()['max_budget_usd']))
            base.need(data['context'] == registration['context'], 'Run/approval context changed; no API request allowed')
            client = api.OpenAIHTTPTransport(data['config']['timeout_seconds'])
            if args.command == 'submit': result = submit(store, args.job_id, data['budget'], client)
            elif args.command == 'status': result = status(store, args.job_id, client)
            elif args.command == 'recover': result = recover(store, args.job_id, client)
            else: result = collect(store, args.job_id, data, client)
            print(json.dumps(security.redact_value({'result': result, 'costs': store.summary(data['budget'])}), indent=2))
    except (ValueError, KeyError, TypeError, OSError, RuntimeError, ArithmeticError, sqlite3.Error) as error:
        raise SystemExit('BATCH BLOCKED: ' + security.redact_text(str(error))) from None
    finally:
        if store is not None: store.close()


if __name__ == '__main__': main()
