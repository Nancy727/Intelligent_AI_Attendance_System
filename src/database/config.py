import os

import streamlit as st
from supabase import Client, create_client
from streamlit.errors import StreamlitSecretNotFoundError


def _get_secret(name: str) -> str:
    value = os.getenv(name)
    if value and value.strip():
        return value.strip()

    try:
        if name in st.secrets:
            return str(st.secrets[name]).strip()
    except StreamlitSecretNotFoundError:
        pass
    except Exception:  # secrets.toml can be missing or unreadable in some runtimes
        pass

    raise RuntimeError(
        f"Missing required Supabase secret: {name}. "
        "Set it as an environment variable or add it to .streamlit/secrets.toml."
    )


def _validate_supabase_url(url: str) -> str:
    if not url.startswith(("https://", "http://")):
        raise RuntimeError("SUPABASE_URL must start with https:// or http://.")
    return url


supabase: Client = create_client(
    _validate_supabase_url(_get_secret("SUPABASE_URL")),
    _get_secret("SUPABASE_KEY"),
)
