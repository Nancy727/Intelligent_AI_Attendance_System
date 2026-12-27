"""Three-stage verification stepper."""

import html

import streamlit as st

DEFAULT_STAGES = ("Face Scan", "Voice Verification", "Attendance Logged")


def render_stepper(active: int = 0, all_done: bool = False, stages=DEFAULT_STAGES) -> None:
    """Render the verification pipeline.

    Stages before ``active`` show a checkmark, the ``active`` stage pulses, and
    every stage is complete when ``all_done`` is true.
    """
    parts = []
    for index, label in enumerate(stages):
        done = all_done or index < active
        current = not all_done and index == active
        css = "gh-step gh-step-done" if done else ("gh-step gh-step-active" if current else "gh-step")
        mark = "✓" if done else str(index + 1)
        parts.append(
            f"<div class='{css}'><span class='gh-step-dot'>{mark}</span>"
            f"{html.escape(str(label))}</div>"
        )
        if index < len(stages) - 1:
            parts.append("<span class='gh-step-arrow'>→</span>")

    st.markdown("<div class='gh-stepper'>" + "".join(parts) + "</div>", unsafe_allow_html=True)
