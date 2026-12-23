// vulkan_device <libvulkan.dylib>: opens the loader by path and names each device its portability drivers have.
#define VK_NO_PROTOTYPES
#include <dlfcn.h>
#include <stdio.h>
#include <vulkan/vulkan.h>

int main(int argc, char** argv) {
  void* loader = argc == 2 ? dlopen(argv[1], RTLD_NOW) : NULL;
  if (loader == NULL) {
    fprintf(stderr, "no loader: %s\n", argc == 2 ? dlerror() : "name it");
    return 1;
  }
  PFN_vkGetInstanceProcAddr address = (PFN_vkGetInstanceProcAddr)dlsym(loader, "vkGetInstanceProcAddr");
  if (address == NULL) {
    fprintf(stderr, "no vkGetInstanceProcAddr\n");
    return 1;
  }
  PFN_vkCreateInstance create = (PFN_vkCreateInstance)address(NULL, "vkCreateInstance");
  const char* extension = VK_KHR_PORTABILITY_ENUMERATION_EXTENSION_NAME;
  const VkApplicationInfo application = {.sType = VK_STRUCTURE_TYPE_APPLICATION_INFO, .apiVersion = VK_API_VERSION_1_1};
  const VkInstanceCreateInfo wanted = {.sType = VK_STRUCTURE_TYPE_INSTANCE_CREATE_INFO,
                                       .flags = VK_INSTANCE_CREATE_ENUMERATE_PORTABILITY_BIT_KHR,
                                       .pApplicationInfo = &application,
                                       .enabledExtensionCount = 1,
                                       .ppEnabledExtensionNames = &extension};
  VkInstance instance = VK_NULL_HANDLE;
  VkResult result = create(&wanted, NULL, &instance);
  if (result != VK_SUCCESS) {
    fprintf(stderr, "vkCreateInstance: %d\n", result);
    return 1;
  }
  PFN_vkEnumeratePhysicalDevices enumerate =
      (PFN_vkEnumeratePhysicalDevices)address(instance, "vkEnumeratePhysicalDevices");
  PFN_vkGetPhysicalDeviceProperties describe =
      (PFN_vkGetPhysicalDeviceProperties)address(instance, "vkGetPhysicalDeviceProperties");
  PFN_vkDestroyInstance destroy = (PFN_vkDestroyInstance)address(instance, "vkDestroyInstance");
  VkPhysicalDevice devices[8];
  uint32_t count = 8;
  result = enumerate(instance, &count, devices);
  if (result != VK_SUCCESS) {
    fprintf(stderr, "vkEnumeratePhysicalDevices: %d\n", result);
    count = 0;
  }
  for (uint32_t i = 0; i < count; ++i) {
    VkPhysicalDeviceProperties properties;
    describe(devices[i], &properties);
    printf("%s\n", properties.deviceName);
  }
  destroy(instance, NULL);
  return count > 0 ? 0 : 1;
}
