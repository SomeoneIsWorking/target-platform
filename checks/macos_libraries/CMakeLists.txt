# Uses the pinned Vulkan loader and liblzma as a product does. MOLTENVK is the pinned MoltenVK dylib.
cmake_minimum_required(VERSION 3.24)
project(macos_libraries_check LANGUAGES C)
find_package(VulkanHeaders CONFIG REQUIRED)
find_package(VulkanLoader CONFIG REQUIRED)
find_package(liblzma CONFIG REQUIRED)
file(WRITE "${CMAKE_BINARY_DIR}/moltenvk.json"
     "{\"file_format_version\": \"1.0.0\", \"ICD\": {\"library_path\": \"${MOLTENVK}\", \"api_version\": \"1.4.0\", \"is_portability_driver\": true}}\n")

add_executable(vulkan_device vulkan_device.c)
target_link_libraries(vulkan_device PRIVATE Vulkan::Headers)
add_executable(lzma_round_trip lzma_round_trip.c)
target_link_libraries(lzma_round_trip PRIVATE liblzma::liblzma)

enable_testing()
add_test(NAME vulkan_device COMMAND vulkan_device $<TARGET_FILE:Vulkan::Loader>)
set_tests_properties(vulkan_device PROPERTIES ENVIRONMENT "VK_DRIVER_FILES=${CMAKE_BINARY_DIR}/moltenvk.json")
add_test(NAME lzma_round_trip COMMAND lzma_round_trip)
