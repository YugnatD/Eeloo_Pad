/* Flight views: landing, ascent, maneuver, orbit, rendezvous (see views.h), built with gfx.c.
 * Layout for the round 720 px panel: title at the top, a graphic in the middle, readout cells
 * (grey label above a white value) at the bottom, everything inside the visible circle. */
#include <math.h>
#include <stdio.h>
#include <string.h>
#include "views.h"
#include "gfx.h"
#include "hud.h"

#define BG     gfx_rgb(8, 12, 16)
#define FACE   gfx_rgb(50, 80, 95)
#define FACE2  gfx_rgb(32, 50, 60)
#define TRACK  gfx_rgb(24, 34, 42)
#define GREY   gfx_rgb(120, 120, 120)
#define WHITE  gfx_rgb(245, 245, 245)
#define CYAN   gfx_rgb(80, 220, 255)
#define GREEN  gfx_rgb(40, 200, 90)
#define YELLOW gfx_rgb(255, 205, 40)
#define ORANGE gfx_rgb(255, 150, 40)
#define RED    gfx_rgb(235, 45, 45)
#define BLUE   gfx_rgb(70, 140, 255)

static float CX, CY;

static float clamp01(float v) { return v < 0 ? 0 : v > 1 ? 1 : v; }
static float sexp(float v, float e) { return copysignf(powf(fabsf(v), e), v); }

/* ---------- number formatting (units in lower case: m, km, Mm, m/s, s, m, h, d) ---------- */
static void fmt_dist(char *b, size_t n, float m)
{
    float a = fabsf(m);
    if (a < 100) snprintf(b, n, "%.1f m", m);
    else if (a < 10000) snprintf(b, n, "%.0f m", m);
    else if (a < 1e6f) snprintf(b, n, "%.1f km", m / 1000);
    else if (a < 1e8f) snprintf(b, n, "%.0f km", m / 1000);
    else snprintf(b, n, "%.1f Mm", m / 1e6f);
}

static void fmt_speed(char *b, size_t n, float v)
{
    if (fabsf(v) < 1000) snprintf(b, n, "%.1f m/s", v);
    else snprintf(b, n, "%.2f km/s", v / 1000);
}

/* KSP clock: days of 6 h (Kerbin) */
static void fmt_time(char *b, size_t n, float s)
{
    const char *sg = s < 0 ? "-" : "";
    float a = fabsf(s);
    if (!isfinite(a)) snprintf(b, n, "--");
    else if (a < 60) snprintf(b, n, "%s%.1f s", sg, a);
    else if (a < 3600) snprintf(b, n, "%s%dm %02ds", sg, (int)a / 60, (int)a % 60);
    else if (a < 21600) snprintf(b, n, "%s%dh %02dm", sg, (int)a / 3600, ((int)a % 3600) / 60);
    else snprintf(b, n, "%s%dd %dh", sg, (int)(a / 21600), (int)fmodf(a, 21600) / 3600);
}

/* ---------- building blocks ---------- */
static void begin(int W, int H, const char *title)
{
    CX = W / 2.0f; CY = H / 2.0f;
    gfx_bg(BG);
    gfx_text(title, CX, 58, 0.55f, 0, GREY);
}

static void message(const char *s) { gfx_text(s, CX, CY, 0.9f, 0, GREY); }

static void cell(float x, float y, const char *label, const char *value, uint16_t col)
{
    gfx_text(label, x, y - 20, 0.46f, 0, GREY);
    gfx_text(value, x, y + 10, 0.72f, 0, col);
}

/* vertical gauge filled from the bottom (frac 0..1) */
static void vbar(float x, float top, float bot, float w, float frac, uint16_t col)
{
    gfx_box(x, (top + bot) / 2, w / 2, (bot - top) / 2, 4, TRACK, 1, 1.5f, FACE, 1);
    float h = (bot - top - 4) * clamp01(frac);
    if (h > 0.5f) gfx_box(x, bot - 2 - h / 2, w / 2 - 2, h / 2, 3, col, 1, 0, 0, 0);
}

/* horizontal gauge filled from the left */
static void hbar(float x0, float x1, float y, float h, float frac, uint16_t col)
{
    gfx_box((x0 + x1) / 2, y, (x1 - x0) / 2, h / 2, h / 2, TRACK, 1, 1.5f, FACE, 1);
    float w = (x1 - x0 - 4) * clamp01(frac);
    if (w > h - 4) gfx_box(x0 + 2 + w / 2, y, w / 2, h / 2 - 2, h / 2 - 2, col, 1, 0, 0, 0);
}

/* scope: rings and crosshair centred on (x, y) */
static void scope(float x, float y, float S)
{
    gfx_ring(x, y, S, 2.5f, FACE, 1);
    gfx_ring(x, y, S / 2, 1.5f, FACE2, 1);
    gfx_line(x - S, y, x - 14, y, 1.5f, FACE2, 1); gfx_line(x + 14, y, x + S, y, 1.5f, FACE2, 1);
    gfx_line(x, y - S, x, y - 14, 1.5f, FACE2, 1); gfx_line(x, y + 14, x, y + S, 1.5f, FACE2, 1);
    gfx_ring(x, y, 12, 2, WHITE, 0.7f);
}

/* arrow from radius r0 to r1 of (x, y) along the unit direction (ux, uy) */
static void arrow(float x, float y, float ux, float uy, float r0, float r1, uint16_t col)
{
    gfx_line(x + ux * r0, y + uy * r0, x + ux * r1, y + uy * r1, 8, col, 1);
    gfx_tri(x + ux * (r1 + 30), y + uy * (r1 + 30), x + ux * r1 - uy * 20, y + uy * r1 + ux * 20,
            x + ux * r1 + uy * 20, y + uy * r1 - ux * 20, col, 1);
}

/* ---------- LANDING: horizontal drift scope, altitude / vertical speed bars, suicide burn ---------- */
void view_landing(const flight_data_t *f, int W, int H)
{
    begin(W, H, "LANDING");
    if (!(f->flags & FL_VALID)) { message("NO DATA"); return; }
    char b[24];

    /* drift: horizontal surface velocity in the vessel frame, edge = 20 m/s, half ring = 5 m/s */
    const float sx = CX, sy = 300, S = 150;
    scope(sx, sy, S);
    gfx_text("5", sx + S * 0.354f + 12, sy - S * 0.354f - 12, 0.4f, 0, GREY);
    gfx_text("20", sx + S * 0.707f + 16, sy - S * 0.707f - 16, 0.4f, 0, GREY);
    float v = hypotf(f->drift_r, f->drift_f), px = sx, py = sy;
    if (v > 0.02f) {
        float k = sqrtf(fminf(1, v / 20)) * S / v;
        px = sx + f->drift_r * k; py = sy - f->drift_f * k;
        gfx_line(sx, sy, px, py, 4, YELLOW, 1);
    }
    gfx_disc(px, py, 9, YELLOW, 1);

    /* radar altitude (log scale, 10 km full) and vertical speed (centred on 0, +-50 m/s) */
    vbar(115, 170, 430, 22, log10f(1 + fmaxf(0, f->alt_radar)) / 4, GREEN);
    gfx_text("ALT", 115, 452, 0.45f, 0, GREY);
    gfx_box(605, 300, 11, 130, 4, TRACK, 1, 1.5f, FACE, 1);
    gfx_line(590, 300, 620, 300, 1.5f, GREY, 1);
    float vn = sexp(fmaxf(-1, fminf(1, f->vspeed / 50)), 0.5f) * 126;
    bool fast = f->vspeed < -8 && f->alt_radar < 300;
    if (fabsf(vn) > 1) gfx_box(605, 300 - vn / 2, 9, fabsf(vn) / 2, 3, fast ? RED : CYAN, 1, 0, 0, 0);
    gfx_text("VS", 605, 452, 0.45f, 0, GREY);

    /* suicide burn: stopping distance at full thrust versus radar altitude */
    float anet = f->max_accel - f->gravity, frac = 0;
    if (f->flags & FL_LANDED) {
        gfx_text("LANDED", CX, 482, 0.8f, 0, GREEN);
    } else if (f->vspeed < -0.5f) {
        if (anet <= 0.05f) {
            gfx_text("TWR < 1", CX, 482, 0.8f, 0, RED);
            frac = 1;
        } else {
            float d = f->vspeed * f->vspeed / (2 * anet);
            frac = d / fmaxf(f->alt_radar, 0.1f);
            if (frac >= 1) gfx_text("BURN NOW", CX, 482, 0.8f, 0, RED);
            else {
                char t[16];
                fmt_time(t, sizeof t, (f->alt_radar - d) / -f->vspeed);
                snprintf(b, sizeof b, "BURN IN %s", t);
                gfx_text(b, CX, 482, 0.7f, 0, frac > 0.8f ? YELLOW : WHITE);
            }
        }
    } else {
        gfx_text("BURN --", CX, 482, 0.7f, 0, GREY);
    }
    hbar(200, 520, 512, 16, frac, frac >= 1 ? RED : frac > 0.8f ? YELLOW : GREEN);

    fmt_dist(b, sizeof b, f->alt_radar);   cell(220, 565, "ALT", b, WHITE);
    fmt_speed(b, sizeof b, f->vspeed);     cell(360, 565, "VS", b, fast ? RED : WHITE);
    fmt_speed(b, sizeof b, f->hspeed);     cell(500, 565, "HS", b, WHITE);
    if (f->vspeed < -0.1f && !(f->flags & FL_LANDED)) fmt_time(b, sizeof b, f->alt_radar / -f->vspeed);
    else snprintf(b, sizeof b, "--");
    cell(290, 635, "TTI", b, WHITE);
    snprintf(b, sizeof b, "%.2f", f->gravity > 0 ? f->max_accel / f->gravity : 0);
    cell(430, 635, "TWR", b, WHITE);
}

/* ---------- ASCENT: altitude tape (altitude, apoapsis, atmosphere), pitch, Q and G ---------- */
void view_ascent(const flight_data_t *f, int W, int H)
{
    begin(W, H, "ASCENT");
    if (!(f->flags & FL_VALID)) { message("NO DATA"); return; }
    char b[24];

    /* altitude tape */
    const float tx = 150, top = 140, bot = 520;
    float span = fmaxf(fmaxf(f->atm_height * 1.2f, f->ap * 1.1f), fmaxf(f->alt * 1.1f, 1000));
#define TAPE_Y(m) (bot - 2 - (bot - top - 4) * clamp01((m) / span))
    vbar(tx, top, bot, 24, f->alt / span, GREEN);
    fmt_dist(b, sizeof b, span);
    gfx_text(b, tx, top - 18, 0.42f, 0, GREY);
    if (f->flags & FL_ATMO) {
        float ya = TAPE_Y(f->atm_height);
        gfx_line(tx - 18, ya, tx + 18, ya, 2, CYAN, 0.8f);
        gfx_text("ATM", tx + 26, ya, 0.4f, -1, CYAN);
    }
    if (f->ap > 0) {
        float yp = TAPE_Y(f->ap);
        gfx_tri(tx + 14, yp, tx + 34, yp - 9, tx + 34, yp + 9, ORANGE, 1);
        gfx_text("AP", tx + 40, yp, 0.42f, -1, ORANGE);
    }
    float yl = TAPE_Y(f->alt);
    gfx_tri(tx - 14, yl, tx - 34, yl - 9, tx - 34, yl + 9, WHITE, 1);
#undef TAPE_Y

    /* pitch: quarter dial from the horizon (right) to the vertical (top) */
    const float pcx = 300, pcy = 430, PR = 170;
    gfx_arc(pcx, pcy, PR, 3, 0, 90, FACE, 1);
    for (int a = 0; a <= 90; a += 15) {
        float s = sinf(a * (float)M_PI / 180), c = cosf(a * (float)M_PI / 180), l = a % 45 ? 10 : 20;
        gfx_line(pcx + s * (PR - l), pcy - c * (PR - l), pcx + s * PR, pcy - c * PR, 2, FACE, 1);
    }
    gfx_text("90", pcx, pcy - PR - 18, 0.4f, 0, GREY);
    gfx_text("45", pcx + PR * 0.707f + 18, pcy - PR * 0.707f - 16, 0.4f, 0, GREY);
    gfx_text("0", pcx + PR + 16, pcy, 0.4f, 0, GREY);
    float pa = (90 - fmaxf(-10, fminf(90, f->pitch))) * (float)M_PI / 180;
    gfx_line(pcx, pcy, pcx + sinf(pa) * (PR - 8), pcy - cosf(pa) * (PR - 8), 5, CYAN, 1);
    gfx_disc(pcx, pcy, 8, CYAN, 1);
    snprintf(b, sizeof b, "%.1f^", f->pitch);
    gfx_text("PITCH", pcx + 105, pcy - 62, 0.45f, 0, GREY);
    gfx_text(b, pcx + 105, pcy - 32, 0.72f, 0, WHITE);

    /* dynamic pressure (40 kPa full) and g (5 g full) */
    vbar(585, 230, 450, 20, f->q_kpa / 40, f->q_kpa > 25 ? ORANGE : CYAN);
    gfx_text("Q", 585, 470, 0.45f, 0, GREY);
    snprintf(b, sizeof b, "%.1f", f->q_kpa);
    gfx_text(b, 585, 494, 0.45f, 0, WHITE);
    vbar(640, 230, 450, 20, f->gforce / 5, f->gforce > 4 ? ORANGE : CYAN);
    gfx_text("G", 640, 470, 0.45f, 0, GREY);
    snprintf(b, sizeof b, "%.1f", f->gforce);
    gfx_text(b, 640, 494, 0.45f, 0, WHITE);

    fmt_dist(b, sizeof b, f->alt);  cell(220, 572, "ALT", b, WHITE);
    if (f->ap > 0) fmt_dist(b, sizeof b, f->ap); else snprintf(b, sizeof b, "--");
    cell(360, 572, "AP", b, ORANGE);
    if (f->ap > 0 && f->ecc < 1) fmt_time(b, sizeof b, f->t_ap); else snprintf(b, sizeof b, "--");
    cell(500, 572, "T AP", b, WHITE);
    fmt_speed(b, sizeof b, f->vspeed);  cell(290, 640, "VS", b, WHITE);
    snprintf(b, sizeof b, "%.2f", f->gravity > 0 ? f->max_accel / f->gravity : 0);
    cell(430, 640, "TWR", b, WHITE);
}

/* ---------- MANEUVER: alignment on the burn vector, countdown, delta-v left ---------- */
void view_maneuver(const flight_data_t *f, int W, int H)
{
    begin(W, H, "MANEUVER");
    if (!(f->flags & FL_VALID)) { message("NO DATA"); return; }
    if (!(f->flags & FL_NODE)) { message("NO NODE"); return; }
    char b[24];

    /* burn vector seen from the nose: half ring = 10 deg, edge = 45 deg, arrow beyond */
    const float sx = CX, sy = 290, S = 160, e = 0.4608f;
    scope(sx, sy, S);
    gfx_text("10^", sx + S * 0.354f + 16, sy - S * 0.354f - 14, 0.4f, 0, GREY);
    gfx_text("45^", sx + S * 0.707f + 20, sy - S * 0.707f - 18, 0.4f, 0, GREY);
    float th = acosf(fmaxf(-1, fminf(1, f->burn_z))) * 180 / (float)M_PI;
    float dx = f->burn_x, dy = -f->burn_y, dn = hypotf(dx, dy);
    if (dn > 1e-5f) { dx /= dn; dy /= dn; } else { dx = 0; dy = 0; }
    if (th <= 45) gfx_sprite(MK_MANEUVER, sx + dx * powf(th / 45, e) * S, sy + dy * powf(th / 45, e) * S);
    else {
        arrow(sx, sy, dx, dy, S * 0.3f, S * 0.6f, BLUE);
        snprintf(b, sizeof b, "%.0f^", th);
        gfx_text(b, sx - dx * 50, sy - dy * 50, 0.6f, 0, BLUE);
    }

    /* countdown to the burn start (half the burn before the node) */
    float tb = f->max_accel > 0.01f ? f->node_dv / f->max_accel : -1;
    float ts = tb >= 0 ? f->node_t - tb / 2 : f->node_t;
    if (ts > 0) {
        gfx_text("BURN IN", CX, 478, 0.45f, 0, GREY);
        fmt_time(b, sizeof b, ts);
        gfx_text(b, CX, 510, 1.0f, 0, ts < 10 ? YELLOW : WHITE);
    } else {
        gfx_text("BURN", CX, 478, 0.45f, 0, GREY);
        gfx_text("NOW", CX, 510, 1.0f, 0, th < 5 ? GREEN : RED);
    }
    hbar(200, 520, 552, 16, f->node_dv_total > 0 ? f->node_dv / f->node_dv_total : 0, CYAN);

    fmt_speed(b, sizeof b, f->node_dv);  cell(235, 612, "DV", b, WHITE);
    if (tb >= 0) fmt_time(b, sizeof b, tb); else snprintf(b, sizeof b, "--");
    cell(360, 612, "BURN", b, WHITE);
    fmt_time(b, sizeof b, f->node_t);    cell(485, 612, "NODE", b, WHITE);
}

/* ---------- ORBIT: orbit diagram in its plane (periapsis to the right), readouts ---------- */
static void orbit_path(float ox, float oy, float k, float p, float e, float rot, float rlim, uint16_t col, float w)
{
    float pts[2 * 96];
    float numax = e < 1 ? (float)M_PI : acosf(-1 / e) * 0.999f;
    float c = (p / rlim - 1) / e;                          /* clip the far parts beyond rlim */
    if (e > 1e-4f && c > -1) numax = fminf(numax, acosf(fminf(1, c)));
    bool closed = numax >= (float)M_PI - 1e-3f;
    int n = 96;
    for (int i = 0; i < n; i++) {
        float nu = closed ? 2 * (float)M_PI * i / n : -numax + 2 * numax * i / (n - 1);
        float r = p / (1 + e * cosf(nu)), a = nu + rot;
        pts[2 * i] = ox + r * cosf(a) * k;
        pts[2 * i + 1] = oy - r * sinf(a) * k;
    }
    gfx_poly(pts, n, closed, w, col, 1);
}

void view_orbit(const flight_data_t *f, int W, int H)
{
    begin(W, H, "ORBIT");
    if (!(f->flags & FL_VALID)) { message("NO DATA"); return; }
    gfx_text(f->body, CX, 88, 0.5f, 0, CYAN);
    char b[24];

    const float R = fmaxf(f->body_radius, 1), ox = CX, oy = 300, M = 185;
    const float atm = (f->flags & FL_ATMO) ? f->atm_height : 0;
    float e = fmaxf(0, f->ecc), p = (f->pe + R) * (1 + e);
    float L = e < 0.98f ? p / (1 - e) : 4 * (f->pe + R);
    bool next = (f->flags & FL_NEXT) && !(f->flags & FL_ESCAPE);
    float e2 = fmaxf(0, f->next_ecc), p2 = (f->next_pe + R) * (1 + e2);
    if (next) L = fmaxf(L, e2 < 0.98f ? p2 / (1 - e2) : 4 * (f->next_pe + R));
    L = fminf(fmaxf(L, (R + atm) * 1.05f), 60 * R);
    const float k = M / L, rlim = L * 1.3f;

    gfx_disc(ox, oy, R * k, gfx_rgb(45, 75, 120), 1);
    if (atm > 0) gfx_ring(ox, oy, (R + atm) * k, 2, gfx_rgb(70, 130, 190), 0.5f);
    if (next) orbit_path(ox, oy, k, p2, e2, f->next_dlon * (float)M_PI / 180, rlim, ORANGE, 2.5f);
    orbit_path(ox, oy, k, p, e, 0, rlim, CYAN, 3);

    float rp = (f->pe + R) * k;                            /* periapsis (right), apoapsis (left) */
    gfx_disc(ox + rp, oy, 5, CYAN, 1);
    gfx_text("PE", ox + rp + 22, oy, 0.42f, -1, CYAN);
    if (e < 1) {
        float ra = p / (1 - e) * k;
        if (ra < rlim * k) {
            gfx_disc(ox - ra, oy, 5, CYAN, 1);
            gfx_text("AP", ox - ra - 22, oy, 0.42f, 1, CYAN);
        }
    }
    float nu = f->true_anom * (float)M_PI / 180, r = p / (1 + e * cosf(nu)) * k;
    gfx_disc(ox + r * cosf(nu), oy - r * sinf(nu), 8, WHITE, 1);

    if (f->flags & FL_ESCAPE) gfx_text("NODE: ESCAPE", CX, 505, 0.45f, 0, ORANGE);
    else if (next) {
        char t[16];
        if (e2 < 1) { fmt_dist(t, sizeof t, f->next_ap); snprintf(b, sizeof b, "AP %s", t); }
        else snprintf(b, sizeof b, "ESCAPE");
        gfx_text(b, CX - 12, 505, 0.45f, 1, ORANGE);
        fmt_dist(t, sizeof t, f->next_pe); snprintf(b, sizeof b, "PE %s", t);
        gfx_text(b, CX + 12, 505, 0.45f, -1, ORANGE);
    }

    if (e < 1) fmt_dist(b, sizeof b, f->ap); else snprintf(b, sizeof b, "--");
    cell(240, 545, "AP", b, WHITE);
    fmt_dist(b, sizeof b, f->pe);       cell(480, 545, "PE", b, WHITE);
    if (e < 1) fmt_time(b, sizeof b, f->t_ap); else snprintf(b, sizeof b, "--");
    cell(240, 603, "T AP", b, WHITE);
    fmt_time(b, sizeof b, f->t_pe);     cell(480, 603, "T PE", b, WHITE);
    snprintf(b, sizeof b, "%.2f^", f->inc);  cell(300, 658, "INC", b, WHITE);
    if (e < 1) fmt_time(b, sizeof b, f->period); else snprintf(b, sizeof b, "--");
    cell(420, 658, "PERIOD", b, WHITE);
}

/* ---------- RENDEZVOUS: distance over the coming orbit, closest approach ---------- */
void view_rendezvous(const rdv_data_t *r, int W, int H)
{
    begin(W, H, "RENDEZVOUS");
    if (!(r->flags & RV_TARGET)) { message("NO TARGET"); return; }
    char b[24];

    const float gx0 = 130, gx1 = 590, gy0 = 150, gy1 = 370;
    gfx_box((gx0 + gx1) / 2, (gy0 + gy1) / 2, (gx1 - gx0) / 2, (gy1 - gy0) / 2, 10, gfx_rgb(14, 22, 28), 1, 1.5f, FACE, 1);
    bool orb = r->flags & RV_ORBIT;
    if (orb && r->span > 0) {
        float maxd = 1;
        for (int i = 0; i < RV_CURVE_N; i++) maxd = fmaxf(maxd, r->curve[i]);
        maxd *= 1.1f;
        const float px0 = gx0 + 12, px1 = gx1 - 12, py0 = gy0 + 28, py1 = gy1 - 28;
        float pts[2 * RV_CURVE_N];
        for (int i = 0; i < RV_CURVE_N; i++) {
            pts[2 * i] = px0 + (px1 - px0) * i / (RV_CURVE_N - 1);
            pts[2 * i + 1] = py1 - (py1 - py0) * clamp01(r->curve[i] / maxd);
        }
        gfx_line(px0, py1, px1, py1, 1, FACE, 1);
        gfx_poly(pts, RV_CURVE_N, false, 3, CYAN, 1);
        if (r->ca_time >= 0 && r->ca_time <= r->span) {
            float x = px0 + (px1 - px0) * r->ca_time / r->span, y = py1 - (py1 - py0) * clamp01(r->ca_dist / maxd);
            gfx_line(x, py1, x, y, 1.5f, YELLOW, 0.6f);
            gfx_disc(x, y, 7, YELLOW, 1);
            gfx_text("CA", x, y - 20, 0.42f, 0, YELLOW);
        }
        fmt_dist(b, sizeof b, maxd);
        gfx_text(b, gx0 + 12, gy0 + 14, 0.4f, -1, GREY);
        gfx_text("NOW", gx0 + 12, gy1 - 13, 0.4f, -1, GREY);
        fmt_time(b, sizeof b, r->span);
        gfx_text(b, gx1 - 12, gy1 - 13, 0.4f, 1, GREY);
    } else {
        gfx_text("OTHER SOI", CX, (gy0 + gy1) / 2, 0.7f, 0, GREY);
    }

    fmt_dist(b, sizeof b, r->dist);       cell(240, 432, "DST", b, WHITE);
    fmt_speed(b, sizeof b, r->rel_vel);   cell(480, 432, "RVEL", b, WHITE);
    if (orb) fmt_dist(b, sizeof b, r->ca_dist); else snprintf(b, sizeof b, "--");
    cell(240, 502, "CA", b, YELLOW);
    if (orb) fmt_time(b, sizeof b, r->ca_time); else snprintf(b, sizeof b, "--");
    cell(480, 502, "T CA", b, WHITE);
    if (orb) fmt_speed(b, sizeof b, r->ca_vel); else snprintf(b, sizeof b, "--");
    cell(240, 572, "V CA", b, WHITE);
    if (orb) snprintf(b, sizeof b, "%.2f^", r->rel_inc); else snprintf(b, sizeof b, "--");
    cell(480, 572, "RINC", b, WHITE);
    fmt_speed(b, sizeof b, r->closing);   cell(360, 640, "CLOSING", b, r->closing > 0 ? GREEN : WHITE);
}
