"""Tests for tidydev CLI."""

from __future__ import annotations

import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from tidydev.cli import main
from tidydev.formatting import format_size, parse_size


class CliTests(unittest.TestCase):
    def test_parse_and_format_size(self) -> None:
        self.assertEqual(parse_size("512"), 512)
        self.assertEqual(parse_size("2KB"), 2048)
        self.assertEqual(parse_size("1.5MB"), int(1.5 * 1024 * 1024))
        self.assertEqual(format_size(1536), "1.5 KB")

    def test_json_output_and_clean_yes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            proj = root / "sample"
            proj.mkdir()
            (proj / "package.json").write_text("{}", encoding="utf-8")
            nm = proj / "node_modules"
            nm.mkdir()
            (nm / "dep.js").write_bytes(b"a" * 100)

            buf = io.StringIO()
            with redirect_stdout(buf):
                rc = main([str(root), "--json"])
            self.assertEqual(rc, 0)
            data = json.loads(buf.getvalue())
            self.assertEqual(len(data["items"]), 1)
            self.assertEqual(data["total_bytes"], 100)

            buf_clean = io.StringIO()
            with redirect_stdout(buf_clean):
                rc_clean = main([str(root), "--clean", "--yes"])
            self.assertEqual(rc_clean, 0)
            self.assertFalse(nm.exists())


if __name__ == "__main__":
    unittest.main()
