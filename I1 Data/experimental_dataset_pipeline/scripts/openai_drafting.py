#!/usr/bin/env python3
"""OpenAI Responses adapter. CLI generation requires committed approvals and explicit paid opt-in."""
import argparse
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from email.utils import parsedate_to_datetime
import http.client
import json
import math
import os
from pathlib import Path
import random
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request
import uuid

import pipeline as base
import credentials
import prompt_profile
import secret_guard as security

PROMPT_VERSION = 'i1-openai-drafting-v1'
CATALOG_PATH = base.ROOT / 'inputs/openai_models_2026-12-07.json'
PROPOSAL_PATH = base.ROOT / 'inputs/openai_drafting_PROPOSED.json'
APPROVAL_PATH = 'I1 Data/data/drafting_model_APPROVAL.json'
ENDPOINT = 'https://api.openai.com/v1/responses'
ITEM_KEYS = {'item_id', 'opening', 'reasoning_step', 'conclusion', 'factual_premises', 'no_factual_premises_reason'}
SAFE_HEADERS = {'x-request-id', 'date', 'retry-after', 'x-ratelimit-remaining-requests', 'x-ratelimit-remaining-tokens'}
QUOTA_ERRORS = {'insufficient_quota', 'credit_balance_exhausted', 'organization_spend_limit_exceeded', 'project_spend_limit_exceeded'}


class TerminalResponse(ValueError):
    """Refusal, configuration drift or incomplete response: require human attention."""


class AmbiguousTransport(RuntimeError):
    """A submitted request may have been processed. Never retry it automatically."""


def utc_now():
    return datetime.now(timezone.utc).isoformat()


def catalog():
    return json.loads(CATALOG_PATH.read_text())


def validate_config(config, evaluated):
    security.assert_clean(base.canonical(config))
    base.check_drafter(config, evaluated)
    base.need(config['provider'] == 'openai', 'This adapter requires provider=openai')
    allowed = {'provider', 'model_id', 'revision', 'snapshot_status', 'temperature', 'top_p', 'seed_supported',
               'seed', 'reasoning', 'service_tier', 'store', 'prompt_version', 'max_output_tokens',
               'max_attempts', 'timeout_seconds', 'note'}
    base.need(set(config) <= allowed, 'Unexpected configuration field; credentials belong only in environment variables')
    base.need(set(config['reasoning']) == {'effort'}, 'Only the approved reasoning effort is supported')
    base.need(config['service_tier'] == 'default' and config['store'] is False, 'Use Standard processing and store=false')
    base.need(config['prompt_version'] in (PROMPT_VERSION, prompt_profile.VERSION), 'Prompt version requires a new reviewed configuration')
    base.need(set(config['max_output_tokens']) == {'cells', 'paraphrases'} and
              all(type(n) is int and 1 <= n <= 128000 for n in config['max_output_tokens'].values()), 'Invalid output-token caps')
    base.need(type(config['max_attempts']) is int and 1 <= config['max_attempts'] <= 5, 'Set 1–5 total attempts per request')
    base.need(type(config['timeout_seconds']) is int and 1 <= config['timeout_seconds'] <= 600, 'Invalid HTTP timeout')


def model_approval_gate(ref, path, config, reader=base.git_blob):
    approval = json.loads(reader(ref, path))
    base.need(approval.get('status') == 'APPROVED' and approval.get('paid_generation_authorized') is True,
              'Drafting model and paid generation have not been explicitly approved')
    base.need(isinstance(approval.get('approved_by'), list) and approval['approved_by']
              and all(isinstance(n, str) and n.strip() for n in approval['approved_by'])
              and approval.get('approved_at'), 'Missing real model approvers/date')
    base.need(approval.get('model_id') == config['model_id'] and approval.get('revision') == config['revision'], 'Approved model identity differs')
    base.need(approval.get('drafting_config_sha256') == base.digest(base.canonical(config)), 'Model configuration differs from approved hash')
    base.need(approval.get('adapter_sha256') == base.digest(Path(__file__).read_bytes())
              and approval.get('catalog_sha256') == base.digest(CATALOG_PATH.read_bytes()), 'Adapter or pricing/capability catalog changed since approval')
    base.need(approval.get('exclusion_catalog_sha256') == base.exclusion_catalog(base.settings()[1])['sha256'],
              'Exclusion catalog differs from the approved hash')
    base.need(approval.get('prompt_version') == config['prompt_version'], 'Unapproved API prompt version')
    base.need(approval.get('api_account_access_confirmed') is True and approval.get('api_access_confirmed_by')
              and approval.get('api_access_confirmed_at'), 'API account access has not been confirmed')
    base.need(approval.get('undated_snapshot_limit_accepted') is True, 'Team must acknowledge that no dated immutable snapshot is documented')
    decision = reader(ref, approval['decision_record_path'])
    base.need(decision.strip() and base.digest(decision) == approval.get('decision_record_sha256'), 'Missing/hash-mismatched committed model decision')
    base.need(Decimal(str(approval['max_budget_usd'])).is_finite() and Decimal(str(approval['max_budget_usd'])) > 0, 'Missing approved positive spend cap')
    return approval, base.digest(reader(ref, path))


def output_schema(request):
    properties = {key: {'type': 'string'} for key in ITEM_KEYS - {'factual_premises'}}
    properties['item_id']['enum'] = [slot['item_id'] for slot in request['slots']]
    properties['factual_premises'] = {'type': 'array', 'items': {'type': 'string'}}
    item = {'type': 'object', 'properties': properties, 'required': sorted(ITEM_KEYS), 'additionalProperties': False}
    return {'type': 'object', 'properties': {'items': {'type': 'array', 'items': item,
            'minItems': len(request['slots']), 'maxItems': len(request['slots'])}},
            'required': ['items'], 'additionalProperties': False}


def build_payload(request, config, codebook):
    if config['prompt_version'] == prompt_profile.VERSION:
        return build_optimized_payload(request, config, codebook)
    base.need(request['stage'] in ('cells', 'paraphrases'), 'Unknown drafting stage')
    payload_request = {k: v for k, v in request.items() if k != 'request_sha256'}
    if request['stage'] == 'cells':
        base.need(request['instruction'].endswith(codebook), 'Cell request is missing the pinned complete codebook')
        # Relocate exactly the existing suffix to the stable developer prefix, without rewriting it.
        payload_request['instruction'] = request['instruction'][:-len(codebook)].rstrip()
    developer = ('I1 drafting protocol ' + PROMPT_VERSION + '. Follow the complete R2 codebook below. '
                 'Return only the structured items; intended labels guide drafting and are not human approvals. '
                 'No real organizations, people or quotes. Do not copy codebook examples or pilot arguments. '
                 'Mark factual premises verbatim for later independent verification. '
                 + base.FD_LESSON + ' ' + base.AFA_LESSON + '\n\n' + codebook)
    return {'model': config['model_id'], 'reasoning': config['reasoning'],
            'max_output_tokens': config['max_output_tokens'][request['stage']],
            'service_tier': config['service_tier'], 'store': False, 'stream': False, 'truncation': 'disabled',
            'prompt_cache_options': {'mode': 'explicit', 'ttl': '30m'},
            'input': [{'role': 'developer', 'content': [{'type': 'input_text', 'text': developer,
                       'prompt_cache_breakpoint': {'mode': 'explicit', 'ttl': '30m'}}]},
                      {'role': 'user', 'content': [{'type': 'input_text', 'text': base.canonical(payload_request).decode()}]}],
            'text': {'format': {'type': 'json_schema', 'name': 'i1_draft_items', 'strict': True, 'schema': output_schema(request)}},
            'metadata': {'prompt_version': PROMPT_VERSION, 'request_sha256': request['request_sha256']}}


def build_optimized_payload(request, config, codebook):
    profile = prompt_profile.build_profile(codebook)
    base.need(profile == (base.ROOT / 'inputs/r2_generation_profile_v02.md').read_text(), 'R2 prompt profile changed; review and repin it')
    developer = ('I1 drafting protocol ' + prompt_profile.VERSION + '. Follow these exact R2 definitions, rules, '
                 'templates and boundary cases. Return compact JSON only, with the required argument components '
                 'and verbatim factual-premise markers. No explanations, markdown, self-ratings or extra fields. '
                 'Use supplied item IDs and exact conclusions; four matched variants per cell. '
                 'Never copy pilot items. Preserve subtle identifiable errors and genuinely valid repairs. '
                 + base.FD_LESSON + ' ' + base.AFA_LESSON + '\n\n' + profile)
    necessary = ('item_id', 'side', 'validity', 'target_fallacy_type', 'expected_conclusion', 'paraphrase_of')
    task = {'request_id': request['request_id'], 'stage': request['stage'],
            'slots': [{k: slot[k] for k in necessary if k in slot} for slot in request['slots']]}
    if request['stage'] == 'paraphrases':
        task['source_argument'] = request['source_argument']
        task['instruction'] = 'New wording; preserve meaning, exact conclusion, intended label and side; 40–70 words and within 10% of parent length.'
    schema = output_schema(request)
    # A fixed schema keeps per-request IDs out of the cached prefix. Exact IDs/counts are checked locally.
    item_schema = schema['properties']['items']['items']
    item_schema['properties']['item_id'].pop('enum')
    schema['properties']['items'].update(minItems=1, maxItems=4)
    payload = {'model': config['model_id'], 'reasoning': config['reasoning'],
               'max_output_tokens': config['max_output_tokens'][request['stage']],
               'service_tier': 'default', 'store': False, 'stream': False, 'truncation': 'disabled',
               'prompt_cache_options': {'mode': 'explicit', 'ttl': '30m'},
               'input': [{'role': 'developer', 'content': [{'type': 'input_text', 'text': developer,
                          'prompt_cache_breakpoint': {'mode': 'explicit', 'ttl': '30m'}}]},
                         {'role': 'user', 'content': [{'type': 'input_text', 'text': base.canonical(task).decode()}]}],
               'text': {'format': {'type': 'json_schema', 'name': 'i1_draft_items', 'strict': True, 'schema': schema}},
               'metadata': {'prompt_version': config['prompt_version'], 'request_sha256': request['request_sha256']}}
    security.assert_clean(base.canonical(payload))
    return payload


class OpenAIHTTPTransport:
    """Only this class can contact OpenAI. Construct it after all approval gates."""
    def __init__(self, timeout):
        self.key = credentials.load_api_key()
        self.timeout = timeout

    def send(self, payload, client_request_id):
        return self.request('POST', '/responses', payload=payload, client_request_id=client_request_id)

    def request(self, method, route, payload=None, body=None, content_type='application/json', client_request_id=None):
        base.need(re.fullmatch(r'/(?:responses|files(?:/file[-_A-Za-z0-9]+/content)?|batches(?:/batch[-_A-Za-z0-9]+)?(?:\?[A-Za-z0-9_=&%-]+)?|models/gpt-6\.2-sol)', route), 'Unexpected API route')
        encoded = base.canonical(payload) if payload is not None else body
        if encoded is not None:
            security.assert_clean(encoded)
            base.need(self.key.encode() not in encoded, 'Credential in request body blocked')
        request = urllib.request.Request('https://api.openai.com/v1' + route, data=encoded, method=method,
            headers={'Content-Type': content_type, 'X-Client-Request-Id': client_request_id or str(uuid.uuid4()),
                     'User-Agent': 'I1-openai-drafting'})
        # Do not forward credentials if the endpoint redirects.
        request.add_unredirected_header('Authorization', 'Bearer ' + self.key)
        try:
            response = urllib.request.urlopen(request, timeout=self.timeout)
        except urllib.error.HTTPError as error:
            response = error
        except (urllib.error.URLError, TimeoutError, OSError, http.client.HTTPException):
            raise AmbiguousTransport('Network outcome is uncertain; review the attempt log before any resubmission') from None
        try:
            with response:
                body = response.read()
                status = response.status
                headers = {k.casefold(): security.redact_text(v, (self.key,))
                           for k, v in response.headers.items() if k.casefold() in SAFE_HEADERS}
        except (TimeoutError, OSError, http.client.HTTPException):
            raise AmbiguousTransport('Response read was interrupted; billing outcome is uncertain; inspect the attempt log') from None
        original_hash = base.digest(body)
        # Authentication errors can echo a key. Preserve successful raw responses; redact any actual key echo.
        body = security.sanitize_blob(body, (self.key,))
        return {'status': status, 'body': body, 'headers': headers,
                'original_body_sha256': original_hash, 'credential_redacted': base.digest(body) != original_hash}


def usage_cost(usage, profile):
    base.need(isinstance(usage, dict), 'Response has no usable token-usage record')
    incoming, outgoing = usage['input_tokens'], usage['output_tokens']
    details = usage.get('input_tokens_details', {})
    base.need(isinstance(details, dict), 'Invalid input-token details')
    cached, writes = details.get('cached_tokens', 0), details.get('cache_write_tokens', 0)
    output_details = usage.get('output_tokens_details', {})
    base.need(isinstance(output_details, dict), 'Invalid output-token details')
    reasoning = output_details.get('reasoning_tokens', 0)
    values = (incoming, outgoing, cached, writes, reasoning)
    base.need(all(type(n) is int and n >= 0 for n in values) and cached + writes <= incoming and reasoning <= outgoing, 'Invalid usage counters')
    breakdown = details.get('cache_write_tokens_details')
    if breakdown is not None:
        base.need(isinstance(breakdown, dict), 'Invalid cache-write details')
        w30, w12 = breakdown['ttl_30m_tokens'], breakdown['ttl_12h_tokens']
        base.need(type(w30) is int and type(w12) is int and min(w30, w12) >= 0 and w30 + w12 == writes, 'Invalid cache-write breakdown')
    else:
        w30, w12 = 0, writes  # Conservative when the server does not expose retention buckets.
    missing_cache_details = 'cached_tokens' not in details or 'cache_write_tokens' not in details
    uncached_rate = profile['cache_write_12h'] if missing_cache_details else profile['input']
    total = ((incoming - cached - writes) * Decimal(uncached_rate) + cached * Decimal(profile['cached_input'])
             + w30 * Decimal(profile['cache_write_30m']) + w12 * Decimal(profile['cache_write_12h'])
             + outgoing * Decimal(profile['output'])) / Decimal(1000000)
    # output_tokens already includes reasoning_tokens: never add them a second time.
    return total, ('UPPER_BOUND' if missing_cache_details or (writes and breakdown is None) else 'USAGE_BASED_ESTIMATE')


def attempt_reservation(payload, profile):
    # UTF-8 bytes + overhead is intentionally much more conservative than a chars/3 planning estimate.
    incoming_bound = len(base.canonical(payload)) + 1024
    base.need(incoming_bound < 272000, 'Request may exceed short-context pricing assumptions')
    return (incoming_bound * Decimal(profile['cache_write_12h'])
            + payload['max_output_tokens'] * Decimal(profile['output'])) / Decimal(1000000)


def parse_response(response, config):
    if response.get('model') != config['model_id'] or response.get('service_tier') != 'default':
        raise TerminalResponse('API returned an unapproved model or service tier')
    if response.get('status') != 'completed' or response.get('error') or response.get('incomplete_details'):
        raise TerminalResponse('API response is incomplete/failed; inspect raw response and approved token cap')
    texts = []
    base.need(isinstance(response.get('output'), list), 'Malformed output items')
    for output in response.get('output', []):
        base.need(isinstance(output, dict), 'Malformed output item')
        if output.get('type') == 'message':
            base.need(output.get('role') == 'assistant', 'Unexpected output role')
            base.need(isinstance(output.get('content'), list), 'Malformed message content')
            for content in output.get('content', []):
                base.need(isinstance(content, dict), 'Malformed output content')
                if content.get('type') == 'refusal':
                    raise TerminalResponse('API refusal: retain raw evidence and obtain human review; do not regenerate automatically')
                if content.get('type') == 'output_text':
                    texts.append(content['text'])
    base.need(len(texts) == 1, 'Expected one structured output text')
    parsed = json.loads(texts[0])
    base.need(isinstance(parsed, dict) and set(parsed) == {'items'} and isinstance(parsed['items'], list), 'Malformed structured response')
    return parsed['items']


def validate_items(request, items, settings, pilots, seen, parents):
    slots = {r['item_id']: r for r in request['slots']}
    base.need(len(items) == len(slots) and all(isinstance(r, dict) for r in items)
              and {r.get('item_id') for r in items} == set(slots), 'Missing, duplicate or extra response item IDs')
    normalized = set(seen)
    rows = []
    for item in items:
        base.need(set(item) == ITEM_KEYS, 'Missing/extra structured item fields')
        base.need(all(isinstance(item[k], str) for k in ITEM_KEYS - {'factual_premises'}), 'Non-string structured item field')
        row = {**slots[item['item_id']], **item, 'text': ' '.join(item[k] for k in ('opening', 'reasoning_step', 'conclusion'))}
        security.assert_clean(base.canonical(item))
        base.need(security.REDACTED not in base.canonical(item).decode(), 'Sensitive model output requires human review')
        text_key = base.validate_argument(row, row, settings)
        base.check_freshness(row['text'], pilots, settings['pilot_similarity_threshold'])
        base.need(text_key not in normalized, 'Duplicate argument text within run, cell, parent or prior response')
        normalized.add(text_key)
        premises = item['factual_premises']
        base.need(isinstance(premises, list) and all(isinstance(v, str) and v.strip() and v in row['text'] for v in premises), 'Factual premise markers must be verbatim text spans')
        base.need(premises or item['no_factual_premises_reason'].strip(), 'Mark factual premises or explain absence')
        rows.append(row)
    if request['stage'] == 'cells':
        base.check_cell(rows, settings)
    else:
        base.need(len(rows) == 1 and rows[0]['paraphrase_of'] in parents, 'Missing reviewed-source lineage for paraphrase')
        parent = parents[rows[0]['paraphrase_of']]
        base.need(request['source_argument'] == parent['text'], 'Paraphrase request differs from validated parent')
        lengths = [len(rows[0]['text'].split()), len(parent['text'].split())]
        base.need(max(lengths) / min(lengths) <= 1.10, 'Paraphrase/source length mismatch')
    return rows


def retry_delay(headers, attempt, clock=utc_now, allow_long=False):
    value = headers.get('retry-after')
    try:
        delay = float(value) if value is not None else min(2 ** (attempt - 1) + random.random(), 16)
    except ValueError:
        delay = (parsedate_to_datetime(value) - datetime.fromisoformat(clock())).total_seconds()
    base.need(math.isfinite(delay) and 0 <= delay <= 86400, 'Invalid Retry-After value; inspect response before resuming')
    base.need(allow_long or delay <= 30, 'Retry-After requires a later manual resume; no long blocking wait')
    return delay


def private_write(path, blob):
    security.assert_clean(blob)
    with path.open('xb') as stream:
        os.chmod(path, 0o600)
        stream.write(blob)
        stream.flush()
        os.fsync(stream.fileno())


class Journal:
    def __init__(self, root, context):
        self.root = base.inside(root)
        self.root.mkdir(parents=True, exist_ok=True)
        context_path = self.root / 'context.json'
        if context_path.exists():
            base.need(json.loads(context_path.read_text()) == context, 'Resume context/configuration changed; create a new run')
        else:
            private_write(context_path, base.canonical(context))
        self.path = self.root / 'attempts.jsonl'
        records = base.read_jsonl(self.path) if self.path.exists() else []
        self.latest = {}
        for record in records:
            self.latest[record['attempt_id']] = record
        base.need(not any(r['state'] == 'started' for r in self.latest.values()),
                  'Unresolved in-flight attempt: inspect raw logs/billing before resubmission; no automatic duplicate call')
        base.need(not any(r['state'] == 'terminal' for r in self.latest.values()), 'Previous terminal response requires human review/new version')

    def append(self, record):
        record = security.redact_value(record)
        fd = os.open(self.path, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o600)
        with os.fdopen(fd, 'ab') as stream:
            stream.write(base.canonical(record) + b'\n')
            stream.flush()
            os.fsync(stream.fileno())
        self.latest[record['attempt_id']] = record

    def accounted(self):
        return sum((Decimal(r.get('accounted_cost_usd', r['reservation_usd'])) for r in self.latest.values()), Decimal(0))

    def summary(self):
        records = list(self.latest.values())
        known = [r for r in records if r.get('usage_cost_usd') is not None]
        result = {'attempts': len(records), 'accepted_requests': sum(r['state'] == 'accepted' for r in records),
                  'accounted_cost_usd': str(self.accounted()),
                  'usage_based_cost_usd': str(sum((Decimal(r['usage_cost_usd']) for r in known), Decimal(0))),
                  'attempts_without_usage': len(records) - len(known),
                  'cost_is_invoice': False, 'human_validated': False, 'frozen': False}
        path = self.root / 'cost_summary.json'
        temporary = self.root / 'cost_summary.tmp'
        private_write(temporary, base.canonical(result))
        temporary.replace(path)
        return result


@contextmanager
def run_lock(run):
    path = run / '.openai_generation.lock'
    fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    try:
        os.write(fd, str(os.getpid()).encode())
        os.close(fd)
        yield
    finally:
        path.unlink()


def run_batch(requests, config, codebook, settings, pilots, parents, root, context, budget, transport, sleep=time.sleep):
    """Execute or resume an approved batch. Tests inject only a fake transport and TESTONLY token fixtures."""
    journal = Journal(root, context)
    profile = catalog()['models'][config['model_id']]
    accepted = {}
    seen = {base.norm(r['text']) for r in parents.values()}
    ids = {iid: r['text'] for iid, r in parents.items()}
    for record in journal.latest.values():
        if record['state'] == 'accepted':
            envelope_path = journal.root / record['envelope_path']
            blob = envelope_path.read_bytes()
            base.need(base.digest(blob) == record['envelope_sha256'], 'Accepted response was modified')
            base.need(base.digest((journal.root / record['raw_path']).read_bytes()) == record['raw_sha256'], 'Raw response was modified')
            envelope = json.loads(blob)
            accepted[record['request_id']] = envelope
            for item in envelope['items']:
                text = ' '.join(item[k] for k in ('opening', 'reasoning_step', 'conclusion'))
                if item['item_id'] in ids:
                    base.need(ids[item['item_id']] == text, 'Parent/imported text differs from archived API response')
                else:
                    base.need(base.norm(text) not in seen, 'Duplicate archived text')
                    ids[item['item_id']] = text
                    seen.add(base.norm(text))
    for request in requests:
        request_id = request['request_id']
        payload = build_payload(request, config, codebook)
        payload_sha = base.digest(base.canonical(payload))
        if request_id in accepted:
            envelope = accepted[request_id]
            base.need(envelope['request_sha256'] == request['request_sha256'] and envelope['api_provenance']['payload_sha256'] == payload_sha,
                      'Cached response belongs to a different request/prompt')
            continue
        previous = [r for r in journal.latest.values() if r['request_id'] == request_id]
        base.need(len(previous) < config['max_attempts'], 'Request exhausted its approved attempt limit')
        if previous and previous[-1].get('retry_not_before_utc'):
            wait = (datetime.fromisoformat(previous[-1]['retry_not_before_utc']) - datetime.now(timezone.utc)).total_seconds()
            base.need(wait <= 30, 'Retry-After requires a later manual resume; no API call submitted')
            if wait > 0:
                sleep(wait)
        for attempt in range(len(previous) + 1, config['max_attempts'] + 1):
            reserve = attempt_reservation(payload, profile)
            base.need(journal.accounted() + reserve <= budget, 'Spend cap would be exceeded; no API call submitted')
            token = base.digest(request_id.encode())[:16] + '-' + str(attempt)
            stage_root = journal.root / request['stage']
            stage_root.mkdir(exist_ok=True)
            payload_path = stage_root / (token + '.request.json')
            raw_path = stage_root / (token + '.response.json')
            envelope_path = stage_root / (token + '.accepted.json')
            private_write(payload_path, base.canonical(payload))
            started = {'attempt_id': token, 'request_id': request_id, 'request_sha256': request['request_sha256'],
                       'stage': request['stage'], 'attempt': attempt, 'state': 'started', 'started_at_utc': utc_now(),
                       'reservation_usd': str(reserve), 'payload_sha256': payload_sha, 'prompt_version': config['prompt_version'],
                       'client_request_id': str(uuid.uuid4()), 'config_sha256': base.digest(base.canonical(config))}
            journal.append(started)
            # An uncertain transport failure leaves a started record and spend reservation; no silent resubmission.
            try:
                wire = transport.send(payload, started['client_request_id'])
            except AmbiguousTransport:
                journal.summary()
                raise
            private_write(raw_path, wire['body'])
            try:
                response = json.loads(wire['body'])
            except (ValueError, UnicodeError):
                response = {}
            if not isinstance(response, dict):
                response = {}
            cost, cost_kind = None, 'UNKNOWN_USAGE_RESERVED'
            try:
                cost, cost_kind = usage_cost(response.get('usage'), profile)
            except (ValueError, KeyError, TypeError):
                pass
            if wire['status'] == 200 and (response.get('model') != config['model_id'] or response.get('service_tier') != 'default'):
                cost, cost_kind = None, 'UNAPPROVED_MODEL_OR_TIER_USAGE_REQUIRES_RECONCILIATION'
            finished = {**started, 'finished_at_utc': utc_now(), 'http_status': wire['status'],
                        'response_headers': wire['headers'], 'raw_path': str(raw_path.relative_to(journal.root)),
                        'raw_sha256': base.digest(wire['body']), 'credential_redacted': wire.get('credential_redacted', False),
                        'original_body_sha256': wire.get('original_body_sha256', base.digest(wire['body'])),
                        'response_id': response.get('id'), 'returned_model': response.get('model'),
                        'server_created_at': response.get('created_at'), 'usage': response.get('usage'),
                        'usage_cost_usd': None if cost is None else str(cost), 'cost_kind': cost_kind,
                        'accounted_cost_usd': str(reserve if cost is None else cost)}
            error_code = response.get('error', {}).get('code') if isinstance(response.get('error'), dict) else None
            retryable_http = wire['status'] in (408, 409, 429, 500, 502, 503, 504) and error_code not in QUOTA_ERRORS
            if wire['status'] != 200:
                finished.update(state='retryable' if retryable_http else 'terminal', reason='HTTP_' + str(wire['status']), error_code=error_code)
            else:
                try:
                    items = parse_response(response, config)
                    base.need(cost is not None, 'Missing token usage: retain response and reconcile cost before continuing')
                    rows = validate_items(request, items, settings, pilots, seen, parents)
                except TerminalResponse as error:
                    finished.update(state='terminal', reason=str(error))
                except (ValueError, KeyError, TypeError) as error:
                    # Missing usage cannot be treated as a free request or retried automatically.
                    finished.update(state='terminal' if cost is None else 'rejected', reason=str(error))
                else:
                    provenance = {k: finished[k] for k in ('started_at_utc', 'finished_at_utc', 'response_id', 'server_created_at',
                                  'returned_model', 'response_headers', 'payload_sha256', 'raw_sha256', 'usage', 'usage_cost_usd', 'cost_kind')}
                    provenance.update(prompt_version=config['prompt_version'], settings=config, raw_response_path=finished['raw_path'],
                                      exclusion_catalog_sha256=context.get('exclusion_catalog_sha256'),
                                      topic_source_bundle_sha256=context.get('topic_source_bundle_sha256'),
                                      human_validated=False, frozen=False)
                    envelope = {'request_id': request_id, 'request_sha256': request['request_sha256'],
                                'provider': 'openai', 'model_id': config['model_id'], 'revision': config['revision'],
                                'items': items, 'api_provenance': provenance}
                    private_write(envelope_path, base.canonical(envelope))
                    finished.update(state='accepted', envelope_path=str(envelope_path.relative_to(journal.root)),
                                    envelope_sha256=base.digest(envelope_path.read_bytes()))
                    accepted[request_id] = envelope
                    for row in rows:
                        ids[row['item_id']] = row['text']
                        seen.add(base.norm(row['text']))
            if finished['state'] in ('retryable', 'rejected') and attempt < config['max_attempts']:
                try:
                    delay = retry_delay(wire['headers'], attempt, allow_long=True)
                    finished['retry_delay_seconds'] = delay
                    finished['retry_not_before_utc'] = (datetime.now(timezone.utc) + timedelta(seconds=delay)).isoformat()
                except (ValueError, TypeError, OverflowError):
                    finished.update(state='terminal', reason='Invalid retry scheduling metadata; inspect raw response')
            journal.append(finished)
            journal.summary()
            if finished['state'] == 'accepted':
                break
            if finished['state'] == 'terminal' or attempt == config['max_attempts']:
                raise ValueError('Drafting stopped: ' + finished['reason'] + '; human review/new version required')
            base.need(finished['retry_delay_seconds'] <= 30, 'Retry-After requires a later manual resume; no long blocking wait')
            sleep(finished['retry_delay_seconds'])
    output = journal.root / (requests[0]['stage'] + '_responses.jsonl')
    ordered = [accepted[r['request_id']] for r in requests]
    blob = b''.join(base.canonical(row) + b'\n' for row in ordered)
    if output.exists():
        base.need(output.read_bytes() == blob, 'Preserve existing stage export; content changed')
    else:
        private_write(output, blob)
    return output, journal.summary()


def generation_context(args):
    """Shared approval/integrity checks for Standard and Batch, without constructing a client."""
    run, plan, manifest, settings, registry = base.load_run(args.run)
    config = manifest['drafting_config']
    validate_config(config, manifest['evaluated_models'])
    ref = subprocess.check_output(['git', 'rev-parse', args.approval_ref], cwd=base.REPO, text=True).strip()
    _, current = base.approval_gate(ref, manifest['approval_path'], registry)
    base.need(current['topic_sha256'] == manifest['topic_sha256'], 'Approved topics changed; create a new run')
    if 'source_bundle_sha256' in manifest or current.get('approval', {}).get('schema_version', 1) == 2:
        base.need(current.get('source_bundle_sha256') == manifest.get('source_bundle_sha256'),
                  'Approved candidate/sign-key source bundle changed; create a new run')
    base.check_drafter(config, current['evaluated_models'])
    approval, approval_sha = model_approval_gate(ref, args.model_approval_path, config)
    budget = Decimal(str(args.max_cost_usd))
    base.need(budget.is_finite() and 0 < budget <= Decimal(str(approval['max_budget_usd'])), 'Choose a positive cap within team-approved spend')
    requests = base.read_jsonl(run / ('cell_requests.jsonl' if args.stage == 'cells' else 'paraphrase_requests.jsonl'))
    base.need(len(requests) == (96 if args.stage == 'cells' else 72) and all(r['stage'] == args.stage for r in requests), 'Incomplete stage request inventory')
    parents = {}
    if args.stage == 'paraphrases':
        drafts = base.csv_rows((run / 'cell_drafts.csv').read_bytes())
        rows = base.validate_drafts(plan, drafts, manifest, settings, registry, 'cells')
        parents = {r['item_id']: r for r in rows}
    context = {'config': config, 'plan_sha256': manifest['plan_sha256'], 'topic_sha256': manifest['topic_sha256'],
               'model_approval_sha256': approval_sha, 'model_approval_commit': ref,
               'adapter_sha256': base.digest(Path(__file__).read_bytes()), 'catalog_sha256': base.digest(CATALOG_PATH.read_bytes()),
               'pipeline_sha256': manifest['pipeline_sha256'], 'python_version': sys.version,
               'endpoint': ENDPOINT, 'pricing_verified_on': catalog()['verified_on'],
               'codebook_sha256': base.digest(current['codebook'].encode()), 'prompt_version': config['prompt_version'],
               'topic_source_bundle_sha256': current.get('source_bundle_sha256'),
               'provisional': True, 'frozen': False}
    exclusions = base.exclusion_catalog(registry)
    base.need(exclusions['sha256'] == manifest.get('exclusion_catalog_sha256'), 'Approved run exclusion catalog changed')
    context['exclusion_catalog_sha256'] = exclusions['sha256']
    pilots = exclusions['records']
    return {'run': run, 'plan': plan, 'manifest': manifest, 'config': config, 'settings': settings,
            'requests': requests, 'parents': parents, 'context': context, 'pilots': pilots,
            'codebook': current['codebook'], 'approval': approval, 'budget': budget}


def generate(args):
    base.need(args.execute_paid_generation, 'No paid call authorized by default; explicit execution flag and committed approvals are required')
    data = generation_context(args)
    base.need(data['approval'].get('generation_transport', 'standard') == 'standard', 'Approved Batch configuration cannot use paid Standard generation')
    security.require_clean_scan()
    # Environment lookup and transport construction happen only after every approval/integrity gate.
    transport = OpenAIHTTPTransport(data['config']['timeout_seconds'])
    with run_lock(data['run']):
        output, summary = run_batch(data['requests'], data['config'], data['codebook'], data['settings'], data['pilots'], data['parents'],
                                    data['run'] / 'api', data['context'], data['budget'], transport)
    print(json.dumps({'responses': str(output), 'cost': summary, 'next': 'Use pipeline.py import-responses; human semantic review still required.'}, indent=2))


def estimate(config):
    """Planning arithmetic only. No topic plan, prompt requests, argument texts or network calls."""
    registry = base.settings()[1]
    codebook = base.git_blob(registry['main_commit'], registry['codebook_path']).decode()
    codebook_tokens = math.ceil(len(codebook) / 3)
    incoming = 96 * (codebook_tokens + 2500) + 72 * (codebook_tokens + 1100)
    outgoing = 96 * (1000 + 2000) + 72 * (250 + 1000)
    output_cap = 96 * config['max_output_tokens']['cells'] + 72 * config['max_output_tokens']['paraphrases']
    profile = catalog()['models'][config['model_id']]
    ordinary = (incoming * Decimal(profile['input']) + outgoing * Decimal(profile['output'])) / 1000000
    cache_write_bound = (incoming * Decimal(profile['cache_write_30m']) + outgoing * Decimal(profile['output'])) / 1000000
    capped_pass = (incoming * Decimal(profile['cache_write_30m']) + output_cap * Decimal(profile['output'])) / 1000000
    return {'model_id': config['model_id'], 'pricing_verified_on': catalog()['verified_on'],
            'items': 456, 'requests': {'cells': 96, 'paraphrases': 72, 'total': 168},
            'estimated_input_tokens': incoming, 'estimated_output_tokens_including_reasoning': outgoing,
            'estimated_uncached_usd': str(ordinary), 'all_30m_write_scenario_usd': str(cache_write_bound),
            'write_scenario_with_25_percent_retry_allowance_usd': str(cache_write_bound * Decimal('1.25')),
            'capped_output_single_pass_scenario_usd': str(capped_pass),
            'assumptions': ['Codebook characters/3 plus 2500 input tokens per cell and 1100 per paraphrase.',
                'Cell: 1000 visible/metadata output + 2000 reasoning tokens; paraphrase: 250 + 1000.',
                'No cache-read savings assumed; reasoning tokens are included exactly once.',
                '25% allowance is a planning scenario, not a measured rejection rate.',
                'Input counts are estimates, so capped-pass cost is not a guaranteed invoice ceiling.',
                'Human rejection/replacement, model access, prices, reasoning usage and retries may change cost.'],
            'actual_paid_calls': 0, 'actual_cost_usd_this_preparation': '0', 'approved_for_generation': False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    p = commands.add_parser('estimate')
    p.add_argument('--config', type=Path, default=PROPOSAL_PATH)
    p = commands.add_parser('generate')
    p.add_argument('--run', type=Path, required=True)
    p.add_argument('--stage', choices=('cells', 'paraphrases'), required=True)
    p.add_argument('--approval-ref', default='origin/main')
    p.add_argument('--model-approval-path', default=APPROVAL_PATH)
    p.add_argument('--max-cost-usd', required=True)
    p.add_argument('--execute-paid-generation', action='store_true')
    args = parser.parse_args()
    try:
        if args.command == 'estimate':
            config = json.loads(args.config.read_text())
            evaluated = base.models(base.git_blob('origin/main', 'configs/models.yaml'))
            validate_config(config, evaluated)
            print(json.dumps(estimate(config), indent=2))
        else:
            generate(args)
    except (ValueError, KeyError, TypeError, OSError, ArithmeticError, RuntimeError) as error:
        raise SystemExit('OPENAI DRAFTING BLOCKED: ' + security.redact_text(str(error))) from None


if __name__ == '__main__':
    main()
