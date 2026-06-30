"""
Data management utilities: loading the processed portfolio, auto-generating it
if absent, and computing portfolio-level KPIs used on the executive summary.
"""

from __future__ import annotations

import io
import math
import os
import sys
from typing import Optional

import numpy as np
import pandas as pd
import streamlit as st

# ─── ensure project root is importable ──────────────────────────────────────
_PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "../.."))
if _PROJECT_ROOT not in sys.path:
    sys.path.insert(0, _PROJECT_ROOT)

# ─── canonical paths ─────────────────────────────────────────────────────────
RAW_CSV = os.path.join(_PROJECT_ROOT, "data", "raw", "synthetic_fmcg_portfolio.csv")
PROCESSED_CSV = os.path.join(
    _PROJECT_ROOT, "data", "processed", "segmented_fmcg_portfolio.csv"
)


# ─────────────────────────────────────────────────────────────────────────────
# PUBLIC API
# ─────────────────────────────────────────────────────────────────────────────

@st.cache_data(show_spinner=False)
def load_portfolio() -> pd.DataFrame:
    """Return the processed portfolio DataFrame, or an empty one if absent."""
    if os.path.exists(PROCESSED_CSV):
        return pd.read_csv(PROCESSED_CSV)
    return pd.DataFrame()


def data_exists() -> bool:
    """Quick check — no reading needed."""
    return os.path.exists(PROCESSED_CSV)


def generate_and_load(num_skus: int = 300, seed: int = 42) -> pd.DataFrame:
    """
    Run the full data generation + segmentation pipeline and return
    the resulting DataFrame.  Clears the Streamlit cache so the next
    call to `load_portfolio()` picks up the fresh file.
    """
    from data.generate_synthetic_data import generate_fmcg_portfolio
    from inventory_models.segmentation import InventorySegmenter

    generate_fmcg_portfolio(num_skus=num_skus, random_seed=seed)

    segmenter = InventorySegmenter(raw_data_path=RAW_CSV)
    df = segmenter.process_and_save(
        output_dir=os.path.join(_PROJECT_ROOT, "data", "processed")
    )
    load_portfolio.clear()
    return df


def get_portfolio_kpis(df: pd.DataFrame) -> dict:
    """
    Compute the headline KPIs shown on the executive summary page.
    Returns a dict with human-readable string values ready for st.metric.
    """
    if df.empty:
        return {}

    total_skus = len(df)
    annual_spend = (df["demand"] * df["unit_cost"]).sum()

    # ABC spend breakdown
    abc_spend = df.groupby("abc_class")["annual_spend"].sum() if "annual_spend" in df.columns else (
        df.assign(annual_spend=df["demand"] * df["unit_cost"])
         .groupby("abc_class")["annual_spend"].sum()
    )
    a_pct = abc_spend.get("A", 0) / abc_spend.sum() * 100

    # Tier distribution
    tier_counts = df["shelf_life_tier"].value_counts().to_dict()

    # Model coverage (unique models assigned)
    model_counts = df["assigned_model"].value_counts().to_dict() if "assigned_model" in df.columns else {}

    return {
        "total_skus": total_skus,
        "annual_spend": annual_spend,
        "annual_spend_fmt": f"₹{annual_spend:,.0f}",
        "a_class_pct": round(a_pct, 1),
        "tier_counts": tier_counts,
        "model_counts": model_counts,
        "abc_spend": abc_spend.to_dict(),
    }


def run_portfolio_simulation(df: pd.DataFrame) -> dict:
    """
    Executes the PortfolioSimulator against the loaded DataFrame and returns
    a result dict with cost figures and per-model breakdown suitable for display.
    Captures stdout so the app stays clean.
    """
    import contextlib
    from simulation.portfolio_simulation import PortfolioSimulator

    # PortfolioSimulator reads from file, so we need the CSV to be fresh
    sim = PortfolioSimulator(processed_data_path=PROCESSED_CSV)

    with contextlib.redirect_stdout(io.StringIO()):
        sim.run_simulation()

    baseline = sim.total_baseline_cost
    optimized = sim.total_optimized_cost
    savings = baseline - optimized
    savings_pct = (savings / baseline) * 100 if baseline > 0 else 0.0

    return {
        "baseline": baseline,
        "optimized": optimized,
        "savings": savings,
        "savings_pct": round(savings_pct, 2),
    }


def validate_discount_tiers(tiers: list[dict]) -> Optional[str]:
    """
    Validates that a list of discount tier dicts is consistent.
    Returns an error message string on failure, or None if valid.
    """
    if not tiers:
        return "At least one pricing tier is required."
    for i, t in enumerate(tiers):
        if t["price"] <= 0:
            return f"Tier {i+1}: Price must be greater than 0."
        if t["min_q"] < 0:
            return f"Tier {i+1}: Minimum quantity cannot be negative."
    # Check for overlapping ranges
    sorted_tiers = sorted(tiers, key=lambda x: x["min_q"])
    for i in range(len(sorted_tiers) - 1):
        if sorted_tiers[i]["max_q"] >= sorted_tiers[i + 1]["min_q"]:
            return f"Tier {i+1} and Tier {i+2} have overlapping quantity ranges."
    return None


def parse_forecast(raw: str) -> Optional[list[int]]:
    """
    Parses a comma-separated forecast string into a list of positive integers.
    Returns None if parsing fails.
    """
    try:
        values = [int(x.strip()) for x in raw.strip().split(",") if x.strip()]
        if not values:
            return None
        if any(v < 0 for v in values):
            return None
        return values
    except (ValueError, AttributeError):
        return None
