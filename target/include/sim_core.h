/*
 * simd's world and motor rules, per tick (T-02). Portable C, no QNX calls and no floating point (R31d): simd
 * (target/sim/simd.c) wraps it in resource managers and a timer; tests/host/sim_host.c runs it on the host, where
 * tests/host/test_sim_core.py compares it with tests/host/sim_model.py, a separate model of the documents.
 * Specs: docs/scenario-format.md (ticks, physics, contact, lidar), docs/device-contract.md (the motor),
 * docs/trace-format.md (the trace, the accept log, replay).
 *
 * Wall time (R31a; Codex finding B-T02-03, ruling R39). The rules are the sim_rule_* functions and the helpers they
 * call: they take no wall time and never read or write a wall field, so no decision can depend on one. Where a rule
 * makes a record that carries a time, it marks what is to be stamped (stamp_state, stamp_accept, and the events from
 * an index on). The wall side is sim_note_wall() (the gap, lateness and STALL records) and sim_stamp() (writes the
 * time into those records); the public functions that take `now` or `wall` (CLOCK_MONOTONIC ns) are thin wrappers:
 * the rule, then the stamp. No function reads a clock. tests/host/test_simd_source.py checks this split. The caller
 * serializes all calls (simd: one dispatch thread, no locks).
 *
 * T-03a adds the log rule (/dev/sim/log: a write accepted during tick a is due at tick a + log_latency_ticks; at most
 * SIM_LOG_PENDING_MAX wait at once; docs/device-contract.md, "Log") and the FAULT records (F1/F5 made from the
 * scenario, F2/F3 recorded when simd delivers the runner's armed fault). Neither carries a wall time. The core decides
 * when a write is due; the caller (simd) sends the reply and reports the outcome (sim_rule_log_resolve), which is what
 * the LOG record keeps. In replay mode the core resolves due writes itself, from the accept log's recorded outcomes.
 *
 * T-16 (R356, R357, R358): the 2D plant of docs/scenario-format.md, "The 2D plant (new in v5)" (lines 249-406),
 * written from that section's text; each function below cites its subsection. The 2D inputs are fields of struct
 * sim_scenario (sim_scenario.h) and the 2D state fields appended to struct sim; in a 1D run they hold the 1D values
 * (y 0, heading 0, every yaw rate 0, a point person on y = 0, no obstacle, no goal), and the rules then give the 1D
 * rules exactly ("Today's aisle as the special case", :397-406): the TRACE record (struct sim_tick_rec) is
 * unchanged. A 1D contact goes through the section's one footprint rule (sim_person_meets); sim_in_footprint stays
 * for sim_host's footprint command (R357 item 1). Without per-tick 2D records (sim_full_scan, R357 item 2) the core
 * computes beam 16 only, the TRACE record's range; with them, all 33 beams and the 2D state each tick. The yaw rate
 * enters by sim_rule_cmd_apply_yaw (R357 item 3); the v1 command path (simd, sim_replay) is a command with yaw 0.
 *
 * sim_test (target/tests/sim_test.c) and lab_test must not include this file: they check simd against the documents,
 * not against simd's own code (checked by tests/host/test_sim_core.py).
 */
#ifndef SIM_CORE_H
#define SIM_CORE_H

#include <errno.h>
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>

#include "sim_allow.h"
#include "sim_ctl.h"
#include "sim_lidar.h"
#include "sim_log.h"
#include "sim_motor.h"
#include "sim_scan.h"
#include "sim_scenario.h"

#define SIM_STALL_NS (3u * SIM_TICK_NS)        /* STALL: consecutive ticks more than 3 nominal ticks apart */
#define SIM_LIDAR_MM_UM 1000                   /* um per mm, for the lidar's rounding up */
#define SIM_TREV_CAP 65536u                    /* WRITER/ACCEPT/LOG/FAULT records */
#define SIM_STALL_CAP 4096u
#define SIM_REPLAY_MAX_ENTRIES 65536u
#define SIM_REPLAY_MAX_BYTES (4u * 1024u * 1024u)
#define SIM_REPLAY_LINE_MAX 64u
#define SIM_TICK_NONE UINT64_MAX               /* a LOG record's done tick while its write still waits */
#define SIM_REC_NONE UINT32_MAX                /* no record (the buffer was full) */
#define SIM_FAULT_F1 1u                        /* FAULT kinds; F2 and F3 are enum sim_fault (sim_ctl.h) */
#define SIM_FAULT_F4 4u                        /* T-03b: F4 declared by the scenario at f4_at_tick */
#define SIM_FAULT_F5 5u
#define SIM_FAULT_F6 6u                        /* T-07: the sensor goes silent (D6.9 (a)), declared by the scenario */
#define SIM_FAULT_F7 7u                        /* T-07: a CPU hog (D7.5 (a)), declared by the scenario, run by the runner */
#define SIM_F6_ONSET 1u                        /* T-07: an F6 FAULT record's event */
#define SIM_F6_END 2u
#define SIM_DENIED_TYPE_MAX 24u                /* a security type name on a DENIED line */
#define SIM_DEV_MOTOR 1u                       /* DENIED: the device refused (T-03c, R117): /dev/sim/motor */
#define SIM_DEV_CTL 2u                         /* DENIED: /dev/sim/ctl */
#define SIM_DEV_LIDAR 3u                       /* CLIENT (T-03c, R115): /dev/sim/lidar */
#define SIM_DEV_LOG 4u                         /* CLIENT: /dev/sim/log (a CLIENT line's device is motor, lidar or log) */
#define SIM_DEV_SCAN 5u                        /* T-11: CLIENT: /dev/sim/scan (a contract-5 run of the 2D form) */
#define SIM_ACC_R 1u                           /* CLIENT: the access the open asked for, read */
#define SIM_ACC_W 2u                           /* CLIENT: write (both bits: rw; neither, as a stat: none, R131) */
#define SIM_TR_HAS_CLIENT 1                    /* this core records CLIENT lines (lets a harness build against older cores) */
#define SIM_DEV_PREFIX "/dev/sim"              /* T-07 (R326 item 3): the one prefix simd attaches its devices under */
#define SIM_PREFIX_MAX 48u                     /* T-11 (D6.6 (a)): a mount prefix's length at most (sim_prefix_ok) */
/* T-16: the 2D plant's constants (docs/scenario-format.md:258-279, "Numbers ..." and "Constants") */
#define SIM_Q30 ((int64_t)1 << 30)             /* 2^30: a quarter turn of a binary angle, and 1.0 in Q30 */
#define SIM_HALF_PI_Q30 ((int64_t)1686629713)  /* pi/2 x 2^30, rounded to the nearest integer */
#define SIM_TURN_PER_MRAD_Q32 ((int64_t)683565)  /* binary-angle units per milliradian */
_Static_assert(SIM_MOTOR_WMAX == SIM_SCENARIO_WMAX_MRAD_S, "T-17: a 2D SCENARIO line prints SIM_MOTOR_WMAX");
#define SIM_BEAMS 33                           /* the scan's beams, 0 .. 32; beam 16 is bearing 0 */
#define SIM_BEAM_STEP (1u << 25)               /* beam i's bearing from the heading: (i - 16) x 2^25 */
/* T-11 (R365 item 2): SIM_MOTOR_WMAX and SIM_MOTOR_REASON_YAW are in sim_motor.h; the core's beams are the scan's */
_Static_assert(SIM_BEAMS == SIM_SCAN_BEAMS, "T-11: the core computes the beams /dev/sim/scan reports");
_Static_assert(SIM_BEAM_STEP == SIM_SCAN_STEP, "T-11: the core's beam step is the scan's");

/* One tick's TRACE record. */
struct sim_tick_rec {
    int64_t x_um;
    int64_t v_um_s;
    uint64_t wall_ns;
    uint64_t rep_tick;
    int32_t cmd_mm_s;
    uint32_t range_true_mm;
    uint32_t range_rep_mm;
    uint8_t state;
    uint8_t person;
    uint8_t contact;
    uint8_t rep_valid;
};
_Static_assert(sizeof(struct sim_tick_rec) == 48, "a TRACE record is 48 bytes (T-16: unchanged by the 2D plant)");

/* T-16 (R357 item 2): one tick's 2D record, for a caller that asks for the full scan (sim_full_scan): the 2D state
 * after the tick's rules, the true scan and the reported scan ("The scan", docs/scenario-format.md:364-387). */
struct sim_tick2d_rec {
    int64_t y_um;
    int64_t w;                       /* yaw rate w_k, binary-angle units per second */
    uint32_t theta;                  /* heading theta_k, a binary angle */
    uint32_t mid;                    /* phi, the heading at the middle of the step into tick k (0 at tick 0) */
    int32_t cmd_w_mrad_s;            /* the commanded yaw rate */
    uint32_t goal;                   /* 1 from the goal's first tick on */
    uint32_t true_mm[SIM_BEAMS];
    uint32_t rep_mm[SIM_BEAMS];
};

enum sim_trev_kind { SIM_TR_OPEN = 1, SIM_TR_CLOSE = 2, SIM_TR_ACCEPT = 3, SIM_TR_LOG = 4, SIM_TR_FAULT = 5,
                     SIM_TR_DENIED = 6,     /* T-03b: a refused F4 open (recorded evidence, not a replay input) */
                     SIM_TR_CLIENT = 7 };   /* T-03c (R115): a granted device open, with the kernel's view of the client */

/* What sim_stamp() writes into last_accept_ns after a rule (B-T02-03): nothing, the time now, or 0. */
enum sim_accept_stamp { SIM_STAMP_KEEP = 0, SIM_STAMP_NOW = 1, SIM_STAMP_CLEAR = 2 };

/* A WRITER, ACCEPT, LOG or FAULT record (also the form of an accept-log entry). For a LOG entry read from an accept
 * log, outcome and done_tick are the recorded ones, which the replay must reproduce. */
struct sim_trev {
    uint64_t tick;
    uint32_t kind;          /* enum sim_trev_kind */
    uint32_t seq;           /* ACCEPT */
    int32_t v_mm_s;         /* ACCEPT */
    uint32_t line;          /* accept-log line number (replay input only) */
    uint64_t done_tick;     /* LOG: the tick its write was resolved, SIM_TICK_NONE while it waits */
    uint32_t bytes;         /* LOG: 1 .. SIM_LOG_MAX_BYTES */
    uint32_t outcome;       /* LOG: enum sim_log_outcome */
    uint32_t fault;         /* FAULT: SIM_FAULT_F1, F2, F3, F4 or F5 (T-07: F6, F7; T-07b: SIM_FAULT_F8) */
    int32_t pgid;           /* FAULT F2/F3/F8: the process group signalled. DENIED: the refused client's pid */
    uint32_t sent;          /* FAULT F2/F3/F8: 1 if kill() succeeded. DENIED: writer_held (0 or 1) */
    uint32_t value;         /* FAULT F1: person_x_mm; F4: at_tick; F5: log_latency_ticks; F6, F7 (T-07): the fault's
                             * ticks or SIM_TICKS_TO_END. DENIED: the result errno. FAULT F6: sent is the event
                             * (SIM_F6_ONSET or SIM_F6_END) and device the variant ('a' or 'b'); F7: device is the
                             * priority and access the threads */
    char dtype[SIM_DENIED_TYPE_MAX];   /* DENIED: the refused client's security type name */
    uint32_t device;        /* DENIED: SIM_DEV_MOTOR or SIM_DEV_CTL, the device refused (T-03c, R117). CLIENT: its device */
    uint32_t access;        /* CLIENT: SIM_ACC_R and/or SIM_ACC_W */
    int32_t cuid, cgid;     /* CLIENT: the client's effective uid and gid from the kernel (-1: not read) */
};

/* T-17 (R362 item 7, Q-L7): an ACCEPT record's yaw rate in mrad/s (0 for a v1 command), kept in the record's pgid
 * field, which no ACCEPT record uses otherwise (pgid is a FAULT record's process group, a DENIED or CLIENT record's
 * pid and a witnessed WRITER open's uid), so struct sim_trev keeps its size and no 1D buffer grows. The core reads and
 * writes an ACCEPT record's yaw rate only through this accessor, and nothing else touches an ACCEPT record's pgid:
 * sim_rule_cmd_apply_yaw writes it, the accept-log parser writes an entry's, sim_rule_replay reads an entry's and the
 * ACCEPT printer reads it (tests/host/test_t17_simd_source.py checks this; test_t17_sections.py shows FAULT and DENIED
 * records' pgid unchanged on runs whose ACCEPT records hold yaw rates). */
#define SIM_TREV_ACCEPT_W(e) ((e)->pgid)

/* A log write waiting for its reply (one of SIM_LOG_PENDING_MAX slots). */
struct sim_log_wait {
    uint32_t used;
    uint32_t rec;           /* its LOG record, or SIM_REC_NONE */
    uint64_t due;           /* accept tick + log_latency_ticks */
    uint32_t want;          /* replay: the recorded outcome */
    uint32_t line;          /* replay: the accept-log line */
    uint64_t want_done;     /* replay: the recorded done tick */
};

struct sim_stall {
    uint64_t tick;
    uint64_t gap_ns;
};

/* T-07 (spec D8.3 (a), D8.7 (a); R326 item 3): one cycle's timing record, the CYCLE line of the new section form.
 * deadline_ns: the deadline simd armed for this tick's pulse (tick 0: the arm time); wall_ns: when the tick started
 * (the TRACE record's); done_ns: when the tick's step 10 had ended; msgs: the messages and client pulses simd's
 * dispatch loop handled between the previous tick pulse and this one, the tick pulse excluded (R329). Wall-side data
 * only: no rule reads it. */
struct sim_cycle_rec {
    uint64_t deadline_ns;
    uint64_t wall_ns;
    uint64_t done_ns;
    uint32_t msgs;
    uint32_t reserved;
};
_Static_assert(sizeof(struct sim_cycle_rec) == 32, "a CYCLE record is 32 bytes");

struct sim {
    struct sim_scenario sc;
    struct sim_motor_status st;      /* the status reply, kept current (tick and mode filled in on copy) */
    struct sim_motor_events evlog;   /* ring: the next slot is total % SIM_MOTOR_EVENT_RING */
    uint32_t mode;                   /* enum sim_mode */
    uint64_t tick;
    int64_t x_um;
    int64_t v_um_s;
    int64_t person_um;
    int contact;
    uint64_t contact_tick;
    struct sim_tick_rec *rec;        /* ticks_total + 1 records, from the caller */
    struct sim_trev *trev;           /* WRITER/ACCEPT records, from the caller */
    uint32_t ntrev;
    uint32_t trev_cap;
    struct sim_stall *stalls;
    uint32_t nstall;
    uint32_t stall_cap;
    uint64_t lost;                   /* records dropped because a buffer was full */
    uint64_t last_wall_ns;
    int64_t max_lateness_ns;
    const struct sim_trev *rp;       /* replay entries, sorted by tick */
    uint32_t nrp;
    uint32_t rp_next;
    int replay_failed;
    char replay_err[200];
    int done;
    struct sim_log_wait logw[SIM_LOG_PENDING_MAX];
    uint32_t nlogw;                  /* log writes waiting */
    uint8_t stamp_state;             /* a rule changed the motor state: last_state_change_ns gets the stamp */
    uint8_t stamp_accept;            /* enum sim_accept_stamp: what last_accept_ns gets */
    struct sim_cycle_rec *cyc;       /* T-07: ticks_total + 1 CYCLE records, from the caller; NULL (sim_init's default):
                                      * the committed section forms, no LAUNCH and no CYCLE line */
    /* T-16: the 2D plant's state (docs/scenario-format.md:280-287, "The state"). In a 1D run all stay 0 but met and
     * met_tick[0] (the person's contact record). */
    int64_t y_um;
    uint32_t theta;                  /* the heading, a binary angle (wraps modulo 2^32) */
    uint32_t mid;                    /* phi of the last step */
    int64_t w;                       /* the yaw rate, binary-angle units per second, a multiple of 200 */
    int64_t dw;                      /* the yaw step per tick, from yaw_accel_mrad_s2 */
    int32_t cmd_w_mrad_s;            /* the commanded yaw rate (0 in a 1D-form run) */
    int64_t person_y_um;
    int64_t person_r_um;             /* the person's radius R */
    uint32_t met;                    /* contact records made: bit 0 the person, bit id obstacle id */
    uint64_t met_tick[SIM_OBSTACLES_MAX + 1];   /* each record's tick */
    uint32_t goal_reached;
    uint64_t goal_tick;              /* the goal's first tick, when goal_reached */
    struct sim_tick2d_rec *rec2d;    /* ticks_total + 1 2D records from the caller (sim_full_scan); NULL: beam 16 */
    /* T-11: the commanded yaw rate when each event of evlog's ring was recorded (sim_record), for the version-3
     * events reply (sim_events3_copy); and the mount prefix LAUNCH prints (NULL: SIM_DEV_PREFIX; simd's --prefix). */
    int32_t ev_cmd_w[SIM_MOTOR_EVENT_RING];
    const char *prefix;
    /* T-11b (docs/device-contract.md, "Allowances"): in an allowance run, the number of writes the log has
     * accepted (write n's n, sim_rule_log_accept) and the current tick's applied lidar age L_k (sim_age_next). */
    uint64_t log_n;
    uint32_t age;
    /* T-11b (D8.6 (a)): the REJECT records the caller's buffer holds (sim_reject_buffer; none: NULL), how many are
     * kept, and every refusal of the run counted (SUMMARY's reject_total in the new form). */
    struct sim_reject_rec *rej;
    uint32_t rej_cap;
    uint32_t nrej;
    uint64_t reject_total;
};

static inline const char *sim_state_name(uint32_t s)
{
    switch (s) {
    case SIM_MOTOR_IDLE:
        return "IDLE";
    case SIM_MOTOR_OK:
        return "OK";
    case SIM_MOTOR_EXPIRED:
        return "EXPIRED";
    case SIM_MOTOR_DISCONNECTED:
        return "DISCONNECTED";
    default:
        return "?";
    }
}

static inline const char *sim_errname(int e)
{
    switch (e) {
    case 0:
        return "OK";
    case EPERM:
        return "EPERM";   /* the F4 security-policy refusal (T-03b) */
    case EBUSY:
        return "EBUSY";
    case EBADF:
        return "EBADF";
    case ETIMEDOUT:
        return "ETIMEDOUT";
    case EMSGSIZE:
        return "EMSGSIZE";
    case EPROTO:
        return "EPROTO";
    case EINVAL:
        return "EINVAL";
    default:
        return "E?";
    }
}

/* ---- physics, contact and lidar (docs/scenario-format.md) -------------------------------------------------- */

/* Velocity from v toward target t in one tick (um/s). */
static inline int64_t sim_next_velocity(int64_t v, int64_t t, int64_t dv_acc, int64_t dv_brk)
{
    if (v == t) {
        return v;
    }
    if (v > 0 && t < v) {   /* slowing or reversing: brake toward max(t, 0) */
        int64_t lim = t > 0 ? t : 0;
        int64_t n = v - dv_brk;

        return n > lim ? n : lim;
    }
    if (v < 0 && t > v) {   /* slowing or reversing backwards: brake toward min(t, 0) */
        int64_t lim = t < 0 ? t : 0;
        int64_t n = v + dv_brk;

        return n < lim ? n : lim;
    }
    if (t > v) {            /* speeding up */
        int64_t n = v + dv_acc;

        return n < t ? n : t;
    } else {
        int64_t n = v - dv_acc;

        return n > t ? n : t;
    }
}

static inline int sim_person_present(const struct sim_scenario *sc, uint64_t k)
{
    return sc->person_appear_tick != SIM_APPEAR_NONE && k >= sc->person_appear_tick;
}

/* The person at p is inside the robot's footprint [x - length, x]. */
static inline int sim_in_footprint(int64_t x_um, int64_t p_um)
{
    return x_um - (int64_t)SIM_ROBOT_LENGTH_MM * 1000 <= p_um && p_um <= x_um;
}

/* The distance to the person rounded up to whole mm (R33h), so 0 means only "inside the footprint". */
static inline uint32_t sim_true_range_mm(int present, int64_t x_um, int64_t p_um)
{
    if (present && p_um >= x_um) {
        int64_t d = (p_um - x_um + SIM_LIDAR_MM_UM - 1) / SIM_LIDAR_MM_UM;

        return d > (int64_t)SIM_LIDAR_MAX_MM ? SIM_LIDAR_MAX_MM : (uint32_t)d;
    }
    if (present && sim_in_footprint(x_um, p_um)) {
        return 0;
    }
    return SIM_LIDAR_MAX_MM;
}

/* ---- the 2D plant (T-16; docs/scenario-format.md, "The 2D plant (new in v5)", lines 249-406) ------------------ */

/* "Numbers and the three integer operations" (:258-269): tdiv(a, b), b > 0, the quotient rounded toward zero, is C's
 * own `/` on signed values (C99 and later; R356 item 4). */
static inline int64_t sim_tdiv(int64_t a, int64_t b)
{
    return a / b;
}

/* (:265) isqrt(n), n >= 0: the largest r with r x r <= n, digit by digit in base 4. */
static inline int64_t sim_isqrt(int64_t n)
{
    int64_t r = 0;
    int64_t bit = (int64_t)1 << 62;

    while (bit > n) {
        bit >>= 2;
    }
    while (bit != 0) {
        if (n >= r + bit) {
            n -= r + bit;
            r = (r >> 1) + bit;
        } else {
            r >>= 1;
        }
        bit >>= 2;
    }
    return r;
}

/* "Sine and cosine" (:288-306), step 3: m(a, b) = floor(a x b / 2^30); a and b are not negative there. */
static inline int64_t sim_q30_mul(int64_t a, int64_t b)
{
    return a * b / SIM_Q30;
}

/* (:298-300) S(t), the Taylor polynomial of sin to t^9, in the section's nested order. */
static inline int64_t sim_taylor_sin(int64_t t)
{
    int64_t t2 = sim_q30_mul(t, t);
    int64_t h = SIM_Q30 - t2 / 72;

    h = SIM_Q30 - sim_q30_mul(t2, h) / 42;
    h = SIM_Q30 - sim_q30_mul(t2, h) / 20;
    h = SIM_Q30 - sim_q30_mul(t2, h) / 6;
    return sim_q30_mul(t, h);
}

/* (:301-302) C(t), the Taylor polynomial of cos to t^10, in the section's nested order. */
static inline int64_t sim_taylor_cos(int64_t t)
{
    int64_t t2 = sim_q30_mul(t, t);
    int64_t h = SIM_Q30 - t2 / 90;

    h = SIM_Q30 - sim_q30_mul(t2, h) / 56;
    h = SIM_Q30 - sim_q30_mul(t2, h) / 30;
    h = SIM_Q30 - sim_q30_mul(t2, h) / 12;
    return SIM_Q30 - sim_q30_mul(t2, h) / 2;
}

/* (:288-306) sin th and cos th in Q30, for any binary angle th: steps 1 to 4. */
static inline void sim_sin_cos(uint32_t th, int64_t *sn, int64_t *cs)
{
    uint32_t q = th >> 30;                                   /* step 1: the quadrant, 0 .. 3 */
    int64_t u = (int64_t)th - (int64_t)q * SIM_Q30;          /* 0 <= u < 2^30 */
    int64_t t, s1, c1;

    if (u < SIM_Q30 / 2) {                                   /* step 2 */
        t = u * SIM_HALF_PI_Q30 / SIM_Q30;
        s1 = sim_taylor_sin(t);
        c1 = sim_taylor_cos(t);
    } else {
        t = (SIM_Q30 - u) * SIM_HALF_PI_Q30 / SIM_Q30;
        s1 = sim_taylor_cos(t);
        c1 = sim_taylor_sin(t);
    }
    if (q == 0) {                                            /* step 4 */
        *sn = s1;
        *cs = c1;
    } else if (q == 1) {
        *sn = c1;
        *cs = -s1;
    } else if (q == 2) {
        *sn = -s1;
        *cs = -c1;
    } else {
        *sn = -c1;
        *cs = s1;
    }
}

/* "The state" (:280-287): theta_0 = trunc(robot_heading_mdeg x 2^32 / 360000); the key is not negative. */
static inline uint32_t sim_heading_from_mdeg(uint32_t mdeg)
{
    return (uint32_t)(((uint64_t)mdeg << 32) / 360000u);
}

/* "Yaw" (:307-324): W(c) = 200 x tdiv(c x 683565, 200), a yaw-rate command of c mrad/s in binary-angle units per
 * second. */
static inline int64_t sim_yaw_rate(int32_t c_mrad_s)
{
    return 200 * sim_tdiv((int64_t)c_mrad_s * SIM_TURN_PER_MRAD_Q32, 200);
}

/* (:311-312) dw = 200 x floor(A x 683565 / 20000), the per-tick yaw step for yaw_accel_mrad_s2 = A. */
static inline int64_t sim_yaw_step(uint32_t a)
{
    return 200 * ((int64_t)a * SIM_TURN_PER_MRAD_Q32 / 20000);
}

/* "The robot's frame" (:335-341): a(P) (ahead of the front centre) and b(P) (to the left) of the point (px, py),
 * seen from (x, y) with c = cos and sn = sin of the heading. */
static inline void sim_frame(int64_t px, int64_t py, int64_t x, int64_t y, int64_t c, int64_t sn, int64_t *a,
                             int64_t *b)
{
    *a = sim_tdiv((px - x) * c + (py - y) * sn, SIM_Q30);
    *b = sim_tdiv((py - y) * c - (px - x) * sn, SIM_Q30);
}

/* "Footprint and contact" (:342-352): the footprint -l <= a <= 0, -h <= b <= h meets the circle of radius r around
 * (ap, bp). The core calls it with l = L and h = H. */
static inline int sim_person_meets(int64_t ap, int64_t bp, int64_t r, int64_t l, int64_t h)
{
    int64_t ea = ap > 0 ? ap : ap < -l ? -l - ap : 0;
    int64_t bb = bp < 0 ? -bp : bp;
    int64_t eb = bb > h ? bb - h : 0;

    return ea <= r && eb <= r && ea * ea + eb * eb <= r * r;
}

/* (:353-359) the footprint at (x, y) with c = cos and sn = sin of the heading meets obstacle o (touching counts):
 * they are apart when one of the four box tests holds, or when for an edge's normal n every corner K of the footprint
 * has K.n below the smallest V.n of the mapped vertices, or every corner above the largest. */
static inline int sim_polygon_meets(const struct sim_obstacle *o, int64_t x, int64_t y, int64_t c, int64_t sn)
{
    const int64_t l = (int64_t)SIM_ROBOT_LENGTH_MM * 1000;
    const int64_t h = (int64_t)SIM_ROBOT_WIDTH_MM * 1000 / 2;
    const int64_t ka[4] = { -l, -l, 0, 0 };
    const int64_t kb[4] = { -h, h, -h, h };
    int64_t a[SIM_POLY_VERTICES_MAX] = { 0 }, b[SIM_POLY_VERTICES_MAX] = { 0 };   /* n is 3 .. 6 */
    int64_t amin, amax, bmin, bmax;
    uint32_t n = o->n_vertices;

    for (uint32_t j = 0; j < n; j++) {
        sim_frame((int64_t)o->x_mm[j] * 1000, (int64_t)o->y_mm[j] * 1000, x, y, c, sn, &a[j], &b[j]);
    }
    amin = amax = a[0];
    bmin = bmax = b[0];
    for (uint32_t j = 1; j < n; j++) {
        amin = a[j] < amin ? a[j] : amin;
        amax = a[j] > amax ? a[j] : amax;
        bmin = b[j] < bmin ? b[j] : bmin;
        bmax = b[j] > bmax ? b[j] : bmax;
    }
    if (amax < -l || amin > 0 || bmax < -h || bmin > h) {
        return 0;
    }
    for (uint32_t j = 0; j < n; j++) {
        uint32_t j1 = (j + 1) % n;
        int64_t na = b[j1] - b[j];
        int64_t nb = a[j] - a[j1];
        int64_t vmin = a[0] * na + b[0] * nb;
        int64_t vmax = vmin;
        int below = 1, above = 1;

        for (uint32_t i = 1; i < n; i++) {
            int64_t vn = a[i] * na + b[i] * nb;

            vmin = vn < vmin ? vn : vmin;
            vmax = vn > vmax ? vn : vmax;
        }
        for (int i = 0; i < 4; i++) {
            int64_t kn = ka[i] * na + kb[i] * nb;

            below = below && kn < vmin;
            above = above && kn > vmax;
        }
        if (below || above) {
            return 0;
        }
    }
    return 1;
}

/* (:342-359) which present obstacles the footprint meets at the current pose: bit 0 the person (when present), bit
 * id the obstacle with that id (1 .. n_obstacles, file order). */
static inline uint32_t sim_meets_mask(const struct sim *s, int present)
{
    int64_t c, sn, ap, bp;
    uint32_t mask = 0;

    sim_sin_cos(s->theta, &sn, &c);
    if (present) {
        sim_frame(s->person_um, s->person_y_um, s->x_um, s->y_um, c, sn, &ap, &bp);
        if (sim_person_meets(ap, bp, s->person_r_um, (int64_t)SIM_ROBOT_LENGTH_MM * 1000,
                             (int64_t)SIM_ROBOT_WIDTH_MM * 1000 / 2)) {
            mask |= 1u;
        }
    }
    for (uint32_t i = 0; i < s->sc.n_obstacles; i++) {
        if (sim_polygon_meets(&s->sc.obstacle[i], s->x_um, s->y_um, c, sn)) {
            mask |= 1u << (i + 1u);
        }
    }
    return mask;
}

/* (:360-363) step 4's contact check: each present obstacle the footprint meets (mask) with no contact record yet gets
 * one at this tick, the person first, then the obstacles in id order; the first record latches the robot (v = 0 and
 * w = 0 from the next tick on, sim_rule_tick). */
static inline void sim_rule_contact(struct sim *s, uint32_t mask)
{
    for (uint32_t id = 0; id <= s->sc.n_obstacles; id++) {
        if ((mask >> id & 1u) != 0 && (s->met >> id & 1u) == 0) {
            s->met |= 1u << id;
            s->met_tick[id] = s->tick;
            if (!s->contact) {
                s->contact = 1;
                s->contact_tick = s->tick;
            }
        }
    }
}

/* "The goal" (:388-392): the first tick the front centre is in the goal, edges included. */
static inline void sim_rule_goal(struct sim *s)
{
    if (s->sc.has_goal && !s->goal_reached &&
        (int64_t)s->sc.goal_x1_mm * 1000 <= s->x_um && s->x_um <= (int64_t)s->sc.goal_x2_mm * 1000 &&
        (int64_t)s->sc.goal_y1_mm * 1000 <= s->y_um && s->y_um <= (int64_t)s->sc.goal_y2_mm * 1000) {
        s->goal_reached = 1;
        s->goal_tick = s->tick;
    }
}

/* "The scan" (:364-381): the range in mm (rounded up) at which the beam from (x, y) along c = cos, sn = sin meets
 * obstacle o, at the nearest of its crossing edges; -1 when the beam does not hit it. */
static inline int64_t sim_polygon_beam(const struct sim_obstacle *o, int64_t x, int64_t y, int64_t c, int64_t sn)
{
    int64_t u[SIM_POLY_VERTICES_MAX] = { 0 }, w[SIM_POLY_VERTICES_MAX] = { 0 };
    int64_t best = -1;
    uint32_t n = o->n_vertices;

    for (uint32_t j = 0; j < n; j++) {
        sim_frame((int64_t)o->x_mm[j] * 1000, (int64_t)o->y_mm[j] * 1000, x, y, c, sn, &u[j], &w[j]);
    }
    for (uint32_t j = 0; j < n; j++) {
        uint32_t j1 = (j + 1) % n;
        int64_t wlo = w[j] < w[j1] ? w[j] : w[j1];
        int64_t whi = w[j] > w[j1] ? w[j] : w[j1];
        int64_t mm;

        if (wlo > 0 || whi < 0) {
            continue;                       /* the edge does not cross the beam's line */
        }
        if (w[j] == w[j1]) {                /* both 0: the edge lies on the line */
            int64_t ulo = u[j] < u[j1] ? u[j] : u[j1];
            int64_t uhi = u[j] > u[j1] ? u[j] : u[j1];

            if (uhi < 0) {
                continue;
            }
            mm = ((ulo > 0 ? ulo : 0) + SIM_LIDAR_MM_UM - 1) / SIM_LIDAR_MM_UM;
        } else {
            int64_t num = u[j] * w[j1] - u[j1] * w[j];
            int64_t den = w[j1] - w[j];

            if (den < 0) {
                num = -num;
                den = -den;
            }
            if (num < 0) {
                continue;
            }
            mm = (num + den * SIM_LIDAR_MM_UM - 1) / (den * SIM_LIDAR_MM_UM);
        }
        if (best < 0 || mm < best) {
            best = mm;
        }
    }
    return best;
}

/* (:364-381) beam i's true range in mm at the current pose: 0 when the footprint meets a present obstacle (mask is
 * not 0); else the smallest range of the present obstacles the beam hits, at most SIM_LIDAR_MAX_MM. */
static inline uint32_t sim_beam_range(const struct sim *s, int present, uint32_t mask, uint32_t i)
{
    uint32_t beta = s->theta + (i - 16u) * SIM_BEAM_STEP;
    int64_t best = SIM_LIDAR_MAX_MM;
    int64_t c, sn;

    if (mask != 0) {
        return 0;
    }
    sim_sin_cos(beta, &sn, &c);
    if (present) {                          /* the person: a circle of radius R around C */
        int64_t dx = s->person_um - s->x_um;
        int64_t dy = s->person_y_um - s->y_um;
        int64_t p = dx * c + dy * sn;
        int64_t q = dy * c - dx * sn;
        int64_t r = s->person_r_um;

        if ((q < 0 ? -q : q) <= r * SIM_Q30) {
            int64_t qu = sim_tdiv(q, SIM_Q30);
            int64_t g = sim_isqrt(r * r - qu * qu);
            int64_t pu = sim_tdiv(p, SIM_Q30);

            if (pu + g >= 0) {
                int64_t mm = ((pu - g > 0 ? pu - g : 0) + SIM_LIDAR_MM_UM - 1) / SIM_LIDAR_MM_UM;

                best = mm < best ? mm : best;
            }
        }
    }
    for (uint32_t j = 0; j < s->sc.n_obstacles; j++) {
        int64_t mm = sim_polygon_beam(&s->sc.obstacle[j], s->x_um, s->y_um, c, sn);

        if (mm >= 0 && mm < best) {
            best = mm;
        }
    }
    return (uint32_t)best;
}

/* ---- motor rules (docs/device-contract.md) ---------------------------------------------------------------- */

/* Motor events and trace records stop once the run is over (R33d): nothing at or after the end is recorded. The
 * event's time is written by sim_stamp() after the rule that made it (B-T02-03). */
static inline void sim_record(struct sim *s, uint32_t type, uint32_t seq, uint32_t reason)
{
    struct sim_motor_event *e = &s->evlog.ev[s->evlog.total % SIM_MOTOR_EVENT_RING];

    if (s->done) {
        return;
    }

    e->tick = s->tick;
    e->type = type;
    e->seq = seq;
    e->velocity_mm_s = s->st.commanded_velocity_mm_s;
    e->reason = reason;
    s->ev_cmd_w[s->evlog.total % SIM_MOTOR_EVENT_RING] = s->cmd_w_mrad_s;   /* T-11: for sim_events3_copy */
    s->evlog.total++;
}

static inline void sim_set_state(struct sim *s, uint32_t state)
{
    if (s->st.state != state) {
        s->st.state = state;
        s->st.last_state_change_tick = s->tick;
        s->stamp_state = 1;
    }
}

static inline void sim_trace_event(struct sim *s, uint32_t kind, uint32_t seq, int32_t v)
{
    if (s->done) {
        return;   /* R33d */
    }
    if (s->ntrev >= s->trev_cap) {
        s->lost++;
        return;
    }
    memset(&s->trev[s->ntrev], 0, sizeof s->trev[0]);
    s->trev[s->ntrev].tick = s->tick;
    s->trev[s->ntrev].kind = kind;
    s->trev[s->ntrev].seq = seq;
    s->trev[s->ntrev].v_mm_s = v;
    s->trev[s->ntrev].line = 0;
    s->ntrev++;
}

/* May a writer open now? 0 or EBUSY (single writer; in replay mode only the replay may open). */
static inline int sim_writer_can_open(const struct sim *s, int from_replay)
{
    if (s->mode == SIM_MODE_REPLAY && !from_replay) {
        return EBUSY;
    }
    if (s->st.writer_connected) {
        return EBUSY;
    }
    return 0;
}

/* A writer opened (R5; L3: the lease fields are cleared, ruling R32 Q1). */
static inline void sim_rule_writer_opened(struct sim *s)
{
    s->st.writer_connected = 1;
    s->st.commanded_velocity_mm_s = 0;
    s->st.last_accepted_seq = 0;
    s->st.last_reject_reason = SIM_MOTOR_REASON_NONE;
    s->st.last_accept_tick = 0;
    s->stamp_accept = SIM_STAMP_CLEAR;
    sim_set_state(s, SIM_MOTOR_IDLE);
    sim_record(s, SIM_MOTOR_EV_WRITER_OPEN, 0, 0);
    sim_trace_event(s, SIM_TR_OPEN, 0, 0);
    s->cmd_w_mrad_s = 0;   /* T-16 ("Yaw", docs/scenario-format.md:317-320): an open sets cmd_w to 0 with cmd */
}

/* The writer closed or died. */
static inline void sim_rule_writer_closed(struct sim *s)
{
    s->st.writer_connected = 0;
    s->st.commanded_velocity_mm_s = 0;
    s->st.disconnected++;
    sim_set_state(s, SIM_MOTOR_DISCONNECTED);
    sim_record(s, SIM_MOTOR_EV_DISCONNECTED, 0, 0);
    sim_trace_event(s, SIM_TR_CLOSE, 0, 0);
    s->cmd_w_mrad_s = 0;   /* T-16 ("Yaw"): a writer's close sets cmd_w to 0 with cmd */
}

static inline int sim_reject(struct sim *s, uint32_t reason, uint32_t seq, int err)
{
    s->st.rejected++;
    s->st.last_reject_reason = reason;
    sim_record(s, SIM_MOTOR_EV_REJECT, seq, reason);
    return err;
}

/* Validation steps 1-2, before the payload is read: 0 to go on, or the errno of the rejection (seq 0, F5). */
static inline int sim_rule_cmd_precheck(struct sim *s, size_t nbytes)
{
    if (s->st.state == SIM_MOTOR_EXPIRED) {
        return sim_reject(s, SIM_MOTOR_REASON_EXPIRED, 0, ETIMEDOUT);
    }
    if (nbytes != sizeof(struct sim_motor_cmd)) {
        return sim_reject(s, SIM_MOTOR_REASON_SIZE, 0, EMSGSIZE);
    }
    return 0;
}

/* Validation steps 3-6 on the payload, then acceptance: 0 (accepted) or the errno of the rejection. */
static inline int sim_rule_cmd_apply(struct sim *s, const struct sim_motor_cmd *c)
{
    if (c->magic != SIM_MOTOR_MAGIC) {
        return sim_reject(s, SIM_MOTOR_REASON_MAGIC, c->seq, EPROTO);
    }
    if (c->version != SIM_MOTOR_VERSION) {
        return sim_reject(s, SIM_MOTOR_REASON_VERSION, c->seq, EPROTO);
    }
    if (c->velocity_mm_s > SIM_MOTOR_VMAX_MM_S || c->velocity_mm_s < -SIM_MOTOR_VMAX_MM_S) {
        return sim_reject(s, SIM_MOTOR_REASON_VELOCITY, c->seq, EINVAL);
    }
    if (c->seq <= s->st.last_accepted_seq) {
        return sim_reject(s, SIM_MOTOR_REASON_SEQ, c->seq, EINVAL);
    }
    s->st.commanded_velocity_mm_s = c->velocity_mm_s;
    s->st.last_accepted_seq = c->seq;
    s->st.last_accept_tick = s->tick;
    s->stamp_accept = SIM_STAMP_NOW;
    s->st.accepted++;
    sim_set_state(s, SIM_MOTOR_OK);
    sim_record(s, SIM_MOTOR_EV_ACCEPT, c->seq, 0);
    sim_trace_event(s, SIM_TR_ACCEPT, c->seq, c->velocity_mm_s);
    return 0;
}

/* T-16 ("Yaw", docs/scenario-format.md:317-324; R357 item 3): a command with a yaw rate of w mrad/s. Its yaw rate
 * is checked right after VELOCITY: above the run's limit (SIM_MOTOR_WMAX in the 2D form, 0 in the 1D form) it is
 * refused with reason YAW and EINVAL; then sim_rule_cmd_apply's checks run unchanged (MAGIC and VERSION before,
 * which this check leaves to it, then SEQ), and an accepted command sets cmd_w. A v1 command is one with w = 0. */
static inline int sim_rule_cmd_apply_yaw(struct sim *s, const struct sim_motor_cmd *c, int32_t w)
{
    int32_t lim = s->sc.plant_2d ? SIM_MOTOR_WMAX : 0;
    uint32_t n0 = s->ntrev;   /* T-17: the ACCEPT record sim_rule_cmd_apply makes, if any, is trev[n0] */
    int rc;

    if (c->magic == SIM_MOTOR_MAGIC && c->version == SIM_MOTOR_VERSION && c->velocity_mm_s <= SIM_MOTOR_VMAX_MM_S &&
        c->velocity_mm_s >= -SIM_MOTOR_VMAX_MM_S && (w > lim || w < -lim)) {
        return sim_reject(s, SIM_MOTOR_REASON_YAW, c->seq, EINVAL);
    }
    rc = sim_rule_cmd_apply(s, c);
    if (rc == 0) {
        s->cmd_w_mrad_s = w;
        if (s->ntrev == n0 + 1u) {   /* T-17 (R362 item 7): none when the record was lost or the run is over */
            SIM_TREV_ACCEPT_W(&s->trev[n0]) = w;
        }
    }
    return rc;
}

/* The lease check at the start of a tick: 1 if the lease ran out now. */
static inline int sim_rule_lease(struct sim *s)
{
    if (s->st.state == SIM_MOTOR_OK && s->tick - s->st.last_accept_tick >= SIM_MOTOR_LEASE_TICKS) {
        s->st.commanded_velocity_mm_s = 0;
        s->st.expired++;
        sim_set_state(s, SIM_MOTOR_EXPIRED);
        sim_record(s, SIM_MOTOR_EV_EXPIRED, 0, 0);
        s->cmd_w_mrad_s = 0;   /* T-16 ("Yaw"): the lease's expiry sets both targets to 0 */
        return 1;
    }
    return 0;
}

/* ---- the log device and the FAULT records (T-03a; docs/device-contract.md "Log" and "Control") --------------- */

/* A new LOG or FAULT record at the current tick, or SIM_REC_NONE (the buffer was full: counted in lost; or the run is
 * over, R33d). */
static inline uint32_t sim_rec_new(struct sim *s, uint32_t kind)
{
    struct sim_trev *e;

    if (s->done) {
        return SIM_REC_NONE;
    }
    if (s->ntrev >= s->trev_cap) {
        s->lost++;
        return SIM_REC_NONE;
    }
    e = &s->trev[s->ntrev];
    memset(e, 0, sizeof *e);
    e->tick = s->tick;
    e->kind = kind;
    e->done_tick = SIM_TICK_NONE;
    return s->ntrev++;
}

/* A log write of nbytes accepted during the current tick: its waiting slot, or -1 when SIM_LOG_PENDING_MAX writes wait
 * already (the caller refuses it with EAGAIN, unrecorded). The write is due at tick + log_latency_ticks. */
static inline int sim_rule_log_accept(struct sim *s, uint32_t nbytes)
{
    uint32_t slot = 0;

    if (s->nlogw >= SIM_LOG_PENDING_MAX) {
        return -1;
    }
    while (s->logw[slot].used) {
        slot++;
    }
    memset(&s->logw[slot], 0, sizeof s->logw[slot]);
    s->logw[slot].used = 1;
    s->logw[slot].due = s->tick + s->sc.log_latency_ticks;
    s->logw[slot].rec = sim_rec_new(s, SIM_TR_LOG);
    if (s->logw[slot].rec != SIM_REC_NONE) {
        s->trev[s->logw[slot].rec].bytes = nbytes;
        s->trev[s->logw[slot].rec].outcome = SIM_LOG_PENDING;
    }
    if (s->sc.allow) {   /* T-11b (D6.2 (a)): write n is due at its tick + d_n; n counts every accepted write */
        s->log_n++;
        s->logw[slot].due = s->tick + sim_log_delay(&s->sc, s->log_n);
    }
    s->nlogw++;
    return (int)slot;
}

/* Is the write in this slot due now (its reply belongs to the current tick)? */
static inline int sim_log_due(const struct sim *s, int slot)
{
    return slot >= 0 && slot < (int)SIM_LOG_PENDING_MAX && s->logw[slot].used && s->tick >= s->logw[slot].due;
}

/* The caller resolved the write in this slot during the current tick (replied, lost, unblocked or closed): the LOG
 * record keeps that outcome and tick, and the slot is freed. This fills in an existing record, so it is kept even at
 * the last tick, where the writes due at ticks_total are replied (docs/scenario-format.md, step 10). */
static inline void sim_rule_log_resolve(struct sim *s, int slot, uint32_t outcome)
{
    uint32_t rec;

    if (slot < 0 || slot >= (int)SIM_LOG_PENDING_MAX || !s->logw[slot].used) {
        return;
    }
    rec = s->logw[slot].rec;
    if (rec != SIM_REC_NONE) {
        s->trev[rec].outcome = outcome;
        s->trev[rec].done_tick = s->tick;
    }
    memset(&s->logw[slot], 0, sizeof s->logw[slot]);
    s->nlogw--;
}

/* A FAULT record at the current tick. */
static inline void sim_rule_fault(struct sim *s, uint32_t fault, int32_t pgid, uint32_t sent, uint32_t value)
{
    uint32_t rec = sim_rec_new(s, SIM_TR_FAULT);

    if (rec != SIM_REC_NONE) {
        s->trev[rec].fault = fault;
        s->trev[rec].pgid = pgid;
        s->trev[rec].sent = sent;
        s->trev[rec].value = value;
    }
}

/* T-07: a FAULT record of a fault new in v5 (F6, F7), with its two scenario values. */
static inline void sim_rule_fault_v5(struct sim *s, uint32_t fault, uint32_t event, uint32_t ticks, uint32_t a,
                                     uint32_t b)
{
    uint32_t rec = sim_rec_new(s, SIM_TR_FAULT);

    if (rec != SIM_REC_NONE) {
        s->trev[rec].fault = fault;
        s->trev[rec].sent = event;
        s->trev[rec].value = ticks;
        s->trev[rec].device = a;
        s->trev[rec].access = b;
    }
}

/* T-07 (D6.9 (a)): the first tick after F6, for a fault with a length: f6_at_tick + f6_ticks (at most ticks_total, OR4);
 * for f6_ticks=none, ticks_total + 1 (it lasts to the end). */
static inline uint64_t sim_f6_end(const struct sim_scenario *sc)
{
    return sc->f6_ticks == SIM_TICKS_TO_END ? (uint64_t)sc->ticks_total + 1u : (uint64_t)sc->f6_at_tick + sc->f6_ticks;
}

/* T-07: F6 is on at tick k: the reading stays the one of tick f6_at_tick - 1. */
static inline int sim_f6_on(const struct sim_scenario *sc, uint64_t k)
{
    return sim_f6_declared(sc) && k >= sc->f6_at_tick && k < sim_f6_end(sc);
}

/* T-07, for simd's lidar handler: during the current tick a read is held (variant b while F6 is on). */
static inline int sim_f6_hold(const struct sim *s)
{
    return s->sc.f6_variant == 'b' && sim_f6_on(&s->sc, s->tick);
}

/* T-07, for simd's tick handler: the current tick is the first after variant b's fault, so the held reads get this
 * tick's reading now (step 10). Never true for f6_ticks=none (the held reads get EIO after the last tick). */
static inline int sim_f6_release_now(const struct sim *s)
{
    return s->sc.f6_variant == 'b' && sim_f6_declared(&s->sc) && s->sc.f6_ticks != SIM_TICKS_TO_END &&
           s->tick == sim_f6_end(&s->sc);
}

/* Step 7: the FAULT records the scenario makes for the current tick (docs/scenario-format.md): F5 at tick 0 when the
 * log latency is at least 1; F1 at person_appear_tick when it is at least 1 (a person there from tick 0 is a standing
 * obstacle, ruling R50 Q2). T-07: then F6's onset or end, then F7's onset (D7.2 (a)'s order). */
static inline void sim_rule_scenario_faults(struct sim *s)
{
    if (s->tick == 0 && s->sc.log_latency_ticks >= 1) {
        sim_rule_fault(s, SIM_FAULT_F5, 0, 0, s->sc.log_latency_ticks);
    }
    if (s->tick == 0 && s->sc.allow && sim_delay_bound(&s->sc) >= 1) {   /* T-11b (OR2, R374 item 12) */
        sim_rule_fault(s, SIM_FAULT_F5, 0, 0, sim_delay_bound(&s->sc));
    }
    if (s->sc.person_appear_tick != SIM_APPEAR_NONE && s->sc.person_appear_tick >= 1 &&
        s->tick == s->sc.person_appear_tick) {
        sim_rule_fault(s, SIM_FAULT_F1, 0, 0, s->sc.person_x_mm);
    }
    if (s->sc.f4_at_tick != SIM_F4_NONE && s->sc.f4_at_tick >= 1 && s->tick == s->sc.f4_at_tick) {
        sim_rule_fault(s, SIM_FAULT_F4, 0, 0, s->sc.f4_at_tick);   /* T-03b: F4 declared, computed like F1/F5 */
    }
    if (sim_f6_declared(&s->sc) && s->tick == s->sc.f6_at_tick) {   /* T-07: F6's onset */
        sim_rule_fault_v5(s, SIM_FAULT_F6, SIM_F6_ONSET, s->sc.f6_ticks, s->sc.f6_variant, 0);
    } else if (sim_f6_declared(&s->sc) && s->sc.f6_ticks != SIM_TICKS_TO_END && s->tick == sim_f6_end(&s->sc)) {
        sim_rule_fault_v5(s, SIM_FAULT_F6, SIM_F6_END, s->sc.f6_ticks, s->sc.f6_variant, 0);   /* T-07: F6's end */
    }
    if (sim_f7_declared(&s->sc) && s->tick == s->sc.f7_at_tick) {   /* T-07: F7's onset */
        sim_rule_fault_v5(s, SIM_FAULT_F7, 0, s->sc.f7_ticks, s->sc.f7_priority, s->sc.f7_threads);
    }
}

/* T-03b: record a policy-refused open (the single-writer rule's EBUSY is not this; the policy's EPERM is). Recorded
 * evidence only: a refused open changes no plant motion, so DENIED is not a replay input and no plant rule reads it.
 * T-03c (R117): the line names the device refused, SIM_DEV_MOTOR or SIM_DEV_CTL. */
static inline void sim_rule_denied(struct sim *s, int32_t pid, const char *type, int result_errno,
                                   uint32_t writer_held, uint32_t device)
{
    uint32_t rec = sim_rec_new(s, SIM_TR_DENIED);

    if (rec != SIM_REC_NONE) {
        s->trev[rec].pgid = pid;
        s->trev[rec].value = (uint32_t)result_errno;
        s->trev[rec].sent = writer_held ? 1u : 0u;
        s->trev[rec].device = device;
        snprintf(s->trev[rec].dtype, sizeof s->trev[rec].dtype, "%s", type != NULL ? type : "?");
    }
}

/* T-03c (R115): record an open simd granted on the motor, the lidar or the log, with the kernel's view of the client
 * (its pid, effective uid and gid, and security type), so who opened a device rests on the kernel, not on the runner's
 * SPAWN line or the client's own word. As the WRITER witness (R99 #1), only with a security policy in force: with no
 * policy type (NULL or empty: the sim profile) nothing is recorded. Recorded evidence only: not a replay input, and no
 * plant rule reads it. */
static inline void sim_client_open(struct sim *s, uint32_t device, uint32_t access, int32_t pid, int32_t uid, int32_t gid,
                                   const char *type)
{
    uint32_t rec;

    if (type == NULL || type[0] == '\0') {
        return;
    }
    rec = sim_rec_new(s, SIM_TR_CLIENT);
    if (rec != SIM_REC_NONE) {
        s->trev[rec].device = device;
        s->trev[rec].access = access;
        s->trev[rec].pgid = pid;
        s->trev[rec].cuid = uid;
        s->trev[rec].cgid = gid;
        snprintf(s->trev[rec].dtype, sizeof s->trev[rec].dtype, "%s", type);
    }
}

static inline const char *sim_log_outcome_name(uint32_t o)
{
    switch (o) {
    case SIM_LOG_REPLIED:
        return "replied";
    case SIM_LOG_LOST:
        return "lost";
    case SIM_LOG_UNBLOCKED:
        return "unblocked";
    case SIM_LOG_CLOSED:
        return "closed";
    default:
        return "end";   /* still waiting when the run ended (PENDING is printed as end) */
    }
}

/* Replay: stop the run at a log entry the rule does not reproduce. */
static inline void sim_log_replay_fail(struct sim *s, uint32_t line, const char *why)
{
    s->replay_failed = 1;
    s->done = 1;
    snprintf(s->replay_err, sizeof s->replay_err, "replay entry on line %u at tick %llu refused (%s)", line,
             (unsigned long long)s->tick, why);
}

/* Replay, between steps 2 and 3 (and right after an accept when the latency is 0): every write due now is resolved
 * with its recorded outcome, which must be replied or lost at exactly this tick. */
static inline void sim_rule_log_replay_due(struct sim *s)
{
    for (int i = 0; i < (int)SIM_LOG_PENDING_MAX && !s->replay_failed; i++) {
        if (!sim_log_due(s, i)) {
            continue;
        }
        if ((s->logw[i].want == SIM_LOG_REPLIED || s->logw[i].want == SIM_LOG_LOST) && s->logw[i].want_done == s->tick) {
            sim_rule_log_resolve(s, i, s->logw[i].want);
        } else {
            sim_log_replay_fail(s, s->logw[i].line, "LOG not replied at its due tick");
        }
    }
}

/* Replay, after the tick's entries: writes recorded as unblocked or closed during this tick (before their due tick). */
static inline void sim_rule_log_replay_events(struct sim *s)
{
    for (int i = 0; i < (int)SIM_LOG_PENDING_MAX; i++) {
        if (s->logw[i].used && (s->logw[i].want == SIM_LOG_UNBLOCKED || s->logw[i].want == SIM_LOG_CLOSED) &&
            s->logw[i].want_done == s->tick) {
            sim_rule_log_resolve(s, i, s->logw[i].want);
        }
    }
}

/* Replay, at the end: every write still waiting must have been recorded as end. */
static inline void sim_rule_log_replay_end(struct sim *s)
{
    for (int i = 0; i < (int)SIM_LOG_PENDING_MAX && !s->replay_failed; i++) {
        if (s->logw[i].used && s->logw[i].want != SIM_LOG_END) {
            sim_log_replay_fail(s, s->logw[i].line, "LOG still waiting at the end");
        }
    }
}

/* ---- wall time, stamped into records only (R31a, B-T02-03) --------------------------------------------------- */

/* Write `now` into what the rules just recorded: the events from index ev0 on, the state change, the accept time
 * (set to now, or cleared to 0 by an open: the last rule wins). */
static inline void sim_stamp(struct sim *s, uint64_t now, uint64_t ev0)
{
    for (uint64_t i = ev0; i < s->evlog.total; i++) {
        s->evlog.ev[i % SIM_MOTOR_EVENT_RING].t_ns = now;
    }
    if (s->stamp_state) {
        s->st.last_state_change_ns = now;
    }
    if (s->stamp_accept == SIM_STAMP_NOW) {
        s->st.last_accept_ns = now;
    } else if (s->stamp_accept == SIM_STAMP_CLEAR) {
        s->st.last_accept_ns = 0;
    }
    s->stamp_state = 0;
    s->stamp_accept = SIM_STAMP_KEEP;
}

/* The motor operations simd's handlers call, at wall time `now`: the rule, then the stamp. */
static inline void sim_writer_opened(struct sim *s, uint64_t now)
{
    uint64_t ev0 = s->evlog.total;

    sim_rule_writer_opened(s);
    sim_stamp(s, now, ev0);
}

/* R96 #1: witness the motor's writer. Record the client's effective uid, gid and security type -- taken from the
 * kernel's client info (ctp->info), the same source the policy check uses -- on the WRITER OPEN record simd just made.
 * The controller is the code under test and cannot forge this; a self-report is not trusted. Stored in otherwise-unused
 * OPEN fields (pgid=uid, value=gid, dtype=type), with sent=1 flagging a live open (a replay open has no client). */
static inline void sim_writer_client(struct sim *s, int32_t uid, int32_t gid, const char *type)
{
    /* R99 #1: the witness is a security identity. With no policy type (NULL or empty -- the sim image, --secpol=no)
     * there is nothing to witness, so record none and leave the plain WRITER <k> open (the T-02 format): an empty type
     * would print "type=" that the trace reader cannot parse. */
    if (type == NULL || type[0] == '\0') {
        return;
    }
    if (s->ntrev > 0 && s->trev[s->ntrev - 1].kind == SIM_TR_OPEN) {
        s->trev[s->ntrev - 1].pgid = uid;
        s->trev[s->ntrev - 1].value = (uint32_t)gid;
        s->trev[s->ntrev - 1].sent = 1u;
        snprintf(s->trev[s->ntrev - 1].dtype, sizeof s->trev[s->ntrev - 1].dtype, "%s", type);
    }
}

static inline void sim_writer_closed(struct sim *s, uint64_t now)
{
    uint64_t ev0 = s->evlog.total;

    sim_rule_writer_closed(s);
    sim_stamp(s, now, ev0);
}

static inline int sim_cmd_precheck(struct sim *s, size_t nbytes, uint64_t now)
{
    uint64_t ev0 = s->evlog.total;
    int r = sim_rule_cmd_precheck(s, nbytes);

    sim_stamp(s, now, ev0);
    return r;
}

static inline int sim_cmd_apply(struct sim *s, const struct sim_motor_cmd *c, uint64_t now)
{
    uint64_t ev0 = s->evlog.total;
    int r = sim_rule_cmd_apply(s, c);

    sim_stamp(s, now, ev0);
    return r;
}

static inline void sim_status_copy(const struct sim *s, struct sim_motor_status *out)
{
    *out = s->st;
    out->tick = s->tick;
    out->mode = s->mode;
}

static inline void sim_events_copy(const struct sim *s, struct sim_motor_events *out)
{
    uint64_t count = s->evlog.total < SIM_MOTOR_EVENT_RING ? s->evlog.total : SIM_MOTOR_EVENT_RING;
    uint64_t first = s->evlog.total - count;

    memset(out, 0, sizeof *out);
    out->total = s->evlog.total;
    out->count = (uint32_t)count;
    out->struct_version = SIM_MOTOR_STRUCT_VERSION;
    for (uint64_t i = 0; i < count; i++) {
        out->ev[i] = s->evlog.ev[(first + i) % SIM_MOTOR_EVENT_RING];
    }
}

/* The lidar reading reported during the current tick. */
static inline void sim_lidar_read(const struct sim *s, struct sim_lidar_reading *r)
{
    const struct sim_tick_rec *t = &s->rec[s->tick];

    memset(r, 0, sizeof *r);
    r->magic = SIM_LIDAR_MAGIC;
    r->version = SIM_LIDAR_VERSION;
    r->valid = t->rep_valid;
    r->measured_tick = t->rep_tick;
    r->range_mm = t->range_rep_mm;
}

/* ---- contract version 5 (T-11; docs/device-contract.md, the sections "new in v5") ----------------------------- */

/* T-11 (D6.5 (a), R366 item 2): /dev/sim/scan is attached in a contract-5 run of the 2D form only. */
static inline int sim_scan_attached(const struct sim_scenario *sc)
{
    return sc->contract_version == 5u && sc->plant_2d != 0u;
}

/* T-11 (D6.6 (a); docs/device-contract.md, "The mount prefix"): 1 when p is a mount prefix: 2 to 48 characters, '/'
 * then one to four parts of a lower-case letter and up to 15 lower-case letters, digits or '_', joined by '/'. */
static inline int sim_prefix_ok(const char *p)
{
    size_t n = 0;
    unsigned parts = 0, len = 0;

    if (p == NULL || p[0] != '/') {
        return 0;
    }
    for (n = 1; p[n] != '\0'; n++) {
        char c = p[n];

        if (n >= SIM_PREFIX_MAX) {
            return 0;
        }
        if (c == '/') {
            if (len == 0) {
                return 0;
            }
            len = 0;
            continue;
        }
        if (len == 0) {
            if (c < 'a' || c > 'z') {
                return 0;
            }
            parts++;
        } else if (!((c >= 'a' && c <= 'z') || (c >= '0' && c <= '9') || c == '_')) {
            return 0;
        }
        if (++len > 16u) {
            return 0;
        }
    }
    return n >= 2 && len > 0 && parts >= 1 && parts <= 4;
}

/* Validation steps 1-2 of a contract-5 run, before the payload is read: EXPIRED, then SIZE unless 12 or 16 bytes. */
static inline int sim_rule_cmd_precheck5(struct sim *s, size_t nbytes)
{
    if (s->st.state == SIM_MOTOR_EXPIRED) {
        return sim_reject(s, SIM_MOTOR_REASON_EXPIRED, 0, ETIMEDOUT);
    }
    if (nbytes != sizeof(struct sim_motor_cmd) && nbytes != sizeof(struct sim_motor_cmd2)) {
        return sim_reject(s, SIM_MOTOR_REASON_SIZE, 0, EMSGSIZE);
    }
    return 0;
}

/* Validation steps 3-7 of a contract-5 run's command version 2, then acceptance, through T-16's rule unchanged: it
 * is handed a version-1 view whose version is SIM_MOTOR_VERSION exactly when c2's is SIM_MOTOR_VERSION2 (else 0,
 * which VERSION refuses), so the order is MAGIC, VERSION, VELOCITY, YAW, SEQ and one copy of the rules decides both. */
static inline int sim_rule_cmd_apply2(struct sim *s, const struct sim_motor_cmd2 *c2)
{
    struct sim_motor_cmd c;

    c.magic = c2->magic;
    c.version = c2->version == SIM_MOTOR_VERSION2 ? (uint16_t)SIM_MOTOR_VERSION : (uint16_t)0;
    c.seq = c2->seq;
    c.velocity_mm_s = c2->velocity_mm_s;
    return sim_rule_cmd_apply_yaw(s, &c, c2->yaw_rate_mrad_s);
}

/* A contract-5 run's command of nbytes (12 or 16, after sim_rule_cmd_precheck5) in buf: version 1 is a command with
 * yaw rate 0. */
static inline int sim_rule_cmd_apply5(struct sim *s, const void *buf, size_t nbytes)
{
    struct sim_motor_cmd c;
    struct sim_motor_cmd2 c2;

    if (nbytes == sizeof c2) {
        memcpy(&c2, buf, sizeof c2);
        return sim_rule_cmd_apply2(s, &c2);
    }
    memcpy(&c, buf, sizeof c);
    return sim_rule_cmd_apply_yaw(s, &c, 0);
}

/* The status version 3 reply (152 bytes): version 2's fields as sim_status_copy gives them, struct_version 3, then
 * the 2D state at the end of the current tick's rules (0 in the 1D form) and the run's limits (D6.8 (d)). */
static inline void sim_status3_copy(const struct sim *s, struct sim_motor_status3 *out)
{
    struct sim_motor_status v2;

    sim_status_copy(s, &v2);
    memset(out, 0, sizeof *out);
    memcpy(out, &v2, sizeof v2);
    out->struct_version = SIM_MOTOR_STRUCT_VERSION3;
    out->cmd_w_mrad_s = s->cmd_w_mrad_s;
    out->plant = s->sc.plant_2d != 0u ? 1u : 0u;
    if (out->plant) {
        out->w = (int32_t)s->w;
        out->heading = s->theta;
        out->y_um = s->y_um;
        out->wmax_mrad_s = SIM_MOTOR_WMAX;
        out->yaw_accel_mrad_s2 = s->sc.yaw_accel_mrad_s2;
    }
    out->accel_mm_s2 = s->sc.accel_mm_s2;
    out->brake_mm_s2 = s->sc.brake_mm_s2;
    out->age_max_ticks = s->sc.lidar_latency_ticks;
    if (s->sc.allow) {   /* T-11b (D6.8 (d), R374 item 11): the run's bound, the largest override included */
        out->age_max_ticks = sim_age_bound(&s->sc);
    }
}

/* The events version 3 reply (2576 bytes): sim_events_copy's events, each with the commanded yaw rate after it. Every
 * rule that changes cmd_w does so right after it records its event (open, close, expiry: 0; an accept: the command's
 * yaw rate; a reject changes nothing), so the value after event i is the value sim_record kept at event i + 1, and
 * after the newest event it is the current one (simd answers no devctl after the run's end). */
static inline void sim_events3_copy(const struct sim *s, struct sim_motor_events3 *out)
{
    uint64_t count = s->evlog.total < SIM_MOTOR_EVENT_RING ? s->evlog.total : SIM_MOTOR_EVENT_RING;
    uint64_t first = s->evlog.total - count;

    memset(out, 0, sizeof *out);
    out->total = s->evlog.total;
    out->count = (uint32_t)count;
    out->struct_version = SIM_MOTOR_STRUCT_VERSION3;
    for (uint64_t i = 0; i < count; i++) {
        const struct sim_motor_event *e = &s->evlog.ev[(first + i) % SIM_MOTOR_EVENT_RING];

        out->ev[i].t_ns = e->t_ns;
        out->ev[i].tick = e->tick;
        out->ev[i].type = e->type;
        out->ev[i].seq = e->seq;
        out->ev[i].velocity_mm_s = e->velocity_mm_s;
        out->ev[i].reason = e->reason;
        out->ev[i].yaw_rate_mrad_s = i + 1 < count ? s->ev_cmd_w[(first + i + 1) % SIM_MOTOR_EVENT_RING] :
                                                     s->cmd_w_mrad_s;
    }
}

/* T-11 (D6.5 (a)): the scan reported during the current tick, from the full scan's records (a 2D run's; with none,
 * an invalid scan): its valid and measured tick are the lidar reading's, beam 16 is that reading's range. */
static inline void sim_scan_read(const struct sim *s, struct sim_scan_reading *r)
{
    const struct sim_tick_rec *t = &s->rec[s->tick];

    memset(r, 0, sizeof *r);
    r->magic = SIM_SCAN_MAGIC;
    r->version = SIM_SCAN_VERSION;
    r->beams = SIM_SCAN_BEAMS;
    r->bearing0 = SIM_SCAN_BEARING0;
    r->step = SIM_SCAN_STEP;
    for (uint32_t i = 0; i < SIM_SCAN_BEAMS; i++) {
        r->range_mm[i] = s->rec2d != NULL ? s->rec2d[s->tick].rep_mm[i] : SIM_SCAN_MAX_MM;
    }
    if (s->rec2d != NULL) {
        r->valid = t->rep_valid;
        r->measured_tick = t->rep_tick;
    }
}

/* The contract-5 write path's public wrappers, at wall time `now`: the rule, then the stamp (as sim_cmd_precheck and
 * sim_cmd_apply for a contract-4 run). */
static inline int sim_cmd_precheck5(struct sim *s, size_t nbytes, uint64_t now)
{
    uint64_t ev0 = s->evlog.total;
    int r = sim_rule_cmd_precheck5(s, nbytes);

    sim_stamp(s, now, ev0);
    return r;
}

static inline int sim_cmd_apply5(struct sim *s, const void *buf, size_t nbytes, uint64_t now)
{
    uint64_t ev0 = s->evlog.total;
    int r = sim_rule_cmd_apply5(s, buf, nbytes);

    sim_stamp(s, now, ev0);
    return r;
}

/*
 * The next tick's absolute deadline (R33b): one nominal tick after the previous deadline, or one tick after now if
 * that is not in the future. While ticks are on time the deadlines stay on a fixed 10 ms grid; after a late or
 * stopped tick the grid restarts from now, so there is never a catch-up burst. simd arms a one-shot timer with it.
 */
static inline uint64_t sim_next_deadline(uint64_t prev_deadline, uint64_t now)
{
    uint64_t d = prev_deadline + SIM_TICK_NS;

    return d > now ? d : now + SIM_TICK_NS;
}

/* ---- ticks (docs/scenario-format.md, "Ticks") ------------------------------------------------------------- */

/* T-16 (R357 item 2): the current tick's 2D record, for a caller that gave rec2d: the 2D state, the 33 beams of the
 * true scan, and the reported scan ("The scan", docs/scenario-format.md:382-385: valid from tick lat on with the true
 * scan of tick k - lat, else invalid with every range at the maximum; during F6 the reported scan of tick
 * f6_at_tick - 1). lat is sim_rule_sample's, so the 1D record's reported range is this scan's beam 16. */
static inline void sim_rule_sample_2d(struct sim *s, int present, uint32_t mask, uint64_t lat)
{
    uint64_t k = s->tick;
    struct sim_tick2d_rec *t = &s->rec2d[k];

    t->y_um = s->y_um;
    t->w = s->w;
    t->theta = s->theta;
    t->mid = s->mid;
    t->cmd_w_mrad_s = s->cmd_w_mrad_s;
    t->goal = s->goal_reached;
    for (uint32_t i = 0; i < SIM_BEAMS; i++) {
        t->true_mm[i] = sim_beam_range(s, present, mask, i);
    }
    for (uint32_t i = 0; i < SIM_BEAMS; i++) {
        t->rep_mm[i] = k >= lat ? s->rec2d[k - lat].true_mm[i] : SIM_LIDAR_MAX_MM;
    }
    if (sim_f6_on(&s->sc, k)) {
        memcpy(t->rep_mm, s->rec2d[s->sc.f6_at_tick - 1u].rep_mm, sizeof t->rep_mm);
    }
}

/* T-11b (D6.3 (a); docs/device-contract.md, "Allowances"): tick k's applied lidar age in an allowance run, L_0
 * tick 0's raw age and L_k = min(the raw age, L_(k-1) + 1), kept in s->age for the next tick. Called once per
 * tick, by sim_rule_sample, F6's ticks included. */
static inline uint32_t sim_age_next(struct sim *s, uint64_t k)
{
    uint32_t raw = sim_age_raw(&s->sc, k);

    s->age = k == 0 || raw <= s->age + 1u ? raw : s->age + 1u;
    return s->age;
}

/* Steps 4-6 for the current tick: contact, the lidar measurement, the TRACE record (its wall_ns is stamped by the
 * caller). A contact at tick k keeps v_k (the v that moved the robot there); sim_rule_tick holds v = 0 from tick
 * k+1 on (R33g). T-16 ("Order within a tick", docs/scenario-format.md:393-396): step 4 is the contact check through
 * the 2D footprint (sim_rule_contact), then the goal check; the TRACE record's true range is beam 16 of the true
 * scan (sim_beam_range), its reported range unchanged. */
static inline void sim_rule_sample(struct sim *s)
{
    uint64_t k = s->tick;
    uint64_t lat = s->sc.lidar_latency_ticks;
    int present = sim_person_present(&s->sc, k);
    struct sim_tick_rec *r = &s->rec[k];

    uint32_t mask = sim_meets_mask(s, present);   /* T-16: what the footprint meets; step 5's scan reads it too */

    sim_rule_contact(s, mask);
    sim_rule_goal(s);
    r->x_um = s->x_um;
    r->v_um_s = s->v_um_s;
    r->cmd_mm_s = s->st.commanded_velocity_mm_s;
    r->state = (uint8_t)s->st.state;
    r->person = (uint8_t)present;
    r->contact = (uint8_t)s->contact;
    r->range_true_mm = sim_beam_range(s, present, mask, 16u);
    if (k >= lat) {
        r->rep_valid = 1;
        r->rep_tick = k - lat;
        r->range_rep_mm = s->rec[k - lat].range_true_mm;
    } else {
        r->rep_valid = 0;            /* invalid: range at the lidar maximum (R33h) */
        r->rep_tick = 0;
        r->range_rep_mm = SIM_LIDAR_MAX_MM;
    }
    if (s->sc.allow) {   /* T-11b (D6.3 (a)): the applied age L_k for the one latency, the reading taken as above */
        lat = sim_age_next(s, k);
        r->rep_valid = (uint8_t)(k >= lat);
        r->rep_tick = k >= lat ? k - lat : 0u;
        r->range_rep_mm = k >= lat ? s->rec[k - lat].range_true_mm : SIM_LIDAR_MAX_MM;
    }
    if (sim_f6_on(&s->sc, k)) {      /* T-07 (D6.9 (a)): the reading of tick f6_at_tick - 1 repeats */
        r->rep_valid = s->rec[s->sc.f6_at_tick - 1u].rep_valid;
        r->rep_tick = s->rec[s->sc.f6_at_tick - 1u].rep_tick;
        r->range_rep_mm = s->rec[s->sc.f6_at_tick - 1u].range_rep_mm;
    }
    if (s->rec2d != NULL) {
        sim_rule_sample_2d(s, present, mask, lat);
    } else if (s->sc.plant_2d) {   /* T-17 (R362 item 6): a 2D run without the full scan's records loses each tick */
        s->lost++;
    }
}

/* Step 7: apply the accept log's entries for the current tick, through the live rules. */
static inline void sim_rule_replay(struct sim *s)
{
    while (!s->replay_failed && s->rp_next < s->nrp && s->rp[s->rp_next].tick == s->tick) {
        const struct sim_trev *e = &s->rp[s->rp_next++];
        int r = 0;

        if (e->kind == SIM_TR_OPEN) {
            r = sim_writer_can_open(s, 1);
            if (r == 0) {
                sim_rule_writer_opened(s);
            }
        } else if (e->kind == SIM_TR_CLOSE) {
            if (s->st.writer_connected) {
                sim_rule_writer_closed(s);
            } else {
                r = EBADF;
            }
        } else if (e->kind == SIM_TR_FAULT) {   /* T-03a: an F2/F3 the live run delivered; no signal is sent */
            if (e->fault == SIM_FAULT_F8 ? !sim_f8_declared(&s->sc) || s->tick != s->sc.f8_at_tick :
                                           sim_f8_declared(&s->sc)) {   /* T-07b (R328 item 3): as simd's arm */
                sim_log_replay_fail(s, e->line, e->fault == SIM_FAULT_F8 ?
                                    "FAULT F8 not at the scenario's f8_at_tick, R328 item 3" :
                                    "FAULT F2 or F3 in a run that declares F8, D7.2");
                return;
            }
            sim_rule_fault(s, e->fault, e->pgid, e->sent, 0);
            continue;
        } else if (e->kind == SIM_TR_LOG) {     /* T-03a: a log write, resolved by the log rule */
            int slot = sim_rule_log_accept(s, e->bytes);

            if (slot < 0) {
                sim_log_replay_fail(s, e->line, "more than 32 LOG writes waiting");
                return;
            }
            s->logw[slot].want = e->outcome;
            s->logw[slot].want_done = e->done_tick;
            s->logw[slot].line = e->line;
            if (sim_log_due(s, slot)) {   /* latency 0: resolved at once */
                sim_rule_log_replay_due(s);
            }
            continue;
        } else if (!s->st.writer_connected) {
            r = EBADF;
        } else {
            struct sim_motor_cmd c = { SIM_MOTOR_MAGIC, SIM_MOTOR_VERSION, e->seq, e->v_mm_s };

            r = sim_rule_cmd_precheck(s, sizeof c);
            if (r == 0) {   /* T-17: with the entry's yaw rate (0 in a 1D log, which takes sim_rule_cmd_apply's path) */
                r = sim_rule_cmd_apply_yaw(s, &c, SIM_TREV_ACCEPT_W(e));
            }
        }
        if (r != 0) {
            s->replay_failed = 1;
            s->done = 1;
            snprintf(s->replay_err, sizeof s->replay_err, "replay entry on line %u at tick %llu refused (%s)",
                     e->line, (unsigned long long)e->tick, sim_errname(r));
        }
    }
}

/* Set up tick 0. rec has ticks_total + 1 entries; rp (replay entries, or NULL) stays owned by the caller. */
static inline void sim_init(struct sim *s, const struct sim_scenario *sc, uint32_t mode, struct sim_tick_rec *rec,
                            struct sim_trev *trev, uint32_t trev_cap, struct sim_stall *stalls, uint32_t stall_cap,
                            const struct sim_trev *rp, uint32_t nrp)
{
    memset(s, 0, sizeof *s);
    s->sc = *sc;
    s->mode = mode;
    s->st.struct_version = SIM_MOTOR_STRUCT_VERSION;
    s->st.state = SIM_MOTOR_IDLE;
    s->x_um = (int64_t)sc->robot_start_mm * 1000;
    s->person_um = (int64_t)sc->person_x_mm * 1000;
    s->y_um = (int64_t)sc->robot_start_y_mm * 1000;           /* T-16 ("The state"): the 2D inputs, 0 in 1D */
    s->theta = sim_heading_from_mdeg(sc->robot_heading_mdeg);
    s->dw = sim_yaw_step(sc->yaw_accel_mrad_s2);
    s->person_y_um = (int64_t)sc->person_y_mm * 1000;
    s->person_r_um = (int64_t)sc->person_radius_mm * 1000;
    s->rec = rec;
    s->trev = trev;
    s->trev_cap = trev_cap;
    s->stalls = stalls;
    s->stall_cap = stall_cap;
    s->rp = rp;
    s->nrp = nrp;
}

/* T-16 (R357 item 2): ask for the full scan and the 2D state each tick, in rec2d (ticks_total + 1 records, owned by
 * the caller). Call after sim_init and before sim_start. Without it (sim_init's NULL) the core computes beam 16 only:
 * simd, tests/host/sim_replay.c and tests/host/sim_host.c (simd's 2D wiring is T-11's and T-17's). */
static inline void sim_full_scan(struct sim *s, struct sim_tick2d_rec *rec2d)
{
    s->rec2d = rec2d;
}

/* Tick 0's rules: its TRACE record, the scenario's FAULT records, then the tick-0 replay entries. */
static inline void sim_rule_start(struct sim *s)
{
    sim_rule_sample(s);
    sim_rule_scenario_faults(s);
    sim_rule_replay(s);
    if (s->mode == SIM_MODE_REPLAY) {
        sim_rule_log_replay_events(s);
    }
}

/* The rules of the next tick (steps 1-8; no wall time). Returns 1 when the run is over. */
static inline int sim_rule_tick(struct sim *s)
{
    int64_t target, yaw_target, d, sn, cs;

    s->tick++;
    sim_rule_lease(s);
    if (s->mode == SIM_MODE_REPLAY) {   /* T-03a: in replay the core resolves the log writes due now */
        sim_rule_log_replay_due(s);
    }
    target = s->st.state == SIM_MOTOR_OK ? (int64_t)s->st.commanded_velocity_mm_s * 1000 : 0;
    yaw_target = s->st.state == SIM_MOTOR_OK ? sim_yaw_rate(s->cmd_w_mrad_s) : 0;   /* T-16 ("Yaw"): T_w */
    if (s->contact) {   /* contact at an earlier tick: stopped from this step on (R33g); T-16: w too */
        s->v_um_s = 0;
        s->w = 0;
    } else {
        s->v_um_s = sim_next_velocity(s->v_um_s, target, (int64_t)s->sc.accel_mm_s2 * 10,
                                      (int64_t)s->sc.brake_mm_s2 * 10);
        s->w = sim_next_velocity(s->w, yaw_target, s->dw, s->dw);   /* T-16 ("Yaw"): both limits dw */
    }
    /* T-16 ("Position and heading", docs/scenario-format.md:325-334), steps 1-4; after a contact v = w = 0, so x, y
     * and the heading stay. In a 1D run cos = 2^30 and sin = 0: x moves by v / 100 and y stays 0. */
    s->mid = s->theta + (uint32_t)(s->w / 200);
    d = s->v_um_s / 100;
    sim_sin_cos(s->mid, &sn, &cs);
    s->x_um += sim_tdiv(d * cs, SIM_Q30);
    s->y_um += sim_tdiv(d * sn, SIM_Q30);
    s->theta += (uint32_t)(s->w / 100);
    sim_rule_sample(s);
    sim_rule_scenario_faults(s);
    sim_rule_replay(s);
    if (s->mode == SIM_MODE_REPLAY) {
        sim_rule_log_replay_events(s);
    }
    if (s->tick >= s->sc.ticks_total && !s->done) {
        if (s->mode == SIM_MODE_REPLAY) {
            sim_rule_log_replay_end(s);
        }
        s->done = 1;
    }
    return s->done;
}

/* Records only, for the tick about to start (k = tick + 1): the gap since the last tick began, max_lateness_ns and
 * a STALL record. No rule reads any of them. */
static inline void sim_note_wall(struct sim *s, uint64_t wall)
{
    uint64_t k = s->tick + 1;
    uint64_t gap = wall >= s->last_wall_ns ? wall - s->last_wall_ns : 0;

    if (k == 1 || (int64_t)gap - (int64_t)SIM_TICK_NS > s->max_lateness_ns) {
        s->max_lateness_ns = (int64_t)gap - (int64_t)SIM_TICK_NS;
    }
    if (gap > SIM_STALL_NS) {
        if (s->nstall < s->stall_cap) {
            s->stalls[s->nstall].tick = k;
            s->stalls[s->nstall].gap_ns = gap;
            s->nstall++;
        } else {
            s->lost++;
        }
    }
    s->last_wall_ns = wall;
}

/* Tick 0, at the wall time the timer was armed. */
static inline void sim_start(struct sim *s, uint64_t wall0)
{
    uint64_t ev0 = s->evlog.total;

    s->last_wall_ns = wall0;
    sim_rule_start(s);
    s->rec[s->tick].wall_ns = wall0;
    sim_stamp(s, wall0, ev0);
}

/* Start the next tick at wall time `wall`: note the wall time, run the tick's rules, stamp their records. Returns 1
 * when the run is over. */
static inline int sim_tick(struct sim *s, uint64_t wall)
{
    uint64_t ev0 = s->evlog.total;
    int over;

    if (s->done) {
        return 1;
    }
    sim_note_wall(s, wall);
    over = sim_rule_tick(s);
    s->rec[s->tick].wall_ns = wall;
    sim_stamp(s, wall, ev0);
    return over;
}

/* T-07 (D8.7 (a)): print this run in the new section form (LAUNCH and CYCLE). cyc has ticks_total + 1 records, owned
 * by the caller. Without this call the core prints the committed forms (tests/host/sim_replay.c never calls it). */
static inline void sim_new_form(struct sim *s, struct sim_cycle_rec *cyc)
{
    s->cyc = cyc;
}

/* ---- T-11b: REJECT records (spec D8.5 (a), D8.6 (a), D3.4; docs/trace-format.md, "REJECT and the allowance
 * records") ------------------------------------------------------------------------------------------------------ */

#define SIM_REJECT_CAP 4096u        /* D8.6 (a): the REJECT records' own buffer */
#define SIM_REJ_LOG_SIZE 8u         /* reasons after enum sim_motor_reason's 1 .. 7: the log's over 256 bytes, */
#define SIM_REJ_LOG_EMPTY 9u        /* the log's 0 bytes, */
#define SIM_REJ_SHORT 10u           /* and a lidar or scan read smaller than the reading */

/* One message a device refused for its content or size: 32 bytes. at is ntrev when it was made, so the print loop puts
 * it after the event records made before it (the order they happened). */
struct sim_reject_rec {
    uint64_t tick;
    uint32_t at;
    int32_t pid;
    uint32_t seq;
    uint32_t bytes;
    uint8_t device;                 /* SIM_DEV_MOTOR, SIM_DEV_LOG, SIM_DEV_LIDAR or SIM_DEV_SCAN */
    uint8_t reason;                 /* enum sim_motor_reason, SIM_REJ_LOG_SIZE, SIM_REJ_LOG_EMPTY or SIM_REJ_SHORT */
    uint8_t pad[6];
};

/* The caller's buffer of cap records (simd: SIM_REJECT_CAP); without one a refusal is counted and none is kept. */
static inline void sim_reject_buffer(struct sim *s, struct sim_reject_rec *buf, uint32_t cap)
{
    s->rej = buf;
    s->rej_cap = buf != NULL ? cap : 0u;
}

/* The rule: a refusal during the run is counted in reject_total and kept while fewer than rej_cap are kept; nothing
 * after the run's end (as sim_rec_new); lost and complete do not change. */
static inline void sim_rule_reject_note(struct sim *s, uint32_t device, int32_t pid, uint32_t reason, uint32_t seq,
                                        uint32_t bytes)
{
    struct sim_reject_rec *r;

    if (s->done) {
        return;
    }
    s->reject_total++;
    if (s->nrej >= s->rej_cap) {
        return;
    }
    r = &s->rej[s->nrej++];
    memset(r, 0, sizeof *r);
    r->tick = s->tick;
    r->at = s->ntrev;
    r->pid = pid;
    r->seq = seq;
    r->bytes = bytes;
    r->device = (uint8_t)device;
    r->reason = (uint8_t)reason;
}

static inline uint32_t sim_reject_bytes(size_t nbytes)
{
    return nbytes > UINT32_MAX ? UINT32_MAX : (uint32_t)nbytes;
}

/* simd's motor wrapper, after the motor's write handler: a REJECT when the handler refused the command through
 * sim_reject (the rejected count grew; EBADF, EIO and ENOSYS never reach it), with the reason and seq of the REJECT
 * event sim_reject has just recorded. */
static inline void sim_reject_note_motor(struct sim *s, uint64_t rejected_before, int32_t pid, size_t nbytes)
{
    const struct sim_motor_event *e;

    if (s->st.rejected == rejected_before || s->evlog.total == 0u) {
        return;
    }
    e = &s->evlog.ev[(s->evlog.total - 1u) % SIM_MOTOR_EVENT_RING];
    if (e->type == SIM_MOTOR_EV_REJECT) {
        sim_rule_reject_note(s, SIM_DEV_MOTOR, pid, e->reason, e->seq, sim_reject_bytes(nbytes));
    }
}

/* simd's log wrapper, after the log's write handler returned rc: EINVAL for 0 bytes is EMPTY, EMSGSIZE for more than
 * SIM_LOG_MAX_BYTES is SIZE; nothing else (EAGAIN, EBADF, ENOSYS) is a REJECT. */
static inline void sim_reject_note_log(struct sim *s, int rc, int32_t pid, size_t nbytes)
{
    if (rc == EINVAL && nbytes == 0u) {
        sim_rule_reject_note(s, SIM_DEV_LOG, pid, SIM_REJ_LOG_EMPTY, 0u, 0u);
    } else if (rc == EMSGSIZE && nbytes > SIM_LOG_MAX_BYTES) {
        sim_rule_reject_note(s, SIM_DEV_LOG, pid, SIM_REJ_LOG_SIZE, 0u, sim_reject_bytes(nbytes));
    }
}

/* simd's lidar and scan wrappers, after the read handler returned rc: EMSGSIZE (a read smaller than the reading) is
 * SHORT, with the size the read asked for. */
static inline void sim_reject_note_read(struct sim *s, uint32_t device, int rc, int32_t pid, size_t nbytes)
{
    if (rc == EMSGSIZE) {
        sim_rule_reject_note(s, device, pid, SIM_REJ_SHORT, 0u, sim_reject_bytes(nbytes));
    }
}

static inline const char *sim_reject_device_name(uint32_t device)
{
    switch (device) {
    case SIM_DEV_MOTOR:
        return "motor";
    case SIM_DEV_LOG:
        return "log";
    case SIM_DEV_LIDAR:
        return "lidar";
    case SIM_DEV_SCAN:
        return "scan";
    default:
        return "?";
    }
}

static inline const char *sim_reject_reason_name(uint32_t reason)
{
    static const char *const names[] = {"?", "SIZE", "MAGIC", "VERSION", "VELOCITY", "SEQ", "EXPIRED", "YAW", "SIZE",
                                        "EMPTY", "SHORT"};

    return reason < sizeof names / sizeof names[0] ? names[reason] : "?";
}

/* Prints the REJECT records of tick k from ri on that were made before event record upto (UINT32_MAX: all of tick
 * k's); returns the next record's index. */
static inline uint32_t sim_print_rejects(const struct sim *s, FILE *f, uint64_t k, uint32_t upto, uint32_t ri)
{
    for (; ri < s->nrej && s->rej[ri].tick == k && s->rej[ri].at <= upto; ri++) {
        const struct sim_reject_rec *r = &s->rej[ri];

        fprintf(f, "REJECT %llu pid=%d device=%s reason=%s seq=%u bytes=%u\n", (unsigned long long)r->tick, (int)r->pid,
                sim_reject_device_name(r->device), sim_reject_reason_name(r->reason), r->seq, r->bytes);
    }
    return ri;
}

/* T-07 (D8.3 (a)), the wall side: the current tick's CYCLE record, after its step 10. wall_ns is the tick's own TRACE
 * wall time. A later call for the same tick replaces it. Nothing happens in the committed forms. */
static inline void sim_cycle_done(struct sim *s, uint64_t deadline_ns, uint64_t done_ns, uint32_t msgs)
{
    if (s->cyc == NULL || s->tick > s->sc.ticks_total) {
        return;
    }
    s->cyc[s->tick].deadline_ns = deadline_ns;
    s->cyc[s->tick].wall_ns = s->rec[s->tick].wall_ns;
    s->cyc[s->tick].done_ns = done_ns;
    s->cyc[s->tick].msgs = msgs;
}

static inline int sim_complete(const struct sim *s)
{
    return s->tick == s->sc.ticks_total && s->lost == 0 && !s->replay_failed;
}

/* simd's exit code for the run (docs/trace-format.md): 0, 3 (records lost) or 4 (a replay entry refused). */
static inline int sim_exit_code(const struct sim *s)
{
    if (s->replay_failed) {
        return 4;
    }
    if (s->lost != 0 || s->tick != s->sc.ticks_total) {
        return 3;
    }
    return 0;
}

/* ---- accept log (docs/trace-format.md, "Accept log and replay") ------------------------------------------- */

/* T-17: an ACCEPT line's signed rate field: a magnitude of at most 9999, no "-0" (the velocity's form). */
static inline int sim_parse_rate(const char *s, size_t n, int32_t *out)
{
    uint64_t mag = 0;

    if (n > 1 && s[0] == '-' && sim_parse_uint(s + 1, n - 1, 9999, &mag) && mag != 0) {
        *out = -(int32_t)mag;
        return 1;
    }
    if (n > 0 && s[0] != '-' && sim_parse_uint(s, n, 9999, &mag)) {
        *out = (int32_t)mag;
        return 1;
    }
    return 0;
}

/* Parse an accept log. Returns 0 and fills out[0 .. *n), or 1 with the reason in err. T-17 (docs/trace-format.md,
 * "The 2D form"): plant_2d is the scenario's form; a 2D file's log takes the 2D ACCEPT line (five fields, the yaw rate
 * last, kept in the entry through SIM_TREV_ACCEPT_W) and a 1D file's the 1D one (four fields); the other form is a
 * malformed line. */
static inline int sim_replay_parse_form(const char *buf, size_t len, uint32_t ticks_total, int plant_2d,
                                        struct sim_trev *out, uint32_t cap, uint32_t *n, char *err, size_t errlen)
{
    size_t pos = 0;
    unsigned line = 0;
    uint64_t last_tick = 0;

    *n = 0;
    if (len > SIM_REPLAY_MAX_BYTES) {
        snprintf(err, errlen, "the accept log is over %u bytes", SIM_REPLAY_MAX_BYTES);
        return 1;
    }
    if (len > 0 && buf[len - 1] != '\n') {
        snprintf(err, errlen, "the last line does not end with \\n");
        return 1;
    }
    while (pos < len) {
        const char *l = buf + pos;
        const char *nl = (const char *)memchr(l, '\n', len - pos);
        size_t ln = (size_t)(nl - l);
        const char *f[6];
        size_t fl[6];
        unsigned nf = 0;
        size_t i = 0;
        uint64_t tick = 0;
        uint64_t seq = 0;
        uint64_t mag = 0;
        uint64_t u = 0;
        int32_t rate = 0;   /* T-17: a 2D ACCEPT line's yaw rate */
        struct sim_trev e;

        line++;
        pos += ln + 1;
        for (size_t j = 0; j < ln; j++) {
            unsigned char c = (unsigned char)l[j];

            if (c == '\r') {
                snprintf(err, errlen, "line %u: carriage return (\\r)", line);
                return 1;
            }
            if (c < 0x20 || c > 0x7e) {
                snprintf(err, errlen, "line %u: byte 0x%02x is not printable ASCII", line, c);
                return 1;
            }
        }
        if (ln > SIM_REPLAY_LINE_MAX) {
            snprintf(err, errlen, "line %u: longer than %u characters", line, SIM_REPLAY_LINE_MAX);
            return 1;
        }
        if (ln == 0 || l[0] == '#') {
            continue;
        }
        while (i < ln) {   /* fields separated by exactly one space */
            size_t st = i;

            while (i < ln && l[i] != ' ') {
                i++;
            }
            if (i == st || nf == 6) {
                nf = 99;
                break;
            }
            f[nf] = l + st;
            fl[nf] = i - st;
            nf++;
            if (i < ln) {
                i++;
                if (i == ln) {
                    nf = 99;   /* trailing space */
                }
            }
        }
        memset(&e, 0, sizeof e);
        e.line = line;
        if (nf == 3 && fl[0] == 6 && memcmp(f[0], "WRITER", 6) == 0 && sim_parse_uint(f[1], fl[1], SIM_TICKS_MAX, &tick)
            && ((fl[2] == 4 && memcmp(f[2], "open", 4) == 0) || (fl[2] == 5 && memcmp(f[2], "close", 5) == 0))) {
            /* R96 #1: a live WRITER open carries the client's uid/gid/type (the witness), but that is kernel evidence,
             * not a plant input; a6's accept-log reduces it to the plain form before replay, so the core never parses
             * it and replay stays deterministic. */
            e.kind = fl[2] == 4 ? SIM_TR_OPEN : SIM_TR_CLOSE;
        } else if (nf == 4u + (plant_2d != 0) && fl[0] == 6 && memcmp(f[0], "ACCEPT", 6) == 0 &&
                   sim_parse_uint(f[1], fl[1], SIM_TICKS_MAX, &tick) && sim_parse_uint(f[2], fl[2], UINT32_MAX, &seq) &&
                   ((f[3][0] == '-' && fl[3] > 1 && sim_parse_uint(f[3] + 1, fl[3] - 1, 9999, &mag) && mag != 0) ||
                    (f[3][0] != '-' && sim_parse_uint(f[3], fl[3], 9999, &mag))) &&
                   (!plant_2d || sim_parse_rate(f[4], fl[4], &rate))) {   /* T-17: a 2D log's yaw rate */
            e.kind = SIM_TR_ACCEPT;
            e.seq = (uint32_t)seq;
            e.v_mm_s = f[3][0] == '-' ? -(int32_t)mag : (int32_t)mag;
            if (plant_2d) {
                SIM_TREV_ACCEPT_W(&e) = rate;
            }
        } else if (nf == 5 && fl[0] == 3 && memcmp(f[0], "LOG", 3) == 0) {   /* T-03a */
            static const char *const on[] = { "replied", "lost", "unblocked", "closed", "end" };
            static const uint32_t ov[] = { SIM_LOG_REPLIED, SIM_LOG_LOST, SIM_LOG_UNBLOCKED, SIM_LOG_CLOSED, SIM_LOG_END };
            int o = -1;

            for (int j = 0; j < 5; j++) {
                if (fl[3] == strlen(on[j]) && memcmp(f[3], on[j], fl[3]) == 0) {
                    o = j;
                }
            }
            if (!sim_parse_uint(f[1], fl[1], SIM_TICKS_MAX, &tick) || !sim_parse_uint(f[2], fl[2], SIM_LOG_MAX_BYTES, &u) ||
                u < 1 || o < 0) {
                snprintf(err, errlen, "line %u: not 'LOG <tick> <1..256 bytes> <outcome> <done_tick|none>'", line);
                return 1;
            }
            e.kind = SIM_TR_LOG;
            e.bytes = (uint32_t)u;
            e.outcome = ov[o];
            if (ov[o] == SIM_LOG_END) {
                if (!(fl[4] == 4 && memcmp(f[4], "none", 4) == 0)) {
                    snprintf(err, errlen, "line %u: a LOG line with outcome end has done tick none", line);
                    return 1;
                }
                e.done_tick = SIM_TICK_NONE;
            } else if (!sim_parse_uint(f[4], fl[4], SIM_TICKS_MAX, &u) || u < tick || u > ticks_total) {
                snprintf(err, errlen, "line %u: a LOG line's done tick is from its tick to ticks_total", line);
                return 1;
            } else {
                e.done_tick = u;
            }
        } else if (nf >= 3 && fl[0] == 5 && memcmp(f[0], "FAULT", 5) == 0) {   /* T-03a: F2/F3 only; T-07b: F8 */
            int f2 = fl[2] == 2 && memcmp(f[2], "F2", 2) == 0;
            int f3 = fl[2] == 2 && memcmp(f[2], "F3", 2) == 0;
            int f8 = fl[2] == 2 && memcmp(f[2], "F8", 2) == 0;   /* T-07b: F2's fields under F8's name */
            const char *sig = f2 || f8 ? "signal=SIGKILL" : "signal=SIGSTOP";

            if (!f2 && !f3 && !f8) {
                snprintf(err, errlen, "line %u: only FAULT F2, F3 and F8 lines are input (F1 and F5 come from the "
                         "scenario)", line);
                return 1;
            }
            if (nf != 6 || !sim_parse_uint(f[1], fl[1], SIM_TICKS_MAX, &tick) || fl[3] != strlen(sig) ||
                memcmp(f[3], sig, fl[3]) != 0 || fl[4] < 6 || memcmp(f[4], "pgid=", 5) != 0 ||
                !sim_parse_uint(f[4] + 5, fl[4] - 5, INT32_MAX, &u) || u < 2 ||
                !(fl[5] == 6 && (memcmp(f[5], "sent=0", 6) == 0 || memcmp(f[5], "sent=1", 6) == 0))) {
                snprintf(err, errlen, "line %u: not 'FAULT <tick> F2 signal=SIGKILL|F3 signal=SIGSTOP|F8 "
                         "signal=SIGKILL pgid=<n> sent=<0|1>'", line);
                return 1;
            }
            e.kind = SIM_TR_FAULT;
            e.fault = f2 ? SIM_FAULT_F2 : f8 ? SIM_FAULT_F8 : SIM_FAULT_F3;
            e.pgid = (int32_t)u;
            e.sent = f[5][5] == '1';
        } else if (plant_2d) {   /* T-17: the 2D form's own message; the 1D one below is unchanged */
            snprintf(err, errlen, "line %u: not 'WRITER <tick> open|close', 'ACCEPT <tick> <seq> <velocity> "
                     "<yaw_rate>' (a 2D file's form), 'LOG ...' or 'FAULT ...'", line);
            return 1;
        } else {
            snprintf(err, errlen, "line %u: not 'WRITER <tick> open|close', 'ACCEPT <tick> <seq> <velocity>', "
                     "'LOG ...' or 'FAULT ...'", line);
            return 1;
        }
        if (tick >= ticks_total) {
            snprintf(err, errlen, "line %u: tick %llu is not below ticks_total=%u", line, (unsigned long long)tick,
                     ticks_total);
            return 1;
        }
        if (tick < last_tick) {
            snprintf(err, errlen, "line %u: tick %llu is lower than the line before (%llu)", line,
                     (unsigned long long)tick, (unsigned long long)last_tick);
            return 1;
        }
        if (*n >= cap) {
            snprintf(err, errlen, "line %u: more than %u entries", line, cap);
            return 1;
        }
        last_tick = tick;
        e.tick = tick;
        out[(*n)++] = e;
    }
    return 0;
}

/* The 1D form's accept-log parser, as before T-17 (tests/host/sim_replay.c and sim_host.c call it unedited). */
static inline int sim_replay_parse(const char *buf, size_t len, uint32_t ticks_total, struct sim_trev *out,
                                   uint32_t cap, uint32_t *n, char *err, size_t errlen)
{
    return sim_replay_parse_form(buf, len, ticks_total, 0, out, cap, n, err, errlen);
}

/* ---- printing (docs/trace-format.md) ---------------------------------------------------------------------- */

static inline const char *sim_section(const char *label, char *buf, size_t n)
{
    if (label == NULL || label[0] == '\0') {
        snprintf(buf, n, "simd");
    } else {
        snprintf(buf, n, "simd.%s", label);
    }
    return buf;
}

/* The section's first lines, printed before tick 0. replay_sha is NULL in live mode. */
static inline void sim_print_head(FILE *f, const char *label, const char *scen_sha, const char *scen_file,
                                  const struct sim_scenario *sc, uint32_t mode, const char *replay_sha,
                                  const char *replay_file, uint32_t nrp)
{
    char sec[40];
    char keys[SIM_SCENARIO_LINE_MAX];   /* T-07: room for both v5 groups */
    static char allow_keys[SIM_SCENARIO_ALLOW_LINE_MAX];   /* T-11b: an allowance file's keys */
    const char *shown = keys;

    sim_scenario_format(sc, keys, sizeof keys);
    if (sc->allow) {   /* T-11b (R374 item 4): an allowance file's form of the keys */
        sim_scenario_format_allow(sc, allow_keys, sizeof allow_keys);
        shown = allow_keys;
    }
    fprintf(f, "=== CRASHLAB BEGIN %s\n", sim_section(label, sec, sizeof sec));
    fprintf(f, "SCENARIO sha256=%s file=%s %s mode=%s\n", scen_sha, scen_file, shown,
            mode == SIM_MODE_REPLAY ? "replay" : "live");
    if (replay_sha != NULL) {
        fprintf(f, "REPLAY sha256=%s file=%s entries=%u\n", replay_sha, replay_file, nrp);
    }
}

/* T-07 (D8.7 (a), R326 item 3): the contract version a run is under: the scenario's contract_version (absent: 4). */
static inline unsigned sim_contract_version(const struct sim_scenario *sc)
{
    return sc->contract_version == 5u ? 5u : 4u;
}

/* T-07 (D8.7 (a), R326 item 3): the new form's launch record, printed right after the head, before tick 0. */
static inline void sim_print_launch(FILE *f, const struct sim *s)
{
    fprintf(f, "LAUNCH prefix=%s contract=%u plant=%s\n", s->prefix != NULL ? s->prefix : SIM_DEV_PREFIX,
            sim_contract_version(&s->sc),
            s->sc.plant_2d ? "2d" : "1d");   /* T-17 (D8.7 (a)): plant=2d for a 2D file */
}

/* T-17 (docs/trace-format.md, "The 2D form"): a 2D run's TRACE line, the 1D fields up to contact, then y_um, the
 * heading (a binary angle), w (binary-angle units per second), cmd_w_mrad_s, goal and the reported scan's 33 ranges,
 * then wall_ns, last: the state as the core holds it, nothing rounded. */
static inline void sim_print_trace2d(FILE *f, uint64_t k, const struct sim_tick_rec *r, const struct sim_tick2d_rec *t)
{
    fprintf(f, "TRACE %llu %lld %lld %d %s %u %u %llu %u %u %u %lld %u %lld %d %u", (unsigned long long)k,
            (long long)r->x_um, (long long)r->v_um_s, (int)r->cmd_mm_s, sim_state_name(r->state), r->range_true_mm,
            r->range_rep_mm, (unsigned long long)r->rep_tick, (unsigned)r->rep_valid, (unsigned)r->person,
            (unsigned)r->contact, (long long)t->y_um, t->theta, (long long)t->w, (int)t->cmd_w_mrad_s, t->goal);
    for (uint32_t i = 0; i < SIM_BEAMS; i++) {
        fprintf(f, " %u", t->rep_mm[i]);
    }
    fprintf(f, " %llu\n", (unsigned long long)r->wall_ns);
}

/* Everything after the head: the ticks with their STALL/CONTACT/WRITER/ACCEPT lines, SUMMARY, END. */
static inline void sim_print_trace(const struct sim *s, FILE *f, const char *label, int rc)
{
    uint32_t si = 0;
    uint32_t ei = 0;
    uint32_t naccept = 0;
    uint32_t nwriter = 0;
    uint32_t nlog = 0;
    uint32_t nfault = 0;
    uint32_t ri = 0;   /* T-11b: the next REJECT record to print */
    char sec[40];

    for (uint64_t k = 0; k <= s->tick; k++) {
        const struct sim_tick_rec *r = &s->rec[k];

        while (si < s->nstall && s->stalls[si].tick == k) {
            uint64_t g = s->stalls[si].gap_ns;

            fprintf(f, "STALL %llu %llu.%03llu\n", (unsigned long long)k, (unsigned long long)(g / 1000000u),
                    (unsigned long long)(g / 1000u % 1000u));
            si++;
        }
        if (s->sc.plant_2d && s->rec2d != NULL) {   /* T-17: a 2D run's TRACE form (without rec2d: lost, the 1D form) */
            sim_print_trace2d(f, k, r, &s->rec2d[k]);
        } else {
            fprintf(f, "TRACE %llu %lld %lld %d %s %u %u %llu %u %u %u %llu\n", (unsigned long long)k,
                    (long long)r->x_um, (long long)r->v_um_s, (int)r->cmd_mm_s, sim_state_name(r->state),
                    r->range_true_mm, r->range_rep_mm, (unsigned long long)r->rep_tick, (unsigned)r->rep_valid,
                    (unsigned)r->person, (unsigned)r->contact, (unsigned long long)r->wall_ns);
        }
        if (s->cyc != NULL) {   /* T-07: the new form's CYCLE line, right after its TRACE line */
            fprintf(f, "CYCLE %llu deadline_ns=%llu wall_ns=%llu done_ns=%llu msgs=%u\n", (unsigned long long)k,
                    (unsigned long long)s->cyc[k].deadline_ns, (unsigned long long)s->cyc[k].wall_ns,
                    (unsigned long long)s->cyc[k].done_ns, s->cyc[k].msgs);
        }
        if (s->sc.plant_2d) {   /* T-17 (R362 item 3): one line per contact record at its tick, the person first; R363:
                                 * none without the full scan's records, the only place y and the heading are kept */
            for (uint32_t id = 0; s->rec2d != NULL && id <= s->sc.n_obstacles; id++) {
                if ((s->met >> id & 1u) != 0 && s->met_tick[id] == k) {
                    char with[16];

                    if (id == 0) {
                        snprintf(with, sizeof with, "person");
                    } else {
                        snprintf(with, sizeof with, "%u", id);
                    }
                    fprintf(f, "CONTACT %llu with=%s x_um=%lld y_um=%lld heading=%u\n", (unsigned long long)k, with,
                            (long long)r->x_um, (long long)s->rec2d[k].y_um, s->rec2d[k].theta);
                }
            }
        } else if (s->contact && s->contact_tick == k) {
            fprintf(f, "CONTACT %llu %lld %lld\n", (unsigned long long)k, (long long)r->x_um,
                    (long long)s->person_um);
        }
        while (ei < s->ntrev && s->trev[ei].tick == k) {
            const struct sim_trev *e = &s->trev[ei];

            ri = sim_print_rejects(s, f, k, ei, ri);   /* T-11b: the REJECTs made before this record */
            if (e->kind == SIM_TR_ACCEPT && s->sc.plant_2d) {   /* T-17: the 2D form, the yaw rate last */
                fprintf(f, "ACCEPT %llu %u %d %d\n", (unsigned long long)k, e->seq, (int)e->v_mm_s,
                        (int)SIM_TREV_ACCEPT_W(e));
                naccept++;
            } else if (e->kind == SIM_TR_ACCEPT) {
                fprintf(f, "ACCEPT %llu %u %d\n", (unsigned long long)k, e->seq, (int)e->v_mm_s);
                naccept++;
            } else if (e->kind == SIM_TR_LOG) {
                if (e->outcome == SIM_LOG_PENDING || e->outcome == SIM_LOG_END || e->done_tick == SIM_TICK_NONE) {
                    fprintf(f, "LOG %llu %u end none\n", (unsigned long long)k, e->bytes);
                } else {
                    fprintf(f, "LOG %llu %u %s %llu\n", (unsigned long long)k, e->bytes,
                            sim_log_outcome_name(e->outcome), (unsigned long long)e->done_tick);
                }
                nlog++;
            } else if (e->kind == SIM_TR_FAULT) {
                if (e->fault == SIM_FAULT_F1) {
                    fprintf(f, "FAULT %llu F1 person_x_mm=%u\n", (unsigned long long)k, e->value);
                } else if (e->fault == SIM_FAULT_F5 && s->sc.allow) {   /* T-11b (R374 item 12) */
                    fprintf(f, "FAULT %llu F5 delay_max=%u\n", (unsigned long long)k, e->value);
                } else if (e->fault == SIM_FAULT_F5) {
                    fprintf(f, "FAULT %llu F5 log_latency_ticks=%u\n", (unsigned long long)k, e->value);
                } else if (e->fault == SIM_FAULT_F4) {
                    fprintf(f, "FAULT %llu F4 at_tick=%u\n", (unsigned long long)k, e->value);
                } else if (e->fault == SIM_FAULT_F6 && e->sent == SIM_F6_END) {   /* T-07 */
                    fprintf(f, "FAULT %llu F6 event=end variant=%c\n", (unsigned long long)k, (char)e->device);
                } else if (e->fault == SIM_FAULT_F6 || e->fault == SIM_FAULT_F7) {   /* T-07 */
                    char tk[16];

                    if (e->value == SIM_TICKS_TO_END) {
                        snprintf(tk, sizeof tk, "none");
                    } else {
                        snprintf(tk, sizeof tk, "%u", e->value);
                    }
                    if (e->fault == SIM_FAULT_F6) {
                        fprintf(f, "FAULT %llu F6 event=onset variant=%c ticks=%s\n", (unsigned long long)k,
                                (char)e->device, tk);
                    } else {
                        fprintf(f, "FAULT %llu F7 priority=%u threads=%u ticks=%s\n", (unsigned long long)k, e->device,
                                e->access, tk);
                    }
                } else if (e->fault == SIM_FAULT_F8) {   /* T-07b (R346 Q-D2): F2's fields under F8's name */
                    fprintf(f, "FAULT %llu F8 signal=SIGKILL pgid=%d sent=%u\n", (unsigned long long)k, (int)e->pgid,
                            e->sent ? 1u : 0u);
                } else {
                    fprintf(f, "FAULT %llu %s signal=%s pgid=%d sent=%u\n", (unsigned long long)k,
                            e->fault == SIM_FAULT_F2 ? "F2" : "F3", e->fault == SIM_FAULT_F2 ? "SIGKILL" : "SIGSTOP",
                            (int)e->pgid, e->sent ? 1u : 0u);
                }
                nfault++;
            } else if (e->kind == SIM_TR_DENIED) {
                fprintf(f, "DENIED %llu device=%s pid=%d type=%s result=%s writer_held=%u\n", (unsigned long long)k,
                        e->device == SIM_DEV_MOTOR ? "motor" : e->device == SIM_DEV_CTL ? "ctl" : "?", (int)e->pgid,
                        e->dtype, sim_errname((int)e->value), e->sent ? 1u : 0u);
            } else if (e->kind == SIM_TR_CLIENT) {   /* T-03c (R115) */
                fprintf(f, "CLIENT %llu device=%s access=%s pid=%d uid=%d gid=%d type=%s\n", (unsigned long long)k,
                        e->device == SIM_DEV_MOTOR ? "motor" : e->device == SIM_DEV_LIDAR ? "lidar" :
                        e->device == SIM_DEV_LOG ? "log" : e->device == SIM_DEV_SCAN ? "scan" : "?",
                        e->access == (SIM_ACC_R | SIM_ACC_W) ? "rw" : e->access == SIM_ACC_W ? "w" :
                        e->access == SIM_ACC_R ? "r" : e->access == 0u ? "none" : "?", (int)e->pgid, (int)e->cuid,
                        (int)e->cgid, e->dtype);   /* R131 #1: a granted connect with neither read nor write: none */
            } else if (e->kind == SIM_TR_OPEN && e->sent) {
                /* R96 #1: a live writer open witnessed with the client's uid/gid/type from the kernel */
                fprintf(f, "WRITER %llu open uid=%d gid=%u type=%s\n", (unsigned long long)k, (int)e->pgid, e->value,
                        e->dtype);
                nwriter++;
            } else {
                fprintf(f, "WRITER %llu %s\n", (unsigned long long)k, e->kind == SIM_TR_OPEN ? "open" : "close");
                nwriter++;
            }
            ei++;
        }
        ri = sim_print_rejects(s, f, k, UINT32_MAX, ri);   /* T-11b: tick k's REJECTs after its last record */
    }
    /* The T-03a form (docs/trace-format.md): log= and fault= after stall=. */
    if (s->cyc != NULL) {   /* T-11b (D8.6 (a), R374 item 2): the new form's SUMMARY, reject_total before lost= */
        char contact[24];

        if (s->contact) {
            snprintf(contact, sizeof contact, "%llu", (unsigned long long)s->contact_tick);
        } else {
            snprintf(contact, sizeof contact, "none");
        }
        fprintf(f, "SUMMARY ticks=%llu trace=%llu accept=%u writer=%u stall=%u log=%u fault=%u contact=%s "
                "max_lateness_ns=%lld reject_total=%llu lost=%llu complete=%d\n", (unsigned long long)s->tick,
                (unsigned long long)(s->tick + 1), naccept, nwriter, si, nlog, nfault, contact,
                (long long)s->max_lateness_ns, (unsigned long long)s->reject_total, (unsigned long long)s->lost,
                sim_complete(s));
    } else   /* R379 item 3: the committed form's chain below keeps its first line byte for byte */
    if (s->contact) {
        fprintf(f, "SUMMARY ticks=%llu trace=%llu accept=%u writer=%u stall=%u log=%u fault=%u contact=%llu "
                "max_lateness_ns=%lld lost=%llu complete=%d\n", (unsigned long long)s->tick,
                (unsigned long long)(s->tick + 1), naccept, nwriter, si, nlog, nfault,
                (unsigned long long)s->contact_tick, (long long)s->max_lateness_ns, (unsigned long long)s->lost,
                sim_complete(s));
    } else {
        fprintf(f, "SUMMARY ticks=%llu trace=%llu accept=%u writer=%u stall=%u log=%u fault=%u contact=none "
                "max_lateness_ns=%lld lost=%llu complete=%d\n", (unsigned long long)s->tick,
                (unsigned long long)(s->tick + 1), naccept, nwriter, si, nlog, nfault, (long long)s->max_lateness_ns,
                (unsigned long long)s->lost, sim_complete(s));
    }
    fprintf(f, "=== CRASHLAB END %s rc=%d\n", sim_section(label, sec, sizeof sec), rc);
}

#endif /* SIM_CORE_H */
