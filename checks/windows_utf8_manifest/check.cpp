// Writes and reads a file by its UTF-8 name in the user's folder; exits 0 when every step worked.
#include <windows.h>

#include <cstdio>
#include <cstdlib>
#include <filesystem>
#include <fstream>
#include <string>

int main() {
  const std::string home = std::getenv("USERPROFILE");
  const std::string file = home + "\\Ren\xc3\xa9 \xe6\x97\xa5.txt";
  const std::wstring wide = std::wstring(_wgetenv(L"USERPROFILE")) + L"\\Ren\u00e9 \u65e5.txt";
  std::ofstream(file) << "x";
  std::FILE *opened = std::fopen(file.c_str(), "rb");
  const bool written = GetFileAttributesW(wide.c_str()) != INVALID_FILE_ATTRIBUTES;
  std::printf("%s: code page %u, opened %d, right name %d\n", home.c_str(), GetACP(), opened != nullptr, written);
  std::fflush(stdout);
  if (opened == nullptr || !written) {
    return 1;
  }
  std::fclose(opened);
  DeleteFileW(wide.c_str());
  // Throws under another code page.
  return std::filesystem::path(wide).string() == file ? 0 : 1;
}
