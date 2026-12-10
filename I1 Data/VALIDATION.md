# Anish's initial handoff validation

> Working notes from the 2026-11-24 Anish's handoff, kept as a record. You don't need them to follow the paper; start from the [project README](../README.md).

Date: 2026-11-24. Scope: initial candidate/source-audit handoff against the repository's Bharat drafts at `b44bd93993567360dc1b78486ce0014f829fe66e`.

## Results

- PASS: `python "I1 Data/scripts/verify_i1_candidates.py"` exits 0. All 25 unique candidates (20 contested, 5 apolitical) match every field of Bharat's candidate table; IDs are valid and unique, claims are at most 20 words, all 11 source-wording changes are flagged, and statuses remain proposed/not run/pending.
- PASS: required Anish files, audit-metadata consistency and both header-only templates. No stance scores, selected topics, final sign key or item text is present.
- PASS: `python "I1 Data/scripts/audit_local_sources.py" --source-dir <local-download-directory>` exits 0 against the two original local files. SHA256 hashes and byte sizes match the committed audit metadata.
- PASS: test has 1,264 rows (473 subjective, 443 misinformation, 348 harm); train has 5,676 subjective rows. All five audited missing-value counts per split match. The subjective overlap is 473 claims; train contains 12 generators and test uses `deepseek-v3.2`. All 25 original-claim IDs/texts match subjective test records.
- PASS: disposable-copy rejection tests cover duplicate candidate IDs, claim drift from Bharat, invented completion status, missing CSV columns, a missing candidate file, missing wording flags, a restricted Parquet file and a populated/malformed stance template. Each exits 1 with a `FAIL` diagnostic; the restored fixture exits 0.
- PASS: all four files under `R2 Documents` retain their pre-review SHA256 hashes. The root README is unchanged.

The requested command was run with the bundled Python 3.12 executable exposed as `python`; the host has no plain `python` command. The optional source audit used `pyarrow` installed only in a temporary dependency directory. No raw source data was copied into the repository or written by either audit.

## Corrections within Anish

- Moved the supplied Anish package to repository-root `I1 Data`, making its documented command valid. Kept the supplied progress note as `I1 Data/PROGRESS.md`.
- Recorded Bharat's proposed screening rule before any screen. Kept unresolved details explicit rather than inventing approvals or results.
- Expanded the empty Pradyumna template with per-format means, counts, direction and provenance fields from the stance protocol.
- Added source-audit reproduction and stronger candidate validation, plus folder-local exclusions for raw/private material.
- Preserved the candidate CSV and source-audit metadata values. Normalized CSV line endings to LF for a clean Git whitespace check. Documented C14's unmarked source edit and A04's control caveat.

## Pending experimental gates

`DECISIONS.md` records the remaining Bharat/Pradyumna/Kevin decisions: wording and rewording approvals, ranking edge cases, model revisions and the model-count discrepancy, pilot scope and freeze order, stance measurements, final 12+4 selection, calibration, item writing and independent blind validation. These are unfinished study work, not results of this initial handoff. The final experimental dataset is not complete.

Before publication, inspect the staged file list and full diff. Only the reviewed Anish text-file allowlist may be committed; exclude the original ZIP, OS metadata, raw Parquet, generated responses and private keys/annotations.
