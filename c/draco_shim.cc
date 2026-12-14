// Input is untrusted: exceptions never cross into C, and every index handed
// back is checked by the caller against dz_points.
#include <memory>
#include <draco/compression/decode.h>

extern "C" {
#include "draco_shim.h"
}

extern "C" void *dz_open(void *data, int64_t n) {
  try {
    draco::DecoderBuffer buffer;
    buffer.Init(static_cast<const char *>(data), static_cast<size_t>(n));
    draco::Decoder decoder;
    auto result = decoder.DecodeMeshFromBuffer(&buffer);
    if (!result.ok()) return nullptr;
    return std::move(result).value().release();
  } catch (...) {
    return nullptr;
  }
}

static draco::Mesh *mesh(void *m) { return static_cast<draco::Mesh *>(m); }

extern "C" int64_t dz_faces(void *m) { return mesh(m)->num_faces(); }
extern "C" int64_t dz_points(void *m) { return mesh(m)->num_points(); }

// three int32 per face
extern "C" void dz_indices(void *m, void *out) {
  int32_t *o = static_cast<int32_t *>(out);
  for (draco::FaceIndex f(0); f < mesh(m)->num_faces(); ++f)
    for (int k = 0; k < 3; ++k) *o++ = static_cast<int32_t>(mesh(m)->face(f)[k].value());
}

// comps floats per point (1 where the attribute has fewer); 0 when it cannot be read
extern "C" int64_t dz_attribute(void *m, int64_t id, int64_t comps, void *out) {
  try {
    const draco::PointAttribute *a = mesh(m)->GetAttributeByUniqueId(static_cast<uint32_t>(id));
    if (!a || comps < 1 || comps > 4 || a->num_components() < 1 || a->num_components() > 4) return 0;
    float *o = static_cast<float *>(out);
    for (draco::PointIndex p(0); p < mesh(m)->num_points(); ++p) {
      float v[4] = {1, 1, 1, 1};
      const draco::AttributeValueIndex i = a->mapped_index(p);
      if (i.value() >= a->size()) return 0;
      if (!a->ConvertValue<float>(i, a->num_components(), v)) return 0;
      for (int k = 0; k < comps; ++k) *o++ = v[k];
    }
    return 1;
  } catch (...) {
    return 0;
  }
}

extern "C" void dz_close(void *m) { delete mesh(m); }
