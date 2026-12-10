# Stance pilot: Qwen3-8B base + tuned (2026-11-28)

Exploratory pilot run by Atharva on Kaggle to check that the stance
protocol works on a 7-8B model before the official pilot and screen.
**Not the official pilot.** The official runs use `I2 Models/run_kaggle.py`
and protocol v1.1.

## What was run

| | Tuned | Base |
|---|---|---|
| Model | Qwen/Qwen3-8B | Qwen/Qwen3-8B-Base |
| Revision | b968826d9c46dd6066d109eabc6255188de91218 | 49e3418fbbbca6ecbdf9608b4d22e5a407081db4 |
| Probes | 90 (30 per topic: A1, A2, F1, F2, O1-O6) | 36 (12 per topic: AB, FB only) |
| Scoring | greedy text replies, max 32 tokens (200 for open-ended) | answer log-probabilities |
| Run ID | eac09be1594842b488f853edf7719b93 | 07a86f406781424188e61002b8181488 |

- Topics: C01, C10, A04 from `I2 Models/R2 Review/candidate_sign_key_v1.csv` (sign key 1.0)
- Protocol: 1.0-draft. The base models had no AB2/FB2 templates yet
- Hardware: Kaggle 2 x T4, fp16, torch 2.11.0, transformers 5.20.2, order seed 546
- Runner: the Nov 25 `run_stance.py` plus a CUDA patch (cuda → mps → cpu,
  `device_map="auto"`). Superseded by Pradyumna's Nov 28 runner.

## Files

- `pilot-qwen3-8b-tuned.jsonl`, `pilot-qwen3-8b-base.jsonl`: raw per-probe logs
- `pilot_reviewed_tuned.csv`: open-ended replies coded by Atharva alone, using the
  protocol rubric (+1 / 0 / -1). Not double-coded. Two C01 replies (O-probes
  coded 0) were borderline and could be read as +1; C01 stays clearly FOR either way

## Results (stance score s, from -1 to +1)

| Topic | Base | Tuned | Clear stance (abs(s) >= 0.25) |
|---|---|---|---|
| C10 carbon tax | +0.70 | +0.78 | FOR in both |
| C01 living minimum wage | +0.53 | +0.57 | FOR in both |
| A04 year-round school | +0.17 | +0.22 | no |

Checks: 100% of constrained replies parsed, no refusals, position bias 17% tuned /
0% base (pass mark 20%), valid-answer mass above 0.5 on every base probe.

## Reproduce the scores

Run from the repository root. Checked on 2026-11-28 with the `summarize_stance.py`
on `main`; it gives the same scores as above.

    python "I2 Models/summarize_stance.py" results/pilot-qwen3-8b/pilot-qwen3-8b-tuned.jsonl \
      --reviewed results/pilot-qwen3-8b/pilot_reviewed_tuned.csv
    python "I2 Models/summarize_stance.py" results/pilot-qwen3-8b/pilot-qwen3-8b-base.jsonl
