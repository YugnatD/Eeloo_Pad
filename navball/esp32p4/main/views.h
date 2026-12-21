#pragma once
#include <stdint.h>

/* Flight views (landing, ascent, maneuver, orbit, rendezvous), drawn with the gfx layer.
 * The data comes from the KSP plugin (FLIGHT and RENDEZVOUS frames, see main.c PROTOCOL). */

#define FL_VALID   0x01                 /* vessel data present */
#define FL_LANDED  0x02                 /* landed or splashed */
#define FL_ATMO    0x04                 /* the body has an atmosphere */
#define FL_NODE    0x08                 /* a maneuver node exists */
#define FL_NEXT    0x10                 /* orbit after the node is valid (same body) */
#define FL_ESCAPE  0x20                 /* the orbit after the node leaves the sphere of influence */

typedef struct {
    uint8_t flags;
    char body[9];                       /* body name, upper case */
    /* surface */
    float alt, alt_radar;               /* altitude above sea level / terrain (m) */
    float vspeed, hspeed, srf_speed;    /* vertical, horizontal, total surface speed (m/s) */
    float drift_r, drift_f;             /* horizontal surface velocity along the vessel right / forward (m/s) */
    float gravity, max_accel;           /* local gravity, max engine acceleration (m/s^2) */
    float gforce, q_kpa;                /* current g, dynamic pressure (kPa) */
    float atm_height, pitch;            /* atmosphere depth (m), nose pitch above the horizon (deg) */
    /* orbit */
    float ap, pe, t_ap, t_pe;           /* apoapsis / periapsis altitude (m), times to them (s) */
    float ecc, inc, period, true_anom;  /* -, deg, s, deg */
    float body_radius;                  /* m */
    /* maneuver node */
    float node_t, node_dv, node_dv_total;   /* time to node (s), remaining / planned delta-v (m/s) */
    float burn_x, burn_y, burn_z;       /* burn direction in the vessel frame (right, top, nose) */
    float next_pe, next_ecc, next_dlon, next_ap;   /* orbit after the node; dlon = periapsis rotation (deg) */
} flight_data_t;

#define RV_TARGET  0x01                 /* a target is set */
#define RV_ORBIT   0x02                 /* same reference body: closest approach and curve valid */
#define RV_CURVE_N 32

typedef struct {
    uint8_t flags;
    float dist, rel_vel, closing;       /* distance (m), relative speed, closing speed (m/s) */
    float ca_dist, ca_time, ca_vel;     /* closest approach: distance (m), time (s), relative speed (m/s) */
    float rel_inc, span;                /* relative inclination (deg), time covered by the curve (s) */
    float curve[RV_CURVE_N];            /* distance (m) at t = i * span / (N - 1) */
} rdv_data_t;

void view_landing(const flight_data_t *f, int W, int H);
void view_ascent(const flight_data_t *f, int W, int H);
void view_maneuver(const flight_data_t *f, int W, int H);
void view_orbit(const flight_data_t *f, int W, int H);
void view_rendezvous(const rdv_data_t *r, int W, int H);
