# target_platform_utf8_manifest(<target>): file names in the Windows program are UTF-8, as SDL and lucent pass them.
# Without it a program cannot open C:\Users\Łukasz. Windows reads the setting from 10 1903 on.
# It is language neutral: a linker drops it when the program has a manifest of its own, which then has to set
# activeCodePage itself.
include_guard(GLOBAL)

set_property(GLOBAL PROPERTY TARGET_PLATFORM_UTF8_MANIFEST_RESOURCE "${CMAKE_CURRENT_LIST_DIR}/windows_utf8_manifest.rc")

function(target_platform_utf8_manifest target)
  if(NOT WIN32)
    return()
  endif()
  if(NOT CMAKE_RC_COMPILER_LOADED)
    message(FATAL_ERROR "target_platform_utf8_manifest(${target}): call enable_language(RC) first")
  endif()
  get_property(resource GLOBAL PROPERTY TARGET_PLATFORM_UTF8_MANIFEST_RESOURCE)
  target_sources(${target} PRIVATE "${resource}")
endfunction()
