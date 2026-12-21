#pragma once
#include <stdint.h>
#include <stdbool.h>

/* On-screen menu: a small translucent button near the rim opens a panel with the views (two
 * columns) and a SETTINGS entry that opens the settings page. Drawn with the gfx layer. */
enum { VIEW_NAVBALL, VIEW_DOCKING, VIEW_LANDING, VIEW_MANEUVER, VIEW_ORBIT, VIEW_RENDEZVOUS, VIEW_ASCENT, VIEW_N };

enum { PAGE_CLOSED, PAGE_VIEWS, PAGE_SETTINGS };

typedef struct {
    uint8_t version;                    /* SETTINGS_VERSION (NVS blob check) */
    uint8_t brightness;                 /* backlight, 10..100 % */
    uint8_t numbers, markers, grid;     /* navball: heading / pitch numbers, markers, grid lines */
    uint8_t night;                      /* red monochrome display */
    uint8_t auto_dock, auto_land;       /* automatic switch to the docking / landing view */
    uint8_t view;                       /* last view chosen in the menu (restored at start-up) */
} settings_t;
#define SETTINGS_VERSION 1
#define SETTINGS_DEFAULT {SETTINGS_VERSION, 100, 1, 1, 1, 0, 1, 1, 0}

/* hit codes: 0..VIEW_N-1 = views, then: */
enum {
    MENU_NONE = -1,                     /* outside everything */
    HIT_SETTINGS = VIEW_N,              /* SETTINGS entry of the views page */
    MENU_BUTTON = 100,                  /* the menu button */
    MENU_PANEL = 101,                   /* panel background */
    HIT_BRIGHT_DOWN = 200, HIT_BRIGHT_UP,
    HIT_NUMBERS, HIT_MARKERS, HIT_GRID, HIT_NIGHT, HIT_AUTO_DOCK, HIT_AUTO_LAND,
    HIT_BACK,
};

/* what is under the screen point (x, y) on the given page */
int menu_hit(int x, int y, int page, int W, int H);
/* adds the menu (button, and the panel of the page) to the gfx list; hot = item being pressed */
void menu_build(int view, int page, int hot, const settings_t *s, int W, int H);
