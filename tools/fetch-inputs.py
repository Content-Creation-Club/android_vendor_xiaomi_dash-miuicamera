#!/usr/bin/env python3

"""Extract the pinned OS4 camera inputs and fetch its unchanged Panorama split."""

import argparse
import hashlib
from pathlib import Path
import subprocess
import urllib.request
import zipfile


REPOSITORY = "Content-Creation-Club/android_vendor_xiaomi_dash-miuicamera"
PANORAMA_TAG = "OS3.0.305.0.WPLCNXM"
CAMERA = "MiuiCamera-6.7.000480.0-OS4.0.4.0.XPLCNXM-stock.apk"
ARCHIVE = "Camera-libs-OS4.0.4.0.XPLCNXM-stock.zip"
DEST = Path(__file__).resolve().parents[1] / "inputs"
STOCK_SYSTEM_EXT = DEST.parent / ".work/stock-system_ext"
STOCK_LIBRARIES = (
    "libcamera_algoup_jni.xiaomi.so",
    "libcamera_mianode_jni.xiaomi.so",
    "libcamera_ispinterface_jni.xiaomi.so",
    "libmtkisp_metadata_sys.so",
    "vendor.mediatek.hardware.camera.isphal@1.0.so",
    "vendor.mediatek.hardware.camera.isphal-V1-ndk.so",
)


def digest(path):
    result = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            result.update(chunk)
    return result.hexdigest()


def expected(name):
    manifest = DEST.parent / "checksums.sha256"
    return dict(line.split()[::-1] for line in manifest.read_text().splitlines())[name]


def require(path, name):
    if digest(path) != expected(name):
        raise ValueError(f"SHA-256 mismatch for {path}")


def extract_firmware(firmware):
    def read(partition, path):
        return subprocess.check_output([
            "dump.erofs", "--cat", f"--path={path}", str(firmware / f"{partition}.img"),
        ])

    (DEST / CAMERA).write_bytes(read("product", "/priv-app/MiuiCamera/MiuiCamera.apk"))
    require(DEST / CAMERA, CAMERA)
    with zipfile.ZipFile(DEST / ARCHIVE, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for name in STOCK_LIBRARIES:
            info = zipfile.ZipInfo(f"lib64/{name}", date_time=(2009, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o100644 << 16
            archive.writestr(info, read("system_ext", f"/lib64/{name}"))
    require(DEST / ARCHIVE, ARCHIVE)


def fetch_panorama():
    name = "Panorama-8.4.1_17-stock.apk"
    target = DEST / name
    if not target.is_file():
        url = f"https://github.com/{REPOSITORY}/releases/download/{PANORAMA_TAG}/{name}"
        partial = target.with_suffix(".apk.part")
        urllib.request.urlretrieve(url, partial)
        require(partial, name)
        partial.replace(target)
    require(target, name)
    return target


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--firmware", type=Path, help="OS4.0.4.0.XPLCNXM directory containing product.img and system_ext.img")
    args = parser.parse_args()
    DEST.mkdir(parents=True, exist_ok=True)
    if args.firmware is not None:
        extract_firmware(args.firmware)
    for name in (CAMERA, ARCHIVE):
        if not (DEST / name).is_file():
            parser.error("Pass --firmware with the extracted OS4.0.4.0.XPLCNXM firmware")
        require(DEST / name, name)
    panorama = fetch_panorama()
    for alias, target in (("MiuiCamera-stock.apk", DEST / CAMERA), ("panorama.apk", panorama)):
        link = DEST / alias
        if link.is_symlink():
            link.unlink()
        elif link.exists():
            require(link, target.name)
            continue
        link.symlink_to(target.name)
    with zipfile.ZipFile(DEST / ARCHIVE) as archive:
        assert set(archive.namelist()) == {f"lib64/{n}" for n in STOCK_LIBRARIES}
        for name in STOCK_LIBRARIES:
            target = STOCK_SYSTEM_EXT / "lib64" / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(archive.read(f"lib64/{name}"))
    print("OS4 camera inputs ready.")


if __name__ == "__main__":
    main()
