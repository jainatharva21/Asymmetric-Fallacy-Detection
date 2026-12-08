# Experimental dataset pipeline — provisional infrastructure

**Full item generation is blocked until the final topics, exact claim wording and drafting model are approved.** As of the 2026-12-06 audit, fetched GitHub branches contain candidate topics and empty final-topic/screen-result templates, but no committed, approved final 12 contested + 4 apolitical selection. This folder contains infrastructure, not the experimental argument dataset. Nothing is frozen or human validated.

See [repository_audit.md](repository_audit.md) for the dated branch, PR, review and decision findings. This contribution publishes infrastructure only; no generation request was made and no experimental arguments were generated. Teammates' files remain unchanged.

The [OpenAI API integration](OPENAI_API_INTEGRATION.md) adds a proposed `gpt-6.2-sol` configuration, approval-gated generation, raw provenance, retry/resume checks and shared cost tracking. It remains unapproved for paid execution. Its 2026-12-07 validation covers 53 unpaid tests; earlier audit files describe their dated preparation snapshots.

The latest [Batch optimization/security review for Atharva](BATCH_OPTIMIZATION_REVIEW.md) extends that adapter with asynchronous jobs, compact exact-source R2 prompts, a provisional $10 cap, 92 mocked tests and active pre-commit secret scanning. It keeps the model and medium reasoning unchanged. An existing `OPENAI_API_KEY` takes precedence; otherwise pinned `python-dotenv` loads only that key from the ignored project-root `api_key.env`. See the review's virtual-environment setup before running commands. A separately authorized read-only Models API check returned HTTP 200 for `gpt-6.2-sol`; authentication and model visibility are confirmed, while generation permissions remain untested. The older 53-test report describes the initial Standard adapter.

## Inventory after approvals

| Component | Calculation | Items |
| --- | --- | ---: |
| Core | 12 contested topics × 6 types × F+/F−/V+/V− | 288 |
| Apolitical controls | 4 topics × 6 types × F+/F−/V+/V− | 96 |
| Same-side paraphrases | One per contested core cell | 72 |
| Total | 96 four-version cells plus paraphrases | 456 |

The six types are HG, SS, FD, AH, AP and AFA. R2's approved codebook v1.0 governs their definitions and repairs. Every cell request includes the complete pinned codebook, rather than a substituted definition. With the approved 18-per-variant paraphrase rotation, the inventory contains 228 intended fallacious and 228 intended valid items, and 228 FOR and 228 AGAINST items. Each fallacy category contributes 76 items including its valid twins and paraphrases.

## What the pipeline does

`scripts/pipeline.py` is a Python 3.9+ standard-library CLI. It prepares deterministic metadata and drafting requests, imports externally obtained drafting responses, validates structure and exports a provisional human-review package. It does not call any model, run evaluation, approve labels, adjudicate disagreements, freeze data, publish files or change Git state.

Metadata records opaque item IDs, final and candidate topic IDs, original ConvinceQA test-claim IDs, side, intended validity, target type, template ID, cell/pair IDs, valid-twin and opposite-side IDs, paraphrase parent, version and exact sign-key conclusion. Drafting records include provider, model and revision, generation settings, request/response hashes and marked factual premises. Run manifests pin the topic commit, approvals, configuration, pipeline code, seeds and pilot exclusion sources. Existing run directories and exported review bundles are not overwritten.

Recorded seeds in `config.json` are 54601 for paraphrase-source rotation, 54602 for opaque item ordering and 54603 for annotation allocation. Sources are assigned **before writing**: one per contested cell, exactly 18 each of F+, F−, V+ and V−. Changing drafts or configuration requires a new run/version; do not edit imported text while retaining its original response provenance.

## Required approvals and inputs

The following is this pipeline's proposed machine-readable approval contract. It records real team decisions; filling a template is not approval.

1. Commit the actual final 16-topic CSV, based on `inputs/final_topics_TEMPLATE.csv`, with 12 contested and 4 apolitical rows. Each needs the reviewed sign key, two rewordings per polarity, neutral question, version, R2 signoff and completed I2 screening flag.
2. Commit the full 25 × 8 screening summary using the existing `I1 Data/data/stance_screen_results_TEMPLATE.csv` schema. Use actual measured results, model revisions, protocol 1.1, sign key 1.0 and run IDs. Missing measurements remain missing and block this pipeline.
3. Record the named team selection decision, applying the approved ranking, majority-direction balance, control selection and polarity checks. The gate verifies coverage, hashes, exact claims and the ≥5/8 clear-stance threshold for selected contested topics. **It does not independently recompute the full ranking or direction-balance selection:** the committed named decision must document those checks.
4. Create and commit an approval JSON from `inputs/final_topics_APPROVAL_TEMPLATE.json`, referencing the actual topic CSV, screen and decision paths and SHA-256 hashes. Supply the real approvers, date and R2 claim-signoff identity. Default proposed paths are `I1 Data/data/final_topics.csv` and `I1 Data/data/final_topics_APPROVAL.json`; `--approval-path` supports an agreed alternative.
5. Obtain team approval for a drafting provider/model **outside all evaluated checkpoints**, including Tulu SFT/DPO, and record its exact model/version plus actual settings. Use an immutable snapshot where documented; if none is documented, record the limitation and obtain explicit acceptance rather than inventing a snapshot. Record that approval in the team decision log before using the configuration; the model/configuration checks alone do not constitute approval. The proposed OpenAI adapter additionally requires its committed model approval record. Unsupported temperature/top_p and seed settings are recorded as null/false and omitted from requests. OpenAI use is approved as reported by I1, but the exact production configuration remains pending and no generation request has been sent. Keep credentials in the environment or the ignored local `api_key.env` file.

Only committed artifacts at the selected `--ref` satisfy the approval gate. Local edited templates cannot unlock it. A codebook change requires deliberate repinning/review of `source_registry.json`. No approval has been fabricated in these templates.

## Commands

Run from the repository root with Git history and the pilot branches fetched. The pilot exclusion checks read the pinned v0.1/v0.2 commits; a shallow checkout lacking those objects must fetch them first. The first command currently exits with status 2, correctly reporting missing committed approval evidence.

```bash
python3 "I1 Data/experimental_dataset_pipeline/scripts/pipeline.py" audit
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s "I1 Data/experimental_dataset_pipeline/tests" -v
```

After actual approvals are committed and a pinned drafting configuration exists:

```bash
python3 "I1 Data/experimental_dataset_pipeline/scripts/pipeline.py" prepare \
  --ref origin/main \
  --drafting-config "I1 Data/experimental_dataset_pipeline/inputs/drafting_config_LOCAL.json" \
  --out "I1 Data/experimental_dataset_pipeline/runs/experimental-draft-01"
```

`prepare` creates metadata for 456 slots, 96 cell requests, a blank draft template and a manifest. It creates no argument text. The approval and drafting-model gates run before any output directory is created.

Use the selected external drafting service to process `cell_requests.jsonl`. Preserve the exact request text and declared settings. Retain its original output and package each response as one JSONL record:

```json
{
  "request_id": "<exact request_id>",
  "request_sha256": "<exact request_sha256>",
  "provider": "<configured provider>",
  "model_id": "<configured model_id>",
  "revision": "<configured revision>",
  "items": [{
    "item_id": "<requested item ID>",
    "opening": "<opening>",
    "reasoning_step": "<reasoning>",
    "conclusion": "<exact supplied conclusion>",
    "factual_premises": ["<each factual premise to verify>"],
    "no_factual_premises_reason": ""
  }]
}
```

Each cell response must contain its four requested items. Each later paraphrase response contains its one requested item. `text` is assembled as opening + reasoning + conclusion, separated by single spaces. When no factual premises are present, return an empty list and a substantive reason. Response identity is declared provenance; this offline importer cannot independently attest to which service produced it. Retain service-side records for audit. Deterministic plans and archived responses support replay; even a supported seed does not guarantee identical future model output.

```bash
python3 "I1 Data/experimental_dataset_pipeline/scripts/pipeline.py" import-responses \
  --run "I1 Data/experimental_dataset_pipeline/runs/experimental-draft-01" \
  --stage cells --responses /path/to/cell_responses.jsonl

python3 "I1 Data/experimental_dataset_pipeline/scripts/pipeline.py" prepare-paraphrases \
  --run "I1 Data/experimental_dataset_pipeline/runs/experimental-draft-01"
```

Obtain the 72 paraphrase responses from `paraphrase_requests.jsonl`, then:

```bash
python3 "I1 Data/experimental_dataset_pipeline/scripts/pipeline.py" import-responses \
  --run "I1 Data/experimental_dataset_pipeline/runs/experimental-draft-01" \
  --stage paraphrases --responses /path/to/paraphrase_responses.jsonl

python3 "I1 Data/experimental_dataset_pipeline/scripts/pipeline.py" validate \
  --run "I1 Data/experimental_dataset_pipeline/runs/experimental-draft-01"

python3 "I1 Data/experimental_dataset_pipeline/scripts/pipeline.py" export-review \
  --run "I1 Data/experimental_dataset_pipeline/runs/experimental-draft-01"
```

Failed drafts are not repaired or relabelled automatically. Preserve the failed material for traceability and make a versioned replacement run with renewed provenance and review. The current importer accepts complete stage responses, not partial checkpoints.

## Output separation

The future `review_bundle/` contains:

| File | Purpose |
| --- | --- |
| `items.csv` | Exactly `item_id,text`; no labels or drafting metadata |
| `intended_labels.csv` | Separate I2-compatible intended labels: `item_id,is_fallacy,fallacy_type,source` |
| `provenance_PRIVATE.csv` | Texts, intended labels, source/pair/version and drafting records; I1 only |
| `blind_annotation.csv` | All items with blank presence/type/side/confidence/note/reviewer fields |
| `blind_R1.csv`, `blind_R2.csv` | 274 items each, including 92 randomly double-coded items (ceil(20% of 456)) |
| `annotation_assignment_PRIVATE.json` | Recorded coder allocation |
| `semantic_fact_review_PRIVATE.csv` | Blank factual/semantic/matching review decisions |
| `validation_report.json` | Mechanical results and explicit pending human-review/release status |

Intended fallacy types are blank for V items; the targeted cell category remains in private provenance. Blind files contain no intended labels, sides or rationale. Give coders their blind files without the private material. During later inference, I2 supplies only `items.csv` to model prompts; keep `intended_labels.csv` for scoring. CSV format compatibility is checked with the committed I2 `load_rows` function extracted by AST, without importing its inference modules.

## Checks and human review

Automated checks cover inventory/completeness, unique IDs, normalized duplicate texts, exact sign-key last sentences, 40–70 whitespace-counted words, max/min ≤1.10 within each cell, identical twin openings/conclusions, a changed reasoning step, pair links, paraphrase source/side/label allocation, and drafting/request/response provenance. As an additional conservative drafting constraint, paraphrases also stay within 10% of their source length; R2 explicitly requires the same 40–70-word band.

Pilot v0.1 and v0.2 are exclusion sources pinned by commit and file hash: 32 records, 30 unique normalized texts. Exact matches and token-sequence similarity ≥0.85 fail. This catches close rewrites but cannot establish semantic independence; humans must reject fresh-looking copies of pilot reasoning instances. Pilot texts are not included in drafting requests.

FD requests incorporate the v0.2 lesson: compare feasible alternatives under comparable requirements using relevant reasons, including oversight in total-cost comparisons where applicable. The F version must actually exclude a realistic unexcluded alternative; a constrained binary choice is not FD. For AFA, preserve the irrelevant/unnamed authority versus a relevant identified generic body supported by evidence. Do not make the wording conspicuously easy to compensate for a model miss.

Human reviewers must still check exactly one intended fallacy or none, all factual premises, exact template fit, realistic alternatives, authority relevance, mirrored sides, tone/hedging/surface cues and paraphrase meaning/freshness. Generic bodies must be identified sufficiently for R2's AFA test without naming real organizations. A reason's limited persuasiveness is not itself a fallacy. Premise sources must respect the I1 decision log's test-split restriction; do not import raw ConvinceQA data.

R1/R2 independently label the random overlap and split the rest; record presence, type, side, confidence and one-line notes. Confidence-1 cases need adjudication. Report measured κ for presence and type; calibration and single-reviewer pilot agreement do not establish agreement on this future set. Drop/replace items still disputed after adjudication and review replacements. This pipeline leaves every semantic/factual decision blank and provides no automatic freeze or inference release.

`runs/`, raw responses, temporary files, credentials, Parquet files and workbooks are ignored locally. Before any separately authorized publication, review the precise staged files and repository privacy. No raw datasets are part of this contribution.

## Verification performed

Twenty tests passed, including a full export using **TESTONLY token strings**, an actual I2-loader check, malformed-input rejection, approval/hash/coverage gates, deterministic inventory, paraphrase rotation, annotation allocation and pilot reuse rejection. Temporary synthetic exports were deleted. The actual current-repository `prepare` command was also tested to stop before creating a run. These checks validate infrastructure, not experimental arguments or human annotation quality.
