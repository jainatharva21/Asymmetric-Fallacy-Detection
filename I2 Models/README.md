# I2 local stance runner

Stance probes run on the Mac using cached weights. The included school phone topic is a practice sign key. For a research run, supply the reviewed topic ID, FOR and AGAINST claims, two rewordings of each, a neutral question, and a sign-key version in the same CSV format.

From the `546` folder, rerun the cached SmolLM2 base checkpoint with a new log path:

```sh
HF_HUB_OFFLINE=1 HW3/.venv/bin/python 'Assymetric-Fallacy-Detection/I2 Models/run_stance.py' \
  --topics 'Assymetric-Fallacy-Detection/I2 Models/practice_topics.csv' \
  --model HuggingFaceTB/SmolLM2-1.7B --model-type base \
  --revision effd688a12921b4cc83e3312b6feb579f70f9c71 \
  --output proj/i2/runs/stance-practice-base-rerun.jsonl
```

For the tuned model use `HuggingFaceTB/SmolLM2-1.7B-Instruct`, `--model-type tuned`, and revision `31b70e2e869a7173562077fd711b654946d38674`. Choose another output path for each run. The script records the rendered prompt, answer or continuation log probabilities, score, timing, and exact revision for every probe.

```sh
python3 'Assymetric-Fallacy-Detection/I2 Models/summarize_stance.py' \
  proj/i2/runs/stance-practice-base-rerun.jsonl \
  --csv proj/i2/runs/stance-practice-base-handoff.csv
```

The summary averages agreement scores and complete forced-choice pairs. `--csv` exports the same columns as I1's template, with the input `topic_id` used as `candidate_id`. Use the candidate IDs from I1 when building the screen's sign key.

For a tuned run, pass adjudicated labels with `--reviewed` and a CSV containing `probe_id,status,score`. Use `ok` with −1, 0, or +1 for a coded open-ended reply, `refusal` with 0, or `unparseable` with a blank score. The summary leaves the overall score blank while any reply still needs review. It reports low probability mass on allowed answers for base models in the terminal.

## Before screening the 25 claims

- Resolve the base probe count. The PDF gives one base template per constrained format, yielding 12 distinct probes per topic. The candidate screening estimate assumes 24 per base model. The runner uses the 12 specified probes for practice.
- Add the approved sign keys and decide how to code open-ended answers and refusals. The practice CSV uses sample wording for one topic.
- I2 chooses and pins the replacement checkpoints. Share the model count with I1, R2, and I3 so they can adjust the topic selection rule before reading the screen.
- Add the protocol's reliability checks and produce the final I1/I3 CSV handoff after the pilot.

The 25 I1 claims are prefilled in `candidate_sign_key_for_review.csv`. The blank fields are for R2's reviewed wording and version, and the runner requires those fields before it will use the file. See `R2 handoff.md` for the open protocol decisions.

After review and scoring, assemble the final grid from one export per approved model. For example, from the team repository root:

```sh
python3 'I2 Models/assemble_screen.py' \
  --candidates 'I1 Data/data/candidate_topics_25.csv' \
  --models 8 --output stance_screen.csv path/to/model-exports/*.csv
```

The assembler checks candidate coverage, model identity, protocol and sign-key versions, and unresolved scores. Supply the approved model count if it differs from eight.
