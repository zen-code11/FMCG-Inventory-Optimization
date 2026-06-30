"""
Page 7 — Newsvendor Model (Ultra-Perishables).
Demand distribution with Q* marker, profit surface, and 3-scenario comparison.
"""

from __future__ import annotations

import sys
import os

import streamlit as st
import pandas as pd
import numpy as np
from scipy.stats import norm

from utils.style import page_header, info_card, warn_card, section_divider, badge, COLORS
from utils.chart_builders import make_demand_distribution, make_profit_surface

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))
from inventory_models.newsvendor import NewsvendorModel


def _newsvendor_scenario(mu, sigma, price, cost, salvage, label, q_override=None):
    """Run model and optionally override Q for scenario comparison."""
    from inventory_models.newsvendor import NewsvendorModel
    solver = NewsvendorModel(mu, sigma, price, cost, salvage)
    res = solver.calculate_optimal_stock()
    if q_override is not None:
        q = max(0.0, q_override)
        z = (q - mu) / sigma if sigma > 0 else 0
        leftover = (q - mu) * norm.cdf(z) + sigma * norm.pdf(z)
        sales = q - leftover
        profit = sales * price + leftover * salvage - q * cost
        return {
            "Scenario": label,
            "Stocking Qty": f"{round(q):,}",
            "Critical Ratio": f"{res['critical_ratio']*100:.1f}%",
            "Expected Sales": f"{round(sales):,}",
            "Expected Leftovers": f"{round(leftover):,}",
            "Expected Profit (₹)": f"₹{profit:,.0f}",
        }
    return {
        "Scenario": label,
        "Stocking Qty": f"{res['optimal_quantity']:,}",
        "Critical Ratio": f"{res['critical_ratio']*100:.1f}%",
        "Expected Sales": f"{res['expected_sales']:,}",
        "Expected Leftovers": f"{res['expected_leftovers']:,}",
        "Expected Profit (₹)": f"₹{res['expected_profit']:,.0f}",
    }


def render(df: pd.DataFrame) -> None:
    page_header(
        "🍞", "Newsvendor Model — Ultra-Perishables",
        "Single-period stocking decision for fresh bakery goods, produce, or any item "
        "that cannot be carried to the next day. The model balances the cost of stocking "
        "too little (lost sales) against stocking too much (waste).",
    )

    left, right = st.columns([1, 2], gap="large")

    # ── LEFT: INPUTS ──────────────────────────────────────────────────────────
    with left:
        st.markdown("#### 💰 Unit Economics")
        price = st.number_input("Selling Price per Unit (₹)", min_value=0.01, value=40.0, step=1.0)
        cost = st.number_input("Production / Purchase Cost (₹)", min_value=0.01, value=18.0, step=1.0)
        salvage = st.number_input("Salvage Value (₹)", min_value=0.0, value=8.0, step=0.5,
                                  help="Revenue from selling unsold units at discount (e.g. day-old bread).")

        section_divider("Demand Distribution")
        mu = st.number_input("Average Daily Demand (units)", min_value=1.0, value=150.0, step=5.0)
        sigma = st.slider("Demand Volatility (Std Dev)", min_value=1.0, max_value=150.0,
                          value=30.0, step=1.0,
                          help="Higher volatility → model skews Q* further above the mean.")

        section_divider()
        # Validate before showing insights
        if price <= cost:
            warn_card("Selling price must exceed production cost to be profitable.")
            return
        if salvage >= cost:
            warn_card("Salvage value must be less than production cost (otherwise overage has no penalty).")
            return

        Cu = price - cost  # underage
        Co = cost - salvage  # overage
        cr = Cu / (Cu + Co)
        info_card(
            f"Lost profit per missed sale (Cᵤ): <b>₹{Cu:.2f}</b><br>"
            f"Loss per unsold unit (C₀): <b>₹{Co:.2f}</b><br>"
            f"Critical Ratio: <b>CR = Cᵤ/(Cᵤ+C₀) = {cr*100:.1f}%</b><br>"
            f"→ Stock at the <b>{cr*100:.1f}th percentile</b> of demand.",
            icon="📐"
        )

    # ── RIGHT: RESULTS ────────────────────────────────────────────────────────
    with right:
        try:
            solver = NewsvendorModel(mu, sigma, price, cost, salvage)
            res = solver.calculate_optimal_stock()
        except Exception as exc:
            st.error(f"Solver error: {exc}")
            return

        st.markdown("#### 📈 Optimal Stocking Decision")
        m1, m2, m3 = st.columns(3)
        m1.metric("Optimal Bake (Q*)", f"{res['optimal_quantity']:,} units",
                  help="Stock this many units to maximise expected daily profit.")
        m2.metric("Expected Daily Profit", f"₹{res['expected_profit']:,.0f}")
        m3.metric("Critical Ratio", f"{res['critical_ratio']*100:.1f}%",
                  help="Target in-stock probability — Q* is this percentile of demand.")

        m4, m5, m6 = st.columns(3)
        m4.metric("Expected Full-Price Sales", f"{res['expected_sales']:,} units")
        m5.metric("Expected Day-Old Leftovers", f"{res['expected_leftovers']:,} units")
        m6.metric("z-Score", f"{res['z_score']}",
                  help="Number of standard deviations above mean demand.")

        q_star = res["optimal_quantity"]
        skew_above_mean = q_star - mu
        info_card(
            f"Q* = <b>{q_star:,}</b> — stocked <b>{skew_above_mean:+.0f} units</b> above average demand. "
            f"This skew is deliberate: the margin on each extra sale (₹{Cu:.2f}) outweighs "
            f"the waste cost of each unsold unit (₹{Co:.2f}), so it pays to run a small surplus risk."
        )

        section_divider("Demand Distribution & Optimal Q*")
        st.plotly_chart(make_demand_distribution(mu, sigma, q_star), use_container_width=True)

        section_divider("Expected Profit Surface")
        st.plotly_chart(make_profit_surface(mu, sigma, price, cost, salvage), use_container_width=True)

        # ── SCENARIO COMPARISON ───────────────────────────────────────────────
        section_divider("What-If: 3 Stocking Scenarios")
        conservative_q = mu  # stock exactly the mean
        aggressive_q = mu + 2 * sigma  # overstock

        scenarios = [
            _newsvendor_scenario(mu, sigma, price, cost, salvage,
                                 "🔵 Conservative (Q = μ)", q_override=conservative_q),
            _newsvendor_scenario(mu, sigma, price, cost, salvage,
                                 "🟢 Optimal (Q = Q*)"),
            _newsvendor_scenario(mu, sigma, price, cost, salvage,
                                 "🔴 Aggressive (Q = μ + 2σ)", q_override=aggressive_q),
        ]

        scen_df = pd.DataFrame(scenarios)

        def _highlight_optimal(row):
            is_opt = "Optimal" in str(row.get("Scenario", ""))
            return ["background-color:rgba(34,197,94,0.12);font-weight:600;" if is_opt else ""] * len(row)

        st.dataframe(
            scen_df.style.apply(_highlight_optimal, axis=1),
            use_container_width=True, hide_index=True,
        )

        info_card(
            "The Conservative strategy (Q = μ) systematically under-stocks relative to the optimal. "
            "The Aggressive strategy over-stocks, generating waste costs that erode margins. "
            "The Optimal Q* sits precisely where marginal benefit equals marginal cost.",
            icon="⚖️"
        )
