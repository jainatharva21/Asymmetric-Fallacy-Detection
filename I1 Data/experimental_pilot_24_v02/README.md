# Pilot v0.2: revised FD and AFA items

A follow-up to [pilot v0.1](../experimental_pilot_24/) that revises its eight false-dilemma (FD) and false-authority (AFA) items, where the v0.1 models made the most errors (Qwen3 flagged both valid FD items; OLMo missed both fallacious AFA items in both wordings). The other four types are unchanged and not repeated here.

- **FD:** the reasoning now compares or wrongly collapses realistic alternatives.
- **AFA:** the valid twins drop the adjective "documented". The fallacious wording is kept.

IDs, topics, sides, openings, conclusions and pairings are unchanged from v0.1.

Bharat labelled all eight blind, matching the intended presence, type and side on 8/8 (confidence 3/3 on seven, 2/3 on P016_v02). These items were not rerun on models and are not in the main set.

## Files

| File | Contents |
| --- | --- |
| `pilot_items.csv` | `item_id,text`, the only file given to models |
| `pilot_labels.csv` | Intended labels |
| `blind_review.csv` | Bharat's completed blind review (`blind_review-R2.csv` is an identical copy) |
| `blind_review_template.csv` | Blank sheet for another coder |
| `pilot_review.csv` | Old and new text, rationale and Bharat's notes |
| `revision_map.csv`, `revision_plan.json`, `change_report.md` | What changed from v0.1 and why |
| `validation_report.*`, `manifest.json`, `*_report.json`, `*_audit.json`, `publication_preflight.json` | Checks and provenance |

## Checks

```sh
python3 "I1 Data/experimental_pilot_24_v02/scripts/validate_v02.py" --publication-check
cd "I1 Data/experimental_pilot_24_v02" && python3 -m pytest -q
```
