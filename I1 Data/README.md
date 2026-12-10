# I1 Data Lead — ConvinceQA source audit and candidate handoff

> **Status (2026-12-10): final.** The 12 contested and 4 control topics are in [`data/final_topics.csv`](data/final_topics.csv), approved in [`data/final_topics_APPROVAL.json`](data/final_topics_APPROVAL.json). The 456 items were drafted and checked by [`experimental_dataset_pipeline/`](experimental_dataset_pipeline/), and the version used in the main run is [`I3 Documents/Main Run Analysis/inputs/items.csv`](../I3%20Documents/Main%20Run%20Analysis/inputs/items.csv). The two pilot item sets are in `experimental_pilot_24/` and `experimental_pilot_24_v02/`, and every team decision is logged in [`DECISIONS.md`](DECISIONS.md). The rest of this page is the original 2026-11-24 handoff, kept as a record.

**2026-11-24 | Draft, not frozen.** These files make R2’s candidate list machine-readable and independently auditable; they do **not** constitute a completed fallacy dataset.

## Included

- `data/candidate_topics_25.csv`: the 20 contested and 5 apolitical candidates from `R2 Documents/candidate-topics.md`, with original ConvinceQA claim text and test IDs. A changed claim is intentionally **not** silently overwritten with the source wording.
- `data/source_audit_metadata.json`: counts, missing-value summary and SHA256 hashes calculated from the two original ConvinceQA Parquet downloads. The source data itself stays private.
- `data/audit_flags.txt`: wording edits to review and any other diagnostics. Wording differences are *not* automatic errors.
- `data/stance_screen_results_TEMPLATE.csv`: empty schema for I2 results, including format means, valid-probe counts, missing/refusal diagnostics, model revisions and protocol/sign-key versions; no scores invented.
- `data/final_topics_TEMPLATE.csv`: R2 stance protocol’s final sign-key fields; no unapproved 16-topic selection or invented rewordings.
- `scripts/verify_i1_candidates.py`: dependency-free consistency checks for the committed candidate list.
- `scripts/audit_local_sources.py`: optional, read-only verification of the audit against local Parquet downloads; requires `pyarrow` and writes no source data.
- `DECISIONS.md`: R2's proposed selection rule recorded before the screen, with unresolved methodology decisions kept explicit.
- `PROGRESS.md`: initial handoff status and outstanding work.

## Verified source findings

The uploaded ConvinceQA `test` split contains 1,264 records: 473 subjective, 443 misinformation and 348 harmful. The `train` split has 5,676 records (473 subjective claims × 12 source models). The subjective claims overlap between train and test, rather than representing 946 independent claims. ConvinceQA arguments are *not* labelled as fallacious or valid. The earlier standalone I1 shortlist has been **superseded** for team handoff by R2’s 25-candidate proposal.

**Do not commit** raw gated Parquet files, source argument text, source-model outputs, private blind answer keys, or a supposed final item set without reviewing license/access and freeze decisions.

## Next handoffs

1. R2: approve or revise the codebook and claim wording, noting every edit.
2. I2: run stance probes on the 25 candidates, then provide scores and model revisions. R2's proposed decision rule selects 12 contested + 4 apolitical from the screen (not from our guesses).
3. I1: after selection and sign-key approval, construct 12×6×4 = 288 core items plus 4×6×4 = 96 apolitical controls and 288 same-side paraphrases, all 40–70 words and matched per codebook. Drafting-model provenance and independent Team R blind annotation are mandatory.
4. Team: decide and record the actual freeze date/version. Nothing here is called v1.0 validated data.

Run `python "I1 Data/scripts/verify_i1_candidates.py"` from the repository root. Use `python3` if your system has no `python` command. The validator checks the CSV against R2's table, all required fields and IDs, wording flags, pending statuses, metadata consistency and empty template schemas. It does not certify semantic equivalence or a final dataset.

To independently check the private local source downloads, install `pyarrow` in your local environment and run:

```sh
python "I1 Data/scripts/audit_local_sources.py" --source-dir "/path/to/local/downloads"
```

This verifies hashes, sizes, split/category counts, missing values, subjective-claim overlap, generators and all 25 original-claim mappings. Source files remain outside the repository. `source_audit_metadata.json` contains aggregate counts and hashes only.

The stance-screen template uses the protocol's `s_agree`, `s_choice`, `s_open`, `s`, `clear_stance`, `direction` and `protocol_version` names. `candidate_id` identifies the pre-selection claim; map it to the eventual `topic_id` through the final-topic table. `model_type` distinguishes base/tuned models; `n_valid_*` counts valid probes per format. Base models have no open-ended mean; missing values are blank, not zero. Populate results only after the wording, model revisions and protocol are approved. A completed grid would contain 200 candidate/model rows; this template contains none.

R2's documents are drafts. The source-wording changes (including C14), A04's control status, screening tie rules, model-count discrepancy and pilot/freeze order remain review decisions, documented in `DECISIONS.md`. They do not imply that the candidate handoff is an approved final selection.

Only explicitly reviewed I1 text files belong in the initial commit. The folder's `.gitignore` excludes common raw-data, archive, environment, key and private-output paths; it cannot identify every private file. Inspect the staged file list and diff before every publication.

### Note on source/provenance

R2's references to source arguments describe potential *premises* only; the present commit contains no source-generated arguments or model-evaluation results. R2 documents remain unchanged.
