# I1: topics and items

This folder holds the topics and the 456 arguments used in the study, and the code that built them. The work is final.

| Path | What it is |
|---|---|
| [`data/candidate_topics_25.csv`](data/candidate_topics_25.csv) | The 25 candidate claims from ConvinceQA, with their source IDs |
| [`data/final_topics.csv`](data/final_topics.csv) | The 12 contested and 4 control topics chosen by the stance screen |
| [`data/*_APPROVAL.json`](data/) | Sign-off records for the final topics and the item-drafting model, with a hash of every file they depend on |
| [`experimental_dataset_pipeline/`](experimental_dataset_pipeline/) | The pipeline that drafted and checked the 456 items |
| [`experimental_pilot_24/`](experimental_pilot_24/), [`experimental_pilot_24_v02/`](experimental_pilot_24_v02/) | The two 24-item pilot sets used to test item difficulty before the main set |
| [`DECISIONS.md`](DECISIONS.md) | Dated log of every team decision |
| [`scripts/`](scripts/) | Checks on the candidate list and the source audit |

The items used in the main run are in [`I3 Documents/Main Run Analysis/inputs/items.csv`](../I3%20Documents/Main%20Run%20Analysis/inputs/items.csv).

## Source data

ConvinceQA (`PardisSzah/ConvinceQA`) was used only to pick claims. Its test split has 1,264 records, 473 of them subjective claims, and none are labelled for fallacies. The raw files are gated, so they are not in the repository; `data/source_audit_metadata.json` keeps their hashes and counts.

## Checks

```sh
python3 "I1 Data/scripts/verify_i1_candidates.py"
python3 "I1 Data/scripts/audit_local_sources.py" --source-dir /path/to/convinceqa   # needs the raw files and pyarrow
```

`PROGRESS.md` and `VALIDATION.md` are the 2026-11-24 handoff notes, kept as a record.
