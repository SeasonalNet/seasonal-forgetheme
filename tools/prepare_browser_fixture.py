"""Prepare checksum-pinned browser fixture inputs."""

import hashlib
import os
import signal
import tarfile
import tempfile
from collections.abc import Callable
from io import BytesIO
from pathlib import Path
from typing import Protocol
from urllib.request import urlopen

URL = "https://github.com/catppuccin/gitea/releases/download/v1.0.2/catppuccin-gitea.tar.gz"
ARCHIVE_SHA256 = "1cfe00a789762b50563f5cd67422984b963937e25c2807178be1f1d60e8c5707"
CSS_MEMBER = "theme-catppuccin-mocha-maroon.css"
SHA256 = "1d4850b929dcaec396358912550a50684565397f7877c2df2d2f49e767004e16"
DESTINATION = Path(__file__).resolve().parents[1] / ".cache/theme-catppuccin-mocha-maroon.css"
FORGEJO_URL = "https://codeberg.org/forgejo/forgejo/releases/download/v15.0.15/forgejo-15.0.15-linux-amd64"
FORGEJO_SHA256 = "aa6bd5f5705836f849205bf9784a57e6beb44320b6ba3f0cb7c6174ca7d64921"
FORGEJO_DESTINATION = Path(__file__).resolve().parents[1] / ".cache/forgejo-15.0.15-linux-amd64"
PREPARATION_TIMEOUT_SECONDS = 600


class Response(Protocol):
    def read(self, size: int | None = -1, /) -> bytes: ...

    def close(self) -> None: ...


def install_bytes(destination: Path, data: bytes, digest: str, label: str, maximum_size: int) -> None:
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
    install_bytes(destination, data, digest, label, maximum_size)
    print(f"Downloaded and verified browser fixture: {destination}")


def prepare(
    destination: Path = DESTINATION,
    opener: Callable[..., Response] = urlopen,
) -> None:
    if destination.is_file():
        cached = destination.read_bytes()
        if len(cached) <= 2_000_000 and hashlib.sha256(cached).hexdigest() == SHA256:
            print(f"Verified cached browser fixture: {destination}")
            return

    print("Preparing Catppuccin browser fixture...", flush=True)
    response = opener(URL, timeout=30)
    try:
        archive_data = response.read(2_000_001)
    finally:
        response.close()
    if (
        len(archive_data) > 2_000_000
        or hashlib.sha256(archive_data).hexdigest() != ARCHIVE_SHA256
    ):
        raise RuntimeError("Catppuccin browser fixture archive failed its pinned SHA-256/size check")

    try:
        with tarfile.open(fileobj=BytesIO(archive_data), mode="r:gz") as archive:
            member = next(
                (
                    item
                    for item in archive.getmembers()
                    if item.name.lstrip("./") == CSS_MEMBER
                ),
                None,
            )
            if member is None or not member.isfile():
                raise RuntimeError("Catppuccin browser fixture archive is missing its CSS member")
            stream = archive.extractfile(member)
            if stream is None:
                raise RuntimeError("Catppuccin browser fixture CSS member is unreadable")
            data = stream.read(2_000_001)
    except (tarfile.TarError, OSError) as error:
        raise RuntimeError("Catppuccin browser fixture archive is invalid") from error

    install_bytes(destination, data, SHA256, "Catppuccin browser fixture", 2_000_000)
    print(f"Downloaded and verified browser fixture: {destination}")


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
