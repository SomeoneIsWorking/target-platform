"""The Linux release sysroot: Ubuntu 22.04's headers and libraries, unpacked from its packages without root.

    python -m target_platform.sysroot resolve      rewrite sysroot.json for WANTED at SNAPSHOT

sysroot.json pins every package by path and sha256 in a dated snapshot of Ubuntu's archive, which keeps them for good.
libc++ is built into the sysroot from the sources of the Clang that uses it.
"""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import lzma
import os
import re
import shutil
import subprocess
import sys
import tarfile
import time
import urllib.error
import urllib.request
from collections.abc import Sequence
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path, PurePosixPath

from target_platform import libraries

PINS = Path(__file__).with_name("sysroot.json")
SNAPSHOT = "https://snapshot.ubuntu.com/ubuntu/20251201T000000Z/"
SUITES = ("jammy", "jammy-updates", "jammy-security")
# What a desktop product, and SDL below it, compiles against.
WANTED = """
    libc6-dev libstdc++-12-dev zlib1g-dev libbz2-dev libssl-dev
    libx11-dev libxext-dev libxrandr-dev libxcursor-dev libxi-dev libxfixes-dev libxss-dev libxtst-dev
    libxkbcommon-dev libwayland-dev wayland-protocols libdecor-0-dev
    libegl-dev libgl-dev libglu1-mesa-dev libopengl-dev libvulkan-dev libdrm-dev libgbm-dev
    libasound2-dev libpulse-dev libpipewire-0.3-dev libudev-dev libdbus-1-dev libibus-1.0-dev
""".split()
# Dependencies of installing or running packages, not of compiling against them.
UNUSED = re.compile(r"(perl|python3|libpython3|libperl|libllvm|libicu|libgl1-mesa-dri|libglapi|dpkg|debconf|media-types|"
                    r"tar$|bzip2$|xz-utils|gcc-12-base|libasan|libtsan|liblsan|libubsan)")
KEPT = re.compile(r"usr/(include|lib|lib64|share/pkgconfig|share/wayland|share/wayland-protocols)/")
DROPPED = re.compile(r"/(python3|perl5?|systemd|udev|girepository-1\.0|gconv|dri|cmake)/|\.py$")
LIBCXX_TARGETS = "libcxx;libcxxabi"
# What their CMake build reads of the LLVM source tree.
LIBCXX_SOURCES = re.compile(r"[^/]+/(runtimes|libcxx|libcxxabi|libc|cmake|llvm/cmake|llvm/utils)/")
LIBCXX_TESTS = re.compile(r"[^/]+/(libcxx|libcxxabi|libc)/(test|benchmarks|fuzzing)/.*/")


def resolve() -> dict:
    """Every package WANTED needs, its dependencies included, as the snapshot's indexes list them."""
    packages: dict[str, dict[str, str]] = {}
    provided: dict[str, str] = {}
    for suite in SUITES:
        for component in ("main", "universe"):
            with urllib.request.urlopen(f"{SNAPSHOT}dists/{suite}/{component}/binary-amd64/Packages.xz") as response:
                index = lzma.decompress(response.read()).decode()
            for block in index.split("\n\n"):
                fields = dict(re.findall(r"^([A-Za-z0-9-]+): (.*)$", block, re.M))
                if "Package" not in fields:
                    continue
                packages[fields["Package"]] = fields
                for name in re.split(r",\s*", fields.get("Provides", "")):
                    provided.setdefault(name.split(" ")[0], fields["Package"])
    chosen: dict[str, dict[str, str]] = {}
    queue = list(WANTED)
    while queue:
        name = queue.pop()
        name = name if name in packages else provided.get(name, "")
        if not name or name in chosen or UNUSED.match(name):
            continue
        chosen[name] = packages[name]
        for group in re.split(r",\s*", ", ".join(filter(None, map(packages[name].get, ("Depends", "Pre-Depends"))))):
            options = [re.split(r"[ :(]", option.strip())[0] for option in group.split("|")]
            queue.append(next((option for option in options if option in packages), options[0]))
    return {"snapshot": SNAPSHOT, "packages": {
        name: {"path": fields["Filename"], "sha256": fields["SHA256"]} for name, fields in sorted(chosen.items())}}


def _zstd(data: bytes) -> bytes:
    if sys.version_info >= (3, 14):
        from compression import zstd
        return zstd.decompress(data)
    if not shutil.which("zstd"):
        raise libraries.Refused("unpacking Ubuntu packages needs Python 3.14 or the zstd program")
    return subprocess.run(["zstd", "-dc"], input=data, capture_output=True, check=True).stdout


def _files(package: bytes) -> bytes:
    """The data.tar of a .deb, which is an ar archive."""
    position = len(b"!<arch>\n")
    while position < len(package):
        header = package[position:position + 60]
        name, size = header[:16].decode().strip().rstrip("/"), int(header[48:58])
        position += 60
        if name.startswith("data.tar"):
            decompress = {".zst": _zstd, ".xz": lzma.decompress}.get(Path(name).suffix, bytes)
            return decompress(package[position:position + size])
        position += size + size % 2
    raise libraries.Refused("a package without data.tar")


def _merged(path: str) -> str:
    """Where Ubuntu's merged /usr has `path`."""
    return re.sub(r"^(lib|lib64|bin|sbin)/", r"usr/\1/", path)


def _unpack(package: bytes, root: Path) -> None:
    with tarfile.open(fileobj=io.BytesIO(_files(package))) as archive:
        for member in archive:
            path = _merged(str(PurePosixPath(member.name)))
            if member.isdir() or not KEPT.match(path) or DROPPED.search(path) or ".." in PurePosixPath(path).parts:
                continue
            target = root / path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.unlink(missing_ok=True)
            if member.issym():
                link = member.linkname
                if link.startswith("/"):
                    link = os.path.relpath(root / _merged(link[1:]), target.parent)
                if not Path(os.path.normpath(target.parent / link)).is_relative_to(root):
                    raise libraries.Refused(f"{path} links outside the sysroot")
                target.symlink_to(link)
            elif member.isreg():
                target.write_bytes(archive.extractfile(member).read())
            else:
                raise libraries.Refused(f"{path} is neither a file nor a symbolic link")


def _download(address: str) -> bytes:
    """The archive answers 503 when it is asked for much at once."""
    for wait in (2, 5, 15, 30):
        try:
            with urllib.request.urlopen(address) as response:
                return response.read()
        except urllib.error.HTTPError as error:
            if error.code != 503:
                raise
            time.sleep(wait)
    with urllib.request.urlopen(address) as response:
        return response.read()


def _fetch(package: dict[str, str]) -> bytes:
    data = _download(SNAPSHOT + package["path"])
    if (actual := hashlib.sha256(data).hexdigest()) != package["sha256"]:
        raise libraries.Refused(f"{package['path']}: sha256 {actual}, pinned {package['sha256']}")
    return data


def _libcxx_sources(archive: Path, directory: Path) -> Path:
    """The parts of the LLVM source archive that libc++ needs, a small share of it."""
    with tarfile.open(archive) as source:
        for member in source:
            if LIBCXX_SOURCES.match(member.name) and not LIBCXX_TESTS.match(member.name):
                source.extract(member, directory, filter="data")
    return next(directory.iterdir())


def build(root: Path, work: Path, toolchain_arguments: Sequence[str], llvm_url: str, llvm_sha256: str) -> None:
    """Unpack the pinned packages into `root` and build libc++ there."""
    pins = json.loads(PINS.read_text(encoding="utf-8"))
    if pins["snapshot"] != SNAPSHOT:
        raise libraries.Refused("sysroot.json is of another snapshot; run `python -m target_platform.sysroot resolve`")
    root.mkdir(parents=True)
    with ThreadPoolExecutor(8) as pool:
        for package in pool.map(_fetch, pins["packages"].values()):
            _unpack(package, root)
    for name in ("lib", "lib64"):
        (root / name).symlink_to(f"usr/{name}")
    source = _libcxx_sources(libraries.fetch(llvm_url, llvm_sha256, work / "downloads"), work / "llvm")
    libraries.run(["cmake", "-S", source / "runtimes", "-B", work / "libcxx", "-G", "Ninja", "-DCMAKE_BUILD_TYPE=Release",
                   *toolchain_arguments, f"-DLLVM_ENABLE_RUNTIMES={LIBCXX_TARGETS}", f"-DCMAKE_INSTALL_PREFIX={root / 'usr'}",
                   # The libc++ being built is not there to link CMake's own checks yet. Its messages name their source
                   # files, which must not tell the builder's folders to whoever gets a package.
                   f"-DCMAKE_CXX_FLAGS=-ffile-prefix-map={source}=llvm-project", "-DCMAKE_TRY_COMPILE_TARGET_TYPE=STATIC_LIBRARY",
                   "-DCMAKE_POSITION_INDEPENDENT_CODE=ON", "-DLLVM_INCLUDE_TESTS=OFF",
                   "-DLIBCXX_ENABLE_SHARED=OFF", "-DLIBCXXABI_ENABLE_SHARED=OFF", "-DLIBCXXABI_USE_LLVM_UNWINDER=OFF",
                   "-DLIBCXX_ENABLE_STATIC_ABI_LIBRARY=ON", "-DLIBCXX_INCLUDE_TESTS=OFF", "-DLIBCXX_INCLUDE_BENCHMARKS=OFF",
                   "-DLIBCXXABI_INCLUDE_TESTS=OFF", "-DLIBCXX_INSTALL_LIBRARY_DIR=lib/x86_64-linux-gnu",
                   "-DLIBCXXABI_INSTALL_LIBRARY_DIR=lib/x86_64-linux-gnu"])
    libraries.run(["cmake", "--build", work / "libcxx", "--target", "install"])


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=("resolve",))
    parser.parse_args()
    pins = resolve()
    PINS.write_text(json.dumps(pins, indent=1) + "\n", encoding="utf-8")
    print(f"{PINS}: {len(pins['packages'])} packages")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
