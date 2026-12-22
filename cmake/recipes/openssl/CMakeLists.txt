# OpenSSL's static libraries, built by its own Configure and make with this build's toolchain.
# SOURCE_DIRECTORY is the unpacked release; OPENSSL_TARGET is a target of its Configurations/.
cmake_minimum_required(VERSION 3.24)
project(openssl_recipe LANGUAGES C RC)

include(ExternalProject)
find_program(PERL perl REQUIRED)
find_program(MAKE NAMES gmake make REQUIRED)

if(DEFINED ENV{CMAKE_BUILD_PARALLEL_LEVEL})
  set(jobs "$ENV{CMAKE_BUILD_PARALLEL_LEVEL}")
else()
  cmake_host_system_information(RESULT jobs QUERY NUMBER_OF_LOGICAL_CORES)
endif()

# libcrypto keeps its compile command and these directories, so they must not name the build machine, nor a directory
# any user can write to. Configure refuses a Windows path on another host, but make takes one.
set(directories
  "OPENSSLDIR=C:/Program Files/Common Files/SSL"
  "ENGINESDIR=C:/Program Files/OpenSSL/engines"
  "MODULESDIR=C:/Program Files/OpenSSL/modules")
cmake_path(GET CMAKE_C_COMPILER PARENT_PATH tools)
cmake_path(GET CMAKE_C_COMPILER FILENAME compiler)
cmake_path(GET CMAKE_AR FILENAME archiver)
cmake_path(GET CMAKE_RANLIB FILENAME ranlib)
cmake_path(GET CMAKE_RC_COMPILER FILENAME resources)
set(environment ${CMAKE_COMMAND} -E env "PATH=${tools}:$ENV{PATH}")

ExternalProject_Add(openssl
  SOURCE_DIR "${SOURCE_DIRECTORY}"
  CONFIGURE_COMMAND ${environment}
    "CC=${CMAKE_C_COMPILER_LAUNCHER} ${compiler}" "AR=${archiver}" "RANLIB=${ranlib}" "RC=${resources}"
    ${PERL} <SOURCE_DIR>/Configure ${OPENSSL_TARGET}
    no-shared no-module no-engine no-tests no-docs no-apps --prefix=/openssl --libdir=lib
  BUILD_COMMAND ${environment} ${MAKE} -j${jobs} ${directories} build_libs
  INSTALL_COMMAND ${CMAKE_COMMAND} -E copy_directory <SOURCE_DIR>/include/openssl <INSTALL_DIR>/include/openssl
  COMMAND ${CMAKE_COMMAND} -E copy_directory <BINARY_DIR>/include/openssl <INSTALL_DIR>/include/openssl
  COMMAND ${CMAKE_COMMAND} -E make_directory <INSTALL_DIR>/lib
  COMMAND ${CMAKE_COMMAND} -E copy <BINARY_DIR>/libssl.a <BINARY_DIR>/libcrypto.a <INSTALL_DIR>/lib
  INSTALL_DIR "${CMAKE_BINARY_DIR}/installed")

install(DIRECTORY "${CMAKE_BINARY_DIR}/installed/" DESTINATION . PATTERN "*.in" EXCLUDE)
