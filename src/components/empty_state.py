"""Styled empty-state prompt."""

import html

import streamlit as st


def empty_state(title: str, hint: str = "", icon: str = "🎯") -> None:
    st.markdown(
        f"""
        <div class="gh-empty">
            <div class="gh-empty-icon">{html.escape(icon)}</div>
            <div class="gh-empty-title">{html.escape(title)}</div>
            <div class="gh-empty-hint">{html.escape(hint)}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
