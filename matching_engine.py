"""
ReconcilePro — Matching Engine
4-tier reconciliation algorithm: Exact → Strong → Probable → Suggested → Unmatched
Matches within same currency only.
"""

from __future__ import annotations

import pandas as pd
import numpy as np
from dataclasses import dataclass, field
from typing import Optional


# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

TIER_EXACT     = "Exact"
TIER_STRONG    = "Strong"
TIER_PROBABLE  = "Probable"
TIER_SUGGESTED = "Suggested"
TIER_UNMATCHED = "Unmatched"

CONFIDENCE = {
    TIER_EXACT:     "High",
    TIER_STRONG:    "Medium-High",
    TIER_PROBABLE:  "Medium",
    TIER_SUGGESTED: "Low",
    TIER_UNMATCHED: "—",
}

TIER_ORDER = [TIER_EXACT, TIER_STRONG, TIER_PROBABLE, TIER_SUGGESTED, TIER_UNMATCHED]

# Matching thresholds
EXACT_DATE_TOLERANCE    = 0   # calendar days
STRONG_DATE_TOLERANCE   = 3   # calendar days
PROBABLE_DATE_TOLERANCE = 5   # calendar days
PROBABLE_AMT_TOLERANCE  = 0.005  # 0.5%
SUGGESTED_DATE_TOLERANCE = 7  # calendar days
SUGGESTED_AMT_TOLERANCE  = 0.02  # 2%


# ---------------------------------------------------------------------------
# Data structures
# ---------------------------------------------------------------------------

@dataclass
class MatchedPair:
    bank_idx:      int
    ledger_idx:    int
    bank_date:     pd.Timestamp
    ledger_date:   pd.Timestamp
    bank_amount:   float
    ledger_amount: float
    bank_ref:      str
    ledger_ref:    str
    bank_desc:     str
    ledger_desc:   str
    currency:      str
    tier:          str
    confidence:    str
    amount_diff:   float
    date_diff_days: int
    notes:         str = ""

    @property
    def needs_review(self) -> bool:
        return self.tier in (TIER_PROBABLE, TIER_SUGGESTED)


@dataclass
class ReconciliationResult:
    matched:          list[MatchedPair]
    unmatched_bank:   pd.DataFrame
    unmatched_ledger: pd.DataFrame
    bank_df:          pd.DataFrame
    ledger_df:        pd.DataFrame

    # ── Derived statistics ───────────────────────────────────────────────

    def match_count(self) -> int:
        return len(self.matched)

    def total_bank(self) -> int:
        return len(self.bank_df)

    def total_ledger(self) -> int:
        return len(self.ledger_df)

    def match_rate_by_count(self) -> float:
        if self.total_bank() == 0:
            return 0.0
        return self.match_count() / self.total_bank() * 100

    def bank_total_by_currency(self) -> dict[str, float]:
        return self.bank_df.groupby("currency")["amount"].sum().to_dict()

    def ledger_total_by_currency(self) -> dict[str, float]:
        return self.ledger_df.groupby("currency")["amount"].sum().to_dict()

    def net_diff_by_currency(self) -> dict[str, float]:
        bank   = self.bank_total_by_currency()
        ledger = self.ledger_total_by_currency()
        all_ccy = set(bank) | set(ledger)
        return {c: round(bank.get(c, 0) - ledger.get(c, 0), 2) for c in all_ccy}

    def tier_counts(self) -> dict[str, int]:
        counts = {t: 0 for t in TIER_ORDER}
        for m in self.matched:
            counts[m.tier] += 1
        counts[TIER_UNMATCHED] = len(self.unmatched_bank)
        return counts

    def match_rate_by_value(self) -> float:
        """% of bank transaction value that is matched (by absolute amount)."""
        total_abs = self.bank_df["amount"].abs().sum()
        if total_abs == 0:
            return 0.0
        matched_abs = sum(abs(m.bank_amount) for m in self.matched)
        return matched_abs / total_abs * 100

    def matched_df(self) -> pd.DataFrame:
        if not self.matched:
            return pd.DataFrame()
        rows = []
        for m in self.matched:
            rows.append({
                "Bank Date":      m.bank_date.strftime("%d %b %Y"),
                "Bank Reference": m.bank_ref,
                "Bank Description": m.bank_desc,
                "Bank Amount":    m.bank_amount,
                "Currency":       m.currency,
                "Ledger Date":    m.ledger_date.strftime("%d %b %Y"),
                "Ledger Reference": m.ledger_ref,
                "Ledger Description": m.ledger_desc,
                "Ledger Amount":  m.ledger_amount,
                "Amount Diff":    m.amount_diff,
                "Date Diff (days)": m.date_diff_days,
                "Tier":           m.tier,
                "Confidence":     m.confidence,
                "Notes":          m.notes,
            })
        return pd.DataFrame(rows)

    def review_queue_df(self) -> pd.DataFrame:
        review = [m for m in self.matched if m.needs_review]
        if not review:
            return pd.DataFrame()
        rows = []
        for i, m in enumerate(review):
            rows.append({
                "_idx":           i,
                "Bank Date":      m.bank_date.strftime("%d %b %Y"),
                "Bank Reference": m.bank_ref,
                "Bank Amount":    m.bank_amount,
                "Currency":       m.currency,
                "Ledger Date":    m.ledger_date.strftime("%d %b %Y"),
                "Ledger Reference": m.ledger_ref,
                "Ledger Amount":  m.ledger_amount,
                "Amount Diff":    m.amount_diff,
                "Date Diff (days)": m.date_diff_days,
                "Tier":           m.tier,
                "Confidence":     m.confidence,
                "Notes":          m.notes,
            })
        return pd.DataFrame(rows)

    def export_df(self) -> pd.DataFrame:
        rows = []
        # Matched
        for m in self.matched:
            rows.append({
                "Bank Date":       m.bank_date.strftime("%Y-%m-%d"),
                "Bank Amount":     m.bank_amount,
                "Bank Reference":  m.bank_ref,
                "Bank Description": m.bank_desc,
                "Ledger Date":     m.ledger_date.strftime("%Y-%m-%d"),
                "Ledger Amount":   m.ledger_amount,
                "Ledger Reference": m.ledger_ref,
                "Ledger Description": m.ledger_desc,
                "Currency":        m.currency,
                "Match Status":    "Matched",
                "Confidence Tier": m.tier,
                "Notes":           m.notes,
            })
        # Unmatched bank
        for _, row in self.unmatched_bank.iterrows():
            rows.append({
                "Bank Date":       row["date"].strftime("%Y-%m-%d"),
                "Bank Amount":     row["amount"],
                "Bank Reference":  row["reference"],
                "Bank Description": row["description"],
                "Ledger Date":     "",
                "Ledger Amount":   "",
                "Ledger Reference": "",
                "Ledger Description": "",
                "Currency":        row["currency"],
                "Match Status":    "Unmatched Bank",
                "Confidence Tier": "—",
                "Notes":           "No matching ledger entry found",
            })
        # Unmatched ledger
        for _, row in self.unmatched_ledger.iterrows():
            rows.append({
                "Bank Date":       "",
                "Bank Amount":     "",
                "Bank Reference":  "",
                "Bank Description": "",
                "Ledger Date":     row["date"].strftime("%Y-%m-%d"),
                "Ledger Amount":   row["amount"],
                "Ledger Reference": row["reference"],
                "Ledger Description": row["description"],
                "Currency":        row["currency"],
                "Match Status":    "Unmatched Ledger",
                "Confidence Tier": "—",
                "Notes":           "Recorded internally, not yet cleared by bank",
            })
        return pd.DataFrame(rows)


# ---------------------------------------------------------------------------
# Core matching engine
# ---------------------------------------------------------------------------

def _ref_similarity(ref1: str, ref2: str) -> float:
    """Simple token overlap similarity between two reference strings."""
    t1 = set(str(ref1).upper().replace("-", " ").split())
    t2 = set(str(ref2).upper().replace("-", " ").split())
    if not t1 or not t2:
        return 0.0
    return len(t1 & t2) / max(len(t1), len(t2))


def reconcile(bank_df: pd.DataFrame, ledger_df: pd.DataFrame) -> ReconciliationResult:
    """
    Run 4-tier reconciliation.

    Inputs must have columns:
      bank_df:   date, description, reference, currency, amount
      ledger_df: date, description, reference, currency, amount

    Returns a ReconciliationResult with matched pairs and unmatched remainders.
    """
    # Work on copies with integer indices we can track
    bank   = bank_df.copy().reset_index(drop=True)
    ledger = ledger_df.copy().reset_index(drop=True)

    bank["date"]   = pd.to_datetime(bank["date"])
    ledger["date"] = pd.to_datetime(ledger["date"])

    matched_pairs: list[MatchedPair] = []
    used_bank   = set()  # bank row indices already matched
    used_ledger = set()  # ledger row indices already matched

    def _make_pair(b_idx: int, l_idx: int, tier: str, notes: str = "") -> MatchedPair:
        br = bank.iloc[b_idx]
        lr = ledger.iloc[l_idx]
        diff_days = int((br["date"] - lr["date"]).days)
        diff_amt  = round(float(br["amount"]) - float(lr["amount"]), 2)
        return MatchedPair(
            bank_idx       = b_idx,
            ledger_idx     = l_idx,
            bank_date      = br["date"],
            ledger_date    = lr["date"],
            bank_amount    = float(br["amount"]),
            ledger_amount  = float(lr["amount"]),
            bank_ref       = str(br["reference"]),
            ledger_ref     = str(lr["reference"]),
            bank_desc      = str(br["description"]),
            ledger_desc    = str(lr["description"]),
            currency       = str(br["currency"]),
            tier           = tier,
            confidence     = CONFIDENCE[tier],
            amount_diff    = diff_amt,
            date_diff_days = diff_days,
            notes          = notes,
        )

    # ── Pass 1: Exact match — same currency, same amount, same date ──────
    for b_idx, b_row in bank.iterrows():
        if b_idx in used_bank:
            continue
        ccy    = b_row["currency"]
        amount = float(b_row["amount"])
        date   = b_row["date"]

        candidates = ledger[
            (~ledger.index.isin(used_ledger)) &
            (ledger["currency"] == ccy) &
            (ledger["amount"].round(2) == round(amount, 2)) &
            (ledger["date"] == date)
        ]
        if candidates.empty:
            continue

        # Among candidates, prefer highest reference similarity
        best = None
        best_score = -1.0
        for l_idx, l_row in candidates.iterrows():
            score = _ref_similarity(b_row["reference"], l_row["reference"])
            if score > best_score:
                best_score = score
                best = l_idx

        matched_pairs.append(_make_pair(b_idx, best, TIER_EXACT))
        used_bank.add(b_idx)
        used_ledger.add(best)

    # ── Pass 2: Strong match — same amount, date within ±3 days ─────────
    for b_idx, b_row in bank.iterrows():
        if b_idx in used_bank:
            continue
        ccy    = b_row["currency"]
        amount = float(b_row["amount"])
        date   = b_row["date"]

        candidates = ledger[
            (~ledger.index.isin(used_ledger)) &
            (ledger["currency"] == ccy) &
            (ledger["amount"].round(2) == round(amount, 2)) &
            ((ledger["date"] - date).abs() <= pd.Timedelta(days=STRONG_DATE_TOLERANCE))
        ]
        if candidates.empty:
            continue

        # Prefer closest date, then highest ref similarity
        candidates = candidates.copy()
        candidates["_date_diff"] = (candidates["date"] - date).abs()
        candidates["_ref_score"] = candidates["reference"].apply(
            lambda r: _ref_similarity(b_row["reference"], r)
        )
        candidates = candidates.sort_values(["_date_diff", "_ref_score"], ascending=[True, False])
        best = candidates.index[0]
        days_diff = abs((date - ledger.loc[best, "date"]).days)
        matched_pairs.append(_make_pair(b_idx, best, TIER_STRONG,
                                        notes=f"Date difference: {days_diff} day(s)"))
        used_bank.add(b_idx)
        used_ledger.add(best)

    # ── Pass 3: Probable match — amount within ±0.5%, date within ±5 days
    for b_idx, b_row in bank.iterrows():
        if b_idx in used_bank:
            continue
        ccy    = b_row["currency"]
        amount = float(b_row["amount"])
        date   = b_row["date"]
        if amount == 0:
            continue

        candidates = ledger[
            (~ledger.index.isin(used_ledger)) &
            (ledger["currency"] == ccy) &
            ((ledger["amount"] - amount).abs() / abs(amount) <= PROBABLE_AMT_TOLERANCE) &
            ((ledger["date"] - date).abs() <= pd.Timedelta(days=PROBABLE_DATE_TOLERANCE))
        ]
        if candidates.empty:
            continue

        # Prefer smallest amount diff
        candidates = candidates.copy()
        candidates["_amt_diff"] = (candidates["amount"] - amount).abs()
        candidates = candidates.sort_values("_amt_diff")
        best = candidates.index[0]
        amt_diff = round(amount - float(ledger.loc[best, "amount"]), 2)
        days_diff = abs((date - ledger.loc[best, "date"]).days)
        matched_pairs.append(_make_pair(b_idx, best, TIER_PROBABLE,
                                        notes=f"Amount diff: {amt_diff:+,.2f}; Date diff: {days_diff}d — review recommended"))
        used_bank.add(b_idx)
        used_ledger.add(best)

    # ── Pass 4: Suggested match — amount within ±2%, date within ±7 days ─
    for b_idx, b_row in bank.iterrows():
        if b_idx in used_bank:
            continue
        ccy    = b_row["currency"]
        amount = float(b_row["amount"])
        date   = b_row["date"]
        if amount == 0:
            continue

        candidates = ledger[
            (~ledger.index.isin(used_ledger)) &
            (ledger["currency"] == ccy) &
            ((ledger["amount"] - amount).abs() / abs(amount) <= SUGGESTED_AMT_TOLERANCE) &
            ((ledger["date"] - date).abs() <= pd.Timedelta(days=SUGGESTED_DATE_TOLERANCE))
        ]
        if candidates.empty:
            continue

        # Score by combined amount & date proximity + ref similarity
        candidates = candidates.copy()
        candidates["_amt_score"] = 1 - (candidates["amount"] - amount).abs() / abs(amount)
        candidates["_date_diff"] = (candidates["date"] - date).abs().dt.days
        candidates["_ref_score"] = candidates["reference"].apply(
            lambda r: _ref_similarity(b_row["reference"], r)
        )
        candidates["_total"] = (
            candidates["_amt_score"] * 0.5 +
            (1 - candidates["_date_diff"] / 7) * 0.3 +
            candidates["_ref_score"] * 0.2
        )
        candidates = candidates.sort_values("_total", ascending=False)
        best = candidates.index[0]
        amt_diff  = round(amount - float(ledger.loc[best, "amount"]), 2)
        days_diff = abs((date - ledger.loc[best, "date"]).days)
        pct_diff  = abs(amt_diff / amount) * 100
        matched_pairs.append(_make_pair(b_idx, best, TIER_SUGGESTED,
                                        notes=f"Amount diff: {pct_diff:.1f}%; Date diff: {days_diff}d — manual review required"))
        used_bank.add(b_idx)
        used_ledger.add(best)

    # ── Remainders ────────────────────────────────────────────────────────
    unmatched_bank   = bank[~bank.index.isin(used_bank)].copy()
    unmatched_ledger = ledger[~ledger.index.isin(used_ledger)].copy()

    return ReconciliationResult(
        matched          = matched_pairs,
        unmatched_bank   = unmatched_bank,
        unmatched_ledger = unmatched_ledger,
        bank_df          = bank,
        ledger_df        = ledger,
    )


# ---------------------------------------------------------------------------
# Validation helpers
# ---------------------------------------------------------------------------

REQUIRED_BANK_COLS   = {"date", "description", "reference", "currency", "amount"}
REQUIRED_LEDGER_COLS = {"date", "description", "reference", "currency", "amount"}


def validate_bank_df(df: pd.DataFrame) -> list[str]:
    errors = []
    missing = REQUIRED_BANK_COLS - set(df.columns)
    if missing:
        errors.append(f"Missing columns: {', '.join(sorted(missing))}")
    if "amount" in df.columns and not pd.api.types.is_numeric_dtype(df["amount"]):
        errors.append("Column 'amount' must be numeric.")
    if "date" in df.columns:
        try:
            pd.to_datetime(df["date"])
        except Exception:
            errors.append("Column 'date' could not be parsed as dates.")
    return errors


def validate_ledger_df(df: pd.DataFrame) -> list[str]:
    errors = []
    missing = REQUIRED_LEDGER_COLS - set(df.columns)
    if missing:
        errors.append(f"Missing columns: {', '.join(sorted(missing))}")
    if "amount" in df.columns and not pd.api.types.is_numeric_dtype(df["amount"]):
        errors.append("Column 'amount' must be numeric.")
    if "date" in df.columns:
        try:
            pd.to_datetime(df["date"])
        except Exception:
            errors.append("Column 'date' could not be parsed as dates.")
    return errors
