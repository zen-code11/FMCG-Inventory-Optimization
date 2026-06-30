"""
Page 6 — Reorder Point & Safety Stock.
Lead-time uncertainty toggle, ROP decomposition bar, simulated inventory chart,
and service-level sensitivity table.
"""

from __future__ import annotations

import sys
import os

import streamlit as st
import pandas as pd

from utils.style import page_header, info_card, warn_card, section_divider
from utils.chart_builders import make_rop_stack_bar, make_inventory_simulation

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))
from inventory_models.rop_safety_stock import ReorderPointModel


def render(df: pd.DataFrame) -> None:
    page_header(
        "⏱️", "Reorder Point & Safety Stock",
        "Determine exactly when to reorder and how much buffer stock to hold against "
        "demand spikes and lead-time delays. Model demand uncertainty, lead-time uncertainty, or both.",
    )

    left, right = st.columns([1, 2], gap="large")

    # ── LEFT: INPUTS ──────────────────────────────────────────────────────────
    with left:
        st.markdown("#### 🎯 Service Level Target")
        target_csl = st.slider(
            "Cycle Service Level (%)", min_value=80.0, max_value=99.9,
            value=95.0, step=0.1, format="%.1f%%",
            help="Probability of NOT stocking out during a single replenishment cycle.",
        ) / 100.0

        section_divider("Demand Parameters")
        d_mean = st.number_input("Avg Daily Demand (units/day)", min_value=1.0, value=200.0, step=10.0)
        d_std = st.number_input("Daily Demand Std Dev", min_value=0.0, value=25.0, step=5.0,
                                help="Set to 0 for deterministic (constant) demand.")

        section_divider("Lead Time Parameters")
        lt_uncertain = st.toggle("Variable Lead Time", value=False,
                                 help="Toggle on to add stochastic lead time uncertainty.")
        lt_mean = st.number_input("Avg Lead Time (days)", min_value=0.5, value=3.0, step=0.5)
        if lt_uncertain:
            lt_std = st.number_input("Lead Time Std Dev (days)", min_value=0.0, value=0.5, step=0.1)
        else:
            lt_std = 0.0
            st.info("Lead time is constant (σ = 0). Toggle above to add variability.")

        section_divider("Ordering Policy")
        order_qty = st.number_input("Order Quantity Q (units)", min_value=1.0, value=1_500.0, step=100.0,
                                    help="The fixed quantity ordered each replenishment cycle (e.g. your EOQ).")

    # ── RIGHT: RESULTS ────────────────────────────────────────────────────────
    with right:
        if d_mean <= 0:
            warn_card("Average daily demand must be > 0.")
            return
        if lt_mean <= 0:
            warn_card("Average lead time must be > 0.")
            return
        if d_std == 0 and lt_std == 0:
            warn_card(
                "Both demand and lead time are deterministic. Safety stock = 0 and ROP = "
                "expected LT demand exactly. Add variability to make the safety stock buffer meaningful."
            )

        try:
            solver = ReorderPointModel(d_mean, d_std, lt_mean, lt_std, target_csl)
            res = solver.calculate_rop_metrics(order_quantity=order_qty)
        except Exception as exc:
            st.error(f"Solver error: {exc}")
            return

        st.markdown("#### 📈 Reorder Triggers")
        m1, m2, m3 = st.columns(3)
        m1.metric("Reorder Point (ROP)", f"{res['reorder_point']:,} units",
                  help="Place a new order the moment on-hand inventory hits this level.")
        m2.metric("Safety Stock", f"{res['safety_stock']:,} units",
                  help="Buffer units held above expected demand to absorb uncertainty.")
        m3.metric("z-Score", f"{res['z_score']}",
                  help="Standard normal multiplier corresponding to the target CSL.")

        m4, m5, m6 = st.columns(3)
        m4.metric("Expected LT Demand", f"{res['expected_lt_demand']:,} units")
        m5.metric("σ(Demand during LT)", f"{res['sigma_dlt']:.1f}")
        if "annual_fill_rate_pct" in res:
            m6.metric("Annual Fill Rate", f"{res['annual_fill_rate_pct']}%",
                      help="Share of annual demand met immediately from stock (always > CSL).")

        if "annual_fill_rate_pct" in res:
            info_card(
                f"Targeting a <b>{target_csl*100:.1f}% Cycle Service Level</b> (per-replenishment) "
                f"yields an annual fill rate of <b>{res['annual_fill_rate_pct']}%</b>. "
                f"These are not the same metric — the fill rate is almost always higher than CSL "
                f"because most cycles end with leftover stock.",
                icon="💡"
            )

        section_divider("ROP Decomposition")
        col_bar, col_sim = st.columns(2)
        with col_bar:
            st.plotly_chart(make_rop_stack_bar(res), use_container_width=True)
        with col_sim:
            st.plotly_chart(
                make_inventory_simulation(d_mean, d_std, lt_mean, order_qty,
                                          res["reorder_point"], res["safety_stock"]),
                use_container_width=True,
            )

        # ── SERVICE LEVEL SENSITIVITY TABLE ─────────────────────────────────
        section_divider("Service Level Sensitivity Analysis")
        sensitivity_rows = []
        for csl_pct in [80, 85, 90, 92, 95, 97, 98, 99, 99.5, 99.9]:
            csl_val = csl_pct / 100.0
            s = ReorderPointModel(d_mean, d_std, lt_mean, lt_std, csl_val)
            r = s.calculate_rop_metrics(order_quantity=order_qty)
            row = {
                "CSL (%)": f"{csl_pct}%",
                "z-Score": r["z_score"],
                "Safety Stock": f"{r['safety_stock']:,}",
                "ROP": f"{r['reorder_point']:,}",
            }
            if "annual_fill_rate_pct" in r:
                row["Fill Rate (%)"] = f"{r['annual_fill_rate_pct']}%"
            sensitivity_rows.append(row)

        sens_df = pd.DataFrame(sensitivity_rows)

        def _highlight_selected(row):
            is_sel = row["CSL (%)"] == f"{target_csl*100:.1f}%" or row["CSL (%)"] == f"{int(target_csl*100)}%"
            return ["background-color:rgba(20,184,166,0.12);font-weight:600;" if is_sel else ""] * len(row)

        st.dataframe(
            sens_df.style.apply(_highlight_selected, axis=1),
            use_container_width=True, hide_index=True,
        )

        info_card(
            "Notice how safety stock grows non-linearly as you push CSL toward 99.9%. "
            "The last 5% of service level can cost as much extra safety stock as the first 15%. "
            "This is the fundamental trade-off in safety stock policy design.",
            icon="📊"
        )
