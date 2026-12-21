/* 2D vector layer for the render strips, see gfx.h.
 * Every primitive keeps its row range so a strip skips it with one test. The costly shapes are
 * rasterised by spans: lines (capsules) only visit the pixels near the segment on each row, boxes
 * fill their inner span with one integer blend and shade only the anti-aliased edges. */
#include <math.h>
#include <string.h>
#include "gfx.h"
#include "hud.h"

enum { P_BG, P_LINE, P_RING, P_TRI, P_BOX, P_SPRITE, P_TEXT };

typedef struct {
    uint8_t type;
    uint16_t col, col2;
    int16_t ya, yb;                     /* rows touched */
    float a, a2;
    union {
        struct { float x0, y0, x1, y1, hw; } l;
        struct { float cx, cy, r, hw; } r;
        struct { float x[3], y[3]; } t;
        struct { float cx, cy, hx, hy, r, bw; } b;
        marker_draw_t s;
        int text;                       /* index in texts[] */
    };
} prim_t;

#define MAXP 360
#define MAXT 48
static prim_t prims[MAXP]; static int np;
static label_draw_t texts[MAXT]; static int nt;
static int scr_w, scr_h;

void gfx_begin(int W, int H) { np = nt = 0; scr_w = W; scr_h = H; }
int gfx_count(void) { return np; }

static prim_t *add(int type, float ya, float yb)
{
    if (np >= MAXP) return NULL;
    prim_t *p = &prims[np++];
    memset(p, 0, sizeof *p);
    p->type = type;
    p->ya = (int16_t)fmaxf(-1, floorf(ya));
    p->yb = (int16_t)fminf(scr_h, ceilf(yb));
    return p;
}

void gfx_bg(uint16_t col)
{
    prim_t *p = add(P_BG, 0, scr_h - 1);
    if (p) p->col = col;
}

void gfx_line(float x0, float y0, float x1, float y1, float w, uint16_t col, float a)
{
    float pad = w / 2 + 1;
    prim_t *p = add(P_LINE, fminf(y0, y1) - pad, fmaxf(y0, y1) + pad);
    if (!p) return;
    p->l.x0 = x0; p->l.y0 = y0; p->l.x1 = x1; p->l.y1 = y1; p->l.hw = w / 2;
    p->col = col; p->a = a;
}

void gfx_poly(const float *xy, int n, bool closed, float w, uint16_t col, float a)
{
    for (int i = 0; i + 1 < n; i++) gfx_line(xy[2 * i], xy[2 * i + 1], xy[2 * i + 2], xy[2 * i + 3], w, col, a);
    if (closed && n > 2) gfx_line(xy[2 * n - 2], xy[2 * n - 1], xy[0], xy[1], w, col, a);
}

void gfx_ring(float cx, float cy, float r, float w, uint16_t col, float a)
{
    float ro = r + w / 2 + 1;
    prim_t *p = add(P_RING, cy - ro, cy + ro);
    if (!p) return;
    p->r.cx = cx; p->r.cy = cy; p->r.r = r; p->r.hw = w / 2;
    p->col = col; p->a = a;
}

void gfx_arc(float cx, float cy, float r, float w, float deg0, float deg1, uint16_t col, float a)
{
    int n = (int)(fabsf(deg1 - deg0) / 6) + 2;
    if (n > 61) n = 61;
    float px = 0, py = 0;
    for (int i = 0; i < n; i++) {
        float t = (deg0 + (deg1 - deg0) * i / (n - 1)) * (float)M_PI / 180;
        float x = cx + r * sinf(t), y = cy - r * cosf(t);
        if (i) gfx_line(px, py, x, y, w, col, a);
        px = x; py = y;
    }
}

void gfx_tri(float x0, float y0, float x1, float y1, float x2, float y2, uint16_t col, float a)
{
    prim_t *p = add(P_TRI, fminf(y0, fminf(y1, y2)) - 1, fmaxf(y0, fmaxf(y1, y2)) + 1);
    if (!p) return;
    p->t.x[0] = x0; p->t.x[1] = x1; p->t.x[2] = x2;
    p->t.y[0] = y0; p->t.y[1] = y1; p->t.y[2] = y2;
    p->col = col; p->a = a;
}

void gfx_box(float cx, float cy, float hx, float hy, float r, uint16_t fill, float fa, float bw, uint16_t border, float ba)
{
    prim_t *p = add(P_BOX, cy - hy - 1, cy + hy + 1);
    if (!p) return;
    if (r > hx) r = hx;
    if (r > hy) r = hy;
    p->b.cx = cx; p->b.cy = cy; p->b.hx = hx; p->b.hy = hy; p->b.r = r; p->b.bw = bw;
    p->col = fill; p->a = fa; p->col2 = border; p->a2 = ba;
}

void gfx_sprite(int type, float x, float y)
{
    int w, h;
    hud_sprite_size((marker_type_t)type, &w, &h);
    prim_t *p = add(P_SPRITE, y - h / 2, y + h / 2);
    if (p) p->s = (marker_draw_t){(int16_t)(x - w / 2), (int16_t)(y - h / 2), (uint8_t)type};
}

void gfx_text(const char *s, float x, float y, float scale, int align, uint16_t col)
{
    if (nt >= MAXT) return;
    label_draw_t *l = &texts[nt];
    hud_text(l, s, x, y, scale, align, col);
    if (!l->n) return;
    prim_t *p = add(P_TEXT, l->y0, l->y1);
    if (p) p->text = nt++;
}

float gfx_text_width(const char *s, float scale)
{
    label_draw_t l;
    hud_text(&l, s, 0, 0, scale, 0, 0);
    return (l.tw - 2 * 3) * scale;          /* without the outline padding */
}

/* ---------- rasterisers ---------- */
static inline float clamp01(float v) { return v < 0 ? 0 : v > 1 ? 1 : v; }

static inline uint16_t blend_w(uint16_t d, uint16_t s, unsigned w)  /* w = 0..32 */
{
    unsigned rb = (((s & 0xF81F) * w + (d & 0xF81F) * (32 - w)) >> 5) & 0xF81F;
    unsigned g = (((s & 0x07E0) * w + (d & 0x07E0) * (32 - w)) >> 5) & 0x07E0;
    return (uint16_t)(rb | g);
}

static inline uint16_t blend(uint16_t d, uint16_t s, float a)       /* a = 0..1 */
{
    unsigned w = (unsigned)(a * 32 + 0.5f);
    return w == 0 ? d : w >= 32 ? s : blend_w(d, s, w);
}

static void r_bg(const prim_t *p, uint16_t *dst, int y0, int y1, int stride)
{
    const int cx = scr_w / 2, cy = scr_h / 2, r = (scr_w < scr_h ? scr_w : scr_h) / 2 - 1;
    const uint32_t c2 = p->col | ((uint32_t)p->col << 16);
    for (int y = y0; y <= y1; y++) {
        uint16_t *row = dst + (y - y0) * stride;
        int dy = y - cy, rem = r * r - dy * dy;
        if (rem < 0) { memset(row, 0, scr_w * 2); continue; }
        int xl = (int)sqrtf((float)rem), a = cx - xl, b = cx + xl;
        memset(row, 0, a * 2);
        int x = a;
        if (x & 1) row[x++] = p->col;
        uint32_t *w32 = (uint32_t *)(row + x);
        for (; x + 1 <= b; x += 2) *w32++ = c2;
        if (x <= b) row[x++] = p->col;
        memset(row + x, 0, (scr_w - x) * 2);
    }
}

/* capsule: per row, only the x range where the segment comes within hw + 1 of the row */
static void r_line(const prim_t *p, uint16_t *dst, int y0, int y1, int stride)
{
    const float x0 = p->l.x0, ly0 = p->l.y0, vx = p->l.x1 - x0, vy = p->l.y1 - ly0, hw = p->l.hw, pad = hw + 1;
    const float len2 = vx * vx + vy * vy, inv = len2 > 0 ? 1 / len2 : 0;
    int ya = p->ya > y0 ? p->ya : y0, yb = p->yb < y1 ? p->yb : y1;
    for (int y = ya; y <= yb; y++) {
        float yc = y + 0.5f, ta, tb;
        if (fabsf(vy) < 1e-4f) { ta = 0; tb = 1; }
        else {
            float t1 = (yc - pad - ly0) / vy, t2 = (yc + pad - ly0) / vy;
            ta = clamp01(fminf(t1, t2)); tb = clamp01(fmaxf(t1, t2));
        }
        float xa_f = x0 + vx * ta, xb_f = x0 + vx * tb;
        int xa = (int)floorf(fminf(xa_f, xb_f) - pad), xb = (int)ceilf(fmaxf(xa_f, xb_f) + pad);
        if (xa < 0) xa = 0;
        if (xb > scr_w - 1) xb = scr_w - 1;
        uint16_t *row = dst + (y - y0) * stride;
        float py = yc - ly0;
        for (int x = xa; x <= xb; x++) {
            float px = x + 0.5f - x0;
            float t = clamp01((px * vx + py * vy) * inv);
            float dx = px - t * vx, dy = py - t * vy;
            float cov = clamp01(hw + 0.5f - sqrtf(dx * dx + dy * dy));
            if (cov > 0) row[x] = blend(row[x], p->col, cov * p->a);
        }
    }
}

static void r_ring(const prim_t *p, uint16_t *dst, int y0, int y1, int stride)
{
    const float cx = p->r.cx, cy = p->r.cy, rr = p->r.r, hw = p->r.hw;
    float ro = rr + hw + 1, ri = rr - hw - 1;
    int ya = p->ya > y0 ? p->ya : y0, yb = p->yb < y1 ? p->yb : y1;
    for (int y = ya; y <= yb; y++) {
        uint16_t *row = dst + (y - y0) * stride;
        float dy = y + 0.5f - cy;
        if (fabsf(dy) > ro) continue;
        float xo = sqrtf(ro * ro - dy * dy), xi = ri > fabsf(dy) ? sqrtf(ri * ri - dy * dy) : 0;
        for (int side = -1; side <= 1; side += 2) {
            int a = (int)floorf(cx + (side < 0 ? -xo : xi)), b = (int)ceilf(cx + (side < 0 ? -xi : xo));
            if (a < 0) a = 0;
            if (b > scr_w - 1) b = scr_w - 1;
            for (int x = a; x <= b; x++) {
                float dx = x + 0.5f - cx;
                float cov = clamp01(hw + 0.5f - fabsf(sqrtf(dx * dx + dy * dy) - rr));
                if (cov > 0) row[x] = blend(row[x], p->col, cov * p->a);
            }
        }
    }
}

static void r_tri(const prim_t *p, uint16_t *dst, int y0, int y1, int stride)
{
    const float *X = p->t.x, *Y = p->t.y;
    float area = (X[1] - X[0]) * (Y[2] - Y[0]) - (X[2] - X[0]) * (Y[1] - Y[0]);
    if (fabsf(area) < 1e-3f) return;
    float sgn = area > 0 ? 1 : -1, ex[3], ey[3], il[3];
    for (int i = 0; i < 3; i++) {
        int j = (i + 1) % 3;
        ex[i] = X[j] - X[i]; ey[i] = Y[j] - Y[i];
        il[i] = sgn / sqrtf(ex[i] * ex[i] + ey[i] * ey[i]);
    }
    int ya = p->ya > y0 ? p->ya : y0, yb = p->yb < y1 ? p->yb : y1;
    int xa = (int)floorf(fminf(X[0], fminf(X[1], X[2])) - 1), xb = (int)ceilf(fmaxf(X[0], fmaxf(X[1], X[2])) + 1);
    if (xa < 0) xa = 0;
    if (xb > scr_w - 1) xb = scr_w - 1;
    for (int y = ya; y <= yb; y++) {
        uint16_t *row = dst + (y - y0) * stride;
        float py = y + 0.5f;
        for (int x = xa; x <= xb; x++) {
            float px = x + 0.5f, m = 1e9f;
            for (int i = 0; i < 3; i++) {
                float d = (ex[i] * (py - Y[i]) - ey[i] * (px - X[i])) * il[i];
                if (d < m) m = d;
            }
            float cov = clamp01(m + 0.5f);
            if (cov > 0) row[x] = blend(row[x], p->col, cov * p->a);
        }
    }
}

static inline uint16_t box_shade(const prim_t *p, uint16_t px_col, float px, float py)
{
    const float hb = p->b.bw / 2;
    float qx = px > 0 ? px : 0, qy = py > 0 ? py : 0;
    float d = (qx > 0 && qy > 0 ? sqrtf(qx * qx + qy * qy) : qx + qy) + fminf(fmaxf(px, py), 0) - p->b.r;
    float cf = clamp01(0.5f - d);
    if (cf <= 0) return px_col;
    if (p->a > 0) px_col = blend(px_col, p->col, cf * p->a);
    if (p->b.bw > 0) {
        float cb = clamp01(hb + 0.5f - fabsf(d + hb));
        if (cb > 0) px_col = blend(px_col, p->col2, cb * p->a2);
    }
    return px_col;
}

static void r_box(const prim_t *p, uint16_t *dst, int y0, int y1, int stride)
{
    const float cx = p->b.cx, cy = p->b.cy, ix = p->b.hx - p->b.r, iy = p->b.hy - p->b.r;
    const float m = p->b.bw + 1.5f, ro = p->b.r + 1, ri = p->b.r - m;
    const unsigned wf = (unsigned)(p->a * 32 + 0.5f);
    int ya = p->ya > y0 ? p->ya : y0, yb = p->yb < y1 ? p->yb : y1;
    for (int y = ya; y <= yb; y++) {
        uint16_t *row = dst + (y - y0) * stride;
        float py = fabsf(y + 0.5f - cy) - iy, ey = py > 0 ? py : 0;
        if (ey >= ro) continue;
        float wo = ix + sqrtf(ro * ro - ey * ey);
        /* fully inside: past the corner arc, and past the straight edges for boxes with r < m */
        float wi = ey < ri ? ix + sqrtf(ri * ri - ey * ey) : (py < -m ? ix + p->b.r - m : -1);
        int xa = (int)floorf(cx - wo), xb = (int)ceilf(cx + wo);
        int ia = wi >= 0 ? (int)ceilf(cx - wi) : xb + 1, ib = wi >= 0 ? (int)floorf(cx + wi) - 1 : xb;
        if (xa < 0) xa = 0;
        if (xb > scr_w - 1) xb = scr_w - 1;
        if (ia < xa) ia = xa;
        if (ib > xb) ib = xb;
        for (int x = xa; x < ia && x <= xb; x++) row[x] = box_shade(p, row[x], fabsf(x + 0.5f - cx) - ix, py);
        if (wf >= 32) for (int x = ia; x <= ib; x++) row[x] = p->col;
        else if (wf) for (int x = ia; x <= ib; x++) row[x] = blend_w(row[x], p->col, wf);
        for (int x = (ib >= ia ? ib + 1 : ia); x <= xb; x++) row[x] = box_shade(p, row[x], fabsf(x + 0.5f - cx) - ix, py);
    }
}

void gfx_render_rows(uint16_t *dst, int y0, int y1, int stride)
{
    for (int i = 0; i < np; i++) {
        const prim_t *p = &prims[i];
        if (p->yb < y0 || p->ya > y1) continue;
        switch (p->type) {
        case P_BG:     r_bg(p, dst, y0, y1, stride); break;
        case P_LINE:   r_line(p, dst, y0, y1, stride); break;
        case P_RING:   r_ring(p, dst, y0, y1, stride); break;
        case P_TRI:    r_tri(p, dst, y0, y1, stride); break;
        case P_BOX:    r_box(p, dst, y0, y1, stride); break;
        case P_SPRITE: hud_blit(&p->s, 1, dst, y0, y1, stride, scr_w / 2, scr_h / 2, scr_w); break;
        case P_TEXT:   hud_blit_labels(&texts[p->text], 1, dst, y0, y1, stride, scr_w / 2, scr_h / 2, scr_w); break;
        }
    }
}
