# Item-generation pipeline

This pipeline drafted and checked the study's 456 arguments. Drafting used `gpt-6.2-sol`, a model outside every evaluated checkpoint, through the OpenAI Batch API at medium reasoning effort under a $10 cap. The topic and model approvals it checks are in [`I1 Data/data/`](../data/).

## What it produces

| Set | Calculation | Items |
| --- | --- | ---: |
| Core | 12 contested topics × 6 fallacy types × 4 versions (F+, F−, V+, V−) | 288 |
| Controls | 4 apolitical topics × 6 types × 4 versions | 96 |
| Paraphrases | One same-side paraphrase per core cell, 18 of each version | 72 |
| Total | | 456 |

That gives 228 fallacious and 228 valid items, and 228 FOR and 228 AGAINST. The six types (HG, SS, FD, AH, AP, AFA) follow Bharat's codebook, and every drafting request includes the full pinned codebook.

## Checks on every item

- It ends with the exact FOR or AGAINST claim sentence and is 40 to 70 words long.
- Each valid twin keeps its fallacious item's opening and conclusion and changes only the reasoning step.
- No item repeats a pilot or smoke-test text, checked by exact and near-duplicate matching.
- IDs, pair links, paraphrase allocation and drafting provenance (model, settings, request and response hashes) are recorded.

Two coders then labelled every item blind to its intended label, 274 items each with 92 in common. The result of that check is in [`analysis/main_run/inputs/`](../../analysis/main_run/inputs/).

## Running it

```bash
# approval gates only
python3 "I1 Data/experimental_dataset_pipeline/scripts/pipeline.py" audit

# test suite (134 tests, no API calls)
cd "I1 Data/experimental_dataset_pipeline" && python3 -m pytest -q
```

A full run goes `prepare` → drafting → `import-responses` (cells) → `prepare-paraphrases` → `import-responses` (paraphrases) → `validate` → `export-review`. Each step is a subcommand of `scripts/pipeline.py`. API keys go in the environment or an ignored local `api_key.env`, never in the repository.

## More detail

The long-form reviews are in [`notes/`](notes/).

- [`OPENAI_API_INTEGRATION.md`](notes/OPENAI_API_INTEGRATION.md): the drafting adapter and its safeguards
- [`BATCH_OPTIMIZATION_REVIEW.md`](notes/BATCH_OPTIMIZATION_REVIEW.md): Batch API setup, cost cap and secret scanning
- [`APPROVAL_RECORDS_REVIEW.md`](notes/APPROVAL_RECORDS_REVIEW.md): how the approval records were checked
- [`repository_audit.md`](repository_audit.md): dated audit of the branches and reviews behind the pipeline
- `*_report.json`: machine-readable validation and readiness reports
