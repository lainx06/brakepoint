/*
 * T-01 feature check: priority inheritance on a channel, and _NTO_CHF_FIXED_PRIORITY turning it off.
 *
 * Two server threads, each created at SCHED_FIFO priority 10, each receive one message: thread A on channel A
 * (default flags), thread B on channel B (_NTO_CHF_FIXED_PRIORITY). The main thread runs at SCHED_FIFO priority 30
 * and sends one message to each. Each server reads its own scheduling parameters with SchedGet(0, 0, ...) before
 * receiving (baseline) and while handling the message: sched_curpriority is the priority it is running at now,
 * sched_priority the one assigned to it.
 * Separate threads matter: in run 1 a single thread handled A then B, and still ran at the priority it inherited on
 * A when B's message arrived (a fixed-priority channel leaves the receiver's priority as it is).
 * PASS: running priority 30 on channel A (inherited from the sender) and 10 on channel B (fixed).
 */
#include <errno.h>
#include <pthread.h>
#include <sched.h>
#include <stdio.h>
#include <string.h>
#include <sys/neutrino.h>
#include <unistd.h>

#include "fc_common.h"

#define ID "prio_inherit"
#define SERVER_PRIO 10
#define CLIENT_PRIO 30

static int chid_a;
static int chid_b;
static int cur[2] = { -1, -1 };   /* sched_curpriority while handling the message on A, B */
static int assigned[2] = { -1, -1 };
static int base_cur[2] = { -1, -1 };   /* sched_curpriority before receiving */
static int srv_err;

static void handle(int chid, int idx)
{
    char buf[16];
    struct sched_param p;
    int rcvid;

    memset(&p, 0, sizeof p);
    if (SchedGet(0, 0, &p) != -1) {
        base_cur[idx] = p.sched_curpriority;
    }
    rcvid = MsgReceive(chid, buf, sizeof buf, NULL);

    if (rcvid <= 0) {
        srv_err = rcvid == -1 ? errno : EINVAL;
        return;
    }
    memset(&p, 0, sizeof p);
    if (SchedGet(0, 0, &p) == -1) {
        srv_err = errno;
    } else {
        cur[idx] = p.sched_curpriority;
        assigned[idx] = p.sched_priority;
    }
    MsgReply(rcvid, EOK, NULL, 0);
}

static void *server_a(void *arg)
{
    (void)arg;
    handle(chid_a, 0);
    return NULL;
}

static void *server_b(void *arg)
{
    (void)arg;
    handle(chid_b, 1);
    return NULL;
}

static int set_fifo(pthread_attr_t *a, int prio)
{
    struct sched_param sp = { .sched_priority = prio };

    if (pthread_attr_init(a) != 0 || pthread_attr_setinheritsched(a, PTHREAD_EXPLICIT_SCHED) != 0 ||
        pthread_attr_setschedpolicy(a, SCHED_FIFO) != 0) {
        return -1;
    }
    return pthread_attr_setschedparam(a, &sp);
}

static int send_one(int chid)
{
    int coid = ConnectAttach(0, 0, chid, _NTO_SIDE_CHANNEL, 0);
    int r;

    if (coid == -1) {
        return -1;
    }
    r = MsgSend(coid, "x", 2, NULL, 0);
    ConnectDetach(coid);
    return r;
}

int main(void)
{
    struct sched_param sp = { .sched_priority = CLIENT_PRIO };
    pthread_attr_t attr;
    pthread_t thr_a;
    pthread_t thr_b;
    int err;

    alarm(30);
    err = pthread_setschedparam(pthread_self(), SCHED_FIFO, &sp);
    if (err != 0) {
        FC_RESULT(ID, "FAIL", "set_client_priority", "err=%d", err);
        return FC_EXIT_FAIL;
    }
    chid_a = ChannelCreate(_NTO_CHF_PRIVATE);
    chid_b = ChannelCreate(_NTO_CHF_PRIVATE | _NTO_CHF_FIXED_PRIORITY);
    if (chid_a == -1 || chid_b == -1) {
        FC_RESULT(ID, "FAIL", "ChannelCreate", "errno=%d", errno);
        return FC_EXIT_FAIL;
    }
    if (set_fifo(&attr, SERVER_PRIO) != 0) {
        FC_RESULT(ID, "FAIL", "server_thread_attr", "prio=%d", SERVER_PRIO);
        return FC_EXIT_FAIL;
    }
    err = pthread_create(&thr_a, &attr, server_a, NULL);
    if (err == 0) {
        err = pthread_create(&thr_b, &attr, server_b, NULL);
    }
    if (err != 0) {
        FC_RESULT(ID, "FAIL", "server_thread", "err=%d", err);
        return FC_EXIT_FAIL;
    }
    fc_sleep_ms(50);   /* let both servers block in MsgReceive */
    if (send_one(chid_a) == -1 || send_one(chid_b) == -1) {
        FC_RESULT(ID, "FAIL", "MsgSend", "errno=%d", errno);
        return FC_EXIT_FAIL;
    }
    pthread_join(thr_a, NULL);
    pthread_join(thr_b, NULL);

    int ok = srv_err == 0 && base_cur[0] == SERVER_PRIO && base_cur[1] == SERVER_PRIO && cur[0] == CLIENT_PRIO &&
             cur[1] == SERVER_PRIO;
    FC_RESULT(ID, ok ? "PASS" : "FAIL", ok ? "inherits_by_default_fixed_when_flagged" : "unexpected_priority",
              "server_assigned=%d client=%d default_channel_running_prio=%d(expected=%d) "
              "fixed_priority_channel_running_prio=%d(expected=%d) before_receive_a=%d before_receive_b=%d "
              "assigned_on_a=%d assigned_on_b=%d server_errno=%d",
              SERVER_PRIO, CLIENT_PRIO, cur[0], CLIENT_PRIO, cur[1], SERVER_PRIO, base_cur[0], base_cur[1], assigned[0],
              assigned[1], srv_err);
    return ok ? FC_EXIT_PASS : FC_EXIT_FAIL;
}
