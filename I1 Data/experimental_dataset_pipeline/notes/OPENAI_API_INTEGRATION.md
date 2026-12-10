# OpenAI drafting integration — proposed, not authorized to run

> Working notes from item generation, kept as a record. You don't need them to follow the paper; start from the [project README](../../../README.md).

**Latest extension:** [Batch optimization/security review](BATCH_OPTIMIZATION_REVIEW.md). OpenAI use and final-topic selection are approved as reported by Anish; both topic and model approval records now pass their gates; the four smoke semantic reviews remain pending. The current implementation keeps `gpt-6.2-sol`/medium, Batch processing, a $10 cap and security scanning, and passes 134 unpaid tests. The source-aware 456-slot preview estimates about $2.95 Batch, or $3.69 including a 25% retry scenario and prior smoke usage. See `production_readiness_report.json`. The older counts-only report and Standard-adapter estimates below are historical comparisons; the paid Standard command is not a fallback for a Batch-approved configuration.

Original Standard-adapter notes prepared 2026-12-07 against `origin/main` `a36ac690e4ae3ec945aafcbf0b9f78732b5f82a5`. PRs #11, #14 and #15 are merged. Current implementation changes are confined to this Anish pipeline folder and repository-root credential ignore rules. No study arguments, production run or generation responses were produced. Tests use injected HTTP responses and TESTONLY token strings. A separately authorized read-only Models API check on 2026-12-08 returned HTTP 200 for `gpt-6.2-sol`; generation and Batch permissions remain untested. PR preparation makes no OpenAI API requests.

**Generation must wait for recorded wording signoff and execution approval.** PR #16 is now merged, including its 16-topic handoff with C22, supplemental source/sign-key file and complete 29 × 8 screen. C22 uses v1.1; the other 15 selected topics retain v1.0. Source approval schema 2 hash-pins primary and supplemental files, preserves source claim IDs, rejects overlapping IDs and validates each screen row's sign-key version. Historical schema 1 retains the original 25-candidate/v1.0 path. C22 has the explicit Bharat wording confirmation recorded, and only its Bharat's wording-review flag is now True. Both approval JSON gates pass; the four smoke semantic/wording-cue reviews remain unresolved. The source-aware `production_preflight.py` prepares a marked, non-executable 456-slot preview and reports those blockers. The approved codebook/profile and FD/AFA guidance are unchanged.

## Model proposal and verified options

Public OpenAI documentation was checked on 2026-12-07. This is a focused comparison, not the entire catalog. The later read-only access check confirms this project's authentication and `gpt-6.2-sol` model visibility only. Prices below are USD per million tokens, Standard global processing with short context.

| Exact documented ID | Input | Cached read | 30m cache write | Output | Documented reasoning efforts |
| --- | ---: | ---: | ---: | ---: | --- |
| `gpt-6.2-sol` | $2.00 | $0.10 | $2.50 | $10.00 | low, medium, high, xhigh, max |
| `gpt-6.2-astra` | $8.00 | $0.40 | $10.00 | $40.00 | low, medium, high, xhigh, max |
| `gpt-6.1-terra` | $1.00 | $0.05 | $1.25 | $5.00 | none, low, medium, high, xhigh, max |
| `gpt-6-luna` | $0.10 | $0.01 | $0.125 | $0.50 | none, low, medium, high, xhigh, max |

Sources: [Sol](https://developers.openai.com/api/docs/models/gpt-6.2-sol), [Astra](https://developers.openai.com/api/docs/models/gpt-6.2-astra), [Terra](https://developers.openai.com/api/docs/models/gpt-6.1-terra), [Luna](https://developers.openai.com/api/docs/models/gpt-6-luna), [pricing](https://developers.openai.com/api/docs/pricing). All four support Responses and Structured Outputs. Batch rates are 50% lower, but this implementation uses synchronous Standard requests, not Batch. Account discounts, taxes, regional premiums and changing rates are not assumed.

**Propose `gpt-6.2-sol`, reasoning effort `medium`.** It offers a lower documented cost than Astra for this constrained drafting task; no paid quality comparison has been performed. It is outside all ten evaluated checkpoints in `configs/models.yaml`, including Tulu SFT/DPO. Membership and revision overlap are checked again before execution.

**Snapshot limitation:** the checked model pages list only the IDs above, with no separate dated snapshots. The configuration records `revision: gpt-6.2-sol` as the requested identifier, not a verified immutable backend snapshot. It also records `IMMUTABILITY_NOT_CONFIRMED`. Do not invent `gpt-6.2-sol-YYYY-MM-DD`. Team approval must explicitly acknowledge this limit, or wait for a documented immutable option and update the reviewed catalog. The response's returned model identifier is logged; an unexpected identifier stops the adapter rather than silently changing the model.

GPT-6.2 rejects reasoning effort `none`; the official migration guide advises `medium` for a new integration and omitting `temperature` and `top_p`. The proposed configuration records them as JSON `null` and the request omits them. No API seed is sent. Terra/Luna have different sampling compatibility when reasoning is `none`; this adapter consistently omits sampling parameters rather than assuming cross-model compatibility. See [GPT-6.2 parameter guidance](https://developers.openai.com/api/docs/guides/latest-model#update-api-and-model-parameters) and [GPT-6/6.1 guidance](https://developers.openai.com/api/docs/guides/latest-model?model=gpt-6-astra).

## Proposed configuration

`inputs/openai_drafting_PROPOSED.json` records:

- Provider `openai`; model/revision `gpt-6.2-sol`; reasoning `{"effort":"medium"}`.
- Prompt version `i1-openai-drafting-v1`, Responses endpoint, Standard `service_tier=default`, `store=false`, no tools and no conversation history.
- Strict JSON Schema output with the exact requested item IDs and four items per cell or one per paraphrase.
- Maximum total output tokens, including reasoning: 8192 per cell and 4096 per paraphrase. At most three total attempts per request; 180-second HTTP timeout.
- A stable developer prefix containing the complete codebook and FD/AFA lessons. The existing cell request's exact codebook suffix is moved into that prefix without rewriting it. Explicit caching uses one 30-minute breakpoint on that prefix; no cache hit is assumed in estimates.

The client uses Python 3.9+ standard-library HTTPS/JSON. Credential loading first uses an existing nonempty `OPENAI_API_KEY` environment variable. Otherwise, pinned `python-dotenv==1.2.1` parses only the ignored project-root `api_key.env`, without interpolation or importing other settings. The file must be owned by the current user with owner-only permissions (`0600` on this system); symbolic links are rejected. Install the pinned requirements in the project virtual environment as described in the [Batch setup](BATCH_OPTIMIZATION_REVIEW.md#credential-setup-and-secret-scanning). Client construction remains behind topic, model, integrity and budget checks. Never put a literal key into a config, notebook, command history, README or Git. Parser errors suppress contents, echoed credentials in API errors are redacted, and authorization headers are never logged.

Sources for the wire format and behavior: [Responses reference](https://developers.openai.com/api/reference/resources/responses/methods/create), [Structured Outputs](https://developers.openai.com/api/docs/guides/structured-outputs), [prompt caching](https://developers.openai.com/api/docs/guides/prompt-caching). `store=false` controls response storage; it is not a claim of Zero Data Retention or identical future outputs.

## Required approval records

Keep `inputs/drafting_model_APPROVAL_TEMPLATE.json` pending until the team approves a concrete configuration. This proposed record format is infrastructure, not an existing team decision. The real record must be committed, by default as `I1 Data/data/drafting_model_APPROVAL.json`, with:

1. Actual approver names and date, `status=APPROVED`, explicit permission for paid generation and a positive total spend cap.
2. Exact model/revision and prompt version; SHA-256 hashes of the **canonical JSON configuration**, adapter source and reviewed capability/pricing catalog.
   The approval must also pin `exclusion_catalog_sha256` from the current pilot/smoke catalog. The run and response records carry this hash, and final export rechecks every draft against the catalog.
3. A committed, hash-bound team decision document and explicit acceptance of the undated-snapshot limitation.

The existing final-topic approval record and full 25×8 screen remain independently required. The adapter rechecks them at the approval ref, verifies that topics have not changed since run preparation, and rejects an evaluated drafting model. Merely editing a local template, setting an environment key, selecting a valid model or providing the execution flag cannot substitute for committed approvals.

Use one pinned approved Git commit as `--approval-ref` for both stages and resumes. The journal records that commit, the plan/topic/codebook hashes, model approval, code/config/catalog hashes, endpoint and Python runtime. Changing the approved context requires a new version/run; do not bypass it by editing a manifest.

## Cost estimate for 456 items

There are **168 initial API requests**: 96 four-version cells produce 384 core/control items, followed by 72 one-item paraphrase requests. The offline estimator creates no topic selection, argument texts or drafting requests.

At the proposed Sol rates, its planning assumptions give:

| Scenario | Estimated USD |
| --- | ---: |
| 1,899,744 uncached input tokens + 378,000 total output tokens | $7.58 |
| All input charged as 30m cache writes, same output | $8.53 |
| Previous scenario plus 25% retry allowance | $10.66 |
| One pass using configured output caps and estimated input | $15.56 |

Input uses codebook characters/3 plus 2500 tokens per cell and 1100 per paraphrase for instructions, schema and metadata. Output assumes 1000 visible/metadata + 2000 reasoning tokens per cell, and 250 + 1000 per paraphrase. These are unmeasured assumptions. Reasoning is included once in total output, not charged again. No cache-read discount is assumed. The 25% allowance is not an observed failure rate; human-rejected drafts and replacements can add cost. The capped-output scenario still uses estimated input, so it is not a guaranteed invoice maximum.

**Budget proposal: $20 total, subject to team approval.** The adapter reserves a conservative amount before each submission and tracks both stages in the same journal. This may stop a run before all items are ready. It does not guarantee completion within $20, and it does not alter the account's billing limits. Current preparation cost is **$0**.

Run this unpaid command to reproduce the estimate:

```bash
python3 "I1 Data/experimental_dataset_pipeline/scripts/openai_drafting.py" estimate
```

## Logging, retry and resume behavior

Future logs live under the ignored `runs/<version>/api/` directory with private file permissions. They include exact request bodies and payload hashes; request IDs; UTC start/end and server timestamps; requested/returned model, prompt version and declared settings; selected response/rate-limit headers; raw response bytes/hashes; item/cell/topic/pair/version metadata from the plan; all attempts and validation outcomes; usage and estimated cost. Successful raw responses are preserved verbatim. If an error echoes the actual environment key, the retained body is redacted and its original hash plus the redaction flag are logged.

The ledger distinguishes uncached input, cached reads, 30m/12h writes and output, including reasoning tokens. It accounts for rejected attempts too. Missing usage or unexpected model/tier never looks like a free call: conservative reservations remain and reconciliation is required. Estimates are not invoices. See [usage fields](https://developers.openai.com/api/reference/resources/responses/methods/create#response-usage).

Transient HTTP failures and structurally rejected output have bounded retries with recorded delays. `Retry-After` is honored across resume; waits longer than 30 seconds stop for a later invocation. Quota/authentication failures, refusals, truncation and model/tier drift stop for human attention. A timeout or uncertain network outcome leaves a reserved in-flight record and blocks automatic resubmission, because it may already have been billed. The client-request ID is tracing metadata, not a promise of server-side exactly-once billing. Retry behavior follows [error codes](https://developers.openai.com/api/docs/guides/error-codes) and [rate-limit guidance](https://developers.openai.com/api/docs/guides/rate-limits).

A run lock prevents concurrent writers. Completed responses resume from hash-checked accepted records without new calls. Exact normalized duplicates are rejected across cells, prior accepted responses, parents and paraphrases; pinned pilot exact/near-copy checks also apply. Output checks enforce IDs, exact conclusions, component fields, 40–70 words, within-cell length spread, twin bookends, verbatim factual-premise markers and paraphrase lineage/length. These checks do not certify semantic validity, factual truth, matched tone or human agreement. No label is automatically corrected or approved.

## Future workflow after approvals only

Do not run paid generation now. After approval records are committed and `pipeline.py prepare` has created an approved-topic run using the approved configuration, the adapter can produce cell response envelopes:

```bash
python3 "I1 Data/experimental_dataset_pipeline/scripts/openai_drafting.py" generate \
  --run "I1 Data/experimental_dataset_pipeline/runs/experimental-draft-01" \
  --stage cells --approval-ref APPROVED_COMMIT_SHA \
  --max-cost-usd 20 --execute-paid-generation
```

Import `runs/<version>/api/cells_responses.jsonl` with the existing `pipeline.py import-responses --stage cells`. Then use `pipeline.py prepare-paraphrases`, run the adapter with `--stage paraphrases` at the same approved ref, and import `api/paraphrases_responses.jsonl`. Only structurally valid, complete stage exports are written. Earlier accepted records and failed raw responses remain available for audit. A terminal failure or exhausted attempt cap needs human attention and a versioned replacement plan; do not edit original text or its provenance.

Finally, use the existing validation and review exports. Model-facing `items.csv` remains label-free. Intended labels, provenance and blind review files remain separate. Human factual/semantic review, independent annotation and adjudication are still required before any release. There is no automatic inference or freeze command.

## Mocked verification

All **53 tests passed**: the original 20 infrastructure tests and 33 API tests. No test contacts OpenAI. HTTP calls are blocked except for injected local HTTP-error/interrupted-read fixtures; all generated-looking text is TESTONLY token data in temporary directories. Coverage includes approval/model/config gates, unsupported parameters, raw provenance, usage arithmetic, retries and attempt limits, refusals, truncation, duplicate checks, parent lineage, shared cross-stage budget, cached resume, uncertain transport, long Retry-After scheduling, locking and credential redaction.

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover \
  -s "I1 Data/experimental_dataset_pipeline/tests" -v
```

`api_integration_validation.json` records this task's checks and `openai_cost_estimate.json` records the offline arithmetic. The earlier `infrastructure_validation.json` remains the historical PR #15 pre-publication snapshot, not the validation of these uncommitted API changes.
