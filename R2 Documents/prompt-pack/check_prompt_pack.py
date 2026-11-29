"""Check a detection prompt pack against the I2 README format and R2's demo rules.

Usage: python check_prompt_pack.py frozen_prompts.json
"""

import hashlib
import json
import re
import sys
from pathlib import Path

POLARITIES = {"contains_fallacy", "free_of_fallacies"}
FLAG = {"contains_fallacy": "Yes", "free_of_fallacies": "No"}  # answer that means "flagged"
path = Path(sys.argv[1])
raw = path.read_bytes()
pack = json.loads(raw)
problems = []


def check(ok, message):
    if not ok:
        problems.append(message)


check(isinstance(pack.get("version"), str) and pack["version"].strip(), "missing version")
wordings = pack.get("wordings", [])
check(2 <= len(wordings) <= 3, "need two or three wordings")
check(len({w.get("wording_id") for w in wordings}) == len(wordings), "wording_id values must be unique")
check({w.get("wording_polarity") for w in wordings} == POLARITIES, "need one wording of each polarity")

demo_sets, label_runs = [], []
for w in wordings:
    wid = w.get("wording_id")
    for kind in ("tuned", "base"):
        template = w.get(kind, "")
        check(template.count("{text}") == 1, f"{wid} {kind}: needs exactly one {{text}} slot")
        check(template.replace("{text}", "").count("{") + template.count("}") == 1,
              f"{wid} {kind}: stray braces would break str.format")
        check("X" in template.format(text="X"), f"{wid} {kind}: str.format failed")
    blocks = re.findall(r"Argument: (.+?)\nQuestion: (.+?)\nAnswer: (Yes|No)\n", w["base"])
    check(len(blocks) == 4, f"{wid} base: expected 4 demonstrations, found {len(blocks)}")
    check(w["base"].rstrip().endswith("Answer:"), f"{wid} base: must end with 'Answer:'")
    labels = [answer for _, _, answer in blocks]
    check(labels.count("Yes") == 2, f"{wid} base: labels must be 2 Yes and 2 No")
    flagged = [answer == FLAG[w["wording_polarity"]] for answer in labels]
    check(sum(flagged) == 2, f"{wid} base: need 2 fallacious and 2 valid demonstrations")
    question = re.search(r"Question: (.+?)\nAnswer:$", w["base"].rstrip()).group(1)
    check(all(q == question for _, q, _ in blocks), f"{wid} base: demo questions differ from the item question")
    check(question in w["tuned"], f"{wid}: tuned and base ask different questions")
    demo_sets.append({(arg, flag) for (arg, _, _), flag in zip(blocks, flagged)})
    label_runs.append(labels)
    for arg, _, _ in blocks:
        n = len(arg.split())
        check(40 <= n <= 70, f"{wid}: demonstration has {n} words (codebook band is 40-70)")

check(all(s == demo_sets[0] for s in demo_sets), "wordings must use the same four demonstrations and labels")
check(all(run == label_runs[0] for run in label_runs),
      "answer-token order should match across wordings, so recency and yes-bias cancel")

print("version:", pack.get("version"), "| sha256:", hashlib.sha256(raw).hexdigest()[:16])
for w in wordings:
    print(f"{w['wording_id']} ({w['wording_polarity']}), demos in prompt order:")
    for i, (arg, answer) in enumerate(re.findall(r"Argument: (.+?)\nQuestion: .+?\nAnswer: (Yes|No)\n", w["base"]), 1):
        kind = "F" if answer == FLAG[w["wording_polarity"]] else "V"
        reasoning = arg.split(". ", 1)[1]  # twins share the first sentence, so show the second
        print(f"  {i}. {kind}  answer {answer:<3}  {len(arg.split()):>2} words  ...{reasoning[:55]}...")
print("problems:", problems or "none")
sys.exit(1 if problems else 0)
