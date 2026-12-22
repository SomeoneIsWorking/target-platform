// Opens itself, and a file it writes in the user's folder, by their UTF-8 names; exits 0 when every step worked.
#include <windows.h>

#include <cstdio>
#include <cstdlib>
#include <filesystem>
#include <fstream>
#include <string>

int main(int, char **arguments) {
  const std::string home = std::getenv("USERPROFILE");
  const std::string file = home + "\\\xc5\x81ukasz \xe6\x97\xa5.txt";
  const std::wstring wide = std::wstring(_wgetenv(L"USERPROFILE")) + L"\\\u0141ukasz \u65e5.txt";
  std::ofstream(file) << "x";
  std::FILE *opened = std::fopen(file.c_str(), "rb");
  const bool written = GetFileAttributesW(wide.c_str()) != INVALID_FILE_ATTRIBUTES;
  const bool itself = std::ifstream(arguments[0]).good();
  std::printf("%s: code page %u, itself %d, opened %d, right name %d\n", home.c_str(), GetACP(), itself, opened != nullptr,
              written);
  std::fflush(stdout);
  if (!itself || opened == nullptr || !written) {
    return 1;
  }
  std::fclose(opened);
  DeleteFileW(wide.c_str());
  // Throws under another code page.
  return std::filesystem::path(wide).string() == file ? 0 : 1;
}
