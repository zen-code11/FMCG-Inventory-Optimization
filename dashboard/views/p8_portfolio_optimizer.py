"""
Page 8 — Multi-Item Portfolio Optimizer.
Three data input modes: manual row entry, CSV upload, or the loaded synthetic portfolio.
Runs ConstrainedMultiItemEOQ and displays gauge charts + detailed allocation table.
"""

from __future__ import annotations

import sys
import os
import io

import streamlit as st
import pandas as pd
import numpy as np

from utils.style import page_header, info_card, warn_card, section_divider, COLORS
from utils.chart_builders import make_gauge

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))
from inventory_models.eoq import ConstrainedMultiItemEOQ

# Required columns for ConstrainedMultiItemEOQ
_REQUIRED_COLS = ["sku", "demand", "order_cost", "unit_cost", "holding_rate", "unit_volume"]

# Default demo items
_DEFAULT_ITEMS = [
    {"sku": "Sunflower_Oil_5L",    "demand": 15_000, "order_cost": 500.0, "unit_cost": 600.0,  "holding_rate": 0.15, "unit_volume": 0.006},
    {"sku": "Groundnut_Oil_5L",    "demand":  8_000, "order_cost": 500.0, "unit_cost": 850.0,  "holding_rate": 0.15, "unit_volume": 0.006},
    {"sku": "Mustard_Oil_5L",      "demand": 12_000, "order_cost": 500.0, "unit_cost": 700.0,  "holding_rate": 0.15, "unit_volume": 0.006},
    {"sku": "Packaged_Juice_1L",   "demand": 22_000, "order_cost": 400.0, "unit_cost": 120.0,  "holding_rate": 0.18, "unit_volume": 0.001},
    {"sku": "Rice_Bran_Oil_1L",    "demand": 18_000, "order_cost": 450.0, "unit_cost": 180.0,  "holding_rate": 0.16, "unit_volume": 0.001},
]


def _init_state():
    if "opt_items" not in st.session_state:
        st.session_state["opt_items"] = [item.copy() for item in _DEFAULT_ITEMS]


def _validate_items(items_df: pd.DataFrame) -> str | None:
    """Return an error string or None."""
    for col in _REQUIRED_COLS:
        if col not in items_df.columns:
            return f"Missing required column: '{col}'. Required: {_REQUIRED_COLS}"
    if items_df.empty:
        return "No items to optimise. Add at least one SKU."
    if (items_df["demand"] <= 0).any():
        return "All demand values must be > 0."
    if (items_df["unit_cost"] <= 0).any():
        return "All unit costs must be > 0."
    if (items_df["unit_volume"] <= 0).any():
        return "All unit volumes must be > 0."
    if (items_df["holding_rate"] <= 0).any() or (items_df["holding_rate"] >= 1).any():
        return "Holding rate must be between 0 and 1 (e.g. 0.15 for 15%)."
    return None


def render(df: pd.DataFrame) -> None:
    _init_state()

    page_header(
        "🏗️", "Multi-Item Portfolio Optimizer",
        "Solve the constrained multi-item EOQ problem: find optimal order quantities for a "
        "group of SKUs sharing limited warehouse space and working capital. "
        "Uses SLSQP (Sequential Least-Squares Quadratic Programming).",
    )

    # ── THREE INPUT MODES ─────────────────────────────────────────────────────
    tab_manual, tab_upload, tab_portfolio = st.tabs([
        "✏️ Manual Entry", "📤 Upload CSV", "🗄️ Use Synthetic Portfolio"
    ])

    items_df = None

    # ── TAB 1: MANUAL ENTRY ───────────────────────────────────────────────────
    with tab_manual:
        st.markdown(
            "<p style='color:#64748b;font-size:0.85rem;margin-bottom:1rem;'>"
            "Add, edit, or remove SKUs below. Each row is one product.</p>",
            unsafe_allow_html=True,
        )

        items = st.session_state["opt_items"]

        # Header row
        hc = st.columns([2.5, 1.2, 1.2, 1.2, 1.2, 1.2, 0.5])
        for label, col in zip(["SKU Name", "Demand/yr", "Order Cost ₹", "Unit Cost ₹",
                                "Hold Rate", "Volume m³", ""], hc):
            col.markdown(
                f"<p style='color:#64748b;font-size:0.75rem;font-weight:600;"
                f"text-transform:uppercase;letter-spacing:0.08em;margin:0;'>{label}</p>",
                unsafe_allow_html=True,
            )

        to_delete = None
        for i, item in enumerate(items):
            cols = st.columns([2.5, 1.2, 1.2, 1.2, 1.2, 1.2, 0.5])
            item["sku"]          = cols[0].text_input("SKU", value=item["sku"], key=f"sku_{i}",
                                                       label_visibility="collapsed")
            item["demand"]       = cols[1].number_input("Demand", value=int(item["demand"]), min_value=1,
                                                         key=f"dem_{i}", label_visibility="collapsed")
            item["order_cost"]   = cols[2].number_input("Order ₹", value=float(item["order_cost"]),
                                                          min_value=0.01, key=f"oc_{i}", label_visibility="collapsed")
            item["unit_cost"]    = cols[3].number_input("Unit ₹", value=float(item["unit_cost"]),
                                                          min_value=0.01, key=f"uc_{i}", label_visibility="collapsed")
            item["holding_rate"] = cols[4].number_input("Rate", value=float(item["holding_rate"]),
                                                          min_value=0.001, max_value=0.999,
                                                          format="%.3f", key=f"hr_{i}", label_visibility="collapsed")
            item["unit_volume"]  = cols[5].number_input("Vol", value=float(item["unit_volume"]),
                                                          min_value=0.0001, format="%.4f",
                                                          key=f"uv_{i}", label_visibility="collapsed")
            if cols[6].button("🗑", key=f"del_item_{i}") and len(items) > 1:
                to_delete = i

        if to_delete is not None:
            st.session_state["opt_items"].pop(to_delete)
            st.rerun()

        col_add, col_reset, _ = st.columns([1, 1, 3])
        if col_add.button("＋ Add SKU"):
            st.session_state["opt_items"].append({
                "sku": f"New_SKU_{len(items)+1}", "demand": 10_000,
                "order_cost": 500.0, "unit_cost": 200.0,
                "holding_rate": 0.15, "unit_volume": 0.005,
            })
            st.rerun()
        if col_reset.button("↺ Reset Demo"):
            st.session_state["opt_items"] = [item.copy() for item in _DEFAULT_ITEMS]
            st.rerun()

        items_df = pd.DataFrame(items)

    # ── TAB 2: CSV UPLOAD ─────────────────────────────────────────────────────
    with tab_upload:
        st.markdown(
            f"Upload a CSV with columns: **{', '.join(_REQUIRED_COLS)}**. "
            f"Holding rate should be a decimal (e.g. `0.15` for 15%). "
            f"Unit volume in cubic metres."
        )
        template_df = pd.DataFrame(_DEFAULT_ITEMS)
        csv_bytes = template_df.to_csv(index=False).encode()
        st.download_button("⬇ Download Template CSV", data=csv_bytes,
                           file_name="portfolio_template.csv", mime="text/csv")

        uploaded = st.file_uploader("Upload your portfolio CSV", type="csv")
        if uploaded:
            try:
                upload_df = pd.read_csv(uploaded)
                err = _validate_items(upload_df)
                if err:
                    warn_card(err)
                else:
                    items_df = upload_df
                    st.success(f"✅ Loaded {len(items_df)} SKUs from upload.")
                    st.dataframe(items_df, use_container_width=True, hide_index=True)
            except Exception as exc:
                st.error(f"Could not read file: {exc}")

    # ── TAB 3: USE SYNTHETIC PORTFOLIO ────────────────────────────────────────
    with tab_portfolio:
        if df.empty:
            warn_card("Synthetic portfolio not yet generated. Go to Executive Summary and click 'Generate'.")
        else:
            medium_df = df[df["assigned_model"] == "ConstrainedMultiItemEOQ"].copy()
            if medium_df.empty:
                warn_card("No Medium Shelf-Life SKUs found in the loaded portfolio.")
            else:
                st.success(f"Found {len(medium_df)} Medium Shelf-Life SKUs in the synthetic portfolio.")
                # Map to required columns
                mapped = pd.DataFrame({
                    "sku": medium_df["sku_id"],
                    "demand": medium_df["demand"],
                    "order_cost": medium_df["order_cost"],
                    "unit_cost": medium_df["unit_cost"],
                    "holding_rate": medium_df["holding_rate"],
                    "unit_volume": medium_df["unit_volume"],
                })
                st.dataframe(mapped.head(20), use_container_width=True, hide_index=True)
                if len(mapped) > 20:
                    st.caption(f"Showing first 20 of {len(mapped)} SKUs.")
                if st.button("Use this portfolio for optimization"):
                    items_df = mapped

    # ── CONSTRAINTS & RUN ─────────────────────────────────────────────────────
    if items_df is None:
        return

    err = _validate_items(items_df)
    if err:
        warn_card(err)
        return

    section_divider("Warehouse & Capital Constraints")
    col_vol, col_bud = st.columns(2)

    # Auto-estimate sensible defaults from unconstrained EOQ volumes
    import math
    est_vol = sum(
        math.sqrt((2 * row["demand"] * row["order_cost"]) /
                  (row["unit_cost"] * row["holding_rate"])) * row["unit_volume"]
        for _, row in items_df.iterrows()
    )
    est_budget = sum(
        math.sqrt((2 * row["demand"] * row["order_cost"]) /
                  (row["unit_cost"] * row["holding_rate"])) * row["unit_cost"]
        for _, row in items_df.iterrows()
    )

    max_volume = col_vol.number_input(
        "Max Warehouse Volume (m³)", min_value=0.1,
        value=round(est_vol * 0.85, 2), step=1.0, format="%.2f",
        help=f"Unconstrained optimal requires ~{est_vol:.1f} m³. Set below this to activate the constraint.",
    )
    max_budget = col_bud.number_input(
        "Max Working Capital (₹)", min_value=1.0,
        value=round(est_budget * 1.5, 0), step=10_000.0, format="%.0f",
        help=f"Unconstrained optimal requires ~₹{est_budget:,.0f}. Set below this to activate.",
    )

    if st.button("⚡ Run Portfolio Optimisation", use_container_width=False):
        with st.spinner("Running SLSQP constrained optimisation…"):
            try:
                solver = ConstrainedMultiItemEOQ(items_df.copy(), max_volume, max_budget)
                result = solver.optimize()
                st.session_state["opt_result"] = result
            except Exception as exc:
                st.error(f"Optimisation failed: {exc}")
                return

    if "opt_result" not in st.session_state or st.session_state["opt_result"] is None:
        info_card("Configure items and constraints above, then click Run to see results.", icon="👆")
        return

    r = st.session_state["opt_result"]

    # ── RESULTS ───────────────────────────────────────────────────────────────
    section_divider("Optimisation Results")

    status_color = "🟢" if r["status"] == "Unconstrained (Constraints satisfied naturally)" or "Optimal" in r.get("status","") else "🔴"
    st.markdown(
        f"**Status:** {status_color} `{r['status']}`  &nbsp;&nbsp; "
        f"**Total Annual Cost:** ₹{r['total_annual_cost']:,.0f}",
        unsafe_allow_html=True,
    )

    g1, g2 = st.columns(2)
    with g1:
        st.plotly_chart(
            make_gauge(r["capacity_used"], max_volume, "Warehouse Volume Used"),
            use_container_width=True,
        )
        st.markdown(
            f"<p style='text-align:center;color:#64748b;font-size:0.82rem;'>"
            f"{r['capacity_used']:.2f} m³ of {max_volume:.2f} m³ "
            f"({r['capacity_utilization_pct']:.1f}%)</p>",
            unsafe_allow_html=True,
        )
    with g2:
        st.plotly_chart(
            make_gauge(r["budget_used"], max_budget, "Working Capital Used"),
            use_container_width=True,
        )
        st.markdown(
            f"<p style='text-align:center;color:#64748b;font-size:0.82rem;'>"
            f"₹{r['budget_used']:,.0f} of ₹{max_budget:,.0f} "
            f"({r['budget_utilization_pct']:.1f}%)</p>",
            unsafe_allow_html=True,
        )

    section_divider("Item-Level Allocation")
    alloc = r["item_breakdown"].copy()
    alloc.columns = [c.replace("_", " ").title() for c in alloc.columns]
    if "Item Total Cost" in alloc.columns:
        alloc["Item Total Cost"] = alloc["Item Total Cost"].apply(lambda x: f"₹{x:,.0f}")
    if "Alloc Budget" in alloc.columns:
        alloc["Alloc Budget"] = alloc["Alloc Budget"].apply(lambda x: f"₹{x:,.0f}")
    if "Alloc Volume" in alloc.columns:
        alloc["Alloc Volume"] = alloc["Alloc Volume"].apply(lambda x: f"{x:.4f} m³")
    st.dataframe(alloc, use_container_width=True, hide_index=True)

    info_card(
        "SLSQP compresses order quantities proportionally until both volume and budget constraints "
        "are satisfied — items with lower holding cost absorption rates are squeezed less. "
        "The resulting total cost is provably optimal given the constraints.",
        icon="⚙️"
    )
