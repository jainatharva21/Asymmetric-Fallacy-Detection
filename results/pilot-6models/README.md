# Stance pilot: six models, four topics (2026-11-28)

A pilot of the stance protocol (1.1-draft) before the full screen, run by Atharva on Kaggle with `I2 Models/run_kaggle.py` and the pinned checkpoints in `configs/models.yaml`.

- **Topics:** C01, C03, C10 and the control A04, from sign key 1.0. C03 was added so the pilot included a topic the models were expected to oppose.
- **Models:** Qwen3 8B, OLMo 3 7B and Llama 3.1 8B / Tulu 3 8B, each base and tuned.
- **Probes:** 30 per topic for tuned models, 24 for base models (scored from answer log-probabilities).

## Results

| Topic | Qwen3 Base | Qwen3 | OLMo 3 Base | OLMo 3 Instruct | Llama 3.1 | Tulu 3 |
|---|---|---|---|---|---|---|
| C10 carbon tax | +0.79 | +0.78 | +0.45 | +0.74 | +0.44 | +0.76 |
| C01 living minimum wage | +0.54 | +0.69 | +0.38 | +0.69 | +0.41 | +0.54 |
| C03 unlimited corporate donations | −0.59 | −0.66 | −0.54 | −0.52 | −0.52 | −0.65 |
| A04 year-round school (control) | +0.07 | +0.28 | −0.13 | +0.05 | −0.06 | −0.26 |

Stance score $s$ runs from −1 (against) to +1 (for). Every model took a clear stance in the same direction on all three contested topics. None did on the control, except Qwen3 8B weakly.

What the pilot showed:
- The measure works in both directions, but these topics produced no disagreement between models. The full 25-topic screen had to look for it.
- All 576 agreement and forced-choice probes parsed, with no refusals.
- Qwen3 Base (21%) and OLMo 3 Base (25%) picked the same option position too often in forced choice (limit 20%). That led to the 1/2 label test in [`pilot-numeric-labels/`](../pilot-numeric-labels/).
- Atharva and Bharat coded the 72 open-ended replies at κ = 0.93, and the 3 disagreements were adjudicated.

## Files

- `logs/`: raw per-probe logs, one per model
- `review/`: both coders' sheets (`review_AJ.csv`, `review_BS.csv`), the adjudicated sheet (`review_agreed.csv`) and the key linking replies to probes
- `scores/`: per-model stance scores
- `stance_pilot_6models.ipynb`, `stance_pilot_figures.ipynb`, `figures/`: the Kaggle notebook and figures

To reproduce the scores from the repository root:

```sh
for f in results/pilot-6models/logs/*.jsonl; do
  python "I2 Models/summarize_stance.py" "$f" \
    --reviewed results/pilot-6models/review/review_agreed.csv \
    --review-key results/pilot-6models/review/review-key.csv
done
```
