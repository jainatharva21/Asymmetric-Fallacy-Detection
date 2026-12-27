# Analysis

Everything from the main-run scores to the paper's results. The analysis was owned by Kevin; the report figures by Atharva.

| Path | What it is |
|---|---|
| [`Asymmetric_Fallacy_Detection.ipynb`](Asymmetric_Fallacy_Detection.ipynb) | The analysis notebook: power simulation, then the final analysis. Runs in Colab; the mixed models use R's `lme4` through `rpy2` |
| [`srw_checks.py`](srw_checks.py), [`srw_models.R`](srw_models.R) | Results the notebook does not compute: the same-argument comparison, the topic slopes, the topic bootstrap and smaller checks. Run `srw_checks.py` first |
| [`main_run/inputs/`](main_run/inputs/) | Notebook inputs: the 456 items, intended labels, both blind-check label files, and the main-run scores for all 10 checkpoints (`paired_scores.csv`, `per_wording_scores.csv`, `run_manifest.json`) |
| [`final_results/`](final_results/) | Results from the notebook and the two scripts |
| [`power_sim/`](power_sim/) | Power simulation results |
| [`report_figures/`](report_figures/) | Notebook and PNGs for the paper's method and appendix figures |

## `final_results/`

- `confirmatory/`: the pre-planned tests.
  - `confirmatory_glmm_summary.csv` has the main model: threshold shift γ, sensitivity shift δ and the side term.
  - `sdt_and_glmm_by_model.csv` and `sdt_and_glmm_by_fallacy.csv` break the result down by model and fallacy type.
  - `stance_strength_*.csv`, `paraphrase_noise_floor.csv` and `apolitical_controls.csv` are the robustness checks.
  - `tulu_training_progression.csv` tracks the Tulu 3 stages.
  - `qc_per_model.csv` and `qc_provenance_audit.csv` are data-quality checks.
  - Most tables also come as `.tex`.
- `exploratory/`: analyses not planned in advance. `srw_checks_output.txt` is the output of the two scripts.
- `figures/`: the results figures, in PNG and PDF.
- `items_clean_post_blind_check.csv` and `blind_check_drop_log.csv`: the 455 items used after dropping `EXP01_0122`.

In the model, `G = +½` codes congruent items and `-½` incongruent ones, so a negative γ means models flag arguments against their stance more often.
