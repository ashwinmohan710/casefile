"""Fetch the recorded attack logs and the public rules at fixed commits."""

import shutil
import subprocess
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data"

SOURCES = {
    "recordings": (
        "https://github.com/OTRF/Security-Datasets",
        "d9d40ef123d2c87d5d3df28c96bcab4f0faccc87",
        ["datasets/atomic/windows", "datasets/atomic/_metadata"],
    ),
    "sigma": (
        "https://github.com/SigmaHQ/sigma",
        "7e5653f48a85fd2e12f79f2ead7451776e49dce0",
        ["rules/windows/process_creation"],
    ),
}


def git(*args: str, cwd: Path) -> None:
    subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True)


def fetch() -> None:
    for name, (url, commit, folders) in SOURCES.items():
        target = DATA / name
        if (target / ".fetched").exists():
            continue
        shutil.rmtree(target, ignore_errors=True)  # a half-finished download
        target.mkdir(parents=True)
        git("init", "-q", cwd=target)
        git("remote", "add", "origin", url, cwd=target)
        git("sparse-checkout", "set", *folders, cwd=target)
        git("fetch", "-q", "--depth", "1", "--filter=blob:none", "origin", commit, cwd=target)
        git("checkout", "-q", "FETCH_HEAD", cwd=target)
        (target / ".fetched").touch()
        print("fetched", name)
