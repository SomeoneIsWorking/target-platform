# OpenSSL's static libraries, built by its own Configure and make with this build's toolchain.
# SOURCE_DIRECTORY is the unpacked release.
cmake_minimum_required(VERSION 3.24)
project(openssl_recipe LANGUAGES C)

include(ExternalProject)
include(../target_compiler.cmake)
find_program(PERL perl REQUIRED)
find_program(MAKE NAMES gmake make REQUIRED)
cmake_path(GET CMAKE_AR FILENAME archiver)
cmake_path(GET CMAKE_RANLIB FILENAME ranlib)

# libcrypto keeps these directories, so they must not name the build machine, nor one any user can write to.
set(directories "")
set(tools "CC=${target_cc}" "AR=${archiver}" "RANLIB=${ranlib}")
if(WIN32)
  enable_language(RC)
  cmake_path(GET CMAKE_RC_COMPILER FILENAME resources)
  list(APPEND tools "RC=${resources}")
  set(target mingw64)
  # Configure refuses a Windows path on another host, but make takes one.
  set(directories
    "OPENSSLDIR=C:/Program Files/Common Files/SSL"
    "ENGINESDIR=C:/Program Files/OpenSSL/engines"
    "MODULESDIR=C:/Program Files/OpenSSL/modules")
elseif(APPLE)
  set(target "darwin64-${CMAKE_OSX_ARCHITECTURES}-cc")
else()
  message(FATAL_ERROR "the OpenSSL recipe has no Configure target for ${CMAKE_SYSTEM_NAME}")
endif()

ExternalProject_Add(openssl
  SOURCE_DIR "${SOURCE_DIRECTORY}"
  CONFIGURE_COMMAND ${environment} ${tools} ${PERL} <SOURCE_DIR>/Configure ${target}
    no-shared no-module no-engine no-tests no-docs no-apps --prefix=/openssl --libdir=lib
  BUILD_COMMAND ${environment} ${MAKE} -j${jobs} ${directories} build_libs
  INSTALL_COMMAND ${CMAKE_COMMAND} -E copy_directory <SOURCE_DIR>/include/openssl <INSTALL_DIR>/include/openssl
  COMMAND ${CMAKE_COMMAND} -E copy_directory <BINARY_DIR>/include/openssl <INSTALL_DIR>/include/openssl
  COMMAND ${CMAKE_COMMAND} -E make_directory <INSTALL_DIR>/lib
  COMMAND ${CMAKE_COMMAND} -E copy <BINARY_DIR>/libssl.a <BINARY_DIR>/libcrypto.a <INSTALL_DIR>/lib
  INSTALL_DIR "${CMAKE_BINARY_DIR}/installed")

install(DIRECTORY "${CMAKE_BINARY_DIR}/installed/" DESTINATION . PATTERN "*.in" EXCLUDE)
