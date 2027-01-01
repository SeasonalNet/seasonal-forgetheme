"""Exercise archive reproducibility and boundaries without installed Node dependencies."""

import io
import os
import tarfile
import tempfile
import unittest
from pathlib import Path

from tools import package as PACKAGER


class PackageTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.original_root = PACKAGER.ROOT
        self.addCleanup(setattr, PACKAGER, "ROOT", self.original_root)
        PACKAGER.ROOT = Path(self.temporary.name)
        os.environ["SEASONAL_FORGETHEME_VERSION"] = "1.2.3"
        self.addCleanup(os.environ.pop, "SEASONAL_FORGETHEME_VERSION")
        for name in PACKAGER.FILES:
            (PACKAGER.ROOT / name).write_text(name)
        for name in PACKAGER.DIRECTORIES:
            directory = PACKAGER.ROOT / name
            directory.mkdir(parents=True)
            (directory / "fixture.txt").write_text(name)

    def test_bytes_and_metadata_are_deterministic(self):
        first = PACKAGER.archive_bytes()
        (PACKAGER.ROOT / "README.md").touch()
        self.assertEqual(first, PACKAGER.archive_bytes())
        with tarfile.open(fileobj=io.BytesIO(first), mode="r:gz") as archive:
            names = archive.getnames()
            self.assertEqual(names, sorted(names))
            for member in archive.getmembers():
                self.assertEqual(member.mode, 0o644)
                self.assertEqual(member.mtime, 0)
                self.assertEqual(member.uid, 0)
                self.assertTrue(member.name.startswith("seasonal-forgetheme/"))

    def test_archive_name_uses_derived_version(self):
        self.assertEqual(PACKAGER.archive_name(), "seasonal-forgetheme-1.2.3.tar.gz")
        os.environ["SEASONAL_FORGETHEME_VERSION"] = "1.2.3.dev4+abcdef1"
        self.assertEqual(
            PACKAGER.archive_name(), "seasonal-forgetheme-1.2.3-dev4.tar.gz"
        )

    def test_missing_lockfile_fails_closed(self):
        (PACKAGER.ROOT / "pnpm-lock.yaml").unlink()
        with self.assertRaisesRegex(RuntimeError, "Missing package input"):
            PACKAGER.archive_bytes()

    def test_missing_uv_lock_fails_closed(self):
        (PACKAGER.ROOT / "uv.lock").unlink()
        with self.assertRaisesRegex(RuntimeError, "Missing package input"):
            PACKAGER.archive_bytes()

    def test_symlink_is_not_archived(self):
        target = PACKAGER.ROOT / "README.md"
        (PACKAGER.ROOT / "custom/link.txt").symlink_to(target)
        with self.assertRaisesRegex(RuntimeError, "Refusing symlink"):
            PACKAGER.archive_bytes()

    def test_runtime_cache_and_python_bytecode_are_excluded(self):
        for directory in (".cache", ".artifacts", "tools/__pycache__"):
            path = PACKAGER.ROOT / directory
            path.mkdir(parents=True)
            (path / "must-not-ship").write_text("test-only")
        with tarfile.open(fileobj=io.BytesIO(PACKAGER.archive_bytes()), mode="r:gz") as archive:
            self.assertFalse(any("must-not-ship" in name for name in archive.getnames()))


if __name__ == "__main__":
    unittest.main()
