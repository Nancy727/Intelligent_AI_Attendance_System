"""Application logging setup.

Logs go to stdout so container platforms (Render, Docker) can capture them.
Never log secrets, embeddings, passwords, or student personal data.
"""

import logging
import os
import sys

_CONFIGURED = False


def setup_logging() -> None:
    global _CONFIGURED
    if _CONFIGURED:
        return

    level_name = os.getenv("LOG_LEVEL", "INFO").upper()
    level = getattr(logging, level_name, logging.INFO)
    logging.basicConfig(
        level=level,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
        stream=sys.stdout,
        force=True,
    )

    # Keep noisy HTTP / client libraries at WARNING so real errors stand out.
    for noisy in ("httpx", "httpcore", "urllib3", "postgrest", "storage3", "supabase"):
        logging.getLogger(noisy).setLevel(logging.WARNING)

    _CONFIGURED = True
