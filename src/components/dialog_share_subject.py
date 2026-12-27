import io
import os
from urllib.parse import quote

import segno
import streamlit as st

from src.ui.assets import data_uri_for_bytes


def _app_base_url() -> str:
    """Resolve the public base URL for join links.

    Priority: APP_URL env var -> current request host -> localhost fallback.
    """
    configured = (os.getenv("APP_URL") or os.getenv("APP_BASE_URL") or "").strip()
    if configured:
        return configured.rstrip("/")

    try:
        headers = st.context.headers
        host = headers.get("host") or headers.get("Host")
        proto = headers.get("x-forwarded-proto") or headers.get("X-Forwarded-Proto") or "https"
        if host:
            return f"{proto.split(',')[0].strip()}://{host}"
    except Exception:
        pass

    return "http://localhost:8501"


@st.dialog("Share Class Link")
def share_subject_dialog(subject_name, subject_code):
    app_domain = _app_base_url()
    join_url = f"{app_domain}/?join-code={quote(str(subject_code))}"

    st.header("Scan to Join")
    st.caption(f"Students who scan this code join **{subject_name}** after FaceID login.")

    qr = segno.make(join_url)
    out = io.BytesIO()
    qr.save(out, kind="png", scale=10, border=1)

    col1, col2 = st.columns(2)

    with col1:
        st.markdown("### Copy Link")
        st.code(join_url, language="text")
        st.code(subject_code, language="text")
        st.info("Copy this link or share it on WhatsApp or email.")

    with col2:
        st.markdown("### Scan to Join")
        qr_uri = data_uri_for_bytes(out.getvalue())
        st.markdown(
            f"<img src='{qr_uri}' alt='QR code for class joining' "
            "style='display:block; max-width:100%;'/>",
            unsafe_allow_html=True,
        )
        st.caption("QR code for class joining")
