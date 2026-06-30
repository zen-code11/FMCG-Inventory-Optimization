"""
Page 4 — EOQ with Planned Shortages.
Cycle inventory diagram, cost pie, and shortage-penalty sensitivity chart.
"""

from __future__ import annotations

import sys
import os

import streamlit as st
import pandas as pd

from utils.style import page_header, info_card, warn_card, section_divider
from utils.chart_builders import make_shortage_cycle, make_shortage_cost_pie, make_shortage_sensitivity

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))
from inventory_models.eoq_shortages import EOQPlannedShortages


def render(df: pd.DataFrame) -> None:
    page_header(
        "❄️", "EOQ with Planned Shortages",
        "For perishables where refrigeration + spoilage costs are so high that it's "
        "mathematically optimal to allow limited stockouts rather than hold excess inventory.",
    )

    left, right = st.columns([1, 2], gap="large")

    # ── LEFT: INPUTS ──────────────────────────────────────────────────────────
    with left:
        st.markdown("#### ⚙️ Product Parameters")
        demand = st.number_input("Annual Demand (units)", min_value=1, max_value=5_000_000,
                                 value=12_000, step=500)
        order_cost = st.number_input("Ordering / Transport Cost (₹)", min_value=1.0,
                                     value=1_500.0, step=100.0,
                                     help="Higher for refrigerated trucks.")

        section_divider("Holding Cost Components")
        cold_storage = st.number_input("Cold Storage Cost per Unit/yr (₹)", min_value=0.0,
                                       value=45.0, step=5.0,
                                       help="Energy, refrigeration space, maintenance per unit.")
        spoilage = st.number_input("Spoilage / Decay Risk per Unit/yr (₹)", min_value=0.0,
                                   value=15.0, step=2.0,
                                   help="Expected financial loss from product decay.")

        section_divider("Shortage Parameters")
        shortage_cost = st.number_input("Shortage Penalty per Unit/yr (₹)", min_value=0.01,
                                        value=120.0, step=10.0,
                                        help="Customer goodwill loss + admin cost of tracking backorders.")

        section_divider()
        info_card(
            "When holding costs are high and shortage penalties are moderate, the model permits "
            "a short <em>stockout window</em> to avoid carrying excess refrigerated inventory. "
            "The result: lower total cost than always keeping stock available."
        )

    # ── RIGHT: RESULTS ────────────────────────────────────────────────────────
    with right:
        total_h = cold_storage + spoilage
        if total_h <= 0:
            warn_card("Combined holding cost (cold storage + spoilage) must be > 0.")
            return

        try:
            solver = EOQPlannedShortages(demand, order_cost, cold_storage, spoilage, shortage_cost)
            res = solver.calculate_optimal_policy()
        except Exception as exc:
            st.error(f"Solver error: {exc}")
            return

        st.markdown("#### 📈 Optimal Inventory Policy")
        m1, m2, m3 = st.columns(3)
        m1.metric("Order Quantity (Q*)", f"{res['optimal_order_quantity']:,} units")
        m2.metric("Max Planned Shortage", f"{res['max_planned_shortage']:,} units")
        m3.metric("Max Inventory Held", f"{res['max_inventory_level']:,} units")

        m4, m5, m6 = st.columns(3)
        m4.metric("Cycle Length", f"{res['cycle_time_days']} days")
        m5.metric("Days In-Stock / Cycle", f"{res['days_in_stock']} days")
        m6.metric("Days Out-of-Stock", f"{res['days_in_shortage']} days")

        # Shortage fraction
        shortage_frac = res["days_in_shortage"] / res["cycle_time_days"] * 100 if res["cycle_time_days"] > 0 else 0
        info_card(
            f"Each replenishment cycle lasts <b>{res['cycle_time_days']} days</b>. "
            f"Of that, <b>{res['days_in_stock']} days</b> have stock and "
            f"<b>{res['days_in_shortage']} days</b> ({shortage_frac:.1f}%) are intentionally empty. "
            f"This gap is exactly sized to minimise <em>Total Annual Cost = "
            f"₹{res['total_annual_cost']:,.0f}</em>."
        )

        section_divider("Cost Breakdown")
        cost_data = pd.DataFrame({
            "Cost Component": ["Annual Ordering", "Annual Holding", "Annual Shortage Penalty", "Total"],
            "Amount (₹)": [
                f"₹{res['annual_ordering_cost']:,.0f}",
                f"₹{res['annual_holding_cost']:,.0f}",
                f"₹{res['annual_shortage_cost']:,.0f}",
                f"₹{res['total_annual_cost']:,.0f}",
            ],
        })
        st.dataframe(cost_data, use_container_width=True, hide_index=True)

        section_divider("Inventory Cycle Diagram")
        st.plotly_chart(make_shortage_cycle(res), use_container_width=True)

        col_pie, col_sens = st.columns(2)
        with col_pie:
            st.plotly_chart(make_shortage_cost_pie(res), use_container_width=True)
        with col_sens:
            section_divider("Shortage Penalty Sensitivity")
            cs_min = max(1.0, shortage_cost * 0.1)
            cs_max = shortage_cost * 5.0
            n_points = 40
            step = (cs_max - cs_min) / n_points
            cs_range = [cs_min + i * step for i in range(n_points + 1)]
            st.plotly_chart(
                make_shortage_sensitivity(demand, order_cost, total_h, cs_range),
                use_container_width=True,
            )
            info_card(
                "As the shortage penalty rises, <b>S*</b> (backorders) collapses toward zero "
                "and the model converges to standard EOQ — shortages become too costly to tolerate.",
                icon="📉"
            )
