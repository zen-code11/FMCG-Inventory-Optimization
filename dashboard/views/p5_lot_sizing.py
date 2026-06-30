"""
Page 5 — Dynamic Lot Sizing.
Validated forecast input, policy comparison table, and period-by-period order schedule chart.
"""

from __future__ import annotations

import sys
import os

import streamlit as st
import pandas as pd

from utils.style import page_header, info_card, warn_card, section_divider, badge, COLORS
from utils.chart_builders import make_lot_sizing_schedule
from utils.data_manager import parse_forecast

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))
from inventory_models.lot_sizing import DynamicLotSizing


def render(df: pd.DataFrame) -> None:
    page_header(
        "📈", "Dynamic Lot Sizing",
        "Compare heuristic lot-sizing policies for seasonal or highly variable demand "
        "(festival confectionery, seasonal apparel). The Silver-Meal heuristic outperforms "
        "simple rules by looking ahead to balance ordering vs. holding costs.",
    )

    # ── INPUTS (full width) ───────────────────────────────────────────────────
    st.markdown("#### 📋 Demand Forecast & Cost Parameters")
    col_f, col_oc, col_hc = st.columns([3, 1, 1])

    with col_f:
        raw_forecast = st.text_input(
            "Monthly Demand Forecast (comma-separated integers)",
            value="200, 500, 300, 100, 400, 250",
            help="Enter one integer per period. Example: 200, 500, 300, 100, 400, 250",
        )
        forecast = parse_forecast(raw_forecast)
        if forecast is None:
            warn_card(
                "Invalid forecast. Please enter a comma-separated list of non-negative integers. "
                "Example: 200, 500, 300, 100, 400, 250"
            )
            return
        if len(forecast) < 2:
            warn_card("Please enter at least 2 periods to enable policy comparison.")
            return

    with col_oc:
        order_cost = st.number_input("Ordering Cost (₹)", min_value=1.0, value=2_000.0, step=100.0)
    with col_hc:
        hold_cost = st.number_input("Holding Cost / Unit / Period (₹)", min_value=0.001,
                                    value=0.833, step=0.1, format="%.3f")

    # ── RUN SOLVER ────────────────────────────────────────────────────────────
    try:
        solver = DynamicLotSizing(forecast, order_cost, hold_cost)
        l4l = solver.lot_for_lot()
        poq = solver.periodic_order_quantity()
        sm = solver.silver_meal()
        compare_df = solver.compare_policies()
    except Exception as exc:
        st.error(f"Solver error: {exc}")
        return

    n_periods = len(forecast)
    period_labels = [f"P{i+1}" for i in range(n_periods)]

    # ── METRICS ───────────────────────────────────────────────────────────────
    section_divider("Policy Results")

    # Winner is the one with lowest total cost
    best_policy = compare_df.iloc[0]["Policy"]
    policy_map = {
        l4l["policy"]: l4l,
        poq["policy"]: poq,
        sm["policy"]: sm,
    }
    winner = policy_map.get(best_policy, sm)

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Best Policy", best_policy.split("(")[0].strip(),
              help="Policy with the lowest total relevant cost.")
    m2.metric("Orders Placed", f"{winner['total_orders']}",
              help="Fewer orders = lower ordering cost; more orders = less holding cost. Balance is key.")
    m3.metric("Total Ordering Cost", f"₹{winner['ordering_cost']:,.0f}")
    m4.metric("Total Holding Cost", f"₹{winner['holding_cost']:,.2f}")

    # ── COMPARISON TABLE ──────────────────────────────────────────────────────
    section_divider("Head-to-Head Comparison")

    styled_compare = compare_df.copy()
    styled_compare["Total Cost"] = styled_compare["Total Cost"].apply(lambda x: f"₹{x:,.2f}")
    styled_compare["Ordering Cost"] = styled_compare["Ordering Cost"].apply(lambda x: f"₹{x:,.2f}")
    styled_compare["Holding Cost"] = styled_compare["Holding Cost"].apply(lambda x: f"₹{x:,.2f}")

    def _highlight_winner(row):
        is_best = row.name == 0  # already sorted by total cost
        style = "background-color: rgba(20,184,166,0.12); font-weight:600;" if is_best else ""
        return [style] * len(row)

    st.dataframe(
        styled_compare.style.apply(_highlight_winner, axis=1),
        use_container_width=True, hide_index=True,
    )

    # Best policy badge
    st.markdown(
        f"<div style='margin:8px 0;'>🏆 Winner: {badge(best_policy, 'teal')}</div>",
        unsafe_allow_html=True,
    )

    # ── ORDER SCHEDULE CHART ──────────────────────────────────────────────────
    section_divider("Period-by-Period Order Schedule")

    policies_for_chart = {}
    l4l_label = "L4L"
    poq_label = "POQ"
    sm_label = "Silver-Meal"
    policies_for_chart[l4l_label] = l4l["order_quantities"][:n_periods]
    policies_for_chart[poq_label] = poq["order_quantities"][:n_periods]
    policies_for_chart[sm_label] = sm["order_quantities"][:n_periods]

    st.plotly_chart(
        make_lot_sizing_schedule(forecast, policies_for_chart),
        use_container_width=True,
    )

    # ── DETAILED ORDER SCHEDULES ──────────────────────────────────────────────
    with st.expander("📋 Full Order Schedule Detail — Silver-Meal"):
        schedule_rows = []
        inv = 0
        for i, (order, demand_val) in enumerate(zip(sm["order_quantities"], forecast)):
            inv += order
            action = f"Order {order:,} units" if order > 0 else "Use on-hand inventory"
            inv_after = max(0, inv - demand_val)
            schedule_rows.append({
                "Period": f"Period {i+1}",
                "Demand": f"{demand_val:,}",
                "Action": action,
                "Opening Inventory": f"{inv:,}",
                "Closing Inventory": f"{inv_after:,}",
            })
            inv = inv_after
        st.dataframe(pd.DataFrame(schedule_rows), use_container_width=True, hide_index=True)

    info_card(
        "Silver-Meal looks ahead each period: it keeps adding future demand to the current order "
        "as long as the <em>average cost per period</em> is decreasing. The moment adding another "
        "period would increase average cost, it stops — making it adaptive to irregular demand patterns.",
        icon="🧠"
    )
