"""
Page 3 — Economic Production Quantity (EPQ).
Sawtooth production cycle chart, cost split donut, and EOQ vs EPQ comparison.
"""

from __future__ import annotations

import sys
import os
import math

import streamlit as st
import pandas as pd

from utils.style import page_header, info_card, warn_card, section_divider
from utils.chart_builders import make_epq_sawtooth, make_epq_cost_donut

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))
from inventory_models.epq import EconomicProductionQuantity


def render(df: pd.DataFrame) -> None:
    page_header(
        "🏭", "Economic Production Quantity (EPQ)",
        "Optimise batch sizes for in-house manufactured goods (DMart Flour, Spices). "
        "Unlike truck deliveries, factory inventory builds gradually — EPQ accounts for this.",
    )

    left, right = st.columns([1, 2], gap="large")

    # ── LEFT: INPUTS ──────────────────────────────────────────────────────────
    with left:
        st.markdown("#### ⚙️ Production Parameters")
        d_rate = st.number_input("Annual Demand Rate (units/yr)", min_value=1, max_value=10_000_000,
                                 value=120_000, step=5_000,
                                 help="How many units customers pull from inventory each year.")
        p_rate = st.number_input("Annual Production Rate (units/yr)", min_value=1, max_value=10_000_000,
                                 value=300_000, step=10_000,
                                 help="Maximum factory output if running at full capacity.")
        setup = st.number_input("Setup Cost per Run (₹)", min_value=1.0, value=2_500.0, step=100.0,
                                help="Cost to clean/calibrate machines before each production run.")
        h_cost = st.number_input("Holding Cost per Unit per Year (₹)", min_value=0.01,
                                 value=4.5, step=0.5,
                                 help="Physical storage cost per unit, per year.")

        section_divider()
        st.markdown("#### 🔍 Key Concept")
        info_card(
            "EPQ differs from EOQ because inventory <b>builds gradually</b> during production "
            "(net accumulation rate = P − D). The optimal batch is always larger than standard EOQ, "
            "but <em>maximum inventory is always lower than the batch size</em> — saving warehouse space."
        )

    # ── RIGHT: RESULTS ────────────────────────────────────────────────────────
    with right:
        if d_rate >= p_rate:
            warn_card(
                f"Production rate ({p_rate:,}) must exceed demand rate ({d_rate:,}). "
                "If production is slower than demand, inventory depletes continuously — "
                "the factory can never catch up."
            )
            return

        try:
            solver = EconomicProductionQuantity(d_rate, p_rate, setup, h_cost)
            res = solver.calculate_optimal_batch()
        except Exception as exc:
            st.error(f"Solver error: {exc}")
            return

        st.markdown("#### 📈 Optimal Production Decision")
        m1, m2, m3 = st.columns(3)
        m1.metric("Optimal Batch Size", f"{res['optimal_batch_size']:,} units",
                  help="Produce this many units per run to minimise total annual cost.")
        m2.metric("Max Inventory Reached", f"{res['max_inventory_level']:,} units",
                  help="Peak warehouse occupancy — always less than the batch size.")
        m3.metric("Production Runs / Year", f"{res['production_runs_per_year']}",
                  help="How many times per year the production line is switched on.")

        m4, m5, m6 = st.columns(3)
        m4.metric("Total Annual Cost", f"₹{res['total_annual_cost']:,.0f}")
        m5.metric("Cycle Length", f"{res['cycle_time_days']} days")
        m6.metric("Active Production", f"{res['production_uptime_days']} days / cycle")

        # Warehouse savings vs naive ordering
        warehouse_saving_pct = (
            (1 - res["max_inventory_level"] / res["optimal_batch_size"]) * 100
            if res["optimal_batch_size"] > 0 else 0
        )
        info_card(
            f"Although we produce <b>{res['optimal_batch_size']:,} units</b> per run, peak warehouse "
            f"occupancy is only <b>{res['max_inventory_level']:,} units</b> "
            f"({warehouse_saving_pct:.1f}% less) because goods are sold continuously "
            f"<em>while the machine is running</em>."
        )

        section_divider("Production Cycle Visualisation")
        st.plotly_chart(make_epq_sawtooth(res, d_rate, p_rate), use_container_width=True)

        section_divider("Cost Breakdown & EOQ Comparison")
        col_donut, col_compare = st.columns(2)
        with col_donut:
            st.plotly_chart(make_epq_cost_donut(res), use_container_width=True)
        with col_compare:
            # Compare EPQ vs standard EOQ
            h_total = h_cost
            eoq_q = math.sqrt((2 * d_rate * setup) / h_total)
            eoq_cost = (d_rate / eoq_q) * setup + (eoq_q / 2) * h_total
            epq_cost = res["total_annual_cost"]
            improvement = (eoq_cost - epq_cost) / eoq_cost * 100 if eoq_cost > 0 else 0

            st.markdown("#### EOQ vs EPQ Comparison")
            comp_data = pd.DataFrame({
                "Metric": ["Order / Batch Qty", "Setup / Order Cost (₹/yr)",
                           "Holding Cost (₹/yr)", "Total Annual Cost (₹)"],
                "Standard EOQ": [
                    f"{round(eoq_q):,}",
                    f"₹{(d_rate / eoq_q) * setup:,.0f}",
                    f"₹{(eoq_q / 2) * h_total:,.0f}",
                    f"₹{eoq_cost:,.0f}",
                ],
                "EPQ (Optimised)": [
                    f"{res['optimal_batch_size']:,}",
                    f"₹{res['annual_setup_cost']:,.0f}",
                    f"₹{res['annual_holding_cost']:,.0f}",
                    f"₹{res['total_annual_cost']:,.0f}",
                ],
            })
            st.dataframe(comp_data, use_container_width=True, hide_index=True)
            if improvement > 0:
                info_card(
                    f"EPQ saves <b>₹{eoq_cost - epq_cost:,.0f}/year</b> ({improvement:.1f}% reduction) "
                    f"vs naive standard EOQ by correctly accounting for gradual inventory build-up.",
                    icon="💰"
                )
