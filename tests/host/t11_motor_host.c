/*
 * T-11 host driver (A4; docs/evidence/T-11/plan.md, Q-P3 and Q-P4; docs/device-contract.md, the sections "new in
 * v5"), used by tests/host/test_t11_motor.py. It runs the core in target/include/sim_core.h tick by tick with a fake
 * wall clock (tick k at k x 10 ms) and drives the motor as simd's handlers do: a contract-5 run's write goes through
 * sim_cmd_precheck5 then sim_cmd_apply5, a contract-4 run's through sim_cmd_precheck then sim_cmd_apply (12 bytes
 * only, as simd reads exactly 12), the run's contract as sim_contract_version gives it. It holds no rule of its own
 * and never runs QNX code. Built with -DT11_V4_ONLY it uses only version 4's functions and prints only version 4's
 * replies, so it builds against an older target/include as well (the contract-4 comparison).
 *
 *   t11_motor_host run SCENARIO ENTRIES [PREFIX]
 *       SCENARIO  a scenario file, read by sim_scenario_parse; a 2D file gets the full scan's records
 *       ENTRIES   lines in tick order, each applied during its tick after that tick's rules:
 *                 "K open", "K close", "K write HEX" (the write's bytes, two hex digits each, 0 to 32 bytes),
 *                 "K status", "K events", "K scan", "K lidar", "K client DEVICE" (a granted read open of motor,
 *                 lidar, log or scan by pid 7, uid 0, gid 0, type probe_t, as simd's witness_open records it)
 *       PREFIX    (not with T11_V4_ONLY) the mount prefix simd would pass the core (struct sim's prefix)
 *     prints first the run's LAUNCH line (sim_print_launch), last the run's trace (sim_print_trace, rc 0) then
 *     prints per entry: "E k open|close OK|BUSY|NOWRITER"; "E k write OK" or "E k write ERRNO REASON" (the errno's
 *     name and the status's last_reject_reason by name), or "E k write NOWRITER"; for "status" the version-2 reply
 *     ("S2 k" and its 17 fields) and, unless T11_V4_ONLY, the version-3 reply ("S3 k" and its 28 fields); for
 *     "events" "V2 k total count struct_version" then "v2 t_ns tick type seq velocity reason" per event and, unless
 *     T11_V4_ONLY, "V3 ..." with "v3 ... yaw_rate reserved"; for "scan" (not T11_V4_ONLY) "N k magic version valid
 *     measured_tick beams reserved bearing0 step r0,..,r32"; for "lidar" "L k magic version valid measured_tick
 *     range reserved"; after the run, a 2D run's "T k y_um heading w r0,..,r32" per tick (its 2D record), then the
 *     trace; last line "X done".
 *   t11_motor_host attached FILE     a parsed scenario: "attached 0|1" (sim_scan_attached), "contract 4|5"
 *   t11_motor_host prefix FILE       each line P -> "P 0|1" (sim_prefix_ok); "-" stands for the empty string
 *   t11_motor_host parse FILE        sim_scenario_parse on the whole file: "OK" or "ERR <reason>"
 */
#include <errno.h>
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "sim_core.h"

#define ENTRY_MAX 20000u
#define FILE_MAX (1u << 20)

static void die(const char *what)
{
    fprintf(stderr, "t11_motor_host: %s\n", what);
    exit(2);
}

static char *slurp(const char *path, size_t *len)
{
    FILE *f = fopen(path, "rb");
    char *buf = malloc(FILE_MAX + 1);
    size_t n;

    if (f == NULL || buf == NULL) {
        die("cannot read a file");
    }
    n = fread(buf, 1, FILE_MAX + 1, f);
    if (ferror(f) || n > FILE_MAX) {
        die("cannot read a file, or it is over 1 MiB");
    }
    fclose(f);
    buf[n] = '\0';
    *len = n;
    return buf;
}

static char *next_line(char *buf, size_t len, size_t *pos)
{
    char *l;

    if (*pos >= len) {
        return NULL;
    }
    l = buf + *pos;
    while (*pos < len && buf[*pos] != '\n') {
        (*pos)++;
    }
    if (*pos < len) {
        buf[(*pos)++] = '\0';
    }
    return l;
}

static const char *reason_name(uint32_t r)
{
    switch (r) {
    case SIM_MOTOR_REASON_NONE:
        return "NONE";
    case SIM_MOTOR_REASON_SIZE:
        return "SIZE";
    case SIM_MOTOR_REASON_MAGIC:
        return "MAGIC";
    case SIM_MOTOR_REASON_VERSION:
        return "VERSION";
    case SIM_MOTOR_REASON_VELOCITY:
        return "VELOCITY";
    case SIM_MOTOR_REASON_SEQ:
        return "SEQ";
    case SIM_MOTOR_REASON_EXPIRED:
        return "EXPIRED";
    case 7u:   /* SIM_MOTOR_REASON_YAW, spelled as its number so the driver builds against version 4's header */
        return "YAW";
    default:
        return "?";
    }
}

struct entry {
    uint64_t tick;
    int op;            /* 0 open, 1 close, 2 write, 3 status, 4 events, 5 scan, 6 lidar, 7 client */
    size_t n;
    unsigned char b[32];
};

static struct entry entries[ENTRY_MAX];

static int hexval(char c)
{
    return c >= '0' && c <= '9' ? c - '0' : c >= 'a' && c <= 'f' ? c - 'a' + 10 : -1;
}

static uint32_t read_entries(const char *path, uint32_t ticks_total)
{
    static const char *ops[] = { "open", "close", "write", "status", "events", "scan", "lidar", "client" };
    size_t len, pos = 0;
    char *buf = slurp(path, &len), *l;
    uint32_t n = 0;
    uint64_t last = 0;

    while ((l = next_line(buf, len, &pos)) != NULL) {
        char *sp, *end, *arg;
        struct entry *e;
        unsigned long long k;
        int op = -1;

        if (*l == '\0') {
            continue;
        }
        if (n >= ENTRY_MAX) {
            die("too many entries");
        }
        e = &entries[n];
        memset(e, 0, sizeof *e);
        errno = 0;
        k = strtoull(l, &end, 10);
        if (errno != 0 || end == l || *end != ' ' || k > ticks_total || k < last) {
            die("an entry's tick is malformed, out of range or out of order");
        }
        e->tick = last = k;
        sp = end + 1;
        arg = strchr(sp, ' ');
        if (arg != NULL) {
            *arg++ = '\0';
        }
        for (int i = 0; i < (int)(sizeof ops / sizeof ops[0]); i++) {
            if (strcmp(sp, ops[i]) == 0) {
                op = i;
            }
        }
        if (op < 0 || (op == 2 || op == 7) != (arg != NULL)) {
            die("an entry is malformed");
        }
        e->op = op;
        if (op == 7) {
            e->n = strcmp(arg, "motor") == 0 ? SIM_DEV_MOTOR : strcmp(arg, "lidar") == 0 ? SIM_DEV_LIDAR :
                   strcmp(arg, "log") == 0 ? SIM_DEV_LOG : strcmp(arg, "scan") == 0 ? 5u : 0u;
            if (e->n == 0) {
                die("a client entry names no device");
            }
        }
        if (op == 2) {
            size_t h = strlen(arg);

            if (h % 2 != 0 || h / 2 > sizeof e->b) {
                die("a write's bytes are malformed");
            }
            for (size_t i = 0; i < h / 2; i++) {
                int hi = hexval(arg[2 * i]), lo = hexval(arg[2 * i + 1]);

                if (hi < 0 || lo < 0) {
                    die("a write's bytes are malformed");
                }
                e->b[i] = (unsigned char)(hi * 16 + lo);
            }
            e->n = h / 2;
        }
        n++;
    }
    free(buf);
    return n;
}

static const char *errname(int r)
{
    return r == ETIMEDOUT ? "ETIMEDOUT" : r == EMSGSIZE ? "EMSGSIZE" : r == EPROTO ? "EPROTO" :
           r == EINVAL ? "EINVAL" : "E?";
}

static void print_status2(uint64_t k, const struct sim_motor_status *t)
{
    printf("S2 %" PRIu64 " %u %d %u %u %u %u %" PRIu64 " %" PRIu64 " %" PRIu64 " %" PRIu64 " %" PRIu64 " %" PRIu64
           " %" PRIu64 " %" PRIu64 " %" PRIu64 " %u %u\n", k, t->struct_version, t->commanded_velocity_mm_s,
           t->last_accepted_seq, t->state, t->writer_connected, t->last_reject_reason, t->accepted, t->rejected,
           t->expired, t->disconnected, t->last_accept_ns, t->last_state_change_ns, t->tick, t->last_accept_tick,
           t->last_state_change_tick, t->last_write_prio, t->mode);
}

static void apply(struct sim *s, const struct entry *e, int v5, uint64_t now)
{
    int r;

    switch (e->op) {
    case 0:
        r = sim_writer_can_open(s, 0);
        if (r == 0) {
            sim_writer_opened(s, now);
        }
        printf("E %" PRIu64 " open %s\n", e->tick, r == 0 ? "OK" : "BUSY");
        return;
    case 1:
        r = s->st.writer_connected;
        if (r) {
            sim_writer_closed(s, now);
        }
        printf("E %" PRIu64 " close %s\n", e->tick, r ? "OK" : "NOWRITER");
        return;
    case 2:
        if (!s->st.writer_connected) {
            printf("E %" PRIu64 " write NOWRITER\n", e->tick);
            return;
        }
#ifndef T11_V4_ONLY
        if (v5) {
            r = sim_cmd_precheck5(s, e->n, now);
            if (r == 0) {
                r = sim_cmd_apply5(s, e->b, e->n, now);
            }
        } else
#endif
        {
            struct sim_motor_cmd c;

            (void)v5;
            r = sim_cmd_precheck(s, e->n, now);
            if (r == 0) {
                memcpy(&c, e->b, sizeof c);
                r = sim_cmd_apply(s, &c, now);
            }
        }
        if (r == 0) {
            printf("E %" PRIu64 " write OK\n", e->tick);
        } else {
            printf("E %" PRIu64 " write %s %s\n", e->tick, errname(r), reason_name(s->st.last_reject_reason));
        }
        return;
    case 3: {
        struct sim_motor_status t;

        sim_status_copy(s, &t);
        print_status2(e->tick, &t);
#ifndef T11_V4_ONLY
        {
            struct sim_motor_status3 u;

            sim_status3_copy(s, &u);
            printf("S3 %" PRIu64 " %u %d %u %u %u %u %" PRIu64 " %" PRIu64 " %" PRIu64 " %" PRIu64 " %" PRIu64
                   " %" PRIu64 " %" PRIu64 " %" PRIu64 " %" PRIu64 " %u %u %d %d %u %u %" PRId64 " %d %u %u %u %u %u\n",
                   e->tick, u.struct_version, u.commanded_velocity_mm_s, u.last_accepted_seq, u.state,
                   u.writer_connected, u.last_reject_reason, u.accepted, u.rejected, u.expired, u.disconnected,
                   u.last_accept_ns, u.last_state_change_ns, u.tick, u.last_accept_tick, u.last_state_change_tick,
                   u.last_write_prio, u.mode, u.cmd_w_mrad_s, u.w, u.heading, u.plant, u.y_um, u.wmax_mrad_s,
                   u.accel_mm_s2, u.brake_mm_s2, u.age_max_ticks, u.yaw_accel_mrad_s2, u.reserved);
        }
#endif
        return;
    }
    case 4: {
        static struct sim_motor_events v;

        sim_events_copy(s, &v);
        printf("V2 %" PRIu64 " %" PRIu64 " %u %u\n", e->tick, v.total, v.count, v.struct_version);
        for (uint32_t i = 0; i < v.count; i++) {
            printf("v2 %" PRIu64 " %" PRIu64 " %u %u %d %u\n", v.ev[i].t_ns, v.ev[i].tick, v.ev[i].type, v.ev[i].seq,
                   v.ev[i].velocity_mm_s, v.ev[i].reason);
        }
#ifndef T11_V4_ONLY
        {
            static struct sim_motor_events3 u;

            sim_events3_copy(s, &u);
            printf("V3 %" PRIu64 " %" PRIu64 " %u %u\n", e->tick, u.total, u.count, u.struct_version);
            for (uint32_t i = 0; i < u.count; i++) {
                printf("v3 %" PRIu64 " %" PRIu64 " %u %u %d %u %d %u\n", u.ev[i].t_ns, u.ev[i].tick, u.ev[i].type,
                       u.ev[i].seq, u.ev[i].velocity_mm_s, u.ev[i].reason, u.ev[i].yaw_rate_mrad_s, u.ev[i].reserved);
            }
        }
#endif
        return;
    }
    case 5: {
#ifndef T11_V4_ONLY
        struct sim_scan_reading n;

        sim_scan_read(s, &n);
        printf("N %" PRIu64 " %u %u %u %" PRIu64 " %u %u %d %d ", e->tick, n.magic, n.version, n.valid,
               n.measured_tick, n.beams, n.reserved, n.bearing0, n.step);
        for (uint32_t i = 0; i < SIM_SCAN_BEAMS; i++) {
            printf("%s%u", i ? "," : "", n.range_mm[i]);
        }
        printf("\n");
#endif
        return;
    }
    case 7:
        sim_client_open(s, (uint32_t)e->n, SIM_ACC_R, 7, 0, 0, "probe_t");
        printf("E %" PRIu64 " client OK\n", e->tick);
        return;
    default: {
        struct sim_lidar_reading l;

        sim_lidar_read(s, &l);
        printf("L %" PRIu64 " %u %u %u %" PRIu64 " %u %u\n", e->tick, l.magic, l.version, l.valid, l.measured_tick,
               l.range_mm, l.reserved);
        return;
    }
    }
}

static int run(const char *scen_path, const char *entries_path, const char *prefix)
{
    static char err[256];
    struct sim_scenario sc;
    static struct sim s;
    struct sim_tick_rec *rec;
    struct sim_tick2d_rec *rec2d = NULL;
    struct sim_trev *trev;
    struct sim_stall *stalls;
    size_t len;
    char *buf = slurp(scen_path, &len);
    uint32_t n, i = 0;
    int v5;

    if (sim_scenario_parse(buf, len, &sc, err, sizeof err) != 0) {
        fprintf(stderr, "t11_motor_host: scenario: %s\n", err);
        return 2;
    }
    free(buf);
    n = read_entries(entries_path, sc.ticks_total);
    rec = calloc((size_t)sc.ticks_total + 1, sizeof *rec);
    trev = calloc(SIM_TREV_CAP, sizeof *trev);
    stalls = calloc(SIM_STALL_CAP, sizeof *stalls);
    if (sc.plant_2d) {
        rec2d = calloc((size_t)sc.ticks_total + 1, sizeof *rec2d);
    }
    if (rec == NULL || trev == NULL || stalls == NULL || (sc.plant_2d && rec2d == NULL)) {
        die("out of memory");
    }
    sim_init(&s, &sc, SIM_MODE_LIVE, rec, trev, SIM_TREV_CAP, stalls, SIM_STALL_CAP, NULL, 0);
    if (rec2d != NULL) {
        sim_full_scan(&s, rec2d);
    }
    v5 = sim_contract_version(&sc) == 5u;
#ifndef T11_V4_ONLY
    s.prefix = prefix;
#else
    (void)prefix;
#endif
    sim_print_launch(stdout, &s);
    sim_start(&s, 0);
    for (;;) {   /* as tests/host/sim_core2d_host.c: a tick's entries after its rules, then the next tick */
        while (i < n && entries[i].tick == s.tick) {
            apply(&s, &entries[i], v5, s.tick * SIM_TICK_NS + 1000u + i);
            i++;
        }
        if (s.tick >= sc.ticks_total) {
            break;
        }
        sim_tick(&s, (s.tick + 1) * SIM_TICK_NS);
    }
    if (i != n) {
        die("entries after the last tick");
    }
    if (rec2d != NULL) {   /* each tick's 2D record: the values its TRACE line holds */
        for (uint64_t k = 0; k <= sc.ticks_total; k++) {
            printf("T %" PRIu64 " %" PRId64 " %" PRIu32 " %" PRId64 " ", k, rec2d[k].y_um, rec2d[k].theta, rec2d[k].w);
            for (uint32_t b = 0; b < SIM_BEAMS; b++) {
                printf("%s%" PRIu32, b ? "," : "", rec2d[k].rep_mm[b]);
            }
            printf("\n");
        }
    }
    sim_print_trace(&s, stdout, "t11", 0);
    printf("X done\n");
    free(rec);
    free(rec2d);
    free(trev);
    free(stalls);
    return 0;
}

int main(int argc, char **argv)
{
    if ((argc == 4 || argc == 5) && strcmp(argv[1], "run") == 0) {
#ifdef T11_V4_ONLY
        if (argc == 5) {
            die("no PREFIX with T11_V4_ONLY");
        }
#endif
        return run(argv[2], argv[3], argc == 5 ? argv[4] : NULL);
    }
#ifndef T11_V4_ONLY
    if (argc == 3 && (strcmp(argv[1], "attached") == 0 || strcmp(argv[1], "parse") == 0)) {
        static char err[256];
        struct sim_scenario sc;
        size_t len;
        char *buf = slurp(argv[2], &len);

        if (sim_scenario_parse(buf, len, &sc, err, sizeof err) != 0) {
            printf("ERR %s\n", err);
            return 0;
        }
        if (strcmp(argv[1], "parse") == 0) {
            printf("OK\n");
        } else {
            printf("attached %d\ncontract %u\n", sim_scan_attached(&sc), sim_contract_version(&sc));
        }
        return 0;
    }
    if (argc == 3 && strcmp(argv[1], "prefix") == 0) {
        size_t len, pos = 0;
        char *buf = slurp(argv[2], &len), *l;

        while ((l = next_line(buf, len, &pos)) != NULL) {
            printf("%s %d\n", l, sim_prefix_ok(strcmp(l, "-") == 0 ? "" : l));
        }
        return 0;
    }
#endif
    die("usage: t11_motor_host run SCENARIO ENTRIES [PREFIX] | attached FILE | prefix FILE | parse FILE");
    return 2;
}
