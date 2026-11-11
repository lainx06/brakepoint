/*
 * simd: the simulated world (T-02). One QNX process that runs the plant on deterministic ticks and owns
 * /dev/sim/motor and /dev/sim/lidar (contract version 2, docs/device-contract.md). It replaces T-01's standalone
 * sim_motor (R31b); the motor's handlers are carried over from target/motor/sim_motor.c (our own code), with the rules
 * moved into target/include/sim_core.h so the host can test them.
 *
 *   simd --scenario FILE [--replay ACCEPT_LOG] [--label L]
 *
 * Prints, between "=== CRASHLAB BEGIN simd[.L]" and "=== CRASHLAB END simd[.L] rc=N": the scenario's SHA-256 and
 * keys as parsed (and the accept log's, when replaying) at start, then, after the last tick, the plant trace
 * (docs/trace-format.md). Exit codes: 0 complete, 1 a system call failed, 2 bad arguments or input, 3 records lost,
 * 4 a replay entry was refused.
 *
 * Design (R31a-R31c):
 *   - one dispatch thread at SCHED_FIFO 40, no locks, no handler blocks, and no I/O between tick 0 and the end of
 *     the last tick (the trace is kept in memory and printed afterwards);
 *   - the channel is created with _NTO_CHF_FIXED_PRIORITY (a client's message never changes the thread's priority)
 *     plus _NTO_CHF_UNBLOCK and _NTO_CHF_DISCONNECT, which the resource-manager layer needs (dispatch_create_channel
 *     docs); it is not private, since clients in other processes connect to it (T-01 M2 lesson);
 *   - a one-shot CLOCK_MONOTONIC timer with an absolute expiry sends a priority-40 pulse to simd's own channel; each
 *     pulse is one tick (sim_tick), and each tick re-arms the timer for the previous deadline + 10 ms, or now + 10 ms
 *     if that has passed (R33b, sim_next_deadline; timer_settime docs: TIMER_ABSTIME, zero interval = no repeat).
 *     So at most one tick pulse is outstanding and a stall is never followed by a catch-up burst. A late pulse makes
 *     a tick late, never different. Wall time is recorded, never decided on;
 *   - recording freezes after the last tick (R33d, in sim_core.h): closing the devices at the end records nothing;
 *   - in replay mode the accept log's entries go through the same core functions a live open, write and close use,
 *     and any open with write access gets EBUSY.
 */
#include <errno.h>
#include <pthread.h>
#include <sched.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/dispatch.h>
#include <sys/iofunc.h>
#include <sys/neutrino.h>
#include <time.h>
#include <unistd.h>

#include "sim_core.h"
#include "sim_sha256.h"

#define SIMD_PRIO 40
#define SIMD_CHANNEL_FLAGS (_NTO_CHF_FIXED_PRIORITY | _NTO_CHF_UNBLOCK | _NTO_CHF_DISCONNECT)

static resmgr_connect_funcs_t motor_connect_funcs;
static resmgr_io_funcs_t motor_io_funcs;
static iofunc_attr_t motor_attr;
static resmgr_connect_funcs_t lidar_connect_funcs;
static resmgr_io_funcs_t lidar_io_funcs;
static iofunc_attr_t lidar_attr;

/* All state; touched only from the dispatch thread. */
static struct sim S;
static iofunc_ocb_t *writer_ocb;        /* the single live writer's OCB, or NULL */
static timer_t tick_timer;
static uint64_t deadline_ns;            /* the armed tick deadline (CLOCK_MONOTONIC) */
static int arm_failed;                  /* timer_settime failed inside a tick: the run stops (rc 1) */

static uint64_t now_ns(void)
{
    struct timespec ts;

    clock_gettime(CLOCK_MONOTONIC, &ts);
    return (uint64_t)ts.tv_sec * 1000000000ULL + (uint64_t)ts.tv_nsec;
}

static uint32_t running_prio(void)
{
    struct sched_param p;

    memset(&p, 0, sizeof p);
    if (SchedGet(0, 0, &p) == -1) {
        return 0;
    }
    return (uint32_t)p.sched_curpriority;
}

/* ---- /dev/sim/motor ----------------------------------------------------------------------------------------- */

static int motor_open(resmgr_context_t *ctp, io_open_t *msg, RESMGR_HANDLE_T *handle, void *extra)
{
    int wants_write = (msg->connect.ioflag & _IO_FLAG_WR) != 0;
    int status;

    if (wants_write && (status = sim_writer_can_open(&S, 0)) != 0) {
        return status;   /* EBUSY: a writer exists, or simd is replaying */
    }
    status = iofunc_open_default(ctp, msg, handle, extra);
    if (status != EOK || !wants_write) {
        return status;
    }
    writer_ocb = resmgr_ocb(ctp);
    if (writer_ocb == NULL) {
        return EIO;
    }
    sim_writer_opened(&S, now_ns());
    return EOK;
}

static int motor_write(resmgr_context_t *ctp, io_write_t *msg, RESMGR_OCB_T *ocb_v)
{
    iofunc_ocb_t *ocb = (iofunc_ocb_t *)ocb_v;
    struct sim_motor_cmd cmd;
    size_t nbytes;
    uint64_t now;
    int status = iofunc_write_verify(ctp, msg, ocb, NULL);

    if (status != EOK) {
        return status;
    }
    if ((msg->i.xtype & _IO_XTYPE_MASK) != _IO_XTYPE_NONE) {
        return ENOSYS;
    }
    if (ocb != writer_ocb) {
        return EBADF;
    }
    S.st.last_write_prio = running_prio();   /* R31c evidence: 40 whatever the writer's priority */
    nbytes = _IO_WRITE_GET_NBYTES(msg);
    now = now_ns();
    status = sim_cmd_precheck(&S, nbytes, now);
    if (status != 0) {
        return status;
    }
    if (resmgr_msgget(ctp, &cmd, sizeof cmd, sizeof msg->i) != (ssize_t)sizeof cmd) {
        return EIO;
    }
    status = sim_cmd_apply(&S, &cmd, now);
    if (status != 0) {
        return status;
    }
    _IO_SET_WRITE_NBYTES(ctp, nbytes);
    return EOK;
}

static int motor_read(resmgr_context_t *ctp, io_read_t *msg, RESMGR_OCB_T *ocb)
{
    (void)ctp;
    (void)msg;
    (void)ocb;
    return ENOSYS;
}

static int motor_devctl(resmgr_context_t *ctp, io_devctl_t *msg, RESMGR_OCB_T *ocb)
{
    static struct sim_motor_status st_out;
    static struct sim_motor_events ev_out;
    void *data;
    size_t n;
    int status = iofunc_devctl_default(ctp, msg, (iofunc_ocb_t *)ocb);

    if (status != _RESMGR_DEFAULT) {
        return status;
    }
    switch ((unsigned)msg->i.dcmd) {
    case (unsigned)DCMD_SIM_MOTOR_STATUS:
        sim_status_copy(&S, &st_out);
        data = &st_out;
        n = sizeof st_out;
        break;
    case (unsigned)DCMD_SIM_MOTOR_EVENTS:
        sim_events_copy(&S, &ev_out);
        data = &ev_out;
        n = sizeof ev_out;
        break;
    default:
        return ENOTTY;
    }
    if (msg->i.nbytes < n) {
        return EINVAL;
    }
    memset(&msg->o, 0, sizeof msg->o);
    msg->o.nbytes = (uint32_t)n;
    SETIOV(&ctp->iov[0], &msg->o, sizeof msg->o);
    SETIOV(&ctp->iov[1], data, n);
    return _RESMGR_NPARTS(2);
}

static int motor_close_ocb(resmgr_context_t *ctp, void *reserved, RESMGR_OCB_T *ocb)
{
    if (ocb == writer_ocb) {
        writer_ocb = NULL;
        sim_writer_closed(&S, now_ns());
    }
    return iofunc_close_ocb_default(ctp, reserved, ocb);
}

/* ---- /dev/sim/lidar ----------------------------------------------------------------------------------------- */

static int lidar_open(resmgr_context_t *ctp, io_open_t *msg, RESMGR_HANDLE_T *handle, void *extra)
{
    if ((msg->connect.ioflag & _IO_FLAG_WR) != 0) {
        return EPERM;    /* read-only device (R32 Q5) */
    }
    return iofunc_open_default(ctp, msg, handle, extra);
}

static int lidar_read(resmgr_context_t *ctp, io_read_t *msg, RESMGR_OCB_T *ocb)
{
    static struct sim_lidar_reading r;   /* stays valid until the reply is sent after this returns */
    int status = iofunc_read_verify(ctp, msg, (iofunc_ocb_t *)ocb, NULL);

    if (status != EOK) {
        return status;
    }
    if ((msg->i.xtype & _IO_XTYPE_MASK) != _IO_XTYPE_NONE) {
        return ENOSYS;
    }
    if (_IO_READ_GET_NBYTES(msg) < sizeof r) {
        return EMSGSIZE;
    }
    sim_lidar_read(&S, &r);
    _IO_SET_READ_NBYTES(ctp, sizeof r);
    SETIOV(ctp->iov, &r, sizeof r);
    return _RESMGR_NPARTS(1);
}

static int lidar_write(resmgr_context_t *ctp, io_write_t *msg, RESMGR_OCB_T *ocb)
{
    int status = iofunc_write_verify(ctp, msg, (iofunc_ocb_t *)ocb, NULL);

    return status != EOK ? status : EBADF;   /* no fd has write access: write opens get EPERM */
}

static int lidar_devctl(resmgr_context_t *ctp, io_devctl_t *msg, RESMGR_OCB_T *ocb)
{
    int status = iofunc_devctl_default(ctp, msg, (iofunc_ocb_t *)ocb);

    return status != _RESMGR_DEFAULT ? status : ENOTTY;
}

/* ---- ticks -------------------------------------------------------------------------------------------------- */

/* Arm the one-shot timer for the next tick's absolute deadline (R33b). A kernel call, no I/O. */
static int arm_next(uint64_t now)
{
    struct itimerspec its;

    deadline_ns = sim_next_deadline(deadline_ns, now);
    memset(&its, 0, sizeof its);   /* it_interval 0: no repeat */
    its.it_value.tv_sec = (time_t)(deadline_ns / 1000000000ULL);
    its.it_value.tv_nsec = (long)(deadline_ns % 1000000000ULL);
    return timer_settime(tick_timer, TIMER_ABSTIME, &its, NULL);
}

static int on_tick(message_context_t *ctp, int code, unsigned flags, void *handle)
{
    uint64_t now = now_ns();

    (void)ctp;
    (void)code;
    (void)flags;
    (void)handle;
    if (sim_tick(&S, now) == 0 && arm_next(now) != 0) {
        arm_failed = 1;
    }
    return 0;
}

/* ---- setup ---------------------------------------------------------------------------------------------------- */

static int fail(const char *what)
{
    fprintf(stderr, "simd: %s failed: %s\n", what, strerror(errno));
    return 1;
}

static int usage(const char *why)
{
    fprintf(stderr, "simd: %s\nusage: simd --scenario FILE [--replay ACCEPT_LOG] [--label L]\n", why);
    return 2;
}

/* Read all of path (at most max bytes) into a new buffer. NULL with a message on failure. */
static char *read_file(const char *path, size_t max, size_t *len)
{
    FILE *f = fopen(path, "rb");
    char *buf;
    size_t n;

    if (f == NULL) {
        fprintf(stderr, "simd: cannot open %s: %s\n", path, strerror(errno));
        return NULL;
    }
    buf = malloc(max + 1);
    if (buf == NULL) {
        fclose(f);
        fprintf(stderr, "simd: out of memory reading %s\n", path);
        return NULL;
    }
    n = fread(buf, 1, max + 1, f);
    if (ferror(f) || n > max) {
        fprintf(stderr, "simd: %s: read error or over %zu bytes\n", path, max);
        fclose(f);
        free(buf);
        return NULL;
    }
    fclose(f);
    *len = n;
    return buf;
}

static const char *base_name(const char *p)
{
    const char *s = strrchr(p, '/');

    return s != NULL ? s + 1 : p;
}

static int label_ok(const char *l)
{
    size_t n = strlen(l);

    if (n < 1 || n > 24) {
        return 0;
    }
    for (size_t i = 0; i < n; i++) {
        char c = l[i];

        if (!((c >= 'A' && c <= 'Z') || (c >= 'a' && c <= 'z') || (c >= '0' && c <= '9') || c == '-')) {
            return 0;
        }
    }
    return 1;
}

int main(int argc, char **argv)
{
    const char *scen_path = NULL;
    const char *replay_path = NULL;
    const char *label = NULL;
    struct sim_scenario sc;
    char scen_sha[65];
    char replay_sha[65];
    char err[300];
    char *buf;
    size_t len;
    struct sim_trev *rp = NULL;
    uint32_t nrp = 0;
    struct sim_tick_rec *rec;
    struct sim_trev *trev;
    struct sim_stall *stalls;
    struct sched_param sp = { .sched_priority = SIMD_PRIO };
    resmgr_attr_t rattr;
    dispatch_t *dpp;
    dispatch_context_t *ctp;
    struct sigevent ev;
    uint64_t wall0;
    int chid;
    int motor_id;
    int lidar_id;
    int code;
    int coid;
    int rc;

    for (int i = 1; i < argc; i += 2) {
        if (i + 1 >= argc) {
            return usage("missing value");
        }
        if (strcmp(argv[i], "--scenario") == 0 && scen_path == NULL) {
            scen_path = argv[i + 1];
        } else if (strcmp(argv[i], "--replay") == 0 && replay_path == NULL) {
            replay_path = argv[i + 1];
        } else if (strcmp(argv[i], "--label") == 0 && label == NULL) {
            label = argv[i + 1];
        } else {
            return usage("unknown or repeated argument");
        }
    }
    if (scen_path == NULL) {
        return usage("--scenario is required");
    }
    if (label != NULL && !label_ok(label)) {
        return usage("--label must be [A-Za-z0-9-]{1,24}");
    }
    buf = read_file(scen_path, SIM_SCENARIO_MAX_BYTES, &len);
    if (buf == NULL) {
        return 2;
    }
    sim_sha256_hex(buf, len, scen_sha);
    if (sim_scenario_parse(buf, len, &sc, err, sizeof err) != 0) {
        fprintf(stderr, "simd: scenario %s: %s\n", scen_path, err);
        return 2;
    }
    free(buf);
    if (replay_path != NULL) {
        buf = read_file(replay_path, SIM_REPLAY_MAX_BYTES, &len);
        rp = calloc(SIM_REPLAY_MAX_ENTRIES, sizeof *rp);
        if (buf == NULL || rp == NULL) {
            return 2;
        }
        sim_sha256_hex(buf, len, replay_sha);
        if (sim_replay_parse(buf, len, sc.ticks_total, rp, SIM_REPLAY_MAX_ENTRIES, &nrp, err, sizeof err) != 0) {
            fprintf(stderr, "simd: accept log %s: %s\n", replay_path, err);
            return 2;
        }
        free(buf);
    }
    rec = calloc((size_t)sc.ticks_total + 1, sizeof *rec);
    trev = calloc(SIM_TREV_CAP, sizeof *trev);
    stalls = calloc(SIM_STALL_CAP, sizeof *stalls);
    if (rec == NULL || trev == NULL || stalls == NULL) {
        fprintf(stderr, "simd: out of memory for the trace (%u ticks)\n", sc.ticks_total);
        return 1;
    }
    sim_init(&S, &sc, replay_path != NULL ? SIM_MODE_REPLAY : SIM_MODE_LIVE, rec, trev, SIM_TREV_CAP, stalls,
             SIM_STALL_CAP, rp, nrp);
    sim_print_head(stdout, label, scen_sha, base_name(scen_path), &sc, S.mode,
                   replay_path != NULL ? replay_sha : NULL, replay_path != NULL ? base_name(replay_path) : NULL, nrp);
    fflush(stdout);

    rc = pthread_setschedparam(pthread_self(), SCHED_FIFO, &sp);
    if (rc != 0) {
        errno = rc;
        return fail("pthread_setschedparam");
    }
    chid = ChannelCreate(SIMD_CHANNEL_FLAGS);
    if (chid == -1) {
        return fail("ChannelCreate");
    }
    dpp = dispatch_create_channel(chid, 0);
    if (dpp == NULL) {
        return fail("dispatch_create_channel");
    }
    memset(&rattr, 0, sizeof rattr);
    rattr.nparts_max = 2;
    rattr.msg_max_size = 2048;
    iofunc_func_init(_RESMGR_CONNECT_NFUNCS, &motor_connect_funcs, _RESMGR_IO_NFUNCS, &motor_io_funcs);
    motor_connect_funcs.open = motor_open;
    motor_io_funcs.write = motor_write;
    motor_io_funcs.read = motor_read;
    motor_io_funcs.devctl = motor_devctl;
    motor_io_funcs.close_ocb = motor_close_ocb;
    iofunc_attr_init(&motor_attr, S_IFCHR | 0666, NULL, NULL);
    motor_id = resmgr_attach(dpp, &rattr, SIM_MOTOR_PATH, _FTYPE_ANY, 0, &motor_connect_funcs, &motor_io_funcs,
                             &motor_attr);
    if (motor_id == -1) {
        return fail("resmgr_attach " SIM_MOTOR_PATH);
    }
    iofunc_func_init(_RESMGR_CONNECT_NFUNCS, &lidar_connect_funcs, _RESMGR_IO_NFUNCS, &lidar_io_funcs);
    lidar_connect_funcs.open = lidar_open;
    lidar_io_funcs.read = lidar_read;
    lidar_io_funcs.write = lidar_write;
    lidar_io_funcs.devctl = lidar_devctl;
    iofunc_attr_init(&lidar_attr, S_IFCHR | 0444, NULL, NULL);
    lidar_id = resmgr_attach(dpp, &rattr, SIM_LIDAR_PATH, _FTYPE_ANY, 0, &lidar_connect_funcs, &lidar_io_funcs,
                             &lidar_attr);
    if (lidar_id == -1) {
        return fail("resmgr_attach " SIM_LIDAR_PATH);
    }
    code = pulse_attach(dpp, MSG_FLAG_ALLOC_PULSE, 0, on_tick, NULL);
    coid = code == -1 ? -1 : message_connect(dpp, MSG_FLAG_SIDE_CHANNEL);
    if (coid == -1) {
        return fail("pulse_attach/message_connect");
    }
    SIGEV_PULSE_INIT(&ev, coid, SIMD_PRIO, code, 0);
    if (timer_create(CLOCK_MONOTONIC, &ev, &tick_timer) == -1) {
        return fail("timer_create");
    }
    ctp = dispatch_context_alloc(dpp);
    if (ctp == NULL) {
        return fail("dispatch_context_alloc");
    }
    /* Tick 0. No client message is handled before the loop below, so nothing can happen before tick 0. */
    wall0 = now_ns();
    sim_start(&S, wall0);
    deadline_ns = wall0;
    if (arm_next(wall0) != 0) {
        return fail("timer_settime");
    }
    while (!S.done && !arm_failed) {
        dispatch_context_t *c = dispatch_block(ctp);

        if (c == NULL) {
            if (errno == EINTR) {
                continue;
            }
            return fail("dispatch_block");
        }
        ctp = c;
        dispatch_handler(ctp);
    }
    timer_delete(tick_timer);
    S.done = 1;   /* R33d: from here on nothing is recorded (e.g. the writer's close during the detach) */
    resmgr_detach(dpp, motor_id, _RESMGR_DETACH_ALL);
    resmgr_detach(dpp, lidar_id, _RESMGR_DETACH_ALL);
    rc = arm_failed ? 1 : sim_exit_code(&S);
    if (arm_failed) {
        fprintf(stderr, "simd: timer_settime failed at tick %llu\n", (unsigned long long)S.tick);
    }
    if (S.replay_failed) {
        fprintf(stderr, "simd: %s\n", S.replay_err);
    }
    sim_print_trace(&S, stdout, label, rc);
    fflush(stdout);
    return rc;
}
