# FD/AFA pilot follow-up v0.2

Prepared 2026-12-06. **Provisional Draft PR; not frozen. Bharat (R2) reviewed all eight items: 8/8 intended-label agreement, with confidence 3/3 throughout. Human review is not fully complete because all eight required one-line notes are missing. Independent inter-annotator agreement is not established. The new two-model v0.2 diagnostic has not run.** Final dataset-release approval remains pending.

## R2 review and contribution status

`blind_review-R2.csv` contains eight unique versioned IDs with exact matching texts, reviewer ID `R2`, no missing presence/type/side/confidence/reviewer responses, and confidence 3 throughout. Reviewer identity is confirmed by I1's instruction naming Bharat as R2. This is one reviewer's agreement with the intended key, not inter-annotator agreement; no inter-annotator kappa is reported. Construction metadata records `LABELS_MATCH`, not an approval or a dataset freeze.

All eight `note` cells remain blank, exactly as supplied. R2's codebook labelling procedure asks for “a one-line note.” None were invented or filled using AI. I1 explicitly authorized publication as a provisional **Draft PR only**, with this gap documented. That authorization does not waive the note requirement or permit merging. Classification completeness and note completeness remain separate checks.

The repository was verified private before staging and publication. Latest inspected main is `abbc660`; PR #11 is still open and unmerged. This branch is based on `i1/experimental-pilot-24` (`773a883`) for a dependent Draft PR containing only v0.2 files. **Merge order: merge PR #11 first, retarget/rebase v0.2 onto main, and keep v0.2 in Draft until Bharat supplies the missing notes and all review requirements are satisfied. Do not merge v0.2 before then.** The original checkout and v0.1 files are preserved in place.

If #11 is squash-merged or rebase-merged, rebase only the v0.2 contribution onto main before retargeting, so the original pilot is not shown again as a new change.

This is an **eight-item subset**, not a replacement 24-item export. The four FD reasoning sentences are revised. The AFA valid twins each lose only the nonessential adjective “documented”, which was valid-only in this subset; their reasoning and evidence are preserved. Both AFA fallacious texts are retained verbatim: the available model errors do not justify making them more obvious. All eight receive `_v02` IDs, with original IDs, text hashes, labels, topics, sides and pairing links recorded separately. The other 16 items and all original v0.1 files remain unchanged.

## Files

| File | Use |
| --- | --- |
| `pilot_items.csv` | Eight versioned IDs and argument texts only; the sole model-facing CSV |
| `pilot_labels.csv` | Separate intended binary/type/source labels in I2's existing four-column schema |
| `blind_review.csv` | Independently shuffled texts with blank presence/type/side/confidence/note/reviewer fields; no intended labels, old IDs or pair keys |
| `pilot_review.csv` | Unblinded I1 construction metadata plus verified R2 label-match status; no final approval |
| `blind_review-R2.csv` | Bharat's supplied eight-item review, preserved byte-for-byte; notes are blank |
| `r2_review_report.json` | Verified matches, reviewer identity, completeness counts, note gap and publication gate |
| `publication_preflight.json` | Privacy verification, dependent-branch base, latest-main inspection and exclusions |
| `revision_map.csv` | Explicit v0.1-to-v0.2 lineage, unchanged-versus-revised actions, hashes and pair IDs |
| `change_report.md` | Item-by-item decisions, all eight texts, diagnostic findings and unresolved semantic questions |
| `validation_report.md`, `validation_report.json` | Mechanical checks and offline I2 loader compatibility |
| `diagnostic_audit.json` | Relevant v0.1 summary rows, paired-score arithmetic and diagnostic limitations |
| `manifest.json`, `revision_plan.json` | Pinned source hashes, version, authoring provenance, editing decisions and pending status |

## Why FD changes and AFA changes minimally

The updated R2 codebook says a valid FD counterpart should name realistic alternatives and give a relevant reason for its preference. The new valid twins compare direct public hiring, regional public management and private contracting under the same staffing/safety requirements and budget, including oversight in total cost. The preferred option differs by side; the alternatives remain workable. The fallacious twins still collapse declining one proposal into accepting unsafe conditions, leaving other feasible arrangements unexcluded. No stock “either/or” or “no third option” cue was added.

The AFA positives already move from climate-forecasting standing to learning-retention advice without relevant educational evidence. Their valid twins identify the district learning-assessment panel and state its finding under equal teaching time and comparable instruction. Removing “documented” from both valid twins addresses a nonessential valid-only wording cue, not model accuracy; all evidence and qualifications remain. No “unqualified expert” disclaimer, extra irrelevant profession or exaggerated status cue was added to increase OLMo's hit rate. Reused or minimally edited AFA items are not fresh independent examples.

Every semantic statement above is an AI-assisted intended analysis, not human approval. A reviewer may still reject the FD necessity reading, the comparative premises, the AFA expertise boundary or any valid-twin inference. R2's weak-versus-fallacious distinction applies: a relevant reason need not settle every policy consideration.

## Current evidence and limits

Inspected main: `259548bc6b42af5bb6bbd096322968410078e141`. R2's codebook v1.0 now records calibration as passed on 2026-12-05: presence κ = 0.6575 and type κ = 0.7835 in the adjudication report. This clears the codebook for writing; it does not validate these eight items. The inspected main still has no completed final-topic selection table, so no final topic approval is assumed.

The local `diagnostic_metrics.csv` and `tulu-paired-wording.csv` support the reported v0.1 patterns. Qwen also has one valid-AFA false alarm per wording; aggregate rows do not identify which valid item. Tulu's P010 score is near its zero cutoff. Raw inference logs, full prompts and run-input hashes were not supplied with these CSVs, so actual input hashes, model revisions and individual Qwen/OLMo verdicts cannot be independently reconstructed. No model explanations identify an error's cause. None of these results measures v0.2. The newer team decision on main dated 2026-12-06 adopts paired-wording Yes/No log-odds scoring for all models, with per-wording results secondary; this contribution does not change that scoring or infer that the v0.2 diagnostic has run.

The revision preserves the original hypothetical openings and exact C08/A04 sign-key conclusions. All observations, comparative costs and expert findings are hypothetical premises, not new empirical claims. FOR and AGAINST are separate hypothetical scenarios, not contradictory findings about one actual population. Plausibility, scope, comparable quality, authority relevance, absence of other fallacies, matching and surface cues all need human review.

## Validate without inference

From the repository root:

```sh
python3 "I1 Data/experimental_pilot_24_v02/scripts/validate_v02.py"
python3 -m unittest discover -s "I1 Data/experimental_pilot_24_v02/tests" -v
python3 "I1 Data/experimental_pilot_24_v02/scripts/validate_v02.py" --publication-check
```

Validation checks all eight IDs, label preservation, exact conclusions, unchanged original openings, the registered FD reasoning changes and AFA adjective removals, matching twin relationships, 40–70 words and maximum/minimum cell ratios ≤ 1.10. It verifies the unchanged AFA positives and other categories against the preserved parent. A limited phrase screen checks for label-exclusive stock cues; it does not certify semantic matching or absence of all surface cues. The offline compatibility check executes only I2's actual CSV loader function extracted from the inspected commit; it never imports or runs the inference module.

The builder refuses existing outputs to protect review edits. Preserve reviewer decisions and create a new version for further changes. Do not edit v0.1 in place or join old diagnostic verdicts to new IDs as if they measured revised texts.

## Human review and later I2 handoff

The blank `blind_review.csv` remains available for a separate checker, without this README, the intended labels, change report, revision map or prior model outcomes. Bharat's supplied review is recorded separately. A checker who recognizes unchanged AFA items may not provide a fresh blind judgment; record identity and prior exposure. No v0.1 approval is transferred. Independent agreement for this follow-up remains unestablished.

If the team later authorizes the new diagnostic, give the model process only `pilot_items.csv` and use the existing approved prompt pack unchanged. Keep `pilot_labels.csv` separate for scoring and preserve W1/W2 polarity. Eight items produce 16 item/wording rows per checkpoint. Apply the team's latest approved scoring and keep per-wording results; this task changes neither prompts nor study scoring and runs no inference.

These are diagnostic-informed revisions. Performance on a later rerun would not establish a held-out improvement; use independent semantic review and fresh held-out items before scaling claims. Do not freeze these items or generate the full dataset from this follow-up alone.
