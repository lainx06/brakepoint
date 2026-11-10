/*
 * T-01 feature check: the server side learns that a client was killed with SIGKILL.
 *
 * Part 1 (raw channel): the parent creates a channel with _NTO_CHF_DISCONNECT. A forked child connects, sends one
 * message (answered), then waits. The parent sends SIGKILL and waits up to 1 s for a _PULSE_CODE_DISCONNECT pulse,
 * then calls ConnectDetach(scoid) as the ChannelCreate docs require.
 * Part 2 (resource manager): a second forked child opens /dev/fc/disc and waits; the parent kills it and waits up
 * to 1 s for the resource manager's close_ocb handler to run (the resmgr layer closes the dead client's OCB).
 * PASS: both notifications seen within 1 s. Numbers: kill-to-notification times in microseconds.
 */
#include <errno.h>
#include <fcntl.h>
#include <pthread.h>
#include <signal.h>
#include <stdatomic.h>
#include <stdio.h>
#include <string.h>
#include <sys/dispatch.h>
#include <sys/iofunc.h>
#include <sys/neutrino.h>
#include <sys/wait.h>
#include <unistd.h>

#include "fc_common.h"

#define ID "disconnect"
#define RM_PATH "/dev/fc/disc"
#define WAIT_NS 1000000000ULL

static resmgr_connect_funcs_t connect_funcs;
static resmgr_io_funcs_t io_funcs;
static iofunc_attr_t attr;
static atomic_ullong close_seen_ns;   /* 0 until close_ocb runs */
static atomic_int close_pid;

static int fc_close_ocb(resmgr_context_t *ctp, void *reserved, RESMGR_OCB_T *ocb)
{
    atomic_store(&close_pid, ctp->info.pid);
    atomic_store(&close_seen_ns, fc_now_ns());
    return iofunc_close_ocb_default(ctp, reserved, ocb);
}

static void *serve(void *arg)
{
    dispatch_context_t *ctp = arg;

    for (;;) {
        ctp = dispatch_block(ctp);
        if (ctp == NULL) {
            break;
        }
        dispatch_handler(ctp);
    }
    return NULL;
}

/* Part 1. Returns microseconds from kill to the disconnect pulse, or -1 with *why set. */
static double raw_channel(const char **why, int *err)
{
    union {
        struct _pulse pulse;
        char data[16];
    } buf;
    uint64_t ns = WAIT_NS;
    uint64_t t0;
    /* Not _NTO_CHF_PRIVATE: that refuses connections from other processes (run 1 failed that way). */
    int chid = ChannelCreate(_NTO_CHF_DISCONNECT);
    pid_t pid;
    int rcvid;
    int st;

    if (chid == -1) {
        *why = "ChannelCreate";
        *err = errno;
        return -1;
    }
    pid = fork();
    if (pid < 0) {
        *why = "fork";
        *err = errno;
        return -1;
    }
    if (pid == 0) {
        int coid = ConnectAttach(0, getppid(), chid, _NTO_SIDE_CHANNEL, 0);
        char r[4];

        if (coid == -1 || MsgSend(coid, "hi", 3, r, sizeof r) == -1) {
            _exit(2);
        }
        for (;;) {
            pause();
        }
    }
    TimerTimeout(CLOCK_MONOTONIC, _NTO_TIMEOUT_RECEIVE, NULL, &ns, NULL);
    rcvid = MsgReceive(chid, &buf, sizeof buf, NULL);
    if (rcvid <= 0) {
        *why = "no_message_from_child";
        *err = rcvid == -1 ? errno : -(int)buf.pulse.code;   /* a pulse came instead: record -code */
        kill(pid, SIGKILL);
        waitpid(pid, &st, 0);
        return -1;
    }
    MsgReply(rcvid, EOK, "ok", 3);
    t0 = fc_now_ns();
    kill(pid, SIGKILL);
    for (;;) {
        uint64_t elapsed = fc_now_ns() - t0;
        uint64_t left;

        if (elapsed >= WAIT_NS) {
            *why = "no_disconnect_pulse_within_1s";
            waitpid(pid, &st, 0);
            return -1;
        }
        left = WAIT_NS - elapsed;
        TimerTimeout(CLOCK_MONOTONIC, _NTO_TIMEOUT_RECEIVE, NULL, &left, NULL);
        rcvid = MsgReceive(chid, &buf, sizeof buf, NULL);
        if (rcvid == 0 && buf.pulse.code == _PULSE_CODE_DISCONNECT) {
            double us = (double)(fc_now_ns() - t0) / 1000.0;

            ConnectDetach(buf.pulse.scoid);
            waitpid(pid, &st, 0);
            return us;
        }
        if (rcvid > 0) {
            MsgError(rcvid, ENOSYS);
        }
    }
}

/* Part 2. Returns microseconds from kill to close_ocb, or -1 with *why set. */
static double resmgr_close(const char **why, int *err, int *seen_pid, pid_t *child)
{
    int pfd[2];
    pid_t pid;
    dispatch_t *dpp;
    dispatch_context_t *ctp;
    resmgr_attr_t rattr;
    pthread_t thr;
    char c = 0;
    uint64_t t0;
    int st;

    if (pipe(pfd) != 0) {
        *why = "pipe";
        *err = errno;
        return -1;
    }
    pid = fork();   /* before any thread exists in this process */
    if (pid < 0) {
        *why = "fork";
        *err = errno;
        return -1;
    }
    if (pid == 0) {
        int f = -1;

        close(pfd[0]);
        for (int i = 0; i < 300 && f < 0; i++) {
            f = open(RM_PATH, O_RDONLY);
            if (f < 0) {
                fc_sleep_ms(10);
            }
        }
        (void)write(pfd[1], f >= 0 ? "o" : "e", 1);
        for (;;) {
            pause();
        }
    }
    close(pfd[1]);
    *child = pid;
    dpp = dispatch_create();
    iofunc_func_init(_RESMGR_CONNECT_NFUNCS, &connect_funcs, _RESMGR_IO_NFUNCS, &io_funcs);
    io_funcs.close_ocb = fc_close_ocb;
    iofunc_attr_init(&attr, S_IFNAM | 0444, NULL, NULL);
    memset(&rattr, 0, sizeof rattr);
    rattr.nparts_max = 1;
    rattr.msg_max_size = 2048;
    if (dpp == NULL || resmgr_attach(dpp, &rattr, RM_PATH, _FTYPE_ANY, 0, &connect_funcs, &io_funcs, &attr) == -1) {
        *why = "resmgr_attach";
        *err = errno;
        kill(pid, SIGKILL);
        waitpid(pid, &st, 0);
        return -1;
    }
    ctp = dispatch_context_alloc(dpp);
    if (ctp == NULL || pthread_create(&thr, NULL, serve, ctp) != 0) {
        *why = "dispatch_thread";
        *err = errno;
        kill(pid, SIGKILL);
        waitpid(pid, &st, 0);
        return -1;
    }
    if (read(pfd[0], &c, 1) != 1 || c != 'o') {
        *why = "child_could_not_open";
        kill(pid, SIGKILL);
        waitpid(pid, &st, 0);
        return -1;
    }
    t0 = fc_now_ns();
    kill(pid, SIGKILL);
    while (atomic_load(&close_seen_ns) == 0 && fc_now_ns() - t0 < WAIT_NS) {
        fc_sleep_ms(1);
    }
    waitpid(pid, &st, 0);
    if (atomic_load(&close_seen_ns) == 0) {
        *why = "no_close_ocb_within_1s";
        return -1;
    }
    *seen_pid = atomic_load(&close_pid);
    return (double)(atomic_load(&close_seen_ns) - t0) / 1000.0;
}

int main(void)
{
    const char *why1 = "ok";
    const char *why2 = "ok";
    int err1 = 0;
    int err2 = 0;
    int seen_pid = -1;
    pid_t child2 = -1;

    alarm(30);
    double us1 = raw_channel(&why1, &err1);
    double us2 = resmgr_close(&why2, &err2, &seen_pid, &child2);
    int ok = us1 >= 0 && us2 >= 0;

    FC_RESULT(ID, ok ? "PASS" : "FAIL", ok ? "both_notified_within_1s" : (us1 < 0 ? why1 : why2),
              "raw_channel_pulse_us=%.1f raw_detail=%s raw_errno=%d resmgr_close_ocb_us=%.1f resmgr_detail=%s "
              "resmgr_errno=%d close_ocb_info_pid=%d killed_child_pid=%d",
              us1, why1, err1, us2, why2, err2, seen_pid, (int)child2);
    return ok ? FC_EXIT_PASS : FC_EXIT_FAIL;
}
