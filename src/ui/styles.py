"""All GazeHum styling in one place.

The color palette is unchanged: every color below uses the existing hex codes
and CSS variables (``--academic-*``).
"""

import streamlit as st

HOME_BACKGROUND = "linear-gradient(180deg, #f6f8ff 0%, #eef4ff 42%, #f9fbff 100%)"
DASHBOARD_BACKGROUND = (
    "radial-gradient(circle at top left, rgba(30, 64, 175, 0.10), transparent 34%), "
    "linear-gradient(180deg, #f8fafc 0%, #eef4ff 100%)"
)

_BASE_CSS = """
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');

    :root {
        --academic-primary: #1e40af;
        --academic-secondary: #0ea5e9;
        --academic-accent: #d97706;
        --academic-surface: rgba(255, 255, 255, 0.74);
        --academic-surface-strong: rgba(255, 255, 255, 0.96);
        --academic-surface-soft: rgba(255, 255, 255, 0.58);
        --academic-border: rgba(148, 163, 184, 0.24);
        --academic-text: #0f172a;
        --academic-muted: #475569;
        --academic-radius: 18px;
        --academic-radius-sm: 14px;
        --academic-shadow: 0 18px 40px rgba(15, 23, 42, 0.09);
        --academic-shadow-hover: 0 24px 52px rgba(15, 23, 42, 0.14);
        --academic-glow: 0 0 0 1px rgba(255, 255, 255, 0.52) inset;
    }

    #MainMenu, footer, [data-testid="stToolbar"] {
        visibility: hidden;
    }

    /* Hide Streamlit's built-in password text button; the app uses an eye icon. */
    button[title="Show password text"],
    button[title="Hide password text"] {
        display: none !important;
    }

    [data-testid="stHeader"] {
        background: transparent;
    }

    html, body, .stApp {
        color: var(--academic-text) !important;
        font-family: 'Plus Jakarta Sans', sans-serif !important;
    }

    .block-container {
        padding-top: 1.5rem !important;
        padding-bottom: 2rem !important;
        max-width: 1240px !important;
    }

    h1, h2, h3, h4, h5, h6, p, span, label, button, input, textarea, li, div {
        font-family: 'Plus Jakarta Sans', sans-serif !important;
    }

    /* Keep Streamlit's Material icon font for icon spans. */
    [data-testid="stIconMaterial"],
    .material-symbols-rounded,
    [class*="material-symbols"] {
        font-family: 'Material Symbols Rounded' !important;
    }

    h1, h2, h3 {
        letter-spacing: -0.03em;
    }

    /* Sidebar */
    [data-testid="stSidebar"] {
        background: linear-gradient(180deg, #ffffff 0%, #f3f7ff 100%);
        border-right: 1px solid var(--academic-border);
    }

    [data-testid="stSidebar"] .block-container {
        padding-top: 1.25rem !important;
    }

    .sidebar-brand {
        font-size: 1.45rem;
        font-weight: 800;
        letter-spacing: -0.03em;
        background: linear-gradient(135deg, #1e40af, #0ea5e9);
        -webkit-background-clip: text;
        background-clip: text;
        -webkit-text-fill-color: transparent;
        line-height: 1.2;
    }

    /* Cards */
    .academic-card,
    div[data-testid="stVerticalBlockBorderWrapper"],
    div[data-testid="stForm"],
    div[data-testid="stExpander"],
    div[data-testid="stDialog"] > div {
        border-radius: var(--academic-radius) !important;
    }

    .academic-card,
    div[data-testid="stVerticalBlockBorderWrapper"] {
        background: linear-gradient(180deg, rgba(255, 255, 255, 0.90), rgba(255, 255, 255, 0.72)) !important;
        border: 1px solid var(--academic-border) !important;
        box-shadow: var(--academic-shadow) !important;
        padding: 1.25rem 1.25rem !important;
        backdrop-filter: blur(18px);
        -webkit-backdrop-filter: blur(18px);
        transition: transform 0.22s ease, box-shadow 0.22s ease, border-color 0.22s ease !important;
        overflow: hidden;
        position: relative;
    }

    .academic-card::before,
    div[data-testid="stVerticalBlockBorderWrapper"]::before {
        content: '';
        position: absolute;
        inset: 0;
        background: linear-gradient(135deg, rgba(30, 64, 175, 0.08), rgba(14, 165, 233, 0.02) 42%, transparent 72%);
        pointer-events: none;
        opacity: 0.65;
    }

    .academic-card:hover,
    div[data-testid="stVerticalBlockBorderWrapper"]:hover {
        transform: translateY(-2px);
        box-shadow: var(--academic-shadow-hover) !important;
        border-color: rgba(30, 64, 175, 0.22) !important;
    }

    .academic-pill {
        display: inline-flex;
        align-items: center;
        gap: 0.4rem;
        padding: 0.35rem 0.75rem;
        border-radius: 999px;
        background: rgba(30, 64, 175, 0.08);
        color: var(--academic-primary);
        font-size: 0.8rem;
        font-weight: 700;
        letter-spacing: 0.01em;
    }

    .academic-muted {
        color: var(--academic-muted);
    }

    /* Metrics */
    div[data-testid="stMetric"] {
        background: linear-gradient(180deg, rgba(255, 255, 255, 0.92), rgba(255, 255, 255, 0.72));
        border: 1px solid var(--academic-border);
        border-radius: var(--academic-radius);
        padding: 1rem 1.05rem;
        box-shadow: var(--academic-shadow);
        backdrop-filter: blur(14px);
        -webkit-backdrop-filter: blur(14px);
        transition: transform 0.2s ease, box-shadow 0.2s ease;
    }

    div[data-testid="stMetric"]:hover {
        transform: translateY(-2px);
        box-shadow: var(--academic-shadow-hover);
    }

    div[data-testid="stMetricValue"] {
        font-weight: 800;
        letter-spacing: -0.02em;
    }

    /* Buttons */
    div[data-testid="stButton"] > button {
        display: inline-flex !important;
        align-items: center !important;
        justify-content: center !important;
        gap: 0.45rem !important;
        min-height: 2.8rem !important;
        border-radius: var(--academic-radius-sm) !important;
        border: 1px solid transparent !important;
        padding: 0.8rem 1rem !important;
        font-weight: 700 !important;
        line-height: 1.2 !important;
        white-space: normal !important;
        text-align: center !important;
        overflow-wrap: anywhere !important;
        box-sizing: border-box !important;
        transition: transform 0.18s ease, box-shadow 0.18s ease, background 0.18s ease, border-color 0.18s ease, opacity 0.18s ease !important;
        box-shadow: var(--academic-glow);
    }

    div[data-testid="stButton"] {
        margin-bottom: 0.25rem;
    }

    div[data-testid="stButton"] > button[kind="primary"] {
        background: linear-gradient(135deg, var(--academic-primary), var(--academic-secondary)) !important;
        color: #ffffff !important;
        box-shadow: 0 12px 24px rgba(30, 64, 175, 0.22);
    }

    div[data-testid="stButton"] > button[kind="secondary"] {
        background: rgba(255, 255, 255, 0.78) !important;
        color: var(--academic-text) !important;
        border-color: var(--academic-border) !important;
    }

    div[data-testid="stButton"] > button[kind="tertiary"] {
        background: rgba(15, 23, 42, 0.06) !important;
        color: var(--academic-text) !important;
        border-color: rgba(15, 23, 42, 0.08) !important;
    }

    div[data-testid="stButton"] > button:hover,
    div[data-testid="stDownloadButton"] > button:hover {
        transform: translateY(-2px);
        box-shadow: 0 18px 30px rgba(15, 23, 42, 0.12);
    }

    div[data-testid="stButton"] > button:active {
        transform: translateY(0);
        box-shadow: 0 10px 18px rgba(15, 23, 42, 0.10);
    }

    div[data-testid="stButton"] > button:focus-visible {
        outline: 3px solid rgba(14, 165, 233, 0.26) !important;
        outline-offset: 2px;
    }

    div[data-testid="stButton"] > button:disabled {
        opacity: 0.58 !important;
        transform: none !important;
        box-shadow: none !important;
    }

    div[data-testid="stButton"] > button[kind="secondary"]:hover {
        background: rgba(255, 255, 255, 0.92) !important;
        border-color: rgba(30, 64, 175, 0.20) !important;
    }

    div[data-testid="stButton"] > button[kind="tertiary"]:hover {
        background: rgba(15, 23, 42, 0.08) !important;
        border-color: rgba(15, 23, 42, 0.12) !important;
    }

    /* Download buttons share the secondary button look. */
    div[data-testid="stDownloadButton"] > button {
        min-height: 2.8rem !important;
        border-radius: var(--academic-radius-sm) !important;
        border: 1px solid var(--academic-border) !important;
        background: rgba(255, 255, 255, 0.78) !important;
        color: var(--academic-text) !important;
        font-weight: 700 !important;
        transition: transform 0.18s ease, box-shadow 0.18s ease, border-color 0.18s ease !important;
    }

    div[data-testid="stDownloadButton"] > button:hover {
        border-color: rgba(30, 64, 175, 0.20) !important;
        background: rgba(255, 255, 255, 0.92) !important;
    }

    /* Inputs */
    div[data-baseweb="input"],
    div[data-baseweb="select"],
    div[data-baseweb="textarea"] {
        border-radius: var(--academic-radius) !important;
    }

    div[data-baseweb="input"] > div,
    div[data-baseweb="select"] > div,
    div[data-baseweb="textarea"] > div {
        border-radius: var(--academic-radius) !important;
        background: rgba(255, 255, 255, 0.96) !important;
        border-color: var(--academic-border) !important;
    }

    /* Alerts, expanders, tables */
    div[data-testid="stAlert"] {
        border-radius: var(--academic-radius-sm) !important;
        border: 1px solid var(--academic-border) !important;
    }

    div[data-testid="stExpander"] {
        background: rgba(255, 255, 255, 0.72) !important;
        border: 1px solid var(--academic-border) !important;
    }

    div[data-testid="stDataFrame"] {
        border-radius: var(--academic-radius);
        overflow: hidden;
        box-shadow: var(--academic-shadow);
        background: #ffffff;
    }

    /* Skeleton loaders */
    .ui-skeleton {
        position: relative;
        overflow: hidden;
        background: rgba(148, 163, 184, 0.16);
        border-radius: 999px;
    }

    .ui-skeleton::after {
        content: '';
        position: absolute;
        inset: 0;
        transform: translateX(-100%);
        background: linear-gradient(90deg, transparent, rgba(255, 255, 255, 0.72), transparent);
        animation: skeleton-shimmer 1.4s infinite;
    }

    .ui-skeleton-line { height: 0.9rem; }
    .ui-skeleton-chip { height: 1.4rem; width: 5.5rem; }

    @keyframes skeleton-shimmer {
        100% { transform: translateX(100%); }
    }

    /* ---------- Biometric HUD additions ---------- */

    /* Verification stepper */
    .gh-stepper {
        display: flex;
        align-items: center;
        flex-wrap: wrap;
        gap: 0.45rem;
        margin: 0.25rem 0 0.85rem;
    }
    .gh-step {
        display: inline-flex;
        align-items: center;
        gap: 0.5rem;
        padding: 0.5rem 0.85rem;
        border-radius: 999px;
        background: rgba(255, 255, 255, 0.78);
        border: 1px solid var(--academic-border);
        color: var(--academic-muted);
        font-size: 0.84rem;
        font-weight: 700;
        transition: transform 0.2s ease, box-shadow 0.2s ease;
    }
    .gh-step:hover { transform: translateY(-2px); }
    .gh-step-dot {
        width: 1.5rem;
        height: 1.5rem;
        border-radius: 999px;
        display: grid;
        place-items: center;
        background: rgba(148, 163, 184, 0.20);
        color: var(--academic-muted);
        font-size: 0.78rem;
        font-weight: 800;
    }
    .gh-step-active {
        color: var(--academic-primary);
        border-color: rgba(30, 64, 175, 0.35);
        background: rgba(30, 64, 175, 0.08);
        animation: gh-pulse 1.8s ease-in-out infinite;
    }
    .gh-step-active .gh-step-dot {
        background: linear-gradient(135deg, #1e40af, #0ea5e9);
        color: #ffffff;
    }
    .gh-step-done {
        color: var(--academic-text);
        border-color: rgba(14, 165, 233, 0.35);
        background: rgba(14, 165, 233, 0.10);
    }
    .gh-step-done .gh-step-dot {
        background: linear-gradient(135deg, #0ea5e9, #1e40af);
        color: #ffffff;
    }
    .gh-step-arrow { color: #94a3b8; font-weight: 800; }

    @keyframes gh-pulse {
        0%, 100% { box-shadow: 0 0 0 0 rgba(30, 64, 175, 0.20); }
        50% { box-shadow: 0 0 0 7px rgba(30, 64, 175, 0.0); }
    }

    /* Scanning HUD frame for camera inputs */
    .st-key-student_face_cam,
    .st-key-dialog_cam {
        position: relative;
        padding: 12px !important;
        border-radius: var(--academic-radius) !important;
        border: 1px solid rgba(30, 64, 175, 0.22) !important;
        background: linear-gradient(180deg, rgba(255, 255, 255, 0.92), rgba(255, 255, 255, 0.72)) !important;
        box-shadow: var(--academic-shadow) !important;
        overflow: hidden;
    }
    .st-key-student_face_cam::before,
    .st-key-dialog_cam::before {
        content: '';
        position: absolute;
        inset: 6px;
        pointer-events: none;
        z-index: 3;
        background:
            linear-gradient(#1e40af, #1e40af) top left / 26px 3px no-repeat,
            linear-gradient(#1e40af, #1e40af) top left / 3px 26px no-repeat,
            linear-gradient(#1e40af, #1e40af) top right / 26px 3px no-repeat,
            linear-gradient(#1e40af, #1e40af) top right / 3px 26px no-repeat,
            linear-gradient(#0ea5e9, #0ea5e9) bottom left / 26px 3px no-repeat,
            linear-gradient(#0ea5e9, #0ea5e9) bottom left / 3px 26px no-repeat,
            linear-gradient(#0ea5e9, #0ea5e9) bottom right / 26px 3px no-repeat,
            linear-gradient(#0ea5e9, #0ea5e9) bottom right / 3px 26px no-repeat;
    }
    .st-key-student_face_cam::after,
    .st-key-dialog_cam::after {
        content: '';
        position: absolute;
        left: 12px;
        right: 12px;
        top: 12px;
        height: 2px;
        pointer-events: none;
        z-index: 3;
        border-radius: 999px;
        background: linear-gradient(90deg, transparent, rgba(14, 165, 233, 0.85), transparent);
        animation: gh-scan-line 2.8s ease-in-out infinite;
    }
    @keyframes gh-scan-line {
        0% { top: 12px; opacity: 0.25; }
        50% { top: calc(100% - 14px); opacity: 0.9; }
        100% { top: 12px; opacity: 0.25; }
    }

    /* Audio waveform visualizer */
    .gh-wave {
        display: flex;
        align-items: center;
        gap: 4px;
        height: 56px;
        padding: 0.55rem 0.75rem;
        border-radius: var(--academic-radius-sm);
        background: rgba(30, 64, 175, 0.06);
        border: 1px solid rgba(30, 64, 175, 0.14);
    }
    .gh-wave span {
        flex: 1;
        height: 100%;
        border-radius: 999px;
        background: linear-gradient(180deg, #0ea5e9, #1e40af);
        transform-origin: center;
        animation: gh-wave 1.1s ease-in-out infinite;
        opacity: 0.85;
    }
    .gh-wave-paused span { animation-play-state: paused; transform: scaleY(0.22); opacity: 0.45; }
    @keyframes gh-wave {
        0%, 100% { transform: scaleY(0.22); }
        50% { transform: scaleY(1); }
    }

    /* Confidence meters */
    .gh-meter { margin: 0.35rem 0; }
    .gh-meter-head {
        display: flex;
        justify-content: space-between;
        gap: 0.5rem;
        font-size: 0.8rem;
        font-weight: 700;
        color: var(--academic-text);
        margin-bottom: 0.3rem;
    }
    .gh-meter-track {
        height: 0.6rem;
        border-radius: 999px;
        background: rgba(148, 163, 184, 0.22);
        overflow: hidden;
    }
    .gh-meter-fill {
        height: 100%;
        border-radius: 999px;
        background: linear-gradient(90deg, #1e40af, #0ea5e9);
        animation: gh-fill 0.9s ease-out both;
    }
    @keyframes gh-fill {
        from { width: 0; }
    }
    .gh-ring-wrap { display: flex; align-items: center; gap: 0.65rem; }
    .gh-ring {
        width: 76px;
        height: 76px;
        border-radius: 50%;
        display: grid;
        place-items: center;
        background: conic-gradient(#1e40af calc(var(--val, 0) * 1%), rgba(148, 163, 184, 0.22) 0);
        animation: gh-pop 0.5s ease-out both;
    }
    .gh-ring-inner {
        width: 58px;
        height: 58px;
        border-radius: 50%;
        background: #ffffff;
        display: grid;
        place-items: center;
        font-weight: 800;
        font-size: 0.85rem;
        color: var(--academic-primary);
    }

    /* Status badges */
    .gh-badge {
        display: inline-flex;
        align-items: center;
        gap: 0.3rem;
        padding: 0.22rem 0.6rem;
        border-radius: 999px;
        font-size: 0.74rem;
        font-weight: 700;
        white-space: nowrap;
    }
    .gh-badge-ok {
        background: rgba(14, 165, 233, 0.12);
        color: var(--academic-primary);
        border: 1px solid rgba(30, 64, 175, 0.20);
    }
    .gh-badge-off {
        background: rgba(148, 163, 184, 0.16);
        color: var(--academic-muted);
        border: 1px solid rgba(148, 163, 184, 0.28);
    }
    .gh-badge-warn {
        background: rgba(217, 119, 6, 0.12);
        color: var(--academic-accent);
        border: 1px solid rgba(217, 119, 6, 0.24);
    }

    /* Celebration micro-animation */
    .gh-celebrate {
        display: flex;
        align-items: center;
        gap: 0.75rem;
        padding: 0.9rem 1rem;
        border-radius: var(--academic-radius-sm);
        background: linear-gradient(135deg, rgba(30, 64, 175, 0.10), rgba(14, 165, 233, 0.10));
        border: 1px solid rgba(30, 64, 175, 0.20);
        animation: gh-pop 0.45s ease-out both;
    }
    .gh-check {
        width: 2.2rem;
        height: 2.2rem;
        flex: 0 0 auto;
        border-radius: 999px;
        display: grid;
        place-items: center;
        color: #ffffff;
        font-weight: 800;
        background: linear-gradient(135deg, #1e40af, #0ea5e9);
        animation: gh-burst 1s ease-out both;
    }
    @keyframes gh-burst {
        0% { transform: scale(0.4); box-shadow: 0 0 0 0 rgba(14, 165, 233, 0.45); }
        60% { transform: scale(1.12); }
        100% { transform: scale(1); box-shadow: 0 0 0 14px rgba(14, 165, 233, 0); }
    }
    @keyframes gh-pop {
        from { opacity: 0; transform: translateY(6px); }
        to { opacity: 1; transform: none; }
    }

    /* Empty states */
    .gh-empty {
        text-align: center;
        padding: 1.6rem 1rem;
        border-radius: var(--academic-radius-sm);
        border: 1px dashed rgba(30, 64, 175, 0.28);
        background: rgba(255, 255, 255, 0.66);
    }
    .gh-empty-icon { font-size: 1.8rem; margin-bottom: 0.35rem; }
    .gh-empty-title { font-weight: 800; color: var(--academic-text); }
    .gh-empty-hint {
        color: var(--academic-muted);
        font-size: 0.9rem;
        margin-top: 0.2rem;
    }

    /* Sidebar command center */
    .gh-side-label {
        font-size: 0.7rem;
        font-weight: 800;
        letter-spacing: 0.08em;
        text-transform: uppercase;
        color: var(--academic-muted);
        margin: 0.35rem 0 0.25rem;
    }
    .gh-stat-grid { display: grid; grid-template-columns: 1fr; gap: 0.4rem; }
    .gh-stat-card {
        display: flex;
        justify-content: space-between;
        align-items: center;
        gap: 0.5rem;
        padding: 0.5rem 0.65rem;
        border-radius: 12px;
        background: rgba(255, 255, 255, 0.86);
        border: 1px solid var(--academic-border);
        transition: transform 0.18s ease, box-shadow 0.18s ease;
    }
    .gh-stat-card:hover {
        transform: translateY(-2px);
        box-shadow: 0 12px 22px rgba(15, 23, 42, 0.10);
    }
    .gh-stat-label { font-size: 0.74rem; color: var(--academic-muted); font-weight: 600; }
    .gh-stat-value { font-size: 0.9rem; color: var(--academic-primary); font-weight: 800; }
"""

def style_background_home():
    st.markdown(
        "<style>.stApp { background: " + HOME_BACKGROUND + " !important; }</style>",
        unsafe_allow_html=True,
    )


def style_background_dashboard():
    st.markdown(
        "<style>.stApp { background: " + DASHBOARD_BACKGROUND + " !important; }</style>",
        unsafe_allow_html=True,
    )


def apply_ui_preferences():
    """Apply the sidebar UX toggles (compact mode and animations)."""
    compact = bool(st.session_state.get("pref_compact", False))
    animations = bool(st.session_state.get("pref_animations", True))

    selectors = []
    if compact:
        selectors.append(
            """
            .block-container { padding-top: 0.75rem !important; padding-bottom: 1rem !important; }
            h1 { font-size: 1.5rem !important; }
            .academic-card, div[data-testid="stVerticalBlockBorderWrapper"] {
                padding: 0.85rem 0.95rem !important;
            }
            div[data-testid="stMetric"] { padding: 0.7rem 0.85rem; }
            """
        )
    if not animations:
        selectors.append(
            """
            *, *::before, *::after {
                animation: none !important;
                transition: none !important;
            }
            .gh-meter-fill { width: var(--gh-w) !important; }
            """
        )
    if selectors:
        st.markdown("<style>" + "\n".join(selectors) + "</style>", unsafe_allow_html=True)


def show_confidence_scores() -> bool:
    return bool(st.session_state.get("pref_confidence", True))


def style_base_layout():
    st.markdown(f"<style>{_BASE_CSS}</style>", unsafe_allow_html=True)
    apply_ui_preferences()
