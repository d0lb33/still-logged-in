// The cloth solver for Sam's clothes (things/_sam_drape.py builds it into build/wardrobe/). No libraries but the system's.
// Extended position based dynamics with small steps: threads that hardly stretch, bending measured in newton metres, clothes that touch the man, the seat, each other and themselves, and wet cloth that clings.
#include <dispatch/dispatch.h>
#include <float.h>
#include <math.h>
#include <stdlib.h>
#include <string.h>
typedef float f32;
typedef struct { f32 x, y, z; } V;
static inline V mk(f32 x, f32 y, f32 z) { V r = {x, y, z}; return r; }
static inline V add(V a, V b) { return mk(a.x + b.x, a.y + b.y, a.z + b.z); }
static inline V sub(V a, V b) { return mk(a.x - b.x, a.y - b.y, a.z - b.z); }
static inline V mul(V a, f32 k) { return mk(a.x * k, a.y * k, a.z * k); }
static inline f32 dot(V a, V b) { return a.x * b.x + a.y * b.y + a.z * b.z; }
static inline V cross(V a, V b) { return mk(a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x); }
static inline f32 len(V a) { return sqrtf(dot(a, a)); }
static inline V lerp(V a, V b, f32 t) { return add(a, mul(sub(b, a), t)); }
#define PAR(n, grain, ...) { long N_ = (n), G_ = (grain); long J_ = (N_ + G_ - 1) / G_; dispatch_apply(J_, dispatch_get_global_queue(QOS_CLASS_USER_INITIATED, 0), ^(size_t j_) { long a_ = j_ * G_, b_ = a_ + G_ > N_ ? N_ : a_ + G_; for (long i = a_; i < b_; i++) { __VA_ARGS__ } }); }

// ---------------------------------------------------------------- finding the nearest place on a surface
typedef struct { V lo, hi; int a, b; } Node;                 // a < 0: a leaf of triangles -a-1 .. b
typedef struct { int nv, nt; const int *t; const V *p0, *p1; Node *n; int nn; int *id; V *p, *no; } Hull;
static V *CEN; static int AX;
static f32 key(int i) { return AX == 0 ? CEN[i].x : AX == 1 ? CEN[i].y : CEN[i].z; }
static int cmp(const void *a, const void *b) { f32 p = key(*(int *)a), q = key(*(int *)b); return p < q ? -1 : p > q; }
static int split(Hull *h, int s, int e) {
    int me = h->nn++; if (e - s <= 4) { h->n[me].a = -s - 1; h->n[me].b = e; return me; }
    V lo = mk(1e9, 1e9, 1e9), hi = mk(-1e9, -1e9, -1e9);
    for (int i = s; i < e; i++) { V c = CEN[h->id[i]]; lo = mk(fminf(lo.x, c.x), fminf(lo.y, c.y), fminf(lo.z, c.z)); hi = mk(fmaxf(hi.x, c.x), fmaxf(hi.y, c.y), fmaxf(hi.z, c.z)); }
    V d = sub(hi, lo); AX = d.x > d.y && d.x > d.z ? 0 : d.y > d.z ? 1 : 2; qsort(h->id + s, e - s, sizeof(int), cmp);
    int m = (s + e) / 2, l = split(h, s, m), r = split(h, m, e); h->n[me].a = l; h->n[me].b = r; return me;
}
static void refit(Hull *h) {
    for (int k = h->nn - 1; k >= 0; k--) {
        Node *q = h->n + k; V lo = mk(1e9, 1e9, 1e9), hi = mk(-1e9, -1e9, -1e9);
        if (q->a < 0) for (int i = -q->a - 1; i < q->b; i++) for (int c = 0; c < 3; c++) { V v = h->p[h->t[3 * h->id[i] + c]]; lo = mk(fminf(lo.x, v.x), fminf(lo.y, v.y), fminf(lo.z, v.z)); hi = mk(fmaxf(hi.x, v.x), fmaxf(hi.y, v.y), fmaxf(hi.z, v.z)); }
        else { Node *l = h->n + q->a, *r = h->n + q->b; lo = mk(fminf(l->lo.x, r->lo.x), fminf(l->lo.y, r->lo.y), fminf(l->lo.z, r->lo.z)); hi = mk(fmaxf(l->hi.x, r->hi.x), fmaxf(l->hi.y, r->hi.y), fmaxf(l->hi.z, r->hi.z)); }
        q->lo = lo; q->hi = hi;
    }
}
static void place(Hull *h, f32 t) {
    PAR(h->nv, 4096, h->p[i] = lerp(h->p0[i], h->p1[i], t);) memset(h->no, 0, sizeof(V) * h->nv);
    for (int i = 0; i < h->nt; i++) { const int *q = h->t + 3 * i; V n = cross(sub(h->p[q[1]], h->p[q[0]]), sub(h->p[q[2]], h->p[q[0]])); for (int c = 0; c < 3; c++) h->no[q[c]] = add(h->no[q[c]], n); }
    PAR(h->nv, 4096, h->no[i] = mul(h->no[i], 1 / (len(h->no[i]) + 1e-20f));)
}
void *hull_new(int nv, int nt, const int *t, const f32 *p) {
    Hull *h = calloc(1, sizeof(Hull)); h->nv = nv; h->nt = nt; int *u = malloc(sizeof(int) * 3 * nt); memcpy(u, t, sizeof(int) * 3 * nt); h->t = u; h->n = malloc(sizeof(Node) * (2 * nt + 8)); h->id = malloc(sizeof(int) * nt); h->p = malloc(sizeof(V) * nv); h->no = malloc(sizeof(V) * nv); memcpy(h->p, p, sizeof(V) * nv);
    CEN = malloc(sizeof(V) * nt); for (int i = 0; i < nt; i++) { h->id[i] = i; CEN[i] = mul(add(add(h->p[t[3 * i]], h->p[t[3 * i + 1]]), h->p[t[3 * i + 2]]), 1 / 3.f); }
    split(h, 0, nt); free(CEN); refit(h); return h;
}
void hull_free(void *q) { Hull *h = q; free((void *)h->t); free(h->n); free(h->id); free(h->p); free(h->no); free(h); }
static V onto(V p, V a, V b, V c, f32 *u, f32 *v) {          // nearest point of a triangle (Ericson)
    V ab = sub(b, a), ac = sub(c, a), ap = sub(p, a); f32 d1 = dot(ab, ap), d2 = dot(ac, ap);
    if (d1 <= 0 && d2 <= 0) { *u = *v = 0; return a; }
    V bp = sub(p, b); f32 d3 = dot(ab, bp), d4 = dot(ac, bp); if (d3 >= 0 && d4 <= d3) { *u = 1; *v = 0; return b; }
    f32 vc = d1 * d4 - d3 * d2; if (vc <= 0 && d1 >= 0 && d3 <= 0) { *u = d1 / (d1 - d3); *v = 0; return add(a, mul(ab, *u)); }
    V cp = sub(p, c); f32 d5 = dot(ab, cp), d6 = dot(ac, cp); if (d6 >= 0 && d5 <= d6) { *u = 0; *v = 1; return c; }
    f32 vb = d5 * d2 - d1 * d6; if (vb <= 0 && d2 >= 0 && d6 <= 0) { *u = 0; *v = d2 / (d2 - d6); return add(a, mul(ac, *v)); }
    f32 va = d3 * d6 - d5 * d4; if (va <= 0 && d4 - d3 >= 0 && d5 - d6 >= 0) { f32 w = (d4 - d3) / ((d4 - d3) + (d5 - d6)); *u = 1 - w; *v = w; return add(b, mul(sub(c, b), w)); }
    f32 k = 1 / (va + vb + vc); *u = vb * k; *v = vc * k; return add(a, add(mul(ab, *u), mul(ac, *v)));
}
static inline f32 gap(const Node *q, V p) { f32 x = fmaxf(fmaxf(q->lo.x - p.x, 0), p.x - q->hi.x), y = fmaxf(fmaxf(q->lo.y - p.y, 0), p.y - q->hi.y), z = fmaxf(fmaxf(q->lo.z - p.z, 0), p.z - q->hi.z); return x * x + y * y + z * z; }
static int nearest(const Hull *h, V p, f32 far, f32 *u, f32 *v) {
    int st[80], n = 0, got = -1; f32 best = far * far; st[n++] = 0;
    while (n) {
        const Node *q = h->n + st[--n]; if (gap(q, p) >= best) continue;
        if (q->a < 0) { for (int i = -q->a - 1; i < q->b; i++) { const int *t = h->t + 3 * h->id[i]; f32 a, b; V c = onto(p, h->p[t[0]], h->p[t[1]], h->p[t[2]], &a, &b), d = sub(p, c); f32 l = dot(d, d); if (l < best) { best = l; got = h->id[i]; *u = a; *v = b; } } }
        else { f32 a = gap(h->n + q->a, p), b = gap(h->n + q->b, p); if (a < b) { st[n++] = q->b; st[n++] = q->a; } else { st[n++] = q->a; st[n++] = q->b; } }
    }
    return got;
}
void hull_near(void *q, const f32 *p, int n, f32 far, int *tri, f32 *uv, f32 *dist, f32 *normal) {   // for others to ask
    Hull *h = q; place(h, 0); refit(h);
    PAR(n, 256, { V x = ((const V *)p)[i]; f32 u = 0, v = 0; int t = nearest(h, x, far, &u, &v); tri[i] = t; uv[2 * i] = u; uv[2 * i + 1] = v; dist[i] = far;
        if (t >= 0) { const int *k = h->t + 3 * t; f32 w = 1 - u - v; V c = add(add(mul(h->p[k[0]], w), mul(h->p[k[1]], u)), mul(h->p[k[2]], v)), m = add(add(mul(h->no[k[0]], w), mul(h->no[k[1]], u)), mul(h->no[k[2]], v)); m = mul(m, 1 / (len(m) + 1e-12f)); V d = sub(x, c); f32 l = len(d); dist[i] = dot(d, m) < 0 ? -l : l; ((V *)normal)[i] = m; } })
}

// ---------------------------------------------------------------- one frame
typedef struct {
    int nv; V *x, *v; const f32 *w;                          // where, how fast, 1 / mass (0 = held)
    const V *h0, *h1; const f32 *hold;                       // where a held or pulled point should be, start and end of the frame; how hard (0..1 a step)
    int ne; const int *e; const f32 *l, *ea; int nec; const int *ec;      // threads: pairs, length, 1 / stiffness, colours
    int nb; const int *b; const f32 *bk, *ba, *br; int nbc; const int *bc;     // bends: four points, four weights, 1 / stiffness, how bent at rest
    int ns; const int *s; const f32 *sl;                     // points tied together (snaps, belt tongue), at most this far apart
    int nh; Hull **hull; const f32 *thick, *mu, *stick, *edge; const unsigned *meets;     // surfaces: how thick, rubbing, cling; which points meet which
    const f32 *cling;                                        // how wet each point is
    int self; f32 fat; const f32 *flat, *flat2, *lift; f32 own; f32 smu; const f32 *fatk;    // itself: thickness, positions as cut (3 floats), neighbours as cut nearer than this do not count
    f32 gravity, damp, vmax, push; V air; f32 drag; const int *tri; int nt; const V *drift;                    // drift: how far each point is carried along this frame by the limb it lies on
    int nl; const int *lay; f32 over;                        // the front that laps over the other: point, the point under it, and two of its neighbours that say which way is out
} Sim;
typedef struct { int t; f32 u, v; } Touch;

static int hashof(int a, int b, int c, int m) { return (int)(((unsigned)a * 73856093u ^ (unsigned)b * 19349663u ^ (unsigned)c * 83492791u) & (unsigned)(m - 1)); }

void frame(Sim *s, int steps, int fresh, f32 dt) {
    int n = s->nv; f32 h = dt / steps; V *q = malloc(sizeof(V) * n), *c = malloc(sizeof(V) * n), *x = s->x, *vel = s->v; Touch *T = malloc(sizeof(Touch) * n * (s->nh + 1));
    int M = 1; while (M < 2 * n) M <<= 1; int *head = malloc(sizeof(int) * (M + 1)), *list = malloc(sizeof(int) * n), *hk = malloc(sizeof(int) * n); enum { CAP = 40 }; int *nb = s->self ? malloc(sizeof(int) * n * CAP) : 0, *nc = calloc(n, sizeof(int)); f32 reach = s->fat * 1.6f;
    const f32 h2 = 1 / (h * h);
    for (int k = 0; k < steps; k++) {
        f32 t = (k + 1.f) / steps;
        if (k % fresh == 0) {
            f32 tm = (k + 0.5f * fresh) / steps; if (tm > 1) tm = 1;
            for (int a = 0; a < s->nh; a++) { Hull *H = s->hull[a]; place(H, tm); refit(H); Touch *Q = T + (long)n * a; PAR(n, 256, { Q[i].t = -1; if (s->w[i] > 0 && (s->meets[i] >> a & 1)) Q[i].t = nearest(H, x[i], 0.045f, &Q[i].u, &Q[i].v); }) }
            if (s->self) {
                memset(head, 0, sizeof(int) * (M + 1)); f32 g = 1 / reach;
                PAR(n, 1024, hk[i] = hashof((int)floorf(x[i].x * g), (int)floorf(x[i].y * g), (int)floorf(x[i].z * g), M);)
                for (int i = 0; i < n; i++) head[hk[i]]++; int sum = 0; for (int i = 0; i <= M; i++) { int z = head[i]; head[i] = sum; sum += z; } int *at = malloc(sizeof(int) * M); memcpy(at, head, sizeof(int) * M); for (int i = 0; i < n; i++) list[at[hk[i]]++] = i; free(at);
                const V *F = (const V *)s->flat, *F2 = (const V *)s->flat2; f32 own2 = s->own * s->own;
                PAR(n, 256, { int m = 0; V p = x[i]; int a = floorf(p.x * g), b = floorf(p.y * g), d = floorf(p.z * g); int seen[27], ns_ = 0;
                    for (int A = -1; A < 2; A++) for (int B = -1; B < 2; B++) for (int D = -1; D < 2; D++) { int z = hashof(a + A, b + B, d + D, M); int was = 0; for (int y = 0; y < ns_; y++) was |= seen[y] == z; if (was) continue; seen[ns_++] = z;
                        for (int y = head[z]; y < head[z + 1] && m < CAP; y++) { int j = list[y]; if (j == i) continue; V o = sub(x[j], p); if (dot(o, o) > reach * reach) continue; V f = sub(F[j], F[i]); if (dot(f, f) < own2) continue; f = sub(F2[j], F[i]); if (dot(f, f) < own2) continue; f = sub(F[j], F2[i]); if (dot(f, f) < own2) continue; f = sub(F2[j], F2[i]); if (dot(f, f) < own2) continue; nb[i * CAP + m++] = j; } }
                    nc[i] = m; })
            }
        }
        PAR(n, 2048, { q[i] = x[i]; if (s->w[i] == 0) { x[i] = lerp(s->h0[i], s->h1[i], t); continue; }
            V u = vel[i]; u = mul(u, 1 - s->damp * h); u = add(u, mul(sub(s->air, u), s->drag * h)); u.z -= s->gravity * h; f32 l = len(u); if (l > s->vmax) u = mul(u, s->vmax / l); x[i] = add(x[i], mul(u, h)); x[i] = add(x[i], mul(s->drift[i], 1.f / steps)); if (s->hold[i] > 0) x[i] = lerp(x[i], lerp(s->h0[i], s->h1[i], t), s->hold[i]); })
        for (int C = 0; C < s->nec; C++) { int a0 = s->ec[C]; PAR(s->ec[C + 1] - a0, 1024, { int e = i + a0, a = s->e[2 * e], b = s->e[2 * e + 1]; f32 wa = s->w[a], wb = s->w[b], W = wa + wb; if (W == 0) continue; V d = sub(x[b], x[a]); f32 l = len(d) + 1e-12f, g = (l - s->l[e]) / (l * (W + s->ea[e] * h2)); x[a] = add(x[a], mul(d, wa * g)); x[b] = sub(x[b], mul(d, wb * g)); }) }
        for (int C = 0; C < s->nbc; C++) { int a0 = s->bc[C]; PAR(s->bc[C + 1] - a0, 768, { int e = i + a0; const int *p = s->b + 4 * e; const f32 *K = s->bk + 4 * e; V o = add(add(mul(x[p[0]], K[0]), mul(x[p[1]], K[1])), add(mul(x[p[2]], K[2]), mul(x[p[3]], K[3]))); f32 l = len(o); if (l < 1e-9f) continue; f32 W = 0; for (int c_ = 0; c_ < 4; c_++) W += s->w[p[c_]] * K[c_] * K[c_]; if (W == 0) continue; f32 g = -(l - s->br[e]) / (l * (W + s->ba[e] * h2)); for (int c_ = 0; c_ < 4; c_++) x[p[c_]] = add(x[p[c_]], mul(o, s->w[p[c_]] * K[c_] * g)); }) }
        for (int e = 0; e < s->ns; e++) { int a = s->s[2 * e], b = s->s[2 * e + 1]; f32 W = s->w[a] + s->w[b]; if (W == 0) continue; V d = sub(x[b], x[a]); f32 l = len(d) + 1e-12f; if (l <= s->sl[e]) continue; f32 g = (l - s->sl[e]) / l / W; if (g * l * W > 0.002f) g = 0.002f / l / W; x[a] = add(x[a], mul(d, s->w[a] * g)); x[b] = sub(x[b], mul(d, s->w[b] * g)); }
        for (int e = 0; e < s->nl; e++) { const int *p = s->lay + 4 * e; V d = sub(x[p[0]], x[p[1]]); if (dot(d, d) > 0.0012f) continue; V m = cross(sub(x[p[2]], x[p[1]]), sub(x[p[3]], x[p[1]])); m = mul(m, 1 / (len(m) + 1e-12f)); f32 g = s->over - dot(d, m); if (g <= 0) continue; f32 W = s->w[p[0]] + s->w[p[1]]; g = fminf(g, 0.0012f) / W; x[p[0]] = add(x[p[0]], mul(m, g * s->w[p[0]])); x[p[1]] = sub(x[p[1]], mul(m, g * s->w[p[1]])); }
        if (s->self) {
            PAR(n, 512, { V o = mk(0, 0, 0); f32 m = 0; f32 wi = s->w[i]; if (wi > 0) for (int y = 0; y < nc[i]; y++) { int j = nb[i * CAP + y]; V d = sub(x[i], x[j]); f32 l2 = dot(d, d), fat = s->fat * fmaxf(0.5f * (s->fatk[i] + s->fatk[j]), 0); if (l2 >= fat * fat || l2 < 1e-14f) continue; f32 l = sqrtf(l2), g = (fat - l) / l * wi / (wi + s->w[j]); o = add(o, mul(d, g)); V r = sub(sub(x[i], q[i]), sub(x[j], q[j])), nn = mul(d, 1 / l); V tn = sub(r, mul(nn, dot(r, nn))); f32 tl = len(tn) + 1e-12f, fr = s->smu * (fat - l) / tl; if (fr > 0.5f) fr = 0.5f; o = sub(o, mul(tn, fr)); m += 1; } c[i] = m > 0 ? mul(o, 1 / (m > 3 ? m * 0.5f : m > 1.5f ? 1.5f : 1)) : o; })
            PAR(n, 2048, { f32 l = len(c[i]); if (l > s->push) c[i] = mul(c[i], s->push / l); x[i] = add(x[i], c[i]); })
        }
        for (int a = 0; a < s->nh; a++) {
            Hull *H = s->hull[a]; Touch *Q = T + (long)n * a; f32 th = s->thick[a], mu = s->mu[a], st = s->stick[a], ed = s->edge[a];
            PAR(n, 512, { Touch z = Q[i]; if (z.t < 0) continue; const int *p = H->t + 3 * z.t; f32 w = 1 - z.u - z.v;
                V P0 = add(add(mul(H->p0[p[0]], w), mul(H->p0[p[1]], z.u)), mul(H->p0[p[2]], z.v)), P1 = add(add(mul(H->p1[p[0]], w), mul(H->p1[p[1]], z.u)), mul(H->p1[p[2]], z.v)), N = add(add(mul(H->no[p[0]], w), mul(H->no[p[1]], z.u)), mul(H->no[p[2]], z.v)); N = mul(N, 1 / (len(N) + 1e-12f));
                V P = lerp(P0, P1, t), D = sub(x[i], P); f32 d = dot(D, N) - th - s->lift[i]; V sl = sub(D, mul(N, dot(D, N))); if (dot(sl, sl) > ed * ed) continue;
                f32 on = 0; if (d < 0) { f32 g = -d > s->push ? s->push : -d; x[i] = add(x[i], mul(N, g)); on = g + 4.8e-4f / steps; } else if (st > 0 && d < 0.007f) { f32 g = st * s->cling[i] * h * h; if (g > d) g = d; x[i] = sub(x[i], mul(N, g)); on = g; }
                if (on > 0) { V r = sub(sub(x[i], q[i]), mul(sub(P1, P0), 1.f / steps)); r = sub(r, mul(N, dot(r, N))); f32 l = len(r) + 1e-12f, f = mu * on / l; if (f > 1) f = 1; x[i] = sub(x[i], mul(r, f)); } })
        }
        PAR(n, 2048, vel[i] = mul(sub(sub(x[i], q[i]), mul(s->drift[i], 1.f / steps)), 1 / h);)
    }
    free(q); free(c); free(T); free(head); free(list); free(hk); free(nc); if (nb) free(nb);
}

// Shares constraints out so that no two in a group touch the same point. Returns how many groups; group[i] says which.
int colour(int n, int k, const int *idx, int nv, int *group) {
    unsigned long long *m = calloc(nv, 8); int most = 0;
    for (int i = 0; i < n; i++) { unsigned long long u = 0; for (int c = 0; c < k; c++) u |= m[idx[k * i + c]]; int g = 0; while (g < 63 && (u >> g & 1)) g++; for (int c = 0; c < k; c++) m[idx[k * i + c]] |= 1ull << g; group[i] = g; if (g + 1 > most) most = g + 1; }
    free(m); return most;
}
