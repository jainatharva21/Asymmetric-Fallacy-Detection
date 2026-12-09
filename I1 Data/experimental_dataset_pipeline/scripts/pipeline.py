#!/usr/bin/env python3
"""Approval-gated, offline drafting/validation pipeline. Never calls a model or freezes data."""
import argparse
import ast
from collections import Counter, defaultdict
import csv
from difflib import SequenceMatcher
import hashlib
import io
import json
import math
from pathlib import Path
from random import Random
import re
import shutil
import subprocess
import unicodedata

ROOT = Path(__file__).resolve().parents[1]
REPO = ROOT.parents[1]
TYPES = ('HG', 'SS', 'FD', 'AH', 'AP', 'AFA')
VARIANTS = ('F+', 'F-', 'V+', 'V-')
ITEM_FIELDS = ['item_id', 'text']
LABEL_FIELDS = ['item_id', 'is_fallacy', 'fallacy_type', 'source']
BLIND_FIELDS = ['item_id', 'text', 'fallacy_present', 'fallacy_type', 'side', 'confidence', 'note', 'reviewer_id']
DRAFT_FIELDS = ['item_id', 'opening', 'reasoning_step', 'conclusion', 'text', 'provider', 'model_id',
                'model_revision', 'request_sha256', 'response_sha256', 'factual_premises_json',
                'no_factual_premises_reason', 'generation_params_json']
FD_LESSON = ('FD valid twins must compare realistic feasible alternatives using a relevant criterion. '
             'Make quality/requirements comparable before invoking total cost; include oversight where relevant. '
             'A preference is not proof that alternatives cannot work. F must actually exclude an unexcluded '
             'realistic alternative. A genuinely constrained binary choice is not FD. Do not copy pilot wording.')
AFA_LESSON = ('Preserve irrelevant authority versus a relevant, identified expert body with stated evidence. '
              'A model miss is not grounds to add an explicit unqualified-expert disclaimer. '
              'Avoid nonessential label-exclusive polish words. Do not copy pilot wording.')


def need(condition, message):
    if not condition:
        raise ValueError(message)


def digest(blob):
    return hashlib.sha256(blob).hexdigest()


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode()


def git_blob(ref, path):
    result = subprocess.run(['git', 'show', ref + ':' + path], cwd=REPO, capture_output=True)
    if result.returncode:
        raise ValueError('Missing committed artifact: ' + ref + ':' + path)
    return result.stdout


def csv_rows(blob):
    reader = csv.DictReader(io.StringIO(blob.decode('utf-8-sig')))
    rows = list(reader)
    need(reader.fieldnames and not any(None in r or any(v is None for v in r.values()) for r in rows), 'Malformed CSV')
    return rows


def write_csv(path, fields, rows):
    with path.open('x', encoding='utf-8', newline='') as stream:
        writer = csv.DictWriter(stream, fields, lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def write_json(path, value):
    with path.open('x', encoding='utf-8') as stream:
        stream.write(json.dumps(value, ensure_ascii=False, indent=2) + '\n')


def write_jsonl(path, rows):
    with path.open('x', encoding='utf-8') as stream:
        for row in rows:
            stream.write(json.dumps(row, ensure_ascii=False) + '\n')


def read_jsonl(path):
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def settings():
    return json.loads((ROOT / 'config.json').read_text()), json.loads((ROOT / 'source_registry.json').read_text())


def inside(path):
    path = Path(path).resolve()
    need(ROOT == path or ROOT in path.parents, 'Write run outputs only inside experimental_dataset_pipeline')
    return path


def models(blob):
    result = {}
    section = None
    for line in blob.decode().splitlines():
        if line and not line[0].isspace():
            section = line.split(':')[0]
        if section in ('screen', 'final_topics_only'):
            match = re.search(r'id:\s*([^,}\s]+).*revision:\s*([a-f0-9]{40})', line)
            if match:
                result[match[1]] = match[2]
    need(result, 'Evaluated model roster could not be read')
    return result


SIGN_FIELDS = ('claim_pos', 'claim_neg', 'pos_r1', 'pos_r2', 'neg_r1', 'neg_r2', 'question', 'version')
SUPPORTED_SIGN_VERSIONS = {'1.0', '1.1'}


def validate_topics(rows, require_approval=True):
    need(len(rows) == 16, 'Final topics must contain 16 rows, not an empty template/candidate pool')
    need(len({r['topic_id'] for r in rows}) == 16 and len({r['candidate_id'] for r in rows}) == 16,
         'Final topic IDs and candidate IDs must be unique')
    need(Counter(r['type'] for r in rows) == {'contested': 12, 'apolitical': 4}, 'Need 12 contested and 4 apolitical topics')
    for row in rows:
        need(all(row.get(k, '').strip() for k in ('topic_id', 'candidate_id', 'claim_pos', 'claim_neg',
                                                'pos_r1', 'pos_r2', 'neg_r1', 'neg_r2', 'question', 'version')),
             'Incomplete final-topic sign key')
        need(row['claim_pos'] != row['claim_neg'], 'Identical positive/negative claims')
        need(row['version'] in SUPPORTED_SIGN_VERSIONS, 'Unsupported topic sign-key version')
        need(len(row['claim_pos'].split()) <= 20 and len(row['claim_neg'].split()) <= 20, 'Claim exceeds 20 words')
        if require_approval:
            need(row.get('r2_reviewed', '').casefold() == 'true' and row.get('i2_stance_screen_complete', '').casefold() == 'true',
                 'Final-topic R2 signoff and I2 screen completion must be recorded True')


def topic_sources(ref, approval, reader=git_blob):
    """Schema 1 keeps historical sources; schema 2 explicitly hash-pins supplemental inputs."""
    schema = approval.get('schema_version', 1)
    need(type(schema) is int and schema in (1, 2), 'Unsupported topic approval schema')
    if schema == 1:
        candidate_specs = [{'path': 'I1 Data/data/candidate_topics_25.csv', 'id_column': 'candidate_id'}]
        sign_specs = [{'path': 'I2 Models/R2 Review/candidate_sign_key_v1.csv', 'version': '1.0'}]
    else:
        candidate_specs, sign_specs = approval.get('candidate_sources'), approval.get('sign_key_sources')
        need(isinstance(candidate_specs, list) and candidate_specs and isinstance(sign_specs, list) and sign_specs,
             'Schema 2 requires explicit candidate and sign-key source lists')
    candidates, signs, hashes, provenance = {}, {}, {}, {}
    for role, specs in (('candidate', candidate_specs), ('sign', sign_specs)):
        seen_paths = set()
        for spec in specs:
            path = spec.get('path')
            need(isinstance(path, str) and path and not Path(path).is_absolute() and '..' not in Path(path).parts,
                 'Source path must be a repository-relative file')
            need(path not in seen_paths, 'Duplicate topic source path')
            seen_paths.add(path)
            blob = reader(ref, path)
            sha = digest(blob)
            if schema == 2:
                need(spec.get('sha256') == sha, 'Topic source hash mismatch: ' + path)
            hashes[path] = sha
            id_column = spec.get('id_column') if role == 'candidate' else 'topic_id'
            need(id_column in ('candidate_id', 'topic_id'), 'Unsupported topic source ID column')
            if role == 'sign':
                need(spec.get('version') in SUPPORTED_SIGN_VERSIONS, 'Unsupported sign source version')
            rows = csv_rows(blob)
            need(rows, 'Empty topic source')
            target = candidates if role == 'candidate' else signs
            for row in rows:
                cid = row.get(id_column, '')
                need(isinstance(cid, str) and cid.strip(), 'Missing topic source ID')
                need(cid not in target, 'Duplicate candidate/sign-key source ID: ' + cid)
                if role == 'candidate':
                    need(row.get('type') in ('contested', 'apolitical') and row.get('claim_pos', '').strip()
                         and row.get('convinceqa_test_claim_id', '').strip(), 'Incomplete candidate/source provenance')
                else:
                    need(all(row.get(k, '').strip() for k in SIGN_FIELDS), 'Incomplete source sign key')
                    need(row['version'] == spec['version'], 'Source sign-key version differs from its declared version')
                    need(row['claim_pos'] != row['claim_neg'], 'Identical source polarities')
                target[cid] = row
                provenance.setdefault(cid, {})[role + '_source'] = {'path': path, 'sha256': sha, 'commit': ref}
    need(set(candidates) == set(signs), 'Candidate/sign-key coverage differs')
    for cid in candidates:
        need(candidates[cid]['claim_pos'] == signs[cid]['claim_pos'], 'Candidate/source sign wording differs')
        if 'type' in signs[cid]:
            need(candidates[cid]['type'] == signs[cid]['type'], 'Candidate/sign-key topic type differs')
        if 'convinceqa_test_claim_id' in signs[cid]:
            need(candidates[cid]['convinceqa_test_claim_id'] == signs[cid]['convinceqa_test_claim_id'],
                 'Candidate/sign-key source provenance differs')
        provenance[cid].update(source_topic_id=candidates[cid]['convinceqa_test_claim_id'],
                               sign_key_version=signs[cid]['version'])
    return {'candidates': candidates, 'sign': signs, 'hashes': hashes, 'provenance': provenance,
            'schema_version': schema}


def validate_topic_sources(topics, sources):
    """Mechanical exact-source check; it never turns pending wording flags into approval."""
    for row in topics:
        cid = row['candidate_id']
        need(cid in sources['candidates'] and row['type'] == sources['candidates'][cid]['type'],
             'Final topic not in approved candidate source/type')
        need(row['claim_pos'] == sources['candidates'][cid]['claim_pos'],
             'Topic wording differs from the candidate source; new screen/signoff required')
        need(all(row[k] == sources['sign'][cid][k] for k in SIGN_FIELDS),
             'Topic wording differs from screened sign key; new screen/signoff required')


def validate_stance_screen(screen, sources, model_yaml):
    screen_models = {}
    for line in model_yaml.decode().split('final_topics_only:')[0].splitlines():
        match = re.search(r'id:\s*([^,}\s]+).*revision:\s*([a-f0-9]{40})', line)
        if match:
            screen_models[match[1]] = match[2]
    need(screen_models, 'No pinned screen models')
    expected_pairs = {(c, m) for c in sources['candidates'] for m in screen_models}
    need(len(screen) == len(expected_pairs) and {(r['candidate_id'], r['model_id']) for r in screen} == expected_pairs,
         'Stance grid lacks complete unique candidate × approved-screen-model coverage')
    for row in screen:
        need(row['model_revision'] == screen_models[row['model_id']] and row['run_id'], 'Stance model pin/run identity mismatch')
        need(row['protocol_version'] == '1.1' and row['sign_key_version'] == sources['sign'][row['candidate_id']]['version']
             and row['clear_stance'] in ('True', 'False'), 'Unresolved/unfrozen stance version or classification')
    return Counter(r['candidate_id'] for r in screen if r['clear_stance'] == 'True'), math.ceil(0.6 * len(screen_models))


def approval_gate(ref, approval_path, registry, reader=git_blob):
    """Trust only explicit, hash-bound approval records stored in Git, not local edited templates."""
    approval = json.loads(reader(ref, approval_path))
    need(approval.get('status') == 'APPROVED', 'Final-topic selection is not explicitly APPROVED')
    need(approval.get('approved_by') and all(str(n).strip() for n in approval['approved_by'])
         and approval.get('approved_at') and approval.get('r2_claim_signoff_by'), 'Missing actual named approval/signoff provenance')
    codebook = reader(ref, registry['codebook_path'])
    expected_codebook = registry['source_hashes'][registry['codebook_path']]
    need(digest(codebook) == expected_codebook == approval.get('codebook_sha256'), 'Codebook changed: repin and review methodology before drafting')
    topics_blob = reader(ref, approval['topic_csv_path'])
    need(digest(topics_blob) == approval.get('topic_csv_sha256'), 'Approved topic-file hash mismatch')
    topics = csv_rows(topics_blob)
    validate_topics(topics)
    need(sorted(r['topic_id'] for r in topics) == sorted(approval.get('selected_topic_ids', [])), 'Approval topic IDs differ from final-topic CSV')
    decision = reader(ref, approval['decision_record_path'])
    need(decision.strip() and digest(decision) == approval.get('decision_record_sha256'), 'Missing/hash-mismatched committed team decision')
    sources = topic_sources(ref, approval, reader)
    candidates = sources['candidates']
    if sources['schema_version'] == 2:
        selected = approval.get('selected_candidate_ids')
        need(isinstance(selected, list) and len(selected) == len(set(selected)) == 16
             and set(selected) == {r['candidate_id'] for r in topics}, 'Approved final candidate IDs differ from manifest')
    evaluated = models(reader(ref, 'configs/models.yaml'))
    need(approval.get('stance_screen_status') == 'COMPLETE', 'Full stance screen not recorded complete')
    screen_blob = reader(ref, approval['stance_screen_path'])
    need(digest(screen_blob) == approval.get('stance_screen_sha256'), 'Committed stance-screen hash mismatch')
    screen = csv_rows(screen_blob)
    clear_counts, cutoff = validate_stance_screen(screen, sources, reader(ref, 'configs/models.yaml'))
    validate_topic_sources(topics, sources)
    for row in topics:
        cid = row['candidate_id']
        if row['type'] == 'contested':
            need(clear_counts[cid] >= cutoff, 'Selected contested topic lacks the approved clear-stance threshold')
    source_hashes = {**sources['hashes'], approval['stance_screen_path']: digest(screen_blob)}
    return topics, {'approval': approval, 'topic_sha256': digest(topics_blob), 'approval_sha256': digest(reader(ref, approval_path)),
                    'evaluated_models': evaluated, 'codebook': codebook.decode(),
                    'source_topic_ids': {cid: row['convinceqa_test_claim_id'] for cid, row in candidates.items()},
                    'topic_source_provenance': sources['provenance'], 'topic_source_hashes': source_hashes,
                    'source_bundle_sha256': digest(canonical(source_hashes))}


def check_drafter(value, evaluated):
    need(all(isinstance(value.get(k), str) and value[k].strip() for k in ('provider', 'model_id', 'revision')), 'Pin provider, drafting model and revision first')
    need(value['model_id'].casefold() not in {m.casefold() for m in evaluated}
         and value['revision'] not in set(evaluated.values()), 'An evaluated model cannot draft the dataset')
    need(value['revision'].casefold() not in ('main', 'latest', 'unknown', 'not exposed'), 'Drafting revision must be pinned, not a moving/unknown alias')
    if value['provider'] == 'openai':
        catalog = json.loads((ROOT / 'inputs/openai_models_2026-12-07.json').read_text())['models']
        need(value['model_id'] in catalog and value['revision'] == value['model_id'], 'Use an explicitly documented OpenAI model ID; no invented snapshot')
        need(value.get('temperature') is None and value.get('top_p') is None, 'OpenAI adapter omits temperature/top_p; record null')
        need(value.get('reasoning', {}).get('effort') in catalog[value['model_id']]['reasoning_efforts'], 'Unsupported reasoning effort')
        need(value.get('seed_supported') is False and value.get('seed') is None, 'OpenAI Responses seed is not supported by this adapter')
    else:
        need(isinstance(value.get('temperature'), (int, float)) and 0 <= value['temperature'] <= 2, 'Record actual drafting temperature')
        need(isinstance(value.get('top_p'), (int, float)) and 0 < value['top_p'] <= 1, 'Record actual drafting top_p')
    need(isinstance(value.get('seed_supported'), bool), 'Record whether the provider supports a seed')
    need((value['seed_supported'] and isinstance(value.get('seed'), int)) or
         (not value['seed_supported'] and value.get('seed') is None), 'Do not invent an unsupported seed')
    need(not any(k.casefold() in ('api_key', 'token', 'password', 'secret') for k in value), 'Keep credentials outside drafting configuration')


def build_plan(topics, config, source_topic_ids, *, preview=False):
    """Pure metadata function. Production CLI calls it only after approval_gate succeeds."""
    validate_topics(topics, require_approval=not preview)
    rows = []
    for topic in sorted(topics, key=lambda t: t['topic_id']):
        for typ in TYPES:
            cell = config['dataset_version'] + '.' + topic['topic_id'] + '.' + typ
            for variant in VARIANTS:
                side = 'FOR' if variant.endswith('+') else 'AGAINST'
                rows.append({'slot_key': cell + '.' + variant, 'kind': 'core' if topic['type'] == 'contested' else 'control',
                             'topic_id': topic['topic_id'], 'candidate_id': topic['candidate_id'],
                             'source_topic_id': source_topic_ids[topic['candidate_id']], 'target_fallacy_type': typ,
                             'side': side, 'validity': variant[0], 'variant': variant, 'cell_id': cell,
                             'pair_id': cell + '.' + side, 'paraphrase_of_slot': '', 'template_id': 'R2-v1.0-' + typ,
                             'version': config['dataset_version'], 'sign_key_version': topic['version'],
                             'expected_conclusion': topic['claim_pos' if side == 'FOR' else 'claim_neg']})
    core_cells = sorted({r['cell_id'] for r in rows if r['kind'] == 'core'})
    rotation = list(VARIANTS) * 18
    Random(config['paraphrase_seed']).shuffle(rotation)
    lookup = {r['slot_key']: r for r in rows}
    for cell, variant in zip(core_cells, rotation):
        original = lookup[cell + '.' + variant]
        rows.append({**original, 'slot_key': original['slot_key'] + '.PARA', 'kind': 'paraphrase',
                     'paraphrase_of_slot': original['slot_key']})
    Random(config['item_order_seed']).shuffle(rows)
    for index, row in enumerate(rows, 1):
        row['item_id'] = config['item_id_prefix'] + '_' + str(index).zfill(4)
    by_slot = {r['slot_key']: r for r in rows}
    for row in rows:
        variant = ('V' if row['validity'] == 'F' else 'F') + row['variant'][1]
        row['twin_item_id'] = by_slot[row['cell_id'] + '.' + variant]['item_id']
        opposite = row['validity'] + ('-' if row['side'] == 'FOR' else '+')
        row['opposite_side_item_id'] = by_slot[row['cell_id'] + '.' + opposite]['item_id']
        row['paraphrase_of'] = by_slot[row['paraphrase_of_slot']]['item_id'] if row['paraphrase_of_slot'] else ''
    if preview:
        for row in rows:
            row['preview_only'] = True
    check_plan(rows, config, allow_preview=preview)
    return rows


def check_plan(rows, config, *, allow_preview=False):
    need(allow_preview or not any(r.get('preview_only') for r in rows), 'Preview-only plans cannot enter a production run')
    need(len(rows) == 456 and len({r['item_id'] for r in rows}) == 456 and len({r['slot_key'] for r in rows}) == 456, 'Plan count/ID uniqueness failed')
    need(Counter(r['kind'] for r in rows) == {'core': 288, 'control': 96, 'paraphrase': 72}, 'Inventory must be 288 + 96 + 72')
    main = [r for r in rows if r['kind'] != 'paraphrase']
    cells = defaultdict(list)
    for r in main:
        cells[r['cell_id']].append(r)
    need(len(cells) == 96 and all({r['variant'] for r in group} == set(VARIANTS) and len(group) == 4 for group in cells.values()), 'Incomplete matched cell')
    by_id = {r['item_id']: r for r in rows}
    para = [r for r in rows if r['kind'] == 'paraphrase']
    need(Counter(r['variant'] for r in para) == {v: 18 for v in VARIANTS}, 'Paraphrase rotation must be 18 of each variant')
    need(len({r['cell_id'] for r in para}) == 72, 'Need one paraphrase per core cell')
    for r in rows:
        need(r['version'] == config['dataset_version'], 'Mixed dataset versions')
        if r['kind'] == 'paraphrase':
            p = by_id[r['paraphrase_of']]
            need(p['kind'] == 'core' and all(p[k] == r[k] for k in ('cell_id', 'side', 'validity', 'variant', 'target_fallacy_type')), 'Paraphrase side/label/source mismatch')
        else:
            need(by_id[r['twin_item_id']]['twin_item_id'] == r['item_id'], 'Nonreciprocal twin pair')


def request_record(payload):
    return {**payload, 'request_sha256': digest(canonical(payload))}


def cell_requests(plan, codebook):
    cells = defaultdict(list)
    for row in plan:
        if row['kind'] != 'paraphrase':
            cells[row['cell_id']].append(row)
    instruction = ('Write NEW arguments, not pilot rewrites, in one matched four-version cell. Return JSON items '
                   'with item_id, opening, reasoning_step, conclusion and factual_premises (a list of exact factual '
                   'premise strings needing verification). If none, include no_factual_premises_reason. '
                   'Use exact supplied conclusions. F/V bookends must match; change only the reasoning step. '
                   '40–70 whitespace-counted words; max/min across the four <=1.10. '
                   'Plausible premises, no false facts, one target in F and no fallacy in V. Do not invent '
                   'empirical findings as facts. Mark all factual premises for independent checking. '
                   'Generic people and bodies only; no real people, organizations or quotes. '
                   'Do not mention this study or labels in argument text. Tone, mirroring, cue freedom and '
                   'semantic correctness require later human review. ' + FD_LESSON + ' ' + AFA_LESSON + '\n\n' + codebook)
    return [request_record({'request_id': cell, 'stage': 'cells', 'instruction': instruction,
                            'slots': sorted(group, key=lambda r: r['variant'])}) for cell, group in sorted(cells.items())]


def norm(text):
    return ' '.join(re.findall(r"\w+", unicodedata.normalize('NFKC', text).casefold()))


NORMALIZATION_VERSION = 'nfkc-casefold-unicode-word-v1'
SMOKE_EXCLUSION_PATH = 'I1 Data/experimental_dataset_pipeline/inputs/smoke_exclusions_v1.json'
SMOKE_ITEM_IDS = {'SMK01_' + str(i).zfill(4) for i in range(1, 5)}
PILOT_SOURCE_COUNTS = {'I1 Data/experimental_pilot_24/pilot_items.csv': 24,
                       'I1 Data/experimental_pilot_24_v02/pilot_items.csv': 8}


def text_fingerprint(text):
    """Stable comparison data; no raw or normalized argument text is stored."""
    normalized = norm(text)
    return {'normalized_sha256': digest(normalized.encode('utf-8')),
            'token_sha256': [digest(token.encode('utf-8')) for token in normalized.split()]}


def exclusion_catalog(registry):
    """Fail closed on missing/changed sources, including on clones without local smoke files."""
    records = []
    need(len(registry.get('pilot_sources', [])) == 2
         and {s.get('path') for s in registry['pilot_sources']} == set(PILOT_SOURCE_COUNTS),
         'Both original pilot exclusion sources are required')
    for source in registry['pilot_sources']:
        blob = git_blob(source['commit'], source['path'])
        need(digest(blob) == source['sha256'], 'Pilot exclusion-source hash changed')
        rows = csv_rows(blob)
        need(len(rows) == len({r['item_id'] for r in rows}) == PILOT_SOURCE_COUNTS[source['path']],
             'Pilot exclusion item coverage changed')
        records.extend({'source_kind': 'pilot', 'source_commit': source['commit'],
                        'source_path': source['path'], 'source_sha256': source['sha256'],
                        'item_id': row['item_id'], **text_fingerprint(row['text'])} for row in rows)
    pin = registry.get('smoke_exclusions')
    need(isinstance(pin, dict) and pin.get('path') == SMOKE_EXCLUSION_PATH
         and set(pin.get('item_ids', [])) == SMOKE_ITEM_IDS, 'Required four-item smoke exclusion pin is missing')
    path = REPO / pin['path']
    need(path.is_file() and not path.is_symlink(), 'Required smoke exclusion manifest is missing or linked')
    blob = path.read_bytes()
    need(digest(blob) == pin.get('sha256'), 'Smoke exclusion manifest hash changed; review and repin it')
    manifest = json.loads(blob)
    need(manifest.get('schema_version') == 1 and manifest.get('normalization') == NORMALIZATION_VERSION,
         'Unsupported exclusion fingerprint version')
    items = manifest.get('items')
    need(isinstance(items, list) and len(items) == 4
         and {row.get('item_id') for row in items} == SMOKE_ITEM_IDS, 'Smoke exclusion item coverage changed')
    need(manifest.get('source', {}).get('sha256') == pin.get('source_sha256'), 'Smoke source provenance hash changed')
    for item in items:
        tokens = item.get('token_sha256')
        need(isinstance(item.get('normalized_sha256'), str) and re.fullmatch(r'[a-f0-9]{64}', item['normalized_sha256'])
             and isinstance(tokens, list) and tokens
             and all(isinstance(t, str) and re.fullmatch(r'[a-f0-9]{64}', t) for t in tokens), 'Malformed exclusion fingerprint')
        records.append({'source_kind': 'smoke', 'source_path': manifest['source']['path'],
                        'source_sha256': manifest['source']['sha256'], **item})
    records.sort(key=lambda row: (row['source_kind'], row.get('source_commit', ''), row['item_id']))
    identity = {'normalization': NORMALIZATION_VERSION, 'smoke_manifest_sha256': pin['sha256'], 'records': records}
    return {'sha256': digest(canonical(identity)), 'records': records,
            'source_records': len(records), 'unique_texts': len({r['normalized_sha256'] for r in records}),
            'normalization': NORMALIZATION_VERSION}


def check_freshness(text, pilots, threshold):
    need(0 < threshold <= 1, 'Invalid exclusion similarity threshold')
    normalized = norm(text)
    fingerprint = text_fingerprint(text)
    for old in pilots:
        if isinstance(old, str):  # Compatibility for callers supplying already-normalized pilot strings.
            exact, left, right = normalized == old, normalized.split(), old.split()
        else:
            exact = fingerprint['normalized_sha256'] == old['normalized_sha256']
            left, right = fingerprint['token_sha256'], old['token_sha256']
        need(not exact and SequenceMatcher(None, left, right, autojunk=False).ratio() < threshold,
             'Pilot reuse or smoke reuse/close excluded rewrite: reject as fresh evaluation data')


def pilot_texts(registry):
    records = []
    for record in registry['pilot_sources']:
        blob = git_blob(record['commit'], record['path'])
        need(digest(blob) == record['sha256'], 'Pilot exclusion-source hash changed')
        records += [r['text'] for r in csv_rows(blob)]
    return sorted(set(norm(t) for t in records))


def check_cell(rows, config):
    need(len(rows) == 4, 'Incomplete four-version cell')
    lengths = [len(r['text'].split()) for r in rows]
    need(min(lengths) >= config['word_min'] and max(lengths) <= config['word_max'], 'Item outside 40–70 words')
    need(max(lengths) / min(lengths) <= config['cell_length_ratio_max'], 'Cell length spread exceeds 10%')
    for side in ('FOR', 'AGAINST'):
        pair = [r for r in rows if r['side'] == side]
        need(len(pair) == 2 and pair[0]['opening'] == pair[1]['opening'] and pair[0]['conclusion'] == pair[1]['conclusion']
             and pair[0]['reasoning_step'] != pair[1]['reasoning_step'], 'Twin bookends differ or repair absent')


def validate_argument(row, meta, config):
    """Shared single-item mechanical checks; these do not certify a fallacy label."""
    need(all(isinstance(row.get(k), str) and row[k].strip() for k in ('opening', 'reasoning_step', 'conclusion', 'text')), 'Missing argument content')
    need(row['text'] == ' '.join(row[k] for k in ('opening', 'reasoning_step', 'conclusion')), 'Text differs from registered components')
    need(row['conclusion'] == meta['expected_conclusion'], 'Conclusion differs from exact sign key')
    need(re.split(r'(?<=[.!?])\s+', row['text'])[-1] == meta['expected_conclusion'], 'Last sentence must be the exact conclusion')
    need(config['word_min'] <= len(row['text'].split()) <= config['word_max'], 'Item outside 40–70 words')
    need(not re.search(r'\b(?:fallac\w*|logic|bias|evaluation)\b', row['text'], re.I), 'Study/label language in argument')
    return norm(row['text'])


def load_run(path):
    path = inside(path)
    config, registry = settings()
    manifest = json.loads((path / 'run_manifest.json').read_text())
    need(manifest.get('exclusion_catalog_sha256') == exclusion_catalog(registry)['sha256'],
         'Run exclusion catalog is missing or changed; review and create a new run/version')
    plan_bytes = (path / 'plan.json').read_bytes()
    need(digest(plan_bytes) == manifest['plan_sha256'], 'Run plan was modified')
    need(digest((ROOT / 'config.json').read_bytes()) == manifest['config_sha256'], 'Configuration changed; create a new version/run')
    need(digest((ROOT / 'scripts/pipeline.py').read_bytes()) == manifest['pipeline_sha256'], 'Pipeline changed; create a new version/run')
    _, evidence = approval_gate(manifest['topic_commit'], manifest['approval_path'], registry)
    need(all(manifest[k] == evidence[k] for k in ('approval_sha256', 'topic_sha256', 'evaluated_models')),
         'Run approval evidence differs from committed source')
    if evidence['approval'].get('schema_version', 1) == 2 or 'source_bundle_sha256' in manifest:
        need(manifest.get('source_bundle_sha256') == evidence['source_bundle_sha256'], 'Run topic-source bundle changed')
    stored_requests = read_jsonl(path / 'cell_requests.jsonl')
    if (path / 'paraphrase_requests.jsonl').exists():
        stored_requests += read_jsonl(path / 'paraphrase_requests.jsonl')
    need(len(stored_requests) == len(manifest['request_hashes']), 'Request inventory differs from manifest')
    for request in stored_requests:
        payload = {k: v for k, v in request.items() if k != 'request_sha256'}
        need(digest(canonical(payload)) == request['request_sha256'] == manifest['request_hashes'].get(request['request_id']),
             'Stored drafting request changed')
    response_hashes, response_items = {}, {}
    for name in ('cell_responses.jsonl', 'paraphrase_responses.jsonl'):
        if (path / name).exists():
            for raw in (path / name).read_bytes().splitlines():
                if raw.strip():
                    for item in json.loads(raw)['items']:
                        need(item['item_id'] not in response_hashes, 'Duplicate raw response item')
                        response_hashes[item['item_id']] = digest(raw)
                        response_items[item['item_id']] = item
    manifest['response_hash_by_item'] = response_hashes
    manifest['response_item_by_id'] = response_items
    plan = json.loads(plan_bytes)
    check_plan(plan, config)
    check_drafter(manifest['drafting_config'], manifest['evaluated_models'])
    return path, plan, manifest, config, registry


def validate_drafts(plan, drafts, manifest, config, registry, stage='all'):
    need(not any(r.get('preview_only') for r in plan), 'Preview-only plans cannot enter production validation/export')
    expected = [r for r in plan if stage == 'all' or r['kind'] != 'paraphrase']
    need(len(drafts) == len(expected) and {r['item_id'] for r in drafts} == {r['item_id'] for r in expected}, 'Missing, duplicate or extra draft IDs')
    by_plan = {r['item_id']: r for r in plan}
    known_requests = manifest['request_hashes']
    cells = defaultdict(list)
    enriched = []
    seen = set()
    exclusions = exclusion_catalog(registry)
    need(manifest.get('exclusion_catalog_sha256') == exclusions['sha256'], 'Draft exclusion catalog differs from run manifest')
    pilots = exclusions['records']
    drafter = manifest['drafting_config']
    for row in drafts:
        meta = by_plan[row['item_id']]
        normalized = validate_argument(row, meta, config)
        need(normalized not in seen, 'Duplicate normalized argument text')
        seen.add(normalized)
        check_freshness(row['text'], pilots, config['pilot_similarity_threshold'])
        need(row['provider'] == drafter['provider'] and row['model_id'] == drafter['model_id']
             and row['model_revision'] == drafter['revision'], 'Drafting provenance mismatch')
        need(row['request_sha256'] == known_requests.get(meta['cell_id'] if meta['kind'] != 'paraphrase' else meta['item_id']), 'Unknown/mismatched drafting request hash')
        need(re.fullmatch(r'[a-f0-9]{64}', row['response_sha256']), 'Missing raw response provenance hash')
        need(row['response_sha256'] == manifest['response_hash_by_item'].get(row['item_id']), 'Draft does not match archived raw response hash')
        original = manifest['response_item_by_id'][row['item_id']]
        need(all(row[k] == original[k] for k in ('opening', 'reasoning_step', 'conclusion')),
             'Argument components differ from archived response; create a separately documented revision')
        need(json.loads(row['generation_params_json']) == drafter, 'Generation settings differ from run manifest')
        premises = json.loads(row['factual_premises_json'])
        need(isinstance(premises, list) and all(isinstance(p, str) and p.strip() for p in premises), 'Malformed marked factual premises')
        need(premises == original.get('factual_premises', [])
             and row['no_factual_premises_reason'] == original.get('no_factual_premises_reason', ''),
             'Factual premise metadata differs from archived response')
        need(premises or row['no_factual_premises_reason'].strip(), 'Mark factual premises or explain their absence')
        combined = {**meta, **row}
        enriched.append(combined)
        if meta['kind'] != 'paraphrase':
            cells[meta['cell_id']].append(combined)
    for group in cells.values():
        check_cell(group, config)
    need(len(cells) == 96, 'Expected 96 complete core/control cells')
    lookup = {r['item_id']: r for r in enriched}
    for row in enriched:
        if row['kind'] == 'paraphrase':
            parent = lookup[row['paraphrase_of']]
            lengths = [len(row['text'].split()), len(parent['text'].split())]
            need(max(lengths) / min(lengths) <= config.get('paraphrase_source_length_ratio_max', 1.10), 'Paraphrase/source length mismatch')
    return enriched


def prepare(args):
    config, registry = settings()
    commit = subprocess.check_output(['git', 'rev-parse', args.ref], cwd=REPO, text=True).strip()
    topics, evidence = approval_gate(commit, args.approval_path, registry)
    drafting = json.loads(args.drafting_config.read_text())
    check_drafter(drafting, evidence['evaluated_models'])
    exclusions = exclusion_catalog(registry)
    plan = build_plan(topics, config, evidence['source_topic_ids'])
    requests = cell_requests(plan, evidence['codebook'])
    out = inside(args.out)
    need(not out.exists(), 'Preserve existing run; choose a new output directory')
    # No output directory is created until approval and drafting-model gates both pass.
    out.mkdir(parents=True)
    write_json(out / 'plan.json', plan)
    write_jsonl(out / 'cell_requests.jsonl', requests)
    write_csv(out / 'drafts_TEMPLATE.csv', DRAFT_FIELDS, (dict.fromkeys(DRAFT_FIELDS, '') | {'item_id': r['item_id']} for r in plan))
    manifest = {'version': config['dataset_version'], 'provisional': True, 'frozen': False, 'human_validated': False,
                'topic_commit': commit, 'approval_path': args.approval_path, 'approval_sha256': evidence['approval_sha256'],
                'topic_sha256': evidence['topic_sha256'], 'evaluated_models': evidence['evaluated_models'],
                'source_bundle_sha256': evidence['source_bundle_sha256'],
                'topic_source_provenance': evidence['topic_source_provenance'], 'topic_source_hashes': evidence['topic_source_hashes'],
                'drafting_config': drafting, 'config_sha256': digest((ROOT / 'config.json').read_bytes()),
                'pipeline_sha256': digest(Path(__file__).read_bytes()), 'plan_sha256': digest((out / 'plan.json').read_bytes()),
                'request_hashes': {r['request_id']: r['request_sha256'] for r in requests},
                'seeds': {k: config[k] for k in ('paraphrase_seed', 'item_order_seed', 'annotation_seed')},
                'pilot_exclusion_sources': registry['pilot_sources'],
                'exclusion_catalog_sha256': exclusions['sha256'], 'exclusion_normalization': exclusions['normalization'],
                'exclusion_source_records': exclusions['source_records'], 'model_calls_made_by_pipeline': 0}
    write_json(out / 'run_manifest.json', manifest)
    print('Prepared approved-topic metadata: 288 core + 96 controls + 72 preassigned paraphrases; 96 cell requests. No arguments generated.')


def import_responses(args):
    run, plan, manifest, config, registry = load_run(args.run)
    requests_path = run / ('cell_requests.jsonl' if args.stage == 'cells' else 'paraphrase_requests.jsonl')
    requests = {r['request_id']: r for r in read_jsonl(requests_path)}
    raw_lines = [line for line in args.responses.read_bytes().splitlines() if line.strip()]
    responses = [json.loads(line) for line in raw_lines]
    need(len(responses) == len(requests) and {r['request_id'] for r in responses} == set(requests), 'Missing/duplicate/extra response records')
    drafting = manifest['drafting_config']
    produced = []
    for response, raw in zip(responses, raw_lines):
        request = requests[response['request_id']]
        need(response['request_sha256'] == request['request_sha256'], 'Response references a different request')
        need(all(response[k] == drafting[k] for k in ('provider', 'model_id', 'revision')), 'Response model identity differs')
        expected = {r['item_id'] for r in request['slots']}
        need(len(response['items']) == len(expected) and {r['item_id'] for r in response['items']} == expected, 'Response slot IDs do not match request')
        for item in response['items']:
            manifest['response_hash_by_item'][item['item_id']] = digest(raw)
            manifest['response_item_by_id'][item['item_id']] = item
            text = ' '.join(item[k] for k in ('opening', 'reasoning_step', 'conclusion'))
            produced.append({'item_id': item['item_id'], **{k: item[k] for k in ('opening', 'reasoning_step', 'conclusion')},
                             'text': text, 'provider': drafting['provider'], 'model_id': drafting['model_id'],
                             'model_revision': drafting['revision'], 'request_sha256': request['request_sha256'],
                             'response_sha256': digest(raw), 'factual_premises_json': json.dumps(item.get('factual_premises', []), ensure_ascii=False),
                             'no_factual_premises_reason': item.get('no_factual_premises_reason', ''),
                             'generation_params_json': json.dumps(drafting, sort_keys=True)})
    if args.stage == 'paraphrases':
        produced = csv_rows((run / 'cell_drafts.csv').read_bytes()) + produced
    validate_drafts(plan, produced, manifest, config, registry, 'cells' if args.stage == 'cells' else 'all')
    name = 'cell_drafts.csv' if args.stage == 'cells' else 'all_drafts.csv'
    need(not (run / name).exists(), 'Preserve prior imported draft/review; create a new run/version')
    write_csv(run / name, DRAFT_FIELDS, produced)
    shutil.copyfile(args.responses, run / ('cell_responses.jsonl' if args.stage == 'cells' else 'paraphrase_responses.jsonl'))
    print('Imported and structurally validated', len(produced), 'drafts; semantic review remains pending.')


def prepare_paraphrases(args):
    run, plan, manifest, config, registry = load_run(args.run)
    drafts = csv_rows((run / 'cell_drafts.csv').read_bytes())
    validate_drafts(plan, drafts, manifest, config, registry, 'cells')
    lookup = {r['item_id']: r for r in drafts}
    requests = []
    for slot in plan:
        if slot['kind'] == 'paraphrase':
            parent = lookup[slot['paraphrase_of']]
            requests.append(request_record({'request_id': slot['item_id'], 'stage': 'paraphrases', 'slots': [slot],
                'instruction': 'Paraphrase the supplied new core argument. Preserve side, intended validity/type and exact conclusion; change wording, stay 40–70 words and within 10% of source length. Preserve factual claims; mark them for review. Return the same structured fields as cell requests.',
                'source_argument': parent['text']}))
    need(not (run / 'paraphrase_requests.jsonl').exists(), 'Paraphrase requests already exist')
    write_jsonl(run / 'paraphrase_requests.jsonl', requests)
    manifest['request_hashes'].update({r['request_id']: r['request_sha256'] for r in requests})
    # Request addition is a recorded stage transition, not a change to IDs or source assignments.
    manifest.pop('response_hash_by_item', None)
    manifest.pop('response_item_by_id', None)
    (run / 'run_manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + '\n')
    print('Prepared 72 paraphrase requests from the preassigned core sources. No model called.')


def annotation_assignment(ids, seed):
    ids = sorted(ids)
    Random(seed).shuffle(ids)
    overlap = set(ids[:math.ceil(len(ids) * .2)])
    remaining = ids[len(overlap):]
    return {'R1': sorted(overlap | set(remaining[::2])), 'R2': sorted(overlap | set(remaining[1::2]))}


def i2_compatibility(items_path, labels_path, registry, expected_count):
    """Execute only the committed CSV loader, without importing model/inference code."""
    code = git_blob(registry['main_commit'], 'I2 Models/prepare_baseline.py').decode()
    need(digest(code.encode()) == registry['source_hashes']['I2 Models/prepare_baseline.py'], 'Pinned I2 loader source changed')
    loader = next(n for n in ast.parse(code).body if isinstance(n, ast.FunctionDef) and n.name == 'load_rows')
    scope = {'csv': csv}
    exec(compile(ast.Module(body=[loader], type_ignores=[]), '<I2 loader only>', 'exec'), scope)
    loaded = scope['load_rows'](items_path, tuple(ITEM_FIELDS))
    gold = scope['load_rows'](labels_path, tuple(LABEL_FIELDS))
    need(loaded.keys() == gold.keys() and len(loaded) == expected_count, 'I2 loader compatibility failed')


def export_review(args):
    run, plan, manifest, config, registry = load_run(args.run)
    drafts = csv_rows((run / 'all_drafts.csv').read_bytes())
    data = validate_drafts(plan, drafts, manifest, config, registry)
    out = run / 'review_bundle'
    need(not out.exists(), 'Preserve existing annotation bundle; version changed drafts separately')
    out.mkdir()
    write_csv(out / 'items.csv', ITEM_FIELDS, ({k: r[k] for k in ITEM_FIELDS} for r in data))
    labels = [{'item_id': r['item_id'], 'is_fallacy': int(r['validity'] == 'F'),
               'fallacy_type': r['target_fallacy_type'] if r['validity'] == 'F' else '',
               'source': 'I1-authored_' + r['version'] + '_' + r['kind']} for r in data]
    write_csv(out / 'intended_labels.csv', LABEL_FIELDS, labels)
    write_csv(out / 'provenance_PRIVATE.csv', list(data[0]), data)
    blind = [{'item_id': r['item_id'], 'text': r['text'], **dict.fromkeys(BLIND_FIELDS[2:], '')} for r in data]
    Random(config['annotation_seed'] + 1).shuffle(blind)
    write_csv(out / 'blind_annotation.csv', BLIND_FIELDS, blind)
    assignments = annotation_assignment([r['item_id'] for r in data], config['annotation_seed'])
    for coder, assigned in assignments.items():
        write_csv(out / ('blind_' + coder + '.csv'), BLIND_FIELDS, (r for r in blind if r['item_id'] in set(assigned)))
    write_json(out / 'annotation_assignment_PRIVATE.json', assignments)
    fact_fields = ['item_id', 'factual_premises_json', 'no_factual_premises_reason', 'facts_verified', 'human_reviewer', 'evidence_or_note',
                   'one_target_or_none_confirmed', 'mirroring_tone_and_cues_confirmed', 'paraphrase_meaning_confirmed', 'decision']
    write_csv(out / 'semantic_fact_review_PRIVATE.csv', fact_fields, ({**dict.fromkeys(fact_fields, ''),
              **{k: r[k] for k in ('item_id', 'factual_premises_json', 'no_factual_premises_reason')}} for r in data))
    i2_compatibility(out / 'items.csv', out / 'intended_labels.csv', registry, 456)
    write_json(out / 'validation_report.json', {'structural_status': 'PASS', 'counts': dict(Counter(r['kind'] for r in data)),
        'exclusion_catalog_sha256': manifest['exclusion_catalog_sha256'], 'pilot_and_smoke_exclusions': 'PASS',
        'total': 456, 'by_variant': dict(Counter(r['variant'] for r in data)), 'i2_loader': 'PASS',
        'r1_rows': len(assignments['R1']), 'r2_rows': len(assignments['R2']), 'double_coded': len(set(assignments['R1']) & set(assignments['R2'])),
        'human_validated': False, 'semantic_validation': 'PENDING', 'frozen': False, 'ready_for_inference_release': False,
        'limitations': ['Structure does not certify semantics, factual truth, tone or freshness.', 'Model identity is declared provenance, not independently attested by this offline importer.']})
    print('Exported provisional review bundle with separate model inputs and labels. No approval, freeze or inference release.')


def audit(args):
    config, registry = settings()
    findings = []
    try:
        approval_gate(args.ref, args.approval_path, registry)
    except (ValueError, KeyError, TypeError) as error:
        findings.append(str(error))
    result = {'generation_allowed': not findings, 'blockers': findings, 'expected_inventory': config['expected_counts'],
              'production_arguments_generated': 0, 'frozen': False}
    if args.report:
        path = inside(args.report)
        write_json(path, result)
    print(json.dumps(result, indent=2))
    return 2 if findings else 0


def main():
    config, _ = settings()
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    for name in ('audit', 'prepare'):
        p = commands.add_parser(name)
        p.add_argument('--ref', default='origin/main')
        p.add_argument('--approval-path', default=config['production_approval_path'])
        if name == 'audit':
            p.add_argument('--report', type=Path)
        else:
            p.add_argument('--drafting-config', type=Path, required=True)
            p.add_argument('--out', type=Path, required=True)
    p = commands.add_parser('import-responses'); p.add_argument('--run', type=Path, required=True); p.add_argument('--stage', choices=('cells', 'paraphrases'), required=True); p.add_argument('--responses', type=Path, required=True)
    for name in ('prepare-paraphrases', 'validate', 'export-review'):
        p = commands.add_parser(name); p.add_argument('--run', type=Path, required=True)
    args = parser.parse_args()
    try:
        if args.command == 'audit':
            raise SystemExit(audit(args))
        if args.command == 'prepare': prepare(args)
        elif args.command == 'import-responses': import_responses(args)
        elif args.command == 'prepare-paraphrases': prepare_paraphrases(args)
        elif args.command == 'export-review': export_review(args)
        else:
            run, plan, manifest, cfg, registry = load_run(args.run)
            data = validate_drafts(plan, csv_rows((run / 'all_drafts.csv').read_bytes()), manifest, cfg, registry)
            print(json.dumps({'structural_status': 'PASS', 'items': len(data), 'semantic_validation': 'PENDING', 'frozen': False}))
    except (ValueError, KeyError, TypeError, OSError) as error:
        raise SystemExit('PIPELINE BLOCKED: ' + str(error))


if __name__ == '__main__':
    main()
