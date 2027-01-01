"""CI, release and Gitleaks workflow contracts."""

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
        ci = text(".forgejo/workflows/ci.yml")
        security = text(".forgejo/workflows/security.yml")
        self.assertIn("runs-on: [docker, normal, general]", ci)
        self.assertIn("runs-on: [docker, normal, builder]", ci)
        self.assertIn("runs-on: [docker, normal, general]", security)
        self.assertNotIn("runs-on: [docker, normal, builder]", security)
        for body in (ci, security):
            self.assertNotIn("slow", body)
            self.assertNotIn("python314-normal", body)

    def test_github_labels(self):
        for name in (".github/workflows/ci.yml", ".github/workflows/security.yml"):
            self.assertIn("runs-on: ubuntu-latest", text(name))

    def test_regular_and_docker_gates(self):
        for name in WORKFLOWS:
            body = text(name)
            if name.endswith("/security.yml"):
                self.assertNotIn("make test-browser", body, name)
                self.assertNotIn("make test-browser-subpath", body, name)
                continue
            self.assertTrue("make quality" in body or "make security" in body, name)
            self.assertTrue("make test" in body or "make security" in body, name)
            self.assertIn("make test-browser", body, name)
            self.assertIn("make test-browser-subpath", body, name)

    def test_security_uses_gitleaks_not_homemade_scan(self):
        for name in (".forgejo/workflows/security.yml", ".github/workflows/security.yml"):
            body = text(name)
            self.assertIn("GITLEAKS_VERSION: 8.30.1", body)
            self.assertIn("gitleaks dir . --config .gitleaks.toml", body)
            self.assertNotIn("make security", body)
            self.assertNotIn("make test-browser", body)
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
        forgejo_release = text('.forgejo/workflows/release.yml')
        github_release = text('.github/workflows/release.yml')
        self.assertIn('Create Forgejo release', forgejo_release)
        self.assertIn('gh release create', github_release)
        self.assertIn(
            'registry.lan.seasonalnet.org/seasonalnet/seasonal-forgetheme',
            forgejo_release,
        )
        self.assertIn('ghcr.io/seasonalnet/seasonal-forgetheme', github_release)
        for body in (forgejo_release, github_release):
            self.assertIn('needs: [regular, docker, security]', body)
            self.assertIn('docker push', body)
            self.assertIn('Published OCI image:', body)

    def test_screenshot_workflow_classifies_and_commits_in_one_job(self):
        name = ".forgejo/workflows/screenshots.yml"
        body = text(name)
        self.assertTrue((ROOT / name).is_file(), name)
        self.assertIn("tools/classify_scope.py", body)
        self.assertIn("--output", body)
        self.assertIn("needs: classify", body)
        self.assertIn("make test-browser", body)
        self.assertIn("git add docs/screenshots", body)
        self.assertIn("git commit -m", body)
        self.assertIn("git push origin", body)

    def test_version_gate_in_ci(self):
        for name in (".forgejo/workflows/ci.yml", ".github/workflows/ci.yml"):
            self.assertIn("make version", text(name))


if __name__ == "__main__":
    unittest.main()
