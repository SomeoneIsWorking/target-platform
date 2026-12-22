# target-platform

Pinned toolchains and target libraries for building a product on its release platforms from a Linux host:
Linux for the host's own architecture with the host's compiler, Linux x86-64 releases for glibc 2.35 and newer
(`linux-release`) with llvm-mingw's Clang, an Ubuntu 22.04 sysroot unpacked from its packages without root and a static
libc++, Windows x86-64 with
[llvm-mingw](https://github.com/mstorsjo/llvm-mingw) (Clang, libc++, UCRT, static), macOS for the Mac's own
architecture, Android arm64-v8a with the pinned NDK and `android-port`'s native prefix (pinned revision, named in the prefix's path). SDL's Linux build leaves out
the XScreenSaver extension: SDL inhibits the screensaver over D-Bus first.

| file | owns |
|---|---|
| `target_platform/provision.py` | the toolchain pins, the dependency root, keyed library prefixes, the CMake definitions |
| `target_platform/libraries.py` | building `libraries.json`'s pinned, checksummed sources into a prefix (stdlib only, so a container image can run it alone) |
| `target_platform/sysroot.py`, `sysroot.json` | the Ubuntu sysroot: its pinned packages (`python -m target_platform.sysroot resolve` rewrites them), unpacking, libc++ |
| `target_platform/windows_imports.py` | `audit(executable, toolchain)`: the DLLs a Windows executable imports, refused unless Windows ships them all (`SYSTEM_DLLS`, the Universal CRT) |
| `target_platform/libraries.json` | the library pins: url, sha256, platforms, CMake options, licence files |
| `cmake/recipes/<name>/` | a CMake project that builds a source with none of its own (OpenSSL, bzip2, and FFmpeg as LGPL static libraries with only the ASF demuxer and the Windows Media Audio decoders) |
| `cmake/toolchains/llvm-mingw-x86_64.cmake` | the Windows toolchain file |
| `cmake/toolchains/linux-x86_64.cmake` | the `linux-release` toolchain file |

## Use

```sh
uv run --project <this checkout> --frozen python -m target_platform provision windows [--library SDL3 ...]
```

prints one CMake definition per line (`CMAKE_TOOLCHAIN_FILE`, `LLVM_MINGW_ROOT`, `CMAKE_PREFIX_PATH`,
`CMAKE_FIND_ROOT_PATH`, ...). Missing pieces are downloaded, checksummed and built first. A prefix lives under
the dependency root (`--root`, else `TARGET_PLATFORM_DEPENDENCY_ROOT`, else `~/.cache/target-platform/deps`),
keyed by the toolchain, the builder and the selected libraries' pins and recipes, so every build tree with the same
inputs reuses it and a new pin rebuilds only the prefixes that hold it. Python callers import `target_platform.provision` and pass their own root
(`provision(platform, root, environment, names)`).

A new library is an entry in `libraries.json`: a release tarball pinned by sha256, static on Windows and macOS.
`licenses` lists the files of its source that go to the prefix's `share/licenses/<name>/`, for a library that installs
none itself. An `on_request` library is built only when `--library` names it. `recipe` names the `cmake/recipes`
project that builds a source without a CMake build; it gets the source as `SOURCE_DIRECTORY`.

Built with AI assistance (Claude and other LLMs).

MIT licence.
