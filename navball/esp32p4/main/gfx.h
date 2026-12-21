#pragma once
#include <stdint.h>
#include <stdbool.h>

/* Small 2D vector layer drawn inside the render strips: an ordered list of anti-aliased primitives
 * is built once per frame (gfx_begin + gfx_*), then gfx_render_rows() rasterises, for each strip,
 * only the primitives that touch its rows. Used by the docking / flight views and the menu.
 * Angles of arcs: degrees clockwise from 12 o'clock. a / fa / ba = opacity 0..1. */
static inline uint16_t gfx_rgb(int r, int g, int b) { return (uint16_t)(((r & 0xF8) << 8) | ((g & 0xFC) << 3) | (b >> 3)); }

void gfx_begin(int W, int H);           /* empty list, screen size */
void gfx_bg(uint16_t col);              /* fills the round screen with col, black outside (full rows) */
void gfx_line(float x0, float y0, float x1, float y1, float w, uint16_t col, float a);
void gfx_poly(const float *xy, int n, bool closed, float w, uint16_t col, float a);
void gfx_ring(float cx, float cy, float r, float w, uint16_t col, float a);
void gfx_arc(float cx, float cy, float r, float w, float deg0, float deg1, uint16_t col, float a);
void gfx_tri(float x0, float y0, float x1, float y1, float x2, float y2, uint16_t col, float a);
/* rounded box: centre, half size, corner radius (= half size for a disc), fill and border */
void gfx_box(float cx, float cy, float hx, float hy, float r, uint16_t fill, float fa, float bw, uint16_t border, float ba);
static inline void gfx_disc(float cx, float cy, float r, uint16_t col, float a) { gfx_box(cx, cy, r, r, r, col, a, 0, 0, 0); }
static inline void gfx_rect(float x0, float y0, float x1, float y1, uint16_t col, float a)
{ gfx_box((x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / 2, (y1 - y0) / 2, 0, col, a, 0, 0, 0); }
void gfx_sprite(int type, float x, float y);   /* hud marker sprite centred on (x, y) */
/* text: (x, y) = anchor at mid-height, align -1 left / 0 centre / 1 right, scale = px per glyph px */
void gfx_text(const char *s, float x, float y, float scale, int align, uint16_t col);
float gfx_text_width(const char *s, float scale);
int gfx_count(void);                    /* primitives in the list */

void gfx_render_rows(uint16_t *dst, int y0, int y1, int stride);
