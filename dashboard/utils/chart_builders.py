"""
Plotly figure factory functions used by all dashboard pages.
Every function returns a go.Figure configured with the shared dark theme.
"""

from __future__ import annotations

import math
from typing import Optional

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from scipy.stats import norm

from utils.style import CHART_COLORS, CHART_LAYOUT, COLORS

# Convenience: merge caller kwargs into the base layout
def _layout(**kw) -> dict:
    return {**CHART_LAYOUT, **kw}


# ─────────────────────────────────────────────────────────────────────────────
# EXECUTIVE SUMMARY CHARTS
# ─────────────────────────────────────────────────────────────────────────────

def make_abc_pareto(df: pd.DataFrame) -> go.Figure:
    """Pareto chart: SKU cumulative spend curve with ABC class bands."""
    work = df.copy()
    if "annual_spend" not in work.columns:
        work["annual_spend"] = work["demand"] * work["unit_cost"]
    work = work.sort_values("annual_spend", ascending=False).reset_index(drop=True)
    total = work["annual_spend"].sum()
    work["cum_pct"] = work["annual_spend"].cumsum() / total * 100
    work["sku_pct"] = (work.index + 1) / len(work) * 100

    fig = go.Figure()

    # Shade ABC bands
    for band, x0, x1, colour in [
        ("A (80%)", 0, work[work["cum_pct"] <= 80]["sku_pct"].max() if not work[work["cum_pct"] <= 80].empty else 20, "rgba(20,184,166,0.06)"),
        ("B (15%)", work[work["cum_pct"] <= 80]["sku_pct"].max() if not work[work["cum_pct"] <= 80].empty else 20,
                   work[work["cum_pct"] <= 95]["sku_pct"].max() if not work[work["cum_pct"] <= 95].empty else 50, "rgba(245,158,11,0.06)"),
        ("C (5%)",  work[work["cum_pct"] <= 95]["sku_pct"].max() if not work[work["cum_pct"] <= 95].empty else 50, 100, "rgba(244,63,94,0.06)"),
    ]:
        fig.add_vrect(x0=x0, x1=x1, fillcolor=colour, line_width=0, annotation_text=band,
                      annotation_position="top left",
                      annotation_font=dict(color=COLORS["text_muted"], size=10))

    # Cumulative spend line
    fig.add_trace(go.Scatter(
        x=work["sku_pct"], y=work["cum_pct"],
        mode="lines", name="Cumulative Spend",
        line=dict(color=COLORS["teal"], width=2.5),
        fill="tozeroy", fillcolor="rgba(20,184,166,0.06)",
        hovertemplate="Top %{x:.1f}% of SKUs → %{y:.1f}% of spend<extra></extra>",
    ))

    # 80 / 95 reference lines
    for y_val, label, col in [(80, "80%", COLORS["amber"]), (95, "95%", COLORS["coral"])]:
        fig.add_hline(y=y_val, line=dict(color=col, dash="dot", width=1.2),
                      annotation_text=label, annotation_position="right",
                      annotation_font=dict(color=col, size=10))

    fig.update_layout(**_layout(
        title=dict(text="ABC Pareto Curve — Cumulative Spend", font=dict(size=14)),
        xaxis=dict(title="% of SKUs (ranked by spend)", ticksuffix="%", gridcolor="rgba(255,255,255,0.04)"),
        yaxis=dict(title="Cumulative % of Total Spend", ticksuffix="%", gridcolor="rgba(255,255,255,0.04)"),
        showlegend=False,
    ))
    return fig


def make_tier_donut(df: pd.DataFrame) -> go.Figure:
    """Donut chart of SKU count by shelf-life tier."""
    counts = df["shelf_life_tier"].value_counts().reset_index()
    counts.columns = ["Tier", "Count"]
    # Friendly labels
    label_map = {
        "Long_Shelf_Life": "Long Shelf-Life",
        "Medium_Shelf_Life": "Medium Shelf-Life",
        "Short_Shelf_Life": "Short Shelf-Life",
        "In_House_Manufactured": "In-House Mfg.",
    }
    counts["Tier"] = counts["Tier"].map(label_map).fillna(counts["Tier"])

    fig = go.Figure(go.Pie(
        labels=counts["Tier"],
        values=counts["Count"],
        hole=0.52,
        marker=dict(colors=CHART_COLORS, line=dict(color=COLORS["bg_dark"], width=2)),
        textinfo="label+percent",
        textfont=dict(size=11),
        hovertemplate="%{label}<br>SKUs: %{value}<br>Share: %{percent}<extra></extra>",
    ))
    fig.update_layout(**_layout(
        title=dict(text="SKU Distribution by Tier", font=dict(size=14)),
        showlegend=False,
    ))
    return fig


def make_abc_spend_bar(df: pd.DataFrame) -> go.Figure:
    """Grouped bar: SKU count and total spend by ABC class."""
    work = df.copy()
    if "annual_spend" not in work.columns:
        work["annual_spend"] = work["demand"] * work["unit_cost"]
    abc = work.groupby("abc_class").agg(SKUs=("sku_id", "count"), Spend=("annual_spend", "sum")).reset_index()
    abc = abc.sort_values("abc_class")

    fig = go.Figure()
    fig.add_trace(go.Bar(
        name="Annual Spend (₹)",
        x=abc["abc_class"], y=abc["Spend"],
        marker_color=[COLORS["teal"], COLORS["amber"], COLORS["coral"]],
        yaxis="y",
        text=[f"₹{v/1e6:.1f}M" for v in abc["Spend"]],
        textposition="outside",
        hovertemplate="Class %{x}<br>Total Spend: ₹%{y:,.0f}<extra></extra>",
    ))
    fig.add_trace(go.Scatter(
        name="# SKUs",
        x=abc["abc_class"], y=abc["SKUs"],
        mode="lines+markers+text",
        line=dict(color=COLORS["violet"], width=2),
        marker=dict(size=8, color=COLORS["violet"]),
        yaxis="y2",
        text=abc["SKUs"].astype(str),
        textposition="top center",
        hovertemplate="Class %{x}<br>SKU Count: %{y}<extra></extra>",
    ))
    fig.update_layout(**_layout(
        title=dict(text="ABC Class — Spend & SKU Count", font=dict(size=14)),
        xaxis=dict(title="ABC Class"),
        yaxis=dict(title="Annual Spend (₹)", gridcolor="rgba(255,255,255,0.04)"),
        yaxis2=dict(title="# SKUs", overlaying="y", side="right", gridcolor="rgba(0,0,0,0)"),
        barmode="group",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
    ))
    return fig


def make_model_heatmap(df: pd.DataFrame) -> go.Figure:
    """Heatmap of SKU count by ABC class × assigned model."""
    if "assigned_model" not in df.columns:
        return go.Figure()
    pivot = df.groupby(["abc_class", "assigned_model"]).size().unstack(fill_value=0)
    fig = go.Figure(go.Heatmap(
        z=pivot.values,
        x=[c.replace("_", " ") for c in pivot.columns],
        y=pivot.index.tolist(),
        colorscale=[[0, COLORS["bg_card"]], [0.5, "rgba(20,184,166,0.4)"], [1, COLORS["teal"]]],
        text=pivot.values, texttemplate="%{text}",
        hovertemplate="ABC: %{y}<br>Model: %{x}<br>SKUs: %{z}<extra></extra>",
        showscale=False,
    ))
    fig.update_layout(**_layout(
        title=dict(text="Model Assignment Heatmap (SKU Count)", font=dict(size=14)),
        xaxis=dict(title="Assigned Model", tickangle=-20),
        yaxis=dict(title="ABC Class"),
        margin=dict(l=60, r=16, t=48, b=70),
    ))
    return fig


# ─────────────────────────────────────────────────────────────────────────────
# QUANTITY DISCOUNTS (Page 2)
# ─────────────────────────────────────────────────────────────────────────────

def make_discount_cost_comparison(tier_df: pd.DataFrame) -> go.Figure:
    """
    Grouped bar comparing Total Cost, Purchase Cost, Ordering Cost, Holding Cost
    across discount tiers.
    """
    fig = go.Figure()
    components = [
        ("Purchase Cost", COLORS["teal"]),
        ("Ordering Cost", COLORS["amber"]),
        ("Holding Cost", COLORS["violet"]),
    ]
    x_labels = [f"Tier @ ₹{row['Tier Price']}" for _, row in tier_df.iterrows()]
    for col, colour in components:
        if col in tier_df.columns:
            fig.add_trace(go.Bar(
                name=col, x=x_labels, y=tier_df[col],
                marker_color=colour,
                hovertemplate=f"<b>{col}</b><br>₹%{{y:,.0f}}<extra></extra>",
            ))
    # Total line
    if "Total Cost" in tier_df.columns:
        fig.add_trace(go.Scatter(
            name="Total Cost", x=x_labels, y=tier_df["Total Cost"],
            mode="lines+markers",
            line=dict(color=COLORS["coral"], width=2.5, dash="dot"),
            marker=dict(size=9, color=COLORS["coral"]),
            hovertemplate="<b>Total Cost</b><br>₹%{y:,.0f}<extra></extra>",
        ))
    fig.update_layout(**_layout(
        title=dict(text="Cost Breakdown Across Discount Tiers", font=dict(size=14)),
        barmode="stack",
        xaxis=dict(title="Discount Tier"),
        yaxis=dict(title="Annual Cost (₹)", gridcolor="rgba(255,255,255,0.04)"),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
    ))
    return fig


def make_demand_sensitivity(demand_range: list[int], tiers: list[dict], order_cost: float, holding_rate: float) -> go.Figure:
    """Line chart: optimal total cost vs annual demand across the given range."""
    import sys, os
    _root = os.path.abspath(os.path.join(os.path.dirname(__file__), "../.."))
    if _root not in sys.path:
        sys.path.insert(0, _root)
    from inventory_models.eoq import QuantityDiscountEOQ

    costs, qtys = [], []
    for d in demand_range:
        solver = QuantityDiscountEOQ(max(1, d), order_cost, holding_rate)
        r = solver.calculate_optimal_order(tiers)
        costs.append(r["minimum_total_cost"])
        qtys.append(r["optimal_quantity"])

    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=demand_range, y=costs, mode="lines",
        name="Min Total Cost", line=dict(color=COLORS["teal"], width=2.5),
        hovertemplate="Demand: %{x:,}<br>Cost: ₹%{y:,.0f}<extra></extra>",
    ))
    fig.add_trace(go.Scatter(
        x=demand_range, y=qtys, mode="lines",
        name="Optimal Qty", line=dict(color=COLORS["amber"], width=2, dash="dash"),
        yaxis="y2",
        hovertemplate="Demand: %{x:,}<br>Optimal Q*: %{y:,}<extra></extra>",
    ))
    fig.update_layout(**_layout(
        title=dict(text="Sensitivity: Annual Demand vs Optimal Cost & Order Qty", font=dict(size=14)),
        xaxis=dict(title="Annual Demand (units)", gridcolor="rgba(255,255,255,0.04)"),
        yaxis=dict(title="Min Total Cost (₹)", gridcolor="rgba(255,255,255,0.04)"),
        yaxis2=dict(title="Optimal Order Qty", overlaying="y", side="right", gridcolor="rgba(0,0,0,0)"),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
    ))
    return fig


# ─────────────────────────────────────────────────────────────────────────────
# EPQ (Page 3)
# ─────────────────────────────────────────────────────────────────────────────

def make_epq_sawtooth(res: dict, D: float, P: float) -> go.Figure:
    """Production cycle sawtooth showing inventory level over two full cycles."""
    cycle_days = res["cycle_time_days"]
    prod_days = res["production_uptime_days"]
    depl_days = res["pure_depletion_days"]
    i_max = res["max_inventory_level"]

    # Build two cycles for visual clarity
    t, inv = [0.0], [0.0]
    for cycle in range(2):
        base = cycle * cycle_days
        # Build-up phase
        t.extend([base + prod_days, base + prod_days])
        inv.extend([i_max, i_max])
        # Depletion phase
        t.extend([base + cycle_days, base + cycle_days])
        inv.extend([0.0, 0.0])

    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=t, y=inv, mode="lines", name="Inventory Level",
        line=dict(color=COLORS["teal"], width=2.5),
        fill="tozeroy", fillcolor="rgba(20,184,166,0.08)",
        hovertemplate="Day %{x:.1f}: %{y:.0f} units<extra></extra>",
    ))
    # Imax annotation
    fig.add_hline(y=i_max, line=dict(color=COLORS["amber"], dash="dot", width=1.2),
                  annotation_text=f"I_max = {i_max:,}", annotation_position="right",
                  annotation_font=dict(color=COLORS["amber"], size=10))
    # Production / depletion bands for cycle 1
    fig.add_vrect(x0=0, x1=prod_days, fillcolor="rgba(20,184,166,0.06)", line_width=0,
                  annotation_text="Production ↑", annotation_position="top left",
                  annotation_font=dict(size=10, color=COLORS["teal"]))
    fig.add_vrect(x0=prod_days, x1=cycle_days, fillcolor="rgba(245,158,11,0.04)", line_width=0,
                  annotation_text="Depletion ↓", annotation_position="top right",
                  annotation_font=dict(size=10, color=COLORS["amber"]))

    fig.update_layout(**_layout(
        title=dict(text="EPQ Production Cycle — Inventory Level Over Time", font=dict(size=14)),
        xaxis=dict(title="Days", gridcolor="rgba(255,255,255,0.04)"),
        yaxis=dict(title="Inventory Level (units)", gridcolor="rgba(255,255,255,0.04)"),
        showlegend=False,
    ))
    return fig


def make_epq_cost_donut(res: dict) -> go.Figure:
    """Pie showing setup vs holding cost split for EPQ."""
    fig = go.Figure(go.Pie(
        labels=["Setup Cost", "Holding Cost"],
        values=[res["annual_setup_cost"], res["annual_holding_cost"]],
        hole=0.5,
        marker=dict(colors=[COLORS["teal"], COLORS["amber"]], line=dict(color=COLORS["bg_dark"], width=2)),
        textinfo="label+percent",
        hovertemplate="%{label}<br>₹%{value:,.0f}<extra></extra>",
    ))
    fig.update_layout(**_layout(
        title=dict(text="Annual Cost Split", font=dict(size=14)), showlegend=False,
    ))
    return fig


# ─────────────────────────────────────────────────────────────────────────────
# PLANNED SHORTAGES (Page 4)
# ─────────────────────────────────────────────────────────────────────────────

def make_shortage_cycle(res: dict) -> go.Figure:
    """Inventory cycle diagram for EOQ with planned shortages."""
    q = res["optimal_order_quantity"]
    s = res["max_planned_shortage"]
    i_max = res["max_inventory_level"]
    in_stock = res["days_in_stock"]
    in_short = res["days_in_shortage"]
    cycle = res["cycle_time_days"]

    # Two cycles
    t = [0, in_stock, in_stock, cycle, cycle, cycle + in_stock,
         cycle + in_stock, 2 * cycle]
    inv = [i_max, 0, -s, 0, i_max, 0, -s, 0]

    fig = go.Figure()
    # Positive stock area
    t_pos = [0, in_stock, in_stock, cycle, cycle, cycle + in_stock]
    inv_pos = [i_max, 0, 0, 0, i_max, 0]
    fig.add_trace(go.Scatter(
        x=t_pos, y=inv_pos, fill="tozeroy",
        fillcolor="rgba(20,184,166,0.1)", line=dict(color=COLORS["teal"], width=0),
        showlegend=False, hoverinfo="skip",
    ))
    # Shortage area
    t_neg = [in_stock, cycle, cycle + in_stock, 2 * cycle]
    inv_neg = [0, -s, 0, -s]
    fig.add_trace(go.Scatter(
        x=t_neg, y=inv_neg, fill="tozeroy",
        fillcolor="rgba(244,63,94,0.1)", line=dict(color=COLORS["coral"], width=0),
        showlegend=False, hoverinfo="skip",
    ))
    # Main line
    fig.add_trace(go.Scatter(
        x=t, y=inv, mode="lines", name="Inventory",
        line=dict(color=COLORS["teal"], width=2.5),
        hovertemplate="Day %{x:.1f}: %{y:.0f} units<extra></extra>",
    ))
    fig.add_hline(y=0, line=dict(color="rgba(255,255,255,0.2)", width=1))
    fig.add_hline(y=-s, line=dict(color=COLORS["coral"], dash="dot", width=1),
                  annotation_text=f"S* = {s}", annotation_font=dict(color=COLORS["coral"], size=10))
    fig.add_hline(y=i_max, line=dict(color=COLORS["teal"], dash="dot", width=1),
                  annotation_text=f"I_max = {i_max}", annotation_font=dict(color=COLORS["teal"], size=10))

    fig.update_layout(**_layout(
        title=dict(text="Planned Shortage Cycle Diagram", font=dict(size=14)),
        xaxis=dict(title="Days", gridcolor="rgba(255,255,255,0.04)"),
        yaxis=dict(title="Inventory Level (units)", gridcolor="rgba(255,255,255,0.04)"),
        showlegend=False,
    ))
    return fig


def make_shortage_cost_pie(res: dict) -> go.Figure:
    """Pie chart of annual cost components for planned shortage model."""
    fig = go.Figure(go.Pie(
        labels=["Ordering", "Holding", "Shortage Penalty"],
        values=[res["annual_ordering_cost"], res["annual_holding_cost"], res["annual_shortage_cost"]],
        hole=0.5,
        marker=dict(colors=[COLORS["teal"], COLORS["amber"], COLORS["coral"]],
                    line=dict(color=COLORS["bg_dark"], width=2)),
        textinfo="label+percent",
        hovertemplate="%{label}: ₹%{value:,.0f}<extra></extra>",
    ))
    fig.update_layout(**_layout(
        title=dict(text="Cost Component Breakdown", font=dict(size=14)), showlegend=False,
    ))
    return fig


def make_shortage_sensitivity(D: float, Co: float, h: float, shortage_range: list[float]) -> go.Figure:
    """Line chart: how Q* and S* respond to shortage cost changes."""
    import sys, os
    _root = os.path.abspath(os.path.join(os.path.dirname(__file__), "../.."))
    if _root not in sys.path:
        sys.path.insert(0, _root)
    from inventory_models.eoq_shortages import EOQPlannedShortages

    cold = h * 0.6
    spoil = h * 0.4
    qs, ss = [], []
    for cs in shortage_range:
        r = EOQPlannedShortages(D, Co, cold, spoil, cs).calculate_optimal_policy()
        qs.append(r["optimal_order_quantity"])
        ss.append(r["max_planned_shortage"])

    fig = go.Figure()
    fig.add_trace(go.Scatter(x=shortage_range, y=qs, mode="lines", name="Q* (Order Qty)",
                             line=dict(color=COLORS["teal"], width=2.5),
                             hovertemplate="Cs=₹%{x}<br>Q*=%{y:,}<extra></extra>"))
    fig.add_trace(go.Scatter(x=shortage_range, y=ss, mode="lines", name="S* (Max Shortage)",
                             line=dict(color=COLORS["coral"], width=2.5, dash="dash"),
                             hovertemplate="Cs=₹%{x}<br>S*=%{y:,}<extra></extra>"))
    fig.update_layout(**_layout(
        title=dict(text="Sensitivity: Shortage Penalty → Q* and S*", font=dict(size=14)),
        xaxis=dict(title="Shortage Cost per Unit (₹)", gridcolor="rgba(255,255,255,0.04)"),
        yaxis=dict(title="Units", gridcolor="rgba(255,255,255,0.04)"),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
    ))
    return fig


# ─────────────────────────────────────────────────────────────────────────────
# LOT SIZING (Page 5)
# ─────────────────────────────────────────────────────────────────────────────

def make_lot_sizing_schedule(forecast: list[int], policies: dict) -> go.Figure:
    """
    Grouped bar chart showing which periods receive orders under each policy,
    with a demand overlay line.
    """
    periods = [f"Period {i+1}" for i in range(len(forecast))]
    colors = {"L4L": COLORS["teal"], "POQ": COLORS["amber"], "Silver-Meal": COLORS["violet"]}
    fig = go.Figure()
    for label, color in colors.items():
        if label in policies:
            fig.add_trace(go.Bar(
                name=label, x=periods, y=policies[label],
                marker_color=color, opacity=0.8,
                hovertemplate=f"<b>{label}</b><br>Period: %{{x}}<br>Order: %{{y:,}} units<extra></extra>",
            ))
    # Demand line
    fig.add_trace(go.Scatter(
        x=periods, y=forecast, mode="lines+markers", name="Actual Demand",
        line=dict(color=COLORS["coral"], width=2, dash="dot"),
        marker=dict(size=7, color=COLORS["coral"]),
        hovertemplate="Demand: %{y:,} units<extra></extra>",
    ))
    fig.update_layout(**_layout(
        title=dict(text="Order Schedule: Policy Comparison", font=dict(size=14)),
        barmode="group",
        xaxis=dict(title="Period"),
        yaxis=dict(title="Units", gridcolor="rgba(255,255,255,0.04)"),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
    ))
    return fig


# ─────────────────────────────────────────────────────────────────────────────
# ROP & SAFETY STOCK (Page 6)
# ─────────────────────────────────────────────────────────────────────────────

def make_rop_stack_bar(res: dict) -> go.Figure:
    """Stacked bar: expected LT demand + safety stock = ROP."""
    fig = go.Figure()
    fig.add_trace(go.Bar(
        name="Expected LT Demand", x=["Reorder Point"], y=[res["expected_lt_demand"]],
        marker_color=COLORS["teal"], text=[f"{res['expected_lt_demand']:,}"],
        textposition="inside", insidetextanchor="middle",
    ))
    fig.add_trace(go.Bar(
        name="Safety Stock Buffer", x=["Reorder Point"], y=[res["safety_stock"]],
        marker_color=COLORS["amber"], text=[f"{res['safety_stock']:,}"],
        textposition="inside", insidetextanchor="middle",
    ))
    fig.add_hline(
        y=res["reorder_point"],
        line=dict(color=COLORS["coral"], dash="dash", width=1.5),
        annotation_text=f"ROP = {res['reorder_point']:,}",
        annotation_font=dict(color=COLORS["coral"]),
    )
    fig.update_layout(**_layout(
        title=dict(text="Reorder Point Decomposition", font=dict(size=14)),
        barmode="stack",
        xaxis=dict(showticklabels=False),
        yaxis=dict(title="Units", gridcolor="rgba(255,255,255,0.04)"),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
    ))
    return fig


def make_inventory_simulation(d_mean: float, d_std: float, lt_mean: float,
                               order_qty: float, rop: float, safety_stock: float,
                               n_cycles: int = 8) -> go.Figure:
    """
    Simulate n_cycles of inventory position to visualise the (Q,R) policy.
    Uses normally distributed demand draws.
    """
    rng = np.random.default_rng(seed=42)
    t, inv = [0.0], [order_qty + safety_stock]
    current = order_qty + safety_stock
    day = 0

    for _ in range(n_cycles):
        # Deplete until ROP
        while current > rop and day < n_cycles * 60:
            daily_demand = max(0, rng.normal(d_mean, d_std))
            current = max(0, current - daily_demand)
            day += 1
            t.append(float(day))
            inv.append(float(current))
        # Lead time delay
        lt = max(1, round(rng.normal(lt_mean, max(0.1, lt_mean * 0.1))))
        for _ in range(int(lt)):
            daily_demand = max(0, rng.normal(d_mean, d_std))
            current = max(0, current - daily_demand)
            day += 1
            t.append(float(day))
            inv.append(float(current))
        # Order arrives
        current += order_qty
        t.append(float(day))
        inv.append(float(current))

    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=t, y=inv, mode="lines", name="Inventory Level",
        line=dict(color=COLORS["teal"], width=2),
        fill="tozeroy", fillcolor="rgba(20,184,166,0.06)",
        hovertemplate="Day %{x:.0f}: %{y:.0f} units<extra></extra>",
    ))
    fig.add_hline(y=rop, line=dict(color=COLORS["coral"], dash="dot", width=1.5),
                  annotation_text=f"ROP = {rop:,}", annotation_font=dict(color=COLORS["coral"], size=10))
    fig.add_hline(y=safety_stock, line=dict(color=COLORS["amber"], dash="dot", width=1),
                  annotation_text=f"SS = {safety_stock:,}", annotation_font=dict(color=COLORS["amber"], size=10))
    fig.update_layout(**_layout(
        title=dict(text="Simulated Inventory Position Over Time", font=dict(size=14)),
        xaxis=dict(title="Days", gridcolor="rgba(255,255,255,0.04)"),
        yaxis=dict(title="Inventory Level (units)", gridcolor="rgba(255,255,255,0.04)"),
        showlegend=False,
    ))
    return fig


# ─────────────────────────────────────────────────────────────────────────────
# NEWSVENDOR (Page 7)
# ─────────────────────────────────────────────────────────────────────────────

def make_demand_distribution(mu: float, sigma: float, q_star: float) -> go.Figure:
    """Normal demand distribution with Q* marker and fill areas."""
    x = np.linspace(mu - 4 * sigma, mu + 4 * sigma, 600)
    y = norm.pdf(x, mu, sigma)

    fig = go.Figure()
    # Underage (selling out) area
    x_under = x[x <= q_star]
    y_under = norm.pdf(x_under, mu, sigma)
    fig.add_trace(go.Scatter(
        x=np.append(x_under, x_under[-1]), y=np.append(y_under, 0),
        fill="tozeroy", fillcolor="rgba(20,184,166,0.12)",
        line=dict(width=0), showlegend=False, hoverinfo="skip",
    ))
    # Overage (waste) area
    x_over = x[x >= q_star]
    y_over = norm.pdf(x_over, mu, sigma)
    fig.add_trace(go.Scatter(
        x=np.append(x_over[0], x_over), y=np.append(0, y_over),
        fill="tozeroy", fillcolor="rgba(244,63,94,0.1)",
        line=dict(width=0), showlegend=False, hoverinfo="skip",
    ))
    # Main distribution curve
    fig.add_trace(go.Scatter(
        x=x, y=y, mode="lines", name="Demand Distribution",
        line=dict(color=COLORS["teal"], width=2.5),
        hovertemplate="Demand: %{x:.0f}<br>Probability: %{y:.4f}<extra></extra>",
    ))
    fig.add_vline(x=mu, line=dict(color=COLORS["text_muted"], dash="dash", width=1),
                  annotation_text=f"μ = {mu:.0f}", annotation_font=dict(color=COLORS["text_muted"], size=10))
    fig.add_vline(x=q_star, line=dict(color=COLORS["green"], width=2),
                  annotation_text=f"Q* = {q_star:.0f}", annotation_position="top right",
                  annotation_font=dict(color=COLORS["green"], size=11))
    fig.update_layout(**_layout(
        title=dict(text="Demand Distribution & Optimal Stocking Quantity", font=dict(size=14)),
        xaxis=dict(title="Daily Demand (units)", gridcolor="rgba(255,255,255,0.04)"),
        yaxis=dict(title="Probability Density", gridcolor="rgba(255,255,255,0.04)"),
        showlegend=False,
    ))
    return fig


def make_profit_surface(mu: float, sigma: float, selling_price: float,
                        unit_cost: float, salvage_value: float) -> go.Figure:
    """Expected profit as a function of stocking quantity Q."""
    import sys, os
    _root = os.path.abspath(os.path.join(os.path.dirname(__file__), "../.."))
    if _root not in sys.path:
        sys.path.insert(0, _root)
    from inventory_models.newsvendor import NewsvendorModel

    q_range = np.linspace(max(1, mu - 3 * sigma), mu + 3 * sigma, 200)
    profits = []
    for q in q_range:
        Cu = selling_price - unit_cost
        Co = unit_cost - salvage_value
        z = (q - mu) / sigma
        leftover = (q - mu) * norm.cdf(z) + sigma * norm.pdf(z)
        sales = q - leftover
        profit = sales * selling_price + leftover * salvage_value - q * unit_cost
        profits.append(profit)

    solver = NewsvendorModel(mu, sigma, selling_price, unit_cost, salvage_value)
    res = solver.calculate_optimal_stock()
    q_star = res["optimal_quantity"]

    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=q_range, y=profits, mode="lines", name="Expected Profit",
        line=dict(color=COLORS["teal"], width=2.5),
        fill="tozeroy", fillcolor="rgba(20,184,166,0.06)",
        hovertemplate="Q = %{x:.0f}<br>Expected Profit: ₹%{y:,.0f}<extra></extra>",
    ))
    fig.add_vline(x=q_star, line=dict(color=COLORS["green"], width=2),
                  annotation_text=f"Q* = {q_star}", annotation_position="top right",
                  annotation_font=dict(color=COLORS["green"], size=11))
    fig.update_layout(**_layout(
        title=dict(text="Expected Profit Surface vs. Stocking Quantity", font=dict(size=14)),
        xaxis=dict(title="Stocking Quantity (Q)", gridcolor="rgba(255,255,255,0.04)"),
        yaxis=dict(title="Expected Daily Profit (₹)", gridcolor="rgba(255,255,255,0.04)"),
        showlegend=False,
    ))
    return fig


# ─────────────────────────────────────────────────────────────────────────────
# PORTFOLIO OPTIMIZER (Page 8)
# ─────────────────────────────────────────────────────────────────────────────

def make_gauge(value: float, max_val: float, title: str, unit: str = "%") -> go.Figure:
    """Gauge chart for resource utilisation (volume / budget)."""
    pct = min(100, (value / max_val) * 100) if max_val > 0 else 0
    color = COLORS["green"] if pct < 70 else COLORS["amber"] if pct < 90 else COLORS["coral"]

    fig = go.Figure(go.Indicator(
        mode="gauge+number+delta",
        value=pct,
        number=dict(suffix="%", font=dict(size=28, color=color)),
        delta=dict(reference=100, valueformat=".1f", suffix="%"),
        title=dict(text=f"<b>{title}</b>", font=dict(size=13, color=COLORS["text_secondary"])),
        gauge=dict(
            axis=dict(range=[0, 100], tickwidth=1, tickcolor=COLORS["text_muted"],
                      tickfont=dict(size=9, color=COLORS["text_muted"])),
            bar=dict(color=color),
            bgcolor=COLORS["bg_card"],
            borderwidth=0,
            steps=[
                dict(range=[0, 70], color="rgba(34,197,94,0.08)"),
                dict(range=[70, 90], color="rgba(245,158,11,0.08)"),
                dict(range=[90, 100], color="rgba(244,63,94,0.08)"),
            ],
            threshold=dict(line=dict(color=COLORS["coral"], width=2), thickness=0.75, value=90),
        ),
    ))
    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Inter, sans-serif"),
        margin=dict(l=20, r=20, t=40, b=10),
        height=200,
    )
    return fig
