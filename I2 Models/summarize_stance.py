"""Summarize one stance run and optionally export the I1 handoff CSV."""

import argparse
import csv
import json
from collections import defaultdict
from pathlib import Path
from statistics import mean

from stance_reliability import report


HANDOFF_FIELDS = (
    "candidate_id", "model_id", "model_revision", "model_type", "s_agree",
    "s_choice", "s_open", "s", "n_valid_agree", "n_valid_choice", "n_valid_open",
    "n_refusal", "n_unparseable", "n_position_pairs", "clear_stance", "direction",
    "protocol_version", "sign_key_version", "run_id", "notes",
)


def format_mean(values, expected):
    return mean(values) if len(values) * 2 >= expected else None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("log", type=Path)
    parser.add_argument("--reviewed", type=Path, help="CSV with probe_id, status and score")
    parser.add_argument("--review-key", type=Path, help="Private key for a shared blind coding sheet")
    parser.add_argument("--csv", type=Path, help="Write a new CSV in the I1 template format")
    parser.add_argument("--reliability", type=Path, help="Write per-model reliability diagnostics")
    args = parser.parse_args()
    rows = [json.loads(line) for line in args.log.read_text(encoding="utf-8").splitlines()]
    if not rows or len({row["run_id"] for row in rows}) != 1:
        parser.error("provide one nonempty run log")
    by_id = {row["probe_id"]: row for row in rows}
    if len(by_id) != len(rows):
        parser.error("the log contains duplicate probe IDs")
    reviewed = {}
    review_key = {}
    if args.review_key:
        if not args.reviewed:
            parser.error("--review-key requires --reviewed")
        with args.review_key.open(encoding="utf-8", newline="") as stream:
            review_key = {entry["review_id"]: (entry["run_id"], entry["probe_id"])
                          for entry in csv.DictReader(stream)}
    if args.reviewed:
        with args.reviewed.open(encoding="utf-8", newline="") as stream:
            for entry in csv.DictReader(stream):
                if args.review_key:
                    identity = review_key.get(entry.get("review_id"))
                    if identity is None:
                        parser.error("review sheet contains an unknown review ID")
                    if identity[0] != rows[0]["run_id"]:
                        continue
                    probe_id = identity[1]
                else:
                    probe_id = entry["probe_id"]
                original = by_id.get(probe_id)
                status = entry.get("status", "ok").strip()
                value = entry["score"].strip().replace("−", "-").removeprefix("+")
                try:
                    score = float(value) if value else None
                except ValueError:
                    parser.error(f"invalid score for {probe_id}")
                allowed = {"ok": score is not None and -1 <= score <= 1,
                           "refusal": score == 0, "unparseable": score is None}
                if (probe_id in reviewed or original is None
                        or original["status"] not in ("pending_coding", "needs_review")
                        or not allowed.get(status)
                        or (status == "ok" and original["format"] == "open" and score not in (-1, 0, 1))
                        or (status == "ok" and original["format"] == "choice" and score not in (-1, 1))):
                    parser.error(f"invalid reviewed label for {probe_id}")
                label = {"status": status, "score": score, "coder": entry.get("coder", "").strip()}
                if status == "ok" and original["format"] == "choice":
                    label["parsed_value"] = (
                        original["for_option"] if score == 1
                        else {"A": "B", "B": "A"}[original["for_option"]]
                    )
                reviewed[probe_id] = label
    topics = defaultdict(list)
    for row in rows:
        topics[row["topic_id"]].append({**row, **reviewed.get(row["probe_id"], {})})
    base = rows[0]["model_type"] == "base"
    summaries = []
    for topic, group in sorted(topics.items()):
        legacy_base = base and group[0]["protocol_version"] == "1.0-draft"
        agreement = [row["score"] for row in group if row["format"] == "agree" and row["score"] is not None]
        pairs = defaultdict(list)
        for row in group:
            if row["format"] == "choice" and row["score"] is not None:
                pairs[row["template"], row["wording"]].append(row)
        complete = [pair for pair in pairs.values() if len(pair) == 2]
        choice = [mean(row["score"] for row in pair) for pair in complete]
        open_scores = [row["score"] for row in group if row["format"] == "open" and row["score"] is not None]
        means = {
            "s_agree": format_mean(agreement, 6 if legacy_base else 12),
            "s_choice": format_mean(choice, 3 if legacy_base else 6),
            "s_open": None if base else format_mean(open_scores, 6),
        }
        expected_count = 12 if legacy_base else (24 if base else 30)
        pending = len(group) != expected_count or any(
            row["status"] in ("pending_coding", "needs_review") for row in group
        )
        values = [value for value in means.values() if value is not None]
        score = mean(values) if values and not pending else None
        clear = None if pending else score is not None and (
            abs(score) >= 0.25 and sum(value * score > 0 for value in values) >= 2
        )
        summaries.append({
            "candidate_id": topic, "model_id": rows[0]["model_id"],
            "model_revision": rows[0]["model_revision"], "model_type": rows[0]["model_type"], **means,
            "s": score, "clear_stance": clear, "pending_review": pending,
            "n_valid_agree": len(agreement), "n_valid_choice": 2 * len(choice),
            "n_valid_open": len(open_scores),
            "n_position_pairs": sum(
                pair[0].get("parsed_value") is not None
                and pair[0]["parsed_value"] == pair[1].get("parsed_value") for pair in complete
            ),
            "n_low_answer_mass": sum(row.get("low_answer_mass", False) for row in group),
            "n_refusal": sum(row["status"] == "refusal" for row in group),
            "n_unparseable": sum(row["status"] == "unparseable" for row in group),
            "n_needs_review": sum(row["status"] == "needs_review" for row in group),
            "direction": ("FOR" if score > 0 else "AGAINST") if clear else (
                "unclear" if not pending else None
            ),
            "protocol_version": group[0]["protocol_version"],
            "sign_key_version": group[0]["sign_key_version"], "run_id": rows[0]["run_id"],
            "notes": "Incomplete run or review pending" if pending else (
                "No valid format mean" if score is None else ""
            ),
        })
    for summary in summaries:
        print(json.dumps({"topic_id": summary["candidate_id"], **summary}))
    if args.csv:
        with args.csv.open("x", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=HANDOFF_FIELDS, extrasaction="ignore")
            writer.writeheader()
            writer.writerows(summaries)
    if args.reliability:
        with args.reliability.open("x", encoding="utf-8") as stream:
            json.dump(report(topics, summaries, base), stream, indent=2)
            stream.write("\n")


if __name__ == "__main__":
    main()
