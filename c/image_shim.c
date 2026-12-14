/* Input is untrusted: sizes are checked before anything is allocated. */
#include <setjmp.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <jpeglib.h>
#include <png.h>
#include <webp/decode.h>
#include "image_shim.h"

#define SIDE 8192

static int kind(const unsigned char *d, int64_t n) {
  if (n > 8 && !memcmp(d, "\x89PNG", 4)) return 1;
  if (n > 4 && d[0] == 0xff && d[1] == 0xd8) return 2;
  if (n > 16 && !memcmp(d, "RIFF", 4) && !memcmp(d + 8, "WEBP", 4)) return 3;
  return 0;
}

struct fail { struct jpeg_error_mgr mgr; jmp_buf back; };
static void jpeg_fail(j_common_ptr c) { longjmp(((struct fail *)c->err)->back, 1); }
static void quiet(j_common_ptr c) { (void)c; }
/* a progressive file may repeat scans forever */
static void scan_limit(j_common_ptr c) {
  if (c->is_decompressor && ((j_decompress_ptr)c)->input_scan_number > 200) jpeg_fail(c);
}

/* rgba == NULL: only the size */
static int jpeg(const unsigned char *d, int64_t n, int *w, int *h, unsigned char *rgba) {
  struct jpeg_decompress_struct c;
  struct fail err;
  struct jpeg_progress_mgr progress;
  unsigned char *volatile row = NULL;
  c.err = jpeg_std_error(&err.mgr);
  err.mgr.error_exit = jpeg_fail;
  err.mgr.output_message = quiet;
  if (setjmp(err.back)) {
    jpeg_destroy_decompress(&c);
    free(row);
    return 0;
  }
  jpeg_create_decompress(&c);
  memset(&progress, 0, sizeof progress);
  progress.progress_monitor = scan_limit;
  c.progress = &progress;
  jpeg_mem_src(&c, (unsigned char *)d, (unsigned long)n);
  jpeg_read_header(&c, TRUE);
  *w = (int)c.image_width;
  *h = (int)c.image_height;
  if (rgba) {
    if (*w > SIDE || *h > SIDE) jpeg_fail((j_common_ptr)&c);
    c.out_color_space = JCS_RGB;
    jpeg_start_decompress(&c);
    row = malloc((size_t)*w * 3);
    if (!row) jpeg_fail((j_common_ptr)&c);
    while (c.output_scanline < c.output_height) {
      unsigned char *out = rgba + (size_t)c.output_scanline * *w * 4;
      JSAMPROW r = row;
      jpeg_read_scanlines(&c, &r, 1);
      for (int x = 0; x < *w; x++) {
        memcpy(out + x * 4, row + x * 3, 3);
        out[x * 4 + 3] = 255;
      }
    }
    jpeg_finish_decompress(&c);
  }
  jpeg_destroy_decompress(&c);
  free(row);
  return 1;
}

static int png(const unsigned char *d, int64_t n, int *w, int *h, unsigned char *rgba) {
  png_image im;
  memset(&im, 0, sizeof im);
  im.version = PNG_IMAGE_VERSION;
  if (!png_image_begin_read_from_memory(&im, d, (size_t)n)) return 0;
  *w = (int)im.width;
  *h = (int)im.height;
  int ok = 1;
  if (rgba) {
    im.format = PNG_FORMAT_RGBA;
    ok = *w <= SIDE && *h <= SIDE && png_image_finish_read(&im, NULL, rgba, 0, NULL);
  }
  png_image_free(&im);
  return ok;
}

static int read_image(const unsigned char *d, int64_t n, int *w, int *h, unsigned char *rgba) {
  switch (kind(d, n)) {
    case 1: return png(d, n, w, h, rgba);
    case 2: return jpeg(d, n, w, h, rgba);
    case 3:
      if (!WebPGetInfo(d, (size_t)n, w, h)) return 0;
      if (!rgba) return 1;
      return *w <= SIDE && *h <= SIDE && WebPDecodeRGBAInto(d, (size_t)n, rgba, (size_t)*w * *h * 4, *w * 4) != NULL;
  }
  return 0;
}

int64_t img_info(void *data, int64_t n, void *wh) {
  int w = 0, h = 0;
  if (!read_image(data, n, &w, &h, NULL) || w < 1 || h < 1) return 0;
  ((int32_t *)wh)[0] = w;
  ((int32_t *)wh)[1] = h;
  return 1;
}

int64_t img_decode(void *data, int64_t n, void *px, void *al, int64_t pixels) {
  int w = 0, h = 0;
  if (!read_image(data, n, &w, &h, NULL) || w < 1 || h < 1 || (int64_t)w * h != pixels) return 0;
  unsigned char *rgba = malloc((size_t)pixels * 4);
  if (!rgba) return 0;
  int64_t got = 0;
  if (read_image(data, n, &w, &h, rgba) && (int64_t)w * h == pixels) {
    int32_t *p = px;
    unsigned char *a = al, lowest = 255;
    for (int64_t i = 0; i < pixels; i++) {
      const unsigned char *s = rgba + i * 4;
      p[i] = s[0] << 16 | s[1] << 8 | s[2];
      a[i] = s[3];
      lowest &= s[3];
    }
    got = lowest == 255 ? 1 : 2;
  }
  free(rgba);
  return got;
}
