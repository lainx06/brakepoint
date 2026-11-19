/*
 * sim_marks.h: the kernel-trace markers simd stamps into a recorded QNX kernel trace (T-04d, ruling R166;
 * docs/trace-format.md, "Kernel trace", "Markers").
 *
 * Two kinds of QNX user simple event, both of class _NTO_TRACE_USER, made with
 * TraceEvent(_NTO_TRACE_INSERTSUSEREVENT, event, data0, data1) (QNX 8.0 C Library Reference, TraceEvent(),
 * "User-generated trace events": no PROCMGR_AID_TRACE ability is needed; the event is chosen by the caller in
 * _NTO_TRACE_USERFIRST .. _NTO_TRACE_USERLAST, 0 .. 1023):
 *   SIM_MARK_CYCLE (1000): data0 = the control cycle (simd's tick) k, 0 .. ticks_total; data1 = ticks_total;
 *   SIM_MARK_FAULT (1001): data0 = the tick of a FAULT record; data1 = its fault number, 1 .. 5 for F1 .. F5.
 *
 * Both functions only read the plant state (a const pointer) and hand each mark to `emit`, which simd.c implements
 * with the one TraceEvent call; the host tests implement it by recording what they get (tests/host/sim_marks_host.c).
 * Nothing here records anything, so the plant trace (simd's serial lines) is the same with or without the marks.
 * The core (sim_core.h) is not changed by them.
 */
#ifndef SIM_MARKS_H
#define SIM_MARKS_H

#include <stdint.h>

#include "sim_core.h"

#define SIM_MARK_CYCLE 1000u
#define SIM_MARK_FAULT 1001u

typedef void (*sim_mark_emit_fn)(uint32_t event, uint32_t data0, uint32_t data1);

/* The cycle mark of the tick the core has just run (s->tick). */
static inline void sim_marks_cycle(const struct sim *s, sim_mark_emit_fn emit)
{
    emit(SIM_MARK_CYCLE, (uint32_t)s->tick, s->sc.ticks_total);
}

/* A fault mark for every FAULT record from *cursor to the newest record, in record order (the order of the FAULT
 * lines), and *cursor moved past them. Returns how many marks were emitted. */
static inline uint32_t sim_marks_faults(const struct sim *s, uint32_t *cursor, sim_mark_emit_fn emit)
{
    uint32_t n = 0;

    for (; *cursor < s->ntrev; (*cursor)++) {
        const struct sim_trev *e = &s->trev[*cursor];

        if (e->kind == SIM_TR_FAULT) {
            emit(SIM_MARK_FAULT, (uint32_t)e->tick, e->fault);
            n++;
        }
    }
    return n;
}

#endif
