/* On-screen menu (see menu.h), drawn with the gfx layer. The layout is computed by the same
 * functions for the drawing and the hit test. The closed menu is only the button (~0.5 ms/frame). */
#include <math.h>
#include <stdio.h>
#include <string.h>
#include "menu.h"
#include "gfx.h"

static const char *const VIEWS[VIEW_N + 1] = {
    "NAVBALL", "DOCKING", "LANDING", "MANEUVER", "ORBIT", "RENDEZVOUS", "ASCENT", "SETTINGS"};
#define SET_ROWS 8
static const char *const SET_LABELS[SET_ROWS] = {
    "BRIGHTNESS", "NUMBERS", "MARKERS", "GRID", "NIGHT MODE", "AUTO DOCKING", "AUTO LANDING", "BACK"};

/* ---------- layout ---------- */
typedef struct { float cx, cy, hx, hy; } rect_t;

static float CX, CY;

static void button(int W, int H, float *x, float *y, float *r)
{
    float R = (W < H ? W : H) / 2.0f;
    *x = W / 2.0f + 0.90f * R * 0.7071f; *y = H / 2.0f + 0.90f * R * 0.7071f; *r = 27;
}

/* views page: 2 columns x 4 rows (7 views + SETTINGS) */
static rect_t views_panel(void) { return (rect_t){CX, CY, 226, 175}; }
static rect_t view_entry(int i)
{
    rect_t p = views_panel();
    return (rect_t){CX + (i % 2 ? 106 : -106), p.cy - p.hy + 46 + 32 + (i / 2) * 74, 100, 32};
}

/* settings page: one row per setting, BACK at the bottom */
static rect_t set_panel(void) { return (rect_t){CX, CY, 215, 242}; }
static rect_t set_row(int i) { rect_t p = set_panel(); return (rect_t){CX, p.cy - p.hy + 44 + 23 + i * 54, 190, 23}; }

static bool inside(rect_t r, float x, float y, float m) { return fabsf(x - r.cx) <= r.hx + m && fabsf(y - r.cy) <= r.hy + m; }

int menu_hit(int x, int y, int page, int W, int H)
{
    CX = W / 2.0f; CY = H / 2.0f;
    float bx, by, br;
    button(W, H, &bx, &by, &br);
    if ((x - bx) * (x - bx) + (y - by) * (y - by) <= 48 * 48) return MENU_BUTTON;
    if (page == PAGE_VIEWS) {
        for (int i = 0; i <= VIEW_N; i++) if (inside(view_entry(i), x, y, 5)) return i;
        if (inside(views_panel(), x, y, 0)) return MENU_PANEL;
    } else if (page == PAGE_SETTINGS) {
        for (int i = 0; i < SET_ROWS; i++) {
            rect_t r = set_row(i);
            if (!inside(r, x, y, 3)) continue;
            if (i == 0) {                              /* brightness: - and + buttons */
                if (fabsf(x - (CX + 52)) < 40) return HIT_BRIGHT_DOWN;
                if (fabsf(x - (CX + 168)) < 40) return HIT_BRIGHT_UP;
                return MENU_PANEL;
            }
            return HIT_NUMBERS + i - 1;                /* rows 1..6 = toggles, 7 = BACK */
        }
        if (inside(set_panel(), x, y, 0)) return MENU_PANEL;
    }
    return MENU_NONE;
}

/* ---------- drawing ---------- */
#define WHITE gfx_rgb(245, 245, 245)
#define CYAN  gfx_rgb(80, 220, 255)
#define DARK  gfx_rgb(12, 18, 24)
#define GREY  gfx_rgb(120, 120, 120)

static void panel(rect_t p, const char *title)
{
    gfx_box(p.cx, p.cy, p.hx, p.hy, 22, DARK, 0.86f, 2, CYAN, 0.55f);
    gfx_text(title, p.cx, p.cy - p.hy + 26, 0.5f, 0, GREY);
}

static void entry_box(rect_t r, bool cur, bool hot, float radius)
{
    uint16_t f = hot ? gfx_rgb(60, 160, 190) : cur ? gfx_rgb(25, 95, 120) : gfx_rgb(38, 50, 58);
    gfx_box(r.cx, r.cy, r.hx, r.hy, radius, f, hot ? 0.95f : 0.80f, cur ? 2.5f : 1.5f,
            cur ? CYAN : gfx_rgb(90, 100, 110), cur ? 1.0f : 0.6f);
}

static void toggle(float x, float y, bool on, bool hot)
{
    uint16_t f = on ? gfx_rgb(25, 140, 80) : gfx_rgb(50, 58, 64);
    if (hot) f = gfx_rgb(60, 160, 190);
    gfx_box(x, y, 34, 15, 15, f, 1, 1.5f, on ? gfx_rgb(60, 220, 120) : gfx_rgb(90, 100, 110), 1);
    gfx_text(on ? "ON" : "OFF", x, y, 0.45f, 0, WHITE);
}

void menu_build(int view, int page, int hot, const settings_t *s, int W, int H)
{
    CX = W / 2.0f; CY = H / 2.0f;
    float bx, by, br;
    button(W, H, &bx, &by, &br);
    bool lit = hot == MENU_BUTTON || page != PAGE_CLOSED;
    gfx_box(bx, by, br, br, br, DARK, lit ? 0.80f : 0.40f, 2, lit ? CYAN : WHITE, lit ? 0.95f : 0.35f);
    for (int k = -1; k <= 1; k++) gfx_box(bx, by + k * 8, 12, 2, 2, lit ? CYAN : WHITE, lit ? 1.0f : 0.55f, 0, 0, 0);

    if (page == PAGE_VIEWS) {
        panel(views_panel(), "MENU");
        for (int i = 0; i <= VIEW_N; i++) {
            rect_t r = view_entry(i);
            entry_box(r, i == view, i == hot, 12);
            gfx_text(VIEWS[i], r.cx, r.cy, 0.6f, 0, i == VIEW_N ? GREY : WHITE);
        }
    } else if (page == PAGE_SETTINGS) {
        panel(set_panel(), "SETTINGS");
        const uint8_t on[SET_ROWS] = {0, s->numbers, s->markers, s->grid, s->night, s->auto_dock, s->auto_land, 0};
        for (int i = 0; i < SET_ROWS; i++) {
            rect_t r = set_row(i);
            if (i == SET_ROWS - 1) {
                entry_box(r, false, hot == HIT_BACK, 12);
                gfx_text(SET_LABELS[i], r.cx, r.cy, 0.55f, 0, WHITE);
                continue;
            }
            gfx_box(r.cx, r.cy, r.hx, r.hy, 12, gfx_rgb(30, 40, 48), 0.7f, 0, 0, 0);
            gfx_text(SET_LABELS[i], r.cx - r.hx + 16, r.cy, 0.5f, -1, WHITE);
            if (i == 0) {
                char b[8];
                snprintf(b, sizeof b, "%d%%", s->brightness);
                gfx_box(CX + 52, r.cy, 22, 17, 8, hot == HIT_BRIGHT_DOWN ? gfx_rgb(60, 160, 190) : gfx_rgb(50, 58, 64), 1, 1.5f, gfx_rgb(90, 100, 110), 1);
                gfx_box(CX + 168, r.cy, 22, 17, 8, hot == HIT_BRIGHT_UP ? gfx_rgb(60, 160, 190) : gfx_rgb(50, 58, 64), 1, 1.5f, gfx_rgb(90, 100, 110), 1);
                gfx_text("-", CX + 52, r.cy, 0.6f, 0, WHITE);
                gfx_text("+", CX + 168, r.cy, 0.6f, 0, WHITE);
                gfx_text(b, CX + 110, r.cy, 0.5f, 0, WHITE);
            } else {
                toggle(r.cx + r.hx - 44, r.cy, on[i], hot == HIT_NUMBERS + i - 1);
            }
        }
    }
}
