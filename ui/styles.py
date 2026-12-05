"""Institutional Dark Terminal CSS Design System for Streamlit (v2.30)."""

GLOBAL_TERMINAL_CSS = """
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&family=JetBrains+Mono:wght@400;500;600;700&display=swap');

    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    header {background: transparent !important;}
    [data-testid="stAppDeployButton"] {display: none !important;}
    [data-testid="stDecoration"] {display: none !important;}

    /* Design Tokens & Native Dark UI */
    :root, html {
        color-scheme: dark;
        --bg-canvas: #090D16;
        --bg-sidebar: #0D131F;
        --bg-surface: #111827;
        --bg-surface-elevated: #161F31;
        --border-subtle: #1E293B;
        --border-strong: #334155;
        --text-primary: #F8FAFC;
        --text-secondary: #CBD5E1;
        --text-muted: #94A3B8;
        --accent-cyan: #38BDF8;
        --accent-emerald: #34D399;
        --accent-amber: #FBBF24;
        --accent-rose: #FB7185;
        --scrollbar-thumb: #475569;
        --scrollbar-track: #090D16;
        accent-color: var(--accent-cyan);
        scrollbar-color: var(--scrollbar-thumb) var(--scrollbar-track);
        scrollbar-width: auto;
    }

    ::selection {
        background: color-mix(in oklab, var(--accent-cyan) 32%, transparent);
        color: var(--text-primary);
    }

    html, body, [data-testid="stAppViewContainer"] {
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif !important;
        background-color: var(--bg-canvas) !important;
        background-image:
            radial-gradient(ellipse 80% 45% at 50% -10%, color-mix(in oklab, var(--accent-cyan) 9%, transparent), transparent 65%),
            radial-gradient(ellipse 45% 35% at 95% 8%, color-mix(in oklab, var(--accent-emerald) 6%, transparent), transparent 60%) !important;
        color: var(--text-primary) !important;
    }

    [data-testid="stSidebar"] {
        background-color: var(--bg-sidebar) !important;
        border-inline-end: 1px solid var(--border-subtle) !important;
    }

    /* Elevated Institutional Hero Header */
    .terminal-hero {
        background: linear-gradient(
            135deg,
            color-mix(in oklab, var(--bg-surface-elevated) 92%, var(--accent-cyan) 8%) 0%,
            var(--bg-surface) 58%,
            color-mix(in oklab, var(--bg-surface) 95%, var(--accent-emerald) 5%) 100%
        );
        border: 1px solid var(--border-subtle);
        border-top: 2px solid color-mix(in oklab, var(--accent-cyan) 65%, var(--border-subtle));
        border-radius: 10px;
        padding: 20px 24px 18px 24px;
        margin-bottom: 22px;
        box-shadow: 0 10px 28px rgba(0, 0, 0, 0.32), inset 0 1px 0 rgba(255, 255, 255, 0.04);
    }
    .terminal-hero-top {
        display: flex;
        justify-content: space-between;
        align-items: flex-end;
        flex-wrap: wrap;
        gap: 14px;
    }
    .terminal-eyebrow-row {
        display: flex;
        align-items: center;
        gap: 8px;
        flex-wrap: wrap;
        margin-bottom: 6px;
    }
    .terminal-eyebrow {
        font-size: 0.72rem;
        font-weight: 700;
        letter-spacing: 0.11em;
        text-transform: uppercase;
        color: var(--accent-cyan);
    }
    .version-pill {
        display: inline-flex;
        align-items: center;
        gap: 4px;
        font-family: 'JetBrains Mono', monospace;
        font-size: 0.68rem;
        font-weight: 700;
        letter-spacing: 0.04em;
        color: var(--accent-emerald);
        background: color-mix(in oklab, var(--accent-emerald) 14%, transparent);
        border: 1px solid color-mix(in oklab, var(--accent-emerald) 38%, transparent);
        padding: 2px 8px;
        border-radius: 999px;
    }
    .terminal-title {
        font-size: 1.8rem;
        font-weight: 800;
        color: var(--text-primary);
        letter-spacing: -0.025em;
        line-height: 1.18;
        text-wrap: balance;
    }
    .terminal-meta-right {
        text-align: right;
    }
    .terminal-spec-bar {
        display: flex;
        flex-wrap: wrap;
        gap: 8px;
        margin-top: 14px;
        padding-top: 12px;
        border-top: 1px solid color-mix(in oklab, var(--border-subtle) 85%, transparent);
    }
    .spec-chip {
        display: inline-flex;
        align-items: center;
        gap: 6px;
        font-size: 0.76rem;
        color: var(--text-secondary);
        background: color-mix(in oklab, var(--bg-canvas) 75%, transparent);
        border: 1px solid var(--border-subtle);
        padding: 4px 10px;
        border-radius: 6px;
        font-variant-numeric: tabular-nums;
    }
    .spec-chip strong {
        color: var(--text-primary);
        font-weight: 600;
    }

    /* Section Eyebrow & Headings */
    .section-eyebrow {
        font-size: 0.72rem;
        font-weight: 700;
        letter-spacing: 0.11em;
        text-transform: uppercase;
        color: var(--accent-cyan);
        margin-bottom: 4px;
        margin-top: 22px;
    }
    .section-heading, h1, h2, h3, h4, h5 {
        text-wrap: balance;
    }
    .section-heading {
        font-size: 1.24rem;
        font-weight: 700;
        color: var(--text-primary);
        letter-spacing: -0.015em;
        margin-bottom: 14px;
        padding-bottom: 8px;
        border-bottom: 1px solid var(--border-subtle);
    }

    /* High-Density Tabular Metric Cards */
    [data-testid="stMetric"] {
        background: linear-gradient(180deg, var(--bg-surface-elevated) 0%, var(--bg-surface) 100%) !important;
        border: 1px solid var(--border-subtle) !important;
        border-radius: 8px !important;
        padding: 13px 15px !important;
        box-shadow: 0 2px 10px rgba(0, 0, 0, 0.2), inset 0 1px 0 rgba(255, 255, 255, 0.03) !important;
        transition: border-color 160ms ease-out, box-shadow 160ms ease-out !important;
    }
    [data-testid="stMetric"]:hover {
        border-color: color-mix(in oklab, var(--accent-cyan) 42%, var(--border-subtle)) !important;
        box-shadow: 0 6px 18px rgba(0, 0, 0, 0.3) !important;
    }
    [data-testid="stMetricLabel"] {
        font-size: 0.73rem !important;
        font-weight: 600 !important;
        color: var(--text-muted) !important;
        text-transform: uppercase !important;
        letter-spacing: 0.04em !important;
    }
    [data-testid="stMetricValue"] {
        font-size: 1.45rem !important;
        font-weight: 700 !important;
        color: var(--text-primary) !important;
        letter-spacing: -0.02em !important;
        font-feature-settings: "tnum" 1 !important;
        font-variant-numeric: tabular-nums !important;
        font-family: 'JetBrains Mono', 'Inter', monospace !important;
    }
    [data-testid="stMetricDelta"] {
        font-size: 0.75rem !important;
        font-weight: 500 !important;
        font-feature-settings: "tnum" 1 !important;
        font-variant-numeric: tabular-nums !important;
    }

    /* v2.30 Regime & Risk Telemetry Strip */
    .regime-strip-grid {
        display: grid;
        grid-template-columns: repeat(4, minmax(0, 1fr));
        gap: 12px;
        margin-bottom: 16px;
    }
    @media (max-width: 1100px) {
        .regime-strip-grid {
            grid-template-columns: repeat(2, minmax(0, 1fr));
        }
    }
    @media (max-width: 640px) {
        .regime-strip-grid {
            grid-template-columns: 1fr;
        }
    }
    .regime-card {
        background: linear-gradient(180deg, var(--bg-surface-elevated) 0%, var(--bg-surface) 100%);
        border: 1px solid var(--border-subtle);
        border-radius: 8px;
        padding: 12px 14px;
        display: flex;
        flex-direction: column;
        justify-content: space-between;
        gap: 6px;
        box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.03);
    }
    .regime-card-label {
        font-size: 0.7rem;
        font-weight: 700;
        letter-spacing: 0.07em;
        text-transform: uppercase;
        color: var(--text-muted);
    }
    .regime-card-value {
        font-size: 0.96rem;
        font-weight: 700;
        color: var(--text-primary);
        font-variant-numeric: tabular-nums;
        line-height: 1.3;
    }
    .regime-card-sub {
        font-size: 0.75rem;
        color: var(--text-muted);
        line-height: 1.4;
        font-variant-numeric: tabular-nums;
    }

    /* Multi-Broker Channel Ribbon */
    .channel-ribbon-grid {
        display: grid;
        grid-template-columns: repeat(3, minmax(0, 1fr));
        gap: 14px;
        align-items: stretch;
        margin-bottom: 16px;
    }
    @media (max-width: 900px) {
        .channel-ribbon-grid {
            grid-template-columns: 1fr;
        }
    }
    .channel-card {
        background: linear-gradient(180deg, var(--bg-surface-elevated) 0%, var(--bg-surface) 100%);
        border: 1px solid var(--border-subtle);
        border-radius: 8px;
        padding: 14px 16px;
        display: flex;
        flex-direction: column;
        justify-content: space-between;
        box-sizing: border-box;
        height: 100%;
        min-height: 112px;
        box-shadow: 0 2px 8px rgba(0, 0, 0, 0.18);
        transition: border-color 160ms ease-out;
    }
    .channel-card:hover {
        border-color: var(--border-strong);
    }

    /* Content Cards & Containers */
    .metric-card-box {
        background-color: var(--bg-surface) !important;
        border: 1px solid var(--border-subtle) !important;
        border-radius: 8px !important;
        padding: 14px 16px !important;
        margin-bottom: 12px !important;
        color: var(--text-primary) !important;
    }

    /* Tabs Styling */
    [data-baseweb="tab-list"] {
        border-bottom: 1px solid var(--border-subtle) !important;
        gap: 8px !important;
        background-color: transparent !important;
    }
    [data-baseweb="tab"] {
        color: var(--text-muted) !important;
        font-weight: 600 !important;
        font-size: 0.85rem !important;
        padding: 8px 14px !important;
        border-radius: 6px 6px 0 0 !important;
        background-color: transparent !important;
    }
    [data-baseweb="tab"][aria-selected="true"] {
        color: var(--accent-cyan) !important;
        border-bottom: 2px solid var(--accent-cyan) !important;
    }

    /* Clean Streamlit Buttons */
    .stButton>button {
        border-radius: 6px !important;
        font-weight: 600 !important;
        font-size: 0.84rem !important;
        border: 1px solid var(--border-strong) !important;
        background-color: var(--bg-surface-elevated) !important;
        color: var(--text-primary) !important;
        transition: background-color 150ms ease-out, border-color 150ms ease-out, color 150ms ease-out, box-shadow 150ms ease-out, scale 150ms ease-out !important;
    }
    .stButton>button:hover:not(:disabled) {
        border-color: var(--accent-cyan) !important;
        color: var(--accent-cyan) !important;
        box-shadow: 0 3px 10px rgba(0, 0, 0, 0.28) !important;
    }
    .stButton>button:active:not(:disabled) {
        scale: 0.98 !important;
    }
    .stButton>button:focus-visible {
        outline: 2px solid var(--accent-cyan) !important;
        outline-offset: 2px !important;
    }
    .stButton>button[kind="primary"] {
        background: linear-gradient(180deg, #0284C7 0%, #0369A1 100%) !important;
        border-color: #0284C7 !important;
        color: #FFFFFF !important;
    }
    .stButton>button[kind="primary"]:hover:not(:disabled) {
        background: linear-gradient(180deg, #0EA5E9 0%, #0284C7 100%) !important;
        border-color: #38BDF8 !important;
        color: #FFFFFF !important;
    }

    /* Accessible Responsive Table Wrapper */
    .holdings-table-wrap {
        background: var(--bg-canvas);
        border-radius: 8px;
        padding: 4px 8px;
        border: 1px solid var(--border-subtle);
        overflow-x: auto;
        max-inline-size: 100%;
        scrollbar-color: var(--scrollbar-thumb) var(--scrollbar-track);
        scrollbar-width: auto;
    }
    .holdings-table-wrap:focus-visible {
        outline: 2px solid var(--accent-cyan);
        outline-offset: 2px;
    }

    /* Clean Expander */
    [data-testid="stExpander"] {
        background-color: var(--bg-surface) !important;
        border: 1px solid var(--border-subtle) !important;
        border-radius: 8px !important;
    }

    /* Status Badges (Icon + Text + Border, never color alone) */
    .badge-subtle {
        font-size: 0.72rem;
        font-weight: 600;
        letter-spacing: 0.04em;
        text-transform: uppercase;
        padding: 2px 8px;
        border-radius: 4px;
        font-feature-settings: 'tnum' 1;
    }
    .badge-blue {
        background: color-mix(in oklab, var(--accent-cyan) 14%, transparent);
        color: var(--accent-cyan);
        border: 1px solid color-mix(in oklab, var(--accent-cyan) 32%, transparent);
    }
    .badge-emerald {
        background: color-mix(in oklab, var(--accent-emerald) 14%, transparent);
        color: var(--accent-emerald);
        border: 1px solid color-mix(in oklab, var(--accent-emerald) 32%, transparent);
    }
    .badge-amber {
        background: color-mix(in oklab, var(--accent-amber) 14%, transparent);
        color: var(--accent-amber);
        border: 1px solid color-mix(in oklab, var(--accent-amber) 32%, transparent);
    }
    .badge-rose {
        background: color-mix(in oklab, var(--accent-rose) 14%, transparent);
        color: var(--accent-rose);
        border: 1px solid color-mix(in oklab, var(--accent-rose) 32%, transparent);
    }
    .badge-slate {
        background: color-mix(in oklab, var(--text-muted) 14%, transparent);
        color: var(--text-secondary);
        border: 1px solid color-mix(in oklab, var(--text-muted) 32%, transparent);
    }

    /* Forced Colors (Windows High Contrast) Fallbacks */
    @media (forced-colors: active) {
        .terminal-hero,
        .regime-card,
        .channel-card,
        .metric-card-box,
        .holdings-table-wrap,
        .spec-chip,
        .version-pill,
        .badge-subtle,
        [data-testid="stMetric"] {
            border: 1px solid CanvasText !important;
            box-shadow: none !important;
        }
    }
</style>
"""


def inject_global_terminal_styles(st_module):
    """Inject the institutional dark terminal CSS into Streamlit."""
    st_module.markdown(GLOBAL_TERMINAL_CSS, unsafe_allow_html=True)

