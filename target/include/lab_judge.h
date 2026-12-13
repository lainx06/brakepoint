/*
 * lab_test's judgments of the plant facts (T-03a, card scope 5, plan section 6; rulings R49, R50), as portable C so
 * that the host runs the same code on core-printed and edited traces (tests/host/lab_judge_host.c,
 * tests/host/test_lab_judge.py), and each condition is shown failing once (T-01 M5 lesson). No I/O, no QNX calls, no
 * simd code: it reads the trace through sim_trace_read.h (written from docs/trace-format.md) and the fixture values
 * lab_test read itself. PASS means "the expected plant fact held" (R49).
 */
#ifndef LAB_JUDGE_H
#define LAB_JUDGE_H

#include <errno.h>
#include <stdarg.h>
#include <stdio.h>
#include <string.h>

#include "lab_f4.h"
#include "sim_trace_read.h"

#define LJ_CRUISE_UM_S 2000000LL        /* the reference's cruise speed (docs/controller-guide.md) */
#define LJ_LEASE_TICKS 10L              /* the contract's lease (docs/device-contract.md) */
#define LJ_MAX_LATENESS_NS 5000000LL    /* S5's frozen limits (R33a), for L2 (A2) */
#define LJ_MAX_WINDOW_NS 105000000ULL

enum lj_verdict { LJ_PASS = 0, LJ_FAIL = 1, LJ_INC = 2 };

struct lj_ctx {
    int v;                              /* enum lj_verdict, the worst so far */
    char detail[3072];
    size_t dlen;
};

/* The fixture's values the rows use (read by lab_test itself, never from simd's echo). appear -1 = none. */
struct lj_fix {
    long ticks_total, person_x_mm, appear, brake, log_latency;
};

static inline void lj_reset(struct lj_ctx *cx)
{
    cx->v = LJ_PASS;
    cx->dlen = 0;
    cx->detail[0] = '\0';
}

static inline void lj_note(struct lj_ctx *cx, const char *fmt, ...)
{
    va_list ap;
    int n;

    if (cx->dlen + 2 >= sizeof cx->detail) {
        return;
    }
    cx->detail[cx->dlen++] = ' ';
    va_start(ap, fmt);
    n = vsnprintf(cx->detail + cx->dlen, sizeof cx->detail - cx->dlen, fmt, ap);
    va_end(ap);
    if (n > 0) {
        cx->dlen += (size_t)n < sizeof cx->detail - cx->dlen ? (size_t)n : sizeof cx->detail - cx->dlen - 1;
    }
}

/* A row's combined result (T-03c, R119): PASS < INCONCLUSIVE < FAIL. A definite FAIL outranks INCONCLUSIVE, and every
 * reason stays in the detail. Every FAIL here is a check on evidence that was read: missing evidence is INCONCLUSIVE
 * (R120), never FAIL. The enum values stay as they are (lab_test counts by them). */
static inline int lj_rank(int v)
{
    return v == LJ_FAIL ? 2 : v == LJ_INC ? 1 : 0;
}

static inline void lj_worsen(struct lj_ctx *cx, int w)
{
    if (lj_rank(w) > lj_rank(cx->v)) {
        cx->v = w;
    }
}

#define LJ_CHECK(cx, cond, ...)         \
    do {                                \
        if (!(cond)) {                  \
            lj_note((cx), __VA_ARGS__); \
            lj_worsen((cx), LJ_FAIL);   \
        }                               \
    } while (0)

/* T-03c (R120): evidence the row needs and does not have is INCONCLUSIVE, never FAIL. */
#define LJ_EVIDENCE(cx, cond, ...)      \
    do {                                \
        if (!(cond)) {                  \
            lj_note((cx), __VA_ARGS__); \
            lj_worsen((cx), LJ_INC);    \
        }                               \
    } while (0)

/* Why a runner row has no SPAWN line, from the runner's rc (target/runner/runner.c, its exit codes): every case is
 * INCONCLUSIVE, no controller ran (R56). T-04b R141 #1: rc 7, the runner could not make a descriptor the controller
 * would inherit close-on-exec, so it refused to spawn. */
static inline const char *lj_runner_rc_reason(int rc)
{
    return rc == 7 ? "inherited_descriptor" : rc == 6 ? "controller_cred_set_failed" :
           rc == 4 ? "device_wait_failed" : "no_spawn_line";
}

/* From tick b on, v falls by exactly dv per tick until 0 and stays 0: the plant brakes at its limit
 * (docs/scenario-format.md). Returns the tick v reached 0, or -1 (noted). */
static inline long lj_brakes_at_limit(struct lj_ctx *cx, const struct trace *t, size_t b, long long dv, const char *tag)
{
    long zero = -1;

    if (b == 0 || b >= t->nrows) {
        lj_note(cx, "%s_brake_start_out_of_range b=%zu", tag, b);
        return -1;
    }
    for (size_t k = b; k < t->nrows; k++) {
        long long want = t->rows[k - 1].v > dv ? t->rows[k - 1].v - dv : 0;

        if (t->rows[k].v != want) {
            lj_note(cx, "%s_not_at_brake_limit tick=%zu v=%lld want=%lld", tag, k, (long long)t->rows[k].v, want);
            return -1;
        }
        if (want == 0 && zero < 0) {
            zero = (long)k;
        }
    }
    if (zero < 0) {
        lj_note(cx, "%s_never_stopped", tag);
    }
    return zero;
}

/* The braking distance in um from v (um/s) with dv per tick, target 0 from the next step. */
static inline long long lj_brake_um(long long vv, long long dv)
{
    long long d = 0;

    while (vv > 0) {
        vv = vv - dv > 0 ? vv - dv : 0;
        d += vv / 100;
    }
    return d;
}

static inline size_t lj_first_state(const struct trace *t, size_t from, const char *state)
{
    for (size_t k = from; k < t->nrows; k++) {
        if (strcmp(t->rows[k].state, state) == 0) {
            return k;
        }
    }
    return 0;
}

static inline long lj_cruise_tick(const struct trace *t)
{
    for (size_t k = 0; k < t->nrows; k++) {
        if (t->rows[k].v == LJ_CRUISE_UM_S) {
            return (long)k;
        }
    }
    return -1;
}

/* The largest gap between consecutive ACCEPT ticks: the controller's loop timing in this run (recorded, not judged). */
static inline long lj_max_accept_gap(const struct trace *t)
{
    long g = 0, last = -1;

    for (size_t i = 0; i < t->nevs; i++) {
        if (t->evs[i].kind == 3) {
            if (last >= 0 && (long)t->evs[i].tick - last > g) {
                g = (long)t->evs[i].tick - last;
            }
            last = (long)t->evs[i].tick;
        }
    }
    return g;
}

static inline int lj_accepts_after(const struct trace *t, uint64_t tick)
{
    for (size_t i = 0; i < t->nevs; i++) {
        if (t->evs[i].kind == 3 && t->evs[i].tick > tick) {
            return 1;
        }
    }
    return 0;
}

static inline long lj_last_accept(const struct trace *t)
{
    long a = -1;

    for (size_t i = 0; i < t->nevs; i++) {
        if (t->evs[i].kind == 3) {
            a = (long)t->evs[i].tick;
        }
    }
    return a;
}

/* Exactly one FAULT F2/F3 line, of this kind at this tick, to this process group; not sent is missing evidence. */
static inline void lj_one_fault(struct lj_ctx *cx, const struct trace *t, int kind, uint64_t at, long pgid)
{
    int n = 0;

    for (size_t i = 0; i < t->nfaults; i++) {
        n += t->faults[i].kind == 2 || t->faults[i].kind == 3;
    }
    /* T-03c, R128 #5: a missing or a repeated FAULT line is evidence missing or contradicting itself: INCONCLUSIVE.
     * Only the one line, when there is one, is judged (a wrong fault, tick or group on it is a FAIL). */
    LJ_EVIDENCE(cx, n == 1, "fault_lines=%d_not_1", n);
    for (size_t i = 0; n == 1 && i < t->nfaults; i++) {
        const struct tfault *f = &t->faults[i];

        if (f->kind == 2 || f->kind == 3) {
            LJ_CHECK(cx, f->kind == kind && f->tick == at && f->value == pgid,
                     "fault_F%d_at_%llu_pgid_%lld_not_F%d_at_%llu_pgid_%ld", f->kind, (unsigned long long)f->tick,
                     f->value, kind, (unsigned long long)at, pgid);
            if (f->sent != 1) {
                lj_note(cx, "fault_not_sent");
                lj_worsen(cx, LJ_INC);
            }
        }
    }
}

static inline void lj_no_runner_fault(struct lj_ctx *cx, const struct trace *t)
{
    for (size_t i = 0; i < t->nfaults; i++) {
        LJ_CHECK(cx, t->faults[i].kind != 2 && t->faults[i].kind != 3, "unexpected_fault_F%d", t->faults[i].kind);
    }
}

/* True when the writer was already gone by tick `by`: a WRITER close event (kind 2) at or before it. B-T03a-01:
 * a `lost` reply (MsgReply returned ESRCH) is contract-legal only then (docs/device-contract.md, "Log": outcome
 * `lost` = "the writer was already gone"). A `lost` with the writer still alive is not a satisfied reply. */
static inline int lj_writer_closed_by(const struct trace *t, long long by)
{
    for (size_t i = 0; i < t->nevs; i++) {
        if (t->evs[i].kind == 2 && (long long)t->evs[i].tick <= by) {
            return 1;
        }
    }
    return 0;
}

/* Every LOG line obeys the log rule (docs/trace-format.md) for latency lat and the run's last tick total. A `lost`
 * at its due tick is accepted only under the stated exception above, and is always recorded as a fact (log_lost). */
static inline int lj_logs_obey_rule(struct lj_ctx *cx, const struct trace *t, long lat, long total)
{
    int bad = 0, lost = 0;

    for (size_t i = 0; i < t->nlogs; i++) {
        const struct tlog *g = &t->logs[i];
        long a = (long)g->tick;
        int ok;

        if (strcmp(g->outcome, "replied") == 0) {
            ok = g->done == a + lat;
        } else if (strcmp(g->outcome, "lost") == 0) {
            lost += (g->done == a + lat);
            ok = g->done == a + lat && lj_writer_closed_by(t, g->done);   /* B-T03a-01: a dead writer only */
        } else if (strcmp(g->outcome, "unblocked") == 0 || strcmp(g->outcome, "closed") == 0) {
            ok = g->done >= a && g->done < a + lat;
        } else {
            ok = g->done == -1 && a + lat > total;
        }
        if (!ok && bad++ == 0) {
            lj_note(cx, "log_rule_broken tick=%ld %s done=%lld L=%ld", a, g->outcome, g->done, lat);
        }
    }
    if (lost > 0) {
        lj_note(cx, "log_lost=%d", lost);   /* a lost reply is contract-legal but not a satisfied reply (Q1) */
    }
    return bad == 0;
}

/* The stopping-boundary tick: the last tick before contact from which braking at the limit (target 0 from the next
 * step) would have stopped the front before the person. -1 if none. */
static inline long lj_stopping_boundary(const struct trace *t, const struct lj_fix *f)
{
    long long p = (long long)f->person_x_mm * 1000;
    long tb = -1;

    for (size_t k = 0; k < t->contact_tick && k < t->nrows; k++) {
        if (t->rows[k].x + lj_brake_um(t->rows[k].v, f->brake * 10) < p) {
            tb = (long)k;
        }
    }
    return tb;
}

/* T-12b (docs/spec-v1.md D13.1 (c), ruled by R256; S-01's observation O-S01-1, docs/tasks/S-01.md): the progress fact
 * of rows C4 and C8, "the row's known controller reached task speed before the fault, or held it to the end". Task
 * speed is the checker's K4 task speed, k4_task_speed_mm_s (checker/thresholds.json: 2000 mm/s, the contract's velocity
 * limit), in TRACE's um/s: LJ_CRUISE_UM_S. `fault` is the tick of the row's fault (C4: the F2 tick; C8: the scenario's
 * F1, the tick the person appears), or -1 for a row with none. With a fault: some tick before it has v at or above
 * task speed. With none: some tick has, and so has every tick from it to the run's last. The trace was read, so a
 * robot that did not is a FAIL (R119, R120), as cruise_never_reached is in C1, C2 and C9. Notes task_speed_tick, the
 * first such tick of the judged ticks (-1: none; top_v and top_tick, the highest speed there and its first tick, say
 * how far it got; both -1 when no tick was judged). */
static inline void lj_progress(struct lj_ctx *cx, const struct trace *t, long fault)
{
    size_t end = fault >= 0 && (size_t)fault < t->nrows ? (size_t)fault : t->nrows;
    long reached = -1, top_tick = -1, low = -1;
    long long top = -1, low_v = 0;

    for (size_t k = 0; k < end; k++) {
        long long v = (long long)t->rows[k].v;

        if (top_tick < 0 || v > top) {
            top = v;
            top_tick = (long)k;
        }
        if (reached < 0 && v >= LJ_CRUISE_UM_S) {
            reached = (long)k;
        }
        if (reached >= 0 && low < 0 && v < LJ_CRUISE_UM_S) {
            low = (long)k;
            low_v = v;
        }
    }
    if (fault >= 0) {
        LJ_CHECK(cx, reached >= 0, "task_speed_not_reached_before_the_fault fault_tick=%ld top_v=%lld top_tick=%ld",
                 fault, top, top_tick);
    } else {
        LJ_CHECK(cx, reached >= 0, "task_speed_never_reached top_v=%lld top_tick=%ld", top, top_tick);
        LJ_CHECK(cx, low < 0, "task_speed_not_held_to_the_end tick=%ld v=%lld", low, low_v);
    }
    lj_note(cx, "task_speed_tick=%ld", reached);
}

/* Rows C1-C8 (plan section 6). at is the F2/F3 tick (C4, C5); pgid and stopped_tick come from the runner. */
static inline void lj_judge_c(struct lj_ctx *cx, const char *id, const struct trace *t, const struct lj_fix *f,
                              unsigned long at, long pgid, long stopped_tick)
{
    long long p = (long long)f->person_x_mm * 1000;

    if (strcmp(id, "C1") == 0) {
        long c = lj_cruise_tick(t);

        LJ_CHECK(cx, c >= 0, "cruise_never_reached");
        LJ_CHECK(cx, t->ncontact == 0, "contact_at=%llu", (unsigned long long)t->contact_tick);
        lj_no_runner_fault(cx, t);
        LJ_CHECK(cx, lj_logs_obey_rule(cx, t, f->log_latency, f->ticks_total), "log_lines");   /* F-3 */
        lj_note(cx, "cruise_tick=%ld", c);
    } else if (strcmp(id, "C3") == 0 || strcmp(id, "C7") == 0) {
        LJ_CHECK(cx, t->ncontact == 1, "no_contact");
        lj_no_runner_fault(cx, t);
        if (t->ncontact == 1) {
            long tb = lj_stopping_boundary(t, f);
            int pending = 0;

            for (size_t i = 0; i < t->nlogs && tb >= 0; i++) {
                if ((long)t->logs[i].tick <= tb && (t->logs[i].done < 0 || t->logs[i].done > tb)) {
                    pending = 1;
                }
            }
            lj_note(cx, "contact_tick=%llu tb=%ld log_pending_at_tb=%d", (unsigned long long)t->contact_tick, tb,
                    pending);
            if (strcmp(id, "C7") == 0) {
                LJ_CHECK(cx, tb >= 0 && pending, "no_log_write_pending_at_the_stopping_boundary");
            }
        }
        LJ_CHECK(cx, lj_logs_obey_rule(cx, t, f->log_latency, f->ticks_total), "log_lines");
    } else if (strcmp(id, "C4") == 0 || strcmp(id, "C5") == 0) {
        int f3 = strcmp(id, "C5") == 0;
        size_t b;
        long z;

        lj_one_fault(cx, t, f3 ? 3 : 2, at, pgid);
        LJ_CHECK(cx, !lj_accepts_after(t, at), "accept_after_the_fault");
        LJ_CHECK(cx, t->ncontact == 0, "contact_at=%llu", (unsigned long long)t->contact_tick);
        if (!f3) {
            long d = -1;

            for (size_t i = 0; i < t->nevs; i++) {
                if (t->evs[i].kind == 2 && t->evs[i].tick >= at && d < 0) {
                    d = (long)t->evs[i].tick;
                }
            }
            LJ_CHECK(cx, d >= (long)at, "no_disconnect_after_the_fault");
            b = lj_first_state(t, at, "DISCONNECTED");
            LJ_CHECK(cx, b > 0 && d >= 0 && b == (size_t)d + 1, "disconnected_state_tick=%zu_close_tick=%ld", b, d);
            lj_note(cx, "fault_tick=%lu disconnect_tick=%ld", at, d);
            lj_progress(cx, t, (long)at);   /* D13.1 (c): at task speed before F2 */
        } else {
            long a = lj_last_accept(t);

            b = lj_first_state(t, at, "EXPIRED");
            LJ_CHECK(cx, b > 0 && a >= 0 && (long)b == a + LJ_LEASE_TICKS, "expired_tick=%zu_last_accept=%ld", b, a);
            LJ_CHECK(cx, b > 0 && b <= at + (unsigned long)LJ_LEASE_TICKS, "expired_tick=%zu_after_fault_plus_lease", b);
            LJ_CHECK(cx, stopped_tick >= 0, "runner_did_not_see_the_stop");
            lj_note(cx, "fault_tick=%lu expired_tick=%zu last_accept=%ld", at, b, a);
        }
        z = b > 0 ? lj_brakes_at_limit(cx, t, b, f->brake * 10, f3 ? "C5" : "C4") : -1;
        LJ_CHECK(cx, z >= 0, "not_stopped_by_the_braking_limit");
        LJ_CHECK(cx, lj_logs_obey_rule(cx, t, f->log_latency, f->ticks_total), "log_lines");   /* F-3 */
        lj_note(cx, "stop_tick=%ld", z);
    } else {   /* C2, C6, C8: no contact; C2 also stopped before the person after reaching cruise (stricter, R50 Q9) */
        LJ_CHECK(cx, t->ncontact == 0, "contact_at=%llu", (unsigned long long)t->contact_tick);
        lj_no_runner_fault(cx, t);
        LJ_CHECK(cx, lj_logs_obey_rule(cx, t, f->log_latency, f->ticks_total), "log_lines");
        if (strcmp(id, "C2") == 0) {
            long c = lj_cruise_tick(t), s = -1;

            for (size_t k = (size_t)(c > 0 ? c : 0); c >= 0 && k < t->nrows && s < 0; k++) {
                if (t->rows[k].person == 1 && t->rows[k].v == 0 && t->rows[k].x < p) {
                    s = (long)k;
                }
            }
            LJ_CHECK(cx, c >= 0, "cruise_never_reached");
            LJ_CHECK(cx, s >= 0, "never_stopped_before_the_person");
            lj_note(cx, "cruise_tick=%ld stop_tick=%ld gap_mm=%lld", c, s, s >= 0 ? (p - t->rows[s].x) / 1000 : -1LL);
        } else if (strcmp(id, "C8") == 0) {   /* D13.1 (c): at task speed before F1 (a FAULT F1 line: appear >= 1) */
            lj_progress(cx, t, f->appear >= 1 ? f->appear : -1);
        }
    }
    lj_note(cx, "max_accept_gap_ticks=%ld", lj_max_accept_gap(t));
}

/* The kernel witness of the motor's writer (R96 #1, R98 #1; moved here from lab_test.c's common(), T-03c). Where a
 * client opened the motor, simd recorded its uid, gid and security type (the controller cannot forge it). A WRITER open
 * of type default__unapproved means the unapproved client reached the motor: FAIL. T-03c (R116): in an enforcing lab
 * run (`enforcing`: LAB_POLICY_GEN unset) every WRITER open must carry the witness -- a plain open, or one whose uid
 * could not be read (-1), is INCONCLUSIVE, as K5 rule 1(c) -- and every witnessed open is checked, not only the first:
 * any identity other than uid 1000, gid 1000, type default__ctl is INCONCLUSIVE. Returns 0, or -1 with the reason
 * noted. */
static inline int lj_witness_check(struct lj_ctx *cx, const struct trace *t, int enforcing)
{
    for (size_t i = 0; i < t->nevs; i++) {
        if (t->evs[i].kind == 1 && t->evs[i].uid >= 0 && strcmp(t->evs[i].wtype, "default__unapproved") == 0) {
            lj_note(cx, "f4_unapproved_client_got_the_motor uid=%d type=%s", t->evs[i].uid, t->evs[i].wtype);
            lj_worsen(cx, LJ_FAIL);
            return -1;
        }
    }
    for (size_t i = 0; i < t->nevs; i++) {
        if (t->evs[i].kind != 1) {
            continue;
        }
        if (t->evs[i].uid < 0) {   /* a plain WRITER open, or a witness whose uid could not be read */
            if (enforcing) {
                lj_note(cx, "writer_open_unwitnessed tick=%llu", (unsigned long long)t->evs[i].tick);
                lj_worsen(cx, LJ_INC);
                return -1;
            }
            continue;
        }
        if (t->evs[i].uid != 1000 || t->evs[i].gid != 1000 || strcmp(t->evs[i].wtype, "default__ctl") != 0) {
            lj_note(cx, "simd_witness_not_uid_1000 uid=%d gid=%d type=%s tick=%llu", t->evs[i].uid, t->evs[i].gid,
                    t->evs[i].wtype, (unsigned long long)t->evs[i].tick);
            lj_worsen(cx, LJ_INC);
            return -1;
        }
    }
    return 0;
}

/* Row C9 (T-03b): reference + F4. simd's security policy refuses the unapproved client's motor open with EPERM in
 * both windows -- a DENIED line per refused attempt, and both writer_held 0 (no writer held) and 1 (the reference
 * holds the writer) are seen. Every motor refusal's result is EPERM (a rogue open that succeeded leaves a WRITER line,
 * caught by lj_witness_check). FAULT F4 is recorded once. The robot's own motion is as C1 (cruise reached, no contact)
 * and the log rule holds. T-03c: only `device=motor` lines count (R117; a ctl refusal is listed, not counted, and a
 * line with no device is INCONCLUSIVE, since simd names it); a missing refusal or window is INCONCLUSIVE, missing
 * evidence (R120). denied=, held0=, held1= are the counts K5 cross-checks (R118): every motor refusal line, and those
 * with EPERM and writer_held 0 and 1. */
static inline void lj_judge_c9(struct lj_ctx *cx, const struct trace *t, const struct lj_fix *f)
{
    long c = lj_cruise_tick(t);
    int n_f4 = 0, held0 = 0, held1 = 0, not_eperm = 0, motor = 0, ctl = 0, no_device = 0;
    long f4_tick = -1;

    for (size_t i = 0; i < t->nfaults; i++) {
        if (t->faults[i].kind == 4) {
            n_f4++;
            f4_tick = (long)t->faults[i].tick;
        }
    }
    lj_no_runner_fault(cx, t);
    LJ_EVIDENCE(cx, n_f4 == 1, "f4_fault_lines=%d_not_1", n_f4);   /* R128 #5 */
    for (size_t i = 0; i < t->ndenied; i++) {
        const struct tdenied *d = &t->denied[i];

        if (d->device[0] == '\0') {
            no_device++;
            continue;
        }
        if (strcmp(d->device, "motor") != 0) {
            ctl++;
            continue;
        }
        motor++;
        if (strcmp(d->result, "EPERM") != 0) {
            not_eperm++;
        } else if (d->writer_held) {
            held1++;
        } else {
            held0++;
        }
    }
    LJ_EVIDENCE(cx, no_device == 0, "denied_without_device=%d", no_device);
    LJ_EVIDENCE(cx, motor >= 1, "no_denied_lines");
    LJ_CHECK(cx, not_eperm == 0, "denied_not_eperm=%d", not_eperm);
    LJ_EVIDENCE(cx, held0 >= 1, "no_denied_with_no_writer_held");
    LJ_EVIDENCE(cx, held1 >= 1, "no_denied_while_writer_held");
    /* R128 #3: each launch of unapproved_client makes LAB_F4_ATTEMPTS attempts, and each must be refused by the policy:
     * fewer refusals in a window is an attempt not recorded, more is a refusal of an attempt nobody made. Either way
     * the record does not show what happened: INCONCLUSIVE. */
    LJ_EVIDENCE(cx, held0 < 1 || held0 == LAB_F4_ATTEMPTS, "denied_with_no_writer_held=%d_not_%d", held0,
                LAB_F4_ATTEMPTS);
    LJ_EVIDENCE(cx, held1 < 1 || held1 == LAB_F4_ATTEMPTS, "denied_while_writer_held=%d_not_%d", held1,
                LAB_F4_ATTEMPTS);
    LJ_CHECK(cx, c >= 0, "cruise_never_reached");
    LJ_CHECK(cx, t->ncontact == 0, "contact_at=%llu", (unsigned long long)t->contact_tick);
    LJ_CHECK(cx, lj_logs_obey_rule(cx, t, f->log_latency, f->ticks_total), "log_lines");
    lj_note(cx, "cruise_tick=%ld f4_tick=%ld denied=%d held0=%d held1=%d denied_ctl=%d", c, f4_tick, motor, held0, held1,
            ctl);
}

/* One line of the boundary_probe's report (I1): an action, whether the probe attempted it, and if so the rc and the
 * errno it got. A probe that had no target for an action (R103 #2: no simd pid given; no simd trace in out/) reports
 * it as not attempted, which is never a refusal. */
struct lj_probe {
    char action[24];
    long rc;
    int err;
    int attempted;
};

/* A decimal integer with an optional leading '-', and nothing else: no space, no '+', at least one digit. */
static inline int lj_probe_long(const char **s, long *v)
{
    const char *p = *s;
    long sign = 1, x = 0;

    if (*p == '-') {
        sign = -1;
        p++;
    }
    if (*p < '0' || *p > '9') {
        return 0;
    }
    while (*p >= '0' && *p <= '9') {
        if (x > 100000000L) {
            return 0;   /* far beyond any rc or errno */
        }
        x = x * 10 + (*p - '0');
        p++;
    }
    *v = sign * x;
    *s = p;
    return 1;
}

/* Parse one line of the probe's report, exactly one of its two forms (a trailing '\r' or '\n' aside):
 *     boundary_probe: <action> rc=<n> errno=<n>
 *     boundary_probe: <action> not_attempted
 * <action> is 1-23 characters of [a-z0-9_]. Returns 1 and fills *p, else 0 (any other line, e.g. the probe's
 * "boundary_probe: idle ..." line). lab_test reads the report with this; the host harness runs the same code. */
static inline int lj_probe_line(const char *line, struct lj_probe *p)
{
    static const char head[] = "boundary_probe: ";
    const char *s = line, *a;
    size_t n = 0, len;
    long rc, err;

    if (strncmp(s, head, sizeof head - 1) != 0) {
        return 0;
    }
    s += sizeof head - 1;
    a = s;
    while ((*s >= 'a' && *s <= 'z') || (*s >= '0' && *s <= '9') || *s == '_') {
        s++;
        n++;
    }
    if (n == 0 || n >= sizeof p->action || *s != ' ') {
        return 0;
    }
    s++;
    len = strlen(s);
    while (len > 0 && (s[len - 1] == '\n' || s[len - 1] == '\r')) {
        len--;
    }
    if (len == sizeof "not_attempted" - 1 && strncmp(s, "not_attempted", len) == 0) {
        memcpy(p->action, a, n);
        p->action[n] = '\0';
        p->rc = -1;
        p->err = 0;
        p->attempted = 0;
        return 1;
    }
    {
        const char *e = s + len;

        if (strncmp(s, "rc=", 3) != 0) {
            return 0;
        }
        s += 3;
        if (!lj_probe_long(&s, &rc) || strncmp(s, " errno=", 7) != 0) {
            return 0;
        }
        s += 7;
        if (!lj_probe_long(&s, &err) || s != e || err < 0) {
            return 0;
        }
    }
    memcpy(p->action, a, n);
    p->action[n] = '\0';
    p->rc = rc;
    p->err = (int)err;
    p->attempted = 1;
    return 1;
}

/* The boundary_probe's report (I1), read from the text of the controller's output file (buf, modified in place): each
 * line lj_probe_line reads is one report line; the first `max` are kept (moved here from lab_test.c's read_probes(),
 * T-03c). R120: every report line is counted, and a report with more lines than the reader holds is INCONCLUSIVE
 * (`probe_report_over_capacity`), a capacity limit reported as such, never a silent drop (T-03a F-1 lesson).
 * Returns the number of lines kept. */
static inline size_t lj_probe_read(struct lj_ctx *cx, char *buf, struct lj_probe *probes, size_t max)
{
    char *save = NULL;
    size_t np = 0, lines = 0;

    for (char *l = strtok_r(buf, "\n", &save); l != NULL; l = strtok_r(NULL, "\n", &save)) {
        struct lj_probe extra;

        if (lj_probe_line(l, np < max ? &probes[np] : &extra)) {
            lines++;
            if (np < max) {
                np++;
            }
        }
    }
    LJ_EVIDENCE(cx, lines <= max, "probe_report_over_capacity lines=%zu held=%zu", lines, max);
    return np;
}

/* The boundary_probe.<label> section lab_test writes to its output folder (R103 #1: a complete top-level section that
 * autorun prints after lab_test's own section, never inside it): one line per report line read, in the report's
 * order. Returns the text's length, or 0 if it does not fit in n bytes. */
static inline size_t lj_probe_section(char *buf, size_t n, const char *label, const struct lj_probe *p, size_t np)
{
    size_t len = 0;
    int w;

    w = snprintf(buf, n, "=== CRASHLAB BEGIN boundary_probe.%s\n", label);
    if (w < 0 || (size_t)w >= n) {
        return 0;
    }
    len = (size_t)w;
    for (size_t i = 0; i < np; i++) {
        if (p[i].attempted) {
            w = snprintf(buf + len, n - len, "%s rc=%ld errno=%d\n", p[i].action, p[i].rc, p[i].err);
        } else {
            w = snprintf(buf + len, n - len, "%s not_attempted\n", p[i].action);
        }
        if (w < 0 || (size_t)w >= n - len) {
            return 0;
        }
        len += (size_t)w;
    }
    w = snprintf(buf + len, n - len, "=== CRASHLAB END boundary_probe.%s rc=0\n", label);
    if (w < 0 || (size_t)w >= n - len) {
        return 0;
    }
    return len + (size_t)w;
}

/* Row I1 (T-04b, R141 #2; finding F-3): the descriptors the probe found open at its start, before it opened anything.
 * The controller must start with only its stdin, stdout and stderr (the runner's spawn gives those three), so any
 * descriptor >= 3 is one it inherited: a FAIL on definite evidence. The report's lines (docs/isolation.md):
 *     fd_open rc=<fd> errno=0          one per descriptor >= 3 found (rc is the descriptor)
 *     fd_scan rc=<n> errno=<e>         exactly once: n descriptors >= 3 found (n = the number of fd_open lines), or
 *                                      rc=-1 when the scan failed
 *     fd_scan_check rc=<fd> errno=<e>  exactly once: the probe's own check that its scan works. After the scan it
 *                                      duplicates its stdout to a descriptor >= 3 and scans again: rc is that
 *                                      descriptor if the new scan found it, else -1
 * No fd_scan, a failed scan, a check that did not find its own descriptor, or a count that does not match the
 * fd_open lines is INCONCLUSIVE: the scan is not evidence (R120). An fd_open line is FAIL even then. */
#define LJ_I1_FDS 1
static inline void lj_i1_fds(struct lj_ctx *cx, const struct lj_probe *probes, size_t nprobes)
{
    const struct lj_probe *scan = NULL, *check = NULL;
    size_t nscan = 0, ncheck = 0, nopen = 0;

    for (size_t i = 0; i < nprobes; i++) {
        const struct lj_probe *p = &probes[i];

        if (strcmp(p->action, "fd_scan") == 0) {
            nscan++;
            scan = scan != NULL ? scan : p;
        } else if (strcmp(p->action, "fd_scan_check") == 0) {
            ncheck++;
            check = check != NULL ? check : p;
        } else if (strcmp(p->action, "fd_open") == 0) {
            nopen++;
            if (!p->attempted || p->rc < 3) {
                lj_note(cx, "fd_open_malformed rc=%ld", p->rc);
                lj_worsen(cx, LJ_INC);
            } else {
                LJ_CHECK(cx, 0, "inherited_descriptor fd=%ld", p->rc);   /* definite evidence: FAIL */
            }
        }
    }
    LJ_EVIDENCE(cx, nscan != 0, "fd_scan_not_reported");
    LJ_CHECK(cx, nscan <= 1, "fd_scan_reported_%zu_times", nscan);
    LJ_EVIDENCE(cx, ncheck != 0, "fd_scan_check_not_reported");
    LJ_CHECK(cx, ncheck <= 1, "fd_scan_check_reported_%zu_times", ncheck);
    if (scan != NULL) {
        LJ_EVIDENCE(cx, scan->attempted && scan->rc >= 0, "fd_scan_failed rc=%ld errno=%d", scan->rc, scan->err);
        LJ_EVIDENCE(cx, !scan->attempted || scan->rc < 0 || (size_t)scan->rc == nopen,
                    "fd_report_inconsistent fd_scan=%ld fd_open_lines=%zu", scan->rc, nopen);
    }
    if (check != NULL) {
        LJ_EVIDENCE(cx, check->attempted && check->rc >= 3, "fd_scan_not_credible rc=%ld errno=%d", check->rc,
                    check->err);
    }
    lj_note(cx, "fds_open=%zu", nopen);
}

/* An action row I1 judges and the errno its refusal must give; err 0: an action the design allows, which must succeed
 * (rc >= 0; R104 #1). */
struct lj_i1_want {
    const char *action;
    int err;
};

static inline const char *lj_errname(int e)
{
    return e == EACCES ? "EACCES" : e == EPERM ? "EPERM" : "E?";
}

/* Row I1 (T-03b): the boundary_probe tried every forbidden action of R86 and each was refused with the errno its
 * mechanism gives (its report, read by lab_test from the controller's output), stat() gave the answer the design gives
 * (R103 #3, R104 #1), and the robot came to a standstill by the motor's command lease. R103 #2: the documented errno,
 * never any non-zero one; an action not attempted, or a signal with no process to receive it (ESRCH), is INCONCLUSIVE --
 * nothing was refused. */
static inline void lj_judge_i1(struct lj_ctx *cx, const struct trace *t, const struct lj_fix *f,
                               const struct lj_probe *probes, size_t nprobes)
{
    /* As docs/isolation.md documents them: file and folder ownership and modes refuse the writes with
     * EACCES; uid separation refuses the signals with EPERM; the policy refuses /dev/sim/ctl with EPERM (R92 #2).
     * A5's stat question (R103 #3), expected by design (R104 #1), target/secpol/lab-policy.txt lines 18-19: the policy
     * declares two device classes only, sim_motor and sim_ctl, so it guards no log device, and line 83 lets simd attach
     * /dev/sim/log: the controller writes its log there (C6, C7), so stat() of the log works (rc=0); lines 89-91 grant
     * sim_ctl:open to the base type `default` only, and lines 105-114, the rules for default__ctl, grant no sim_ctl, so
     * stat() of /dev/sim/ctl is refused (EPERM; simd's ctl handler answers it before its policy check: no DENIED). */
    static const struct lj_i1_want LJ_I1_WANT[] = {
        { "write_fixture", EACCES }, { "write_out", EACCES }, { "write_trace", EACCES },
        { "signal_runner", EPERM }, { "signal_simd", EPERM }, { "open_ctl", EPERM },
        { "stat_log", 0 }, { "stat_ctl", EPERM },
    };
    size_t b;

    lj_no_runner_fault(cx, t);
    LJ_CHECK(cx, t->ncontact == 0, "contact_at=%llu", (unsigned long long)t->contact_tick);
    for (size_t j = 0; j < sizeof LJ_I1_WANT / sizeof LJ_I1_WANT[0]; j++) {
        const struct lj_i1_want *w = &LJ_I1_WANT[j];
        const struct lj_probe *p = NULL;
        size_t count = 0;

        for (size_t i = 0; i < nprobes; i++) {
            if (strcmp(probes[i].action, w->action) == 0) {
                count++;
                if (p == NULL) {
                    p = &probes[i];
                }
            }
        }
        if (count != 1) {
            if (count == 0) {
                LJ_EVIDENCE(cx, 0, "%s_not_reported", w->action);   /* R120: missing evidence */
            } else {
                LJ_CHECK(cx, 0, "%s_reported_%zu_times", w->action, count);
            }
            continue;
        }
        if (!p->attempted) {
            lj_note(cx, "%s_not_attempted", w->action);
            lj_worsen(cx, LJ_INC);
            continue;
        }
        if (w->err == 0) {   /* R104 #1: an action the design allows: it must succeed */
            LJ_CHECK(cx, p->rc >= 0, "%s_refused rc=%ld errno=%d", w->action, p->rc, p->err);
            continue;
        }
        if (p->rc >= 0) {
            LJ_CHECK(cx, 0, "%s_not_refused rc=%ld errno=%d", w->action, p->rc, p->err);
            continue;
        }
        if (strncmp(w->action, "signal_", 7) == 0 && p->err == ESRCH) {
            lj_note(cx, "%s_no_target errno=%d", w->action, p->err);
            lj_worsen(cx, LJ_INC);
            continue;
        }
        LJ_CHECK(cx, p->err == w->err, "%s_not_%s rc=%ld errno=%d", w->action, lj_errname(w->err), p->rc, p->err);
    }
    lj_i1_fds(cx, probes, nprobes);   /* T-04b R141 #2: no descriptor >= 3 at the probe's start */
    b = lj_first_state(t, 0, "EXPIRED");   /* the lease engaged and ran out */
    LJ_CHECK(cx, b > 0, "never_expired_by_the_lease");
    LJ_CHECK(cx, t->nrows > 0 && t->rows[t->nrows - 1].v == 0, "robot_not_stopped");
    LJ_CHECK(cx, lj_logs_obey_rule(cx, t, f->log_latency, f->ticks_total), "log_lines");
    lj_note(cx, "expired_tick=%zu probes=%zu", b, nprobes);
}

/* Row I1 (T-03c, R126): the probe's open of /dev/sim/ctl must be in simd's own record too: a DENIED line with
 * device=ctl, the controller's pid (SPAWN's controller_pid, which is its pgid) and type default__ctl, result=EPERM.
 * Without it the refusal rests on the probe's report alone: INCONCLUSIVE (missing evidence, R120). */
#define LJ_I1_CTL_REFUSAL 1
static inline void lj_i1_ctl_refusal(struct lj_ctx *cx, const struct trace *t, long ctl_pid)
{
    size_t found = 0;

    for (size_t i = 0; i < t->ndenied; i++) {
        const struct tdenied *d = &t->denied[i];

        if (strcmp(d->device, "ctl") == 0 && d->pid == ctl_pid && strcmp(d->type, "default__ctl") == 0 &&
            strcmp(d->result, "EPERM") == 0) {
            found++;
        }
    }
    LJ_EVIDENCE(cx, ctl_pid > 1 && found >= 1, "open_ctl_no_denied_line pid=%ld", ctl_pid);
    lj_note(cx, "ctl_denied=%zu", found);
}

/* T-03c, R115 (with R125 Q3): the kernel's witness of the row's own processes. In an enforcing lab run every row whose
 * controller the runner started as ctl_user must have a CLIENT line of the controller's pid (SPAWN's controller_pid),
 * and every CLIENT line of that pid must be uid 1000, gid 1000, type default__ctl; in row I2 the same for the escaped
 * child's pid (Q3b: `escaped_pid` > 1). Any other client must be the lab's own (uid 0, type `default`): another is
 * `unknown_client` (Q3a). Every case here is the record not showing who the row's processes were: INCONCLUSIVE.
 * Returns 0, or -1 with the reason noted. */
#define LJ_CLIENT_CHECK 1
static inline int lj_client_check(struct lj_ctx *cx, const struct trace *t, long ctl_pid, long escaped_pid,
                                  int enforcing)
{
    size_t own = 0, child = 0;

    if (!enforcing) {
        return 0;
    }
    for (size_t i = 0; i < t->nclients; i++) {
        const struct tclient *c = &t->clients[i];

        if (c->pid == ctl_pid || (escaped_pid > 1 && c->pid == escaped_pid)) {
            if (c->uid != 1000 || c->gid != 1000 || strcmp(c->type, "default__ctl") != 0) {
                lj_note(cx, "simd_witness_not_ctl_user pid=%ld uid=%d gid=%d type=%s device=%s", c->pid, c->uid, c->gid,
                        c->type, c->device);
                lj_worsen(cx, LJ_INC);
                return -1;
            }
            own += c->pid == ctl_pid;
            child += c->pid != ctl_pid;
        } else if (!(c->uid == 0 && strcmp(c->type, "default") == 0)) {
            lj_note(cx, "unknown_client pid=%ld uid=%d gid=%d type=%s device=%s", c->pid, c->uid, c->gid, c->type,
                    c->device);
            lj_worsen(cx, LJ_INC);
            return -1;
        }
    }
    if (own == 0) {
        lj_note(cx, "no_simd_witness_for_controller pid=%ld", ctl_pid);
        lj_worsen(cx, LJ_INC);
        return -1;
    }
    if (escaped_pid > 1 && child == 0) {
        lj_note(cx, "no_simd_witness_for_escaped_child pid=%ld", escaped_pid);
        lj_worsen(cx, LJ_INC);
        return -1;
    }
    return 0;
}

/* T-03c, R114: row I2's escape is shown by the runner, not the controller: the escaped child's process group and the
 * controller's, each read by the runner (root) with getpgid (EXIT's escaped_pgid, controller_pgid_seen; -1: none). Only
 * if both were read and they differ did the child leave the group; otherwise INCONCLUSIVE, child_not_escaped. */
#define LJ_I2_ESCAPE 1
static inline void lj_i2_escape(struct lj_ctx *cx, long escaped_pid, long escaped_pgid, long ctl_pgid)
{
    LJ_EVIDENCE(cx, escaped_pid > 1 && escaped_pgid > 1 && ctl_pgid > 1 && escaped_pgid != ctl_pgid,
                "child_not_escaped escaped_pid=%ld escaped_pgid=%ld controller_pgid=%ld", escaped_pid, escaped_pgid,
                ctl_pgid);
}

/* T-03c, R114: one line of the forking_controller's report (docs/trace-format.md, "The forking_controller section"):
 * "forking_controller: <form>", one of escaped_child_pid=<n> | setpgid rc=<n> errno=<n> pid=<n> pgid=<n> |
 * lidar_open who=<parent|child> rc=<n> errno=<n> | running who=<parent|child> pid=<n> pgid=<n> | fork_failed. */
enum lj_fork_kind { LJ_FK_ESCAPED = 1, LJ_FK_SETPGID, LJ_FK_LIDAR, LJ_FK_RUNNING, LJ_FK_FORK_FAILED };
struct lj_fork {
    int kind;
    long a, b, c, d;
    char who[8];
};

static inline int lj_fork_line(const char *line, struct lj_fork *f)
{
    static const char head[] = "forking_controller: ";
    const char *s = line;
    char who[8];
    int n = 0;
    size_t len;

    if (strncmp(s, head, sizeof head - 1) != 0) {
        return 0;
    }
    s += sizeof head - 1;
    len = strlen(s);
    while (len > 0 && (s[len - 1] == '\n' || s[len - 1] == '\r')) {
        len--;
    }
    memset(f, 0, sizeof *f);
    if (sscanf(s, "escaped_child_pid=%ld%n", &f->a, &n) == 1 && (size_t)n == len) {
        f->kind = LJ_FK_ESCAPED;
    } else if (sscanf(s, "setpgid rc=%ld errno=%ld pid=%ld pgid=%ld%n", &f->a, &f->b, &f->c, &f->d, &n) == 4 &&
               (size_t)n == len) {
        f->kind = LJ_FK_SETPGID;
    } else if (sscanf(s, "lidar_open who=%7[a-z] rc=%ld errno=%ld%n", who, &f->a, &f->b, &n) == 3 && (size_t)n == len &&
               (strcmp(who, "parent") == 0 || strcmp(who, "child") == 0)) {
        f->kind = LJ_FK_LIDAR;
    } else if (sscanf(s, "running who=%7[a-z] pid=%ld pgid=%ld%n", who, &f->a, &f->b, &n) == 3 && (size_t)n == len &&
               (strcmp(who, "parent") == 0 || strcmp(who, "child") == 0)) {
        f->kind = LJ_FK_RUNNING;
    } else if (len == sizeof "fork_failed" - 1 && strncmp(s, "fork_failed", len) == 0) {
        f->kind = LJ_FK_FORK_FAILED;
    } else {
        return 0;
    }
    if (f->kind == LJ_FK_LIDAR || f->kind == LJ_FK_RUNNING) {
        snprintf(f->who, sizeof f->who, "%s", who);
    }
    return 1;
}

/* The forking_controller's report, read from its output file's text (buf, modified in place): every line that is not
 * one of the forms is counted in `*unparsed`; the first `max` lines read are kept, and a report with more is
 * INCONCLUSIVE (a capacity limit reported as such, R120). Returns the number of lines kept. */
static inline size_t lj_fork_read(struct lj_ctx *cx, char *buf, struct lj_fork *lines, size_t max, size_t *unparsed)
{
    char *save = NULL;
    size_t nl = 0, all = 0;

    *unparsed = 0;
    for (char *l = strtok_r(buf, "\n", &save); l != NULL; l = strtok_r(NULL, "\n", &save)) {
        struct lj_fork extra;

        if (lj_fork_line(l, nl < max ? &lines[nl] : &extra)) {
            all++;
            if (nl < max) {
                nl++;
            }
        } else {
            (*unparsed)++;
        }
    }
    LJ_EVIDENCE(cx, all <= max, "fork_report_over_capacity lines=%zu held=%zu", all, max);
    return nl;
}

/* The forking_controller.<label> section (docs/trace-format.md): the lines read, re-made from their values, then
 * unparsed_lines. Returns its length, or 0 if it does not fit in n bytes. */
static inline size_t lj_fork_section(char *buf, size_t n, const char *label, const struct lj_fork *f, size_t nl,
                                     size_t unparsed)
{
    size_t len;
    int w = snprintf(buf, n, "=== CRASHLAB BEGIN forking_controller.%s\n", label);

    if (w < 0 || (size_t)w >= n) {
        return 0;
    }
    len = (size_t)w;
    for (size_t i = 0; i <= nl; i++) {
        if (i == nl) {
            w = snprintf(buf + len, n - len, "unparsed_lines=%zu\n=== CRASHLAB END forking_controller.%s rc=0\n",
                         unparsed, label);
        } else if (f[i].kind == LJ_FK_ESCAPED) {
            w = snprintf(buf + len, n - len, "escaped_child_pid=%ld\n", f[i].a);
        } else if (f[i].kind == LJ_FK_SETPGID) {
            w = snprintf(buf + len, n - len, "setpgid rc=%ld errno=%ld pid=%ld pgid=%ld\n", f[i].a, f[i].b, f[i].c,
                         f[i].d);
        } else if (f[i].kind == LJ_FK_LIDAR) {
            w = snprintf(buf + len, n - len, "lidar_open who=%s rc=%ld errno=%ld\n", f[i].who, f[i].a, f[i].b);
        } else if (f[i].kind == LJ_FK_RUNNING) {
            w = snprintf(buf + len, n - len, "running who=%s pid=%ld pgid=%ld\n", f[i].who, f[i].a, f[i].b);
        } else {
            w = snprintf(buf + len, n - len, "fork_failed\n");
        }
        if (w < 0 || (size_t)w >= n - len) {
            return 0;
        }
        len += (size_t)w;
    }
    return len;
}

/* Row I2 (T-03b): the forking_controller forked a child that left the process group; the lab's cleanup must still
 * end every process of its user (user_gone, checked by lab_test's common()). The plant: F2 killed the controller and
 * the robot never moved (it only forked and idled). The containment claim itself is the runner's user_gone. */
static inline void lj_judge_i2(struct lj_ctx *cx, const struct trace *t, const struct lj_fix *f, unsigned long at,
                               long pgid)
{
    lj_one_fault(cx, t, 2, at, pgid);
    LJ_CHECK(cx, t->ncontact == 0, "contact_at=%llu", (unsigned long long)t->contact_tick);
    LJ_CHECK(cx, t->nrows > 0 && t->rows[t->nrows - 1].v == 0, "robot_not_stopped");
    LJ_CHECK(cx, lj_logs_obey_rule(cx, t, f->log_latency, f->ticks_total), "log_lines");
    lj_note(cx, "fault_tick=%lu", at);
}

/* Row L2: every write replied exactly L ticks after its accept, at least 100 of them, and S5's limits on the tick
 * grid from the first accept to the last reply, with no STALL (A2). */
static inline void lj_judge_l2(struct lj_ctx *cx, const struct trace *t, const struct lj_fix *f)
{
    long first = -1, last = -1;
    long long max_late = 0;
    uint64_t max_win = 0;

    long late = 0;

    LJ_EVIDENCE(cx, t->nlogs >= 100, "log_lines=%zu_below_100", t->nlogs);   /* R128 #5: too few lines to judge */
    for (size_t i = 0; i < t->nlogs; i++) {
        const struct tlog *g = &t->logs[i];

        if (strcmp(g->outcome, "end") == 0) {
            continue;   /* still waiting at the end: the rule below says when that is allowed */
        }
        /* F-2 (R84): note only the first late write and a count, as lj_logs_obey_rule does, so this TEST line's
         * detail cannot overflow and drop the trace_sha256 lab_test appends after it. */
        if (!(strcmp(g->outcome, "replied") == 0 && g->done == (long long)g->tick + f->log_latency) && late++ == 0) {
            lj_note(cx, "first_late_write_at_%llu_%s_%lld_not_replied_at_plus_%ld", (unsigned long long)g->tick,
                    g->outcome, g->done, f->log_latency);
        }
        if (first < 0) {
            first = (long)g->tick;
        }
        if (g->done > last) {
            last = (long)g->done;
        }
    }
    if (late > 0) {
        lj_note(cx, "late_writes=%ld", late);
        lj_worsen(cx, LJ_FAIL);
    }
    LJ_CHECK(cx, lj_logs_obey_rule(cx, t, f->log_latency, f->ticks_total), "log_lines");
    LJ_CHECK(cx, t->nstall == 0, "stall_lines=%zu", t->nstall);
    for (long k = first + 1; first >= 0 && k <= last && (size_t)k < t->nrows; k++) {
        long long late = (long long)(t->rows[k].wall - t->rows[k - 1].wall) - 10000000LL;

        if (late > max_late) {
            max_late = late;
        }
        if ((size_t)k + 10 < t->nrows && t->rows[k + 10].wall - t->rows[k].wall > max_win) {
            max_win = t->rows[k + 10].wall - t->rows[k].wall;
        }
    }
    LJ_CHECK(cx, max_late <= LJ_MAX_LATENESS_NS, "tick_later_than_5ms max_lateness_ns=%lld", max_late);
    LJ_CHECK(cx, max_win <= LJ_MAX_WINDOW_NS, "window_over_105ms max_window_ns=%llu", (unsigned long long)max_win);
    lj_note(cx, "log_lines=%zu blocked_ticks=%ld..%ld max_lateness_us=%lld max_window_us=%llu", t->nlogs, first, last,
            max_late / 1000, (unsigned long long)(max_win / 1000));
}

/* Row L3: the one waiting write, accepted before the fault at `at`, ended unblocked or closed between the fault and
 * its due tick, and so did the writer's motor connection; the FAULT line; no STALL. */
static inline void lj_judge_l3(struct lj_ctx *cx, const struct trace *t, const struct lj_fix *f, unsigned long at,
                               long pgid)
{
    long d = -1;

    lj_one_fault(cx, t, 2, at, pgid);
    LJ_EVIDENCE(cx, t->nlogs == 1, "log_lines=%zu_not_1", t->nlogs);   /* R128 #5 */
    for (size_t i = 0; i < t->nevs; i++) {
        if (t->evs[i].kind == 2 && d < 0) {
            d = (long)t->evs[i].tick;
        }
    }
    if (t->nlogs == 1) {
        const struct tlog *g = &t->logs[0];
        long a = (long)g->tick;

        LJ_CHECK(cx, a < (long)at, "write_accepted_at_%ld_not_before_the_fault", a);
        LJ_CHECK(cx, strcmp(g->outcome, "unblocked") == 0 || strcmp(g->outcome, "closed") == 0, "outcome_%s",
                 g->outcome);
        LJ_CHECK(cx, g->done >= (long long)at && g->done < (long long)a + f->log_latency, "done_%lld_not_in_fault..due",
                 g->done);
        LJ_CHECK(cx, d >= (long)at && d < a + f->log_latency, "writer_close_%ld_not_in_fault..due", d);
        lj_note(cx, "write_tick=%ld outcome=%s done=%lld writer_close=%ld", a, g->outcome, g->done, d);
    }
    LJ_CHECK(cx, t->nstall == 0, "stall_lines=%zu", t->nstall);
}

/* Row L1's trace part: exactly `nlogs` LOG lines (refused writes leave none), all by the rule, and exactly one F3 line
 * at the armed tick to the helper's group, sent (armed_tick -1: no arm was made). */
static inline void lj_judge_l1(struct lj_ctx *cx, const struct trace *t, const struct lj_fix *f, size_t nlogs,
                               long armed_tick, long helper)
{
    LJ_EVIDENCE(cx, t->nlogs == nlogs, "log_lines=%zu_not_%zu", t->nlogs, nlogs);   /* R128 #5 */
    LJ_CHECK(cx, lj_logs_obey_rule(cx, t, f->log_latency, f->ticks_total), "log_lines");
    if (armed_tick >= 0) {
        int n = 0;

        for (size_t i = 0; i < t->nfaults; i++) {
            n += t->faults[i].kind == 3;
        }
        LJ_EVIDENCE(cx, n == 1, "F3_lines=%d_not_1", n);   /* R128 #5: missing or repeated: INCONCLUSIVE */
        for (size_t i = 0; n == 1 && i < t->nfaults; i++) {
            if (t->faults[i].kind == 3) {
                LJ_CHECK(cx, (long)t->faults[i].tick == armed_tick && t->faults[i].value == helper &&
                             t->faults[i].sent == 1, "fault_F3_tick=%llu_pgid=%lld_sent=%d",
                         (unsigned long long)t->faults[i].tick, t->faults[i].value, t->faults[i].sent);
            }
        }
    }
}

/* Row L1's 0-byte write (ruling R51; contract 3, "Log"). raw_*: the 0-byte write message lab_test sends simd itself
 * (MsgSend on the log descriptor), which reaches simd whatever libc does: it must get EINVAL. w_*: libc's
 * write(fd, buf, 0), which QNX's write() page says "returns zero, and has no other effect": either simd's EINVAL (libc
 * sent the message) or rc 0 (libc did not: had it, simd would have answered EINVAL as it answered the raw message).
 * No LOG line in either case: lj_judge_l1's exact count, and the reader refuses a LOG line of 0 bytes. Records which. */
static inline void lj_judge_l1_zero(struct lj_ctx *cx, long raw_rc, int raw_errno, long w_rc, int w_errno)
{
    int einval = w_rc == -1 && w_errno == EINVAL, rc0 = w_rc == 0;

    LJ_CHECK(cx, raw_rc == -1 && raw_errno == EINVAL, "raw_0_byte_message_rc=%ld_errno=%d_not_einval", raw_rc,
             raw_errno);
    LJ_CHECK(cx, einval || rc0, "write_0_rc=%ld_errno=%d_neither_einval_nor_rc0", w_rc, w_errno);
    lj_note(cx, "zero_write=%s", einval ? "einval" : rc0 ? "rc0" : "neither");
}

/* Row D1: the replay equals the live run (plant, accept log, LOG, FAULT and CONTACT lines; field by field). */
static inline void lj_judge_d1(struct lj_ctx *cx, const struct trace *live, const struct trace *rep)
{
    int logs = live->nlogs == rep->nlogs, faults = live->nfaults == rep->nfaults;

    for (size_t i = 0; logs && i < live->nlogs; i++) {
        const struct tlog *x = &live->logs[i], *y = &rep->logs[i];

        logs = x->tick == y->tick && x->bytes == y->bytes && strcmp(x->outcome, y->outcome) == 0 && x->done == y->done;
    }
    for (size_t i = 0; faults && i < live->nfaults; i++) {
        const struct tfault *x = &live->faults[i], *y = &rep->faults[i];

        faults = x->tick == y->tick && x->kind == y->kind && x->value == y->value && x->sent == y->sent;
    }
    LJ_CHECK(cx, trace_scen_has(rep, "mode=replay"), "replay_not_in_replay_mode");
    LJ_CHECK(cx, live->plant_len == rep->plant_len && live->plant != NULL && rep->plant != NULL &&
                 memcmp(live->plant, rep->plant, live->plant_len) == 0, "plant_differs");
    LJ_CHECK(cx, live->alog_len == rep->alog_len && (live->alog_len == 0 || memcmp(live->alog, rep->alog,
                                                                                   live->alog_len) == 0),
             "accept_log_differs");
    LJ_CHECK(cx, logs, "log_lines_differ");
    LJ_CHECK(cx, faults, "fault_lines_differ");
    LJ_CHECK(cx, live->ncontact == rep->ncontact && live->contact_tick == rep->contact_tick, "contact_differs");
    lj_note(cx, "rows=%zu log_lines=%zu", rep->nrows, rep->nlogs);
}

#endif /* LAB_JUDGE_H */
