"""
Page 2 — EOQ with Quantity Discounts.
Fully interactive discount tier editor, cost waterfall, and demand sensitivity chart.
"""

from __future__ import annotations

import sys
import os

import streamlit as st
import pandas as pd

from utils.style import page_header, info_card, warn_card, section_divider, COLORS
from utils.chart_builders import make_discount_cost_comparison, make_demand_sensitivity
from utils.data_manager import validate_discount_tiers

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))
from inventory_models.eoq import QuantityDiscountEOQ


# ── Default tier state ────────────────────────────────────────────────────────
_DEFAULT_TIERS = [
    {"min_q": 0,    "max_q": 999,          "price": 200.0},
    {"min_q": 1000, "max_q": 2999,         "price": 190.0},
    {"min_q": 3000, "max_q": 999_999_999,  "price": 185.0},
]


def _init_state() -> None:
    if "eoq_tiers" not in st.session_state:
        st.session_state["eoq_tiers"] = [t.copy() for t in _DEFAULT_TIERS]


def render(df: pd.DataFrame) -> None:
    _init_state()

    page_header(
        "📦", "EOQ with Quantity Discounts",
        "Optimise bulk purchasing for Long Shelf-Life goods (detergents, soaps, canned goods). "
        "Edit supplier discount tiers interactively and observe the impact on your optimal order decision.",
    )

    left, right = st.columns([1, 2], gap="large")

    # ── LEFT: INPUTS ──────────────────────────────────────────────────────────
    with left:
        st.markdown("#### 📋 Demand & Cost Parameters")
        demand = st.number_input("Annual Demand (units)", min_value=100, max_value=5_000_000,
                                 value=50_000, step=1_000,
                                 help="Total units demanded across the year.")
        order_cost = st.number_input("Ordering Cost per Order (₹)", min_value=1.0, max_value=100_000.0,
                                     value=1_200.0, step=50.0,
                                     help="Fixed cost incurred each time an order is placed.")
        holding_rate = st.slider("Annual Holding Cost Rate (%)", min_value=5, max_value=40,
                                 value=20, step=1,
                                 help="Fraction of unit price charged annually for storage.") / 100.0

        section_divider("Supplier Discount Tiers")
        st.markdown(
            "<p style='color:#64748b;font-size:0.82rem;'>Edit each tier's minimum quantity and price. "
            "The model will find the tier with the lowest <em>Total Annual Cost</em>.</p>",
            unsafe_allow_html=True,
        )

        tiers = st.session_state["eoq_tiers"]

        for i, tier in enumerate(tiers):
            with st.container():
                st.markdown(
                    f"<div style='padding:2px 0 4px;'>"
                    f"<span style='color:#14b8a6;font-size:0.8rem;font-weight:600;'>"
                    f"TIER {i+1}</span></div>",
                    unsafe_allow_html=True,
                )
                c1, c2, c3 = st.columns([1, 1, 1])
                tier["min_q"] = c1.number_input(
                    "Min Qty", min_value=0, value=int(tier["min_q"]),
                    key=f"min_q_{i}", label_visibility="collapsed",
                )
                tier["price"] = c2.number_input(
                    "Price (₹)", min_value=0.01, value=float(tier["price"]),
                    key=f"price_{i}", label_visibility="collapsed",
                )
                if i < len(tiers) - 1:
                    tiers[i]["max_q"] = tiers[i + 1]["min_q"] - 1
                else:
                    tiers[i]["max_q"] = 999_999_999

                if c3.button("🗑", key=f"del_{i}", help=f"Remove Tier {i+1}") and len(tiers) > 1:
                    st.session_state["eoq_tiers"].pop(i)
                    st.rerun()

        if st.button("＋ Add Discount Tier", use_container_width=True):
            last_min = tiers[-1]["min_q"] + 1 if tiers else 0
            last_price = tiers[-1]["price"] * 0.95 if tiers else 100.0
            st.session_state["eoq_tiers"].append(
                {"min_q": last_min, "max_q": 999_999_999, "price": round(last_price, 2)}
            )
            st.rerun()

        if st.button("↺ Reset to Defaults", use_container_width=True):
            st.session_state["eoq_tiers"] = [t.copy() for t in _DEFAULT_TIERS]
            st.rerun()

    # ── RIGHT: RESULTS ────────────────────────────────────────────────────────
    with right:
        err = validate_discount_tiers(tiers)
        if err:
            warn_card(err)
            return
        if demand <= 0:
            warn_card("Annual demand must be greater than 0.")
            return

        try:
            solver = QuantityDiscountEOQ(int(demand), order_cost, holding_rate)
            res = solver.calculate_optimal_order(tiers)
        except Exception as exc:
            st.error(f"Solver error: {exc}")
            return

        st.markdown("#### 📈 Optimal Purchasing Decision")
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Optimal Order Qty", f"{res['optimal_quantity']:,} units")
        m2.metric("Best Unit Price", f"₹{res['unit_price']:.2f}")
        m3.metric("Total Annual Cost", f"₹{res['minimum_total_cost']:,.0f}")
        m4.metric("Orders per Year", f"{res['annual_orders']}")

        info_card(
            f"At <b>{res['optimal_quantity']:,} units/order</b>, you qualify for a unit price of "
            f"<b>₹{res['unit_price']}</b> — placing <b>{res['annual_orders']} orders/year</b>. "
            f"Ordering more frequently at the full price is more expensive after accounting for "
            f"holding costs.",
        )

        section_divider("Tier-by-Tier Analysis")

        # Enrich tier_df with cost components
        tier_df = res["tier_analysis"].copy()

        # Add purchase/ordering/holding split for the visualisation
        enriched_rows = []
        for _, row in tier_df.iterrows():
            price = row["Tier Price"]
            qty = row["Feasible Qty"]
            h = holding_rate * price
            purchase = demand * price
            ordering = (demand / qty) * order_cost if qty > 0 else 0
            holding = (qty / 2) * h
            enriched_rows.append({
                "Tier Price": price,
                "Theoretical EOQ": row["Theoretical EOQ"],
                "Feasible Qty": int(row["Feasible Qty"]),
                "Purchase Cost": round(purchase, 2),
                "Ordering Cost": round(ordering, 2),
                "Holding Cost": round(holding, 2),
                "Total Cost": row["Total Cost"],
            })
        enriched_df = pd.DataFrame(enriched_rows)

        # Highlight optimal row
        def _highlight_optimal(row):
            is_opt = row["Total Cost"] == enriched_df["Total Cost"].min()
            bg = "background-color: rgba(20,184,166,0.12); font-weight:600;" if is_opt else ""
            return [bg] * len(row)

        st.dataframe(
            enriched_df.style.apply(_highlight_optimal, axis=1)
                             .format({"Total Cost": "₹{:,.0f}", "Purchase Cost": "₹{:,.0f}",
                                      "Ordering Cost": "₹{:,.0f}", "Holding Cost": "₹{:,.0f}",
                                      "Tier Price": "₹{:.2f}"}),
            use_container_width=True, hide_index=True,
        )

        st.plotly_chart(make_discount_cost_comparison(enriched_df), use_container_width=True)

        section_divider("What-If: Demand Sensitivity")
        d_min = max(100, int(demand * 0.3))
        d_max = int(demand * 2.5)
        demand_range = list(range(d_min, d_max, max(100, (d_max - d_min) // 40)))
        st.plotly_chart(
            make_demand_sensitivity(demand_range, tiers, order_cost, holding_rate),
            use_container_width=True,
        )
        info_card(
            "Watch how Q* <em>jumps</em> to a new discount tier as demand crosses the threshold. "
            "This is the non-linearity that a static EOQ formula cannot capture."
        )
