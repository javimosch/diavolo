/* the few calls diavolo needs from libdraco, as C */
#include <stdint.h>

void *dz_open(void *data, int64_t n);
int64_t dz_faces(void *m);
int64_t dz_points(void *m);
void dz_indices(void *m, void *out);
int64_t dz_attribute(void *m, int64_t id, int64_t comps, void *out);
void dz_close(void *m);
