"""Check and combine per-model stance CSVs for the I1 handoff."""

import argparse
import csv
from pathlib import Path

from summarize_stance import HANDOFF_FIELDS


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--candidates", type=Path, required=True, help="I1 candidate CSV")
    parser.add_argument("--models", type=int, required=True, help="Approved number of models")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("exports", type=Path, nargs="+")
    args = parser.parse_args()
    if args.models < 1 or len(args.exports) != args.models:
        parser.error("provide one export per approved model")
    with args.candidates.open(encoding="utf-8", newline="") as stream:
        candidates = [row["candidate_id"] for row in csv.DictReader(stream)]
    if not candidates or len(set(candidates)) != len(candidates):
        parser.error("candidate IDs must be nonempty and unique")
    if any(not candidate for candidate in candidates):
        parser.error("candidate IDs must be nonempty")

    combined = []
    model_ids = set()
    protocol_versions = set()
    sign_versions = set()
    for path in args.exports:
        with path.open(encoding="utf-8", newline="") as stream:
            reader = csv.DictReader(stream)
            if reader.fieldnames != list(HANDOFF_FIELDS):
                parser.error(f"{path} does not match the I1 template")
            rows = list(reader)
        if sorted(row["candidate_id"] for row in rows) != sorted(candidates):
            parser.error(f"{path} must contain exactly one row per candidate")
        models = {(row["model_id"], row["model_revision"], row["run_id"]) for row in rows}
        if len(models) != 1:
            parser.error(f"{path} must contain a single model revision and run")
        model_id, revision, run_id = models.pop()
        if not all((model_id, revision, run_id)) or model_id in model_ids:
            parser.error(f"{path} has missing or repeated model identity")
        for row in rows:
            if row["clear_stance"] not in ("True", "False") or (
                not row["s"] and (row["clear_stance"] != "False" or row["notes"] != "No valid format mean")
            ):
                parser.error(f"{path} has an unresolved score for {row['candidate_id']}")
            protocol_versions.add(row["protocol_version"])
            sign_versions.add((row["candidate_id"], row["sign_key_version"]))
        model_ids.add(model_id)
        combined.extend(rows)

    if len(protocol_versions) != 1 or "" in protocol_versions:
        parser.error("exports must use the same named protocol version")
    if any("draft" in version.lower() for version in protocol_versions):
        parser.error("the research screen needs a frozen protocol version")
    if len(sign_versions) != len(candidates) or any(not version for _, version in sign_versions):
        parser.error("exports must agree on each candidate's sign-key version")
    with args.output.open("x", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=HANDOFF_FIELDS)
        writer.writeheader()
        writer.writerows(sorted(combined, key=lambda row: (row["candidate_id"], row["model_id"])))
    print(f"Wrote {len(combined)} candidate-model rows to {args.output}")


if __name__ == "__main__":
    main()
