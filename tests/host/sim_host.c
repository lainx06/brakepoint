/*
 * Host harness for simd's portable headers (target/include/sim_sha256.h, sim_scenario.h, sim_core.h), used by
 * tests/host/test_sim_core.py. It runs the same per-tick rules simd runs, with a fake wall clock (tick 0 at WALL0,
 * each tick 10 ms after the one before unless `gap` says otherwise), so the rules can be tested on the host; it
 * never runs QNX code.
 *
 *   sim_host sha256 FILE              SHA-256 of FILE, in hex
 *   sim_host scenario FILE            "OK <keys as formatted>" (exit 0) or "ERR <reason>" (exit 2)
 *   sim_host steps FILE               each line "v t dv_acc dv_brk" -> one line with sim_next_velocity()
 *   sim_host deadline FILE            each line "prev_deadline now" -> one line with sim_next_deadline()
 *   sim_host footprint FILE           each line "x_um p_um present" -> "in=<sim_in_footprint> range=<sim_true_range_mm>"
 *   sim_host replay SCENARIO LOG [L]  the section simd would print for a replay (exit = simd's rc; 2 on bad input)
 *   sim_host replay-new SCENARIO LOG [L]
 *                                     T-07: the same replay in the new section form (LAUNCH, CYCLE), with this
 *                                     harness's fake clock as every CYCLE value: deadline_ns = wall_ns = done_ns =
 *                                     the tick's wall time, msgs = 0 (CYCLE lines may differ from a live run's, R253)
 *   sim_host script SCENARIO SCRIPT [replay]
 *                                     motor operations, one per line, each printing one result line:
 *                                     open | close | cmd SEQ V | raw NBYTES | magic SEQ V | version SEQ V |
 *                                     tick [N] | gap MS (one tick, MS ms after the last) | status | events |
 *                                     lidar | trace (the section's trace lines, label "script")
 *                                     T-03a, the log device and faults, as simd does them:
 *                                     log NBYTES (accept a write; with latency 0 it is replied at once) |
 *                                     resolve SLOT replied|lost|unblocked|closed | fault F2|F3 PGID SENT |
 *                                     autoreply on|off (default on: after each tick, every due write is replied,
 *                                     as simd's tick handler does)
 *                                     T-07: newform (the new section form from here on; trace then prints CYCLE lines) |
 *                                     cycle DEADLINE_NS DONE_NS MSGS (the current tick's CYCLE record, as simd hands it
 *                                     to the core after step 10; refused, exit 2, without newform) |
 *                                     f6 (F6 at the current tick: "f6 tick=K on=0|1 hold=0|1 release=0|1", the core's
 *                                     answers simd's lidar and tick handlers read)
 */
#define _POSIX_C_SOURCE 200809L

#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "sim_core.h"
#include "sim_sha256.h"

#define WALL0 1000000000ULL

static char *slurp(const char *path, size_t *len)
{
    FILE *f = fopen(path, "rb");
    char *buf;
    long n;

    if (f == NULL || fseek(f, 0, SEEK_END) != 0 || (n = ftell(f)) < 0 || fseek(f, 0, SEEK_SET) != 0) {
        fprintf(stderr, "sim_host: cannot read %s\n", path);
        exit(2);
    }
    buf = malloc((size_t)n + 1);
    if (buf == NULL || fread(buf, 1, (size_t)n, f) != (size_t)n) {
        fprintf(stderr, "sim_host: cannot read %s\n", path);
        exit(2);
    }
    fclose(f);
    buf[n] = '\0';
    *len = (size_t)n;
    return buf;
}

static const char *base(const char *p)
{
    const char *s = strrchr(p, '/');

    return s ? s + 1 : p;
}

static void load_scenario(const char *path, struct sim_scenario *sc, char sha[65])
{
    size_t len;
    char *buf = slurp(path, &len);
    char err[300];

    sim_sha256_hex(buf, len, sha);
    if (sim_scenario_parse(buf, len, sc, err, sizeof err) != 0) {
        printf("ERR %s\n", err);
        exit(2);
    }
    free(buf);
}

struct run {
    struct sim s;
    struct sim_tick_rec *rec;
    struct sim_trev *trev;
    struct sim_stall *stalls;
};

static void run_init(struct run *r, const struct sim_scenario *sc, uint32_t mode, const struct sim_trev *rp,
                     uint32_t nrp)
{
    r->rec = calloc((size_t)sc->ticks_total + 1, sizeof *r->rec);
    r->trev = calloc(SIM_TREV_CAP, sizeof *r->trev);
    r->stalls = calloc(SIM_STALL_CAP, sizeof *r->stalls);
    if (r->rec == NULL || r->trev == NULL || r->stalls == NULL) {
        exit(1);
    }
    sim_init(&r->s, sc, mode, r->rec, r->trev, SIM_TREV_CAP, r->stalls, SIM_STALL_CAP, rp, nrp);
    sim_start(&r->s, WALL0);
}


static int cmd_replay(int argc, char **argv, int new_form)
{
    struct sim_scenario sc;
    char sha[65];
    char rsha[65];
    char err[300];
    size_t len;
    struct run r;
    uint32_t n = 0;
    const char *label = argc > 4 ? argv[4] : NULL;
    struct sim_trev *rp = calloc(SIM_REPLAY_MAX_ENTRIES, sizeof *rp);
    char *buf;

    load_scenario(argv[2], &sc, sha);
    buf = slurp(argv[3], &len);
    sim_sha256_hex(buf, len, rsha);
    if (rp == NULL || sim_replay_parse(buf, len, sc.ticks_total, rp, SIM_REPLAY_MAX_ENTRIES, &n, err, sizeof err)) {
        printf("ERR %s\n", err);
        return 2;
    }
    run_init(&r, &sc, SIM_MODE_REPLAY, rp, n);
    if (new_form) {   /* T-07: tick 0's record now, then one per tick, each with the fake clock's time */
        struct sim_cycle_rec *cyc = calloc((size_t)sc.ticks_total + 1, sizeof *cyc);

        if (cyc == NULL) {
            exit(1);
        }
        sim_new_form(&r.s, cyc);
        sim_cycle_done(&r.s, r.s.last_wall_ns, r.s.last_wall_ns, 0);
    }
    for (int over = 0; !over;) {
        over = sim_tick(&r.s, r.s.last_wall_ns + SIM_TICK_NS);
        if (new_form && r.s.tick <= sc.ticks_total) {
            sim_cycle_done(&r.s, r.s.last_wall_ns, r.s.last_wall_ns, 0);
        }
    }
    sim_print_head(stdout, label, sha, base(argv[2]), &sc, SIM_MODE_REPLAY, rsha, base(argv[3]), n);
    if (new_form) {
        sim_print_launch(stdout, &r.s);
    }
    if (r.s.replay_failed) {
        fprintf(stderr, "sim_host: %s\n", r.s.replay_err);
    }
    sim_print_trace(&r.s, stdout, label, sim_exit_code(&r.s));
    return sim_exit_code(&r.s);
}

static void print_status(const struct sim *s)
{
    struct sim_motor_status st;

    sim_status_copy(s, &st);
    printf("status version=%u state=%s v=%d seq=%u writer=%u reason=%u accepted=%llu rejected=%llu expired=%llu "
           "disconnected=%llu accept_ns=%llu change_ns=%llu tick=%llu accept_tick=%llu change_tick=%llu prio=%u "
           "mode=%u\n", st.struct_version, sim_state_name(st.state), st.commanded_velocity_mm_s, st.last_accepted_seq,
           st.writer_connected, st.last_reject_reason, (unsigned long long)st.accepted,
           (unsigned long long)st.rejected, (unsigned long long)st.expired, (unsigned long long)st.disconnected,
           (unsigned long long)st.last_accept_ns, (unsigned long long)st.last_state_change_ns,
           (unsigned long long)st.tick, (unsigned long long)st.last_accept_tick,
           (unsigned long long)st.last_state_change_tick, st.last_write_prio, st.mode);
}

static void print_events(const struct sim *s)
{
    static struct sim_motor_events e;

    sim_events_copy(s, &e);
    printf("events total=%llu count=%u version=%u", (unsigned long long)e.total, e.count, e.struct_version);
    for (uint32_t i = 0; i < e.count; i++) {
        printf(" %u:%llu:%u:%d:%u", e.ev[i].type, (unsigned long long)e.ev[i].tick, e.ev[i].seq,
               e.ev[i].velocity_mm_s, e.ev[i].reason);
    }
    printf("\n");
}

/* simd's step 10 (docs/scenario-format.md): reply to every log write due now. */
static void reply_due(struct sim *s, int autoreply)
{
    for (int i = 0; autoreply && i < (int)SIM_LOG_PENDING_MAX; i++) {
        if (sim_log_due(s, i)) {
            sim_rule_log_resolve(s, i, SIM_LOG_REPLIED);
        }
    }
}

static int outcome_of(const char *name)
{
    static const char *const n[] = { "replied", "lost", "unblocked", "closed" };
    static const int v[] = { SIM_LOG_REPLIED, SIM_LOG_LOST, SIM_LOG_UNBLOCKED, SIM_LOG_CLOSED };

    for (int i = 0; i < 4; i++) {
        if (strcmp(name, n[i]) == 0) {
            return v[i];
        }
    }
    return -1;
}

static int cmd_script(int argc, char **argv)
{
    struct sim_scenario sc;
    char sha[65];
    size_t len;
    struct run r;
    char *buf;
    char *save = NULL;
    uint32_t mode = argc > 4 && strcmp(argv[4], "replay") == 0 ? SIM_MODE_REPLAY : SIM_MODE_LIVE;
    int autoreply = 1;

    load_scenario(argv[2], &sc, sha);
    buf = slurp(argv[3], &len);
    run_init(&r, &sc, mode, NULL, 0);
    for (char *l = strtok_r(buf, "\n", &save); l != NULL; l = strtok_r(NULL, "\n", &save)) {
        uint64_t now = r.s.last_wall_ns + 1000000u;   /* 1 ms into the current tick */
        unsigned a = 0;
        int b = 0;
        int c = 0;
        int rc;
        char w[16];
        char w2[24];

        if (strcmp(l, "open") == 0) {
            rc = sim_writer_can_open(&r.s, 0);
            if (rc == 0) {
                sim_writer_opened(&r.s, now);
            }
            printf("open %s\n", sim_errname(rc));
        } else if (sscanf(l, "open_as %d %d %23s", &b, &c, w2) == 3) {
            /* R96 #1: a writer open that also records the client's uid/gid/type (as simd does from the kernel) */
            rc = sim_writer_can_open(&r.s, 0);
            if (rc == 0) {
                sim_writer_opened(&r.s, now);
                sim_writer_client(&r.s, b, c, w2);
            }
            printf("open %s\n", sim_errname(rc));
        } else if (strncmp(l, "client ", 7) == 0) {
            /* T-03c (R115): `client DEVICE ACCESS PID UID GID TYPE` (ACCESS r, w, rw, or none for a connect with neither,
             * as a stat, R131 #1; another word is recorded as SIM_ACC_R | 4, an access no open has, so its printing can
             * be tested), an open simd granted, with the client as the kernel
             * reports it (simd's witness_open). The #ifdef lets this harness build against a core from before T-03c (the
             * red/green record), which records no CLIENT line: there the op is read and nothing is recorded. */
            char dev[8], acc[8], ty[24];
            int pid, uid, gid;

            if (sscanf(l, "client %7s %7s %d %d %d %23s", dev, acc, &pid, &uid, &gid, ty) != 6) {
                printf("ERR client usage\n");
                return 2;
            }
#ifdef SIM_TR_HAS_CLIENT
            sim_client_open(&r.s, strcmp(dev, "motor") == 0 ? SIM_DEV_MOTOR : strcmp(dev, "lidar") == 0 ? SIM_DEV_LIDAR :
                            SIM_DEV_LOG, strcmp(acc, "rw") == 0 ? (SIM_ACC_R | SIM_ACC_W) : strcmp(acc, "w") == 0 ?
                            SIM_ACC_W : strcmp(acc, "r") == 0 ? SIM_ACC_R : strcmp(acc, "none") == 0 ? 0u : 4u, pid, uid,
                            gid, ty);
#endif
            printf("client %s %s pid=%d uid=%d gid=%d type=%s\n", dev, acc, pid, uid, gid, ty);
        } else if (sscanf(l, "open_anon %d %d", &b, &c) == 2) {
            /* R99 #1: a writer open witnessed with NO security type (the sim image, --secpol=no). sim_writer_client
             * with an empty type records no witness, so the WRITER stays plain (the T-02 format). */
            rc = sim_writer_can_open(&r.s, 0);
            if (rc == 0) {
                sim_writer_opened(&r.s, now);
                sim_writer_client(&r.s, b, c, "");
            }
            printf("open %s\n", sim_errname(rc));
        } else if (strcmp(l, "close") == 0) {
            sim_writer_closed(&r.s, now);
            printf("close\n");
        } else if (sscanf(l, "cmd %u %d", &a, &b) == 2 || sscanf(l, "magic %u %d", &a, &b) == 2 ||
                   sscanf(l, "version %u %d", &a, &b) == 2) {
            struct sim_motor_cmd c = { SIM_MOTOR_MAGIC, SIM_MOTOR_VERSION, a, b };

            if (l[0] == 'm') {
                c.magic = 0x1234;
            } else if (l[0] == 'v') {
                c.version = 2;
            }
            rc = sim_cmd_precheck(&r.s, sizeof c, now);
            if (rc == 0) {
                rc = sim_cmd_apply(&r.s, &c, now);
            }
            printf("%s %s\n", l, sim_errname(rc));
        } else if (sscanf(l, "raw %u", &a) == 1) {
            rc = sim_cmd_precheck(&r.s, a, now);
            printf("%s %s\n", l, sim_errname(rc));
        } else if (strncmp(l, "tick", 4) == 0) {
            unsigned k = sscanf(l, "tick %u", &a) == 1 ? a : 1;

            for (unsigned i = 0; i < k && !r.s.done; i++) {
                sim_tick(&r.s, r.s.last_wall_ns + SIM_TICK_NS);
                reply_due(&r.s, autoreply);
            }
            printf("tick now=%llu\n", (unsigned long long)r.s.tick);
        } else if (sscanf(l, "gap %u", &a) == 1) {
            sim_tick(&r.s, r.s.last_wall_ns + (uint64_t)a * 1000000u);
            reply_due(&r.s, autoreply);
            printf("gap now=%llu\n", (unsigned long long)r.s.tick);
        } else if (sscanf(l, "log %u", &a) == 1) {
            int slot = sim_rule_log_accept(&r.s, a);

            if (slot < 0) {
                printf("log %u EAGAIN\n", a);
            } else {
                if (sim_log_due(&r.s, slot)) {   /* latency 0: replied from the write handler */
                    sim_rule_log_resolve(&r.s, slot, SIM_LOG_REPLIED);
                }
                printf("log %u slot=%d waiting=%u\n", a, slot, r.s.nlogw);
            }
        } else if (sscanf(l, "resolve %u %15s", &a, w) == 2 && outcome_of(w) > 0) {
            sim_rule_log_resolve(&r.s, (int)a, (uint32_t)outcome_of(w));
            printf("resolve %u %s waiting=%u\n", a, w, r.s.nlogw);
        } else if (sscanf(l, "fault %15s %d %u", w, &b, &a) == 3 && (strcmp(w, "F2") == 0 || strcmp(w, "F3") == 0)) {
            sim_rule_fault(&r.s, w[1] == '2' ? SIM_FAULT_F2 : SIM_FAULT_F3, b, a, 0);
            printf("fault %s\n", w);
        } else if (sscanf(l, "denied %d %23s %d %u", &b, w2, &c, &a) == 4) {   /* T-03b: a refused F4 open */
            /* T-03c (R117): `denied PID TYPE ERRNO HELD [motor|ctl]`, the device refused (motor if not given). The
             * #ifdef lets this harness also build against a core from before T-03c (the red/green record), whose
             * DENIED line has no device: there the device word is read and not passed. */
            char dev[8] = "motor";

            if (sscanf(l, "denied %*d %*23s %*d %*u %7s", dev) == 1 && strcmp(dev, "motor") != 0 &&
                strcmp(dev, "ctl") != 0) {
                printf("ERR denied device %s\n", dev);
                return 2;
            }
#ifdef SIM_DEV_MOTOR
            sim_rule_denied(&r.s, b, w2, c, a, strcmp(dev, "ctl") == 0 ? SIM_DEV_CTL : SIM_DEV_MOTOR);
#else
            sim_rule_denied(&r.s, b, w2, c, a);
#endif
            printf("denied pid=%d type=%s result=%d writer_held=%u device=%s\n", b, w2, c, a, dev);
        } else if (sscanf(l, "autoreply %15s", w) == 1) {
            autoreply = strcmp(w, "on") == 0;
            printf("autoreply %s\n", autoreply ? "on" : "off");
        } else if (strcmp(l, "newform") == 0) {   /* T-07 */
            struct sim_cycle_rec *cyc = calloc((size_t)sc.ticks_total + 1, sizeof *cyc);

            if (cyc == NULL) {
                exit(1);
            }
            sim_new_form(&r.s, cyc);
        } else if (strncmp(l, "cycle ", 6) == 0) {   /* T-07 */
            unsigned long long d = 0;
            unsigned long long dn = 0;
            unsigned m = 0;

            if (r.s.cyc == NULL || sscanf(l, "cycle %llu %llu %u", &d, &dn, &m) != 3) {
                printf("refused op: %s\n", l);
                return 2;
            }
            sim_cycle_done(&r.s, (uint64_t)d, (uint64_t)dn, (uint32_t)m);
        } else if (strcmp(l, "f6") == 0) {   /* T-07 */
            printf("f6 tick=%llu on=%d hold=%d release=%d\n", (unsigned long long)r.s.tick,
                   sim_f6_on(&r.s.sc, r.s.tick), sim_f6_hold(&r.s), sim_f6_release_now(&r.s));
        } else if (strcmp(l, "trace") == 0) {
            sim_print_trace(&r.s, stdout, "script", sim_exit_code(&r.s));
        } else if (strcmp(l, "status") == 0) {
            print_status(&r.s);
        } else if (strcmp(l, "events") == 0) {
            print_events(&r.s);
        } else if (strcmp(l, "lidar") == 0) {
            struct sim_lidar_reading lr;

            sim_lidar_read(&r.s, &lr);
            printf("lidar magic=0x%04x version=%u valid=%u measured_tick=%llu range_mm=%u\n", lr.magic, lr.version,
                   lr.valid, (unsigned long long)lr.measured_tick, lr.range_mm);
        } else {
            printf("unknown op: %s\n", l);
            return 2;
        }
    }
    return 0;
}

static int cmd_steps(const char *path)
{
    size_t len;
    char *buf = slurp(path, &len);
    char *save = NULL;

    for (char *l = strtok_r(buf, "\n", &save); l != NULL; l = strtok_r(NULL, "\n", &save)) {
        long long v, t, a, b;

        if (sscanf(l, "%lld %lld %lld %lld", &v, &t, &a, &b) != 4) {
            return 2;
        }
        printf("%lld\n", (long long)sim_next_velocity(v, t, a, b));
    }
    return 0;
}

int main(int argc, char **argv)
{
    if (argc == 3 && strcmp(argv[1], "sha256") == 0) {
        size_t len;
        char *buf = slurp(argv[2], &len);
        char hex[65];

        sim_sha256_hex(buf, len, hex);
        printf("%s\n", hex);
        return 0;
    }
    if (argc == 3 && strcmp(argv[1], "scenario") == 0) {
        struct sim_scenario sc;
        char sha[65];
        char keys[SIM_SCENARIO_LINE_MAX];   /* T-07: room for both v5 groups */

        load_scenario(argv[2], &sc, sha);
        sim_scenario_format(&sc, keys, sizeof keys);
        printf("OK %s\n", keys);
        return 0;
    }
    if (argc == 3 && strcmp(argv[1], "steps") == 0) {
        return cmd_steps(argv[2]);
    }
    if (argc == 3 && strcmp(argv[1], "deadline") == 0) {
        size_t len;
        char *buf = slurp(argv[2], &len);
        char *save = NULL;

        for (char *l = strtok_r(buf, "\n", &save); l != NULL; l = strtok_r(NULL, "\n", &save)) {
            unsigned long long a, b;

            if (sscanf(l, "%llu %llu", &a, &b) != 2) {
                return 2;
            }
            printf("%llu\n", (unsigned long long)sim_next_deadline(a, b));
        }
        return 0;
    }
    if (argc == 3 && strcmp(argv[1], "footprint") == 0) {   /* T-02 B-T02-05: the footprint and range edges */
        size_t len;
        char *buf = slurp(argv[2], &len);
        char *save = NULL;

        for (char *l = strtok_r(buf, "\n", &save); l != NULL; l = strtok_r(NULL, "\n", &save)) {
            long long x, pp;
            int present;

            if (sscanf(l, "%lld %lld %d", &x, &pp, &present) != 3) {
                return 2;
            }
            printf("in=%d range=%u\n", sim_in_footprint(x, pp), sim_true_range_mm(present, x, pp));
        }
        return 0;
    }
    if ((argc == 4 || argc == 5) && strcmp(argv[1], "replay") == 0) {
        return cmd_replay(argc, argv, 0);
    }
    if ((argc == 4 || argc == 5) && strcmp(argv[1], "replay-new") == 0) {   /* T-07 */
        return cmd_replay(argc, argv, 1);
    }
    if ((argc == 4 || argc == 5) && strcmp(argv[1], "script") == 0) {
        return cmd_script(argc, argv);
    }
    fprintf(stderr, "usage: see the header of tests/host/sim_host.c\n");
    return 64;
}
