"""Git-derived versioning: tags are the only version source."""

import os
import unittest
from pathlib import Path

from tools import version as VERSION


class VersionTests(unittest.TestCase):
    def test_exact_tag(self):
        self.assertEqual(VERSION.derive("v1.2.3"), "1.2.3")

    def test_distance_from_tag(self):
        self.assertEqual(
            VERSION.derive("v1.2.3-4-gabcdef1"), "1.2.3.dev4+abcdef1"
        )

    def test_dirty_tree(self):
        self.assertEqual(VERSION.derive("v1.2.3", dirty=True), "1.2.3+dirty")
        self.assertEqual(
            VERSION.derive("v1.2.3-2-gabcdef1", dirty=True),
            "1.2.3.dev2+abcdef1.dirty",
        )

    def test_non_semver_tag_rejected(self):
        with self.assertRaises(ValueError):
            VERSION.derive("release-1")

    def test_docker_tag_sanitized(self):
        self.assertEqual(VERSION.docker_tag("1.2.3.dev4+abcdef1"), "1.2.3-dev4-abcdef1")

    def test_env_override_validated(self):
        os.environ["SEASONAL_FORGETHEME_VERSION"] = "9.9.9"
        self.addCleanup(os.environ.pop, "SEASONAL_FORGETHEME_VERSION")
        self.assertEqual(VERSION.current_version(), "9.9.9")
        os.environ["SEASONAL_FORGETHEME_VERSION"] = "not-a-version"
        with self.assertRaises(ValueError):
            VERSION.current_version()

    def test_manifests_carry_no_version(self):
        import json

        manifest = json.loads(Path("package.json").read_text())
        self.assertNotIn("version", manifest)
        # pyproject.toml keeps a uv-required placeholder; it is not authoritative.
        self.assertIn('version = "0.1.0"', Path("pyproject.toml").read_text())


if __name__ == "__main__":
    unittest.main()
