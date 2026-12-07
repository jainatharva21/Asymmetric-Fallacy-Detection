# FD/AFA pilot follow-up v0.2

**Provisional Draft PR #14; not frozen. Bharat (R2)'s annotation requirements are satisfied for all eight items.** The completed review contains eight matching IDs/texts, 8/8 intended presence/type/side agreement, and all eight one-line notes. Seven confidence ratings are **3/3**; **P016_v02 is 2/3**. Independent inter-annotator agreement is not established. The revised items have not undergone the new two-model diagnostic, and no model-performance improvement is claimed.

## Completed R2 annotation

`blind_review.csv` is the authoritative completed review supplied by I1 on Bharat's behalf. Its original bytes and note wording are preserved. `blind_review-R2.csv` is an identical compatibility copy replacing the earlier incomplete record; these two files are **one annotation by one reviewer**, not independent annotations. `pilot_review.csv` copies Bharat's notes verbatim and records `R2_ANNOTATION_COMPLETE_RELEASE_PENDING`.

The earlier eight missing notes are now supplied, so that R2 annotation blocker is resolved. The completed source also changes P016_v02's confidence from the earlier record's 3/3 to **2/3**. No notes, labels or confidence ratings were invented, polished or rewritten by AI. Source hashes, item-level confidence and completeness checks are in `manifest.json` and `r2_review_report.json`.

R2 annotation completion does not establish independent agreement, final dataset release or successful diagnostic performance. Overall review/release status remains pending and `frozen` remains false. This task does not authorize merging.

## Files and separation

| File | Use |
| --- | --- |
| `pilot_items.csv` | Eight IDs and argument texts only; the sole model-facing input |
| `pilot_labels.csv` | Separate intended labels in I2's existing schema |
| `blind_review.csv` | Canonical completed R2 review with eight original notes |
| `blind_review-R2.csv` | Byte-identical compatibility copy of that same review |
| `blind_review_template.csv` | Preserved blank, shuffled sheet for another independent checker |
| `pilot_review.csv` | Intended labels, old/new text, generation rationale and verbatim R2 notes; not model input |
| `revision_map.csv`, `revision_plan.json` | Unchanged v0.1-to-v0.2 text/version lineage and revision decisions |
| `change_report.md` | Revision history and completed R2 annotation update |
| `validation_report.md`, `validation_report.json` | Structural, review-completeness and I2-loader checks |
| `manifest.json`, `r2_review_report.json` | Pinned provenance, source review hash and actual confidence distribution |
| `diagnostic_audit.json` | Historical v0.1 diagnostic summaries only |
| `publication_preflight.json` | Private-repository publication status, scope exclusions and Draft merge hold |

## Preserved argument design

This remains an eight-item FD/AFA follow-up, not a replacement full 24-item export. The four FD reasoning steps compare or improperly collapse realistic alternatives. The two valid AFA twins remove only the nonessential adjective “documented”; the fallacious AFA wording is retained. All item IDs, argument texts, intended labels, topics, sides, original openings, exact sign-key conclusions and pair relationships are unchanged by this review update. The original v0.1 pilot and the other four categories are preserved.

Every setting is explicitly hypothetical. Comparative staffing, safety, cost and learning evidence are scenario premises, not empirical findings. The original construction rationales remain in the change report; Bharat's supplied notes are recorded separately as actual annotation. No model response is treated as ground truth.

## Validation

From a full repository checkout containing the pinned source history:

```sh
python3 "I1 Data/experimental_pilot_24_v02/scripts/validate_v02.py" --publication-check
python3 -m unittest discover -s "I1 Data/experimental_pilot_24_v02/tests" -v
```

Twenty tests pass. Mechanical checks cover eight unique matching IDs/texts, 4 F/4 V, two complete four-version cells, four twin pairs, exact conclusions, preserved parent files and 40–70 words with at most 10% cell spread. FD is 53–56 words (5.66%); AFA is 51–54 (5.88%). I2's actual pinned CSV loader passes without loading model libraries or running inference.

Review checks require all eight R2 classifications and one-line notes, preserve the completed review hash, compare construction notes with the source verbatim, verify confidence per item, and reject a stale compatibility copy. The independent blank template stays blank. Completed R2 annotation permits this Draft update; it does not authorize merging or freezing. Rebuilding refuses existing review/output files.

## Draft PR and remaining work

PR #14 targets `i1/experimental-pilot-24` and remains Draft. PR #11 is still unmerged. After #11 merges, the team will retarget/rebase v0.2 onto main; if #11 is squash/rebase merged, transplant only the v0.2 contribution. No merge or retarget occurs in this task.

The repository is private. Changes are restricted to I1 v0.2 review/documentation/validation files; raw ConvinceQA data, credentials, unrelated workbooks, temporary files and the unrelated stance-review CSV remain excluded. R1/R2/I2/I3 files are unchanged.

For an independent annotation, distribute `blind_review_template.csv` without intended labels, previous notes or diagnostic outcomes and record reviewer identity/prior exposure. Independent agreement remains unestablished. If the team later runs the new diagnostic, only `pilot_items.csv` goes to inference and `pilot_labels.csv` stays separate for scoring. Keep the approved prompt pack and scoring rules unchanged. No v0.2 inference, full-dataset generation, merge or freeze is performed here.
