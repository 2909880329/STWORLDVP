#!/usr/bin/env python3
"""Export the generated /health OpenAPI contract for M0 review.

Run from the project virtual environment:
    python tools/export_health_contract.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "server" / "src"))

from taoistworld.config import Settings  # noqa: E402
from taoistworld.main import create_app  # noqa: E402

OUTPUT = ROOT / "docs" / "architecture" / "contracts" / "m0-health.openapi.json"


def main() -> None:
    app = create_app(Settings(environment="test", docs_enabled=True, log_level="WARNING"))
    schema = app.openapi()
    if set(schema["paths"]) != {"/health"}:
        raise SystemExit(f"M0 contract must expose only /health; got {sorted(schema['paths'])}")
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(schema, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    print(f"Wrote {OUTPUT}")


if __name__ == "__main__":
    main()
