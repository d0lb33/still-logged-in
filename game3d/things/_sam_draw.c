// Triangles into pictures, for things/_sam_finish.py. k numbers a corner, blended across each triangle. uv in pixels, row 0 at the bottom.
#include <dispatch/dispatch.h>
#include <math.h>
void draw(int w, int h, int nt, const int *t, const float *uv, int k, const float *a, float *out, unsigned char *mask) {
    int bands = 64; dispatch_apply(bands, dispatch_get_global_queue(QOS_CLASS_USER_INITIATED, 0), ^(size_t b) {
        int y0 = (int)(b * h / bands), y1 = (int)((b + 1) * h / bands);
        for (int i = 0; i < nt; i++) {
            const int *q = t + 3 * i; const float *A = uv + 2 * q[0], *B = uv + 2 * q[1], *C = uv + 2 * q[2]; float lo = fminf(A[1], fminf(B[1], C[1])) - 1, hi = fmaxf(A[1], fmaxf(B[1], C[1])) + 1; if (hi < y0 || lo >= y1) continue;
            float d = (B[0] - A[0]) * (C[1] - A[1]) - (B[1] - A[1]) * (C[0] - A[0]); if (fabsf(d) < 1e-9f) continue; float x0 = fminf(A[0], fminf(B[0], C[0])) - 1, x1 = fmaxf(A[0], fmaxf(B[0], C[0])) + 1; int X0 = x0 < 0 ? 0 : (int)x0, X1 = x1 >= w ? w - 1 : (int)x1, Y0 = lo < y0 ? y0 : (int)lo, Y1 = hi >= y1 ? y1 - 1 : (int)hi; float r = 1 / d;
            for (int y = Y0; y <= Y1; y++) for (int x = X0; x <= X1; x++) { float px = x + 0.5f, py = y + 0.5f, u = ((px - A[0]) * (C[1] - A[1]) - (py - A[1]) * (C[0] - A[0])) * r, v = ((B[0] - A[0]) * (py - A[1]) - (B[1] - A[1]) * (px - A[0])) * r, z = 1 - u - v; if (u < -1e-4f || v < -1e-4f || z < -1e-4f) continue; long o = (long)y * w + x; mask[o] = 1; float *p = out + o * k; for (int c = 0; c < k; c++) p[c] = z * a[q[0] * k + c] + u * a[q[1] * k + c] + v * a[q[2] * k + c]; }
        }
    });
}
