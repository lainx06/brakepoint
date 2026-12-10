/*
 * T-12b host driver (docs/evidence/T-12b/plan.md section 4, "New host rows"; plan step 7): one live run of a scenario
 * file through the core in target/include/sim_core.h, printed as simd prints it, for the host-made calibration rows
 * of checker-v8's K5 (and, at their plan steps, K6 and K8). It is tests/host/sim_section2d_host.c (T-17's driver,
 * eefcd69, which stays as it is) with the entries those rows need, each through the core's own function, as simd
 * calls it. It holds no plant rule and no printer of its own; it never runs QNX code.
 *
 *   sim_section_t12b_host section SCENARIO ENTRIES [LABEL]
 *       SCENARIO  a scenario file, read by sim_scenario_parse (refused: "ERR <reason>", exit 2, as sim_host)
 *       ENTRIES   lines in tick order, each applied during its tick after that tick's rules (as sim_model.run):
 *                 "K open" (a motor open with no witness, as sim_section2d_host's), "K open UID GID TYPE" (the
 *                 same open, then sim_writer_client: the witness simd records with a security policy in force),
 *                 "K close", "K accept SEQ V W" (V mm/s, W mrad/s, through sim_rule_cmd_apply_yaw), "K fault
 *                 F2|F3|F8 PGID SENT" (through sim_rule_fault) and "K denied PID TYPE RESULT" (through
 *                 sim_rule_denied: a refused motor open by PID of security type TYPE with RESULT EPERM or EBUSY,
 *                 writer_held as the motor holds it), and for K6 "K client PID DEVICE ACCESS UID GID TYPE" (through
 *                 sim_client_open: an open simd granted, DEVICE motor, lidar, log or scan, ACCESS r, w, rw or none)
 *                 and "K reject DEVICE PID REASON SEQ BYTES" (through sim_rule_reject_note: a message refused for
 *                 its content or size, REASON as docs/trace-format.md's REJECT names it for the device)
 *       LABEL     the section label (default none: the section is "simd")
 *     TYPE is 1 to 23 of a-z, 0-9 and _. The REJECT records go to a buffer of SIM_REJECT_CAP, as simd's. A 2D file
 *     runs with the full scan's records (sim_full_scan), as simd gives them to every 2D run. The clock is fake: tick k
 *     at WALL0 + k x 10 ms, and each CYCLE record's deadline and done time are the tick's wall time with msgs 0.
 *     Exit: the run's rc (sim_exit_code), or 2 on bad input.
 */
#define _POSIX_C_SOURCE 200809L

#include <errno.h>
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "sim_core.h"
#include "sim_sha256.h"

#define WALL0 1000000000ULL
#define ENTRY_MAX 200000u

struct entry {
    uint64_t tick;
    int op;                 /* 0 open, 1 close, 2 accept, 3 fault, 4 denied, 5 client, 6 reject */
    uint32_t seq;
    int32_t v;
    int32_t w;
    uint32_t fault;         /* SIM_FAULT_F2, F3 or F8 */
    int32_t pgid;           /* fault: the process group; denied: the pid; open with a witness: the uid */
    uint32_t sent;          /* fault: sent; open: 1 with a witness */
    int32_t gid;            /* open with a witness: the gid */
    int result;             /* denied: the errno */
    uint32_t device;        /* client, reject: SIM_DEV_* */
    uint32_t access;        /* client: SIM_ACC_R and/or SIM_ACC_W */
    uint32_t reason;        /* reject: the reason's code */
    uint32_t bytes;         /* reject */
    char type[SIM_DENIED_TYPE_MAX];   /* open with a witness, denied: the security type */
};

static struct entry entries[ENTRY_MAX];

static void die(const char *what)
{
    fprintf(stderr, "sim_section_t12b_host: %s\n", what);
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

static const char *base(const char *p)
{
    const char *s = strrchr(p, '/');

    return s ? s + 1 : p;
}

static long long num(const char *s, long long lo, long long hi)
{
    char *end;
    long long v;

    errno = 0;
    v = strtoll(s, &end, 10);
    if (errno != 0 || end == s || *end != '\0' || v < lo || v > hi) {
        die("a number is malformed or out of range");
    }
    return v;
}

static void type_of(char *dst, const char *t)
{
    size_t n = strlen(t);

    if (n == 0 || n >= SIM_DENIED_TYPE_MAX || strspn(t, "abcdefghijklmnopqrstuvwxyz0123456789_") != n) {
        die("a type is malformed");
    }
    memcpy(dst, t, n + 1);
}

static uint32_t device_of(const char *d)
{
    if (strcmp(d, "motor") == 0) {
        return SIM_DEV_MOTOR;
    }
    if (strcmp(d, "lidar") == 0) {
        return SIM_DEV_LIDAR;
    }
    if (strcmp(d, "log") == 0) {
        return SIM_DEV_LOG;
    }
    if (strcmp(d, "scan") == 0) {
        return SIM_DEV_SCAN;
    }
    die("a device is not motor, lidar, log or scan");
    return 0;
}

static uint32_t reason_of(uint32_t device, const char *r)
{
    static const struct { uint32_t device; const char *name; uint32_t code; } names[] = {
        { SIM_DEV_MOTOR, "SIZE", SIM_MOTOR_REASON_SIZE }, { SIM_DEV_MOTOR, "MAGIC", SIM_MOTOR_REASON_MAGIC },
        { SIM_DEV_MOTOR, "VERSION", SIM_MOTOR_REASON_VERSION },
        { SIM_DEV_MOTOR, "VELOCITY", SIM_MOTOR_REASON_VELOCITY }, { SIM_DEV_MOTOR, "SEQ", SIM_MOTOR_REASON_SEQ },
        { SIM_DEV_MOTOR, "EXPIRED", SIM_MOTOR_REASON_EXPIRED }, { SIM_DEV_MOTOR, "YAW", SIM_MOTOR_REASON_YAW },
        { SIM_DEV_LOG, "SIZE", SIM_REJ_LOG_SIZE }, { SIM_DEV_LOG, "EMPTY", SIM_REJ_LOG_EMPTY },
        { SIM_DEV_LIDAR, "SHORT", SIM_REJ_SHORT }, { SIM_DEV_SCAN, "SHORT", SIM_REJ_SHORT },
    };

    for (size_t i = 0; i < sizeof names / sizeof names[0]; i++) {
        if (names[i].device == device && strcmp(names[i].name, r) == 0) {
            return names[i].code;
        }
    }
    die("a reason is not one of the device's");
    return 0;
}

static uint32_t read_entries(const char *path, uint32_t ticks_total)
{
    size_t len;
    char *buf = slurp(path, &len);
    char *save = NULL;
    uint32_t n = 0;
    uint64_t last = 0;

    for (char *l = strtok_r(buf, "\n", &save); l != NULL; l = strtok_r(NULL, "\n", &save)) {
        char *f[8];
        int nf = 0;
        char *fs = NULL;
        struct entry *e;

        for (char *t = strtok_r(l, " ", &fs); t != NULL; t = strtok_r(NULL, " ", &fs)) {
            if (nf == 8) {
                die("an entry has more than 8 fields");
            }
            f[nf++] = t;
        }
        if (nf == 0) {
            continue;
        }
        if (n >= ENTRY_MAX) {
            die("too many entries");
        }
        e = &entries[n];
        memset(e, 0, sizeof *e);
        e->tick = (uint64_t)num(f[0], 0, ticks_total);
        if (e->tick < last) {
            die("entries out of tick order");
        }
        last = e->tick;
        if (nf == 2 && strcmp(f[1], "open") == 0) {
            e->op = 0;
        } else if (nf == 5 && strcmp(f[1], "open") == 0) {
            e->op = 0;
            e->sent = 1;
            e->pgid = (int32_t)num(f[2], 0, INT32_MAX);
            e->gid = (int32_t)num(f[3], 0, INT32_MAX);
            type_of(e->type, f[4]);
        } else if (nf == 2 && strcmp(f[1], "close") == 0) {
            e->op = 1;
        } else if (nf == 5 && strcmp(f[1], "accept") == 0) {
            e->op = 2;
            e->seq = (uint32_t)num(f[2], 0, UINT32_MAX);
            e->v = (int32_t)num(f[3], INT32_MIN, INT32_MAX);
            e->w = (int32_t)num(f[4], INT32_MIN, INT32_MAX);
        } else if (nf == 5 && strcmp(f[1], "fault") == 0 &&
                   (strcmp(f[2], "F2") == 0 || strcmp(f[2], "F3") == 0 || strcmp(f[2], "F8") == 0)) {
            e->op = 3;
            e->fault = f[2][1] == '2' ? SIM_FAULT_F2 : f[2][1] == '3' ? SIM_FAULT_F3 : SIM_FAULT_F8;
            e->pgid = (int32_t)num(f[3], 2, INT32_MAX);
            e->sent = (uint32_t)num(f[4], 0, 1);
        } else if (nf == 5 && strcmp(f[1], "denied") == 0) {
            e->op = 4;
            e->pgid = (int32_t)num(f[2], 1, INT32_MAX);
            type_of(e->type, f[3]);
            if (strcmp(f[4], "EPERM") == 0) {
                e->result = EPERM;
            } else if (strcmp(f[4], "EBUSY") == 0) {
                e->result = EBUSY;
            } else {
                die("a result is not EPERM or EBUSY");
            }
        } else if (nf == 8 && strcmp(f[1], "client") == 0) {
            e->op = 5;
            e->pgid = (int32_t)num(f[2], 1, INT32_MAX);
            e->device = device_of(f[3]);
            e->access = strcmp(f[4], "rw") == 0 ? (SIM_ACC_R | SIM_ACC_W) : strcmp(f[4], "w") == 0 ? SIM_ACC_W :
                        strcmp(f[4], "r") == 0 ? SIM_ACC_R : strcmp(f[4], "none") == 0 ? 0u : 4u;
            if (e->access == 4u) {
                die("an access is not r, w, rw or none");
            }
            e->sent = (uint32_t)num(f[5], 0, INT32_MAX);
            e->gid = (int32_t)num(f[6], 0, INT32_MAX);
            type_of(e->type, f[7]);
        } else if (nf == 7 && strcmp(f[1], "reject") == 0) {
            e->op = 6;
            e->device = device_of(f[2]);
            e->pgid = (int32_t)num(f[3], 1, INT32_MAX);
            e->reason = reason_of(e->device, f[4]);
            e->seq = (uint32_t)num(f[5], 0, UINT32_MAX);
            e->bytes = (uint32_t)num(f[6], 0, UINT32_MAX);
        } else {
            die("an entry is malformed");
        }
        n++;
    }
    free(buf);
    return n;
}

static void apply(struct sim *s, const struct entry *e)
{
    struct sim_motor_cmd c = { SIM_MOTOR_MAGIC, SIM_MOTOR_VERSION, e->seq, e->v };

    switch (e->op) {
    case 0:
        if (sim_writer_can_open(s, 0) == 0) {
            sim_rule_writer_opened(s);
            if (e->sent) {
                sim_writer_client(s, e->pgid, e->gid, e->type);
            }
        }
        return;
    case 1:
        if (s->st.writer_connected) {
            sim_rule_writer_closed(s);
        }
        return;
    case 2:
        if (s->st.writer_connected && sim_rule_cmd_precheck(s, sizeof c) == 0) {
            (void)sim_rule_cmd_apply_yaw(s, &c, e->w);
        }
        return;
    case 3:
        sim_rule_fault(s, e->fault, e->pgid, e->sent, 0);
        return;
    case 5:
        sim_client_open(s, e->device, e->access, e->pgid, (int32_t)e->sent, e->gid, e->type);
        return;
    case 6:
        sim_rule_reject_note(s, e->device, e->pgid, e->reason, e->seq, e->bytes);
        return;
    default:
        sim_rule_denied(s, e->pgid, e->type, e->result, s->st.writer_connected, SIM_DEV_MOTOR);
        return;
    }
}

int main(int argc, char **argv)
{
    static struct sim s;
    struct sim_scenario sc;
    char sha[65];
    char err[300];
    size_t len;
    char *buf;
    const char *label = argc == 5 ? argv[4] : NULL;
    struct sim_tick_rec *rec;
    struct sim_tick2d_rec *rec2d = NULL;
    struct sim_trev *trev;
    struct sim_stall *stalls;
    struct sim_cycle_rec *cyc;
    struct sim_reject_rec *rej;
    uint32_t n, i = 0;

    if ((argc != 4 && argc != 5) || strcmp(argv[1], "section") != 0) {
        fprintf(stderr, "usage: sim_section_t12b_host section SCENARIO ENTRIES [LABEL]\n");
        return 2;
    }
    buf = slurp(argv[2], &len);
    sim_sha256_hex(buf, len, sha);
    if (sim_scenario_parse(buf, len, &sc, err, sizeof err) != 0) {
        printf("ERR %s\n", err);
        return 2;
    }
    free(buf);
    n = read_entries(argv[3], sc.ticks_total);
    rec = calloc((size_t)sc.ticks_total + 1, sizeof *rec);
    trev = calloc(SIM_TREV_CAP, sizeof *trev);
    stalls = calloc(SIM_STALL_CAP, sizeof *stalls);
    cyc = calloc((size_t)sc.ticks_total + 1, sizeof *cyc);
    rej = calloc(SIM_REJECT_CAP, sizeof *rej);
    if (sc.plant_2d) {
        rec2d = calloc((size_t)sc.ticks_total + 1, sizeof *rec2d);
    }
    if (rec == NULL || trev == NULL || stalls == NULL || cyc == NULL || rej == NULL ||
        (sc.plant_2d && rec2d == NULL)) {
        die("out of memory");
    }
    sim_init(&s, &sc, SIM_MODE_LIVE, rec, trev, SIM_TREV_CAP, stalls, SIM_STALL_CAP, NULL, 0);
    sim_new_form(&s, cyc);
    sim_reject_buffer(&s, rej, SIM_REJECT_CAP);   /* as simd: every run */
    if (sc.plant_2d) {
        sim_full_scan(&s, rec2d);
    }
    sim_start(&s, WALL0);
    sim_cycle_done(&s, s.last_wall_ns, s.last_wall_ns, 0);
    for (;;) {
        while (i < n && entries[i].tick == s.tick) {
            apply(&s, &entries[i++]);
        }
        if (s.tick >= sc.ticks_total) {
            break;
        }
        sim_tick(&s, s.last_wall_ns + SIM_TICK_NS);
        sim_cycle_done(&s, s.last_wall_ns, s.last_wall_ns, 0);
    }
    if (i != n) {
        die("entries after the last tick");
    }
    sim_print_head(stdout, label, sha, base(argv[2]), &sc, SIM_MODE_LIVE, NULL, NULL, 0);
    sim_print_launch(stdout, &s);
    sim_print_trace(&s, stdout, label, sim_exit_code(&s));
    free(rec);
    free(rec2d);
    free(trev);
    free(stalls);
    free(cyc);
    free(rej);
    return sim_exit_code(&s);
}
