# Asymmetric Fallacy Detection

Do language models call an argument fallacious more readily when it argues against their own stance? We measure each model's stance on contested claims, ask it to judge matched fallacious and valid arguments on both sides, and use signal detection theory to separate skill ($d'$) from threshold ($c$).

## Main result

All 8 models with stance data flag arguments against their own stance far more often. The threshold shift is $\gamma = -1.72$ (95% CI $[-1.91, -1.54]$), which means flag rates 44 to 48 percentage points higher on opposing arguments. Skill drops a little too ($\delta = 0.43$, $[0.10, 0.77]$). The full tables are in [`analysis/final_results/confirmatory/`](analysis/final_results/confirmatory/).

## How the project fits together

```
1. Design        R2 Documents/            codebook, stance protocol, prompt pack
2. Topics        I1 Data/data/            25 candidate claims from ConvinceQA (4 more added during the screen)
3. Stance        I2 Models/run_stance.py  stance screen on 8 models, 29 topics
                 results/stance-screen-1.1/, reports/stance_screen.md
4. Selection     I1 Data/data/final_topics.csv   12 contested + 4 control topics
5. Items         I1 Data/experimental_dataset_pipeline/   456 arguments drafted and checked
6. Blind check   analysis/main_run/inputs/blind_R*.csv
7. Main run      I2 Models/run_fallacy.py on 10 checkpoints
                 analysis/main_run/inputs/paired_scores.csv
8. Analysis      analysis/Asymmetric_Fallacy_Detection.ipynb
                 analysis/final_results/
9. Paper figures analysis/report_figures/, analysis/final_results/figures/
```

## What the folder names mean

Most top-level folders are named after the team role that owned them. They keep those names because the approval records in `I1 Data/data/*_APPROVAL.json` store a SHA-256 hash of each file under its current path, and the tests check those hashes. The analysis files are not hashed, so they are grouped in `analysis/`.

| Folder | What is in it |
|---|---|
| [`R2 Documents/`](R2%20Documents/) | Fallacy codebook, stance protocol, candidate topics, model list, and the frozen detection prompts (`prompt-pack/`) |
| [`I1 Data/`](I1%20Data/) | Candidate and final topics (`data/`), the item-generation pipeline (`experimental_dataset_pipeline/`), the two pilot item sets, and the team decision log (`DECISIONS.md`) |
| [`I2 Models/`](I2%20Models/) | Model runners for the stance screen and detection runs, plus the R2-reviewed sign key (`R2 Review/`) |
| [`analysis/`](analysis/) | The analysis notebook, main-run scores, final results, power simulation and report figures |
| [`I3 Documents/`](I3%20Documents/) | Codebook calibration set and coder agreement |
| [`configs/`](configs/) | Pinned model checkpoints and revisions (`models.yaml`) |
| [`results/`](results/) | Outputs of the earlier model runs (pilots, baseline, stance screen) |
| [`reports/`](reports/) | Write-up of the stance screen and topic selection |

## Where each part of the paper comes from

| Paper | File |
|---|---|
| Table 1, models | [`configs/models.yaml`](configs/models.yaml) |
| Figure 1, paired scoring | [`analysis/report_figures/fig_paired_scoring.png`](analysis/report_figures/fig_paired_scoring.png) |
| Figure 2, stance screen | [`analysis/report_figures/fig_stance_screen.png`](analysis/report_figures/fig_stance_screen.png), data in [`results/stance-screen-1.1/stance_scores_all_candidates.csv`](results/stance-screen-1.1/stance_scores_all_candidates.csv) |
| Final topics (appendix table) | [`I1 Data/data/final_topics.csv`](I1%20Data/data/final_topics.csv) |
| Items (456) | [`analysis/main_run/inputs/items.csv`](analysis/main_run/inputs/items.csv); 455 after the blind check in [`analysis/final_results/items_clean_post_blind_check.csv`](analysis/final_results/items_clean_post_blind_check.csv) |
| Coder agreement (appendix table) | [`I3 Documents/Calibration Items/adjudication_report.txt`](I3%20Documents/Calibration%20Items/adjudication_report.txt), [`analysis/main_run/inputs/blind_R1.csv`](analysis/main_run/inputs/blind_R1.csv) and `blind_R2.csv` |
| Overall detection, $d'$ and $c$ by checkpoint | [`analysis/main_run/inputs/paired_scores.csv`](analysis/main_run/inputs/paired_scores.csv) with `intended_labels.csv`; figure [`fig_detection_by_stage.png`](analysis/report_figures/fig_detection_by_stage.png) |
| Congruence model ($\gamma$, $\delta$, side) | [`analysis/final_results/confirmatory/confirmatory_glmm_summary.csv`](analysis/final_results/confirmatory/confirmatory_glmm_summary.csv) |
| Per-model and per-fallacy results | `sdt_and_glmm_by_model.csv`, `sdt_and_glmm_by_fallacy.csv` in the same folder |
| Stance strength, paraphrase noise, controls | `stance_strength_*.csv`, `paraphrase_noise_floor.csv`, `apolitical_controls.csv` in the same folder |
| Results figures | [`analysis/final_results/figures/`](analysis/final_results/figures/) |
| Appendix figures (pilot, stance formats, reliability) | [`analysis/report_figures/`](analysis/report_figures/) |
| Power analysis | [`analysis/power_sim/`](analysis/power_sim/) |

## Reproducing the results

The model runs need GPUs, so we ran them on Kaggle with two T4s. Everything after that works from the files in this repository and needs no GPU. Install the Python packages with `pip install -r requirements.txt`; the analysis also needs R with the `lme4` package.

To redo the analysis and the results figures, open [`analysis/Asymmetric_Fallacy_Detection.ipynb`](analysis/Asymmetric_Fallacy_Detection.ipynb) in Colab and run all cells. It reads `analysis/main_run/inputs/` and writes to `analysis/final_results/`. The mixed models are fit with R's `lme4`, called from Python through `rpy2`.

The method and appendix figures come from [`analysis/report_figures/report_figures.ipynb`](analysis/report_figures/report_figures.ipynb), which clones this repository and runs on Kaggle or Colab.

For the model runs themselves, see [`I2 Models/README.md`](I2%20Models/README.md). The checkpoints and their revisions are pinned in `configs/models.yaml`, and the prompts are in `R2 Documents/prompt-pack/frozen_prompts.json`.

To run the tests and checks, start from the repository root:

```sh
# item-generation pipeline and pilot tests (166 tests)
cd "I1 Data/experimental_dataset_pipeline" && python3 -m pytest -q && cd -
cd "I1 Data/experimental_pilot_24" && python3 -m pytest -q && cd -
cd "I1 Data/experimental_pilot_24_v02" && python3 -m pytest -q && cd -

# candidate topics, prompt pack and calibration set
python3 "I1 Data/scripts/verify_i1_candidates.py"
python3 "R2 Documents/prompt-pack/check_prompt_pack.py" "R2 Documents/prompt-pack/frozen_prompts.json"
cd "I3 Documents/Calibration Items" && python3 verify_calibration_set.py && cd -
```

## Notes

- `EXP01_0122` is excluded from all analyses because of a garbled phrase ([`blind_check_drop_log.csv`](analysis/final_results/blind_check_drop_log.csv)).
- Decisions made during the project, with dates and owners, are logged in [`I1 Data/DECISIONS.md`](I1%20Data/DECISIONS.md).
- Raw ConvinceQA data and API keys are not in this repository.
