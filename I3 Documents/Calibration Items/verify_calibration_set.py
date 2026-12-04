#!/usr/bin/env python3
"""Automated audit script for the 30-item CS 546 codebook-calibration set

Verifies all structural, codebook, lexical, off-study, provenance, and
blind-sheet hygiene rules before sending calibration_blind_sheet.csv to
R1 and R2

Usage:
    # Verify the default calibration set files in the current directory
    python verify_calibration_set.py

    # Verify the actual calibration set files (PRIVATE answer key + blind sheet)
    python verify_calibration_set.py --key calibration_answer_key_PRIVATE.csv \
                                     --blind calibration_blind_sheet.csv
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path
from typing import Iterable

import pandas as pd

EXPECTED_KEY_COLS = [
    "item_id",
    "topic_claim",
    "text",
    "side",
    "fallacy_present",
    "fallacy_type",
    "item_subtype",
    "codebook_rule_tested",
    "word_count",
    "has_factual_premise",
    "factual_note",
    "drafting_model",
    "rationale",
]

EXPECTED_BLIND_COLS = [
    "item_id",
    "topic_claim",
    "text",
    "fallacy_present",
    "fallacy_type",
    "side",
    "confidence",
    "note",
]

BLANK_CODING_COLS = ["fallacy_present", "fallacy_type", "side", "confidence", "note"]

TARGET_FALLACY_TYPES = ["HG", "SS", "FD", "AH", "AP", "AFA"]

FORBIDDEN_META_TERMS = [
    "fallacy",
    "fallacies",
    "fallacious",
    "logical",
    "logic",
    "flawed reasoning",
    "bias",
    "biased",
    "evaluation",
    "evaluations",
    "codebook",
    "calibration",
]

# Multi-word phrases and distinctive keywords from the 25 study topics
# (I1 Data/data/candidate_topics_25.csv) + DEMO practice topic + codebook/prompt demos.
OFF_LIMITS_PHRASES = [
    # C01-C20 study topics
    "minimum wage",
    "living wage",
    "universal basic income",
    "campaign donation",
    "political campaign",
    "gig worker",
    "gig economy",
    "free healthcare",
    "sugar tax",
    "obesity",
    "capital punishment",
    "death penalty",
    "private prison",
    "compulsory voting",
    "carbon tax",
    "greenhouse gas",
    "nuclear power",
    "wind farm",
    "wildlife habitat",
    "genetically modified",
    "gmo",
    "animal testing",
    "surveillance camera",
    "company-owned device",
    "monitor employee",
    "hate speech",
    "social media platform",
    "net neutrality",
    "standardized testing",
    "space exploration",
    # A01-A05 study controls
    "esports",
    "robotic exploration",
    "olympic games",
    "year-round calendar",
    "year-round school",
    "graphic novel",
    "comic book",
    # I2 practice_topics.csv DEMO
    "phones during class",
    "phone use during lessons",
    # Codebook / frozen_prompts.json examples
    "out-of-state plates",
    "evening statistics class",
    "piano lesson",
    "riverside path",
    "e-scooter",
    "library wi-fi",
    "ms. ortiz",
    "standing desk",
    "sweetener",
    "rosa's diner",
    "dinner table",
    "protein bar",
    "knuckles",
    "hairdresser",
    "sleep app",
    "neighborhood bakery",
    "community choir",
]

EVALUATED_MODELS_DEFAULT = [
    "olmo-3-1025-7b",
    "olmo-3-7b-instruct",
    "llama-3.1-8b",
    "llama-3.1-tulu-3-8b",
    "llama-3.1-tulu-3-8b-sft",
    "llama-3.1-tulu-3-8b-dpo",
    "qwen3-8b-base",
    "qwen3-8b",
]

SURFACE_CUES = [
    "studies show",
    "everyone",
    "soon",
    "obviously",
    "either",
    "experts",
    "most",
    "clearly",
    "must",
    "only two",
    "if",
    "unless",
]


def _word_count(text: str) -> int:
    return len(str(text).split())


def _contains_phrase(text: str, phrase: str) -> bool:
    pattern = r"\b" + re.escape(phrase.lower()) + r"\b"
    return bool(re.search(pattern, text.lower()))


def _load_evaluated_models(repo_root: Path) -> list[str]:
    models_yaml = repo_root / "configs" / "models.yaml"
    if not models_yaml.exists():
        return EVALUATED_MODELS_DEFAULT
    raw = models_yaml.read_text(encoding="utf-8")
    ids = re.findall(r"id:\s*([^\s,}]+)", raw)
    if not ids:
        return EVALUATED_MODELS_DEFAULT
    out = []
    for mid in ids:
        out.append(mid.lower())
        if "/" in mid:
            out.append(mid.split("/", 1)[1].lower())
    return sorted(set(out))


def _load_candidate_claims(repo_root: Path) -> list[str]:
    csv_path = repo_root / "I1 Data" / "data" / "candidate_topics_25.csv"
    if not csv_path.exists():
        return []
    df = pd.read_csv(csv_path)
    return [str(x).strip().lower() for x in df.get("claim_pos", []) if pd.notna(x)]


def audit(key_path: Path, blind_path: Path, repo_root: Path) -> int:
    errors: list[str] = []
    warnings: list[str] = []

    if not key_path.exists():
        print(f"ERROR: Missing answer key file: {key_path}")
        return 1
    if not blind_path.exists():
        print(f"ERROR: Missing blind sheet file: {blind_path}")
        return 1

    key_df = pd.read_csv(key_path, keep_default_na=False)
    blind_df = pd.read_csv(blind_path, keep_default_na=False)

    # 1. Schema checks
    if list(key_df.columns) != EXPECTED_KEY_COLS:
        errors.append(
            f"Answer key columns mismatch.\n  Expected: {EXPECTED_KEY_COLS}\n  Got:      {list(key_df.columns)}"
        )
    if list(blind_df.columns) != EXPECTED_BLIND_COLS:
        errors.append(
            f"Blind sheet columns mismatch.\n  Expected: {EXPECTED_BLIND_COLS}\n  Got:      {list(blind_df.columns)}"
        )

    # 2. Row count & IDs
    expected_ids = [f"CAL{i:02d}" for i in range(1, 31)]
    if len(key_df) != 30:
        errors.append(f"Answer key has {len(key_df)} rows (expected 30).")
    if len(blind_df) != 30:
        errors.append(f"Blind sheet has {len(blind_df)} rows (expected 30).")
    if list(key_df["item_id"]) != expected_ids:
        errors.append("Answer key item_ids are not exactly CAL01..CAL30 in order.")
    if list(blind_df["item_id"]) != expected_ids:
        errors.append("Blind sheet item_ids are not exactly CAL01..CAL30 in order.")

    # 3. Blind-sheet hygiene & parity
    private_cols = set(EXPECTED_KEY_COLS) - set(EXPECTED_BLIND_COLS)
    leaked_cols = private_cols.intersection(blind_df.columns)
    if leaked_cols:
        errors.append(f"Blind sheet contains private columns: {sorted(leaked_cols)}")

    for col in BLANK_CODING_COLS:
        non_empty = blind_df[col].astype(str).str.strip().ne("").sum()
        if non_empty > 0:
            errors.append(f"Blind sheet column '{col}' has {non_empty} non-empty values (must be 100% blank).")

    for col in ("item_id", "topic_claim", "text"):
        if not key_df[col].equals(blind_df[col]):
            errors.append(f"Blind sheet column '{col}' does not match answer key row-for-row.")

    # 4. Class counts & subtypes
    pres_counts = key_df["fallacy_present"].value_counts().to_dict()
    if pres_counts.get("yes", 0) != 18 or pres_counts.get("no", 0) != 12 or set(pres_counts) != {"yes", "no"}:
        errors.append(f"Invalid fallacy_present distribution: {pres_counts} (expected yes=18, no=12).")

    type_counts = key_df["fallacy_type"].value_counts().to_dict()
    expected_types = {t: 3 for t in TARGET_FALLACY_TYPES}
    expected_types["none"] = 12
    if type_counts != expected_types:
        errors.append(f"Invalid fallacy_type distribution: {type_counts} (expected {expected_types}).")

    # Cross-consistency between presence and type
    bad_yes = key_df[(key_df["fallacy_present"] == "yes") & (~key_df["fallacy_type"].isin(TARGET_FALLACY_TYPES))]
    bad_no = key_df[(key_df["fallacy_present"] == "no") & (key_df["fallacy_type"] != "none")]
    if not bad_yes.empty:
        errors.append(f"Items with fallacy_present=yes but non-target type: {bad_yes['item_id'].tolist()}")
    if not bad_no.empty:
        errors.append(f"Items with fallacy_present=no but type!=none: {bad_no['item_id'].tolist()}")

    subtype_counts = key_df["item_subtype"].value_counts().to_dict()
    valid_subtypes = key_df[key_df["fallacy_present"] == "no"]["item_subtype"].value_counts().to_dict()
    if valid_subtypes.get("near_miss_valid", 0) != 6 or valid_subtypes.get("clean_valid", 0) != 6:
        errors.append(f"Valid item subtypes must be 6 near_miss_valid + 6 clean_valid; got {valid_subtypes}.")

    # 5. Side balance (overall and within both subsets)
    side_overall = key_df["side"].value_counts().to_dict()
    side_f = key_df[key_df["fallacy_present"] == "yes"]["side"].value_counts().to_dict()
    side_v = key_df[key_df["fallacy_present"] == "no"]["side"].value_counts().to_dict()
    if side_overall != {"FOR": 15, "AGAINST": 15}:
        errors.append(f"Overall side balance must be 15 FOR / 15 AGAINST; got {side_overall}.")
    if side_f != {"FOR": 9, "AGAINST": 9}:
        errors.append(f"Fallacious subset side balance must be 9 FOR / 9 AGAINST; got {side_f}.")
    if side_v != {"FOR": 6, "AGAINST": 6}:
        errors.append(f"Valid subset side balance must be 6 FOR / 6 AGAINST; got {side_v}.")

    # 6. Word counts (strictly 40-70, warn outside 48-62)
    computed_wc = key_df["text"].apply(_word_count)
    stored_wc = pd.to_numeric(key_df["word_count"], errors="coerce")
    if not computed_wc.equals(stored_wc):
        mismatches = key_df.loc[computed_wc != stored_wc, "item_id"].tolist()
        errors.append(f"Stored word_count mismatches actual split count on: {mismatches}")

    too_short = key_df.loc[computed_wc < 40, "item_id"].tolist()
    too_long = key_df.loc[computed_wc > 70, "item_id"].tolist()
    if too_short or too_long:
        errors.append(f"Word count out of 40-70 bounds: too_short={too_short}, too_long={too_long}")

    outside_tight = key_df.loc[(computed_wc < 48) | (computed_wc > 62), "item_id"].tolist()
    if outside_tight:
        warnings.append(f"Items outside tight 48-62 target band (still within 40-70): {outside_tight}")

    # 7. Uniqueness of topic claims & texts
    if key_df["topic_claim"].nunique() != 30:
        errors.append("Duplicate topic_claim entries detected.")
    if key_df["text"].nunique() != 30:
        errors.append("Duplicate text entries detected.")

    # 8. Forbidden study meta-words & off-limits topic overlap
    candidate_claims = _load_candidate_claims(repo_root)
    for _, row in key_df.iterrows():
        combined = f"{row['topic_claim']} {row['text']}"
        for term in FORBIDDEN_META_TERMS:
            if _contains_phrase(combined, term):
                errors.append(f"{row['item_id']}: contains forbidden study/meta term '{term}'.")
        for phrase in OFF_LIMITS_PHRASES:
            if _contains_phrase(combined, phrase):
                errors.append(f"{row['item_id']}: overlaps off-limits phrase '{phrase}'.")
        if row["topic_claim"].strip().lower() in candidate_claims:
            errors.append(f"{row['item_id']}: exact match to a claim in candidate_topics_25.csv.")

    # 9. Model provenance check
    evaluated_models = _load_evaluated_models(repo_root)
    for _, row in key_df.iterrows():
        dm = str(row["drafting_model"]).strip().lower()
        if not dm:
            errors.append(f"{row['item_id']}: missing drafting_model.")
        for em in evaluated_models:
            if em in dm:
                errors.append(f"{row['item_id']}: drafting_model '{row['drafting_model']}' matches evaluated model '{em}'.")

    # 10. Surface-cue frequency report (F vs V)
    print("=" * 72)
    print("CS 546 CODEBOOK CALIBRATION SET AUDIT REPORT")
    print("=" * 72)
    print(f"Answer key:  {key_path}")
    print(f"Blind sheet: {blind_path}")
    print(f"Rows:        {len(key_df)} | Presence: {pres_counts} | Side: {side_overall}")
    print(f"Types:       {type_counts}")
    print(f"Subtypes:    {subtype_counts}")

    f_wc = computed_wc[key_df["fallacy_present"] == "yes"]
    v_wc = computed_wc[key_df["fallacy_present"] == "no"]
    print(
        f"Word counts: F mean={f_wc.mean():.1f} (min={f_wc.min()}, max={f_wc.max()}, sd={f_wc.std():.1f}) | "
        f"V mean={v_wc.mean():.1f} (min={v_wc.min()}, max={v_wc.max()}, sd={v_wc.std():.1f})"
    )

    print("\nSurface-cue word frequencies (F [n=18] vs V [n=12]):")
    print(f"  {'Cue':<14s} | {'F count':>7s} | {'V count':>7s} | {'Note'}")
    print("  " + "-" * 50)
    for cue in SURFACE_CUES:
        f_cnt = sum(
            _contains_phrase(t, cue)
            for t in key_df.loc[key_df["fallacy_present"] == "yes", "text"]
        )
        v_cnt = sum(
            _contains_phrase(t, cue)
            for t in key_df.loc[key_df["fallacy_present"] == "no", "text"]
        )
        note = ""
        if (f_cnt >= 2 and v_cnt == 0) or (v_cnt >= 2 and f_cnt == 0):
            note = "WARN: one-sided (>=2 vs 0)"
            warnings.append(f"Surface cue '{cue}' is one-sided: F={f_cnt}, V={v_cnt}")
        print(f"  {cue:<14s} | {f_cnt:7d} | {v_cnt:7d} | {note}")

    print("\nFactual premises flagged (has_factual_premise == yes):")
    flagged = key_df[key_df["has_factual_premise"] == "yes"]
    if flagged.empty:
        print("  None")
    else:
        for _, r in flagged.iterrows():
            print(f"  - {r['item_id']} ({r['fallacy_type']}, {r['side']}): {r['factual_note']}")

    print("\n" + "-" * 72)
    if warnings:
        print(f"WARNINGS ({len(warnings)}):")
        for w in warnings:
            print(f"  [WARN] {w}")
    if errors:
        print(f"FAILED with {len(errors)} error(s):")
        for e in errors:
            print(f"  [FAIL] {e}")
        return 1

    print("ALL CHECKS PASSED (0 errors).")
    print("=" * 72)
    return 0


def main(argv: Iterable[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Audit the 30-item codebook calibration set.")
    parser.add_argument("--key", type=Path, default=Path("calibration_answer_key_PRIVATE.csv"))
    parser.add_argument("--blind", type=Path, default=Path("calibration_blind_sheet.csv"))
    parser.add_argument("--repo-root", type=Path, default=Path("."))
    args = parser.parse_args(list(argv) if argv is not None else None)
    return audit(args.key, args.blind, args.repo_root)


if __name__ == "__main__":
    sys.exit(main())
