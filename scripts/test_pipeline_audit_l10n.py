from __future__ import annotations

import contextlib
import io
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from scripts import l10n_pipeline as api


import struct


class LocaleAudit(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.file = self.root / "en.json"
        self.file.write_text('{"name":"Hello {actor}"}')

    def test_stems(self):
        files = []
        for folder, data in [("a", "{}"), ("b", self.file.read_text())]:
            path = self.root / folder / "fr.json"
            path.parent.mkdir()
            path.write_text(data)
            files.append(str(path))
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(api.main(["audit-l10n", str(self.file), files[1]]), 0)
            self.assertEqual(api.main(["audit-l10n", str(self.file), *files]), 1)

    def test_speed(self):
        rows = [dict(text="ok", duration_s=1)]
        for data in (rows, *({k: rows} for k in ("lines", "subtitles", "nodes", "entries"))):
            self.file.write_text(json.dumps(data))
            self.assertFalse(api.audit_kinsoku(self.file, max_cjk_cps=float("nan"))["valid"])
            self.assertTrue(api.audit_kinsoku(self.file)["valid"])

    def test_catalog(self):
        self.assertFalse(api.audit_l10n_catalogs({"a": "hello"}, {"fr": {"a": None}})["valid"])
        self.assertTrue(api.audit_l10n_catalogs({"a": "hello"}, {"fr": {"a": "bonjour"}})["valid"])

    def test_breaks(self):
        for separator in ("\r", "\n", "\u2028"):
            value = "x" + separator + "\u3002"
            self.assertFalse(api.audit_l10n_catalogs({"a": "x"}, {"ja": {"a": value}})["valid"])

    def test_sfnt(self):
        def font(length, offset):
            data = struct.pack(">IHHHH", 65536, 1, 0, 0, 0)
            data += struct.pack(">4sIII", b"name", 0, 28, length)
            data += struct.pack(">HHHHHHHHH", 0, 1, offset, 1, 0, 0, 1, 1, 0) + b"A"
            path = self.root / "font.ttf"
            path.write_bytes(data)
            return api.audit_font_rfn(path, reserved_names=["restricted"])["valid"]
        self.assertFalse(font(19, 1))
        self.assertFalse(font(6, 0))
        self.assertTrue(font(19, 18))
