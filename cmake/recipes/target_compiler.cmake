# What a recipe hands to a source's own configure and make:
#   target_cc    a script that runs this build's C compiler with its launcher, target, sysroot and macOS version
#   host_cc      a script that runs a C compiler whose programs run on the build machine
#   environment  a command prefix that puts the script and the compiler's tools on PATH
#   jobs         how many compiles to run at once
# Libraries keep their compile command, so they see tool names only, never a path of the build machine.
set(_flags "")
if(CMAKE_C_COMPILER_TARGET)
  list(APPEND _flags "--target=${CMAKE_C_COMPILER_TARGET}")
endif()
if(CMAKE_SYSROOT)
  list(APPEND _flags "--sysroot=${CMAKE_SYSROOT}")
endif()
if(APPLE)
  foreach(_architecture IN LISTS CMAKE_OSX_ARCHITECTURES)
    list(APPEND _flags -arch ${_architecture})
  endforeach()
  if(CMAKE_OSX_DEPLOYMENT_TARGET)
    list(APPEND _flags "-mmacosx-version-min=${CMAKE_OSX_DEPLOYMENT_TARGET}")
  endif()
  if(CMAKE_OSX_SYSROOT)
    list(APPEND _flags -isysroot "${CMAKE_OSX_SYSROOT}")
  endif()
endif()
set(_command ${CMAKE_C_COMPILER_LAUNCHER} "${CMAKE_C_COMPILER}" ${_flags})
list(TRANSFORM _command REPLACE "(.+)" "'\\1'")
list(JOIN _command " " _command)
set(target_cc target-cc)
file(WRITE "${CMAKE_BINARY_DIR}/tools/${target_cc}" "#!/bin/sh\nexec ${_command} \"$@\"\n")
file(CHMOD "${CMAKE_BINARY_DIR}/tools/${target_cc}" PERMISSIONS OWNER_READ OWNER_WRITE OWNER_EXECUTE)

if(CMAKE_HOST_SYSTEM_NAME STREQUAL CMAKE_SYSTEM_NAME)
  set(host_cc ${target_cc})
else()
  find_program(HOST_C_COMPILER NAMES cc gcc clang REQUIRED NO_CMAKE_FIND_ROOT_PATH
               DOC "C compiler for programs that run on the build machine")
  set(host_cc host-cc)
  file(WRITE "${CMAKE_BINARY_DIR}/tools/${host_cc}" "#!/bin/sh\nexec '${HOST_C_COMPILER}' \"$@\"\n")
  file(CHMOD "${CMAKE_BINARY_DIR}/tools/${host_cc}" PERMISSIONS OWNER_READ OWNER_WRITE OWNER_EXECUTE)
endif()

cmake_path(GET CMAKE_C_COMPILER PARENT_PATH _tools)
set(environment ${CMAKE_COMMAND} -E env "PATH=${CMAKE_BINARY_DIR}/tools:${_tools}:$ENV{PATH}")

if(DEFINED ENV{CMAKE_BUILD_PARALLEL_LEVEL})
  set(jobs "$ENV{CMAKE_BUILD_PARALLEL_LEVEL}")
else()
  cmake_host_system_information(RESULT jobs QUERY NUMBER_OF_LOGICAL_CORES)
endif()
