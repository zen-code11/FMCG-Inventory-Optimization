"""
Global theme, CSS injection, and UI helper components for the DMart dashboard.
All color tokens and chart defaults are defined here to ensure visual consistency.
"""

import streamlit as st

# ─────────────────────────────────────────────
# DESIGN TOKENS
# ─────────────────────────────────────────────
COLORS = {
    "bg_dark":        "#0f172a",
    "bg_card":        "#1e293b",
    "bg_card_alt":    "#162032",
    "teal":           "#14b8a6",
    "teal_light":     "#5eead4",
    "teal_dim":       "rgba(20,184,166,0.15)",
    "amber":          "#f59e0b",
    "coral":          "#f43f5e",
    "violet":         "#8b5cf6",
    "blue":           "#3b82f6",
    "green":          "#22c55e",
    "text_primary":   "#f1f5f9",
    "text_secondary": "#cbd5e1",
    "text_muted":     "#64748b",
    "border":         "rgba(20,184,166,0.22)",
    "border_hover":   "rgba(20,184,166,0.5)",
}

# Ordered palette used across all charts
CHART_COLORS = [
    COLORS["teal"], COLORS["amber"], COLORS["coral"],
    COLORS["violet"], COLORS["blue"], COLORS["green"],
]

# Shared Plotly layout defaults
CHART_LAYOUT = dict(
    template="plotly_dark",
    paper_bgcolor="rgba(0,0,0,0)",
    plot_bgcolor="rgba(15,23,42,0.4)",
    font=dict(family="Inter, sans-serif", color=COLORS["text_primary"], size=12),
    margin=dict(l=16, r=16, t=36, b=16),
    legend=dict(
        bgcolor="rgba(30,41,59,0.85)",
        bordercolor=COLORS["border"],
        borderwidth=1,
        font=dict(size=11),
    ),
    hoverlabel=dict(
        bgcolor=COLORS["bg_card"],
        bordercolor=COLORS["teal"],
        font=dict(family="Inter, sans-serif", size=12),
    ),
)


# ─────────────────────────────────────────────
# CSS INJECTION
# ─────────────────────────────────────────────
_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&display=swap');

/* ── Global ── */
html, body, [class*="css"] { font-family: 'Inter', sans-serif !important; }

.stApp {
    background: linear-gradient(160deg, #0a1628 0%, #0f172a 50%, #111827 100%);
    min-height: 100vh;
}

/* ── Sidebar ── */
[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #0d1526 0%, #0f172a 100%) !important;
    border-right: 1px solid rgba(20,184,166,0.18) !important;
}
[data-testid="stSidebar"] .stRadio label {
    color: #94a3b8;
    font-size: 0.9rem;
    padding: 4px 0;
    transition: color 0.15s;
}
[data-testid="stSidebar"] .stRadio label:hover { color: #14b8a6; }

/* ── Metric cards ── */
[data-testid="metric-container"] {
    background: linear-gradient(135deg, rgba(20,184,166,0.07) 0%, rgba(30,41,59,0.92) 100%) !important;
    border: 1px solid rgba(20,184,166,0.22) !important;
    border-radius: 12px !important;
    padding: 18px 22px !important;
    backdrop-filter: blur(8px);
    transition: border-color 0.2s ease, box-shadow 0.2s ease, transform 0.2s ease;
}
[data-testid="metric-container"]:hover {
    border-color: rgba(20,184,166,0.48) !important;
    box-shadow: 0 4px 24px rgba(20,184,166,0.12) !important;
    transform: translateY(-2px);
}
[data-testid="stMetricLabel"] p { color: #64748b !important; font-size: 0.78rem !important; letter-spacing: 0.08em !important; text-transform: uppercase; }
[data-testid="stMetricValue"] { color: #f1f5f9 !important; font-weight: 700 !important; }
[data-testid="stMetricDelta"] { font-size: 0.8rem !important; }

/* ── Page title gradient ── */
h1 {
    background: linear-gradient(90deg, #14b8a6 0%, #5eead4 60%, #a5f3fc 100%);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    background-clip: text;
    font-weight: 800 !important;
    letter-spacing: -0.4px;
}
h2, h3 { color: #cbd5e1 !important; font-weight: 600 !important; }
p, li { color: #94a3b8; }

/* ── Primary button ── */
.stButton > button {
    background: linear-gradient(135deg, #14b8a6 0%, #0d9488 100%) !important;
    color: #fff !important;
    border: none !important;
    border-radius: 8px !important;
    font-weight: 600 !important;
    letter-spacing: 0.02em;
    padding: 0.5rem 1.5rem !important;
    box-shadow: 0 2px 12px rgba(20,184,166,0.28) !important;
    transition: all 0.2s ease !important;
}
.stButton > button:hover {
    transform: translateY(-2px) !important;
    box-shadow: 0 6px 22px rgba(20,184,166,0.38) !important;
    background: linear-gradient(135deg, #0d9488 0%, #0f766e 100%) !important;
}

/* ── Tabs ── */
.stTabs [data-baseweb="tab-list"] {
    background: rgba(30,41,59,0.7) !important;
    border-radius: 10px !important;
    gap: 4px;
    padding: 4px !important;
    border: 1px solid rgba(20,184,166,0.15) !important;
}
.stTabs [data-baseweb="tab"] {
    border-radius: 8px !important;
    color: #64748b !important;
    font-weight: 500 !important;
    font-size: 0.88rem !important;
}
.stTabs [aria-selected="true"] {
    background: linear-gradient(135deg, rgba(20,184,166,0.18), rgba(14,165,233,0.12)) !important;
    color: #14b8a6 !important;
    border: 1px solid rgba(20,184,166,0.3) !important;
    font-weight: 600 !important;
}

/* ── Expanders ── */
details > summary {
    background: rgba(30,41,59,0.6) !important;
    border-radius: 8px !important;
    border: 1px solid rgba(20,184,166,0.15) !important;
    color: #cbd5e1 !important;
    font-weight: 500;
    padding: 10px 14px;
}

/* ── DataFrames ── */
.stDataFrame { border-radius: 10px !important; overflow: hidden; }
iframe[title="st.dataframe"] { border: 1px solid rgba(20,184,166,0.18) !important; border-radius: 10px !important; }

/* ── Alerts ── */
.stAlert { border-radius: 10px !important; border-left-width: 4px !important; }

/* ── Inputs ── */
.stNumberInput input, .stTextInput input, .stTextArea textarea {
    background: rgba(30,41,59,0.8) !important;
    border: 1px solid rgba(20,184,166,0.2) !important;
    border-radius: 8px !important;
    color: #f1f5f9 !important;
}
.stNumberInput input:focus, .stTextInput input:focus, .stTextArea textarea:focus {
    border-color: rgba(20,184,166,0.5) !important;
    box-shadow: 0 0 0 2px rgba(20,184,166,0.1) !important;
}

/* ── Slider ── */
.stSlider [data-baseweb="slider"] > div:first-child { background: rgba(20,184,166,0.2) !important; }
.stSlider [data-baseweb="slider"] [role="slider"] { background: #14b8a6 !important; box-shadow: 0 0 0 4px rgba(20,184,166,0.25) !important; }

/* ── Divider ── */
hr { border-color: rgba(20,184,166,0.12) !important; }

/* ── Select box ── */
.stSelectbox [data-baseweb="select"] > div {
    background: rgba(30,41,59,0.8) !important;
    border: 1px solid rgba(20,184,166,0.2) !important;
    border-radius: 8px !important;
}

/* ── File uploader ── */
[data-testid="stFileUploaderDropzone"] {
    background: rgba(20,184,166,0.04) !important;
    border: 2px dashed rgba(20,184,166,0.3) !important;
    border-radius: 12px !important;
}
</style>
"""


def apply_global_styles() -> None:
    """Inject global CSS. Call once at the top of app.py."""
    st.markdown(_CSS, unsafe_allow_html=True)


# ─────────────────────────────────────────────
# REUSABLE UI COMPONENTS
# ─────────────────────────────────────────────

def page_header(icon: str, title: str, subtitle: str = "") -> None:
    """Render a gradient page title with optional subtitle."""
    st.markdown(
        f"""
        <div style="margin-bottom:1.5rem; padding-bottom:1rem;
                    border-bottom:1px solid rgba(20,184,166,0.15);">
            <h1 style="margin:0; font-size:2rem; line-height:1.2;">{icon} {title}</h1>
            {"" if not subtitle else f'<p style="color:#64748b;margin:0.35rem 0 0;font-size:0.9rem;">{subtitle}</p>'}
        </div>
        """,
        unsafe_allow_html=True,
    )


def info_card(content: str, icon: str = "💡") -> None:
    """Render a styled insight/info card."""
    st.markdown(
        f"""
        <div style="background:rgba(20,184,166,0.07);border:1px solid rgba(20,184,166,0.22);
                    border-left:3px solid #14b8a6;border-radius:8px;padding:12px 16px;margin:8px 0;">
            <span style="font-size:0.85rem;color:#cbd5e1;">{icon} {content}</span>
        </div>
        """,
        unsafe_allow_html=True,
    )


def warn_card(content: str) -> None:
    """Render a styled warning card."""
    st.markdown(
        f"""
        <div style="background:rgba(245,158,11,0.07);border:1px solid rgba(245,158,11,0.25);
                    border-left:3px solid #f59e0b;border-radius:8px;padding:12px 16px;margin:8px 0;">
            <span style="font-size:0.85rem;color:#fcd34d;">⚠️ {content}</span>
        </div>
        """,
        unsafe_allow_html=True,
    )


def section_divider(label: str = "") -> None:
    """Render a subtle section divider with optional label."""
    if label:
        st.markdown(
            f'<div style="display:flex;align-items:center;gap:12px;margin:1.5rem 0 1rem;">'
            f'<hr style="flex:1;margin:0;border-color:rgba(20,184,166,0.15);">'
            f'<span style="color:#64748b;font-size:0.78rem;font-weight:600;'
            f'letter-spacing:0.1em;text-transform:uppercase;white-space:nowrap;">{label}</span>'
            f'<hr style="flex:1;margin:0;border-color:rgba(20,184,166,0.15);"></div>',
            unsafe_allow_html=True,
        )
    else:
        st.markdown("<hr>", unsafe_allow_html=True)


def badge(text: str, color: str = "teal") -> str:
    """Return an HTML badge string."""
    bg_map = {
        "teal":   "rgba(20,184,166,0.15)",
        "amber":  "rgba(245,158,11,0.15)",
        "coral":  "rgba(244,63,94,0.15)",
        "green":  "rgba(34,197,94,0.15)",
        "violet": "rgba(139,92,246,0.15)",
    }
    fg_map = {
        "teal":   "#14b8a6",
        "amber":  "#f59e0b",
        "coral":  "#f43f5e",
        "green":  "#22c55e",
        "violet": "#8b5cf6",
    }
    bg = bg_map.get(color, bg_map["teal"])
    fg = fg_map.get(color, fg_map["teal"])
    return (
        f'<span style="background:{bg};color:{fg};border:1px solid {fg}33;'
        f'border-radius:20px;padding:2px 10px;font-size:0.75rem;font-weight:600;">{text}</span>'
    )
