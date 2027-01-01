"""Create a deterministic local source/bundle archive; never publish it."""

import gzip
import hashlib
import io
import json
import tarfile
from pathlib import Path

try:
    from tools.deploy_manifest import build_manifest
except ModuleNotFoundError:
    from deploy_manifest import build_manifest

ROOT = Path(__file__).resolve().parents[1]
DIRECTORIES = (
    "custom",
    "assets/source",
    "docs",
    "config",
    "docker",
    "LICENSES",
    "tools",
    "tests",
    ".github",
    ".forgejo",
)
FILES = (
    "README.md", "AGENTS.md", "DESIGN.md", "NOTICE.md", "LICENSE", "Makefile",
    ".dockerignore", "package.json", "pnpm-lock.yaml", "pyproject.toml", "uv.lock",
    "playwright.config.mjs", "upstream.lock.json",
)


def archive_bytes():
    paths = [ROOT / name for name in FILES]
    for directory in DIRECTORIES:
        paths.extend(
            p for p in (ROOT / directory).rglob("*")
            if p.is_file() and "__pycache__" not in p.parts
        )
    output = io.BytesIO()
    with (
        gzip.GzipFile(fileobj=output, mode="wb", filename="", mtime=0) as compressed,
        tarfile.open(fileobj=compressed, mode="w|", format=tarfile.USTAR_FORMAT) as archive,
    ):
        for path in sorted(paths):
            if path.is_symlink():
                raise RuntimeError(f"Refusing symlink: {path}")
            if not path.is_file():
                raise RuntimeError(f"Missing package input: {path}")
            data = path.read_bytes()
            info = tarfile.TarInfo("seasonal-forgetheme/" + path.relative_to(ROOT).as_posix())
            info.size = len(data)
            info.mode = 0o644
            info.mtime = 0
            info.uid = info.gid = 0
            info.uname = info.gname = ""
            archive.addfile(info, io.BytesIO(data))
    return output.getvalue()


def archive_name():
    """Name the archive from the Git-derived version, not a manifest field."""
    import importlib.util

    spec = importlib.util.spec_from_file_location(
        "seasonal_version", Path(__file__).resolve().parent / "version.py"
    )
    if spec is None or spec.loader is None:
        raise RuntimeError("Cannot load tools/version.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    version = module.current_version()
    return "seasonal-forgetheme-" + version.split("+", 1)[0].replace(".dev", "-dev") + ".tar.gz"


def main():
    data = archive_bytes()
    destination = ROOT / "dist" / archive_name()
    destination.parent.mkdir(exist_ok=True)
    destination.write_bytes(data)
    checksum = hashlib.sha256(data).hexdigest()
    destination.with_suffix(".gz.sha256").write_text(f"{checksum}  {destination.name}\n")
    manifest_path = destination.parent / "deploy-manifest.json"
    manifest_path.write_text(json.dumps(build_manifest(), indent=2) + "\n")
    print(f"Created local archive: {destination.relative_to(ROOT)}")
    print(f"Created ownership manifest: {manifest_path.relative_to(ROOT)}")
    print("Not published. Resolve project/brand licensing before redistribution.")


if __name__ == "__main__":
    main()
