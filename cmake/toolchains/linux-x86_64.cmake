# Linux x86-64 for glibc 2.35 and newer: llvm-mingw's Clang and lld against an Ubuntu 22.04 sysroot.
# `python -m target_platform provision linux-release` provisions both and passes LLVM_MINGW_ROOT and LINUX_SYSROOT.
set(CMAKE_SYSTEM_NAME Linux)
set(CMAKE_SYSTEM_PROCESSOR x86_64)

if(NOT LLVM_MINGW_ROOT OR NOT LINUX_SYSROOT)
  message(FATAL_ERROR "linux-x86_64.cmake: pass -DLLVM_MINGW_ROOT=<directory> and -DLINUX_SYSROOT=<directory>; "
                      "`python -m target_platform provision linux-release` provisions them.")
endif()
list(APPEND CMAKE_TRY_COMPILE_PLATFORM_VARIABLES LLVM_MINGW_ROOT LINUX_SYSROOT)

set(CMAKE_SYSROOT "${LINUX_SYSROOT}")
set(CMAKE_C_COMPILER "${LLVM_MINGW_ROOT}/bin/clang")
set(CMAKE_CXX_COMPILER "${LLVM_MINGW_ROOT}/bin/clang++")
set(CMAKE_C_COMPILER_TARGET x86_64-linux-gnu)
set(CMAKE_CXX_COMPILER_TARGET x86_64-linux-gnu)
set(CMAKE_AR "${LLVM_MINGW_ROOT}/bin/llvm-ar" CACHE FILEPATH "")
set(CMAKE_RANLIB "${LLVM_MINGW_ROOT}/bin/llvm-ranlib" CACHE FILEPATH "")

# The compiler's own defaults are its Windows runtimes. libc++ is static, so a package needs no newer libstdc++.
# A message of a package that names a header of the sysroot must not tell the builder's folders.
set(CMAKE_C_FLAGS_INIT "-ffile-prefix-map=${LINUX_SYSROOT}=sysroot")
set(CMAKE_CXX_FLAGS_INIT "-stdlib=libc++ ${CMAKE_C_FLAGS_INIT}")
foreach(_target_platform_kind EXE SHARED MODULE)
  set(CMAKE_${_target_platform_kind}_LINKER_FLAGS_INIT
      "-fuse-ld=lld --rtlib=libgcc --unwindlib=libgcc -static-libstdc++")
endforeach()

set(CMAKE_FIND_ROOT_PATH_MODE_PROGRAM NEVER)
set(CMAKE_FIND_ROOT_PATH_MODE_LIBRARY ONLY)
set(CMAKE_FIND_ROOT_PATH_MODE_INCLUDE ONLY)
set(CMAKE_FIND_ROOT_PATH_MODE_PACKAGE ONLY)
set(ENV{PKG_CONFIG_PATH} "")
set(ENV{PKG_CONFIG_SYSROOT_DIR} "${LINUX_SYSROOT}")
set(ENV{PKG_CONFIG_LIBDIR}
    "${LINUX_SYSROOT}/usr/lib/x86_64-linux-gnu/pkgconfig:${LINUX_SYSROOT}/usr/share/pkgconfig")
