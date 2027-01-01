"""Prepare checksum-pinned browser fixture inputs."""

import hashlib
import os
import signal
import tempfile
from collections.abc import Callable
from pathlib import Path
from typing import Protocol
from urllib.request import urlopen

URL = "https://git.seasonalnet.org/assets/css/theme-catppuccin-mocha-maroon.css"
SHA256 = "1d4850b929dcaec396358912550a50684565397f7877c2df2d2f49e767004e16"
DESTINATION = Path(__file__).resolve().parents[1] / ".cache/theme-catppuccin-mocha-maroon.css"
FORGEJO_URL = "https://codeberg.org/forgejo/forgejo/releases/download/v15.0.15/forgejo-15.0.15-linux-amd64"
FORGEJO_SHA256 = "aa6bd5f5705836f849205bf9784a57e6beb44320b6ba3f0cb7c6174ca7d64921"
FORGEJO_DESTINATION = Path(__file__).resolve().parents[1] / ".cache/forgejo-15.0.15-linux-amd64"
PREPARATION_TIMEOUT_SECONDS = 120


class Response(Protocol):
    def read(self, size: int | None = -1, /) -> bytes: ...

    def close(self) -> None: ...


def install_verified(
    destination: Path,
    url: str,
    digest: str,
    label: str,
    opener: Callable[..., Response],
    maximum_size: int,
) -> None:
    if destination.is_file():
        cached = destination.read_bytes()
        if len(cached) <= maximum_size and hashlib.sha256(cached).hexdigest() == digest:
            print(f"Verified cached browser fixture: {destination}")
            return

    print(f"Preparing {label}...", flush=True)
    response = opener(url, timeout=30)
    try:
        data = response.read(maximum_size + 1)
    finally:
        response.close()
    if len(data) > maximum_size or hashlib.sha256(data).hexdigest() != digest:
        raise RuntimeError(f"{label} failed its pinned SHA-256/size check")

    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(dir=destination.parent, delete=False) as stream:
            temporary = Path(stream.name)
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, destination)
        destination.chmod(0o644)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)
    print(f"Downloaded and verified browser fixture: {destination}")


def prepare(
    destination: Path = DESTINATION,
    opener: Callable[..., Response] = urlopen,
) -> None:
    install_verified(destination, URL, SHA256, "Catppuccin browser fixture", opener, 2_000_000)


def prepare_forgejo(
    destination: Path = FORGEJO_DESTINATION,
    opener: Callable[..., Response] = urlopen,
) -> None:
    install_verified(
        destination,
        FORGEJO_URL,
        FORGEJO_SHA256,
        "Forgejo browser fixture",
        opener,
        300_000_000,
    )
    destination.chmod(0o755)


if __name__ == "__main__":
    def timeout_handler(_signum, _frame):
        raise TimeoutError(
            f"Browser fixture preparation timed out after "
            f"{PREPARATION_TIMEOUT_SECONDS} seconds"
        )

    signal.signal(signal.SIGALRM, timeout_handler)
    signal.alarm(PREPARATION_TIMEOUT_SECONDS)
    try:
        prepare()
        prepare_forgejo()
    finally:
        signal.alarm(0)
