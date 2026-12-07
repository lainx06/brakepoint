/*
 * T-11b host driver (docs/evidence/T-11b/plan.md sections 1 and 6; R374 item 8): the generator and an allowance
 * file's schedule as simd's core computes them (target/include/sim_allow.h and sim_core.h), for
 * tests/host/test_t11b_gen.py and test_t11b_allow.py to compare with tests/host/sim_model.py's, which is written from
 * the documents apart from the C. It holds no rule of its own and never runs QNX code.
 *
 *   t11b_host splitmix STATE I        SplitMix64's I-th output (I from 1) from STATE: "0x<16 hex digits> <decimal>"
 *   t11b_host draws FILE              each line "SEED STREAM I LO HI" of FILE: the stream's I-th value in LO .. HI
 *   t11b_host sched SCENARIO N        an allowance file through the core's rules (refused: "ERR <reason>", exit 2):
 *       "d d_1 .. d_N"                each write's delay, from the core's log rule (N writes accepted during tick 0,
 *                                     each freed at once as unblocked, so none waits)
 *       "eagain d"                    with 32 writes waiting, the 33rd refused (EAGAIN), one freed, the next accepted
 *                                     write's delay (it must be write 33's: a refused write takes no n)
 *       "L L_0 .. L_T"                each tick's applied lidar age, from a run of ticks 0 .. ticks_total with no
 *                                     client (the core's age after each tick's sample rule)
 *       "age_max A"                   the version-3 status's age_max_ticks at the run's end
 *       "rep k valid rep_tick range"  per tick, the TRACE record's reported reading (for the edge cases)
 *   t11b_host head SCENARIO           the section's first lines for SCENARIO as simd prints them (sim_print_head, live)
 *   t11b_host live SCENARIO SCRIPT CAP
 *       A live run in the new form (as tests/host/sim_section2d_host.c: the fake clock, CYCLE, a 2D file's full scan)
 *       with a REJECT buffer of CAP records handed in (0: none; simd: SIM_REJECT_CAP, simd's own), printed as simd
 *       prints it (T-11b step 4, A5). SCRIPT's
 *       lines, "K OP ARGS" with K nondecreasing (or "end": after the last tick), are applied during tick K after the
 *       tick's rules (and the log replies due, as simd's on_tick), each as simd's handler does it with the core's own
 *       calls in simd's order, then its wrapper's note (sim_reject_note_*); only the resource manager's parts are
 *       stood in for (the ocb check, resmgr_msgget, the reply):
 *         open                          a writer open (sim_writer_can_open, sim_writer_opened)
 *         close                         the writer's close (sim_writer_closed)
 *         motor PID N MAGIC VER SEQ V W a write of N bytes on the writer (motor_write: the precheck, the command, the
 *                                       apply; contract 5's path in a contract-5 run); without a writer EBADF
 *         motoreio PID N                a write whose precheck passes and whose resmgr_msgget comes up short: EIO
 *         log PID N                     a log write of N bytes (log_write: EINVAL, EMSGSIZE, EAGAIN, or accepted and
 *                                       replied at its due tick)
 *         logbadf PID N                 a log write refused EBADF (iofunc_write_verify: not open for writing)
 *         lidar PID N | scan PID N      a read of N bytes (lidar_read, scan_read: EMSGSIZE when short; a full-size
 *                                       read during F6 is held, as simd holds it, and never replied here)
 *         flood PID COUNT N             COUNT lidar reads of N bytes
 *         denied PID | client PID       a refused motor open (sim_rule_denied) | a lidar open (sim_client_open)
 *       Exit: the run's rc (sim_exit_code), or 2 on bad input.
 */
#define _POSIX_C_SOURCE 200809L

#include <errno.h>
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "sim_allow.h"
#include "sim_core.h"
#include "sim_sha256.h"

#define WALL0 1000000000ULL
#define LIVE_LINES_MAX 20000u

static void die(const char *what)
{
    fprintf(stderr, "t11b_host: %s\n", what);
    exit(2);
}

static char *slurp(const char *path, size_t *len)
{
    FILE *f = fopen(path, "rb");
    char *buf;
    long n;

    if (f == NULL || fseek(f, 0, SEEK_END) != 0 || (n = ftell(f)) < 0 || fseek(f, 0, SEEK_SET) != 0) {
        die("cannot read a file");
    }
    buf = malloc((size_t)n + 1);
    if (buf == NULL || fread(buf, 1, (size_t)n, f) != (size_t)n) {
        die("cannot read a file");
    }
    fclose(f);
    buf[n] = '\0';
    *len = (size_t)n;
    return buf;
}

static unsigned long long num(const char *s, unsigned long long hi)
{
    char *end;
    unsigned long long v;

    errno = 0;
    v = strtoull(s, &end, 10);
    if (errno != 0 || end == s || *end != '\0' || s[0] == '-' || v > hi) {
        die("a number is malformed or out of range");
    }
    return v;
}

static int cmd_draws(const char *path)
{
    size_t len;
    char *buf = slurp(path, &len);
    char *save = NULL;

    for (char *l = strtok_r(buf, "\n", &save); l != NULL; l = strtok_r(NULL, "\n", &save)) {
        char *f[5];
        int nf = 0;
        char *fs = NULL;

        for (char *t = strtok_r(l, " ", &fs); t != NULL && nf < 5; t = strtok_r(NULL, " ", &fs)) {
            f[nf++] = t;
        }
        if (nf != 5) {
            die("a draws line is not SEED STREAM I LO HI");
        }
        uint32_t lo = (uint32_t)num(f[3], UINT32_MAX);
        uint32_t hi = (uint32_t)num(f[4], UINT32_MAX);

        if (lo > hi) {
            die("a draws line has LO above HI");
        }
        printf("%" PRIu32 "\n", sim_draw((uint32_t)num(f[0], UINT32_MAX), (uint32_t)num(f[1], UINT32_MAX),
                                         num(f[2], UINT64_MAX), lo, hi));
    }
    free(buf);
    return 0;
}

struct run {
    struct sim s;
    struct sim_tick_rec *rec;
    struct sim_trev *trev;
    struct sim_stall *stalls;
};

static void run_start(struct run *r, const struct sim_scenario *sc)
{
    r->rec = calloc((size_t)sc->ticks_total + 1, sizeof *r->rec);
    r->trev = calloc(SIM_TREV_CAP, sizeof *r->trev);
    r->stalls = calloc(SIM_STALL_CAP, sizeof *r->stalls);
    if (r->rec == NULL || r->trev == NULL || r->stalls == NULL) {
        die("out of memory");
    }
    sim_init(&r->s, sc, SIM_MODE_LIVE, r->rec, r->trev, SIM_TREV_CAP, r->stalls, SIM_STALL_CAP, NULL, 0);
    sim_start(&r->s, WALL0);
}

static void run_free(struct run *r)
{
    free(r->rec);
    free(r->trev);
    free(r->stalls);
}

static int cmd_sched(const char *path, uint32_t nwrites)
{
    static struct run r;
    static struct run q;
    struct sim_scenario sc;
    struct sim_motor_status3 st;
    char err[300];
    size_t len;
    char *buf = slurp(path, &len);
    int slots[SIM_LOG_PENDING_MAX];
    int slot;

    if (sim_scenario_parse(buf, len, &sc, err, sizeof err) != 0) {
        printf("ERR %s\n", err);
        return 2;
    }
    free(buf);

    run_start(&r, &sc);   /* the delays: N writes during tick 0, each freed once its delay is read */
    printf("d");
    for (uint32_t n = 1; n <= nwrites; n++) {
        slot = sim_rule_log_accept(&r.s, 1);
        if (slot < 0) {
            die("a write was refused");
        }
        printf(" %" PRIu64, r.s.logw[slot].due - r.s.tick);
        sim_rule_log_resolve(&r.s, slot, SIM_LOG_UNBLOCKED);
    }
    printf("\n");
    run_free(&r);

    run_start(&q, &sc);   /* a refused write takes no n */
    for (uint32_t i = 0; i < SIM_LOG_PENDING_MAX; i++) {
        slots[i] = sim_rule_log_accept(&q.s, 1);
        if (slots[i] < 0) {
            die("one of the first 32 writes was refused");
        }
    }
    if (sim_rule_log_accept(&q.s, 1) >= 0) {
        die("the 33rd waiting write was accepted");
    }
    sim_rule_log_resolve(&q.s, slots[0], SIM_LOG_UNBLOCKED);
    slot = sim_rule_log_accept(&q.s, 1);
    if (slot < 0) {
        die("the write after a freed slot was refused");
    }
    printf("eagain %" PRIu64 "\n", q.s.logw[slot].due - q.s.tick);
    run_free(&q);

    run_start(&r, &sc);   /* the ages: a run with no client, the core's age after each tick's sample rule */
    printf("L %" PRIu32, r.s.age);
    while (r.s.tick < sc.ticks_total) {
        sim_tick(&r.s, r.s.last_wall_ns + SIM_TICK_NS);
        printf(" %" PRIu32, r.s.age);
    }
    printf("\n");
    sim_status3_copy(&r.s, &st);
    printf("age_max %" PRIu32 "\n", st.age_max_ticks);
    for (uint64_t k = 0; k <= sc.ticks_total; k++) {
        printf("rep %" PRIu64 " %u %" PRIu64 " %u\n", k, (unsigned)r.rec[k].rep_valid, (uint64_t)r.rec[k].rep_tick,
               r.rec[k].range_rep_mm);
    }
    run_free(&r);
    return 0;
}

static int cmd_head(const char *path)
{
    static struct sim_scenario sc;
    char sha[65];
    char err[300];
    size_t len;
    char *buf = slurp(path, &len);
    const char *name = strrchr(path, '/');

    sim_sha256_hex(buf, len, sha);
    if (sim_scenario_parse(buf, len, &sc, err, sizeof err) != 0) {
        printf("ERR %s\n", err);
        return 2;
    }
    free(buf);
    sim_print_head(stdout, NULL, sha, name != NULL ? name + 1 : path, &sc, SIM_MODE_LIVE, NULL, NULL, 0);
    return 0;
}

/* One SCRIPT line during the current tick, as simd's handler and its wrapper (T-11b) do it. */
static void live_op(struct sim *s, char **f, int nf)
{
    uint64_t now = s->last_wall_ns;
    int32_t pid = nf > 2 ? (int32_t)num(f[2], INT32_MAX) : 0;
    size_t n = nf > 3 ? (size_t)num(f[3], 1000000) : 0;
    int status;

    if (strcmp(f[1], "open") == 0 && nf == 2) {
        if (sim_writer_can_open(s, 0) == 0) {
            sim_writer_opened(s, now);
        }
    } else if (strcmp(f[1], "close") == 0 && nf == 2) {
        if (s->st.writer_connected) {
            sim_writer_closed(s, now);
        }
    } else if (strcmp(f[1], "motor") == 0 && nf == 9) {
        uint64_t before = s->st.rejected;
        struct sim_motor_cmd2 c2 = { (uint16_t)num(f[4], UINT16_MAX), (uint16_t)num(f[5], UINT16_MAX),
                                     (uint32_t)num(f[6], UINT32_MAX), 0, 0 };
        unsigned char buf[sizeof c2];

        c2.velocity_mm_s = (int32_t)strtol(f[7], NULL, 10);
        c2.yaw_rate_mrad_s = (int32_t)strtol(f[8], NULL, 10);
        memcpy(buf, &c2, sizeof c2);   /* a 12-byte command is the first 12 bytes: magic, version, seq, velocity */
        if (!s->st.writer_connected) {
            status = EBADF;
        } else if (sim_contract_version(&s->sc) == 5u) {
            status = sim_cmd_precheck5(s, n, now);
            if (status == 0) {
                status = sim_cmd_apply5(s, buf, n, now);
            }
        } else {
            struct sim_motor_cmd c;

            status = sim_cmd_precheck(s, n, now);
            if (status == 0) {
                memcpy(&c, buf, sizeof c);
                status = sim_cmd_apply(s, &c, now);
            }
        }
        sim_reject_note_motor(s, before, pid, n);
    } else if (strcmp(f[1], "motoreio") == 0 && nf == 4) {
        uint64_t before = s->st.rejected;

        status = sim_contract_version(&s->sc) == 5u ? sim_cmd_precheck5(s, n, now) : sim_cmd_precheck(s, n, now);
        if (status == 0) {
            status = EIO;
        }
        sim_reject_note_motor(s, before, pid, n);
    } else if (strcmp(f[1], "log") == 0 && nf == 4) {
        if (n == 0) {
            status = EINVAL;
        } else if (n > SIM_LOG_MAX_BYTES) {
            status = EMSGSIZE;
        } else {
            int slot = sim_rule_log_accept(s, (uint32_t)n);

            status = slot < 0 ? EAGAIN : 0;
            if (slot >= 0 && sim_log_due(s, slot)) {
                sim_rule_log_resolve(s, slot, SIM_LOG_REPLIED);
            }
        }
        sim_reject_note_log(s, status, pid, n);
    } else if (strcmp(f[1], "logbadf") == 0 && nf == 4) {
        sim_reject_note_log(s, EBADF, pid, n);
    } else if ((strcmp(f[1], "lidar") == 0 || strcmp(f[1], "scan") == 0) && nf == 4) {
        int scan = f[1][0] == 's';
        size_t full = scan ? sizeof(struct sim_scan_reading) : sizeof(struct sim_lidar_reading);

        status = n >= full && sim_f6_hold(s) ? EAGAIN : n < full ? EMSGSIZE : 0;
        sim_reject_note_read(s, scan ? SIM_DEV_SCAN : SIM_DEV_LIDAR, status, pid, n);
    } else if (strcmp(f[1], "flood") == 0 && nf == 5) {
        uint32_t count = (uint32_t)num(f[3], 1000000);
        size_t bytes = (size_t)num(f[4], 1000000);

        for (uint32_t i = 0; i < count; i++) {
            sim_reject_note_read(s, SIM_DEV_LIDAR, bytes < sizeof(struct sim_lidar_reading) ? EMSGSIZE : 0, pid,
                                 bytes);
        }
    } else if (strcmp(f[1], "denied") == 0 && nf == 3) {
        sim_rule_denied(s, pid, "t11b_t", EPERM, s->st.writer_connected, SIM_DEV_MOTOR);
    } else if (strcmp(f[1], "client") == 0 && nf == 3) {
        sim_client_open(s, SIM_DEV_LIDAR, SIM_ACC_R, pid, 0, 0, "t11b_t");
    } else {
        die("a script line is not one of the ops");
    }
}

static void live_reply_due(struct sim *s)
{
    for (int i = 0; i < (int)SIM_LOG_PENDING_MAX; i++) {
        if (sim_log_due(s, i)) {
            sim_rule_log_resolve(s, i, SIM_LOG_REPLIED);
        }
    }
}

static int cmd_live(const char *path, const char *script, uint32_t cap)
{
    static struct sim s;
    static struct sim_scenario sc;
    char sha[65];
    char err[300];
    size_t len;
    char *buf = slurp(path, &len);
    const char *name = strrchr(path, '/');
    struct sim_tick_rec *rec;
    struct sim_tick2d_rec *rec2d = NULL;
    struct sim_trev *trev;
    struct sim_stall *stalls;
    struct sim_cycle_rec *cyc;
    struct sim_reject_rec *rej = NULL;
    static char *fields[LIVE_LINES_MAX][10];
    static int nfields[LIVE_LINES_MAX];
    static uint64_t ticks[LIVE_LINES_MAX];   /* UINT64_MAX: "end" */
    char *sbuf, *save = NULL;
    uint32_t nl = 0, i = 0;

    sim_sha256_hex(buf, len, sha);
    if (sim_scenario_parse(buf, len, &sc, err, sizeof err) != 0) {
        printf("ERR %s\n", err);
        return 2;
    }
    free(buf);
    rec = calloc((size_t)sc.ticks_total + 1, sizeof *rec);
    trev = calloc(SIM_TREV_CAP, sizeof *trev);
    stalls = calloc(SIM_STALL_CAP, sizeof *stalls);
    cyc = calloc((size_t)sc.ticks_total + 1, sizeof *cyc);
    rec2d = sc.plant_2d ? calloc((size_t)sc.ticks_total + 1, sizeof *rec2d) : NULL;
    rej = cap > 0 ? calloc(cap, sizeof *rej) : NULL;
    if (rec == NULL || trev == NULL || stalls == NULL || cyc == NULL || (sc.plant_2d && rec2d == NULL) ||
        (cap > 0 && rej == NULL)) {
        die("out of memory");
    }
    sim_init(&s, &sc, SIM_MODE_LIVE, rec, trev, SIM_TREV_CAP, stalls, SIM_STALL_CAP, NULL, 0);
    sim_new_form(&s, cyc);
    sim_reject_buffer(&s, rej, cap);
    if (sc.plant_2d) {
        sim_full_scan(&s, rec2d);
    }
    sim_start(&s, WALL0);
    sim_cycle_done(&s, s.last_wall_ns, s.last_wall_ns, 0);
    sbuf = slurp(script, &len);
    for (char *l = strtok_r(sbuf, "\n", &save); l != NULL; l = strtok_r(NULL, "\n", &save)) {
        char *fs = NULL;
        int nf = 0;

        if (nl == LIVE_LINES_MAX) {
            die("too many script lines");
        }
        for (char *t = strtok_r(l, " ", &fs); t != NULL && nf < 10; t = strtok_r(NULL, " ", &fs)) {
            fields[nl][nf++] = t;
        }
        if (nf < 2) {
            die("a script line has no op");
        }
        ticks[nl] = strcmp(fields[nl][0], "end") == 0 ? UINT64_MAX : num(fields[nl][0], sc.ticks_total);
        if (nl > 0 && ticks[nl] < ticks[nl - 1]) {
            die("a script line is out of tick order");
        }
        nfields[nl++] = nf;
    }
    for (;;) {
        while (i < nl && ticks[i] == s.tick) {
            live_op(&s, fields[i], nfields[i]);
            i++;
        }
        if (s.tick >= sc.ticks_total) {
            break;
        }
        sim_tick(&s, s.last_wall_ns + SIM_TICK_NS);
        live_reply_due(&s);
        sim_cycle_done(&s, s.last_wall_ns, s.last_wall_ns, 0);
    }
    for (; i < nl && ticks[i] == UINT64_MAX; i++) {   /* after the run's end */
        live_op(&s, fields[i], nfields[i]);
    }
    if (i != nl) {
        die("a script line was not applied");
    }
    sim_print_head(stdout, NULL, sha, name != NULL ? name + 1 : path, &sc, SIM_MODE_LIVE, NULL, NULL, 0);
    sim_print_launch(stdout, &s);
    sim_print_trace(&s, stdout, NULL, sim_exit_code(&s));
    return sim_exit_code(&s);
}

int main(int argc, char **argv)
{
    if (argc == 4 && strcmp(argv[1], "splitmix") == 0) {
        uint64_t x = sim_splitmix(num(argv[2], UINT64_MAX), num(argv[3], UINT64_MAX));

        printf("0x%016" PRIX64 " %" PRIu64 "\n", x, x);
        return 0;
    }
    if (argc == 3 && strcmp(argv[1], "draws") == 0) {
        return cmd_draws(argv[2]);
    }
    if (argc == 4 && strcmp(argv[1], "sched") == 0) {
        return cmd_sched(argv[2], (uint32_t)num(argv[3], 100000));
    }
    if (argc == 3 && strcmp(argv[1], "head") == 0) {
        return cmd_head(argv[2]);
    }
    if (argc == 5 && strcmp(argv[1], "live") == 0) {
        return cmd_live(argv[2], argv[3],
                        strcmp(argv[4], "simd") == 0 ? SIM_REJECT_CAP : (uint32_t)num(argv[4], 1000000));
    }
    fprintf(stderr, "usage: t11b_host splitmix STATE I | draws FILE | sched SCENARIO N | head SCENARIO | "
            "live SCENARIO SCRIPT CAP\n");
    return 2;
}
