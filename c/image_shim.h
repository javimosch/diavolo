/* PNG, JPEG and WebP through the reference libraries, as C calls for diavolo */
#include <stdint.h>

/* width and height (int32 each) from the headers, without decoding; 0 when unreadable */
int64_t img_info(void *data, int64_t n, void *wh);
/* px: one int32 (r<<16|g<<8|b) per pixel, al: one byte per pixel.
   0 failed, 1 opaque, 2 something is see-through */
int64_t img_decode(void *data, int64_t n, void *px, void *al, int64_t pixels);
