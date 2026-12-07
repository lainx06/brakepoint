/*
 * simd: the simulated world (T-02, T-03a). One QNX process that runs the plant on deterministic ticks and owns
 * /dev/sim/motor, /dev/sim/lidar, /dev/sim/log and /dev/sim/ctl (contract version 3, docs/device-contract.md). It
 * replaces T-01's standalone sim_motor (R31b); the motor's handlers are carried over from target/motor/sim_motor.c
 * (our own code), with the rules moved into target/include/sim_core.h so the host can test them.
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
 *
 * T-03a (rulings R47, R48, R50):
 *   - /dev/sim/log defers its replies (the resource-manager guide's pattern): the write handler keeps the receive id
 *     and returns _RESMGR_NOREPLY; the tick handler replies to every write the core says is due (step 10 of
 *     docs/scenario-format.md) and reports the outcome; an unblock (a signal to the waiting writer) is answered EINTR,
 *     a close of its descriptor (io_close_dup, matched by scoid and coid) EBADF. The dispatch thread never waits;
 *   - /dev/sim/ctl takes the runner's one arm (the first open with write access wins for the life of simd); at the
 *     start of the armed tick the tick handler sends SIGKILL (F2) or SIGSTOP (F3) to the controller's process group
 *     with kill(), which does not block, and records the FAULT line.
 *
 * T-04d (ruling R166; docs/trace-format.md, "Kernel trace", "Markers"): simd stamps QNX kernel-trace markers, one user
 * simple event per control cycle (its tick number) and one per FAULT record (its fault number), with
 * TraceEvent(_NTO_TRACE_INSERTSUSEREVENT, ...) (sim_marks.h). The call is a kernel call that does not block and
 * needs no ability; its result is not used and nothing about it is recorded, so the plant trace is unchanged.
 * Nothing depends on what the call does when no trace is running. Order in a tick: the core's step, the cycle mark,
 * the marks of the FAULT records the step made, the timer's re-arm, the armed F2/F3 and its mark, the due log
 * replies.
 *
 * T-07 (spec D8.3 (a), D8.7 (a); R326 item 3; R329): every run simd makes is in the new section form
 * (docs/trace-format.md, "The T-07 form"): a LAUNCH line printed with the head, before tick 0, and one CYCLE record
 * per tick in its own buffer of ticks_total + 1, printed with the other records after the last tick. The tick handler
 * ends by reading the clock once more and handing the core the tick's deadline (the one armed for this pulse), that
 * time, and how many messages and client pulses the dispatch loop handled since the previous tick pulse (the tick
 * pulse excluded). No I/O is added inside the ticks.
 *
 * T-07 F6 (spec D6.9 (a); docs/device-contract.md, "Faults new in v5"): the core freezes the lidar's reading while F6
 * is on (both variants). In variant b a read is also held: lidar_read keeps its receive id (as log_write does) and
 * returns _RESMGR_NOREPLY; at the fault's end the tick handler's step 10, after the armed fault and before the log
 * replies, answers every held read with that tick's reading (release_held_reads); a signal to the reader is answered EINTR (lidar_unblock), a close of its descriptor
 * EBADF (lidar_close_dup), and a read still held after the last tick EIO; more than SIM_LIDAR_HELD_MAX held reads get
 * EAGAIN. None of these is recorded (reads never were); the FAULT F6 lines are made by the core from the scenario.
 *
 * T-07b (R328 item 3; R346 Q-D2; docs/device-contract.md, "Faults new in v5"): F8, the controller killed for HAM
 * to restart. The arm takes fault 8 only when the scenario declares F8 and at_tick is its f8_at_tick, and refuses
 * fault 2 or 3 in a scenario that declares F8 (D7.2: all three act on the controller). fire_fault leaves an F8 arm
 * alone; step 10 calls fire_f8 right after it, which sends SIGKILL to the armed group at f8_at_tick and records
 * FAULT F8 (F2's fields under F8's name), then its mark (fault number 8).
 */
#include <dlfcn.h>
#include <errno.h>
#include <pthread.h>
#include <sched.h>
#include <secpol/secpol.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/dispatch.h>
#include <sys/iofunc.h>
#include <sys/neutrino.h>
#include <sys/trace.h>
#include <time.h>
#include <unistd.h>

#include "sim_core.h"
#include "sim_ctl.h"
#include "sim_log.h"
#include "sim_marks.h"
#include "sim_sha256.h"

#define SIMD_PRIO 40
#define SIMD_CHANNEL_FLAGS (_NTO_CHF_FIXED_PRIORITY | _NTO_CHF_UNBLOCK | _NTO_CHF_DISCONNECT)

static resmgr_connect_funcs_t motor_connect_funcs;
static resmgr_io_funcs_t motor_io_funcs;
static iofunc_attr_t motor_attr;
static resmgr_connect_funcs_t lidar_connect_funcs;
static resmgr_io_funcs_t lidar_io_funcs;
static iofunc_attr_t lidar_attr;
static resmgr_connect_funcs_t log_connect_funcs;
static resmgr_io_funcs_t log_io_funcs;
static iofunc_attr_t log_attr;
static resmgr_connect_funcs_t ctl_connect_funcs;
static resmgr_io_funcs_t ctl_io_funcs;
static iofunc_attr_t ctl_attr;
static resmgr_connect_funcs_t scan_connect_funcs;   /* T-11 (D6.5 (a)): /dev/sim/scan, a contract-5 2D run only */
static resmgr_io_funcs_t scan_io_funcs;
static iofunc_attr_t scan_attr;

/* All state; touched only from the dispatch thread. */
static struct sim S;
static iofunc_ocb_t *writer_ocb;        /* the single live writer's OCB, or NULL */
static timer_t tick_timer;
static uint64_t deadline_ns;            /* the armed tick deadline (CLOCK_MONOTONIC) */
static int arm_failed;                  /* timer_settime failed inside a tick: the run stops (rc 1) */

/* The writes waiting on /dev/sim/log, one per core slot (sim_rule_log_accept's slot number). */
static struct {
    rcvid_t rcvid;
    int32_t scoid;
    int32_t coid;
    uint32_t nbytes;
} logwait[SIM_LOG_PENDING_MAX];

static int ctl_claimed;                 /* /dev/sim/ctl's one open with write access happened */
static uint32_t marked_rec;             /* T-04d R166: the first record not yet looked at for a fault mark */
static int fault_armed;                 /* the runner's arm: */
static struct sim_ctl_arm fault_arm;
/* T-07 F6 variant b: the reads held while the fault lasts, one per slot. */
#define SIM_LIDAR_HELD_MAX 32
static struct {
    int used;
    rcvid_t rcvid;
    int32_t scoid;
    int32_t coid;
} lidarwait[SIM_LIDAR_HELD_MAX];
/* T-11 (R366 item 3): the scan's reads held under F6 variant b, released with the lidar's; their own 32 slots, so
 * the lidar's rule ("32 reads are held already") counts the lidar's reads only, as version 4's text has it. */
static struct {
    int used;
    rcvid_t rcvid;
    int32_t scoid;
    int32_t coid;
} scanwait[SIM_LIDAR_HELD_MAX];

static uint32_t dispatched;             /* T-07: every message and pulse the dispatch loop handled */
static uint32_t dispatched_at_tick;     /* T-07: that count when the last tick pulse was handled */

/* T-04d R166: one kernel-trace marker (sim_marks.h). The result is deliberately not used: simd records nothing
 * about a marker, and whether the markers are in a recorded trace is judged on the host (host/ktrace.py). */
static void mark(uint32_t event, uint32_t data0, uint32_t data1)
{
    (void)TraceEvent(_NTO_TRACE_INSERTSUSEREVENT, (int)event, (int)data0, (int)data1);
}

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

/* ---- F4: the motor's security-policy check (T-03b) ---------------------------------------------------------- */
/* libsecpol is loaded with dlopen() so the Makefile needs no link flag (as target/features/fc_secpol.c, our own
 * T-01 code; the mechanism is secpol_check_permission, shown in docs/evidence/T-01/features.md). When no policy is
 * in force the permission is NULL and the check is skipped, so the plain `sim` profile behaves exactly as before. */
static __typeof__(&secpol_get_permission) p_get_permission;
static __typeof__(&secpol_check_permission) p_check_permission;
static __typeof__(&secpol_type_id) p_type_id;
static __typeof__(&secpol_get_type_name) p_get_type_name;
static __typeof__(&secpol_open) p_secpol_open;
static __typeof__(&secpol_get_policy_id) p_get_policy_id;
static __typeof__(&secpol_resmgr_attach) p_resmgr_attach;   /* dlopen'd: avoids linking libsecpol into the plain sim image */
static secpol_file_t *secpol_handle;
static const secpol_permission_t *motor_perm;   /* non-NULL only when a policy is loaded */
static const secpol_permission_t *ctl_perm;      /* R92 #2: /dev/sim/ctl's open permission, when a policy is loaded */

static void load_motor_secpol(void)
{
    void *lib = dlopen("libsecpol.so.1", RTLD_NOW);
    uint32_t policy_id = 0;

    if (lib == NULL) {
        return;
    }
    p_resmgr_attach = (__typeof__(p_resmgr_attach))dlsym(lib, "secpol_resmgr_attach");
    p_get_permission = (__typeof__(p_get_permission))dlsym(lib, "secpol_get_permission");
    p_check_permission = (__typeof__(p_check_permission))dlsym(lib, "secpol_check_permission");
    p_type_id = (__typeof__(p_type_id))dlsym(lib, "secpol_type_id");
    p_get_type_name = (__typeof__(p_get_type_name))dlsym(lib, "secpol_get_type_name");
    p_secpol_open = (__typeof__(p_secpol_open))dlsym(lib, "secpol_open");
    p_get_policy_id = (__typeof__(p_get_policy_id))dlsym(lib, "secpol_get_policy_id");
    if (!(p_resmgr_attach && p_get_permission && p_check_permission && p_type_id && p_get_type_name && p_secpol_open &&
          p_get_policy_id)) {
        p_resmgr_attach = NULL;   /* a symbol is missing: fall back to the plain resmgr_attach, no permission checks */
        return;
    }
    if (p_get_policy_id(&policy_id) != 0 || policy_id == 0) {
        return;   /* libsecpol is present but no policy is in force: the attach still uses secpol_resmgr_attach (so the
                     open-mode pass records the mount point), but motor_perm/ctl_perm stay NULL -- no permission check */
    }
    secpol_handle = p_secpol_open(NULL, SECPOL_USE_AS_DEFAULT);
    motor_perm = p_get_permission(NULL, "sim_motor", "write", 0);
    ctl_perm = p_get_permission(NULL, "sim_ctl", "open", 0);   /* R92 #2: /dev/sim/ctl is policy-guarded, like the motor */
}

/* T-03c (R115): witness an open this resource manager just granted -- the client's pid, its effective uid and gid from
 * the kernel (ConnectClientInfo on its scoid; -1 if that fails) and its security type (the one the policy check uses) --
 * as a CLIENT line. With no policy in force there is no type name and nothing is recorded (the sim profile, R99 #1). */
static void witness_open(resmgr_context_t *ctp, uint32_t device, uint32_t ioflag)
{
    const char *tn = (secpol_handle != NULL && p_get_type_name != NULL) ?
                     p_get_type_name(secpol_handle, ctp->info.type_id) : NULL;
    struct _client_info ci;
    int32_t uid = -1, gid = -1;
    uint32_t access = ((ioflag & _IO_FLAG_RD) != 0 ? SIM_ACC_R : 0u) | ((ioflag & _IO_FLAG_WR) != 0 ? SIM_ACC_W : 0u);

    if (tn == NULL || tn[0] == '\0') {
        return;
    }
    if (ConnectClientInfo(ctp->info.scoid, &ci, 0) == EOK) {
        uid = (int32_t)ci.cred.euid;
        gid = (int32_t)ci.cred.egid;
    }
    sim_client_open(&S, device, access, (int32_t)ctp->info.pid, uid, gid, tn);
}

/* ---- /dev/sim/motor ----------------------------------------------------------------------------------------- */

static int motor_open(resmgr_context_t *ctp, io_open_t *msg, RESMGR_HANDLE_T *handle, void *extra)
{
    int wants_write = (msg->connect.ioflag & _IO_FLAG_WR) != 0;
    int status;

    if (wants_write && motor_perm != NULL && p_check_permission(&ctp->info, p_type_id(), motor_perm) != 0) {
        /* F4 (R85): the policy refuses this client the motor. Record a DENIED line and refuse with EPERM, BEFORE the
         * single-writer rule, so an unapproved client gets EPERM (the policy), never the EBUSY of a held writer. */
        const char *tn = p_get_type_name(secpol_handle, ctp->info.type_id);

        sim_rule_denied(&S, (int32_t)ctp->info.pid, tn, EPERM, writer_ocb != NULL ? 1u : 0u, SIM_DEV_MOTOR);
        return EPERM;
    }
    if (wants_write && (status = sim_writer_can_open(&S, 0)) != 0) {
        return status;   /* EBUSY: a writer exists, or simd is replaying */
    }
    status = iofunc_open_default(ctp, msg, handle, extra);
    if (status == EOK && !wants_write) {
        witness_open(ctp, SIM_DEV_MOTOR, msg->connect.ioflag);   /* R115: a granted read-only open (the runner's) */
    }
    if (status != EOK || !wants_write) {
        return status;
    }
    writer_ocb = resmgr_ocb(ctp);
    if (writer_ocb == NULL) {
        return EIO;
    }
    sim_writer_opened(&S, now_ns());
    /* R96 #1: witness who holds the motor, from the kernel (ConnectClientInfo on the client's scoid gives its effective
     * uid/gid; ctp->info.type_id is the security type the policy check uses) -- the controller cannot forge this.
     * R99 #1: the type name needs a loaded policy. WITHOUT one (the sim image, --secpol=no) there is no security
     * identity to witness, so leave the plain WRITER <k> open (the T-02 format, so the sim profile is unchanged) and
     * record no witness. */
    {
        const char *tn = (secpol_handle != NULL && p_get_type_name != NULL) ?
                         p_get_type_name(secpol_handle, ctp->info.type_id) : NULL;

        if (tn != NULL && tn[0] != '\0') {
            struct _client_info ci;
            int32_t uid = -1, gid = -1;

            if (ConnectClientInfo(ctp->info.scoid, &ci, 0) == EOK) {
                uid = (int32_t)ci.cred.euid;
                gid = (int32_t)ci.cred.egid;
            }
            sim_writer_client(&S, uid, gid, tn);
        }
    }
    witness_open(ctp, SIM_DEV_MOTOR, msg->connect.ioflag);   /* R115: after the WRITER line and its witness */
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
    if (sim_contract_version(&S.sc) == 5u) {   /* T-11 (D6.4 (a)): a contract-5 run's write path; 12 or 16 bytes */
        unsigned char buf5[sizeof(struct sim_motor_cmd2)];

        status = sim_cmd_precheck5(&S, nbytes, now);
        if (status != 0) {
            return status;
        }
        if (resmgr_msgget(ctp, buf5, nbytes, sizeof msg->i) != (ssize_t)nbytes) {
            return EIO;
        }
        status = sim_cmd_apply5(&S, buf5, nbytes, now);
        if (status != 0) {
            return status;
        }
        _IO_SET_WRITE_NBYTES(ctp, nbytes);
        return EOK;
    }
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
    static struct sim_motor_status3 st3_out;   /* T-11 (D6.4 (a)): the version-3 replies, a contract-5 run only */
    static struct sim_motor_events3 ev3_out;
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
    case (unsigned)DCMD_SIM_MOTOR_STATUS3:
        if (sim_contract_version(&S.sc) != 5u) {
            return ENOTTY;   /* a contract-4 run: as any unknown devctl (Requirement 6.A) */
        }
        sim_status3_copy(&S, &st3_out);
        data = &st3_out;
        n = sizeof st3_out;
        break;
    case (unsigned)DCMD_SIM_MOTOR_EVENTS3:
        if (sim_contract_version(&S.sc) != 5u) {
            return ENOTTY;
        }
        sim_events3_copy(&S, &ev3_out);
        data = &ev3_out;
        n = sizeof ev3_out;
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
    {
        int status = iofunc_open_default(ctp, msg, handle, extra);

        if (status == EOK) {
            witness_open(ctp, SIM_DEV_LIDAR, msg->connect.ioflag);   /* R115 */
        }
        return status;
    }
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
    /* T-07 F6 variant b: a full-size read is held, replied at the fault's end (release_held_reads); a short read still
     * gets EMSGSIZE below. (Placed before that check so the lines from it on stay as T-02's mutant m15 patches them.) */
    if (_IO_READ_GET_NBYTES(msg) >= sizeof r && sim_f6_hold(&S)) {
        for (int i = 0; i < SIM_LIDAR_HELD_MAX; i++) {
            if (!lidarwait[i].used) {
                lidarwait[i].used = 1;
                lidarwait[i].rcvid = ctp->rcvid;
                lidarwait[i].scoid = ctp->info.scoid;
                lidarwait[i].coid = ctp->info.coid;
                return _RESMGR_NOREPLY;
            }
        }
        return EAGAIN;   /* SIM_LIDAR_HELD_MAX reads are held already */
    }
    if (_IO_READ_GET_NBYTES(msg) < sizeof r) {
        return EMSGSIZE;
    }
    sim_lidar_read(&S, &r);
    _IO_SET_READ_NBYTES(ctp, sizeof r);
    SETIOV(ctp->iov, &r, sizeof r);
    return _RESMGR_NPARTS(1);
}

/* T-07 F6 variant b: a held reader asked to stop waiting (a signal): answer its read EINTR. */
static int lidar_unblock(resmgr_context_t *ctp, io_pulse_t *msg, RESMGR_OCB_T *ocb)
{
    struct _msg_info info;
    int status = iofunc_unblock_default(ctp, msg, (iofunc_ocb_t *)ocb);

    if (status != _RESMGR_DEFAULT) {
        return status;
    }
    for (int i = 0; i < SIM_LIDAR_HELD_MAX; i++) {
        if (lidarwait[i].used && lidarwait[i].rcvid == ctp->rcvid && MsgInfo(ctp->rcvid, &info) != -1 &&
            (info.flags & _NTO_MI_UNBLOCK_REQ) != 0) {
            (void)MsgError(ctp->rcvid, EINTR);   /* T-07: the held read ends */
            lidarwait[i].used = 0;
        }
    }
    return _RESMGR_NOREPLY;
}

/* T-07 F6 variant b: a descriptor closed: answer EBADF to every read held on that connection. */
static int lidar_close_dup(resmgr_context_t *ctp, io_close_t *msg, RESMGR_OCB_T *ocb)
{
    for (int i = 0; i < SIM_LIDAR_HELD_MAX; i++) {
        if (lidarwait[i].used && lidarwait[i].scoid == ctp->info.scoid && lidarwait[i].coid == ctp->info.coid) {
            MsgError(lidarwait[i].rcvid, EBADF);   /* fails harmlessly if the reader is already gone */
            lidarwait[i].used = 0;
        }
    }
    return iofunc_close_dup_default(ctp, msg, (iofunc_ocb_t *)ocb);
}

/* T-07 F6 variant b, step 10 at the fault's end: every held read gets this tick's reading (the normal one again). */
static void release_held_reads(void)
{
    static struct sim_lidar_reading r;
    static struct sim_scan_reading scan_r;

    if (!sim_f6_release_now(&S)) {
        return;
    }
    sim_lidar_read(&S, &r);
    for (int i = 0; i < SIM_LIDAR_HELD_MAX; i++) {
        if (lidarwait[i].used) {
            (void)MsgReply(lidarwait[i].rcvid, (long)sizeof r, &r, sizeof r);   /* fails harmlessly if gone */
            lidarwait[i].used = 0;
        }
    }
    sim_scan_read(&S, &scan_r);   /* T-11 (R366 item 3): the held scan reads, released with the lidar's */
    for (int i = 0; i < SIM_LIDAR_HELD_MAX; i++) {
        if (scanwait[i].used) {
            (void)MsgReply(scanwait[i].rcvid, (long)sizeof scan_r, &scan_r, sizeof scan_r);
            scanwait[i].used = 0;
        }
    }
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

/* ---- /dev/sim/scan (T-11, contract version 5: a 2D run only; docs/device-contract.md, "Scan") -------------------- */

static int scan_open(resmgr_context_t *ctp, io_open_t *msg, RESMGR_HANDLE_T *handle, void *extra)
{
    if ((msg->connect.ioflag & _IO_FLAG_WR) != 0) {
        return EPERM;    /* read-only device, as the lidar */
    }
    {
        int status = iofunc_open_default(ctp, msg, handle, extra);

        if (status == EOK) {
            witness_open(ctp, SIM_DEV_SCAN, msg->connect.ioflag);   /* a CLIENT line, device=scan */
        }
        return status;
    }
}

static int scan_read(resmgr_context_t *ctp, io_read_t *msg, RESMGR_OCB_T *ocb)
{
    static struct sim_scan_reading r;   /* stays valid until the reply is sent after this returns */
    int status = iofunc_read_verify(ctp, msg, (iofunc_ocb_t *)ocb, NULL);

    if (status != EOK) {
        return status;
    }
    if ((msg->i.xtype & _IO_XTYPE_MASK) != _IO_XTYPE_NONE) {
        return ENOSYS;
    }
    /* F6 variant b (R366 item 3): a full-size read is held as the lidar's, released with them (release_held_reads) */
    if (_IO_READ_GET_NBYTES(msg) >= sizeof r && sim_f6_hold(&S)) {
        for (int i = 0; i < SIM_LIDAR_HELD_MAX; i++) {
            if (!scanwait[i].used) {
                scanwait[i].used = 1;
                scanwait[i].rcvid = ctp->rcvid;
                scanwait[i].scoid = ctp->info.scoid;
                scanwait[i].coid = ctp->info.coid;
                return _RESMGR_NOREPLY;
            }
        }
        return EAGAIN;   /* SIM_LIDAR_HELD_MAX scan reads are held already */
    }
    if (_IO_READ_GET_NBYTES(msg) < sizeof r) {
        return EMSGSIZE;
    }
    sim_scan_read(&S, &r);
    _IO_SET_READ_NBYTES(ctp, sizeof r);
    SETIOV(ctp->iov, &r, sizeof r);
    return _RESMGR_NPARTS(1);
}

/* F6 variant b: a held scan reader asked to stop waiting (a signal): answer its read EINTR. */
static int scan_unblock(resmgr_context_t *ctp, io_pulse_t *msg, RESMGR_OCB_T *ocb)
{
    struct _msg_info info;
    int status = iofunc_unblock_default(ctp, msg, (iofunc_ocb_t *)ocb);

    if (status != _RESMGR_DEFAULT) {
        return status;
    }
    for (int i = 0; i < SIM_LIDAR_HELD_MAX; i++) {
        if (scanwait[i].used && scanwait[i].rcvid == ctp->rcvid && MsgInfo(ctp->rcvid, &info) != -1 &&
            (info.flags & _NTO_MI_UNBLOCK_REQ) != 0) {
            (void)MsgError(ctp->rcvid, EINTR);
            scanwait[i].used = 0;
        }
    }
    return _RESMGR_NOREPLY;
}

/* F6 variant b: a descriptor closed: answer EBADF to every scan read held on that connection. */
static int scan_close_dup(resmgr_context_t *ctp, io_close_t *msg, RESMGR_OCB_T *ocb)
{
    for (int i = 0; i < SIM_LIDAR_HELD_MAX; i++) {
        if (scanwait[i].used && scanwait[i].scoid == ctp->info.scoid && scanwait[i].coid == ctp->info.coid) {
            MsgError(scanwait[i].rcvid, EBADF);   /* fails harmlessly if the reader is already gone */
            scanwait[i].used = 0;
        }
    }
    return iofunc_close_dup_default(ctp, msg, (iofunc_ocb_t *)ocb);
}

static int scan_write(resmgr_context_t *ctp, io_write_t *msg, RESMGR_OCB_T *ocb)
{
    int status = iofunc_write_verify(ctp, msg, (iofunc_ocb_t *)ocb, NULL);

    return status != EOK ? status : EBADF;   /* the scan is read-only: write opens get EPERM (scan_open) */
}

static int scan_devctl(resmgr_context_t *ctp, io_devctl_t *msg, RESMGR_OCB_T *ocb)
{
    int status = iofunc_devctl_default(ctp, msg, (iofunc_ocb_t *)ocb);

    return status != _RESMGR_DEFAULT ? status : ENOTTY;   /* the scan answers no devctl of its own */
}

/* ---- /dev/sim/log (T-03a, contract version 3) ---------------------------------------------------------------- */

static int log_open(resmgr_context_t *ctp, io_open_t *msg, RESMGR_HANDLE_T *handle, void *extra)
{
    if (S.mode == SIM_MODE_REPLAY) {
        return EBUSY;    /* the accept log's LOG entries stand in for the writes */
    }
    if ((msg->connect.ioflag & _IO_FLAG_RD) != 0) {
        return EPERM;    /* write-only device */
    }
    {
        int status = iofunc_open_default(ctp, msg, handle, extra);

        if (status == EOK) {
            witness_open(ctp, SIM_DEV_LOG, msg->connect.ioflag);   /* R115 */
        }
        return status;
    }
}

static int log_write(resmgr_context_t *ctp, io_write_t *msg, RESMGR_OCB_T *ocb)
{
    size_t nbytes;
    int slot;
    int status = iofunc_write_verify(ctp, msg, (iofunc_ocb_t *)ocb, NULL);

    if (status != EOK) {
        return status;
    }
    if ((msg->i.xtype & _IO_XTYPE_MASK) != _IO_XTYPE_NONE) {
        return ENOSYS;
    }
    nbytes = _IO_WRITE_GET_NBYTES(msg);
    if (nbytes == 0) {
        return EINVAL;
    }
    if (nbytes > SIM_LOG_MAX_BYTES) {
        return EMSGSIZE;
    }
    slot = sim_rule_log_accept(&S, (uint32_t)nbytes);
    if (slot < 0) {
        return EAGAIN;   /* SIM_LOG_PENDING_MAX writes wait already (not recorded) */
    }
    if (sim_log_due(&S, slot)) {   /* log_latency_ticks 0: the reply is due now, from this handler */
        sim_rule_log_resolve(&S, slot, SIM_LOG_REPLIED);
        _IO_SET_WRITE_NBYTES(ctp, nbytes);
        return EOK;
    }
    logwait[slot].rcvid = ctp->rcvid;
    logwait[slot].scoid = ctp->info.scoid;
    logwait[slot].coid = ctp->info.coid;
    logwait[slot].nbytes = (uint32_t)nbytes;
    return _RESMGR_NOREPLY;   /* deferred: the tick handler replies at the due tick (R47) */
}

static int log_read(resmgr_context_t *ctp, io_read_t *msg, RESMGR_OCB_T *ocb)
{
    int status = iofunc_read_verify(ctp, msg, (iofunc_ocb_t *)ocb, NULL);

    return status != EOK ? status : EBADF;   /* no fd has read access: read opens get EPERM */
}

static int log_devctl(resmgr_context_t *ctp, io_devctl_t *msg, RESMGR_OCB_T *ocb)
{
    int status = iofunc_devctl_default(ctp, msg, (iofunc_ocb_t *)ocb);

    return status != _RESMGR_DEFAULT ? status : ENOTTY;
}

/* A waiting writer asked to stop waiting (a signal; the channel has _NTO_CHF_UNBLOCK): answer its write EINTR. */
static int log_unblock(resmgr_context_t *ctp, io_pulse_t *msg, RESMGR_OCB_T *ocb)
{
    struct _msg_info info;
    int status = iofunc_unblock_default(ctp, msg, (iofunc_ocb_t *)ocb);

    if (status != _RESMGR_DEFAULT) {
        return status;
    }
    for (int i = 0; i < (int)SIM_LOG_PENDING_MAX; i++) {
        if (S.logw[i].used && logwait[i].rcvid == ctp->rcvid && MsgInfo(ctp->rcvid, &info) != -1 &&
            (info.flags & _NTO_MI_UNBLOCK_REQ) != 0) {
            MsgError(ctp->rcvid, EINTR);
            sim_rule_log_resolve(&S, i, SIM_LOG_UNBLOCKED);
        }
    }
    return _RESMGR_NOREPLY;
}

/* A descriptor closed: answer EBADF to every write waiting on that connection. */
static int log_close_dup(resmgr_context_t *ctp, io_close_t *msg, RESMGR_OCB_T *ocb)
{
    for (int i = 0; i < (int)SIM_LOG_PENDING_MAX; i++) {
        if (S.logw[i].used && logwait[i].scoid == ctp->info.scoid && logwait[i].coid == ctp->info.coid) {
            MsgError(logwait[i].rcvid, EBADF);   /* fails harmlessly if the writer is already gone */
            sim_rule_log_resolve(&S, i, SIM_LOG_CLOSED);
        }
    }
    return iofunc_close_dup_default(ctp, msg, (iofunc_ocb_t *)ocb);
}

/* Step 10, part 2: reply to every write due now; the record keeps whether the reply reached the writer. */
static void reply_due_logs(void)
{
    for (int i = 0; i < (int)SIM_LOG_PENDING_MAX; i++) {
        if (sim_log_due(&S, i)) {
            int r = MsgReply(logwait[i].rcvid, (long)logwait[i].nbytes, NULL, 0);

            sim_rule_log_resolve(&S, i, r == -1 ? SIM_LOG_LOST : SIM_LOG_REPLIED);
        }
    }
}

/* ---- /dev/sim/ctl (T-03a, contract version 3; ruling R50) ----------------------------------------------------- */

static int ctl_open(resmgr_context_t *ctp, io_open_t *msg, RESMGR_HANDLE_T *handle, void *extra)
{
    int status;

    if (S.mode == SIM_MODE_REPLAY) {
        return EBUSY;
    }
    if ((msg->connect.ioflag & _IO_FLAG_WR) == 0) {
        return EPERM;
    }
    if (ctl_perm != NULL && p_check_permission(&ctp->info, p_type_id(), ctl_perm) != 0) {
        /* R92 #2: the policy refuses this client /dev/sim/ctl. Record a DENIED line and refuse with EPERM, BEFORE the
         * first-open-wins rule, so a client without sim_ctl:open gets EPERM (the policy), never EBUSY. writer_held has
         * no meaning for ctl, so it is 0; the section (simd.<row>) and the pid identify the attempt. */
        const char *tn = p_get_type_name(secpol_handle, ctp->info.type_id);

        sim_rule_denied(&S, (int32_t)ctp->info.pid, tn, EPERM, 0u, SIM_DEV_CTL);   /* R117: names the device */
        return EPERM;
    }
    if (ctl_claimed) {
        return EBUSY;    /* the first open with write access wins for the life of simd */
    }
    status = iofunc_open_default(ctp, msg, handle, extra);
    if (status == EOK) {
        ctl_claimed = 1;
    }
    return status;
}

static int ctl_write(resmgr_context_t *ctp, io_write_t *msg, RESMGR_OCB_T *ocb)
{
    struct sim_ctl_arm a;
    int status = iofunc_write_verify(ctp, msg, (iofunc_ocb_t *)ocb, NULL);

    if (status != EOK) {
        return status;
    }
    if ((msg->i.xtype & _IO_XTYPE_MASK) != _IO_XTYPE_NONE) {
        return ENOSYS;
    }
    if (_IO_WRITE_GET_NBYTES(msg) != sizeof a) {
        return EMSGSIZE;
    }
    if (resmgr_msgget(ctp, &a, sizeof a, sizeof msg->i) != (ssize_t)sizeof a) {
        return EIO;
    }
    if (a.magic != SIM_CTL_MAGIC || a.version != SIM_CTL_VERSION) {
        return EPROTO;
    }
    if (fault_armed) {
        return EBUSY;    /* one arm per run */
    }
    if ((a.fault != SIM_FAULT_F2 && a.fault != SIM_FAULT_F3 && a.fault != SIM_FAULT_F8) || a.reserved != 0 ||
        a.pgid <= 1 || a.pgid == (int32_t)getpgrp() || a.at_tick <= S.tick || a.at_tick >= S.sc.ticks_total) {
        return EINVAL;
    }
    /* T-07b (R328 item 3): fault 8 only for the scenario's declared F8 at its tick; never F2 or F3 beside it */
    if (sim_f8_declared(&S.sc) ? a.fault != SIM_FAULT_F8 || a.at_tick != S.sc.f8_at_tick :
                                 a.fault == SIM_FAULT_F8) {
        return EINVAL;
    }
    fault_arm = a;
    fault_armed = 1;
    _IO_SET_WRITE_NBYTES(ctp, sizeof a);
    return EOK;
}

static int ctl_read(resmgr_context_t *ctp, io_read_t *msg, RESMGR_OCB_T *ocb)
{
    (void)ctp;
    (void)msg;
    (void)ocb;
    return ENOSYS;
}

static int ctl_devctl(resmgr_context_t *ctp, io_devctl_t *msg, RESMGR_OCB_T *ocb)
{
    int status = iofunc_devctl_default(ctp, msg, (iofunc_ocb_t *)ocb);

    return status != _RESMGR_DEFAULT ? status : ENOTTY;
}

/* Step 10, part 1: deliver the runner's armed fault at the start of its tick, and record it (kill() doesn't block). */
static void fire_fault(void)
{
    int sig;
    int r;

    if (!fault_armed || S.tick != fault_arm.at_tick || fault_arm.fault == SIM_FAULT_F8) {   /* T-07b: fire_f8's */
        return;
    }
    sig = fault_arm.fault == SIM_FAULT_F2 ? SIGKILL : SIGSTOP;
    r = kill(-(pid_t)fault_arm.pgid, sig);
    sim_rule_fault(&S, fault_arm.fault, fault_arm.pgid, r == 0 ? 1u : 0u, 0);
    fault_armed = 0;   /* delivered once */
    (void)sim_marks_faults(&S, &marked_rec, mark);   /* T-04d R166: its fault mark, if it was recorded */
}

/* Step 10, part 1b (T-07b, R328 item 3, R346 Q-D2): the armed F8 at f8_at_tick, right after the armed F2/F3's place:
 * SIGKILL to the controller's group (kill() doesn't block), recorded as FAULT F8, then its fault mark. */
static void fire_f8(void)
{
    int ok;

    if (!fault_armed || fault_arm.fault != SIM_FAULT_F8 || S.tick != fault_arm.at_tick) {
        return;
    }
    ok = kill(-(pid_t)fault_arm.pgid, SIGKILL) == 0;
    sim_rule_fault(&S, SIM_FAULT_F8, fault_arm.pgid, ok ? 1u : 0u, 0);
    fault_armed = 0;   /* F8 is delivered once */
    (void)sim_marks_faults(&S, &marked_rec, mark);   /* its fault mark (8), if it was recorded */
}

/* ---- T-11b: REJECT records (spec D8.5 (a), D3.4; docs/trace-format.md, "REJECT and the allowance records") ------ */

/* The four handlers that can refuse a message for its content or size are set in their tables through these wrappers.
 * Each calls its handler unchanged and gives the core what it returned, and the message's pid and size, for the core's
 * rule (sim_reject_note_*). No I/O here. */
static int motor_write_rec(resmgr_context_t *ctp, io_write_t *msg, RESMGR_OCB_T *ocb)
{
    uint64_t rejected_before = S.st.rejected;
    size_t nbytes = _IO_WRITE_GET_NBYTES(msg);
    int status = motor_write(ctp, msg, ocb);

    sim_reject_note_motor(&S, rejected_before, (int32_t)ctp->info.pid, nbytes);
    return status;
}

static int log_write_rec(resmgr_context_t *ctp, io_write_t *msg, RESMGR_OCB_T *ocb)
{
    size_t nbytes = _IO_WRITE_GET_NBYTES(msg);
    int status = log_write(ctp, msg, ocb);

    sim_reject_note_log(&S, status, (int32_t)ctp->info.pid, nbytes);
    return status;
}

static int lidar_read_rec(resmgr_context_t *ctp, io_read_t *msg, RESMGR_OCB_T *ocb)
{
    size_t nbytes = _IO_READ_GET_NBYTES(msg);
    int status = lidar_read(ctp, msg, ocb);

    sim_reject_note_read(&S, SIM_DEV_LIDAR, status, (int32_t)ctp->info.pid, nbytes);
    return status;
}

static int scan_read_rec(resmgr_context_t *ctp, io_read_t *msg, RESMGR_OCB_T *ocb)
{
    size_t nbytes = _IO_READ_GET_NBYTES(msg);
    int status = scan_read(ctp, msg, ocb);

    sim_reject_note_read(&S, SIM_DEV_SCAN, status, (int32_t)ctp->info.pid, nbytes);
    return status;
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
    uint64_t deadline = deadline_ns;                 /* T-07: the deadline armed for this pulse */
    uint32_t msgs = dispatched - dispatched_at_tick - 1u;   /* T-07: this pulse itself is not counted */

    dispatched_at_tick = dispatched;
    int over = sim_tick(&S, now);

    sim_marks_cycle(&S, mark);                       /* T-04d R166: the cycle mark, then the step's fault marks */
    (void)sim_marks_faults(&S, &marked_rec, mark);
    if (!over && arm_next(now) != 0) {
        arm_failed = 1;
    }
    fire_fault();       /* step 10 (docs/scenario-format.md), also at the last tick */
    fire_f8();          /* T-07b: step 10's F8, after the armed F2/F3's place (R328 item 3) */
    release_held_reads();   /* T-07 F6 variant b: at the fault's end only, before the log replies */
    reply_due_logs();
    sim_cycle_done(&S, deadline, now_ns(), msgs);   /* T-07: the tick's CYCLE record, after step 10 */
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
    fprintf(stderr, "simd: %s\nusage: simd --scenario FILE [--replay ACCEPT_LOG] [--label L] [--prefix P]\n", why);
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

/* T-11 (D7.4 (a), R366 item 6): the first max bytes of path at most, in a new buffer, whatever the file's size: the
 * scenario parser then refuses a file over its limit with its own reason. NULL with a message on failure. */
static char *read_head(const char *path, size_t max, size_t *len)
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
    n = fread(buf, 1, max, f);
    if (ferror(f)) {
        fprintf(stderr, "simd: %s: read error\n", path);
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
    const char *prefix = NULL;      /* T-11 (D6.6 (a)): --prefix P; SIM_DEV_PREFIX when not given */
    char motor_path[SIM_PREFIX_MAX + 8], lidar_path[SIM_PREFIX_MAX + 8], log_path[SIM_PREFIX_MAX + 8];
    char ctl_path[SIM_PREFIX_MAX + 8], scan_path[SIM_PREFIX_MAX + 8], what[SIM_PREFIX_MAX + 32];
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
    struct sim_cycle_rec *cyc;
    struct sim_tick2d_rec *rec2d;   /* T-17 (R361 item 4, R362 item 6): the full scan's records, a 2D run only */
    struct sim_reject_rec *rej;     /* T-11b (D8.6 (a)): the REJECT records' own buffer */
    struct sched_param sp = { .sched_priority = SIMD_PRIO };
    resmgr_attr_t rattr;
    dispatch_t *dpp;
    dispatch_context_t *ctp;
    struct sigevent ev;
    uint64_t wall0;
    int chid;
    int motor_id;
    int lidar_id;
    int log_id;
    int ctl_id;
    int scan_id = -1;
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
        } else if (strcmp(argv[i], "--prefix") == 0 && prefix == NULL) {
            prefix = argv[i + 1];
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
    if (prefix == NULL) {
        prefix = SIM_DEV_PREFIX;
    } else if (!sim_prefix_ok(prefix)) {
        return usage("--prefix must be 1 to 4 parts [a-z][a-z0-9_]{0,15}, each after a /, 48 characters at most");
    }
    buf = read_head(scen_path, SIM_SCENARIO_V5_MAX_BYTES + 1u, &len);   /* T-11 (D7.4 (a)) */
    if (buf == NULL) {
        return 2;
    }
    sim_sha256_hex(buf, len, scen_sha);
    if (sim_scenario_parse(buf, len, &sc, err, sizeof err) != 0) {
        fprintf(stderr, "simd: scenario %s: %s\n", scen_path, err);
        return 2;
    }
    free(buf);
    if (sim_contract_version(&sc) != 5u && strcmp(prefix, SIM_DEV_PREFIX) != 0) {   /* R366 item 5, before attaching */
        fprintf(stderr, "simd: scenario %s: a contract-4 run attaches under %s only, not %s\n", scen_path,
                SIM_DEV_PREFIX, prefix);
        return 2;
    }
    snprintf(motor_path, sizeof motor_path, "%s/motor", prefix);   /* T-11 (D6.6 (a)): the five paths, once */
    snprintf(lidar_path, sizeof lidar_path, "%s/lidar", prefix);
    snprintf(log_path, sizeof log_path, "%s/log", prefix);
    snprintf(ctl_path, sizeof ctl_path, "%s/ctl", prefix);
    snprintf(scan_path, sizeof scan_path, "%s/scan", prefix);
    if (replay_path != NULL) {
        buf = read_file(replay_path, SIM_REPLAY_MAX_BYTES, &len);
        rp = calloc(SIM_REPLAY_MAX_ENTRIES, sizeof *rp);
        if (buf == NULL || rp == NULL) {
            return 2;
        }
        sim_sha256_hex(buf, len, replay_sha);
        if (sim_replay_parse_form(buf, len, sc.ticks_total, (int)sc.plant_2d, rp, SIM_REPLAY_MAX_ENTRIES, &nrp, err,
                                  sizeof err) != 0) {   /* T-17: the log in the scenario's form */
            fprintf(stderr, "simd: accept log %s: %s\n", replay_path, err);
            return 2;
        }
        free(buf);
    }
    rec = calloc((size_t)sc.ticks_total + 1, sizeof *rec);
    trev = calloc(SIM_TREV_CAP, sizeof *trev);
    stalls = calloc(SIM_STALL_CAP, sizeof *stalls);
    cyc = calloc((size_t)sc.ticks_total + 1, sizeof *cyc);   /* T-07: CYCLE's own buffer */
    rec2d = sc.plant_2d ? calloc((size_t)sc.ticks_total + 1, sizeof *rec2d) : NULL;   /* T-17: a 2D run only */
    if (rec == NULL || trev == NULL || stalls == NULL || cyc == NULL || (sc.plant_2d && rec2d == NULL)) {
        fprintf(stderr, "simd: out of memory for the trace (%u ticks)\n", sc.ticks_total);
        return 1;
    }
    rej = calloc(SIM_REJECT_CAP, sizeof *rej);
    if (rej == NULL) {
        fprintf(stderr, "simd: out of memory for the REJECT records\n");
        return 1;
    }
    sim_init(&S, &sc, replay_path != NULL ? SIM_MODE_REPLAY : SIM_MODE_LIVE, rec, trev, SIM_TREV_CAP, stalls,
             SIM_STALL_CAP, rp, nrp);
    sim_new_form(&S, cyc);   /* T-07 (D8.7 (a)): every run simd makes, live or replay, is in the new form */
    S.prefix = prefix;       /* T-11 (D6.6 (a)): LAUNCH prints it */
    sim_reject_buffer(&S, rej, SIM_REJECT_CAP);   /* T-11b (D8.6 (a)): every simd run, live or replay */
    if (sc.plant_2d) {
        sim_full_scan(&S, rec2d);   /* T-17: before tick 0, so tick 0 fills rec2d[0] */
    }
    sim_print_head(stdout, label, scen_sha, base_name(scen_path), &sc, S.mode,
                   replay_path != NULL ? replay_sha : NULL, replay_path != NULL ? base_name(replay_path) : NULL, nrp);
    sim_print_launch(stdout, &S);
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
    motor_io_funcs.write = motor_write_rec;   /* T-11b: REJECT records */
    motor_io_funcs.read = motor_read;
    motor_io_funcs.devctl = motor_devctl;
    motor_io_funcs.close_ocb = motor_close_ocb;
    iofunc_attr_init(&motor_attr, S_IFCHR | 0666, NULL, NULL);
    load_motor_secpol();   /* F4 (T-03b): before the attach; motor_perm stays NULL unless a policy is in force */
    /* Use secpol_resmgr_attach when libsecpol is present (so the open-mode pass records the motor mount point and the
     * enforcing image applies the policy), else the plain resmgr_attach -- the sim image carries no libsecpol. */
    if (p_resmgr_attach != NULL) {
        motor_id = p_resmgr_attach(NULL, dpp, &rattr, motor_path, _FTYPE_ANY, 0, &motor_connect_funcs,
                                   &motor_io_funcs, &motor_attr, NULL);
    } else {
        motor_id = resmgr_attach(dpp, &rattr, motor_path, _FTYPE_ANY, 0, &motor_connect_funcs,
                                 &motor_io_funcs, &motor_attr);
    }
    if (motor_id == -1) {
        snprintf(what, sizeof what, "resmgr_attach %s", motor_path);
        return fail(what);
    }
    iofunc_func_init(_RESMGR_CONNECT_NFUNCS, &lidar_connect_funcs, _RESMGR_IO_NFUNCS, &lidar_io_funcs);
    lidar_connect_funcs.open = lidar_open;
    lidar_io_funcs.read = lidar_read_rec;     /* T-11b */
    lidar_io_funcs.write = lidar_write;
    lidar_io_funcs.devctl = lidar_devctl;
    lidar_io_funcs.unblock = lidar_unblock;       /* T-07 F6 variant b */
    lidar_io_funcs.close_dup = lidar_close_dup;   /* T-07 F6 variant b */
    iofunc_attr_init(&lidar_attr, S_IFCHR | 0444, NULL, NULL);
    lidar_id = resmgr_attach(dpp, &rattr, lidar_path, _FTYPE_ANY, 0, &lidar_connect_funcs, &lidar_io_funcs,
                             &lidar_attr);
    if (lidar_id == -1) {
        snprintf(what, sizeof what, "resmgr_attach %s", lidar_path);
        return fail(what);
    }
    iofunc_func_init(_RESMGR_CONNECT_NFUNCS, &log_connect_funcs, _RESMGR_IO_NFUNCS, &log_io_funcs);
    log_connect_funcs.open = log_open;
    log_io_funcs.write = log_write_rec;       /* T-11b */
    log_io_funcs.read = log_read;
    log_io_funcs.devctl = log_devctl;
    log_io_funcs.unblock = log_unblock;
    log_io_funcs.close_dup = log_close_dup;
    iofunc_attr_init(&log_attr, S_IFCHR | 0222, NULL, NULL);
    log_id = resmgr_attach(dpp, &rattr, log_path, _FTYPE_ANY, 0, &log_connect_funcs, &log_io_funcs, &log_attr);
    if (log_id == -1) {
        snprintf(what, sizeof what, "resmgr_attach %s", log_path);
        return fail(what);
    }
    iofunc_func_init(_RESMGR_CONNECT_NFUNCS, &ctl_connect_funcs, _RESMGR_IO_NFUNCS, &ctl_io_funcs);
    ctl_connect_funcs.open = ctl_open;
    ctl_io_funcs.write = ctl_write;
    ctl_io_funcs.read = ctl_read;
    ctl_io_funcs.devctl = ctl_devctl;
    iofunc_attr_init(&ctl_attr, S_IFCHR | 0200, NULL, NULL);
    ctl_id = resmgr_attach(dpp, &rattr, ctl_path, _FTYPE_ANY, 0, &ctl_connect_funcs, &ctl_io_funcs, &ctl_attr);
    if (ctl_id == -1) {
        snprintf(what, sizeof what, "resmgr_attach %s", ctl_path);
        return fail(what);
    }
    if (sim_scan_attached(&S.sc)) {   /* T-11 (D6.5 (a), R366 item 2): a contract-5 run of the 2D form only */
        iofunc_func_init(_RESMGR_CONNECT_NFUNCS, &scan_connect_funcs, _RESMGR_IO_NFUNCS, &scan_io_funcs);
        scan_connect_funcs.open = scan_open;
        scan_io_funcs.read = scan_read_rec;   /* T-11b */
        scan_io_funcs.write = scan_write;
        scan_io_funcs.devctl = scan_devctl;
        scan_io_funcs.unblock = scan_unblock;
        scan_io_funcs.close_dup = scan_close_dup;
        iofunc_attr_init(&scan_attr, S_IFCHR | 0444, NULL, NULL);
        scan_id = resmgr_attach(dpp, &rattr, scan_path, _FTYPE_ANY, 0, &scan_connect_funcs, &scan_io_funcs,
                                &scan_attr);
        if (scan_id == -1) {
            snprintf(what, sizeof what, "resmgr_attach %s", scan_path);
            return fail(what);
        }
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
    sim_marks_cycle(&S, mark);                       /* T-04d R166: cycle 0's mark and its fault marks (F5) */
    (void)sim_marks_faults(&S, &marked_rec, mark);
    deadline_ns = wall0;
    if (arm_next(wall0) != 0) {
        return fail("timer_settime");
    }
    sim_cycle_done(&S, wall0, now_ns(), 0);   /* T-07: tick 0's record: its deadline is the arm time; no message yet */
    while (!S.done && !arm_failed) {
        dispatch_context_t *c = dispatch_block(ctp);

        if (c == NULL) {
            if (errno == EINTR) {
                continue;
            }
            return fail("dispatch_block");
        }
        ctp = c;
        dispatched++;   /* T-07: a message or pulse handled; on_tick counts them per cycle */
        dispatch_handler(ctp);
    }
    timer_delete(tick_timer);
    S.done = 1;   /* R33d: from here on nothing is recorded (e.g. the writer's close during the detach) */
    for (int i = 0; i < (int)SIM_LOG_PENDING_MAX; i++) {
        if (S.logw[i].used) {
            MsgError(logwait[i].rcvid, EIO);   /* still waiting at the end: the LOG line says end */
        }
    }
    for (int i = 0; i < SIM_LIDAR_HELD_MAX; i++) {   /* T-07 F6 variant b: still held at the end */
        if (lidarwait[i].used) {
            MsgError(lidarwait[i].rcvid, EIO);
        }
    }
    for (int i = 0; i < SIM_LIDAR_HELD_MAX; i++) {   /* T-11: the scan's, likewise */
        if (scanwait[i].used) {
            MsgError(scanwait[i].rcvid, EIO);
        }
    }
    resmgr_detach(dpp, motor_id, _RESMGR_DETACH_ALL);
    resmgr_detach(dpp, lidar_id, _RESMGR_DETACH_ALL);
    resmgr_detach(dpp, log_id, _RESMGR_DETACH_ALL);
    resmgr_detach(dpp, ctl_id, _RESMGR_DETACH_ALL);
    if (scan_id != -1) {
        resmgr_detach(dpp, scan_id, _RESMGR_DETACH_ALL);
    }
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
