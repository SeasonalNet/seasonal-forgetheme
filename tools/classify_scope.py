"""Classify whether tracked theme changes require README screenshots."""

from __future__ import annotations

import argparse
import subprocess
from pathlib import Path

SOURCE_PREFIXES = (
    "custom/templates/",
    "custom/public/css/",
    "custom/public/assets/",
)
SCREENSHOT_PATHS = (
    Path("docs/screenshots/home-dark.png"),
    Path("docs/screenshots/home-light.png"),
    Path("docs/screenshots/home-mobile-dark.png"),
    Path("docs/screenshots/home-mobile-light.png"),
)


def changed_files(base: str | None, head: str) -> list[str]:
    if base and base.strip("0"):
        command = ["git", "diff", "--name-only", base, head]
    else:
        command = [
            "git",
            "diff-tree",
            "--root",
            "--no-commit-id",
            "--name-only",
            "-r",
            head,
        ]
    result = subprocess.run(command, check=True, capture_output=True, text=True)
    return [line for line in result.stdout.splitlines() if line]


def classify(base: str | None, head: str) -> tuple[bool, bool, list[str]]:
    files = changed_files(base, head)
    source_changed = any(
        path.startswith(prefix) for path in files for prefix in SOURCE_PREFIXES
    )
    missing_artifacts = any(not path.is_file() for path in SCREENSHOT_PATHS)
    return source_changed, missing_artifacts, files


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--base")
    parser.add_argument("--head", default="HEAD")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()

    source_changed, missing_artifacts, files = classify(args.base, args.head)
    eligible = source_changed or missing_artifacts
    values = {
        "eligible": str(eligible).lower(),
        "source_changed": str(source_changed).lower(),
        "missing_artifacts": str(missing_artifacts).lower(),
    }
    if args.output:
        with args.output.open("a", encoding="utf-8") as output:
            for key, value in values.items():
                output.write(f"{key}={value}\n")
    print(f"source_changed={values['source_changed']}")
    print(f"missing_artifacts={values['missing_artifacts']}")
    print(f"eligible={values['eligible']}")
    print("changed_files=" + ",".join(files))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
