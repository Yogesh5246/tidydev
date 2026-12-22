"""Tests for tidydev scanner and cleaner."""

from __future__ import annotations

import os
import tempfile
import time
import unittest
from pathlib import Path

from tidydev.cleaner import remove_artifacts
from tidydev.scanner import scan_artifacts


class ScannerTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def _write_bytes(self, path: Path, size: int) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"x" * size)

    def test_detects_node_modules_with_package_json_only(self) -> None:
        valid_proj = self.root / "web-app"
        self._write_bytes(valid_proj / "package.json", 16)
        self._write_bytes(valid_proj / "node_modules" / "pkg" / "index.js", 1024)
        # Nested node_modules should not be double-counted
        self._write_bytes(
            valid_proj / "node_modules" / "pkg" / "node_modules" / "sub" / "a.js",
            512,
        )

        orphan_dir = self.root / "random-folder"
        self._write_bytes(orphan_dir / "node_modules" / "foo.js", 2048)

        matches = scan_artifacts(self.root)
        self.assertEqual(len(matches), 1)
        self.assertEqual(matches[0].path, (valid_proj / "node_modules").resolve())
        self.assertEqual(matches[0].size_bytes, 1536)
        self.assertEqual(matches[0].ecosystem, "node")

    def test_filters_by_ecosystem_and_min_size(self) -> None:
        py_proj = self.root / "api"
        self._write_bytes(py_proj / "pyproject.toml", 20)
        self._write_bytes(py_proj / ".venv" / "lib.py", 4096)
        self._write_bytes(py_proj / "__pycache__" / "a.pyc", 128)

        matches = scan_artifacts(self.root, ecosystems={"python"}, min_size_bytes=1024)
        self.assertEqual(len(matches), 1)
        self.assertEqual(matches[0].path.name, ".venv")

    def test_older_than_filter(self) -> None:
        proj = self.root / "old-rust"
        self._write_bytes(proj / "Cargo.toml", 10)
        target_dir = proj / "target"
        self._write_bytes(target_dir / "debug.bin", 2048)

        # Backdate target directory by 10 days
        old_ts = time.time() - (10 * 86400)
        os.utime(target_dir, (old_ts, old_ts))

        recent = scan_artifacts(self.root, min_age_days=15)
        self.assertEqual(recent, [])

        stale = scan_artifacts(self.root, min_age_days=5)
        self.assertEqual(len(stale), 1)

    def test_remove_artifacts_dry_run_and_actual(self) -> None:
        proj = self.root / "py-tool"
        self._write_bytes(proj / "requirements.txt", 10)
        cache_dir = proj / ".pytest_cache"
        self._write_bytes(cache_dir / "v" / "cache", 256)

        matches = scan_artifacts(self.root)
        self.assertEqual(len(matches), 1)

        dry = remove_artifacts(matches, dry_run=True)
        self.assertTrue(dry[0].removed)
        self.assertTrue(cache_dir.exists())

        actual = remove_artifacts(matches, dry_run=False)
        self.assertTrue(actual[0].removed)
        self.assertFalse(cache_dir.exists())


if __name__ == "__main__":
    unittest.main()
