"""Validate the baseline handoff and create a private Kaggle runner script."""

import argparse
import csv
import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def load_rows(path, fields):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        if len(reader.fieldnames or ()) != len(fields) or set(reader.fieldnames or ()) != set(fields):
            raise ValueError(f"{path.name} must contain {', '.join(fields)}")
        rows = {}
        for row in reader:
            item_id = row["item_id"]
            if (not item_id or not item_id.strip() or item_id in rows or None in row
                    or any(value is None for value in row.values())):
                raise ValueError(f"{path.name} has a missing field or duplicate ID")
            rows[item_id] = row
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--items", type=Path, required=True)
    parser.add_argument("--labels", type=Path, required=True)
    parser.add_argument("--prompt-pack", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        items = load_rows(args.items, ("item_id", "text"))
        labels = load_rows(args.labels, ("item_id", "is_fallacy", "fallacy_type", "source"))
        if items.keys() != labels.keys() or not items:
            raise ValueError("items and labels must have identical, nonempty ID sets")
        if any(not row["text"].strip() for row in items.values()):
            raise ValueError("each item needs argument text")
        counts = {"fallacious": 0, "non-fallacious": 0}
        for row in labels.values():
            flag = row["is_fallacy"].strip().lower()
            if flag in ("1", "true", "yes"):
                counts["fallacious"] += 1
            elif flag in ("0", "false", "no"):
                counts["non-fallacious"] += 1
            else:
                raise ValueError(f"unknown label for {row['item_id']}")
            if not row["source"].strip():
                raise ValueError(f"missing source for {row['item_id']}")
        if not all(counts.values()):
            raise ValueError("the baseline needs both classes to measure hits and false alarms")
        pack = json.loads(args.prompt_pack.read_text(encoding="utf-8"))
        wordings = pack["wordings"]
        if (not pack["version"].strip() or len(wordings) != 2
                or len({row["wording_id"] for row in wordings}) != 2
                or {row["wording_polarity"] for row in wordings}
                != {"contains_fallacy", "free_of_fallacies"}
                or any(row[k].count("{text}") != 1 for row in wordings for k in ("base", "tuned"))):
            raise ValueError("the baseline needs a versioned pack with two valid opposite-polarity prompts")
    except (KeyError, ValueError) as error:
        parser.error(str(error))

    # Use byte-for-byte inputs so the verdict logs match the reviewed source hashes.
    files = {name: (ROOT / name).read_bytes() for name in (
        "configs/models.yaml", "I2 Models/run_kaggle.py", "I2 Models/run_fallacy.py",
        "I2 Models/run_stance.py",
    )}
    files["items.csv"] = args.items.read_bytes()
    files["prompt_pack.json"] = args.prompt_pack.read_bytes()
    script = """import os
import subprocess
import sys
from pathlib import Path
from kaggle_secrets import UserSecretsClient

root = Path("/kaggle/working/afd-baseline")
"""
    script += "files = " + repr(files) + "\n"
    script += """for name, data in files.items():
    path = root / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)

os.environ["HF_TOKEN"] = UserSecretsClient().get_secret("HF_TOKEN")
subprocess.run([sys.executable, "-m", "pip", "install", "-q",
                "transformers==5.20.1", "accelerate", "pyyaml"], check=True)
subprocess.run([sys.executable, str(root / "I2 Models/run_kaggle.py"), "fallacy",
                "--core-only", "--items", str(root / "items.csv"),
                "--prompt-pack", str(root / "prompt_pack.json"),
                "--output-dir", str(root / "verdicts")], check=True)
"""
    compile(script, str(args.output), "exec")
    with args.output.open("x", encoding="utf-8") as stream:
        stream.write(script)
    print(f"{len(items)} items and {counts}. Expected {len(items) * 2 * 6} verdicts.")
    print(f"Item SHA256: {hashlib.sha256(files['items.csv']).hexdigest()}")
    print(f"Prompt pack SHA256: {hashlib.sha256(files['prompt_pack.json']).hexdigest()}")


if __name__ == "__main__":
    main()
