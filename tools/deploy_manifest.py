"""Build the canonical ownership manifest for the OCI installer payload."""

import argparse
import hashlib
import json
import os
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ALLOWED_ROOTS = ("public/", "templates/")


def git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, check=True, capture_output=True, text=True
    ).stdout.strip()


def release_version() -> str:
    from importlib.util import module_from_spec, spec_from_file_location

    spec = spec_from_file_location("seasonal_version", ROOT / "tools" / "version.py")
    if spec is None or spec.loader is None:
        raise RuntimeError("cannot load tools/version.py")
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.current_version()


def compatibility_versions() -> list[str]:
    try:
        data = json.loads((ROOT / "upstream.lock.json").read_text())
        version = data["version"]
    except (OSError, KeyError, TypeError, json.JSONDecodeError) as exc:
        raise RuntimeError("invalid upstream.lock.json compatibility metadata") from exc
    if not isinstance(version, str) or not version:
        raise RuntimeError("upstream.lock.json has no compatibility version")
    return [version]


def build_manifest() -> dict:
    files = []
    custom = ROOT / "custom"
    for path in sorted(custom.rglob("*")):
        if not path.is_file() or path.is_symlink():
            continue
        relative = path.relative_to(custom).as_posix()
        if not relative.startswith(ALLOWED_ROOTS):
            raise RuntimeError(f"deploy payload path outside policy: {relative}")
        data = path.read_bytes()
        files.append(
            {
                "path": relative,
                "sha256": hashlib.sha256(data).hexdigest(),
                "size": len(data),
                "mode": f"{path.stat().st_mode & 0o7777:04o}",
            }
        )
    if not files:
        raise RuntimeError("deploy payload is empty")
    return {
        "schema": 1,
        "version": release_version(),
        "revision": os.environ.get("SEASONAL_FORGETHEME_REVISION")
        or git("rev-parse", "--verify", "HEAD"),
        "forgejo_compatibility": compatibility_versions(),
        "files": files,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    manifest = build_manifest()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(manifest, indent=2) + "\n")
    print(f"Wrote deploy manifest: {args.output}")


if __name__ == "__main__":
    main()
