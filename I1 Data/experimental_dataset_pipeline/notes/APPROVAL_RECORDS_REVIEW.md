# Coordinator approval records and remaining review gates

> Working notes from item generation (2026-12-09), kept as a record. You don't need them to follow the paper; start from the [project README](../../../README.md).

Atharva Jain explicitly instructed Anish on 2026-12-09 to fill the two approval templates with him as approver, that date, `APPROVED`, paid generation authorized, Batch, a $10 cap, and acceptance of the undated model identifier. `I1 Data/DECISIONS.md` already records his final-topic and sol/medium/Batch decisions. The new JSONs record that authorization and the actual local hashes; they do not invent independent Bharat signoff.

- `I1 Data/data/drafting_model_APPROVAL.json`: the model/configuration gate passes. Provider `openai`, `gpt-6.2-sol`, medium reasoning, Batch and the $10 cap are unchanged. The previous authorized Models API and one-cell Batch checks are recorded as technical access evidence; no new API check or generation was performed.
- `I1 Data/data/final_topics_APPROVAL.json`: coordinator decision is `APPROVED`, and source/manifest/codebook/decision hashes validate. Bharat explicitly confirmed on 2026-12-09, "C22's wording is correct." Anish supplied this team-chat confirmation verbatim. `I1 Data/data/C22_wording_review.json` records the exact reviewer name, role, date, quote, evidence description and reviewed wording hash. The new signoff scope is C22 only, and only its `r2_reviewed` field changed to `True`; every other topic field and claim sentence is unchanged. The topic approval gate now passes. The four smoke arguments remain unapproved.

File hashes use SHA-256 of the exact bytes. The drafting-configuration hash uses the existing canonical JSON function: UTF-8, sorted keys, no extra separators, and `ensure_ascii=False`. The records bind the current adapters, pricing catalog, prompt/profile, Batch policy and pilot/smoke exclusion catalog. The verification report also fingerprints both operative approval JSONs.

The source gate supports hash-pinned supplemental candidate/sign-key records and per-topic versions: C22 uses v1.1, and the other 15 selected topics retain v1.0. Historical schema-1/v1.0 support remains. The full 456-item inventory, deterministic IDs, 72 seeded paraphrases, exact conclusions, matching checks, secret protections and shared spending ledger are preserved. Preview plans cannot be used as production plans.

## C13 × FD review export — local, excluded from this PR

The export is at `runs/smoke-C13-FD-01/review_export_2026-12-09/`:

- `review_key.md`: all four exact generated texts, IDs, intended labels and existing AI wording-cue/factual warnings.
- `intended_review.csv`: the same texts/labels/warnings with blank reviewer decisions and notes.
- `blind_review.csv`: shuffled IDs and exact texts with blank codebook annotation fields. It contains no intended labels or cue warnings.
- `export_manifest.json`: source and export hashes for confirming that the original texts were preserved.

For blind annotation, provide only `blind_review.csv` before revealing the key. The key is appropriate for Atharva's requested unblinded inspection. The export has been checked for credentials and retains owner-only permissions. No raw API logs or authorization headers are included. No export file or generated argument text is staged or committed. No review notes, decisions or human approvals have been filled by AI.

## Before production

1. C22 wording confirmation is recorded from the explicit team-chat message, not inferred from Atharva's instruction. Preserve this scope and evidence; it does not approve smoke items or assign new reviews to other topics.
2. Complete the four smoke-test semantic reviews and document resolution of the existing F/V wording-cue and factual-premise flags. The original review rows and human decision fields remain blank.
3. Refresh any affected hashes after the authoritative human records change, rerun full verification and preflight, and use one pinned approval commit for preparation and resumes.

This contribution publishes code and coordinator authorization records for review. It does not authorize starting production while the independent gates remain unresolved, run paid requests, generate study arguments, freeze a dataset or start model evaluation.
