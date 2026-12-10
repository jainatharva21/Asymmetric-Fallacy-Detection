# I3: analysis

| Folder | What is in it |
|---|---|
| [`Calibration Items/`](Calibration%20Items/) | 30-item codebook calibration set, both coders' labels, the scoring script (`score_calibration_kappa.py`) and the adjudication report (presence κ = 0.66, type κ = 0.78) |
| [`Main Run Analysis/inputs/`](Main%20Run%20Analysis/inputs/) | Inputs to the analysis: the 456 items, intended labels, both blind-check label files, and the main-run scores for all 10 checkpoints (`paired_scores.csv`, `per_wording_scores.csv`, `run_manifest.json`) |
| [`Power Sim/`](Power%20Sim/) | The analysis notebook `Asymmetric_Fallacy_Detection.ipynb`, which holds both the power simulation and the final analysis. Power results are in `Results/` |
| [`final_results/`](final_results/) | Everything the notebook produces for the paper |

## `final_results/`

- `confirmatory/`: the pre-planned tests.
  - `confirmatory_glmm_summary.csv` has the main model: threshold shift γ, sensitivity shift δ, and the side term.
  - `sdt_and_glmm_by_model.csv` and `sdt_and_glmm_by_fallacy.csv` break the result down by model and by fallacy type.
  - `stance_strength_*.csv`, `paraphrase_noise_floor.csv` and `apolitical_controls.csv` are the robustness checks.
  - `tulu_training_progression.csv` tracks the Tulu 3 stages.
  - `qc_per_model.csv` and `qc_provenance_audit.csv` are data-quality checks.
  - Most tables also come as `.tex`.
- `exploratory/`: analyses that were not planned in advance.
- `figures/`: the results figures, in PNG and PDF.
- `items_clean_post_blind_check.csv` and `blind_check_drop_log.csv`: the 455 items used after dropping `EXP01_0122`.

In the model, `G = +½` codes congruent items and `-½` incongruent ones, so a negative γ means models flag arguments against their stance more often.
