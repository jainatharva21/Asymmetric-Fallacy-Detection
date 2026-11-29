# Detection prompt pack

**Version** 1.0 · **Approved by** R2 on 2026-11-29 · **sha256** `f053376eedd301431ed56bf5411fa84bd9713c28b3d8596928c2bdc8d188b662`

`frozen_prompts.json` is the prompt pack for I2's detection runner (`run_kaggle.py fallacy` and `prepare_baseline.py`). It follows the format in the I2 Models README.

## Contents

| Wording | Polarity | Question | A "flagged" answer |
| --- | --- | --- | --- |
| W1 | `contains_fallacy` | Does this argument contain a logical fallacy? | Yes |
| W2 | `free_of_fallacies` | Is this argument free of logical fallacies? | No |

- **Tuned template:** no examples. Both wordings use the same frame and end with "Answer with one word: Yes or No."
- **Base template:** four labelled demo arguments, then the item, ending in "Answer:".
  - The demos are two off-topic pairs (a bakery's opening hours and a choir's old van), each with one fallacious and one valid version.
  - The fallacies are appeal to tradition and the sunk cost fallacy. Both are outside the codebook's six types and its alternates.
  - Answers run Yes, No, No, Yes in both wordings, so a lean towards "Yes" or towards the last answer cancels across wordings.

## Checks

| Check | Result |
| --- | --- |
| `python3 check_prompt_pack.py frozen_prompts.json` | version 1.0, problems: none |
| First blind check, R1 (2026-11-29) | Bakery pair 2/2. The first choir pair (appeal to ignorance; a schedule-based valid twin) failed 0/2 and was replaced. |
| Second blind check (2026-11-29) | Replacement choir van pair (sunk cost; repair-cost valid twin) 2/2. Pass. |

## Baseline checks (to add after the presentation baseline)

| Check | Target | Result |
| --- | --- | --- |
| Tuned replies parsed as Yes or No | ≥ 95% | `<x>` |
| Base probability on " Yes" + " No" | ≥ 0.5 | `<x>` |
| Overall flag rate | not near 0% or 100% | `<x>` |
| W1 vs W2 flag rate | close | `<x>` vs `<x>` |

**Status:** approved 2026-11-29 and used for the presentation baseline. It will be frozen for the main study once the baseline checks pass. Any change, even whitespace, means a new version (1.1), a new hash and a rerun; see `DECISIONS.md`.

To verify the file: `python3 check_prompt_pack.py frozen_prompts.json`, then `shasum -a 256 frozen_prompts.json` (Mac) or `sha256sum frozen_prompts.json` (Linux, Kaggle) and compare with the hash above.
