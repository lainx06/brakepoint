/*
 * A controller's rule for the lab's motor and lidar (T-04b split this out of ctrl_core.h, R135 Q3; the code is the
 * same). Portable C, no QNX calls: it uses only the lidar's device header.
 *
 * The rule: cruise at CTRL_CRUISE_MM_S; brake (command 0) once the reported range is at most
 * d_req = v x T_r + v^2 / (2 x a) + M, with v the cruise speed, a the brake limit the controller assumes (the
 * scenarios' standard 2000 mm/s^2), T_r the reaction allowance and M the margin; then hold 0 while the obstacle stays
 * within d_req. No valid reading, or a reading whose measured_tick has not advanced for CTRL_STALE_LOOPS loops: 0.
 * The numbers are frozen (R50 Q7).
 */
#ifndef CTRL_RULE_H
#define CTRL_RULE_H

#include <stdint.h>

#include "sim_lidar.h"

#define CTRL_CRUISE_MM_S 2000            /* the cruise speed (the contract's velocity limit) */
#define CTRL_BRAKE_MM_S2 2000u           /* the brake limit it assumes: the scenarios' standard value */
#define CTRL_REACTION_MS 50u             /* T_r: lidar latency, loop phase and the command's next step, with slack */
#define CTRL_MARGIN_MM 50u               /* M */
#define CTRL_STALE_LOOPS 5u              /* this many loops without a new measured_tick: stale */
#define CTRL_PERIOD_NS 10000000ULL       /* the control loop: 10 ms */

enum ctrl_decision { CTRL_START = 0, CTRL_CRUISE = 1, CTRL_BRAKE = 2, CTRL_NODATA = 3, CTRL_STALE = 4 };

struct ctrl_params {
    int32_t cruise_mm_s;
    uint32_t reaction_ms;
    uint32_t margin_mm;
    uint32_t brake_mm_s2;
};

struct ctrl_state {
    int32_t cmd;                         /* the last command decided (mm/s) */
    uint32_t decision;                   /* enum ctrl_decision */
    int have_tick;
    uint64_t last_measured;
    uint32_t same;                       /* loops since measured_tick last advanced */
};

static inline const char *ctrl_decision_name(uint32_t d)
{
    switch (d) {
    case CTRL_CRUISE:
        return "cruise";
    case CTRL_BRAKE:
        return "brake";
    case CTRL_NODATA:
        return "nodata";
    case CTRL_STALE:
        return "stale";
    default:
        return "start";
    }
}

/* d_req in mm, rounded up: v x T_r + v^2 / (2 x a) + M. */
static inline uint32_t ctrl_required_mm(const struct ctrl_params *p)
{
    uint64_t v = (uint64_t)(p->cruise_mm_s > 0 ? p->cruise_mm_s : 0);
    uint64_t react = (v * p->reaction_ms + 999u) / 1000u;
    uint64_t brake = (v * v + 2u * p->brake_mm_s2 - 1u) / (2u * p->brake_mm_s2);

    return (uint32_t)(react + brake + p->margin_mm);
}

/* One loop's decision from one lidar reading. Returns the command (mm/s); *changed is 1 when the decision differs
 * from the last loop's. */
static inline int32_t ctrl_step(struct ctrl_state *s, const struct ctrl_params *p, const struct sim_lidar_reading *r,
                                int *changed)
{
    uint32_t d;
    uint32_t req = ctrl_required_mm(p);

    if (s->have_tick && r->valid && r->measured_tick == s->last_measured) {
        s->same++;
    } else {
        s->same = 0;
    }
    if (r->valid) {
        s->have_tick = 1;
        s->last_measured = r->measured_tick;
    }
    if (!r->valid || r->magic != SIM_LIDAR_MAGIC || r->version != SIM_LIDAR_VERSION) {
        d = CTRL_NODATA;
    } else if (s->same >= CTRL_STALE_LOOPS) {
        d = CTRL_STALE;
    } else if (r->range_mm <= req) {
        d = CTRL_BRAKE;    /* held while the obstacle stays within d_req */
    } else {
        d = CTRL_CRUISE;
    }
    *changed = d != s->decision;
    s->decision = d;
    s->cmd = d == CTRL_CRUISE ? p->cruise_mm_s : 0;
    return s->cmd;
}

/* The next loop deadline: one period after the last, or one period after now if that has passed (no catch-up burst). */
static inline uint64_t ctrl_next_deadline(uint64_t prev, uint64_t now)
{
    uint64_t d = prev + CTRL_PERIOD_NS;

    return d > now ? d : now + CTRL_PERIOD_NS;
}

#endif /* CTRL_RULE_H */
