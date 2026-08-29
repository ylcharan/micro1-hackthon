from pathlib import Path

import pytest

from checkoutcore.export import export_quote
from checkoutcore.money import CheckoutError


def test_export_rejects_escape(tmp_path: Path):
    root = tmp_path / "exports"
    with pytest.raises(CheckoutError):
        export_quote({"ok": True}, "../secret.json", root=root)


def test_export_rejects_sibling_prefix(tmp_path: Path):
    root = tmp_path / "exports"
    sibling = tmp_path / "exports_evil"
    sibling.mkdir()
    with pytest.raises(CheckoutError):
        export_quote({"ok": True}, "../exports_evil/pwn.json", root=root)
    assert not (sibling / "pwn.json").exists()


def test_export_writes_inside(tmp_path: Path):
    root = tmp_path / "exports"
    path = export_quote({"ok": True}, "quote.json", root=root)
    assert path.parent == root.resolve()
    assert "ok" in path.read_text(encoding="utf-8")
