// Small fast helpers for the skin maps: put mesh values on a picture, and noise in space.
#include <math.h>
#include <stdlib.h>
#include <stdint.h>
#include <string.h>
#include <dispatch/dispatch.h>
#define EACH(i, n) dispatch_apply((n), dispatch_get_global_queue(QOS_CLASS_UTILITY, 0), ^(size_t i)
// triangles t (3 ints), uv in pixels, attributes a (k floats a vertex) -> out (w*h*k), id (triangle or -1)
void raster(const int *t, int nt, const float *uv, const float *a, int k, int w, int h, float *out, int *id) {
    for (int n = 0; n < nt; n++) {
        const float *A = uv + 2 * t[3 * n], *B = uv + 2 * t[3 * n + 1], *C = uv + 2 * t[3 * n + 2];
        float d = (B[0] - A[0]) * (C[1] - A[1]) - (B[1] - A[1]) * (C[0] - A[0]); if (fabsf(d) < 1e-9f) continue;
        int x0 = floorf(fminf(A[0], fminf(B[0], C[0])) - .5f), x1 = ceilf(fmaxf(A[0], fmaxf(B[0], C[0])) - .5f), y0 = floorf(fminf(A[1], fminf(B[1], C[1])) - .5f), y1 = ceilf(fmaxf(A[1], fmaxf(B[1], C[1])) - .5f);
        if (x0 < 0) x0 = 0; if (y0 < 0) y0 = 0; if (x1 >= w) x1 = w - 1; if (y1 >= h) y1 = h - 1;
        for (int y = y0; y <= y1; y++) for (int x = x0; x <= x1; x++) {
            float px = x + .5f, py = y + .5f, v = ((px - A[0]) * (C[1] - A[1]) - (py - A[1]) * (C[0] - A[0])) / d, s = ((B[0] - A[0]) * (py - A[1]) - (B[1] - A[1]) * (px - A[0])) / d, u = 1 - v - s;
            if (u < -.002f || v < -.002f || s < -.002f) continue;
            size_t o = (size_t)y * w + x; id[o] = n; float *q = out + o * k;
            for (int c = 0; c < k; c++) q[c] = u * a[k * t[3 * n] + c] + v * a[k * t[3 * n + 1] + c] + s * a[k * t[3 * n + 2] + c];
        }
    }
}
static inline uint32_t hash(int x, int y, int z, int s) { uint32_t h = x * 374761393u + y * 668265263u + z * 2147483647u + s * 1274126177u; h = (h ^ (h >> 13)) * 1274126177u; h ^= h >> 16; h *= 2654435761u; return h ^ (h >> 15); }
static inline float u01(uint32_t h) { return (h & 0xffffff) / 16777215.f; }
// nearest and second nearest scattered point, scale per texel (cells a mm). out: f1, f2 (in cells), a random number for the cell
void cells(const float *p, const float *scale, const uint8_t *on, long n, int seed, float jitter, float *out) {
    long B = 65536, m = (n + B - 1) / B;
    EACH(b, m) { for (long i = b * B; i < n && i < (long)(b + 1) * B; i++) {
        if (!on[i]) continue; float x = p[3 * i] * scale[i], y = p[3 * i + 1] * scale[i], z = p[3 * i + 2] * scale[i]; int X = floorf(x), Y = floorf(y), Z = floorf(z); float f1 = 9, f2 = 9; uint32_t who = 0;
        for (int a = -1; a < 2; a++) for (int c = -1; c < 2; c++) for (int d = -1; d < 2; d++) {
            uint32_t h = hash(X + a, Y + c, Z + d, seed); float dx = X + a + .5f + jitter * (u01(h) - .5f) - x, dy = Y + c + .5f + jitter * (u01(h * 1664525u + 1013904223u) - .5f) - y, dz = Z + d + .5f + jitter * (u01(h * 22695477u + 1u) - .5f) - z, r = dx * dx + dy * dy + dz * dz;
            if (r < f1) { f2 = f1; f1 = r; who = h; } else if (r < f2) f2 = r;
        }
        out[3 * i] = sqrtf(f1); out[3 * i + 1] = sqrtf(f2); out[3 * i + 2] = u01(who * 1103515245u + 12345u);
    } });
}
void noise(const float *p, float scale, const uint8_t *on, long n, int seed, int oct, float *out) {
    long B = 65536, m = (n + B - 1) / B;
    EACH(b, m) { for (long i = b * B; i < n && i < (long)(b + 1) * B; i++) {
        if (!on[i]) { out[i] = 0; continue; } float amp = 1, s = 0, k = scale;
        for (int o = 0; o < oct; o++, amp *= .5f, k *= 2.03f) {
            float x = p[3 * i] * k + 13.7f * o, y = p[3 * i + 1] * k + 5.3f * o, z = p[3 * i + 2] * k; int X = floorf(x), Y = floorf(y), Z = floorf(z); x -= X; y -= Y; z -= Z; x = x * x * (3 - 2 * x); y = y * y * (3 - 2 * y); z = z * z * (3 - 2 * z); float v = 0;
            for (int a = 0; a < 2; a++) for (int c = 0; c < 2; c++) for (int d = 0; d < 2; d++) v += (a ? x : 1 - x) * (c ? y : 1 - y) * (d ? z : 1 - z) * (u01(hash(X + a, Y + c, Z + d, seed + 31 * o)) * 2 - 1);
            s += amp * v;
        }
        out[i] = s;
    } });
}
// distance to polylines (points L, starts S of each line, nl lines), with width falloff summed: out += amp * exp(-(d/w)^2) * taper
void strokes(const float *p, const uint8_t *on, long n, const float *L, const int *S, int nl, const float *amp, const float *wide, float *out) {
    long B = 16384, m = (n + B - 1) / B;
    EACH(b, m) { for (long i = b * B; i < n && i < (long)(b + 1) * B; i++) {
        if (!on[i]) continue; const float *q = p + 3 * i;
        for (int l = 0; l < nl; l++) {
            const float *a = L + 3 * S[l]; int c = S[l + 1] - S[l]; float w = wide[l], R = 3 * w; float best = 1e9f, at = 0;
            float dx = q[0] - a[3 * (c / 2)], dy = q[1] - a[3 * (c / 2) + 1], dz = q[2] - a[3 * (c / 2) + 2], len = 0; for (int e = 0; e + 1 < c; e++) len += fabsf(a[3 * e + 3] - a[3 * e]) + fabsf(a[3 * e + 4] - a[3 * e + 1]) + fabsf(a[3 * e + 5] - a[3 * e + 2]);
            if (dx * dx + dy * dy + dz * dz > (len + R) * (len + R)) continue;
            for (int e = 0; e + 1 < c; e++) { const float *A = a + 3 * e, *C = A + 3; float ex = C[0] - A[0], ey = C[1] - A[1], ez = C[2] - A[2], ll = ex * ex + ey * ey + ez * ez + 1e-9f, t = ((q[0] - A[0]) * ex + (q[1] - A[1]) * ey + (q[2] - A[2]) * ez) / ll; t = t < 0 ? 0 : t > 1 ? 1 : t;
                float u = q[0] - A[0] - t * ex, v = q[1] - A[1] - t * ey, s = q[2] - A[2] - t * ez, d = u * u + v * v + s * s; if (d < best) { best = d; at = (e + t) / (c - 1); } }
            if (best < R * R) out[i] += amp[l] * expf(-best / (w * w)) * sinf(3.14159f * at) * sinf(3.14159f * at);
        }
    } });
}
