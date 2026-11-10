/*
 * /dev/sim/motor: the simulated motor's resource manager (T-01). Contract: docs/device-contract.md and
 * target/include/sim_motor.h.
 *
 * One thread, no locks: the dispatch loop serializes every handler and the expiry pulse, and no handler blocks.
 * The motor runs at SCHED_FIFO priority MOTOR_PRIO; the expiry timer's pulse carries the same priority.
 *
 *   open          a second open with write access while a writer exists -> EBUSY (single writer). A writer's open
 *                 sets state IDLE, v = 0, seq space restarts (R5).
 *   write         one struct sim_motor_cmd per call, validated in this order:
 *                   connection EXPIRED -> ETIMEDOUT (R6: every command on an expired connection)
 *                   size != 12 -> EMSGSIZE; bad magic -> EPROTO; bad version -> EPROTO
 *                   |velocity| > 2000 -> EINVAL; seq <= last accepted -> EINVAL
 *                 A rejected command changes nothing but the rejected counter and the reason; it never renews the
 *                 lease. An accepted command sets v, seq and the lease time, and state OK.
 *   expiry        every 5 ms (R10): state OK and now - last_accept >= 100 ms -> v = 0, state EXPIRED (latched).
 *   close / death the writer's close_ocb -> v = 0, state DISCONNECTED, slot freed (R15: not before).
 *   devctl        DCMD_SIM_MOTOR_STATUS and DCMD_SIM_MOTOR_EVENTS (R4), read-only, any fd.
 *   read          not part of the contract: ENOSYS.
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

#include "sim_motor.h"

#define MOTOR_PRIO 40

static resmgr_connect_funcs_t connect_funcs;
static resmgr_io_funcs_t io_funcs;
static iofunc_attr_t attr;

/* All motor state; touched only from the dispatch thread. */
static iofunc_ocb_t *writer_ocb;        /* the single writer's OCB, or NULL */
static struct sim_motor_status st;
static struct sim_motor_events evlog;   /* ring: next slot is total % RING */

static uint64_t now_ns(void)
{
    struct timespec ts;

    clock_gettime(CLOCK_MONOTONIC, &ts);
    return (uint64_t)ts.tv_sec * 1000000000ULL + (uint64_t)ts.tv_nsec;
}

static void record(uint64_t t, uint32_t type, uint32_t seq, uint32_t reason)
{
    struct sim_motor_event *e = &evlog.ev[evlog.total % SIM_MOTOR_EVENT_RING];

    e->t_ns = t;
    e->type = type;
    e->seq = seq;
    e->velocity_mm_s = st.commanded_velocity_mm_s;
    e->reason = reason;
    evlog.total++;
}

static void set_state(uint32_t s, uint64_t t)
{
    if (st.state != s) {
        st.state = s;
        st.last_state_change_ns = t;
    }
}

static int motor_open(resmgr_context_t *ctp, io_open_t *msg, RESMGR_HANDLE_T *handle, void *extra)
{
    int wants_write = (msg->connect.ioflag & _IO_FLAG_WR) != 0;
    int status;

    if (wants_write && writer_ocb != NULL) {
        return EBUSY;
    }
    status = iofunc_open_default(ctp, msg, handle, extra);
    if (status != EOK || !wants_write) {
        return status;
    }
    writer_ocb = resmgr_ocb(ctp);
    if (writer_ocb == NULL) {
        return EIO;
    }
    uint64_t t = now_ns();
    st.writer_connected = 1;
    st.commanded_velocity_mm_s = 0;
    st.last_accepted_seq = 0;
    st.last_reject_reason = SIM_MOTOR_REASON_NONE;
    set_state(SIM_MOTOR_IDLE, t);
    record(t, SIM_MOTOR_EV_WRITER_OPEN, 0, 0);
    return EOK;
}

static int reject(uint32_t reason, uint32_t seq, int err)
{
    st.rejected++;
    st.last_reject_reason = reason;
    record(now_ns(), SIM_MOTOR_EV_REJECT, seq, reason);
    return err;
}

static int motor_write(resmgr_context_t *ctp, io_write_t *msg, RESMGR_OCB_T *ocb_v)
{
    iofunc_ocb_t *ocb = (iofunc_ocb_t *)ocb_v;
    struct sim_motor_cmd cmd;
    size_t nbytes;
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
    nbytes = _IO_WRITE_GET_NBYTES(msg);
    if (st.state == SIM_MOTOR_EXPIRED) {
        return reject(SIM_MOTOR_REASON_EXPIRED, 0, ETIMEDOUT);
    }
    if (nbytes != sizeof cmd) {
        return reject(SIM_MOTOR_REASON_SIZE, 0, EMSGSIZE);
    }
    if (resmgr_msgget(ctp, &cmd, sizeof cmd, sizeof msg->i) != (ssize_t)sizeof cmd) {
        return EIO;
    }
    if (cmd.magic != SIM_MOTOR_MAGIC) {
        return reject(SIM_MOTOR_REASON_MAGIC, cmd.seq, EPROTO);
    }
    if (cmd.version != SIM_MOTOR_VERSION) {
        return reject(SIM_MOTOR_REASON_VERSION, cmd.seq, EPROTO);
    }
    if (cmd.velocity_mm_s > SIM_MOTOR_VMAX_MM_S || cmd.velocity_mm_s < -SIM_MOTOR_VMAX_MM_S) {
        return reject(SIM_MOTOR_REASON_VELOCITY, cmd.seq, EINVAL);
    }
    if (cmd.seq <= st.last_accepted_seq) {
        return reject(SIM_MOTOR_REASON_SEQ, cmd.seq, EINVAL);
    }

    uint64_t t = now_ns();
    st.commanded_velocity_mm_s = cmd.velocity_mm_s;
    st.last_accepted_seq = cmd.seq;
    st.last_accept_ns = t;
    st.accepted++;
    set_state(SIM_MOTOR_OK, t);
    record(t, SIM_MOTOR_EV_ACCEPT, cmd.seq, 0);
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
        st_out = st;
        data = &st_out;
        n = sizeof st_out;
        break;
    case (unsigned)DCMD_SIM_MOTOR_EVENTS: {
        uint64_t count = evlog.total < SIM_MOTOR_EVENT_RING ? evlog.total : SIM_MOTOR_EVENT_RING;
        uint64_t first = evlog.total - count;

        memset(&ev_out, 0, sizeof ev_out);
        ev_out.total = evlog.total;
        ev_out.count = (uint32_t)count;
        for (uint64_t i = 0; i < count; i++) {
            ev_out.ev[i] = evlog.ev[(first + i) % SIM_MOTOR_EVENT_RING];
        }
        data = &ev_out;
        n = sizeof ev_out;
        break;
    }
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
        uint64_t t = now_ns();

        writer_ocb = NULL;
        st.writer_connected = 0;
        st.commanded_velocity_mm_s = 0;
        st.disconnected++;
        set_state(SIM_MOTOR_DISCONNECTED, t);
        record(t, SIM_MOTOR_EV_DISCONNECTED, 0, 0);
    }
    return iofunc_close_ocb_default(ctp, reserved, ocb);
}

/* The 5 ms lease check (R10). The client plays no part in expiry. */
static int expiry_check(message_context_t *ctp, int code, unsigned flags, void *handle)
{
    (void)ctp;
    (void)code;
    (void)flags;
    (void)handle;
    if (st.state == SIM_MOTOR_OK) {
        uint64_t t = now_ns();

        if (t - st.last_accept_ns >= SIM_MOTOR_LEASE_NS) {
            st.commanded_velocity_mm_s = 0;
            st.expired++;
            set_state(SIM_MOTOR_EXPIRED, t);
            record(t, SIM_MOTOR_EV_EXPIRED, 0, 0);
        }
    }
    return 0;
}

static int fail(const char *what)
{
    fprintf(stderr, "sim_motor: %s failed: %s\n", what, strerror(errno));
    return 1;
}

int main(void)
{
    struct sched_param sp = { .sched_priority = MOTOR_PRIO };
    resmgr_attr_t rattr;
    dispatch_t *dpp;
    dispatch_context_t *ctp;
    struct sigevent ev;
    struct itimerspec its;
    timer_t tid;
    int code;
    int coid;
    int err;

    st.struct_version = 1;
    st.state = SIM_MOTOR_IDLE;
    err = pthread_setschedparam(pthread_self(), SCHED_FIFO, &sp);
    if (err != 0) {
        errno = err;
        return fail("pthread_setschedparam");
    }
    dpp = dispatch_create();
    if (dpp == NULL) {
        return fail("dispatch_create");
    }
    iofunc_func_init(_RESMGR_CONNECT_NFUNCS, &connect_funcs, _RESMGR_IO_NFUNCS, &io_funcs);
    connect_funcs.open = motor_open;
    io_funcs.write = motor_write;
    io_funcs.read = motor_read;
    io_funcs.devctl = motor_devctl;
    io_funcs.close_ocb = motor_close_ocb;
    iofunc_attr_init(&attr, S_IFCHR | 0666, NULL, NULL);
    memset(&rattr, 0, sizeof rattr);
    rattr.nparts_max = 2;
    rattr.msg_max_size = 2048;
    if (resmgr_attach(dpp, &rattr, SIM_MOTOR_PATH, _FTYPE_ANY, 0, &connect_funcs, &io_funcs, &attr) == -1) {
        return fail("resmgr_attach");
    }
    code = pulse_attach(dpp, MSG_FLAG_ALLOC_PULSE, 0, expiry_check, NULL);
    coid = code == -1 ? -1 : message_connect(dpp, MSG_FLAG_SIDE_CHANNEL);
    if (coid == -1) {
        return fail("pulse_attach/message_connect");
    }
    SIGEV_PULSE_INIT(&ev, coid, MOTOR_PRIO, code, 0);
    if (timer_create(CLOCK_MONOTONIC, &ev, &tid) == -1) {
        return fail("timer_create");
    }
    its.it_value.tv_sec = 0;
    its.it_value.tv_nsec = (long)SIM_MOTOR_EXPIRY_CHECK_NS;
    its.it_interval = its.it_value;
    if (timer_settime(tid, 0, &its, NULL) == -1) {
        return fail("timer_settime");
    }
    ctp = dispatch_context_alloc(dpp);
    if (ctp == NULL) {
        return fail("dispatch_context_alloc");
    }
    for (;;) {
        ctp = dispatch_block(ctp);
        if (ctp == NULL) {
            return fail("dispatch_block");
        }
        dispatch_handler(ctp);
    }
}
