"""
DMart Inventory Optimization Dashboard — Entry Point
=====================================================
Responsibilities:
  1. Streamlit page config & global CSS
  2. Sidebar navigation (logo, nav items, metadata)
  3. Route the selected page to the correct render() function
  4. Load the portfolio DataFrame once (cached) and pass it to pages

Everything else lives in utils/ and pages/.
"""

from __future__ import annotations

import os
import sys

import streamlit as st

# ── Path bootstrap (must happen before any local imports) ────────────────────
_DASHBOARD_DIR = os.path.dirname(os.path.abspath(__file__))
_PROJECT_ROOT = os.path.abspath(os.path.join(_DASHBOARD_DIR, ".."))

for _p in (_DASHBOARD_DIR, _PROJECT_ROOT):
    if _p not in sys.path:
        sys.path.insert(0, _p)

# ── Page config (must be the very first Streamlit call) ──────────────────────
st.set_page_config(
    page_title="DMart Inventory Optimization",
    page_icon="🛒",
    layout="wide",
    initial_sidebar_state="expanded",
    menu_items={
        "Get Help": "https://github.com/",
        "About": "DMart Inventory Optimization — Built with Python & Streamlit",
    },
)

# ── Apply global CSS theme ────────────────────────────────────────────────────
from utils.style import apply_global_styles  # noqa: E402
apply_global_styles()

# ── Load portfolio data (cached across page navigations) ─────────────────────
from utils.data_manager import load_portfolio  # noqa: E402
df = load_portfolio()

# ── Import page render functions ──────────────────────────────────────────────
from views.p1_executive_summary  import render as render_p1  # noqa: E402
from views.p2_quantity_discounts import render as render_p2  # noqa: E402
from views.p3_epq                import render as render_p3  # noqa: E402
from views.p4_planned_shortages  import render as render_p4  # noqa: E402
from views.p5_lot_sizing         import render as render_p5  # noqa: E402
from views.p6_rop_safety_stock   import render as render_p6  # noqa: E402
from views.p7_newsvendor         import render as render_p7  # noqa: E402
from views.p8_portfolio_optimizer import render as render_p8  # noqa: E402

# ── Navigation registry ───────────────────────────────────────────────────────
PAGES = {
    "📊 Executive Summary":           render_p1,
    "📦 Long Shelf-Life (Discounts)": render_p2,
    "🏭 In-House (EPQ)":              render_p3,
    "❄️ Short Shelf-Life (Shortages)": render_p4,
    "📈 Seasonal (Lot Sizing)":        render_p5,
    "⏱️ ROP & Safety Stock":          render_p6,
    "🍞 Ultra-Perishables (Newsvendor)": render_p7,
    "🏗️ Portfolio Optimizer":          render_p8,
}

# ── Sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    # Logo / brand
    st.markdown(
        """
        <div style="padding:1rem 0 0.5rem;text-align:center;">
            <p style="font-size:2rem;margin:0;">🛒</p>
            <p style="color:#14b8a6;font-weight:800;font-size:1.1rem;letter-spacing:-0.3px;margin:0;">
                DMart Inventory<br>Optimization
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown(
        "<p style='color:#64748b;font-size:0.7rem;font-weight:600;letter-spacing:0.1em;"
        "text-transform:uppercase;margin:1rem 0 0.4rem;'>Navigation</p>",
        unsafe_allow_html=True,
    )

    selected_page = st.radio(
        label="Go to",
        options=list(PAGES.keys()),
        label_visibility="collapsed",
    )

    st.markdown("<hr>", unsafe_allow_html=True)

    # Data status badge
    data_status = "🟢 Portfolio Loaded" if not df.empty else "🔴 No Data — See Pg 1"
    st.markdown(
        f"<p style='color:#64748b;font-size:0.75rem;text-align:center;'>{data_status}</p>",
        unsafe_allow_html=True,
    )
    if not df.empty:
        st.markdown(
            f"<p style='color:#64748b;font-size:0.72rem;text-align:center;'>"
            f"{len(df)} SKUs · {df['shelf_life_tier'].nunique()} tiers</p>",
            unsafe_allow_html=True,
        )

    st.markdown(
        """
        <div style="margin-top:1.5rem;padding:0.75rem;background:rgba(20,184,166,0.06);
                    border-radius:8px;border:1px solid rgba(20,184,166,0.15);">
            <p style="color:#64748b;font-size:0.72rem;text-align:center;margin:0;">
                Built by<br>
                <span style="color:#14b8a6;font-weight:600;">
                    Sai Shashank Reddy Puchala
                </span><br>
                <span style="color:#334155;font-size:0.65rem;">
                    Supply Chain · Operations Research
                </span>
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

# ── Route to selected page ────────────────────────────────────────────────────
PAGES[selected_page](df)