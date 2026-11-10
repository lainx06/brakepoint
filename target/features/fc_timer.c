/*
 * T-01 feature check: SCHED_FIFO priority and a periodic 10 ms timer pulse (ruling R7).
 *
 * The thread sets itself to SCHED_FIFO priority 20 and reads it back. A CLOCK_MONOTONIC timer delivers a pulse to
 * a private channel every 10 ms. The thread receives 501 pulses (1 s timeout each) and timestamps each with
 * CLOCK_MONOTONIC, giving 500 periods.
 * PASS (R7): readback SCHED_FIFO/20, all 500 periods measured, median period 10 ms +/- 0.5 ms.
 * Min / p99 / max are reported, not judged. ClockPeriod(CLOCK_MONOTONIC) and clock_getres() are recorded.
 * Timing numbers are in emulation, under the assumptions listed with every timing result.
 */
#include <errno.h>
#include <pthread.h>
#include <sched.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/neutrino.h>
#include <time.h>
#include <unistd.h>

#include "fc_common.h"

#define ID "fifo_timer_10ms"
#define FC_CODE (_PULSE_CODE_MINAVAIL + 3)
#define PRIO 20
#define PERIOD_NS 10000000LL
#define PERIODS 500
#define TOLERANCE_NS 500000LL

static int cmp_i64(const void *a, const void *b)
{
    long long x = *(const long long *)a;
    long long y = *(const long long *)b;

    return (x > y) - (x < y);
}

int main(void)
{
    static uint64_t stamp[PERIODS + 1];
    static long long period[PERIODS];
    struct sched_param sp = { .sched_priority = PRIO };
    struct sched_param rb;
    struct _clockperiod cp = { 0, 0 };
    struct timespec res = { 0, 0 };
    struct itimerspec its;
    struct sigevent ev;
    timer_t tid;
    int policy = -1;
    int chid;
    int coid;
    int got = 0;
    int err;

    alarm(30);
    err = pthread_setschedparam(pthread_self(), SCHED_FIFO, &sp);
    memset(&rb, 0, sizeof rb);
    if (err == 0) {
        err = pthread_getschedparam(pthread_self(), &policy, &rb);
    }
    int fifo_ok = err == 0 && policy == SCHED_FIFO && rb.sched_priority == PRIO;

    if (ClockPeriod(CLOCK_MONOTONIC, NULL, &cp, 0) == -1) {
        cp.nsec = 0;
    }
    clock_getres(CLOCK_MONOTONIC, &res);

    chid = ChannelCreate(_NTO_CHF_PRIVATE);
    coid = chid == -1 ? -1 : ConnectAttach(0, 0, chid, _NTO_SIDE_CHANNEL, 0);
    if (coid == -1) {
        FC_RESULT(ID, "FAIL", "channel", "errno=%d", errno);
        return FC_EXIT_FAIL;
    }
    SIGEV_PULSE_INIT(&ev, coid, PRIO, FC_CODE, 0);
    if (timer_create(CLOCK_MONOTONIC, &ev, &tid) == -1) {
        FC_RESULT(ID, "FAIL", "timer_create", "errno=%d", errno);
        return FC_EXIT_FAIL;
    }
    its.it_value.tv_sec = 0;
    its.it_value.tv_nsec = PERIOD_NS;
    its.it_interval = its.it_value;
    if (timer_settime(tid, 0, &its, NULL) == -1) {
        FC_RESULT(ID, "FAIL", "timer_settime", "errno=%d", errno);
        return FC_EXIT_FAIL;
    }
    while (got <= PERIODS) {
        struct _pulse p;
        uint64_t limit = 1000000000ULL;
        int rcvid;

        TimerTimeout(CLOCK_MONOTONIC, _NTO_TIMEOUT_RECEIVE, NULL, &limit, NULL);
        rcvid = MsgReceive(chid, &p, sizeof p, NULL);
        if (rcvid == -1) {
            break;   /* timed out: a pulse is missing */
        }
        if (rcvid == 0 && p.code == FC_CODE) {
            stamp[got++] = fc_now_ns();
        } else if (rcvid > 0) {
            MsgError(rcvid, ENOSYS);
        }
    }
    timer_delete(tid);

    int periods = got > 0 ? got - 1 : 0;
    for (int i = 0; i < periods; i++) {
        period[i] = (long long)(stamp[i + 1] - stamp[i]);
    }
    if (periods == 0) {
        FC_RESULT(ID, "FAIL", "no_pulses",
                  "fifo_readback_policy=%d fifo_readback_prio=%d clockperiod_ns=%u clock_getres_ns=%ld",
                  policy, rb.sched_priority, (unsigned)cp.nsec, res.tv_nsec);
        return FC_EXIT_FAIL;
    }
    qsort(period, (size_t)periods, sizeof period[0], cmp_i64);
    long long median = periods % 2 ? period[periods / 2] : (period[periods / 2 - 1] + period[periods / 2]) / 2;
    int p99_idx = (periods * 99 + 99) / 100 - 1;   /* nearest-rank: ceil(0.99 * n) - 1 */
    long long dev = median > PERIOD_NS ? median - PERIOD_NS : PERIOD_NS - median;
    int all = periods == PERIODS;
    int ok = fifo_ok && all && dev <= TOLERANCE_NS;
    const char *reason = !fifo_ok ? "fifo_readback_mismatch" : !all ? "missing_pulses"
                         : !ok   ? "median_outside_10ms_pm_0.5ms"
                                 : "fifo20_all_500_median_within_0.5ms";

    FC_RESULT(ID, ok ? "PASS" : "FAIL", reason,
              "fifo_readback=%s policy=%d prio=%d periods=%d/%d median_us=%.1f min_us=%.1f p99_us=%.1f max_us=%.1f "
              "clockperiod_ns=%u clock_getres_ns=%ld",
              fifo_ok ? "SCHED_FIFO/20" : "mismatch", policy, rb.sched_priority, periods, PERIODS,
              (double)median / 1000.0, (double)period[0] / 1000.0, (double)period[p99_idx] / 1000.0,
              (double)period[periods - 1] / 1000.0, (unsigned)cp.nsec, res.tv_nsec);
    return ok ? FC_EXIT_PASS : FC_EXIT_FAIL;
}
