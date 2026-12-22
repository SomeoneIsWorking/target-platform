# FFmpeg's static libraries, built by its own configure and make with this build's toolchain.
# SOURCE_DIRECTORY is the unpacked release; FFMPEG_FEATURES are the configure options naming what is built, on top of
# nothing.
cmake_minimum_required(VERSION 3.24)
project(ffmpeg_recipe LANGUAGES C)

include(ExternalProject)
include(../target_compiler.cmake)
find_program(SHELL sh REQUIRED)
find_program(MAKE NAMES gmake make REQUIRED)
cmake_path(GET CMAKE_AR FILENAME archiver)
cmake_path(GET CMAKE_RANLIB FILENAME ranlib)
cmake_path(GET CMAKE_NM FILENAME symbols)
cmake_path(GET CMAKE_STRIP FILENAME strip)

set(architecture "${CMAKE_SYSTEM_PROCESSOR}")
set(platform "")
if(WIN32)
  enable_language(RC)
  cmake_path(GET CMAKE_RC_COMPILER FILENAME resources)
  set(platform --target-os=mingw32 --windres=${resources})
elseif(APPLE)
  set(platform --target-os=darwin)
  set(architecture "${CMAKE_OSX_ARCHITECTURES}")
elseif(CMAKE_SYSTEM_NAME STREQUAL "Linux")
  set(platform --target-os=linux)
else()
  message(FATAL_ERROR "the FFmpeg recipe does not know ${CMAKE_SYSTEM_NAME}")
endif()

# The libraries keep the configure line, so the prefix is a made-up one, and the build runs in the source so that the
# file names asserts keep are relative.
ExternalProject_Add(ffmpeg
  SOURCE_DIR "${SOURCE_DIRECTORY}"
  BUILD_IN_SOURCE TRUE
  CONFIGURE_COMMAND ${environment} ${SHELL} ./configure
    --prefix=/ffmpeg --libdir=/ffmpeg/lib --enable-cross-compile ${platform} --arch=${architecture}
    --cc=${target_cc} --host-cc=${host_cc} --ar=${archiver} --ranlib=${ranlib} --nm=${symbols} --strip=${strip}
    "--extra-ldflags=${CMAKE_EXE_LINKER_FLAGS}"
    --enable-static --disable-shared --enable-pic --disable-programs --disable-doc --disable-debug
    --disable-autodetect --disable-network --disable-x86asm --disable-everything ${FFMPEG_FEATURES}
  BUILD_COMMAND ${environment} ${MAKE} -j${jobs}
  INSTALL_COMMAND ${environment} ${MAKE} "DESTDIR=<INSTALL_DIR>" install-libs install-headers
  INSTALL_DIR "${CMAKE_BINARY_DIR}/installed")

install(DIRECTORY "${CMAKE_BINARY_DIR}/installed/ffmpeg/include" "${CMAKE_BINARY_DIR}/installed/ffmpeg/lib"
        DESTINATION . PATTERN "pkgconfig" EXCLUDE)
