import streamlit as st
import html


def subject_card(name, code, section, stats=None, footer_callback=None):
    safe_name = html.escape(str(name or ""))
    safe_code = html.escape(str(code or ""))
    safe_section = html.escape(str(section or "-"))

    with st.container(border=True):
        st.markdown(f"### {safe_name}")
        st.markdown(
            f"<div class='academic-pill'>Code: {safe_code}</div>"
            f"<span class='academic-muted' style='margin-left:0.6rem;'>Section {safe_section}</span>",
            unsafe_allow_html=True,
        )

        if stats:
            st.markdown("<div style='height:0.4rem;'></div>", unsafe_allow_html=True)
            stat_cols = st.columns(len(stats))
            for stat_col, (icon, label, value) in zip(stat_cols, stats):
                with stat_col:
                    st.metric(f"{icon} {label}", value)

    if footer_callback:
        footer_callback()
