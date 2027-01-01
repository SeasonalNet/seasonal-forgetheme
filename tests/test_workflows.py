"""CI/security workflows: Forgejo and GitHub, regular + Docker gates."""

import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORKFLOWS = {
    ".forgejo/workflows/ci.yml": "forgejo-ci",
    ".forgejo/workflows/security.yml": "forgejo-security",
    ".github/workflows/ci.yml": "github-ci",
    ".github/workflows/security.yml": "github-security",
    ".forgejo/workflows/release.yml": "forgejo-release",
    ".github/workflows/release.yml": "github-release",
}


def text(name):
    return (ROOT / name).read_text()


class WorkflowTests(unittest.TestCase):
    def test_all_workflows_exist(self):
        for name in WORKFLOWS:
            self.assertTrue((ROOT / name).is_file(), name)

    def test_forgejo_labels_follow_policy(self):
        for name in (".forgejo/workflows/ci.yml", ".forgejo/workflows/security.yml"):
            body = text(name)
            self.assertIn("runs-on: [docker, normal, general]", body)
            self.assertIn("runs-on: [docker, normal, builder]", body)
            self.assertNotIn("slow", body)
            self.assertNotIn("python314-normal", body)

    def test_github_labels(self):
        for name in (".github/workflows/ci.yml", ".github/workflows/security.yml"):
            self.assertIn("runs-on: ubuntu-latest", text(name))

    def test_regular_and_docker_gates(self):
        for name in WORKFLOWS:
            body = text(name)
            # CI runs quality/test directly; security runs them via `make security`.
            self.assertTrue("make quality" in body or "make security" in body, name)
            self.assertTrue("make test" in body or "make security" in body, name)
            self.assertIn("make test-browser", body, name)
            self.assertIn("make test-browser-subpath", body, name)

    def test_security_uses_gitleaks_not_homemade_scan(self):
        for name in (".forgejo/workflows/security.yml", ".github/workflows/security.yml"):
            body = text(name)
            self.assertIn("GITLEAKS_VERSION: 8.30.1", body)
            self.assertIn("make security", body)
        self.assertFalse((ROOT / "tools" / "security_scan.py").exists())

    def test_security_config_present(self):
        self.assertIn("useDefault = true", (ROOT / ".gitleaks.toml").read_text())

    def test_release_waits_for_validation_and_publishes_assets(self):
        for name in (".forgejo/workflows/release.yml", ".github/workflows/release.yml"):
            body = text(name)
            self.assertIn('tags:', body, name)
            self.assertIn('needs: [regular, docker, security]', body, name)
            self.assertIn('make package', body, name)
            self.assertIn('dist/*', body, name)
        self.assertIn('Create Forgejo release', text('.forgejo/workflows/release.yml'))
        self.assertIn('gh release create', text('.github/workflows/release.yml'))

    def test_version_gate_in_ci(self):
        for name in (".forgejo/workflows/ci.yml", ".github/workflows/ci.yml"):
            self.assertIn("make version", text(name))


if __name__ == "__main__":
    unittest.main()
