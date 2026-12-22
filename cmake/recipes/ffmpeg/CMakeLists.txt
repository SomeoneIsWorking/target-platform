# FFmpeg's static libraries, built by its own configure and make with this build's toolchain.
# SOURCE_DIRECTORY is the unpacked release; FFMPEG_TARGET is configure's --target-os; FFMPEG_FEATURES
# are the configure options naming what is built, on top of nothing.
cmake_minimum_required(VERSION 3.24)
project(ffmpeg_recipe LANGUAGES C RC)

include(ExternalProject)
find_program(SHELL sh REQUIRED)
find_program(MAKE NAMES gmake make REQUIRED)

if(DEFINED ENV{CMAKE_BUILD_PARALLEL_LEVEL})
  set(jobs "$ENV{CMAKE_BUILD_PARALLEL_LEVEL}")
else()
  cmake_host_system_information(RESULT jobs QUERY NUMBER_OF_LOGICAL_CORES)
endif()

# Every library keeps its configure line, so that line must not name the build machine: the tools are
# found on PATH by name, the prefix is a made-up one, and the build runs in the source so that the
# file names asserts keep are relative.
cmake_path(GET CMAKE_C_COMPILER PARENT_PATH tools)
cmake_path(GET CMAKE_C_COMPILER FILENAME compiler)
cmake_path(GET CMAKE_AR FILENAME archiver)
cmake_path(GET CMAKE_RANLIB FILENAME ranlib)
cmake_path(GET CMAKE_NM FILENAME symbols)
cmake_path(GET CMAKE_STRIP FILENAME strip)
cmake_path(GET CMAKE_RC_COMPILER FILENAME resources)
set(environment ${CMAKE_COMMAND} -E env "PATH=${tools}:$ENV{PATH}")

ExternalProject_Add(ffmpeg
  SOURCE_DIR "${SOURCE_DIRECTORY}"
  BUILD_IN_SOURCE TRUE
  CONFIGURE_COMMAND ${environment} ${SHELL} ./configure
    --prefix=/ffmpeg --libdir=/ffmpeg/lib
    --enable-cross-compile --target-os=${FFMPEG_TARGET} --arch=${CMAKE_SYSTEM_PROCESSOR}
    "--cc=${CMAKE_C_COMPILER_LAUNCHER} ${compiler}" --ar=${archiver} --ranlib=${ranlib} --nm=${symbols}
    --strip=${strip} --windres=${resources}
    --enable-static --disable-shared --disable-programs --disable-doc --disable-debug --disable-autodetect
    --disable-network --disable-x86asm --disable-everything ${FFMPEG_FEATURES}
  BUILD_COMMAND ${environment} ${MAKE} -j${jobs}
  INSTALL_COMMAND ${environment} ${MAKE} "DESTDIR=<INSTALL_DIR>" install-libs install-headers
  INSTALL_DIR "${CMAKE_BINARY_DIR}/installed")

install(DIRECTORY "${CMAKE_BINARY_DIR}/installed/ffmpeg/include" "${CMAKE_BINARY_DIR}/installed/ffmpeg/lib"
        DESTINATION . PATTERN "pkgconfig" EXCLUDE)
