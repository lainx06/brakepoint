/*
 * The lab's controllers' portable rules (T-03a, card scope 4; docs/controller-guide.md). Used by
 * target/controllers/reference.c, buggy-fast.c and logblock.c, and by tests/host/ctrl_model.c, which runs these rules
 * against simd's own core on the host to fix the numbers (tests/host/test_ctrl.py). Portable C (C11 atomics), no QNX
 * calls, no simd code: a controller uses only the device contract (sim_lidar.h here) and this header.
 *
 * T-04b (R135 Q3): the rule itself (the numbers, the decision, d_req, the loop deadline) moved unchanged to
 * ctrl_rule.h, so that a controller can include the rule without the log ring below (target/controllers/plain.c). This
 * header includes it, so the controllers above compile from the same code as before.
 */
#ifndef CTRL_CORE_H
#define CTRL_CORE_H

#include <stdatomic.h>
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>

#include "ctrl_rule.h"

#define CTRL_LOG_LINE 128u
#define CTRL_RING 64u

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
