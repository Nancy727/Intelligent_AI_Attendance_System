"""Animated confidence meters for face and voice match scores."""

import html

import streamlit as st


def _clamp(percent) -> float:
    try:
        value = float(percent)
    except (TypeError, ValueError):
        return 0.0
    return max(0.0, min(100.0, value))


def confidence_bar(label: str, percent, detail: str = "") -> None:
    value = _clamp(percent)
    side = html.escape(detail) if detail else f"{value:.0f}%"
    st.markdown(
        f"""
        <div class="gh-meter">
            <div class="gh-meter-head"><span>{html.escape(label)}</span><span>{side}</span></div>
            <div class="gh-meter-track">
                <div class="gh-meter-fill" style="width:{value:.1f}%; --gh-w:{value:.1f}%;"></div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def confidence_ring(label: str, percent) -> None:
    value = _clamp(percent)
    st.markdown(
        f"""
        <div class="gh-ring-wrap">
            <div class="gh-ring" style="--val:{value:.1f};">
                <div class="gh-ring-inner">{value:.0f}%</div>
            </div>
            <div>
                <div class="gh-empty-title" style="font-size:.9rem;">{html.escape(label)}</div>
                <div class="gh-empty-hint">Match confidence</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def badge(text: str, ok: bool = True, warn: bool = False) -> str:
    css = "gh-badge gh-badge-warn" if warn else ("gh-badge gh-badge-ok" if ok else "gh-badge gh-badge-off")
    return f"<span class='{css}'>{html.escape(text)}</span>"
