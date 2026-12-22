// What each point of a head can see: soft shade worked out beforehand. Built by face.py.
#include <math.h>
#include <stdlib.h>
#include <string.h>
#include <dispatch/dispatch.h>
#define EACH(i, n) dispatch_apply((n), dispatch_get_global_queue(QOS_CLASS_UTILITY, 0), ^(size_t i)
static void basis(const float *d, float *a, float *b) {
    float u[3] = {0, 0, 1}; if (fabsf(d[2]) > .9f) { u[0] = 1; u[2] = 0; }
    a[0] = u[1]*d[2]-u[2]*d[1]; a[1] = u[2]*d[0]-u[0]*d[2]; a[2] = u[0]*d[1]-u[1]*d[0];
    float l = 1 / sqrtf(a[0]*a[0]+a[1]*a[1]+a[2]*a[2]); for (int k = 0; k < 3; k++) a[k] *= l;
    b[0] = d[1]*a[2]-d[2]*a[1]; b[1] = d[2]*a[0]-d[0]*a[2]; b[2] = d[0]*a[1]-d[1]*a[0];
}
#define DOT(p, q) ((p)[0]*(q)[0]+(p)[1]*(q)[1]+(p)[2]*(q)[2])
// triangles t over points v (mm) hide points p (pushed out along n) from each direction d. out[np * nd] 0..1
void seen(const float *v, int nv, const int *t, int nt, const float *p, const float *n, int np, const float *d, int nd, float lift, unsigned char *out) {
    const int S = 1024; const float R = 260, k = S / (2 * R);
    EACH(q, nd) {
        const float *D = d + 3 * q; float a[3], b[3]; basis(D, a, b);
        float *z = malloc(sizeof(float) * S * S); for (int i = 0; i < S * S; i++) z[i] = -1e9f;
        float *w = malloc(sizeof(float) * 3 * nv);
        for (int i = 0; i < nv; i++) { const float *x = v + 3 * i; w[3*i] = (DOT(x, a) + R) * k; w[3*i+1] = (DOT(x, b) + R) * k; w[3*i+2] = DOT(x, D); }
        for (int i = 0; i < nt; i++) {
            const float *A = w + 3*t[3*i], *B = w + 3*t[3*i+1], *C = w + 3*t[3*i+2];
            float e = (B[0]-A[0])*(C[1]-A[1])-(B[1]-A[1])*(C[0]-A[0]); if (fabsf(e) < 1e-9f) continue;
            int x0 = fmaxf(0, floorf(fminf(A[0], fminf(B[0], C[0])) - .5f)), x1 = fminf(S-1, ceilf(fmaxf(A[0], fmaxf(B[0], C[0])) - .5f)), y0 = fmaxf(0, floorf(fminf(A[1], fminf(B[1], C[1])) - .5f)), y1 = fminf(S-1, ceilf(fmaxf(A[1], fmaxf(B[1], C[1])) - .5f));
            for (int y = y0; y <= y1; y++) for (int x = x0; x <= x1; x++) {
                float X = x + .5f, Y = y + .5f, s = ((X-A[0])*(C[1]-A[1])-(Y-A[1])*(C[0]-A[0]))/e, r = ((B[0]-A[0])*(Y-A[1])-(B[1]-A[1])*(X-A[0]))/e;
                if (s < 0 || r < 0 || s + r > 1) continue;
                float h = A[2] + s*(B[2]-A[2]) + r*(C[2]-A[2]); if (h > z[y*S+x]) z[y*S+x] = h;
            }
        }
        for (int i = 0; i < np; i++) {
            float x[3]; for (int c = 0; c < 3; c++) x[c] = p[3*i+c] + n[3*i+c] * lift;
            int X = (DOT(x, a) + R) * k, Y = (DOT(x, b) + R) * k; float h = DOT(x, D);
            out[(size_t)i * nd + q] = X < 0 || Y < 0 || X >= S || Y >= S || z[Y*S+X] < h + 0.8f;
        }
        free(z); free(w);
    });
}
// how much hair lies between each point and the open air. g: a grid of cross-section per mm (nx, ny, nz; from lo, cell mm)
void through(const float *g, const int *size, const float *lo, float cell, const float *p, int np, const float *d, int nd, float first, float *out) {
    EACH(i, np) {
        for (int q = 0; q < nd; q++) {
            float s = 0; const float *D = d + 3 * q;
            for (float t = first; t < 60; t += cell) {
                int X = floorf((p[3*i] + D[0]*t - lo[0]) / cell), Y = floorf((p[3*i+1] + D[1]*t - lo[1]) / cell), Z = floorf((p[3*i+2] + D[2]*t - lo[2]) / cell);
                if (X < 0 || Y < 0 || Z < 0 || X >= size[0] || Y >= size[1] || Z >= size[2]) break;
                s += g[((size_t)X * size[1] + Y) * size[2] + Z] * cell;
            }
            out[(size_t)i * nd + q] = s;
        }
    });
}
