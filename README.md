# target-platform

Pinned toolchains and target libraries for building a product on its release platforms from a Linux host:
Linux for the host's own architecture with the host's compiler, Linux x86-64 releases for glibc 2.35 and newer
(`linux-release`) with llvm-mingw's Clang, an Ubuntu 22.04 sysroot unpacked from its packages without root and a static
libc++, Windows x86-64 with
[llvm-mingw](https://github.com/mstorsjo/llvm-mingw) (Clang, libc++, UCRT, static), macOS for the Mac's own
architecture, Android arm64-v8a with the pinned NDK, `android-port`'s toolchain file and the native prefix it shares
between all projects (`~/.local/share/android-port-deps`, or `$ANDROID_PORT_DEPS_DIR`). SDL's Linux build leaves out
the XScreenSaver extension: SDL inhibits the screensaver over D-Bus first.

| file | owns |
|---|---|
| `target_platform/provision.py` | the toolchain pins, the dependency root, keyed library prefixes, the CMake definitions |
| `target_platform/libraries.py` | building `libraries.json`'s pinned, checksummed sources into a prefix (stdlib only, so a container image can run it alone) |
| `target_platform/sysroot.py`, `sysroot.json` | the Ubuntu sysroot: its pinned packages (`python -m target_platform.sysroot resolve` rewrites them), unpacking, libc++ |
| `target_platform/windows_imports.py` | `audit(executable, toolchain)`: the DLLs a Windows executable imports, refused unless Windows ships them all (`SYSTEM_DLLS`, the Universal CRT) |
| `target_platform/libraries.json` | the library pins: url, sha256, platforms, CMake options, licence files |
| `cmake/recipes/<name>/` | a CMake project that builds a source with none of its own (OpenSSL, bzip2, and FFmpeg under the LGPL with only what the games' WMA streams and SFD movies need) |
| `cmake/toolchains/llvm-mingw-x86_64.cmake` | the Windows toolchain file |
| `cmake/windows_utf8_manifest.cmake` | `target_platform_utf8_manifest(<target>)`: UTF-8 file names in a Windows program |
| `cmake/toolchains/linux-x86_64.cmake` | the `linux-release` toolchain file |

## Use

```sh
uv run --project <this checkout> --frozen python -m target_platform provision windows [--library SDL3 ...]
```

prints one CMake definition per line (`CMAKE_TOOLCHAIN_FILE`, `LLVM_MINGW_ROOT`, `CMAKE_PREFIX_PATH`,
`CMAKE_FIND_ROOT_PATH`, ...). A RelWithDebInfo build with them keeps functions and lines as debug
information; a caller that wants all of it sets `CMAKE_<LANG>_FLAGS_RELWITHDEBINFO` itself afterwards. Missing pieces are downloaded, checksummed and built first. A prefix lives under
the dependency root (`--root`, else `TARGET_PLATFORM_DEPENDENCY_ROOT`, else `~/.cache/target-platform/deps`),
keyed by the toolchain, the builder and the selected libraries' pins and recipes, so every build tree with the same
inputs reuses it and a new pin rebuilds only the prefixes that hold it. Python callers import `target_platform.provision` and pass their own root
(`provision(platform, root, environment, names)`).

A new library is an entry in `libraries.json`: a release tarball pinned by sha256, static on Windows and macOS. The
Vulkan loader (`vulkan-loader`, asked for with `vulkan-headers`) is a dylib, since programs open it by name.
`licenses` lists the files of its source that go to the prefix's `share/licenses/<name>/`, for a library that installs
none itself. An `on_request` library is built only when `--library` names it. `recipe` names the `cmake/recipes`
project that builds a source without a CMake build; it gets the source as `SOURCE_DIRECTORY`, and
`cmake/recipes/target_compiler.cmake` gives it the build's compiler as one command.

`.github/workflows/macos.yml`, started by hand, builds every macOS library on a hosted Mac and refuses one that needs a
newer macOS or holds a path of the build machine. `checks/macos_libraries` then finds a device through the loader and
MoltenVK, and packs and unpacks with liblzma.

## Windows compilers

Windows programs are built with the llvm-mingw pinned here. MSYS2's GCC 16.2.0-7 reads the wrong memory when code takes
a pointer into an `extern` thread-local array and indexes that:

```c
extern _Thread_local unsigned values[16];
unsigned wrong(unsigned i) { return (values + 8)[i]; }  /* the initial image, not the thread's copy */
unsigned right(unsigned i) { return values[i + 8]; }
```

It happens in C and C++ from `-O1` up, on every thread, for reads and writes; `-O0` and an array defined in the same file are
right. It is in the compiler's own assembly: the address comes from `.refptr.values`. MSYS2 builds GCC 16 with native
thread-local storage (`--enable-tls`). Fedora's MinGW GCC 15 and 16 emulate it, so they neither show the fault nor
clear GCC of it. `-fno-tree-ter` and `-mcmodel=small` each avoided it in the cases tried. Reported as
[MINGW-packages 34789](https://github.com/msys2/MINGW-packages/issues/34789). re-harness
`cpp_policy.py --audit-config` reports a workflow that installs MSYS2's GCC.

## UTF-8 file names on Windows

A Windows program without this setting fails for a user whose folder is `C:\Users\Łukasz`. Each product calls, after
`enable_language(RC)`:

```cmake
target_platform_utf8_manifest(<target>)
```

The Windows toolchain file defines it; it does nothing on another platform, but a build without that toolchain file has
to include `cmake/windows_utf8_manifest.cmake` first, or keep the call under `if(WIN32)`. An icon's `.rc` stays as it
is. With MSVC or clang-cl, CMake merges the manifest into the one it makes (not yet tried). A program with a manifest of its own keeps that one, which then has to set `activeCodePage` itself. Windows reads
the setting from 10 1903 on.

`checks/windows_utf8_manifest` shows it: configured with the definitions `provision windows` prints and run under Wine
from a folder named `Łukasz` with `USER=Łukasz` and a new `WINEPREFIX`, `utf8.exe` and `own.exe` exit 0 and
`bare.exe` does not. A name such as René can pass without the manifest: é is in the Western code page.

Built with AI assistance (Claude and other LLMs).

MIT licence.
