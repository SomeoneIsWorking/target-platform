# bzip2's static library: its release has only a makefile for the build machine's own compiler.
# SOURCE_DIRECTORY is the unpacked release.
cmake_minimum_required(VERSION 3.24)
project(bzip2_recipe LANGUAGES C)

add_library(bz2 STATIC)
foreach(unit blocksort huffman crctable randtable compress decompress bzlib)
  target_sources(bz2 PRIVATE "${SOURCE_DIRECTORY}/${unit}.c")
endforeach()
# bzlib.c names itself in no message, but asserts in a debug build would.
target_compile_options(bz2 PRIVATE "-ffile-prefix-map=${SOURCE_DIRECTORY}=bzip2")

install(TARGETS bz2 ARCHIVE DESTINATION lib)
install(FILES "${SOURCE_DIRECTORY}/bzlib.h" DESTINATION include)
