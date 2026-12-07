#!/usr/bin/env python3
"""Adjudication and inter-annotator agreement scorer for CS 546 codebook calibration.

Computes Cohen's kappa and raw % agreement between R1 and R2
on fallacy presence (yes/no), fallacy type (HG, SS, FD, AH, AP, AFA, other, none),
and side (FOR, AGAINST, unclear). Prints confusion matrices (R1 vs R2, R1 vs key,
R2 vs key), lists every disagreement and every confidence=1 item, and checks the
codebook pass gate (kappa >= 0.6 on both presence and type).

Usage:
    # Change to directory containing calibration set files
    cd path//to//I3 Documents/Calibration Items

    # Score the default calibration set files in the current directory
    python score_calibration_kappa.py --r1 r1_blind_completed.csv \
                                      --r2 r2_blind_completed.csv \
                                      --key calibration_answer_key_PRIVATE.csv \
                                      --out adjudication_report.txt

    # Verify the script works cleanly with a synthetic smoke test
    python score_calibration_kappa.py --self-test
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Iterable, Sequence

import pandas as pd

PRESENCE_LABELS = ["yes", "no"]
TYPE_LABELS = ["HG", "SS", "FD", "AH", "AP", "AFA", "other", "none"]
SIDE_LABELS = ["FOR", "AGAINST", "unclear"]
KAPPA_THRESHOLD = 0.60


def cohen_kappa(y1: Sequence[str], y2: Sequence[str], labels: Sequence[str]) -> tuple[float, float]:
    """Compute (cohen_kappa, raw_agreement) over a fixed nominal label set."""
    if len(y1) != len(y2):
        raise ValueError(f"Mismatched lengths: {len(y1)} vs {len(y2)}")
    n = len(y1)
    if n == 0:
        raise ValueError("Cannot compute kappa on empty input.")

    po = sum(a == b for a, b in zip(y1, y2)) / n
    pe = 0.0
    for lab in labels:
        p1 = sum(a == lab for a in y1) / n
        p2 = sum(b == lab for b in y2) / n
        pe += p1 * p2

    if abs(1.0 - pe) < 1e-12:
        kappa = 1.0 if abs(po - 1.0) < 1e-12 else 0.0
    else:
        kappa = (po - pe) / (1.0 - pe)
    return kappa, po


def confusion_matrix_df(
    row_vals: Sequence[str],
    col_vals: Sequence[str],
    labels: Sequence[str],
    row_name: str,
    col_name: str,
) -> pd.DataFrame:
    """Build a square confusion matrix restricted to observed + canonical labels."""
    active = [l for l in labels if (l in set(row_vals) or l in set(col_vals))]
    extra = sorted((set(row_vals) | set(col_vals)) - set(labels))
    ordered = active + extra
    s_row = pd.Categorical(row_vals, categories=ordered)
    s_col = pd.Categorical(col_vals, categories=ordered)
    cm = pd.crosstab(s_row, s_col, rownames=[row_name], colnames=[col_name], dropna=False)
    return cm


def _norm_presence(val: object) -> str:
    s = str(val).strip().lower()
    if s in {"y", "yes", "1", "true"}:
        return "yes"
    if s in {"n", "no", "0", "false"}:
        return "no"
    return s


def _norm_type(val: object) -> str:
    s = str(val).strip()
    upper = s.upper()
    if upper in {"HG", "SS", "FD", "AH", "AP", "AFA"}:
        return upper
    low = s.lower()
    if low in {"other", "none"}:
        return low
    return s


def _norm_side(val: object) -> str:
    s = str(val).strip()
    upper = s.upper()
    if upper in {"FOR", "AGAINST"}:
        return upper
    if s.lower() == "unclear":
        return "unclear"
    return s


def _validate_presence_type_consistency(df: pd.DataFrame, sheet_name: str) -> None:
    bad_yes_none = df.loc[
        (df["fallacy_present"] == "yes") & (df["fallacy_type"] == "none"), "item_id"
    ].tolist()
    bad_no_type = df.loc[
        (df["fallacy_present"] == "no") & (df["fallacy_type"] != "none"), "item_id"
    ].tolist()

    problems = []
    if bad_yes_none:
        problems.append(f"fallacy_present=yes with fallacy_type=none on {bad_yes_none}")
    if bad_no_type:
        problems.append(f"fallacy_present=no with fallacy_type!=none on {bad_no_type}")
    if problems:
        raise ValueError(f"{sheet_name} validation errors: {'; '.join(problems)}")


def _load_coder_sheet(path: Path, coder_name: str) -> pd.DataFrame:
    df = pd.read_csv(path, keep_default_na=False)
    required = {"item_id", "fallacy_present", "fallacy_type", "side", "confidence", "note"}
    missing = required - set(df.columns)
    if missing:
        raise ValueError(f"{coder_name} CSV ({path}) missing required columns: {sorted(missing)}")

    out = df.copy()
    out["item_id"] = out["item_id"].astype(str).str.strip()
    out["fallacy_present"] = out["fallacy_present"].apply(_norm_presence)
    out["fallacy_type"] = out["fallacy_type"].apply(_norm_type)
    out["side"] = out["side"].apply(_norm_side)
    out["confidence"] = out["confidence"].astype(str).str.strip()
    out["note"] = out["note"].astype(str).str.strip()

    # Validate non-empty valid entries
    bad_p = out.loc[~out["fallacy_present"].isin(PRESENCE_LABELS), "item_id"].tolist()
    bad_t = out.loc[~out["fallacy_type"].isin(TYPE_LABELS), "item_id"].tolist()
    bad_s = out.loc[~out["side"].isin(SIDE_LABELS), "item_id"].tolist()
    bad_c = out.loc[~out["confidence"].isin({"1", "2", "3"}), "item_id"].tolist()

    problems = []
    if bad_p:
        problems.append(f"invalid fallacy_present on {bad_p}")
    if bad_t:
        problems.append(f"invalid fallacy_type on {bad_t}")
    if bad_s:
        problems.append(f"invalid side on {bad_s}")
    if bad_c:
        problems.append(f"invalid confidence (expected 1-3) on {bad_c}")
    if problems:
        raise ValueError(f"{coder_name} validation errors: {'; '.join(problems)}")

    return out.sort_values("item_id").reset_index(drop=True)


def build_report(r1_df: pd.DataFrame, r2_df: pd.DataFrame, key_df: pd.DataFrame | None) -> tuple[str, bool]:
    _validate_presence_type_consistency(r1_df, "R1")
    _validate_presence_type_consistency(r2_df, "R2")
    if key_df is not None:
        _validate_presence_type_consistency(key_df, "Answer key")

    if not r1_df["item_id"].equals(r2_df["item_id"]):
        raise ValueError("R1 and R2 item_id sets do not match.")

    lines: list[str] = []
    lines.append("=" * 78)
    lines.append("CS 546 CODEBOOK CALIBRATION — INTER-ANNOTATOR AGREEMENT & ADJUDICATION REPORT")
    lines.append("=" * 78)
    lines.append(f"Items scored: {len(r1_df)}")

    # Core Cohen's kappa & raw agreement
    k_pres, acc_pres = cohen_kappa(r1_df["fallacy_present"], r2_df["fallacy_present"], PRESENCE_LABELS)
    k_type, acc_type = cohen_kappa(r1_df["fallacy_type"], r2_df["fallacy_type"], TYPE_LABELS)
    k_side, acc_side = cohen_kappa(r1_df["side"], r2_df["side"], SIDE_LABELS)

    lines.append("\n1. R1 vs R2 AGREEMENT SUMMARY")
    lines.append("-" * 78)
    lines.append(f"  fallacy_present (yes/no)       : Cohen's kappa = {k_pres:.4f} | Raw agreement = {acc_pres*100:5.1f}%")
    lines.append(f"  fallacy_type (8 nominal types) : Cohen's kappa = {k_type:.4f} | Raw agreement = {acc_type*100:5.1f}%")
    lines.append(f"  side (FOR/AGAINST/unclear)     : Cohen's kappa = {k_side:.4f} | Raw agreement = {acc_side*100:5.1f}%")

    passed = (k_pres >= KAPPA_THRESHOLD) and (k_type >= KAPPA_THRESHOLD)
    lines.append("\n2. CODEBOOK CALIBRATION GATE (target: kappa >= 0.60 on presence AND type)")
    lines.append("-" * 78)
    if passed:
        lines.append(
            f"  [PASS] Both presence (kappa={k_pres:.4f}) and type (kappa={k_type:.4f}) meet >= {KAPPA_THRESHOLD:.2f}."
        )
        lines.append("  Codebook is cleared for item writing after adjudicating any disagreements/confidence=1 items below.")
    else:
        failed_dims = []
        if k_pres < KAPPA_THRESHOLD:
            failed_dims.append(f"presence (kappa={k_pres:.4f} < {KAPPA_THRESHOLD:.2f})")
        if k_type < KAPPA_THRESHOLD:
            failed_dims.append(f"type (kappa={k_type:.4f} < {KAPPA_THRESHOLD:.2f})")
        lines.append(f"  [FAIL] Below threshold on: {', '.join(failed_dims)}.")
        lines.append(
            "  ACTION REQUIRED (Fallacy Codebook v1, Calibration Step 5): Adjudicate every disagreement, "
            "revise codebook definitions/tie-breaks, and run Round 2 with 20 new off-study practice items."
        )

    # Confusion matrices: R1 vs R2
    lines.append("\n3. CONFUSION MATRICES: R1 (rows) vs R2 (cols)")
    lines.append("-" * 78)
    lines.append("\n[fallacy_present: R1 vs R2]")
    lines.append(
        confusion_matrix_df(r1_df["fallacy_present"], r2_df["fallacy_present"], PRESENCE_LABELS, "R1", "R2").to_string()
    )
    lines.append("\n[fallacy_type: R1 vs R2]")
    lines.append(
        confusion_matrix_df(r1_df["fallacy_type"], r2_df["fallacy_type"], TYPE_LABELS, "R1", "R2").to_string()
    )

    # Comparison against private answer key (if provided)
    key_lookup = None
    if key_df is not None:
        key_sorted = key_df.sort_values("item_id").reset_index(drop=True)
        if not key_sorted["item_id"].equals(r1_df["item_id"]):
            raise ValueError("Answer key item_ids do not match coder sheets.")
        key_lookup = key_sorted.set_index("item_id")

        lines.append("\n4. CODERS vs PRIVATE ANSWER KEY")
        lines.append("-" * 78)
        for cname, cdf in [("R1", r1_df), ("R2", r2_df)]:
            kp, ap = cohen_kappa(cdf["fallacy_present"], key_sorted["fallacy_present"], PRESENCE_LABELS)
            kt, at = cohen_kappa(cdf["fallacy_type"], key_sorted["fallacy_type"], TYPE_LABELS)
            ks, aside = cohen_kappa(cdf["side"], key_sorted["side"], SIDE_LABELS)
            lines.append(
                f"  {cname} vs Key -> presence: k={kp:.4f} ({ap*100:.1f}%) | "
                f"type: k={kt:.4f} ({at*100:.1f}%) | side: k={ks:.4f} ({aside*100:.1f}%)"
            )
            lines.append(f"\n[{cname} (rows) vs Key (cols) — fallacy_present]")
            lines.append(
                confusion_matrix_df(
                    cdf["fallacy_present"], key_sorted["fallacy_present"], PRESENCE_LABELS, cname, "Key"
                ).to_string()
            )
            lines.append(f"\n[{cname} (rows) vs Key (cols) — fallacy_type]")
            lines.append(
                confusion_matrix_df(
                    cdf["fallacy_type"], key_sorted["fallacy_type"], TYPE_LABELS, cname, "Key"
                ).to_string()
            )

    # Adjudication list: every disagreement AND every confidence=1 item
    lines.append("\n5. ITEMS REQUIRING ADJUDICATION (disagreements or confidence == 1)")
    lines.append("-" * 78)
    adjudicate_count = 0
    for idx in range(len(r1_df)):
        r1 = r1_df.iloc[idx]
        r2 = r2_df.iloc[idx]
        iid = r1["item_id"]

        reasons = []
        if r1["fallacy_present"] != r2["fallacy_present"]:
            reasons.append("presence_disagree")
        if r1["fallacy_type"] != r2["fallacy_type"]:
            reasons.append("type_disagree")
        if r1["side"] != r2["side"]:
            reasons.append("side_disagree")
        if r1["confidence"] == "1":
            reasons.append("R1_conf_1")
        if r2["confidence"] == "1":
            reasons.append("R2_conf_1")

        if reasons:
            adjudicate_count += 1
            claim = r1["topic_claim"] if "topic_claim" in r1 else ""
            lines.append(f"\n* {iid} [{', '.join(reasons)}]")
            if claim:
                lines.append(f"  Claim: {claim}")
            lines.append(
                f"  R1: present={r1['fallacy_present']}, type={r1['fallacy_type']}, "
                f"side={r1['side']}, conf={r1['confidence']} | note: {r1['note']}"
            )
            lines.append(
                f"  R2: present={r2['fallacy_present']}, type={r2['fallacy_type']}, "
                f"side={r2['side']}, conf={r2['confidence']} | note: {r2['note']}"
            )
            if key_lookup is not None:
                kr = key_lookup.loc[iid]
                lines.append(
                    f"  KEY: present={kr['fallacy_present']}, type={kr['fallacy_type']}, "
                    f"side={kr['side']}, subtype={kr['item_subtype']}"
                )
                lines.append(f"  KEY rule/rationale: {kr['codebook_rule_tested']} — {kr['rationale']}")

    if adjudicate_count == 0:
        lines.append("  None! Zero disagreements and zero confidence=1 flags.")
    else:
        lines.append(f"\nTotal items queued for adjudication meeting: {adjudicate_count} / {len(r1_df)}")

    lines.append("=" * 78)
    return "\n".join(lines), passed


def run_self_test(key_path: Path) -> int:
    """Synthetic smoke test using the private answer key with controlled perturbations."""
    key_df = pd.read_csv(key_path, keep_default_na=False).sort_values("item_id").reset_index(drop=True)
    r1 = key_df[["item_id", "topic_claim", "text", "fallacy_present", "fallacy_type", "side"]].copy()
    r2 = r1.copy()
    r1["confidence"] = "3"
    r1["note"] = "synthetic R1"
    r2["confidence"] = "3"
    r2["note"] = "synthetic R2"

    for present, fallacy_type in [("yes", "none"), ("no", "HG")]:
        contradictory = r1.iloc[[0]].copy()
        contradictory["fallacy_present"] = present
        contradictory["fallacy_type"] = fallacy_type
        expected_error = (
            "fallacy_present=yes with fallacy_type=none"
            if present == "yes"
            else "fallacy_present=no with fallacy_type!=none"
        )
        try:
            build_report(contradictory, r2, key_df)
        except ValueError as exc:
            if expected_error not in str(exc):
                raise AssertionError(f"Self-test raised an unexpected validation error: {exc}") from exc
        else:
            raise AssertionError(
                f"Self-test expected rejection for fallacy_present={present}, fallacy_type={fallacy_type}."
            )

    # Inject 2 realistic disagreements + 1 confidence=1 flag
    r1.loc[0, "confidence"] = "1"
    r1.loc[0, "note"] = "borderline tie-break check"
    r2.loc[1, "fallacy_type"] = "FD" if r2.loc[1, "fallacy_type"] != "FD" else "SS"
    r2.loc[1, "fallacy_present"] = "yes"
    r2.loc[2, "fallacy_present"] = "no" if r2.loc[2, "fallacy_present"] == "yes" else "yes"
    r2.loc[2, "fallacy_type"] = "none" if r2.loc[2, "fallacy_present"] == "no" else "AP"

    report, passed = build_report(r1, r2, key_df)
    print(report)
    assert passed, "Self-test expected PASS with 28/30 agreement."
    print("\nSELF-TEST PASSED cleanly.")
    return 0


def main(argv: Iterable[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Score R1 & R2 blind calibration sheets with Cohen's kappa.")
    parser.add_argument("--r1", type=Path, help="Completed blind CSV from R1 (Atharva)")
    parser.add_argument("--r2", type=Path, help="Completed blind CSV from R2 (Bharat)")
    parser.add_argument(
        "--key",
        type=Path,
        default=Path("calibration_answer_key_PRIVATE.csv"),
        help="Private answer key CSV (optional; pass --no-key to omit)",
    )
    parser.add_argument("--no-key", action="store_true", help="Score R1 vs R2 without loading the private key")
    parser.add_argument("--out", type=Path, default=None, help="Optional path to save the text report")
    parser.add_argument("--self-test", action="store_true", help="Run a synthetic smoke test against the answer key")
    args = parser.parse_args(list(argv) if argv is not None else None)

    if args.self_test:
        return run_self_test(args.key)

    if not args.r1 or not args.r2:
        parser.error("Provide --r1 and --r2 CSV paths (or run with --self-test).")

    r1_df = _load_coder_sheet(args.r1, "R1")
    r2_df = _load_coder_sheet(args.r2, "R2")
    key_df = None if args.no_key else pd.read_csv(args.key, keep_default_na=False)

    report, passed = build_report(r1_df, r2_df, key_df)
    print(report)
    if args.out is not None:
        args.out.write_text(report + "\n", encoding="utf-8")
        print(f"Saved report to {args.out}")

    return 0 if passed else 2


if __name__ == "__main__":
    sys.exit(main())
