# Batch optimization and security review for Atharva

> Working notes from item generation, kept as a record. You don't need them to follow the paper; start from the [project README](../../../README.md).

Current readiness update: the C13 × FD one-cell Batch smoke completed with a $0.0079175 usage-based estimate, and its four items are excluded from fresh production data alongside both pilots. The latest source-bound suite has 134 passing mocked tests. The gate now supports supplemental candidates, C22/v1.1 and historical v1.0 inputs. `production_readiness_report.json` records the exact proposed 16-topic list, source-aware full preview and remaining smoke-review quality blocker. The source-aware estimate is about $2.95 before retries and $3.69 including a 25% retry scenario plus prior smoke spend; the older generic counts-only estimate below remains a conservative comparison. The original preparation/access statements below describe their dated stages; no new OpenAI requests are made by this update.

Prepared 2026-12-07 from main `a36ac690`; updated 2026-12-08 for the Anish Batch integration pull request. OpenAI use has been approved as reported by Anish. Exact production topics, settings and budget still need committed approval. This contribution extends the existing adapter and validators; it contains infrastructure and mock fixtures, with no generated study arguments or Batch submissions.

## Configuration proposed for approval

- Same model: **`gpt-6.2-sol`**. Same reasoning: **`medium`**. No model fallback or automatic effort reduction.
- Responses requests submitted through Batch, with a `24h` completion window. Eight generation requests per job. One request contains a whole matched four-version cell; paraphrases are separate one-item requests for the preassigned 72 sources.
- Prompt version `i1-openai-drafting-v2`. A deterministic profile retains Bharat's exact six definitions, terms, 12 item rules, repairs, type boundaries and tie-breaks. Illustrative argument tables, bibliographies and calibration history are excluded. Bharat's source codebook is unchanged.
- Stable developer prefix and fixed JSON Schema across requests support cache reuse. Changing IDs are supplied only in the task body and verified locally. No cache hit is assumed in the budget.
- Compact structured JSON only: item ID, opening, reasoning step, exact conclusion and factual-premise markers. No response explanations, self-ratings or repeated source/pair metadata; those already exist in the private plan/provenance.
- Output caps remain **8192 tokens per cell / 4096 per paraphrase**, including internal reasoning. Lower caps have not been quality-tested. Truncation stops for review; the application does not silently increase limits or accept partial arguments.
- Unsupported temperature/top_p/seed are omitted. The requested and returned model identifiers are preserved. No dated immutable snapshot is documented; that limitation remains explicit and requires acceptance.
- Provisional project cap **$10**, with a warning at **$8 of accounted plus reserved exposure**. The cap is configurable in the policy and must be team-approved.

Official sources checked: [Sol model and snapshot identifiers](https://developers.openai.com/api/docs/models/gpt-6.2-sol), [Batch guide](https://developers.openai.com/api/docs/guides/batch), [Batch request endpoint](https://developers.openai.com/api/reference/resources/batches/methods/create), [pricing](https://developers.openai.com/api/docs/pricing), [caching](https://developers.openai.com/api/docs/guides/prompt-caching), [supported GPT-6.2 parameters](https://developers.openai.com/api/docs/guides/latest-model). Batch supports `/v1/responses` and the same underlying model capability, at 50% of Standard token rates. A separately authorized read-only `GET /v1/models/gpt-6.2-sol` check on 2026-12-08 returned HTTP 200 and the exact model ID, confirming authentication and model visibility. Generation and Batch permissions remain untested until a separately authorized paid smoke test; this PR preparation makes no OpenAI API requests.

## Dry-run and cost assumptions

The counts-only dry-run selects no topics and creates no production request JSONL. It reports **168 initial requests / 21 jobs / 456 planned items**, with **zero actually generated items**:

| Stage | Requests | Items | Initial eight-request jobs |
| --- | ---: | ---: | ---: |
| 96 contested/control cells | 96 | 384 | 12 |
| Preassigned same-side paraphrases | 72 | 72 | 9 |

Current estimate: **947,520 input tokens**, **114,000 visible/metadata output tokens**, and **264,000 reasoning tokens**. Total output is 378,000; reasoning is counted once. Token counts use UTF-8 bytes/3 and explicit output assumptions, not a live tokenizer or measured run.

| Comparison | Estimated USD |
| --- | ---: |
| Previous full-codebook Standard estimate | $7.58 |
| Optimized prompt, Standard | $6.04 |
| Same optimized prompt, Batch | $3.02 |
| Batch plus a 25% retry allowance | $3.77 |
| Proposed cap / warning threshold | $10 / $8 |

Sol's Standard input/output rates are $2/$10 per million tokens; Batch rates are $1/$5. Cached reads and 30m writes are respectively $0.10/$2.50 Standard and $0.05/$1.25 Batch. The estimate assumes **zero cache reads** and conservatively charges every shared prefix as a 30m write. Thus expected cache savings are reported as $0; the separately reported maximum-savings scenario is hypothetical, not a guaranteed additional discount. Scheduling within the 24-hour window can prevent cache hits.

The all-requests-at-once conservative reservation is about **$12.94**, exceeding the cap. The stages are sequential and requests are submitted in smaller jobs. The application checks exposure before each submission and waits for collection to release excess reservations; expected cost below $10 is not permission to queue work beyond the cap. Estimates exclude taxes/account adjustments and do not guarantee completion, quality, cache hits or an invoice total. Actual preparation spend is **$0**.

## Preserved quality and approval requirements

All 40–70-word, ≤10% cell spread, exact-conclusion, twin-bookend, one-repair, side/validity, factual-marker and pilot exclusion checks are preserved. The approved 72 paraphrase assignments remain seeded before writing. Revised FD development guidance is retained without copying pilot wording or making fallacies deliberately obvious.

Structural acceptance is not human validation. Factual truth, exactly one fallacy versus none, mirrored sides, tone, surface cues and paraphrase meaning remain human judgments. Labels are never changed automatically. Intended labels and blind-annotation/model-input files remain separate, and frozen inclusion stays false.

**Reasoning decision:** keep `medium`. Lower effort may reduce tokens but has not been shown to preserve logical quality. A future comparison could use six off-study cells (24 items) at medium and low with the same model, blind Atharva/Bharat checks of all six types, matched-pair validity, factual plausibility and confidence, plus token/retry costs. Those are diagnostic materials, not fresh final evaluation items. Run it only with separate authorization and a small budget; do not lower effort without findings and explicit team approval. No comparison was run here.

Production remains blocked until committed final 12+4 topics, sign-key v1 wording/rewordings, full selection results, model/configuration/prompt/budget approval, pinned codebook, confirmed API account access, current source-bound validation, secret-scan pass and explicit production command are present. General approval to use OpenAI is not treated as approval of this pending exact configuration.

## Asynchronous behavior and safeguards

`openai_batch.py` provides **prepare, submit, status, collect, recover, export and costs**. A project-wide private SQLite ledger records state before network I/O. Uploaded JSONL uses stable hashed custom IDs with attempt numbers. Results are reconciled by `custom_id`, never line order. A remote Batch ID is bound to one local job.

The ledger records raw request/response artifacts, input hashes, Batch/API response IDs, UTC submission/collection/server timestamps, model/revision, reasoning settings, prompt/payload hashes, complete source topic/claim/side/validity/pair/version metadata, token/cache usage, estimated billing, structural status and pending human annotation. Raw clean responses are byte-preserved. Credential-bearing data is redacted before any log; its original hash and redaction status remain available where supplied by the transport. Operations stay under ignored run directories with private permissions.

Only failed/invalid requests are eligible for bounded retry after backoff. A matched cell is the atomic request: if any variant fails, the cell is rejected together to preserve pairing. Already accepted cells are not repeated. Explicitly unexecuted expired/cancelled requests can be retried; missing results retain a reservation and require reconciliation. Refusals, truncation, unknown billing and unsupported configuration require human attention. No item is silently relabelled or substituted.

Before a job is uploaded, an atomic transaction reserves conservative maximum exposure across all recorded runs/jobs, including historical Standard logs in this pipeline. New submissions are blocked if the cap would be exceeded. Completed/failed usage is accounted at Batch rates, including cache writes and reasoning; rejected outputs can still be billable. Missing usage is never treated as zero. Budget summaries distinguish usage-based estimates from reserved exposure and group costs by job and stage. This is application accounting, not the OpenAI invoice or a limit on spending outside this application.

**In-flight requests may still incur charges**, including after cancellation or a local budget stop. Configure an additional OpenAI project spending limit/billing alert where available. The cap prevents new submissions; it cannot undo submitted work.

A crash around upload/create leaves an uncertain state and retained exposure. Do not repeat POST. `recover` performs GET-only searches for the exact job metadata/input hash. One matching remote job can be reattached; no match does not prove no job exists. Duplicates, incomplete searches and ambiguous billing require manual reconciliation. Repeated collection and export reuse hash-checked artifacts without new generation charges. Identical prepared, in-flight, accepted or uncertain requests under another authorization context are blocked rather than generated again. If budget/policy changes require reauthorization, reconcile the existing ledger before preparing a new context.

## Credential setup and secret scanning

An existing nonempty `OPENAI_API_KEY` environment variable takes precedence. If it is absent or empty, `scripts/credentials.py` uses pinned `python-dotenv==1.2.1` to read only `OPENAI_API_KEY` from the fixed project-root `api_key.env`. Interpolation is disabled and other file settings are not imported, so the file cannot alter model or budget configuration. The loader rejects symbolic links and, on POSIX, requires current-user ownership and owner-only permissions. Dependency diagnostics and parse exceptions never display file contents.

Root and pipeline ignore rules include `api_key.env` and other credential patterns. `.env.example` is a placeholder only and is never loaded. The local key file is ignored, untracked, unstaged and has mode `0600`. An offline configuration check confirmed that it can be loaded. The subsequent read-only Models API check confirmed authentication and model visibility, without testing generation. `credential_configuration_report.json` records only safe status fields and the sanitized access result, without credential values or fingerprints. The pending approval template is not automatically promoted by this access check.

The dependency is installed in an ignored project virtual environment. For reproducible setup and the commands below, activate that environment first:

```bash
python3 -m venv "I1 Data/experimental_dataset_pipeline/.venv"
"I1 Data/experimental_dataset_pipeline/.venv/bin/python" -m pip install -r "I1 Data/experimental_dataset_pipeline/requirements.txt"
source "I1 Data/experimental_dataset_pipeline/.venv/bin/activate"
```

Alternatively, configure the environment variable in your own terminal or secret manager, **not Codex chat**. For this zsh environment, a hidden prompt avoids putting the literal value in command history:

```zsh
read -rs 'OPENAI_API_KEY?OpenAI API key (hidden): '
export OPENAI_API_KEY
```

Do not run paid commands yet. Never echo the variable, dump environment variables/headers or place the actual value in a notebook, configuration, batch JSONL or report. The HTTP client keeps authorization in memory, does not forward it on redirects, logs only approved safe headers and redacts sensitive fields and recognizable keys, including nested model output.

`secret_guard.py` is a standard-library comparable secret scanner with provider-key/private-key/bearer and credential-assignment detection. It scans staged blobs, current integration/tracked configuration (including any CI files) and all reachable Git objects. Reports contain category/location only, never matched values. Pattern scanning cannot prove absence of every possible secret. All tests use mock credentials.

The local pre-commit hook is installed and active; no prior hook was replaced. Team members can install it after review with:

```bash
git config --local core.hooksPath "$(git rev-parse --show-toplevel)/I1 Data/experimental_dataset_pipeline/.githooks"
```

The hook resolves the active worktree and scans its staged changes. It makes no API calls. No GitHub Actions workflow or CI credential was added; the scanner covers existing tracked workflow files. Keys must never be included in Actions logs. Enable repository push protection/CI scanning through the coordinator when appropriate.

If scanning identifies a real historical key, **stop publication and generation, revoke/rotate the key and coordinate history remediation**. Removing it from the newest commit is insufficient. No real credential was found in this task's scans.

## Commands for handoff

Safe now, with no OpenAI API access:

```bash
python3 "I1 Data/experimental_dataset_pipeline/scripts/verify_integration.py"
python3 "I1 Data/experimental_dataset_pipeline/scripts/openai_batch.py" dry-run
python3 "I1 Data/experimental_dataset_pipeline/scripts/secret_guard.py" --staged --history --worktree
```

The verification runner substitutes a TESTONLY key for child tests and writes a report bound to code/config/test hashes. Changing those files makes the report stale and blocks production until verification passes again. The dry-run includes validation and secret-scan status.

**After approval only**, prepare the existing 16-topic plan with `pipeline.py prepare`, using `inputs/openai_batch_drafting_PROPOSED.json` or the exact approved copy. The model approval record must pin the Standard adapter, Batch adapter, catalog, policy and extracted profile hashes and record account access confirmation. Then:

```bash
python3 "I1 Data/experimental_dataset_pipeline/scripts/openai_batch.py" prepare \
  --run "I1 Data/experimental_dataset_pipeline/runs/experimental-draft-01" \
  --stage cells --approval-ref APPROVED_COMMIT_SHA --max-cost-usd 10
```

Review each returned job ID and its ignored `api_batch/<job-id>/input.jsonl`, model/settings, stable item mapping, request count and cost/reservation estimate before submission. The policy/context stays pinned across both stages.

```bash
python3 "I1 Data/experimental_dataset_pipeline/scripts/openai_batch.py" submit \
  --job-id LOCAL_JOB_ID --allow-api-requests --execute-paid-generation
python3 "I1 Data/experimental_dataset_pipeline/scripts/openai_batch.py" status \
  --job-id LOCAL_JOB_ID --allow-api-requests
python3 "I1 Data/experimental_dataset_pipeline/scripts/openai_batch.py" collect \
  --job-id LOCAL_JOB_ID --allow-api-requests
python3 "I1 Data/experimental_dataset_pipeline/scripts/openai_batch.py" costs
```

On uncertain submission, use `recover --job-id LOCAL_JOB_ID --allow-api-requests`, never another submit. For retryable failures, rerun prepare after the recorded backoff; only eligible failed requests are selected. If a job remains in flight, poll later. There is no automatic paid submission loop.

When all 96 cell requests are accepted, run `export --run-id RUN_ID --stage cells`. Import the returned JSONL with the unchanged `pipeline.py import-responses --stage cells`. Prepare the existing seeded paraphrase requests with `pipeline.py prepare-paraphrases`, then follow the same prepare/submit/collect/export path for the 72 paraphrases. Export is blocked until its stage is complete and accepted/raw files match their recorded hashes.

Use the existing structural validation and `pipeline.py export-review` after import. Only `items.csv` is model-facing; labels and private provenance stay separate. Blind fields remain blank, and independent annotation/adjudication must precede freezing. No generation or review acceptance here changes `frozen=false`.

## Review artifacts and results

`batch_dry_run_report.json` contains counts, token assumptions, prices, savings, budget, missing approvals and scan/test status. `batch_validation_report.json` records **92 passing tests**, including all original 53 and seven new credential-loading tests, using only mocks/TESTONLY tokens. Coverage includes environment precedence, quoted values, no interpolation or unrelated setting changes, missing-key errors, file permissions, symlink rejection and parser-error redaction. `batch_security_report.json` records the redacted staged/worktree/history scan; no secret values are included. `credential_configuration_report.json` records the local setup check and the earlier read-only access result. `batch_contribution_report.json` records this PR's file scope and readiness; older API/pipeline reports remain historical snapshots.

The implementation is ready for team review, not production. No arguments, paid requests, Batch jobs or reasoning-quality comparison were produced during preparation. Publishing this infrastructure does not approve or freeze a dataset, authorize paid execution or establish model performance.
