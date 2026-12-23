// Packs a buffer as .xz and unpacks it again.
#include <lzma.h>
#include <stdio.h>
#include <string.h>

int main(void) {
  static uint8_t original[100000];
  static uint8_t packed[200000];
  static uint8_t unpacked[sizeof original];
  for (size_t i = 0; i < sizeof original; ++i) {
    original[i] = (uint8_t)(i * i >> 7);
  }
  size_t packed_size = 0;
  if (lzma_easy_buffer_encode(6, LZMA_CHECK_CRC64, NULL, original, sizeof original, packed, &packed_size,
                              sizeof packed) != LZMA_OK) {
    return 1;
  }
  uint64_t memory = UINT64_MAX;
  size_t read = 0;
  size_t written = 0;
  if (lzma_stream_buffer_decode(&memory, 0, NULL, packed, &read, packed_size, unpacked, &written, sizeof unpacked) !=
      LZMA_OK) {
    return 1;
  }
  printf("%zu bytes through %zu\n", written, packed_size);
  return written == sizeof original && memcmp(original, unpacked, written) == 0 ? 0 : 1;
}
