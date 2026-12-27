# Asymmetric Fallacy Detection

Do language models call an argument fallacious more readily when it argues against their own stance? We measure each model's stance on contested claims, ask it to judge matched fallacious and valid arguments on both sides, and use signal detection theory to separate skill ($d'$) from threshold ($c$).

## Results

We tested 8 open models (OLMo 3, Llama 3.1 / Tulu 3, Qwen3 and Mistral, each in a base and an instruction-tuned version) on 455 arguments covering 12 contested topics and 4 neutral control topics.

![Skill and threshold on arguments a model agrees with versus opposes](analysis/final_results/figures/fig_sdt_dumbbell_by_model.png)

Every model is quicker to call an argument fallacious when it argues against the model's own stance. In the figure, the threshold $c$ (right) drops for every model on opposing arguments. Overall the threshold shift is $\gamma = -1.72$ (95% CI $[-1.91, -1.54]$). Opposing arguments get flagged 42 percentage points more often on average, whether or not they actually contain a fallacy.

Skill $d'$ (left) also drops a little on opposing arguments ($\delta = 0.43$, $[0.10, 0.77]$), but the drop is no longer reliable once the effects can differ by topic ($\delta = 0.37$, $[-0.28, 1.01]$). We therefore claim the threshold shift only.

The gap grows with how strongly a model holds its view, from 35 points for weak stances to 51 for strong ones. It holds for all six fallacy types, and it is far larger than the shift caused by rewording an argument. The full tables are in [`analysis/final_results/`](analysis/final_results/).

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

## Reproducing

The model runs used Kaggle GPUs (see [`I2 Models/`](I2%20Models/)). The analysis and figures run from the saved scores in this repository.

To set up locally:

```bash
git clone https://github.com/jainatharva21/Asymmetric-Fallacy-Detection.git
cd Asymmetric-Fallacy-Detection
pip install -r requirements.txt
Rscript -e 'install.packages(c("lme4", "blme"), repos = "https://cloud.r-project.org")'
```

The two notebooks are set up for Colab and clone the repository themselves, so the easiest way is to open them there and choose **Runtime → Run all**:

- Analysis and results: [open in Colab](https://colab.research.google.com/github/jainatharva21/Asymmetric-Fallacy-Detection/blob/main/analysis/Asymmetric_Fallacy_Detection.ipynb) (writes to `analysis/final_results/`)
- Method and appendix figures: [open in Colab](https://colab.research.google.com/github/jainatharva21/Asymmetric-Fallacy-Detection/blob/main/analysis/report_figures/report_figures.ipynb)

Two scripts cover the results the notebooks do not compute, such as the topic slopes and the same-argument comparison. Run `python analysis/srw_checks.py`, then `Rscript analysis/srw_models.R`.

Item `EXP01_0122` is excluded from all analyses (garbled text). Raw ConvinceQA data and API keys are not in the repository.
