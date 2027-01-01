import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import tools.classify_scope as scope


class ClassifyScopeTests(unittest.TestCase):
    def test_theme_source_change_is_eligible(self):
        with (
            patch.object(
                scope,
                "changed_files",
                return_value=["custom/public/css/seasonalforge.css"],
            ),
            tempfile.TemporaryDirectory() as temporary,
        ):
            paths = [Path(temporary) / name for name in ("dark.png", "light.png")]
            with patch.object(scope, "SCREENSHOT_PATHS", tuple(paths)):
                source_changed, missing, files = scope.classify("base", "head")
        self.assertTrue(source_changed)
        self.assertTrue(missing)
        self.assertEqual(files, ["custom/public/css/seasonalforge.css"])

    def test_screenshot_only_change_is_not_eligible_when_artifacts_exist(self):
        with tempfile.TemporaryDirectory() as temporary:
            paths = [Path(temporary) / name for name in ("dark.png", "light.png")]
            for path in paths:
                path.write_bytes(b"screenshot")
            with (
                patch.object(scope, "changed_files", return_value=["README.md"]),
                patch.object(scope, "SCREENSHOT_PATHS", tuple(paths)),
            ):
                source_changed, missing, _ = scope.classify("base", "head")
        self.assertFalse(source_changed)
        self.assertFalse(missing)


if __name__ == "__main__":
    unittest.main()
