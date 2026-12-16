#!/usr/bin/env python3

"""Build the unsigned dash port APK from the pinned stock release inputs."""

import argparse
import hashlib
from pathlib import Path
import subprocess
import sys


REPOSITORY = Path(__file__).resolve().parents[1]
STOCK_APK = REPOSITORY / "inputs/MiuiCamera-stock.apk"
STOCK_SHA256 = "fc3922743a7a526d7eab5e818d769144ce789088dd2016607866cb731dea0b8e"
PANORAMA = REPOSITORY / "inputs/panorama.apk"
PANORAMA_SHA256 = "d3b13f58f5ff8c79017ec420b146f151664935f0bcd7eef2dacce526bfbcf610"
WORK = REPOSITORY / ".work"
DECODED = WORK / "decoded"
STOCK_SYSTEM_EXT = WORK / "stock-system_ext"


def digest(path):
    result = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            result.update(chunk)
    return result.hexdigest()


def require(path, expected):
    if not path.is_file():
        raise FileNotFoundError(f"Missing {path}; run tools/fetch-inputs.py first")
    actual = digest(path)
    if actual != expected:
        raise ValueError(f"SHA-256 mismatch for {path}: {actual}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--patchelf", type=Path)
    args = parser.parse_args()
    require(STOCK_APK, STOCK_SHA256)
    require(PANORAMA, PANORAMA_SHA256)
    if not (STOCK_SYSTEM_EXT / "lib64").is_dir():
        raise FileNotFoundError("Missing stock camera libraries; run tools/fetch-inputs.py first")

    if not DECODED.is_dir():
        WORK.mkdir(parents=True, exist_ok=True)
        subprocess.run(
            ["apktool", "d", str(STOCK_APK), "-o", str(DECODED)],
            check=True,
        )

    metadata = (DECODED / "apktool.yml").read_text()
    if "versionCode: 670004800" not in metadata or "versionName: 6.7.000480.0" not in metadata:
        raise ValueError("Decoded cache is not MiuiCamera 6.7.000480.0")
    command = [sys.executable, str(REPOSITORY / "tools/prepare.py"), str(DECODED), str(STOCK_SYSTEM_EXT)]
    patchelf = args.patchelf or (Path(__file__).absolute().parents[4] / "prebuilts/extract-tools/linux-x86/bin/patchelf-0_18")
    command.extend(["--patchelf", str(patchelf)])
    subprocess.run(command, check=True)


if __name__ == "__main__":
    main()
