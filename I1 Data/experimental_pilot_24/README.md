# Pilot v0.1: 24 items

A feasibility pilot written before the main item set, to check that the matched-twin design keeps models off the ceiling. It has one cell per fallacy type, each with F+, F−, V+ and V−: HG/C04, SS/C09, FD/C08, AH/C20, AP/C01 and AFA/A04. Topic and type are confounded here, so these items say nothing about the asymmetry effect, and none of them are in the main set.

## Result

Qwen3 8B and OLMo 3 7B Instruct were less sensitive on these items than on the 86 textbook baseline items ($d'$ 2.54 to 1.75 and 1.67 to 0.85). That confirmed the design is harder than textbook examples; see the pilot figure in [`analysis/report_figures/`](../../analysis/report_figures/). One blind review matched the intended presence and type labels on all 24 items. The weak FD and AFA items were revised in [v0.2](../experimental_pilot_24_v02/).

## Files

| File | Contents |
| --- | --- |
| `pilot_items.csv` | `item_id,text`, the only file given to models |
| `pilot_labels.csv` | Intended labels, kept separate for scoring |
| `pilot_review.csv` | Construction notes, rationale and provenance for each item |
| `pilot_blind_review.csv` | Shuffled blank sheet for blind coders |
| `pilot_texts.md` | All 24 texts, grouped by type and side (generated) |
| `pilot_validation_report.md`, `pilot_validation.json` | Structural checks (generated) |
| `*_manifest.json`, `*_preflight.json`, `repository_audit.json` | Provenance and pre-publication checks |

The items were drafted with an AI model outside the evaluated set, and every scenario is explicitly hypothetical.

## Checks

```sh
python3 "I1 Data/experimental_pilot_24/scripts/validate_pilot.py"
cd "I1 Data/experimental_pilot_24" && python3 -m pytest -q
```
