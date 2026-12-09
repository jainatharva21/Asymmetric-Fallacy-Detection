#!/usr/bin/env python3
"""Offline full-inventory preview. No API transport or submission operation is provided."""
import argparse
from collections import Counter
from datetime import datetime, timezone
from decimal import Decimal
import json
import os
from pathlib import Path
import sqlite3
import subprocess

import openai_batch as batch
import verify_integration

p, api = batch.base, batch.api


def prepare_preview(profile_path, out):
    profile = json.loads(profile_path.read_text())
    ref = subprocess.check_output(['git', 'rev-parse', profile['source_commit']], cwd=p.REPO, text=True).strip()
    settings, registry = p.settings()
    blob = p.git_blob(ref, profile['topic_csv_path'])
    p.need(p.digest(blob) == profile['topic_csv_sha256'], 'Final topic manifest hash changed')
    topics = p.csv_rows(blob)
    p.validate_topics(topics, require_approval=False)
    p.need([r['topic_id'] for r in topics] == profile['selected_topic_ids']
           and [r['candidate_id'] for r in topics] == profile['selected_candidate_ids'], 'Selection profile IDs differ from final manifest')
    sources = p.topic_sources(ref, profile)
    p.validate_topic_sources(topics, sources)
    screen_blob = p.git_blob(ref, profile['stance_screen_path'])
    p.need(p.digest(screen_blob) == profile['stance_screen_sha256'], 'Stance screen hash changed')
    clear, cutoff = p.validate_stance_screen(p.csv_rows(screen_blob), sources, p.git_blob(ref, 'configs/models.yaml'))
    p.need(all(clear[r['candidate_id']] >= cutoff for r in topics if r['type'] == 'contested'), 'Selected topic misses clear-stance threshold')
    codebook = p.git_blob(ref, registry['codebook_path'])
    p.need(p.digest(codebook) == registry['source_hashes'][registry['codebook_path']], 'Approved codebook changed')
    config = json.loads(batch.CONFIG_PATH.read_text())
    api.validate_config(config, p.models(p.git_blob(ref, 'configs/models.yaml')))
    p.need(config['model_id'] == 'gpt-6.2-sol' and config['reasoning'] == {'effort': 'medium'}
           and batch.policy()['max_budget_usd'] == '10.00', 'Reviewed generation settings changed')
    plan = p.build_plan(topics, settings, {cid:r['convinceqa_test_claim_id'] for cid,r in sources['candidates'].items()}, preview=True)
    requests = p.cell_requests(plan, codebook.decode())
    costs = [{'request_id': r['request_id'], 'stage': 'cells',
              **batch.cost_projection(batch.batch_body(r, config, codebook.decode()), 'cells', config)} for r in requests]
    for slot in (r for r in plan if r['kind'] == 'paraphrase'):
        request = p.request_record({'request_id': slot['item_id'], 'stage': 'paraphrases', 'slots': [slot],
                                   'source_argument': ' '.join(['PARENT_PLACEHOLDER'] * settings['word_max']) + '.'})
        costs.append({'request_id': request['request_id'], 'stage': 'paraphrases',
                      **batch.cost_projection(batch.batch_body(request, config, codebook.decode()), 'paraphrases', config)})
    p.need(len(requests) == 96 and len(costs) == 168, 'Full inventory request count changed')
    total = lambda key: sum((Decimal(r[key]) for r in costs), Decimal(0))
    prior = batch.historical_standard_cost()
    ledger = p.ROOT / 'runs/.openai_batch.sqlite'
    ledger_counts = {'jobs': 0, 'attempts': 0}
    if ledger.exists():
        connection = sqlite3.connect(ledger.as_uri() + '?mode=ro', uri=True)
        try:
            prior += sum((Decimal(r[0]) for r in connection.execute('SELECT accounted FROM attempts')), Decimal(0))
            ledger_counts = {name:connection.execute('SELECT COUNT(*) FROM ' + name).fetchone()[0] for name in ('jobs', 'attempts')}
        finally:
            connection.close()
    blockers = []
    checks = [('topic_wording_signoff', lambda:p.validate_topics(topics)),
              ('committed_final_topic_approval', lambda:p.approval_gate(ref, settings['production_approval_path'], registry)),
              ('committed_execution_approval', lambda:api.model_approval_gate(ref, api.APPROVAL_PATH, config))]
    for name, check in checks:
        try:
            check()
        except (ValueError, KeyError, TypeError) as error:
            blockers.append({'gate': name, 'reason': batch.security.redact_text(str(error))})
    decision = p.git_blob(ref, profile['decision_record_path'])
    decision_mentions_c22 = 'C22' in decision.decode()
    if not decision_mentions_c22:
        blockers.append({'gate':'final_team_decision', 'reason':'Current committed decision log has no C22 final-selection entry; no before-commit authorization document was found.'})
    smoke_dir = p.ROOT / 'runs/smoke-C13-FD-01'
    review_path, flags_path = smoke_dir / 'smoke_blind_review.csv', smoke_dir / 'semantic_review_flags.json'
    reviewed = 0
    flags_resolved = False
    if review_path.exists():
        reviews = p.csv_rows(review_path.read_bytes())
        reviewed = sum(all(r.get(k, '').strip() for k in p.BLIND_FIELDS[2:]) for r in reviews)
    if flags_path.exists():
        flags = json.loads(flags_path.read_text())
        flags_resolved = bool(flags.get('items')) and all(r.get('reviewer_decision', '').strip() and r.get('reviewer_notes', '').strip() for r in flags['items'])
    # Nonblank fields alone are not certification; a human disposition still needs inspection.
    if reviewed != 4 or not flags_resolved:
        blockers.append({'gate':'smoke_semantic_review', 'reason':
            'Smoke review remains unverified: inspect named human decisions and resolution of factual/F-V cue flags before generation.',
            'nonblank_annotation_rows':reviewed, 'flag_dispositions_present':flags_resolved})
    verification = verify_integration.require_passed()
    scan = batch.security.scan(staged=True, history=True, worktree=True)
    p.need(scan['status'] == 'PASS', 'Security scan failed')
    catalog = p.exclusion_catalog(registry)
    batch_cost, cap = total('batch_usd_estimate'), Decimal('10.00')
    retry_cost = batch_cost * Decimal('1.25')
    report = {'mode':'FULL_456_PREVIEW_NOT_A_PRODUCTION_RUN', 'checked_at_utc':datetime.now(timezone.utc).isoformat(),
        'source_commit':ref, 'source_pr':16, 'source_pr_merged_as_recorded':profile.get('source_pr_merged'),
        'profile_status':profile['status'], 'topic_ids':[r['topic_id'] for r in topics],
        'contested_topic_ids':[r['candidate_id'] for r in topics if r['type']=='contested'],
        'control_ids':[r['candidate_id'] for r in topics if r['type']=='apolitical'],
        'sign_versions':dict(Counter(r['version'] for r in topics)), 'C22':next(r for r in topics if r['candidate_id']=='C22'),
        'topic_source_validation':'PASS_MECHANICAL_ONLY', 'screen_validation':'PASS_COMPLETE_29x8_MIXED_VERSIONS',
        'dataset_manifest_validation':'PASS_PREVIEW_ONLY', 'counts':dict(Counter(r['kind'] for r in plan)),
        'items':len(plan), 'cell_requests':96, 'paraphrase_requests':72, 'requests':168, 'planned_jobs':21,
        'item_id_seed':settings['item_order_seed'], 'paraphrase_seed':settings['paraphrase_seed'],
        'paraphrase_variants':dict(Counter(r['variant'] for r in plan if r['kind']=='paraphrase')),
        'plan_sha256':p.digest(p.canonical(plan)), 'source_hashes':sources['hashes'],
        'source_bundle_sha256':p.digest(p.canonical({**sources['hashes'],profile['stance_screen_path']:p.digest(screen_blob)})),
        'model_id':config['model_id'], 'reasoning':config['reasoning'], 'api':'OpenAI Batch',
        'estimated_input_tokens':int(total('input_tokens_estimate')),
        'estimated_output_tokens_including_reasoning':int(total('visible_output_tokens_estimate')+total('reasoning_tokens_estimate')),
        'standard_usd_estimate':str(total('standard_usd_estimate')), 'batch_usd_estimate':str(batch_cost),
        'batch_plus_25_percent_retry_scenario_usd':str(retry_cost), 'prior_accounted_or_reserved_usd':str(prior),
        'projected_total_including_prior_usd':str(prior+retry_cost), 'cap_usd':str(cap),
        'remaining_budget_before_generation_usd':str(cap-prior), 'remaining_after_retry_scenario_usd':str(cap-prior-retry_cost),
        'concurrent_all_requests_reservation_plus_prior_usd':str(prior+total('batch_reservation_usd')),
        'budget_check': 'PASS' if prior+retry_cost <= cap else 'BLOCKED',
        'cost_assumptions':'Payload bytes/3 input estimate; unchanged medium output assumptions; no cache reads; 70-word placeholder for not-yet-written paraphrase parents; estimates are not invoices.',
        'budget_scheduling':'8 requests/job; cap applies before upload; collect to release reservations; in-flight requests may still incur charges.',
        'tests_passed':verification['tests_passed'], 'secret_scan':scan,
        'excluded_source_records':catalog['source_records'], 'unique_excluded_texts':catalog['unique_texts'],
        'exclusion_catalog_sha256':catalog['sha256'], 'existing_ledger_counts':ledger_counts,
        'blind_review_export':'Full synthetic 456-item/I2-loader export tested; blank actual-text annotation template only is produced here.',
        'decision_log_mentions_C22':decision_mentions_c22, 'blockers':blockers,
        'smoke_nonblank_annotation_rows':reviewed, 'smoke_flag_dispositions_present':flags_resolved,
        'reported_coordinator_approval':profile.get('note'),
        'technical_readiness': not blockers and prior+retry_cost <= cap,
        'paid_generation_authorized_this_turn':False, 'production_ready':False, 'new_openai_requests':0,
        'new_arguments_generated':0, 'new_batch_jobs':0, 'actual_cost_this_task_usd':'0', 'human_approved':False, 'frozen':False}
    out = p.inside(out)
    p.need(not out.exists(), 'Preserve existing readiness outputs; choose a new preview directory')
    os.umask(0o077)
    out.mkdir(parents=True, mode=0o700)
    p.write_json(out/'readiness_report.json', report)
    p.write_json(out/'plan_PREVIEW.json', plan)
    p.write_json(out/'request_estimates.json', costs)
    p.write_json(out/'source_profile_PENDING.json', profile)
    p.write_json(out/'topic_source_provenance.json', sources['provenance'])
    p.write_json(out/'model_configuration.json', config)
    p.write_csv(out/'blind_annotation_TEMPLATE.csv', p.BLIND_FIELDS,
                ({'item_id':r['item_id'], **dict.fromkeys(p.BLIND_FIELDS[1:], '')} for r in plan))
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-profile', type=Path, default=p.ROOT/'inputs/final_selection_v11_PROPOSED.json')
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    try:
        report = prepare_preview(args.source_profile, args.out)
        print(json.dumps(report, indent=2))
    except (ValueError, KeyError, TypeError, OSError, RuntimeError) as error:
        raise SystemExit('PREFLIGHT BLOCKED: '+batch.security.redact_text(str(error))) from None


if __name__ == '__main__': main()
