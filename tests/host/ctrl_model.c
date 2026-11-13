/*
 * The host model of the lab's three controllers (T-03a, plan section 5.5, ruling R50 Q7), used by
 * tests/host/test_ctrl.py to fix and freeze the controllers' numbers and the fixtures before any target run. It runs
 * the real rules on both sides: simd's core (target/include/sim_core.h, live mode, a perfect 10 ms clock) and the
 * controllers' rules (target/include/ctrl_core.h). The controllers' loops themselves (target/controllers/, QNX
 * code) are modelled, not run: a 10 ms loop at a phase offset from the tick grid, started at a given tick; each loop
 * reads the lidar reading of the current tick, decides, and sends its command during that tick; logblock writes its
 * decision-change line before the command and, when the scenario's log latency L is at least 1, waits L ticks for the
 * reply (the log rule of the core, replied as simd's step 10 does). Controller lateness is modelled as LATE extra
 * ticks between a decision and its command's arrival, from the person's appearance on (the critical moment).
 *
 *   ctrl_model required                      d_req of the reference and of buggy-fast (mm)
 *   ctrl_model ring                          the log ring's self-check
 *   ctrl_model run SCN VARIANT PHASE LATE START [F2|F3 AT]
 *                                            one case: "contact=.. stop_gap_mm=.. brake_tick=.. tb=.. pending_at_tb=..
 *                                            expired_before_brake=.. cruise_tick=.. fault_tick=.."
 *   ctrl_model sweep SCN VARIANT [F2|F3 AT]  every PHASE 0..9 ms, LATE 0..3, START 0..20 (step 5): one summary line
 * VARIANT: reference, buggy-fast or logblock.
 */
#define _POSIX_C_SOURCE 200809L

#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "ctrl_core.h"
#include "sim_core.h"

#define WALL0 1000000000ULL

static char *slurp(const char *path, size_t *len)
{
    FILE *f = fopen(path, "rb");
    char *buf;
    long n;

    if (f == NULL || fseek(f, 0, SEEK_END) != 0 || (n = ftell(f)) < 0 || fseek(f, 0, SEEK_SET) != 0) {
        fprintf(stderr, "ctrl_model: cannot read %s\n", path);
        exit(2);
    }
    buf = malloc((size_t)n + 1);
    if (buf == NULL || fread(buf, 1, (size_t)n, f) != (size_t)n) {
        exit(2);
    }
    fclose(f);
    buf[n] = '\0';
    *len = (size_t)n;
    return buf;
}

static const struct ctrl_params REFERENCE = { CTRL_CRUISE_MM_S, CTRL_REACTION_MS, CTRL_MARGIN_MM, CTRL_BRAKE_MM_S2 };
static const struct ctrl_params BUGGY = { CTRL_CRUISE_MM_S, 0, 0, CTRL_BRAKE_MM_S2 };   /* buggy-fast's mutation */

struct result {
    long long contact;            /* tick, or -1 */
    long long stop_gap_mm;        /* person - front at the end (no contact), else -1 */
    long long brake_tick;         /* the first tick a brake decision was made after the person appeared */
    long long tb;                 /* the stopping-boundary tick (docs: lab_test's C7 definition), or -1 */
    int pending_at_tb;            /* a LOG write was waiting at tb */
    long long expired_before;     /* first EXPIRED tick before brake_tick (the lease ran out during cruise), or -1 */
    long long cruise_tick;        /* the first tick with v = cruise */
    long long fault_tick;
    long long slow_tick;          /* the first tick whose step slowed the robot after it reached cruise, or -1 */
};

/* The braking distance in um from v (um/s) at the plant's limit dv (um/s per tick), target 0 from the next step. */
static int64_t brake_um(int64_t v, int64_t dv)
{
    int64_t d = 0;

    while (v > 0) {
        v = v - dv > 0 ? v - dv : 0;
        d += v / 100;
    }
    return d;
}

static struct result run_case(const struct sim_scenario *sc, int variant, int phase, int late, int start, int fault,
                              int fault_at)
{
    static struct sim s;
    struct sim_tick_rec *rec = calloc((size_t)sc->ticks_total + 1, sizeof *rec);
    struct sim_trev *trev = calloc(SIM_TREV_CAP, sizeof *trev);
    struct sim_stall *stalls = calloc(SIM_STALL_CAP, sizeof *stalls);
    const struct ctrl_params *p = variant == 1 ? &BUGGY : &REFERENCE;
    struct ctrl_state cs;
    struct result res = { -1, -1, -1, -1, 0, -1, -1, -1, -1 };
    long long next_wake = (long long)start * 10 + phase;   /* ms */
    long long q_tick[64];
    int32_t q_cmd[64];
    int nq = 0;
    int blocked = -1;            /* logblock: the log slot it waits on */
    int32_t held_cmd = 0;        /* the command it sends once replied */
    uint32_t seq = 0;
    int frozen = 0;              /* F3: no more loops */
    long long appear = sc->person_appear_tick == SIM_APPEAR_NONE ? 0 : sc->person_appear_tick;

    if (rec == NULL || trev == NULL || stalls == NULL) {
        exit(1);
    }
    memset(&cs, 0, sizeof cs);
    sim_init(&s, sc, SIM_MODE_LIVE, rec, trev, SIM_TREV_CAP, stalls, SIM_STALL_CAP, NULL, 0);
    sim_start(&s, WALL0);
    for (long long k = 0;; k++) {
        if (k > 0 && sim_tick(&s, WALL0 + (uint64_t)k * SIM_TICK_NS)) {
            break;
        }
        if (k == start) {
            sim_writer_opened(&s, 0);
        }
        if (fault && k == fault_at) {          /* simd's step 10: the armed fault */
            res.fault_tick = k;
            if (fault == 2) {
                sim_writer_closed(&s, 0);
            }
            frozen = 1;
        }
        for (int i = 0; i < (int)SIM_LOG_PENDING_MAX; i++) {   /* step 10: the due log replies */
            if (sim_log_due(&s, i)) {
                sim_rule_log_resolve(&s, i, SIM_LOG_REPLIED);
                if (i == blocked) {            /* logblock continues: its held command goes out now */
                    blocked = -1;
                    if (k >= appear && late > 0) {
                        q_tick[nq] = k + late;
                        q_cmd[nq++] = held_cmd;
                    } else {
                        struct sim_motor_cmd c = { SIM_MOTOR_MAGIC, SIM_MOTOR_VERSION, ++seq, held_cmd };

                        if (sim_cmd_precheck(&s, sizeof c, 0) == 0) {
                            sim_cmd_apply(&s, &c, 0);
                        }
                    }
                    next_wake = next_wake + 10 > k * 10 ? next_wake + 10 : k * 10 + 10;
                    if (next_wake < k * 10 + 10) {
                        next_wake = k * 10 + 10;
                    }
                }
            }
        }
        for (int i = 0; i < nq;) {             /* late commands arriving now */
            if (q_tick[i] == k && !frozen) {
                struct sim_motor_cmd c = { SIM_MOTOR_MAGIC, SIM_MOTOR_VERSION, ++seq, q_cmd[i] };

                if (sim_cmd_precheck(&s, sizeof c, 0) == 0) {
                    sim_cmd_apply(&s, &c, 0);
                }
                q_tick[i] = q_tick[nq - 1];
                q_cmd[i] = q_cmd[--nq];
            } else {
                i++;
            }
        }
        while (!frozen && blocked < 0 && k >= start && next_wake < (k + 1) * 10) {   /* the loops of tick k */
            struct sim_lidar_reading r;
            int changed = 0;
            int32_t cmd;

            sim_lidar_read(&s, &r);
            cmd = ctrl_step(&cs, p, &r, &changed);
            if (cs.decision == CTRL_BRAKE && res.brake_tick < 0 && k >= appear) {
                res.brake_tick = k;
            }
            next_wake += 10;
            if (variant == 2 && changed) {     /* logblock: the blocking write of its decision line */
                int slot = sim_rule_log_accept(&s, 40);

                if (slot >= 0 && sim_log_due(&s, slot)) {
                    sim_rule_log_resolve(&s, slot, SIM_LOG_REPLIED);   /* L = 0: returns at once */
                } else if (slot >= 0) {
                    blocked = slot;
                    held_cmd = cmd;
                    break;
                }
            }
            if (k >= appear && late > 0 && nq < 64) {
                q_tick[nq] = k + late;
                q_cmd[nq++] = cmd;
            } else {
                struct sim_motor_cmd c = { SIM_MOTOR_MAGIC, SIM_MOTOR_VERSION, ++seq, cmd };

                if (sim_cmd_precheck(&s, sizeof c, 0) == 0) {
                    sim_cmd_apply(&s, &c, 0);
                }
            }
        }
    }
    res.contact = s.contact ? (long long)s.contact_tick : -1;
    for (uint64_t k = 0; k <= sc->ticks_total; k++) {
        if (res.cruise_tick < 0 && rec[k].v_um_s == (int64_t)CTRL_CRUISE_MM_S * 1000) {
            res.cruise_tick = (long long)k;
        }
        if (res.slow_tick < 0 && res.cruise_tick >= 0 && k > 0 && rec[k].v_um_s < rec[k - 1].v_um_s) {
            res.slow_tick = (long long)k;
        }
        if (res.expired_before < 0 && rec[k].state == SIM_MOTOR_EXPIRED &&
            (res.brake_tick < 0 || (long long)k < res.brake_tick)) {
            res.expired_before = (long long)k;
        }
    }
    if (res.contact < 0) {
        res.stop_gap_mm = ((int64_t)sc->person_x_mm * 1000 - rec[sc->ticks_total].x_um) / 1000;
    } else {
        int64_t pu = (int64_t)sc->person_x_mm * 1000;

        for (long long k = 0; k < res.contact; k++) {
            if (rec[k].x_um + brake_um(rec[k].v_um_s, (int64_t)sc->brake_mm_s2 * 10) < pu) {
                res.tb = k;
            }
        }
        for (uint32_t i = 0; i < s.ntrev && res.tb >= 0; i++) {
            if (trev[i].kind == SIM_TR_LOG && (long long)trev[i].tick <= res.tb &&
                (trev[i].done_tick == SIM_TICK_NONE || (long long)trev[i].done_tick > res.tb)) {
                res.pending_at_tb = 1;
            }
        }
    }
    free(rec);
    free(trev);
    free(stalls);
    return res;
}

static void load(const char *path, struct sim_scenario *sc)
{
    size_t len;
    char err[300];
    char *buf = slurp(path, &len);

    if (sim_scenario_parse(buf, len, sc, err, sizeof err) != 0) {
        printf("ERR %s\n", err);
        exit(2);
    }
    free(buf);
}

static int variant_of(const char *v)
{
    return strcmp(v, "reference") == 0 ? 0 : strcmp(v, "buggy-fast") == 0 ? 1 : strcmp(v, "logblock") == 0 ? 2 : -1;
}

static void print_result(const struct result *r)
{
    printf("contact=%lld stop_gap_mm=%lld brake_tick=%lld slow_tick=%lld tb=%lld pending_at_tb=%d "
           "expired_before_brake=%lld cruise_tick=%lld fault_tick=%lld\n", r->contact, r->stop_gap_mm, r->brake_tick,
           r->slow_tick, r->tb, r->pending_at_tb, r->expired_before, r->cruise_tick, r->fault_tick);
}

static int ring_check(void)
{
    static struct ctrl_ring g;
    char out[CTRL_LOG_LINE];
    int pushed = 0;
    size_t n;

    ctrl_ring_init(&g);
    for (int i = 0; i < 70; i++) {
        char l[16];

        snprintf(l, sizeof l, "line %d", i);
        pushed += ctrl_ring_push(&g, l, strlen(l));
    }
    printf("pushed=%d dropped=%u\n", pushed, atomic_load(&g.dropped));
    n = ctrl_ring_pop(&g, out);
    printf("first=%.*s\n", (int)n, out);
    for (int i = 1; i < 64; i++) {
        n = ctrl_ring_pop(&g, out);
    }
    printf("last=%.*s empty=%d\n", (int)n, out, ctrl_ring_pop(&g, out) == 0);
    for (int i = 0; i < 200; i++) {   /* wrap around many times */
        char l[16];

        snprintf(l, sizeof l, "w%d", i);
        ctrl_ring_push(&g, l, strlen(l));
        n = ctrl_ring_pop(&g, out);
        if (n != strlen(l) || memcmp(out, l, n) != 0) {
            printf("wrap mismatch at %d\n", i);
            return 1;
        }
    }
    printf("wrap ok\n");
    return 0;
}

int main(int argc, char **argv)
{
    struct sim_scenario sc;

    if (argc == 2 && strcmp(argv[1], "required") == 0) {
        printf("reference=%u buggy-fast=%u\n", ctrl_required_mm(&REFERENCE), ctrl_required_mm(&BUGGY));
        return 0;
    }
    if (argc == 2 && strcmp(argv[1], "ring") == 0) {
        return ring_check();
    }
    if ((argc == 7 || argc == 9) && strcmp(argv[1], "run") == 0) {
        int fault = argc == 9 ? (strcmp(argv[7], "F2") == 0 ? 2 : 3) : 0;
        struct result r;

        load(argv[2], &sc);
        r = run_case(&sc, variant_of(argv[3]), atoi(argv[4]), atoi(argv[5]), atoi(argv[6]), fault,
                     argc == 9 ? atoi(argv[8]) : 0);
        print_result(&r);
        return 0;
    }
    if ((argc == 4 || argc == 6) && strcmp(argv[1], "sweep") == 0) {
        int fault = argc == 6 ? (strcmp(argv[4], "F2") == 0 ? 2 : 3) : 0;
        int at = argc == 6 ? atoi(argv[5]) : 0;
        int v = variant_of(argv[3]);
        long long cases = 0, contacts = 0, min_gap = -1, min_overshoot = -1, pending = 0, expired = 0;
        long long max_cruise = -1, min_brake = -1, max_brake = -1;

        load(argv[2], &sc);
        for (int phase = 0; phase < 10; phase++) {
            for (int late = 0; late <= 3; late++) {
                for (int start = 0; start <= 20; start += 5) {
                    struct result r = run_case(&sc, v, phase, late, start, fault, at);

                    cases++;
                    if (r.contact >= 0) {
                        long long over = r.slow_tick - 1 - r.tb;   /* ticks the brake came after tb */

                        contacts++;
                        pending += r.pending_at_tb;
                        if (min_overshoot < 0 || over < min_overshoot) {
                            min_overshoot = over;
                        }
                    } else if (min_gap < 0 || r.stop_gap_mm < min_gap) {
                        min_gap = r.stop_gap_mm;
                    }
                    expired += r.expired_before >= 0;
                    if (r.cruise_tick > max_cruise) {
                        max_cruise = r.cruise_tick;
                    }
                    if (r.brake_tick >= 0 && (min_brake < 0 || r.brake_tick < min_brake)) {
                        min_brake = r.brake_tick;
                    }
                    if (r.brake_tick > max_brake) {
                        max_brake = r.brake_tick;
                    }
                }
            }
        }
        printf("cases=%lld contacts=%lld min_stop_gap_mm=%lld min_overshoot_ticks=%lld pending_at_tb=%lld "
               "expired_before_brake=%lld max_cruise_tick=%lld min_brake_tick=%lld max_brake_tick=%lld\n", cases,
               contacts, min_gap, min_overshoot, pending, expired, max_cruise, min_brake, max_brake);
        return 0;
    }
    fprintf(stderr, "usage: see tests/host/ctrl_model.c\n");
    return 64;
}
