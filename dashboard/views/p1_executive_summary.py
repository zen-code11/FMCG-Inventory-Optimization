"""
Page 1 — Portfolio Executive Summary.
Displays headline KPIs, ABC Pareto curve, tier distribution, model heatmap,
and an interactive "Run Portfolio Simulation" panel.
"""

from __future__ import annotations

import streamlit as st
import pandas as pd

from utils.style import page_header, info_card, section_divider, COLORS
from utils.chart_builders import make_abc_pareto, make_tier_donut, make_abc_spend_bar, make_model_heatmap
from utils.data_manager import (
    generate_and_load,
    get_portfolio_kpis,
    run_portfolio_simulation,
    data_exists,
)


def render(df: pd.DataFrame) -> None:
    page_header(
        "📊", "Portfolio Executive Summary",
        "Segmented FMCG inventory — 4-tier shelf-life model across a 300-SKU synthetic portfolio.",
    )

    # ── Data generation gate ─────────────────────────────────────────────────
    if df.empty:
        st.markdown(
            """
            <div style="text-align:center;padding:3rem 1rem;
                        border:2px dashed rgba(20,184,166,0.3);border-radius:16px;
                        background:rgba(20,184,166,0.04);margin:2rem 0;">
                <p style="font-size:2.5rem;margin:0;">📂</p>
                <h3 style="color:#f1f5f9;margin:0.5rem 0;">No Portfolio Data Found</h3>
                <p style="color:#64748b;max-width:480px;margin:0 auto 1.5rem;">
                    The processed dataset hasn't been generated yet.
                    Click below to run the synthetic data generator and segmentation pipeline.
                </p>
            </div>
            """,
            unsafe_allow_html=True,
        )

        col_c, col_btn, col_c2 = st.columns([1, 2, 1])
        with col_btn:
            num_skus = st.number_input("Number of SKUs to generate", min_value=50, max_value=1000,
                                       value=300, step=50)
            if st.button("🚀 Generate Portfolio & Run Segmentation", use_container_width=True):
                with st.spinner("Generating synthetic FMCG portfolio…"):
                    new_df = generate_and_load(num_skus=int(num_skus))
                st.success(f"✅ Generated {len(new_df)} SKUs. Reload the page to continue.")
                st.rerun()
        return

    # ── KPI Metrics ──────────────────────────────────────────────────────────
    kpis = get_portfolio_kpis(df)

    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Total SKUs Managed", f"{kpis['total_skus']:,}")
    k2.metric("Total Annual Spend", kpis["annual_spend_fmt"])
    k3.metric("Class-A SKU Spend Share", f"{kpis['a_class_pct']}%",
              help="A-class items drive this % of total purchase spend.")
    k4.metric("Unique Models Deployed", f"{len(kpis['model_counts'])}",
              help="Number of distinct OR solver types in use across the portfolio.")

    section_divider("Portfolio Analytics")

    # ── Chart row 1: Pareto + Tier donut ─────────────────────────────────────
    c1, c2 = st.columns(2)
    with c1:
        st.plotly_chart(make_abc_pareto(df), use_container_width=True)
    with c2:
        st.plotly_chart(make_tier_donut(df), use_container_width=True)

    # ── Chart row 2: ABC spend bar + model heatmap ────────────────────────────
    c3, c4 = st.columns(2)
    with c3:
        st.plotly_chart(make_abc_spend_bar(df), use_container_width=True)
    with c4:
        if "assigned_model" in df.columns:
            st.plotly_chart(make_model_heatmap(df), use_container_width=True)

    section_divider("Model Assignment Summary")

    # ── Model coverage table ─────────────────────────────────────────────────
    if "assigned_model" in df.columns:
        model_df = (
            df.groupby("assigned_model")
              .agg(SKU_Count=("sku_id", "count"),
                   Avg_Demand=("demand", "mean"),
                   Total_Spend=("annual_spend", "sum") if "annual_spend" in df.columns
                               else ("demand", "count"))
              .reset_index()
              .rename(columns={"assigned_model": "Model", "SKU_Count": "SKUs",
                               "Avg_Demand": "Avg Annual Demand", "Total_Spend": "Portfolio Spend (₹)"})
        )
        if "Portfolio Spend (₹)" in model_df.columns and "annual_spend" in df.columns:
            model_df["Avg Annual Demand"] = model_df["Avg Annual Demand"].round(0).astype(int)
            model_df["Portfolio Spend (₹)"] = model_df["Portfolio Spend (₹)"].apply(
                lambda x: f"₹{x:,.0f}"
            )
        st.dataframe(model_df, use_container_width=True, hide_index=True)

    # ── Portfolio Simulation Panel ────────────────────────────────────────────
    section_divider("Portfolio ROI Simulation")

    info_card(
        "Compares the <b>Naive Baseline</b> (one-size-fits-all textbook EOQ) against the "
        "<b>Optimized Framework</b> (tier-specific solvers). Runtime: ~10–20 seconds.",
        icon="🔬"
    )

    if "sim_result" not in st.session_state:
        st.session_state["sim_result"] = None

    if st.button("▶ Run Full Portfolio Simulation", use_container_width=False):
        with st.spinner("Running simulation across all 300 SKUs…"):
            try:
                result = run_portfolio_simulation(df)
                st.session_state["sim_result"] = result
            except Exception as exc:
                st.error(f"Simulation failed: {exc}")

    if st.session_state.get("sim_result"):
        r = st.session_state["sim_result"]
        st.markdown("")
        s1, s2, s3, s4 = st.columns(4)
        s1.metric("Naive Baseline Cost", f"₹{r['baseline']:,.0f}")
        s2.metric("Optimized Cost", f"₹{r['optimized']:,.0f}")
        s3.metric("Annual Savings", f"₹{r['savings']:,.0f}", delta=f"-{r['savings_pct']}%",
                  delta_color="inverse")
        s4.metric("Cost Reduction", f"{r['savings_pct']}%")

        info_card(
            f"The segmented framework reduces projected annual inventory costs by "
            f"<b>{r['savings_pct']}%</b> — purely from smarter ordering decisions. "
            f"No capital investment required.",
            icon="🏆"
        )
