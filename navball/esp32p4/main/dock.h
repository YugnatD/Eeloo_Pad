#pragma once
#include <stdint.h>
#include <stdbool.h>

/* Docking view, modelled on NavyFish's Docking Port Alignment Indicator (MIT). The KSP plugin
 * computes the gauge values exactly like DPAI; this module only draws them. */
typedef struct {
    uint8_t flags;              /* DOCK_F_* */
    float trans_x, trans_y;     /* translation deviation (deg), CDI lines */
    float orient_x, orient_y;   /* orientation deviation (deg), alignment marker */
    float roll;                 /* relative roll (deg, 0..360) */
    float tvel_x, tvel_y;       /* transverse velocity (m/s) */
    float closure_v;            /* closing speed (m/s, > 0 = approaching) */
    float closure_d;            /* distance along the target port axis (m) */
    float distance;             /* distance to the target port (m) */
} dock_data_t;

#define DOCK_F_PORT    0x01     /* a target docking port is selected: gauge values valid */
#define DOCK_F_VESSEL  0x02     /* a target is set, but no usable docking port */

/* adds the docking view of a frame (screen W x H) to the gfx list */
void dock_build(const dock_data_t *d, int W, int H);
