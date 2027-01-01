"""Derive the software version from Git tags; manifests carry no version.

Release tags are ``v<major>.<minor>.<patch>`` (optionally with a SemVer
prerelease). Development builds are derived from the nearest tag:

* exact tag            -> ``1.2.3``
* ``v1.2.3-4-gabcdef`` -> ``1.2.3.dev4+abcdef``
* no tag, N commits   -> ``0.0.0.devN+<sha>``

A dirty working tree appends ``+dirty`` (or ``.dirty`` to an existing local
segment). ``SEASONAL_FORGETHEME_VERSION`` overrides the derivation for
tests and hermetic builds; it must be a valid derived version.
"""

import os
import re
import subprocess
import sys

TAG_RE = re.compile(r"^v(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)(?:-(.+))?$")
DERIVED_RE = re.compile(
    r"^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)"
    r"(\.dev(0|[1-9]\d*))?"
    r"(\+[0-9a-zA-Z][0-9a-zA-Z.-]*)?$",
    re.IGNORECASE,
)
DESCRIBE_RE = re.compile(
    r"^(?P<tag>v.+?)(?:-(?P<distance>\d+)-g(?P<sha>[0-9a-f]+))?(?P<dirty>-dirty)?$"
)


def derive(describe_output: str, *, dirty: bool = False) -> str:
    """Convert a ``git describe --tags`` line into a derived version."""
    match = DESCRIBE_RE.match(describe_output.strip())
    if not match or not TAG_RE.match(match.group("tag")):
        raise ValueError(f"Cannot derive version from git describe output: {describe_output!r}")
    base = match.group("tag")[1:]
    if match.group("distance") is not None:
        version = f"{base}.dev{match.group('distance')}+{match.group('sha')}"
    else:
        version = base
    if dirty or match.group("dirty"):
        version += ".dirty" if "+" in version else "+dirty"
    return version


def validate(value: str) -> str:
    if not DERIVED_RE.match(value.strip()):
        raise ValueError(f"Invalid derived version: {value!r}")
    return value.strip()


def _git(*args: str) -> str:
    proc = subprocess.run(["git", *args], capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)} failed: {proc.stderr.strip()}")
    return proc.stdout.strip()


def current_version() -> str:
    override = os.environ.get("SEASONAL_FORGETHEME_VERSION")
    if override:
        return validate(override)
    try:
        describe = _git("describe", "--tags", "--match", "v[0-9]*")
    except RuntimeError:
        # No tag yet: count commits from the root commit.
        try:
            count = _git("rev-list", "--count", "HEAD")
            sha = _git("rev-parse", "--short", "HEAD")
        except RuntimeError as error:
            raise RuntimeError(
                "No Git tag and no commit history to derive a version from; "
                "set SEASONAL_FORGETHEME_VERSION for hermetic builds"
            ) from error
        dirty = _git("status", "--porcelain") != ""
        version = f"0.0.0.dev{count}+{sha}"
        return version + (".dirty" if dirty else "")
    return derive(describe)


def docker_tag(version: str) -> str:
    """Sanitize a derived version for use as a Docker image tag."""
    return version.replace(".dev", "-dev").replace("+", "-").strip("-") or "unversioned"


def main(argv: list[str]) -> int:
    if argv and argv[0] in ("--docker-tag", "check"):
        try:
            version = current_version()
        except RuntimeError as error:
            print(f"error: {error}", file=sys.stderr)
            return 1
        if argv[0] == "--docker-tag":
            print(docker_tag(version))
        else:
            print(f"Derived version: {version}")
        return 0
    if argv:
        print(f"usage: {sys.argv[0]} [--docker-tag|check]", file=sys.stderr)
        return 2
    print(current_version())
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
