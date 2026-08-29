from __future__ import annotations

import json
from pathlib import Path

from checkoutcore.money import CheckoutError


def export_quote(payload: dict, dest: str, *, root: Path | None = None) -> Path:
    base = (root or Path.cwd() / "exports").resolve()
    base.mkdir(parents=True, exist_ok=True)
    target = (base / dest).resolve()
    if not target.is_relative_to(base):
        raise CheckoutError("export path escapes ./exports")
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return target
