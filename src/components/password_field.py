"""Password input with an eye icon to show or hide the typed password."""

import streamlit as st


def password_field(label: str, placeholder: str = "", key: str = "password") -> str:
    """Render a password field with an eye icon toggle.

    The value stays the same when the user shows or hides the password.
    """
    shown_key = f"_{key}_shown"
    shown = bool(st.session_state.get(shown_key, False))

    mode = "text" if shown else "password"
    field_key = f"_{key}_{mode}"
    other_key = f"_{key}_{'password' if shown else 'text'}"

    if field_key not in st.session_state:
        st.session_state[field_key] = st.session_state.get(other_key, "")

    field_col, eye_col = st.columns([6, 1], vertical_alignment="bottom")
    with field_col:
        st.text_input(
            label,
            type="password" if not shown else "default",
            placeholder=placeholder,
            key=field_key,
        )
    with eye_col:
        if st.button(
            "",
            icon=":material/visibility_off:" if shown else ":material/visibility:",
            key=f"{key}_visibility",
            help="Hide password" if shown else "Show password",
            width="stretch",
        ):
            st.session_state[other_key] = st.session_state.get(field_key, "")
            st.session_state[shown_key] = not shown
            st.rerun()

    return st.session_state.get(field_key, "")
