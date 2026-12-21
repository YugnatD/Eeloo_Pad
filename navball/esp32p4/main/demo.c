/* Demo data shown when nothing is received for 2 s: plausible, slowly moving values so every
 * view can be looked at without KSP (see demo.h). */
#include <math.h>
#include <string.h>
#include "demo.h"

void demo_dock(dock_data_t *d, float t)
{
    memset(d, 0, sizeof *d);
    d->flags = DOCK_F_PORT;
    d->distance = 25 + 20 * sinf(0.07f * t);
    d->closure_d = d->distance * 0.97f;
    d->trans_x = 9 * sinf(0.31f * t);  d->trans_y = 6 * cosf(0.23f * t);
    d->orient_x = 14 * sinf(0.19f * t); d->orient_y = 10 * cosf(0.27f * t);
    d->roll = fmodf(360 + 25 * sinf(0.11f * t), 360);
    d->tvel_x = 0.6f * sinf(0.41f * t); d->tvel_y = 0.5f * cosf(0.37f * t);
    d->closure_v = 0.3f + 0.4f * sinf(0.07f * t + 1.2f);
}

/* Mun-like landing, Kerbin-like ascent values and orbit: each view reads the fields it needs */
void demo_flight(flight_data_t *f, float t)
{
    memset(f, 0, sizeof *f);
    f->flags = FL_VALID | FL_ATMO | FL_NODE | FL_NEXT;
    strcpy(f->body, "KERBIN");
    float ph = fmodf(t, 60) / 60;                     /* 60 s descent cycle */
    f->alt_radar = 3000 * (1 - ph) * (1 - ph) + 5;
    f->alt = f->alt_radar + 640;
    f->vspeed = -2 * 3000 * (1 - ph) / 60 - 1;
    f->hspeed = 6 * fabsf(sinf(0.2f * t));
    f->srf_speed = hypotf(f->vspeed, f->hspeed);
    f->drift_r = 5 * sinf(0.2f * t); f->drift_f = 3 * cosf(0.15f * t);
    f->gravity = 1.63f; f->max_accel = 7.5f;
    f->gforce = 1.2f + 0.8f * sinf(0.1f * t); f->q_kpa = 14 + 10 * sinf(0.05f * t);
    f->atm_height = 70000; f->pitch = 45 + 40 * sinf(0.05f * t);
    f->ap = 82000 + 4000 * sinf(0.03f * t); f->pe = 71000;
    f->t_ap = 900 - fmodf(t * 10, 900); f->t_pe = 2400 - fmodf(t * 10, 2400);
    f->ecc = 0.0067f; f->inc = 0.12f; f->period = 1950; f->true_anom = fmodf(t * 6, 360);
    f->body_radius = 600000;
    f->node_t = 95 - fmodf(t, 120); f->node_dv_total = 420;
    f->node_dv = f->node_t > 0 ? 420 : fmaxf(0, 420 + f->node_t * 15);
    float a = 0.35f * sinf(0.1f * t), b = 0.25f * cosf(0.13f * t);
    f->burn_x = sinf(a); f->burn_y = sinf(b); f->burn_z = sqrtf(fmaxf(0, 1 - f->burn_x * f->burn_x - f->burn_y * f->burn_y));
    f->next_pe = 75000; f->next_ecc = 0.35f; f->next_dlon = 30; f->next_ap = 620000;
}

void demo_rdv(rdv_data_t *r, float t)
{
    memset(r, 0, sizeof *r);
    r->flags = RV_TARGET | RV_ORBIT;
    r->span = 1950;
    for (int i = 0; i < RV_CURVE_N; i++) {
        float u = (float)i / (RV_CURVE_N - 1);
        r->curve[i] = 12000 - 9000 * cosf(2 * (float)M_PI * (u - 0.62f)) + 2000 * sinf(0.05f * t);
    }
    r->dist = r->curve[0];
    r->ca_time = 0.62f * r->span;
    r->ca_dist = 3000 + 2000 * sinf(0.05f * t);
    r->rel_vel = 85; r->closing = 12 * cosf(0.1f * t); r->ca_vel = 42; r->rel_inc = 0.8f;
}
