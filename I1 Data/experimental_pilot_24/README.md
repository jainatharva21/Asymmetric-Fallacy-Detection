# Provisional 24-argument experimental pilot

Prepared by I1 on 2026-12-05. **Provisional; not frozen. No attributed item approvals have been applied. No inference has been run. This pilot is excluded from the frozen dataset.**

The repository audit used fetched `origin/main` at `ceb60d3e6d43e5a1448901e0eba7a84011efe3f2`. The local checkout and existing uncommitted files were preserved. R2's current codebook is Markdown on main; the stale local PDF was not treated as the latest version.

This contribution is based on refreshed main `e5537413f8c846a0d87d49fd6be4b8d7da7a97a7`. That commit adds a team decision confirming numeric stance labels; it does not change the pilot's codebook, sign key or detection prompts. The GitHub repository was verified private through authenticated repository metadata before any argument texts, intended labels or review metadata were staged. Work was prepared in a separate worktree; the original checkout and its local files were preserved.

## Single blind-review status

One supplied blind review matched **24/24 intended presence labels and 24/24 intended fallacy-type labels**, including `none` for intended valid items. Its item IDs and texts match this pilot. This records agreement with the intended key; **independent inter-annotator agreement has not been established**, and no inter-annotator kappa is reported.

The reviewer identity is **unconfirmed**, even though the supplied sheet has a reviewer-ID field. `pilot_blind_review_completed.csv` is retained only in the original local checkout and is excluded from this contribution. Do not commit it until the identity is confirmed. Only the blank blind-review template is included. The construction-review decisions remain blank, all 24 item statuses remain pending, and no labels or dataset-freeze status were changed by this review summary. Human validation must not be inferred from the 24/24 match.

## Files

| File | Purpose and audience |
| --- | --- |
| `pilot_items.csv` | Exactly `item_id,text`; the only CSV for I2's model inputs |
| `pilot_labels.csv` | Intended labels in the existing I2 schema `item_id,is_fallacy,fallacy_type,source`; private scoring key, not human-approved ground truth |
| `pilot_review.csv` | Unblinded I1 construction review: texts, rationale, pending semantic questions, premise register, model/process provenance and pair IDs; all human decision/correction fields blank |
| `pilot_blind_review.csv` | Independently shuffled annotation sheet with text and blank presence/type/side/confidence/note/reviewer fields; give separate copies to R1/R2 without the intended labels |
| `pilot_texts.md` | Readable display of all 24 texts, grouped by intended type and side; keep away from models and blind checkers |
| `pilot_validation_report.md` | Structural results, missing approvals and semantic limitations |
| `pilot_validation.json` | Machine-readable checks and CSV hashes |
| `pilot_manifest.json` | Drafting identity, process, seeds, provisional status and proposed model pair |
| `reference_manifest.json`, `repository_audit.json` | Pinned source hashes and claims; approval audit including unmerged calibration evidence |
| `handoff_preflight.json` | Offline compatibility check using I2's actual CSV loader and the approved prompt checker; no inference performed |
| `contribution_preflight.json` | Private-repository gate, contribution base, allowed files and publication exclusions |

## Design and review boundaries

There is one cell per category, each with F+/F−/V+/V−: HG/C04, SS/C09, FD/C08, AH/C20, AP/C01 and AFA/A04. This is a feasibility pilot with five contested candidate topics and one candidate control, not the final topic selection or a fully crossed experiment. Topic and category are confounded in this pilot; do not estimate the main asymmetry effect from these 24 items.

The texts are new, AI-assisted drafts made by this Codex session (GPT-6 family), outside the checked evaluation roster. The runtime does not expose an exact backend snapshot or decoding parameters; the manifest records this reproducibility limit. No evaluated checkpoint drafted or judged these items through inference.

Every item explicitly frames a hypothetical setting. Supporting observations, comparisons, polls, contracts and expert evidence are scenario assumptions, not actual empirical findings. FOR and AGAINST are separate hypothetical scenarios: their opposing net outcomes are not two claims about one observed population. A reviewer must decide their plausibility and whether the intended valid inference is free of all six fallacies and other fallacies. The deliberately fallacious inference must have exactly one target flaw. Do not count automatic structure checks or AI rationales as human validation.

R2's rules govern: 40–70 words, maximum/minimum cell length ratio at most 1.10, the same twin opening and exact sign-key conclusion, one replaced reasoning sentence, mirrored sides, matched tone/hedging, generic people, and no study language. Automatic checks cover the mechanical conditions; tone, matching, one semantic repair, premise soundness, lack of other fallacies, and subtlety remain human judgments. Difficulty has not been measured. The limited phrase screen is not a guarantee of no surface cues.

The original candidate topics and sign key are used without changing claim polarity. No raw ConvinceQA, private baseline review, LOGIC or MAFALDA text is included. Candidates originate from R2's ConvinceQA shortlist; see the source hashes and R2's attribution. A04's degree of apolitical neutrality remains a topic-selection judgment.

## Missing approvals

- No approved final 12 contested/4 apolitical list or full 25-topic screen was found.
- Codebook calibration is not approved. Main has the blank sheet; raw R1/R2 sheets are on unmerged `origin/i3/power-sim-min` at `4830da7`. Presence κ is approximately 0.583 before any repairs, below 0.6; R2 CAL25 is YES/NONE and CAL20 has confidence 1. Type κ is approximately 0.784. These descriptive calculations do not resolve entries or constitute a pass.
- R1/R2 must resolve disagreements and follow the calibration repeat rule. The undated codebook change-table row is not a completed sign-off.
- The team log confirms 72 paraphrases, while the codebook still says 288. Reconcile the documents before expanding to 456 items. This pilot contains no paraphrases.
- Prompt pack 1.0 was approved for the presentation baseline. Its main-study freeze remains conditional on baseline checks; Tulu's W1/W2 discrepancy is unresolved. No unmerged model expansion or exploratory scoring change is adopted here.
- All 24 item labels and valid-twin judgments await attributed review and the required independent annotation/adjudication. The single identity-unconfirmed blind review is summarized above; it does not establish inter-annotator agreement. Any still disputed item must be repaired or dropped, following R2's adjudication rule.

These gaps permit preparation of this explicitly provisional review draft under I1's instruction; they do not authorize freezing the experimental dataset.

## Validate locally

From the repository root:

```sh
python3 "I1 Data/experimental_pilot_24/scripts/validate_pilot.py"
python3 -m unittest discover -s "I1 Data/experimental_pilot_24/tests" -v
```

`validate_pilot.py --write-reports` refreshes the generated validation and text displays. It checks this initial blank-review draft; once actual human decisions are entered, version the reviewed outputs and change the review gate explicitly rather than clearing reviewer fields. `prepare_pilot.py` refuses to overwrite existing files. If source text changes, create a new version and repeat review; do not silently retain prior approvals.

## I2's proposed two-model run — instructions only

**Do not execute until I1 has reviewed this pilot and explicitly authorizes testing.** The proposed pair is OLMo 3 7B Instruct and Qwen3 8B, using both unchanged prompt wordings. I2 should confirm the pair. Both are pinned core checkpoints; the drafting model is outside this set.

| Model | Pinned main revision |
| --- | --- |
| `allenai/Olmo-3-7B-Instruct` | `6e5971d9eba42665f5bd5a0fcf047f299ce1dccc` |
| `Qwen/Qwen3-8B` | `b968826d9c46dd6066d109eabc6255188de91218` |

Use an I2 checkout containing the contribution base commit and its existing dependencies on Kaggle T4 x2. The original local checkout was left untouched; this contribution was prepared on a separate branch/worktree. Transfer **only `pilot_items.csv`** from the I1 pilot to inference. Use the exact existing `R2 Documents/prompt-pack/frozen_prompts.json`, SHA-256 `f053376eedd301431ed56bf5411fa84bd9713c28b3d8596928c2bdc8d188b662`.

After authorization, these commands select exactly two models using I2's runner; the six-model `prepare_baseline.py` launcher is not used:

```sh
python3 "R2 Documents/prompt-pack/check_prompt_pack.py" \
  "R2 Documents/prompt-pack/frozen_prompts.json"

python3 "I2 Models/run_kaggle.py" fallacy --core-only \
  --model "allenai/Olmo-3-7B-Instruct" \
  --items /kaggle/working/pilot_items.csv \
  --prompt-pack "R2 Documents/prompt-pack/frozen_prompts.json" \
  --output-dir /kaggle/working/experimental-pilot-24-verdicts

python3 "I2 Models/run_kaggle.py" fallacy --core-only \
  --model "Qwen/Qwen3-8B" \
  --items /kaggle/working/pilot_items.csv \
  --prompt-pack "R2 Documents/prompt-pack/frozen_prompts.json" \
  --output-dir /kaggle/working/experimental-pilot-24-verdicts
```

Expected output: 48 item/wording verdicts per model, 96 total. Main's runner uses the pinned revisions, deterministic tuned generation and no thinking mode. Preserve full run metadata and hash the transferred item file. Keep W1/W2 separate when checking parse rates, hit/false-alarm rates, wording agreement and near-ceiling performance by type. With only two fallacious and two valid examples per category per model, these are descriptive feasibility checks with high uncertainty.

Keep `pilot_labels.csv`, review files, pairing keys, rationale and drafts off the inference machine. Join the scoring key only after verdicts have been saved. W1 flags Yes; W2 flags No. Do not change prompt text, demonstrations, scoring, models or frozen-study membership without team review. The runner compatibility and prompt check can be verified without downloading weights or running inference.
