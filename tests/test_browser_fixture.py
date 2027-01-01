"""Exercise checksum-gated test fixture caching without network access."""

import hashlib
import io
import tarfile
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from tools import prepare_browser_fixture as FIXTURE


class BrowserFixtureTests(unittest.TestCase):
    def test_download_is_verified_before_atomic_install(self):
        data = b"verified disposable fixture"
        archive_buffer = io.BytesIO()
        with tarfile.open(fileobj=archive_buffer, mode="w:gz") as archive:
            member = tarfile.TarInfo(FIXTURE.CSS_MEMBER)
            member.size = len(data)
            archive.addfile(member, io.BytesIO(data))
        archive_data = archive_buffer.getvalue()
        with tempfile.TemporaryDirectory() as temporary:
            destination = Path(temporary) / "nested" / "fixture.css"

            def opener(url, timeout):
                self.assertEqual(url, FIXTURE.URL)
                self.assertEqual(timeout, 30)
                return io.BytesIO(archive_data)

            with (
                patch.object(FIXTURE, "SHA256", hashlib.sha256(data).hexdigest()),
                patch.object(
                    FIXTURE, "ARCHIVE_SHA256", hashlib.sha256(archive_data).hexdigest()
                ),
            ):
                FIXTURE.prepare(destination, opener)
            self.assertEqual(destination.read_bytes(), data)
            self.assertEqual(destination.stat().st_mode & 0o777, 0o644)
            self.assertEqual(list(destination.parent.iterdir()), [destination])

    def test_valid_cache_does_not_download_again(self):
        data = b"cached disposable fixture"
        with tempfile.TemporaryDirectory() as temporary:
            destination = Path(temporary) / "fixture.css"
            destination.write_bytes(data)
            with patch.object(FIXTURE, "SHA256", hashlib.sha256(data).hexdigest()):
                FIXTURE.prepare(destination, lambda *_args, **_kwargs: self.fail("unexpected download"))
            self.assertEqual(destination.read_bytes(), data)

    def test_mismatched_download_fails_without_overwriting_cache(self):
        with tempfile.TemporaryDirectory() as temporary:
            destination = Path(temporary) / "fixture.css"
            destination.write_bytes(b"existing cache")
            with self.assertRaisesRegex(RuntimeError, "failed its pinned SHA-256/size check"):
                FIXTURE.prepare(destination, lambda *_args, **_kwargs: io.BytesIO(b"untrusted"))
            self.assertEqual(destination.read_bytes(), b"existing cache")

    def test_forgejo_binary_is_cached_and_executable(self):
        data = b"disposable Forgejo binary"
        with tempfile.TemporaryDirectory() as temporary:
            destination = Path(temporary) / "forgejo"
            with patch.object(FIXTURE, "FORGEJO_SHA256", hashlib.sha256(data).hexdigest()):
                FIXTURE.prepare_forgejo(destination, lambda *_args, **_kwargs: io.BytesIO(data))
            self.assertEqual(destination.read_bytes(), data)
            self.assertEqual(destination.stat().st_mode & 0o777, 0o755)


if __name__ == "__main__":
    unittest.main()
