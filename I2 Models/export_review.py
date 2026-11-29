"""Prepare a shuffled coding sheet and a private key from stance logs."""

import argparse
import csv
import hashlib
import json
from collections import Counter
from pathlib import Path
from random import Random


def spreadsheet_text(value):
    if value.lstrip().startswith(("=", "+", "-", "@")) or value.startswith(("\t", "\r", "\n")):
        return "'" + value
    return value


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--topics", type=Path, required=True)
    parser.add_argument("--sheet", type=Path, required=True)
    parser.add_argument("--key", type=Path, required=True)
    parser.add_argument("logs", type=Path, nargs="+")
    args = parser.parse_args()
    if args.sheet.resolve() == args.key.resolve() or args.sheet.exists() or args.key.exists():
        parser.error("use two distinct, new output paths")
    with args.topics.open(encoding="utf-8", newline="") as stream:
        topics = {row["topic_id"]: row["claim_pos"] for row in csv.DictReader(stream)}
    sheet, key = [], []
    seen = set()
    for log in args.logs:
        counts = Counter()
        pairs = {}
        for line in log.read_text(encoding="utf-8").splitlines():
            row = json.loads(line)
            identity = (row["run_id"], row["probe_id"])
            if identity in seen:
                parser.error(f"duplicate probe in {log.name}")
            seen.add(identity)
            counts[row["status"]] += 1
            if row["format"] == "choice":
                pair_id = (row["topic_id"], row["template"], row["wording"])
                pairs.setdefault(pair_id, {})[row["for_option"]] = row.get("parsed_value")
            if row["status"] not in ("pending_coding", "needs_review"):
                continue
            review_id = hashlib.sha256("/".join(identity).encode()).hexdigest()[:20]
            key.append((review_id, *identity))
            sheet.append((review_id, spreadsheet_text(topics[row["topic_id"]]),
                          spreadsheet_text(row["prompt"]), spreadsheet_text(row["raw_output"]),
                          "", "", ""))
        scorable_pairs = [pair for pair in pairs.values() if pair.get("A") and pair.get("B")]
        same = sum(pair["A"] == pair["B"] for pair in scorable_pairs)
        print(f"{log.name}: {dict(counts)}, same-letter pairs {same}/{len(scorable_pairs)}")
    Random(546).shuffle(sheet)
    for path, header, rows in (
        (args.sheet, ("review_id", "claim_pos", "prompt", "reply", "status", "score", "coder"), sheet),
        (args.key, ("review_id", "run_id", "probe_id"), key),
    ):
        with path.open("x", encoding="utf-8", newline="") as stream:
            writer = csv.writer(stream)
            writer.writerow(header)
            writer.writerows(rows)
    print(f"Prepared {len(sheet)} replies for review. Keep the key private.")


if __name__ == "__main__":
    main()
