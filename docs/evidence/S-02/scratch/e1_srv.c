/* e1_srv.c: throwaway, not product code (S-02 E1, R186; docs/evidence/S-02/plan.md section 3, "E1"; R299).
 *
 * A scratch resource manager at /dev/e1 for E1's pass condition. It is built only for stop Q1's scratch image, never
 * for the lab. Its structure is the lab's own simd's (target/sim/simd.c: the channel flags, the one dispatch thread,
 * the deferred log write, the unblock and close_dup handlers); the QNX calls are used as the QNX 8.0 docs describe
 * them (com.qnx.doc.neutrino.lib_ref: ChannelCreate, MsgReply, MsgReplyv, MsgError, MsgInfo, timer_create,
 * timer_settime; com.qnx.doc.neutrino.resmgr, messages_Sample_IO_DEVCTL.html, for the devctl reply's layout: the
 * io_devctl reply header, then the data). No QNX sample or tutorial code is copied.
 *
 * Writes: an accepted write is deferred (_RESMGR_NOREPLY) and replied with its own byte count at its due tick:
 * due = accept tick + delay(nbytes), a fixed table by size (delay_ticks below), so writes of different sizes are
 * replied out of their accept order. At most E1_PENDING_MAX (32) writes wait; another gets EAGAIN and makes no W
 * record (only SUMMARY's eagain count). Outcomes: replied (MsgReply returned 0), lost (MsgReply returned -1),
 * unblocked (the client asked to stop waiting: a signal, or its death; MsgError EINTR), closed (its descriptor was
 * closed: MsgError EBADF), end (still waiting when the server ends: MsgError EIO).
 * Devctls: DCMD_E1_ECHO is deferred on a second one-shot timer, odd values by 4 ms ("just under 5 ms", D9.5's adapter,
 * docs/spec-v1.md:1966), even values by 1 ms, and replied with value * 1000 + 7, the data of its own request.
 * DCMD_E1_PENDING is answered at once with the number of writes waiting (the client uses it to know its writes wait).
 * DCMD_E1_END ends the run. The run also ends at tick E1_MAX_TICKS, so the server always ends.
 * Records are kept in memory and printed after the run, as the server's own section (each field is a decimal number
 * unless named otherwise):
 *   === CRASHLAB BEGIN e1_srv
 *   E1SRV start tick_ns=10000000 pending_max=32 max_ticks=6000 prio=40 flags=fixed_priority,unblock,disconnect
 *   W seq=<n> tick=<accept tick> bytes=<n> pid=<pid> slot=<0..31> delay=<ticks|never> due=<tick|never>
 *     outcome=<replied|lost|unblocked|closed|end> done=<tick> rc=<reply call's result> errno=<n>
 *   D seq=<n> pid=<pid> in=<v> out=<v> recv_ns=<n> due_ns=<n> reply_ns=<n> outcome=<replied|lost|unblocked|end>
 *     rc=<n> errno=<n>
 *   SUMMARY ticks=<n> writes=<n> devctls=<n> eagain=<n> w_dropped=<n> d_dropped=<n> pending_at_end=<n> end=<client|max_ticks|error>
 *   === CRASHLAB END e1_srv rc=<n>
 * (A W or D line is one line; it is shown on two here.) Times are CLOCK_MONOTONIC nanoseconds of the guest.
 */
#include <devctl.h>
#include <errno.h>
#include <pthread.h>
#include <sched.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/dispatch.h>
#include <sys/iofunc.h>
#include <sys/neutrino.h>
#include <time.h>
#include <unistd.h>

#define E1_PATH "/dev/e1"
#define E1_PRIO 40
#define E1_CHANNEL_FLAGS (_NTO_CHF_FIXED_PRIORITY | _NTO_CHF_UNBLOCK | _NTO_CHF_DISCONNECT)
#define E1_TICK_NS 10000000ULL
#define E1_PENDING_MAX 32
#define E1_MAX_TICKS 6000u
#define E1_MAX_BYTES 256u
#define E1_WREC_MAX 256u
#define E1_DREC_MAX 32u
#define E1_DSLOTS 8
#define E1_NEVER UINT32_MAX
#define E1_REC_NONE UINT32_MAX

/* The client's copy of these three is in e1_cli.c. */
#define DCMD_E1_ECHO __DIOTF(_DCMD_MISC, 0x41, uint32_t)
#define DCMD_E1_PENDING __DIOF(_DCMD_MISC, 0x42, uint32_t)
#define DCMD_E1_END __DIOT(_DCMD_MISC, 0x43, uint32_t)

enum { O_NONE, O_REPLIED, O_LOST, O_UNBLOCKED, O_CLOSED, O_END };
static const char *const outcome_name[] = { "none", "replied", "lost", "unblocked", "closed", "end" };

struct wrec {
    uint32_t seq, tick, bytes, slot, delay, due, done;
    int32_t pid;
    int rc, err, outcome;
};
struct drec {
    uint32_t seq, in, out;
    int32_t pid;
    uint64_t recv_ns, due_ns, reply_ns;
    int rc, err, outcome;
};
static struct wrec W[E1_WREC_MAX];
static struct drec Dr[E1_DREC_MAX];
static uint32_t nw, nd, w_dropped, d_dropped, eagain_count;

static struct {
    int used;
    rcvid_t rcvid;
    int32_t scoid, coid;
    uint32_t nbytes, due, rec;
} P[E1_PENDING_MAX];
static uint32_t npending;

static struct {
    int used;
    rcvid_t rcvid;
    uint32_t in, rec;
    uint64_t due_ns;
} DP[E1_DSLOTS];

static uint32_t tick;
static uint32_t pending_at_end;
static int ending;
static const char *end_reason = "error";
static timer_t tick_timer, dev_timer;

static resmgr_connect_funcs_t connect_funcs;
static resmgr_io_funcs_t io_funcs;
static iofunc_attr_t attr;

static uint64_t now_ns(void)
{
    struct timespec ts;

    clock_gettime(CLOCK_MONOTONIC, &ts);
    return (uint64_t)ts.tv_sec * 1000000000ULL + (uint64_t)ts.tv_nsec;
}

/* The fixed delay table, by the write's size: each case of e1_cli.c uses its own size range. */
static uint32_t delay_ticks(uint32_t nbytes)
{
    static const uint32_t order[8] = { 9, 2, 6, 1, 8, 3, 7, 4 };

    if (nbytes < 64) {
        return order[nbytes % 8];   /* 1..63: replies out of accept order (case d) */
    }
    if (nbytes < 96) {
        return 40;                  /* 64..95: 400 ms (case a's other write, case g) */
    }
    if (nbytes < 128) {
        return 300;                 /* 96..127: 3 s (cases a and b: signalled or killed while waiting) */
    }
    if (nbytes < 192) {
        return 150;                 /* 128..191: 1.5 s (case c: 32 writes waiting at once) */
    }
    return E1_NEVER;                /* 192..256: never due (case f: still waiting at the end) */
}

static void resolve_write(int i, int outcome, int rc, int err)
{
    uint32_t r = P[i].rec;

    if (r != E1_REC_NONE) {
        W[r].outcome = outcome;
        W[r].done = tick;
        W[r].rc = rc;
        W[r].err = err;
    }
    P[i].used = 0;
    npending--;
}

static void resolve_devctl(int i, int outcome, int rc, int err)
{
    uint32_t r = DP[i].rec;

    if (r != E1_REC_NONE) {
        Dr[r].outcome = outcome;
        Dr[r].reply_ns = now_ns();
        Dr[r].rc = rc;
        Dr[r].err = err;
    }
    DP[i].used = 0;
}

static int e1_write(resmgr_context_t *ctp, io_write_t *msg, RESMGR_OCB_T *ocb)
{
    uint32_t nbytes;
    int status = iofunc_write_verify(ctp, msg, (iofunc_ocb_t *)ocb, NULL);
    int i;

    if (status != EOK) {
        return status;
    }
    if ((msg->i.xtype & _IO_XTYPE_MASK) != _IO_XTYPE_NONE) {
        return ENOSYS;
    }
    nbytes = (uint32_t)_IO_WRITE_GET_NBYTES(msg);
    if (nbytes == 0) {
        return EINVAL;
    }
    if (nbytes > E1_MAX_BYTES) {
        return EMSGSIZE;
    }
    if (npending >= E1_PENDING_MAX) {
        eagain_count++;
        return EAGAIN;   /* not recorded as a write (the pending limit) */
    }
    for (i = 0; i < E1_PENDING_MAX && P[i].used; i++) {
    }
    P[i].used = 1;
    P[i].rcvid = ctp->rcvid;
    P[i].scoid = ctp->info.scoid;
    P[i].coid = ctp->info.coid;
    P[i].nbytes = nbytes;
    P[i].due = delay_ticks(nbytes) == E1_NEVER ? E1_NEVER : tick + delay_ticks(nbytes);
    npending++;
    if (nw < E1_WREC_MAX) {
        P[i].rec = nw;
        W[nw] = (struct wrec){ .seq = nw + 1, .tick = tick, .bytes = nbytes, .slot = (uint32_t)i,
                               .delay = delay_ticks(nbytes), .due = P[i].due, .done = 0, .pid = ctp->info.pid,
                               .rc = 0, .err = 0, .outcome = O_NONE };
        nw++;
    } else {
        P[i].rec = E1_REC_NONE;
        w_dropped++;
    }
    return _RESMGR_NOREPLY;   /* deferred: on_tick replies at the due tick */
}

static void arm_dev_timer(void)
{
    struct itimerspec its;
    uint64_t first = 0;

    for (int i = 0; i < E1_DSLOTS; i++) {
        if (DP[i].used && (first == 0 || DP[i].due_ns < first)) {
            first = DP[i].due_ns;
        }
    }
    memset(&its, 0, sizeof its);   /* all zero disarms the timer */
    if (first != 0) {
        its.it_value.tv_sec = (time_t)(first / 1000000000ULL);
        its.it_value.tv_nsec = (long)(first % 1000000000ULL);
    }
    (void)timer_settime(dev_timer, TIMER_ABSTIME, &its, NULL);
}

static int e1_devctl(resmgr_context_t *ctp, io_devctl_t *msg, RESMGR_OCB_T *ocb)
{
    int status = iofunc_devctl_default(ctp, msg, (iofunc_ocb_t *)ocb);
    uint64_t t;
    uint32_t v;
    int i;

    if (status != _RESMGR_DEFAULT) {
        return status;
    }
    switch ((unsigned)msg->i.dcmd) {
    case (unsigned)DCMD_E1_ECHO:
        if (msg->i.nbytes < sizeof v) {
            return EINVAL;
        }
        memcpy(&v, _IO_INPUT_PAYLOAD(msg), sizeof v);
        for (i = 0; i < E1_DSLOTS && DP[i].used; i++) {
        }
        if (i == E1_DSLOTS) {
            return EAGAIN;
        }
        t = now_ns();   /* receipt, by the server's clock */
        DP[i].used = 1;
        DP[i].rcvid = ctp->rcvid;
        DP[i].in = v;
        DP[i].due_ns = t + ((v & 1u) ? 4000000ULL : 1000000ULL);
        if (nd < E1_DREC_MAX) {
            DP[i].rec = nd;
            Dr[nd] = (struct drec){ .seq = nd + 1, .in = v, .out = 0, .pid = ctp->info.pid, .recv_ns = t,
                                    .due_ns = DP[i].due_ns, .reply_ns = 0, .rc = 0, .err = 0, .outcome = O_NONE };
            nd++;
        } else {
            DP[i].rec = E1_REC_NONE;
            d_dropped++;
        }
        arm_dev_timer();
        return _RESMGR_NOREPLY;   /* deferred: on_dev_timer replies */
    case (unsigned)DCMD_E1_PENDING:
        if (msg->i.nbytes < sizeof v) {
            return EINVAL;
        }
        v = npending;
        memset(&msg->o, 0, sizeof msg->o);
        msg->o.nbytes = sizeof v;
        memcpy(_IO_OUTPUT_PAYLOAD(msg), &v, sizeof v);
        return _RESMGR_PTR(ctp, &msg->o, sizeof msg->o + sizeof v);
    case (unsigned)DCMD_E1_END:
        ending = 1;
        end_reason = "client";
        memset(&msg->o, 0, sizeof msg->o);
        return _RESMGR_PTR(ctp, &msg->o, sizeof msg->o);
    default:
        return ENOTTY;
    }
}

/* A waiting client asked to stop waiting (a signal or its death; the channel has _NTO_CHF_UNBLOCK): EINTR. */
static int e1_unblock(resmgr_context_t *ctp, io_pulse_t *msg, RESMGR_OCB_T *ocb)
{
    struct _msg_info info;
    int status = iofunc_unblock_default(ctp, msg, (iofunc_ocb_t *)ocb);
    int r;

    if (status != _RESMGR_DEFAULT) {
        return status;
    }
    for (int i = 0; i < E1_PENDING_MAX; i++) {
        if (P[i].used && P[i].rcvid == ctp->rcvid && MsgInfo(ctp->rcvid, &info) != -1 &&
            (info.flags & _NTO_MI_UNBLOCK_REQ) != 0) {
            r = MsgError(ctp->rcvid, EINTR);
            resolve_write(i, O_UNBLOCKED, r, r == -1 ? errno : 0);
        }
    }
    for (int i = 0; i < E1_DSLOTS; i++) {
        if (DP[i].used && DP[i].rcvid == ctp->rcvid && MsgInfo(ctp->rcvid, &info) != -1 &&
            (info.flags & _NTO_MI_UNBLOCK_REQ) != 0) {
            r = MsgError(ctp->rcvid, EINTR);
            resolve_devctl(i, O_UNBLOCKED, r, r == -1 ? errno : 0);
            arm_dev_timer();
        }
    }
    return _RESMGR_NOREPLY;
}

/* A descriptor closed: EBADF to every write waiting on that connection. */
static int e1_close_dup(resmgr_context_t *ctp, io_close_t *msg, RESMGR_OCB_T *ocb)
{
    int r;

    for (int i = 0; i < E1_PENDING_MAX; i++) {
        if (P[i].used && P[i].scoid == ctp->info.scoid && P[i].coid == ctp->info.coid) {
            r = MsgError(P[i].rcvid, EBADF);
            resolve_write(i, O_CLOSED, r, r == -1 ? errno : 0);
        }
    }
    return iofunc_close_dup_default(ctp, msg, (iofunc_ocb_t *)ocb);
}

static int on_tick(message_context_t *ctp, int code, unsigned flags, void *handle)
{
    int r;

    (void)ctp;
    (void)code;
    (void)flags;
    (void)handle;
    if (ending) {
        return 0;
    }
    tick++;
    for (int i = 0; i < E1_PENDING_MAX; i++) {
        if (P[i].used && P[i].due != E1_NEVER && P[i].due <= tick) {
            r = MsgReply(P[i].rcvid, (long)P[i].nbytes, NULL, 0);
            resolve_write(i, r == -1 ? O_LOST : O_REPLIED, r, r == -1 ? errno : 0);
        }
    }
    if (tick >= E1_MAX_TICKS) {
        ending = 1;
        end_reason = "max_ticks";
    }
    return 0;
}

static int on_dev_timer(message_context_t *ctp, int code, unsigned flags, void *handle)
{
    struct _io_devctl_reply o;
    uint64_t t = now_ns();
    uint32_t out;
    iov_t iov[2];
    int r;

    (void)ctp;
    (void)code;
    (void)flags;
    (void)handle;
    for (int i = 0; i < E1_DSLOTS; i++) {
        if (DP[i].used && DP[i].due_ns <= t) {
            out = DP[i].in * 1000u + 7u;
            memset(&o, 0, sizeof o);
            o.nbytes = sizeof out;
            SETIOV(&iov[0], &o, sizeof o);
            SETIOV(&iov[1], &out, sizeof out);
            r = MsgReplyv(DP[i].rcvid, EOK, iov, 2);
            if (DP[i].rec != E1_REC_NONE) {
                Dr[DP[i].rec].out = out;
            }
            resolve_devctl(i, r == -1 ? O_LOST : O_REPLIED, r, r == -1 ? errno : 0);
        }
    }
    arm_dev_timer();
    return 0;
}

static int fail(const char *what)
{
    fprintf(stderr, "e1_srv: %s failed: %s\n", what, strerror(errno));
    return 1;
}

static void print_records(int rc)
{
    printf("=== CRASHLAB BEGIN e1_srv\n");
    printf("E1SRV start tick_ns=%llu pending_max=%d max_ticks=%u prio=%d flags=fixed_priority,unblock,disconnect\n",
           (unsigned long long)E1_TICK_NS, E1_PENDING_MAX, E1_MAX_TICKS, E1_PRIO);
    for (uint32_t k = 0; k < nw; k++) {
        printf("W seq=%u tick=%u bytes=%u pid=%d slot=%u delay=", W[k].seq, W[k].tick, W[k].bytes, (int)W[k].pid,
               W[k].slot);
        if (W[k].delay == E1_NEVER) {
            printf("never due=never");
        } else {
            printf("%u due=%u", W[k].delay, W[k].due);
        }
        printf(" outcome=%s done=%u rc=%d errno=%d\n", outcome_name[W[k].outcome], W[k].done, W[k].rc, W[k].err);
    }
    for (uint32_t k = 0; k < nd; k++) {
        printf("D seq=%u pid=%d in=%u out=%u recv_ns=%llu due_ns=%llu reply_ns=%llu outcome=%s rc=%d errno=%d\n",
               Dr[k].seq, (int)Dr[k].pid, Dr[k].in, Dr[k].out, (unsigned long long)Dr[k].recv_ns,
               (unsigned long long)Dr[k].due_ns, (unsigned long long)Dr[k].reply_ns, outcome_name[Dr[k].outcome],
               Dr[k].rc, Dr[k].err);
    }
    printf("SUMMARY ticks=%u writes=%u devctls=%u eagain=%u w_dropped=%u d_dropped=%u pending_at_end=%u end=%s\n",
           tick, nw, nd, eagain_count, w_dropped, d_dropped, pending_at_end, end_reason);
    printf("=== CRASHLAB END e1_srv rc=%d\n", rc);
    fflush(stdout);
}

int main(void)
{
    struct sched_param sp = { .sched_priority = E1_PRIO };
    struct itimerspec its;
    resmgr_attr_t rattr;
    dispatch_t *dpp;
    dispatch_context_t *ctp;
    struct sigevent ev;
    int chid, id, code_tick, code_dev, coid, rc, r;

    rc = pthread_setschedparam(pthread_self(), SCHED_FIFO, &sp);
    if (rc != 0) {
        errno = rc;
        return fail("pthread_setschedparam");
    }
    chid = ChannelCreate(E1_CHANNEL_FLAGS);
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
    iofunc_func_init(_RESMGR_CONNECT_NFUNCS, &connect_funcs, _RESMGR_IO_NFUNCS, &io_funcs);
    io_funcs.write = e1_write;
    io_funcs.devctl = e1_devctl;
    io_funcs.unblock = e1_unblock;
    io_funcs.close_dup = e1_close_dup;
    iofunc_attr_init(&attr, S_IFCHR | 0666, NULL, NULL);
    code_tick = pulse_attach(dpp, MSG_FLAG_ALLOC_PULSE, 0, on_tick, NULL);
    code_dev = pulse_attach(dpp, MSG_FLAG_ALLOC_PULSE, 0, on_dev_timer, NULL);
    coid = (code_tick == -1 || code_dev == -1) ? -1 : message_connect(dpp, MSG_FLAG_SIDE_CHANNEL);
    if (coid == -1) {
        return fail("pulse_attach/message_connect");
    }
    SIGEV_PULSE_INIT(&ev, coid, E1_PRIO, code_tick, 0);
    if (timer_create(CLOCK_MONOTONIC, &ev, &tick_timer) == -1) {
        return fail("timer_create (tick)");
    }
    SIGEV_PULSE_INIT(&ev, coid, E1_PRIO, code_dev, 0);
    if (timer_create(CLOCK_MONOTONIC, &ev, &dev_timer) == -1) {
        return fail("timer_create (devctl)");
    }
    ctp = dispatch_context_alloc(dpp);
    if (ctp == NULL) {
        return fail("dispatch_context_alloc");
    }
    id = resmgr_attach(dpp, &rattr, E1_PATH, _FTYPE_ANY, 0, &connect_funcs, &io_funcs, &attr);
    if (id == -1) {
        return fail("resmgr_attach " E1_PATH);
    }
    memset(&its, 0, sizeof its);   /* a periodic 10 ms tick */
    its.it_value.tv_nsec = (long)E1_TICK_NS;
    its.it_interval.tv_nsec = (long)E1_TICK_NS;
    if (timer_settime(tick_timer, 0, &its, NULL) == -1) {
        return fail("timer_settime (tick)");
    }
    fprintf(stderr, "e1_srv: attached %s\n", E1_PATH);
    while (!ending) {
        dispatch_context_t *c = dispatch_block(ctp);

        if (c == NULL) {
            if (errno == EINTR) {
                continue;
            }
            rc = fail("dispatch_block");
            break;
        }
        ctp = c;
        dispatch_handler(ctp);
    }
    timer_delete(tick_timer);
    timer_delete(dev_timer);
    pending_at_end = npending;
    for (int i = 0; i < E1_PENDING_MAX; i++) {   /* still waiting at the end: EIO */
        if (P[i].used) {
            r = MsgError(P[i].rcvid, EIO);
            resolve_write(i, O_END, r, r == -1 ? errno : 0);
        }
    }
    for (int i = 0; i < E1_DSLOTS; i++) {
        if (DP[i].used) {
            r = MsgError(DP[i].rcvid, EIO);
            resolve_devctl(i, O_END, r, r == -1 ? errno : 0);
        }
    }
    resmgr_detach(dpp, id, _RESMGR_DETACH_ALL);
    print_records(rc);
    return rc;
}
