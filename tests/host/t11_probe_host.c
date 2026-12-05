/*
 * T-11 step 4 host shim (tests/host/test_t11_probes.py; tests/host/t11_probe_shim.h): answers a lab test program's
 * device calls on the host from the core of target/include/sim_core.h, run with a fake clock (tick k at k x 10 ms;
 * each device call moves the clock 1 us, each nanosleep by its interval, and the core's ticks follow the clock). The
 * motor's write path and replies are the core's, called as target/sim/simd.c's handlers call them (a contract-5
 * run: sim_cmd_precheck5 then sim_cmd_apply5; a contract-4 run: sim_cmd_precheck then sim_cmd_apply on 12 bytes). What
 * simd's handlers decide themselves is written here from docs/device-contract.md, and the test says so: a second
 * writer EBUSY; read() on the motor ENOSYS; write() on a read-only fd EBADF; the version-3 DCMDs ENOTTY in a
 * contract-4 run; a devctl buffer smaller than the reply EINVAL; an unknown devctl ENOTTY; no /dev/sim/scan unless
 * sim_scan_attached (ENOENT); the scan opened for writing EPERM, read with fewer than 160 bytes EMSGSIZE. After the
 * run's last tick every device call fails with EBADF (simd has ended). No CLIENT or WRITER identity is recorded.
 *
 * Environment: T11_PROBE_SCENARIO (the scenario file) and T11_PROBE_TRACE (where the run's trace is written when the
 * program exits: the ticks left are run first; a writer still open is closed first, as the program's exit closes it).
 * The trace's last line is "SHIM exit_tick=<the tick the program exited during> ended=<0|1>".
 */
#define T11_PROBE_HOST_IMPL
#include <stdarg.h>
#include <stdlib.h>

#include "t11_probe_shim.h"
#include "sim_core.h"

#define FD_MOTOR_W 100
#define FD_MOTOR_R 101
#define FD_SCAN 102
#define CALL_NS 1000u

static struct sim S;
static struct sim_scenario sc;
static uint64_t now;          /* the fake clock, ns */
static int writer_open, scan_open, v5;
static const char *trace_path;

static void die(const char *what)
{
    fprintf(stderr, "t11_probe_host: %s\n", what);
    exit(2);
}

static int ended(void)
{
    return S.tick >= sc.ticks_total;
}

/* Move the clock by ns; the core runs every tick whose start the clock passes, up to the run's last. */
static void advance(uint64_t ns)
{
    now += ns;
    while (!ended() && (S.tick + 1u) * SIM_TICK_NS <= now) {
        sim_tick(&S, (S.tick + 1u) * SIM_TICK_NS);
    }
}

static int fail(int e)
{
    errno = e;
    return -1;
}

static void finish(void)
{
    uint64_t exit_tick = S.tick;
    int was_ended = ended();
    FILE *f;

    if (!was_ended && writer_open) {
        sim_writer_closed(&S, now);
    }
    while (!ended()) {
        sim_tick(&S, (S.tick + 1u) * SIM_TICK_NS);
    }
    f = fopen(trace_path, "w");
    if (f == NULL) {
        die("cannot write T11_PROBE_TRACE");
    }
    sim_print_trace(&S, f, "t11probe", 0);
    fprintf(f, "SHIM exit_tick=%llu ended=%d\n", (unsigned long long)exit_tick, was_ended);
    fclose(f);
}

__attribute__((constructor)) static void start(void)
{
    static char err[256];
    const char *path = getenv("T11_PROBE_SCENARIO");
    struct sim_tick_rec *rec;
    struct sim_trev *trev;
    struct sim_stall *stalls;
    char *buf = malloc(1u << 20);
    size_t len;
    FILE *f;

    trace_path = getenv("T11_PROBE_TRACE");
    if (path == NULL || trace_path == NULL || buf == NULL) {
        die("T11_PROBE_SCENARIO and T11_PROBE_TRACE must be set");
    }
    f = fopen(path, "rb");
    if (f == NULL) {
        die("cannot read T11_PROBE_SCENARIO");
    }
    len = fread(buf, 1, (1u << 20) - 1u, f);
    fclose(f);
    if (sim_scenario_parse(buf, len, &sc, err, sizeof err) != 0) {
        fprintf(stderr, "t11_probe_host: scenario: %s\n", err);
        exit(2);
    }
    free(buf);
    rec = calloc((size_t)sc.ticks_total + 1, sizeof *rec);
    trev = calloc(SIM_TREV_CAP, sizeof *trev);
    stalls = calloc(SIM_STALL_CAP, sizeof *stalls);
    if (rec == NULL || trev == NULL || stalls == NULL) {
        die("out of memory");
    }
    sim_init(&S, &sc, SIM_MODE_LIVE, rec, trev, SIM_TREV_CAP, stalls, SIM_STALL_CAP, NULL, 0);
    if (sc.plant_2d) {
        struct sim_tick2d_rec *rec2d = calloc((size_t)sc.ticks_total + 1, sizeof *rec2d);

        if (rec2d == NULL) {
            die("out of memory");
        }
        sim_full_scan(&S, rec2d);
    }
    v5 = sim_contract_version(&sc) == 5u;
    sim_start(&S, 0);
    if (atexit(finish) != 0) {
        die("atexit");
    }
}

int shim_open(const char *path, int flags, ...)
{
    int wr = (flags & O_ACCMODE) != O_RDONLY;

    advance(CALL_NS);
    if (ended()) {
        return fail(ENOENT);
    }
    if (strcmp(path, SIM_MOTOR_PATH) == 0) {
        if (!wr) {
            return FD_MOTOR_R;
        }
        if (writer_open || sim_writer_can_open(&S, 0) != 0) {
            return fail(EBUSY);
        }
        sim_writer_opened(&S, now);
        writer_open = 1;
        return FD_MOTOR_W;
    }
    if (strcmp(path, SIM_SCAN_PATH) == 0 && sim_scan_attached(&sc)) {
        if (wr) {
            return fail(EPERM);
        }
        if (scan_open) {
            die("one scan fd at a time");
        }
        scan_open = 1;
        return FD_SCAN;
    }
    return fail(ENOENT);
}

ssize_t shim_read(int fd, void *buf, size_t n)
{
    struct sim_scan_reading r;

    advance(CALL_NS);
    if (ended()) {
        return fail(EBADF);
    }
    if (fd == FD_MOTOR_W || fd == FD_MOTOR_R) {
        return fail(ENOSYS);
    }
    if (fd != FD_SCAN || !scan_open) {
        return fail(EBADF);
    }
    if (n < sizeof r) {
        return fail(EMSGSIZE);
    }
    sim_scan_read(&S, &r);
    memcpy(buf, &r, sizeof r);
    return (ssize_t)sizeof r;
}

ssize_t shim_write(int fd, const void *buf, size_t n)
{
    int r;

    advance(CALL_NS);
    if (ended()) {
        return fail(EBADF);
    }
    if (fd != FD_MOTOR_W || !writer_open) {
        return fail(EBADF);
    }
    if (v5) {
        r = sim_cmd_precheck5(&S, n, now);
        if (r == 0) {
            r = sim_cmd_apply5(&S, buf, n, now);
        }
    } else {
        struct sim_motor_cmd c;

        r = sim_cmd_precheck(&S, n, now);
        if (r == 0) {
            memcpy(&c, buf, sizeof c);
            r = sim_cmd_apply(&S, &c, now);
        }
    }
    return r != 0 ? fail(r) : (ssize_t)n;
}

int shim_close(int fd)
{
    advance(CALL_NS);
    if (fd == FD_MOTOR_W && writer_open) {
        if (!ended()) {
            sim_writer_closed(&S, now);
        }
        writer_open = 0;
    } else if (fd == FD_SCAN) {
        scan_open = 0;
    }
    return 0;
}

int shim_devctl(int fd, int dcmd, void *data, size_t n, int *info)
{
    static struct sim_motor_status st2;
    static struct sim_motor_events ev2;
    static struct sim_motor_status3 st3;
    static struct sim_motor_events3 ev3;
    const void *reply;
    size_t size;

    (void)info;
    advance(CALL_NS);
    if (ended()) {
        return EBADF;
    }
    if (fd == FD_SCAN && scan_open) {
        return ENOTTY;
    }
    if (fd != FD_MOTOR_W && fd != FD_MOTOR_R) {
        return EBADF;
    }
    switch (dcmd) {
    case DCMD_SIM_MOTOR_STATUS:
        sim_status_copy(&S, &st2);
        reply = &st2;
        size = sizeof st2;
        break;
    case DCMD_SIM_MOTOR_EVENTS:
        sim_events_copy(&S, &ev2);
        reply = &ev2;
        size = sizeof ev2;
        break;
    case DCMD_SIM_MOTOR_STATUS3:
        if (!v5) {
            return ENOTTY;
        }
        sim_status3_copy(&S, &st3);
        reply = &st3;
        size = sizeof st3;
        break;
    case DCMD_SIM_MOTOR_EVENTS3:
        if (!v5) {
            return ENOTTY;
        }
        sim_events3_copy(&S, &ev3);
        reply = &ev3;
        size = sizeof ev3;
        break;
    default:
        return ENOTTY;
    }
    if (n < size) {
        return EINVAL;
    }
    memcpy(data, reply, size);
    return EOK;
}

int shim_nanosleep(const struct timespec *req, struct timespec *rem)
{
    (void)rem;
    advance((uint64_t)req->tv_sec * 1000000000u + (uint64_t)req->tv_nsec);
    return 0;
}
