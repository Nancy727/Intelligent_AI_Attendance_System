"""Animated CSS audio waveform for voice capture and processing."""

import streamlit as st


def render_waveform(active: bool = True, bars: int = 28) -> None:
    """Show a waveform. Bars animate when ``active`` is true."""
    spans = "".join(
        f"<span style='animation-delay: -{(index % 7) * 0.13:.2f}s'></span>"
        for index in range(max(1, bars))
    )
    css_class = "gh-wave" if active else "gh-wave gh-wave-paused"
    st.markdown(f"<div class='{css_class}'>{spans}</div>", unsafe_allow_html=True)
