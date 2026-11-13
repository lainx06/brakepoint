/*
 * The lab's controllers' portable rules (T-03a, card scope 4; docs/controller-guide.md). Used by
 * target/controllers/reference.c, buggy-fast.c and logblock.c, and by tests/host/ctrl_model.c, which runs these rules
 * against simd's own core on the host to fix the numbers below (tests/host/test_ctrl.py). Portable C (C11 atomics),
 * no QNX calls, no simd code: a controller uses only the device contract (sim_lidar.h here) and this header.
 *
 * The rule: cruise at CTRL_CRUISE_MM_S; brake (command 0) once the reported range is at most
 * d_req = v x T_r + v^2 / (2 x a) + M, with v the cruise speed, a the brake limit the controller assumes (the
 * scenarios' standard 2000 mm/s^2), T_r the reaction allowance and M the margin; then hold 0 while the obstacle stays
 * within d_req. No valid reading, or a reading whose measured_tick has not advanced for CTRL_STALE_LOOPS loops: 0.
 * The numbers were fixed by the host model's sweep (test_ctrl.py) before any target run and are frozen (R50 Q7).
 */
#ifndef CTRL_CORE_H
#define CTRL_CORE_H

#include <stdatomic.h>
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>

#include "sim_lidar.h"

#define CTRL_CRUISE_MM_S 2000            /* the reference's cruise speed (the contract's velocity limit) */
#define CTRL_BRAKE_MM_S2 2000u           /* the brake limit it assumes: the scenarios' standard value */
#define CTRL_REACTION_MS 50u             /* T_r: lidar latency, loop phase and the command's next step, with slack */
#define CTRL_MARGIN_MM 50u               /* M */
#define CTRL_STALE_LOOPS 5u              /* this many loops without a new measured_tick: stale */
#define CTRL_PERIOD_NS 10000000ULL       /* the control loop: 10 ms */
#define CTRL_LOG_LINE 128u
#define CTRL_RING 64u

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
 * from the last loop's (the controllers log decision changes). */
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

/* The next loop deadline: one period after the last, or one period after now if that has passed (no catch-up burst,
 * the same rule as simd's tick timer). */
static inline uint64_t ctrl_next_deadline(uint64_t prev, uint64_t now)
{
    uint64_t d = prev + CTRL_PERIOD_NS;

    return d > now ? d : now + CTRL_PERIOD_NS;
}

/* The reference's log path: a single-producer (the control thread), single-consumer (the log thread) ring. The
 * producer never waits: a line that finds the ring full is dropped and counted. */
struct ctrl_ring {
    char line[CTRL_RING][CTRL_LOG_LINE];
    uint32_t len[CTRL_RING];
    _Atomic uint32_t head;               /* written by the producer only */
    _Atomic uint32_t tail;               /* written by the consumer only */
    _Atomic uint32_t dropped;            /* lines the producer could not push */
};

static inline void ctrl_ring_init(struct ctrl_ring *g)
{
    memset(g->line, 0, sizeof g->line);
    memset(g->len, 0, sizeof g->len);
    atomic_init(&g->head, 0u);
    atomic_init(&g->tail, 0u);
    atomic_init(&g->dropped, 0u);
}

/* Producer: 1 if the line was queued, 0 if the ring was full (dropped and counted). Never blocks. */
static inline int ctrl_ring_push(struct ctrl_ring *g, const char *s, size_t n)
{
    uint32_t h = atomic_load_explicit(&g->head, memory_order_relaxed);
    uint32_t t = atomic_load_explicit(&g->tail, memory_order_acquire);

    if (h - t >= CTRL_RING) {
        atomic_fetch_add_explicit(&g->dropped, 1u, memory_order_relaxed);
        return 0;
    }
    if (n > CTRL_LOG_LINE) {
        n = CTRL_LOG_LINE;
    }
    memcpy(g->line[h % CTRL_RING], s, n);
    g->len[h % CTRL_RING] = (uint32_t)n;
    atomic_store_explicit(&g->head, h + 1u, memory_order_release);
    return 1;
}

/* Consumer: the next line's length (copied to out), or 0 if the ring is empty. */
static inline size_t ctrl_ring_pop(struct ctrl_ring *g, char *out)
{
    uint32_t t = atomic_load_explicit(&g->tail, memory_order_relaxed);
    uint32_t h = atomic_load_explicit(&g->head, memory_order_acquire);
    size_t n;

    if (t == h) {
        return 0;
    }
    n = g->len[t % CTRL_RING];
    memcpy(out, g->line[t % CTRL_RING], n);
    atomic_store_explicit(&g->tail, t + 1u, memory_order_release);
    return n;
}

#endif /* CTRL_CORE_H */
