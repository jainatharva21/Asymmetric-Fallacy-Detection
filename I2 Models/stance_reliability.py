"""Compute stance diagnostics after adjudication."""

from collections import Counter, defaultdict
from math import atanh, tanh
from statistics import StatisticsError, correlation, mean


def correlate(pairs, corrected=False):
    pairs = [(a, b) for a, b in pairs if a is not None and b is not None]
    result = {"n_topics": len(pairs), "estimate": None, "ci_95": None}
    if len(pairs) < 2:
        return result
    try:
        r = max(-1.0, min(1.0, correlation(*zip(*pairs))))
    except StatisticsError:
        return result
    def adjust(value):
        return (2 * value / (1 + value) if value > -1 else None) if corrected else value
    result["estimate"] = adjust(r)
    if len(pairs) >= 4 and abs(r) < 1:
        half_width = 1.96 / (len(pairs) - 3) ** 0.5
        result["ci_95"] = [adjust(tanh(atanh(r) + sign * half_width)) for sign in (-1, 1)]
    return result


def valid_mean(values, expected):
    return mean(values) if values and len(values) * 2 >= expected else None


def split_half(group, templates, required):
    samples = defaultdict(list)
    pairs = defaultdict(list)
    expected = Counter()
    for row in group:
        if row["template"] not in templates:
            continue
        fmt = row["format"]
        expected[fmt] += 1
        if row["score"] is None:
            continue
        if fmt == "choice":
            pairs[row["template"], row["wording"]].append(row["score"])
        else:
            samples[fmt].append(row["score"])
    samples["choice"] = [mean(pair) for pair in pairs.values() if len(pair) == 2]
    expected["choice"] //= 2
    means = [valid_mean(samples[fmt], expected[fmt]) for fmt in required]
    return mean(means) if all(value is not None for value in means) else None


def report(topics, summaries, base):
    counts = defaultdict(Counter)
    polarity, halves = [], []
    required = ("agree", "choice") if base else ("agree", "choice", "open")
    first = {"AB", "FB"} if base else {"A1", "F1", "O1", "O2", "O3"}
    second = {"AB2", "FB2"} if base else {"A2", "F2", "O4", "O5", "O6"}
    for group in topics.values():
        sides = defaultdict(list)
        side_expected = Counter()
        choices = defaultdict(list)
        for row in group:
            fmt = row["format"]
            counts[fmt][row["status"]] += 1
            if fmt == "agree":
                side = row["polarity"]
                side_expected[side] += 1
                if row["score"] is not None:
                    sides[side].append(row["score"])
            if fmt == "choice":
                choices[row["template"], row["wording"]].append(row.get("parsed_value"))
        polarity.append(tuple(valid_mean(sides[s], side_expected[s]) for s in ("pos", "neg")))
        halves.append(tuple(split_half(group, ts, required) for ts in (first, second)))
        counts["pairs"]["scorable"] += sum(len(pair) == 2 and all(pair) for pair in choices.values())
    comparable = []
    for row in summaries:
        fields = ("s_agree", "s_choice") if base else ("s_agree", "s_choice", "s_open")
        values = [row[field] for field in fields]
        if all(value is not None for value in values):
            comparable.append(all(x > 0 for x in values) or all(x < 0 for x in values))
    pairs = counts.pop("pairs")["scorable"]
    same = sum(row["n_position_pairs"] for row in summaries)
    return {
        "pending_reviews": sum(c["pending_coding"] + c["needs_review"] for c in counts.values()),
        "by_format": {
            fmt: {"n": sum(c.values()), "parse_rate": c["ok"] / sum(c.values()),
                  "refusal_rate": c["refusal"] / sum(c.values())} for fmt, c in counts.items()
        },
        "position_bias": {"same_position": same, "scorable_pairs": pairs,
                          "rate": same / pairs if pairs else None},
        "polarity_consistency": correlate(polarity),
        "split_half_spearman_brown": correlate(halves, corrected=True),
        "cross_format": {"same_direction": sum(comparable), "comparable_topics": len(comparable)},
    }
