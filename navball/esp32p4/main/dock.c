/* Docking view (DPAI style), built with the gfx layer (gfx.c) once per frame.
 *
 * Scales and exponents are those of DPAI (DockingPortAlignmentIndicator.cs, MIT, (C) 2014 Bryan
 * Fishman): CDI = translation angle / 90 deg wrapped, power 0.75 (-> 1 below 5..15 m), alignment
 * marker = orientation / 60 deg power 0.8, velocity vector = transverse speed / 3.5 m/s power 0.75. */
#include <math.h>
#include <stdio.h>
#include <string.h>
#include "dock.h"
#include "hud.h"
#include "gfx.h"

#define G_FRAC 0.71f            /* gauge radius (= +-1 on the scales) as a fraction of the screen radius */

static inline uint16_t rgb(int r, int g, int b) { return gfx_rgb(r, g, b); }
static void line(float x0, float y0, float x1, float y1, float w, uint16_t col) { gfx_line(x0, y0, x1, y1, w, col, 1); }
static void ring(float cx, float cy, float r, float w, uint16_t col) { gfx_ring(cx, cy, r, w, col, 1); }
static void tri(float x0, float y0, float x1, float y1, float x2, float y2, uint16_t col) { gfx_tri(x0, y0, x1, y1, x2, y2, col, 1); }
static void sprite(int type, float x, float y) { gfx_sprite(type, x, y); }
static void text(const char *s, float x, float y, float scale, int align, uint16_t col) { gfx_text(s, x, y, scale, align, col); }

static float sexp(float v, float e) { return copysignf(powf(fabsf(v), e), v); }       /* scaleExponentially */
static float wrap1(float a) { return fmodf(fmodf(a + 1, 2) + 2, 2) - 1; }               /* wrapRange */

void dock_build(const dock_data_t *d, int W, int H)
{
    const int scr_r = (W < H ? W : H) / 2 - 1;
    const float cx = W / 2, cy = H / 2, G = scr_r * G_FRAC;
    gfx_bg(rgb(8, 14, 10));
    const uint16_t face = rgb(40, 70, 45), face2 = rgb(28, 48, 32), grey = rgb(105, 105, 105);
    const uint16_t cyan = rgb(80, 220, 255);

    /* fixed gauge face: outer ring, half ring, crosshair, centre circle, roll scale */
    ring(cx, cy, G, 3, face);
    ring(cx, cy, G * 0.5f, 1.5f, face2);
    ring(cx, cy, 14, 2, face);
    line(cx - G, cy, cx - 14, cy, 1.5f, face2); line(cx + 14, cy, cx + G, cy, 1.5f, face2);
    line(cx, cy - G, cx, cy - 14, 1.5f, face2); line(cx, cy + 14, cx, cy + G, 1.5f, face2);
    for (int a = 0; a < 360; a += 30) {
        float s = sinf(a * (float)M_PI / 180), c = cosf(a * (float)M_PI / 180), l = a % 90 ? 12 : 22;
        line(cx + s * (G + 6), cy - c * (G + 6), cx + s * (G + 6 + l), cy - c * (G + 6 + l), a ? 2 : 3, face);
    }

    if (!(d->flags & DOCK_F_PORT)) {
        text(d->flags & DOCK_F_VESSEL ? "NO PORT" : "NO TARGET", cx, cy - G * 0.35f, 0.9f, 0, grey);
        return;
    }

    /* CDI lines: translation deviation, as DPAI (wrapped angle / 90, power 0.75 -> 1 near the port) */
    float e = d->distance <= 5 ? 1.0f : d->distance >= 15 ? 0.75f : 1.0f - 0.25f * (d->distance - 5) / 10;
    int bx = fabsf(d->trans_x) >= 90 ? -1 : 1, by = fabsf(d->trans_y) >= 90 ? -1 : 1;
    float gx = sexp(bx * wrap1(d->trans_x / 90), e), gy = sexp(by * wrap1(d->trans_y / 90), e);
    uint16_t cdi = (bx < 0 || by < 0) ? rgb(191, 0, 13) : rgb(16, 164, 0);
    float lx = cx + gx * G, ly = cy + gy * G;
    float hx = sqrtf(fmaxf(0, G * G - (lx - cx) * (lx - cx))), hy = sqrtf(fmaxf(0, G * G - (ly - cy) * (ly - cy)));
    line(lx, cy - hx, lx, cy + hx, 4, cdi);
    line(cx - hy, ly, cx + hy, ly, 4, cdi);

    /* alignment marker within 60 deg, otherwise an arrow towards the target port axis */
    if (fabsf(d->orient_x) <= 60 && fabsf(d->orient_y) <= 60) {
        sprite(MK_ALIGN, cx + sexp(d->orient_x / 60, 0.8f) * G, cy + sexp(d->orient_y / 60, 0.8f) * G);
        /* roll marker: triangle on the roll scale, rotated by the relative roll */
        float a = -d->roll * (float)M_PI / 180, s = sinf(a), c = cosf(a);
        float r0 = G + 8, r1 = G + 34, hw = 12;
        float tipx = cx + s * r0, tipy = cy - c * r0;
        tri(tipx, tipy, cx + s * r1 + c * hw, cy - c * r1 + s * hw, cx + s * r1 - c * hw, cy - c * r1 - s * hw, cyan);
    } else {
        float n = sqrtf(d->orient_x * d->orient_x + d->orient_y * d->orient_y);
        float ux = d->orient_x / n, uy = d->orient_y / n, r0 = G * 0.30f, r1 = G * 0.62f;
        line(cx + ux * r0, cy + uy * r0, cx + ux * r1, cy + uy * r1, 8, cyan);
        tri(cx + ux * (r1 + 34), cy + uy * (r1 + 34), cx + ux * r1 - uy * 22, cy + uy * r1 + ux * 22,
            cx + ux * r1 + uy * 22, cy + uy * r1 - ux * 22, cyan);
    }

    /* velocity vector: transverse speed (3.5 m/s at the edge), prograde if closing */
    float vx = fmaxf(-3.5f, fminf(3.5f, d->tvel_x)) / 3.5f, vy = fmaxf(-3.5f, fminf(3.5f, d->tvel_y)) / 3.5f;
    if (fabsf(d->orient_x) > 90) { vx = -vx; vy = -vy; }
    sprite(d->closure_v > 0 ? MK_PROGRADE : MK_RETROGRADE, cx + sexp(vx, 0.75f) * G, cy + sexp(vy, 0.75f) * G);

    /* readouts (labels as in DPAI: R deg, DST, CVEL, CDST) */
    char buf[16];
    const float ls = 0.52f, vs = 0.78f, R = scr_r;
    snprintf(buf, sizeof buf, "%.1f", d->roll);
    text("R^", cx - 6, cy - R * 0.84f, ls, 1, grey);   text(buf, cx + 6, cy - R * 0.84f, vs, -1, rgb(245, 245, 245));
    snprintf(buf, sizeof buf, "%.1f", d->distance);
    text("DST", cx - R * 0.54f, cy + R * 0.80f, ls, -1, grey); text(buf, cx - R * 0.54f + 64, cy + R * 0.80f, vs, -1, rgb(245, 245, 245));
    snprintf(buf, sizeof buf, "%.2f", d->closure_v);
    text("CVEL", cx + R * 0.10f, cy + R * 0.80f, ls, -1, grey); text(buf, cx + R * 0.10f + 82, cy + R * 0.80f, vs, -1, rgb(245, 245, 245));
    snprintf(buf, sizeof buf, "%.1f", d->closure_d);
    text("CDST", cx - 8, cy + R * 0.91f, ls, 1, grey); text(buf, cx + 4, cy + R * 0.91f, vs, -1, rgb(245, 245, 245));
}
