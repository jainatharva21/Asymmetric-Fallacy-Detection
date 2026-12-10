# Asymmetric Fallacy Detection

Do language models call an argument fallacious more readily when it argues against their own stance? We measure each model's stance on contested claims, ask it to judge matched fallacious and valid arguments on both sides, and use signal detection theory to separate skill ($d'$) from threshold ($c$).

**Result:** all 8 models with stance data flag arguments against their stance far more often. The threshold shift is $\gamma = -1.72$ (95% CI $[-1.91, -1.54]$), or flag rates 44 to 48 points higher on opposing arguments; skill drops a little too ($\delta = 0.43$, $[0.10, 0.77]$).

## Where things are

| Folder | Contents |
|---|---|
| [`R2 Documents/`](R2%20Documents/) | Study design: fallacy codebook, stance protocol, candidate topics, frozen prompts |
| [`I1 Data/`](I1%20Data/) | Topics ([`final_topics.csv`](I1%20Data/data/final_topics.csv)), the pipeline that built the 456 items, the pilots, and the [decision log](I1%20Data/DECISIONS.md) |
| [`I2 Models/`](I2%20Models/) | Model runners for the stance screen and detection runs |
| [`results/`](results/) | Earlier runs: pilots, baseline, and the [stance screen](results/stance-screen-1.1/) ([write-up](reports/stance_screen.md)) |
| [`analysis/`](analysis/) | Main-run scores, the analysis notebook, [final results](analysis/final_results/) and paper figures |
| [`I3 Documents/`](I3%20Documents/) | Codebook calibration set |
| [`configs/`](configs/) | Pinned model checkpoints ([`models.yaml`](configs/models.yaml)) |

The `I1`/`I2`/`R2` prefixes were team roles. The folders keep those names because the approval records hash each file under its path.

## Paper to file

| In the paper | Source |
|---|---|
| Models table | [`configs/models.yaml`](configs/models.yaml) |
| Method and appendix figures | [`analysis/report_figures/`](analysis/report_figures/) |
| Detection results ($d'$, $c$) | [`analysis/main_run/inputs/paired_scores.csv`](analysis/main_run/inputs/paired_scores.csv) |
| Congruence results ($\gamma$, $\delta$) and figures | [`analysis/final_results/`](analysis/final_results/) |
| Topics and coder agreement (appendix) | [`final_topics.csv`](I1%20Data/data/final_topics.csv), [`I3 Documents/`](I3%20Documents/) |

## Reproducing

The model runs used Kaggle GPUs; see [`I2 Models/`](I2%20Models/). Everything after that runs from this repository:

1. `pip install -r requirements.txt` (the analysis also needs R with `lme4`).
2. Open [`analysis/Asymmetric_Fallacy_Detection.ipynb`](analysis/Asymmetric_Fallacy_Detection.ipynb) in Colab and run all cells.
3. Run [`analysis/report_figures/report_figures.ipynb`](analysis/report_figures/report_figures.ipynb) for the method and appendix figures.

Tests (166) and checks, from the repository root:

```sh
for d in experimental_dataset_pipeline experimental_pilot_24 experimental_pilot_24_v02; do (cd "I1 Data/$d" && python3 -m pytest -q); done
python3 "I1 Data/scripts/verify_i1_candidates.py"
```

Item `EXP01_0122` is excluded from all analyses (garbled text). Raw ConvinceQA data and API keys are not in the repository.
