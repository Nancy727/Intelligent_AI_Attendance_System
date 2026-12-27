"""Shared pytest setup.

Unit tests run fully offline: dummy Supabase credentials are injected so that
modules can import without a secrets.toml. Integration tests opt in with
GAZEHUM_INTEGRATION=1 and real SUPABASE_URL / SUPABASE_KEY environment values.
"""

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

if os.environ.get("GAZEHUM_INTEGRATION") != "1":
    os.environ.setdefault("SUPABASE_URL", "https://unit-test-project.invalid")
    os.environ.setdefault("SUPABASE_KEY", "unit-test-anon-key")
    # Make sure a local secrets.toml is never picked up by unit tests.
    os.environ.setdefault("LOG_LEVEL", "WARNING")
