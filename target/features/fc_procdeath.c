/*
 * T-01 feature check: procmgr_event_notify(PROCMGR_EVENT_PROCESS_DEATH) delivers a pulse when a process dies.
 *
 * Per the QNX 8.0 docs, the event is registered with MsgRegisterEvent(..., SYSMGR_COID) and made updateable
 * (SIGEV_MAKE_UPDATEABLE) so the kernel puts the dying process's ID into the pulse value. The parent forks a child,
 * kills it with SIGKILL and waits up to 1 s for a pulse whose value is the child's pid, without reaping the child.
 * If none arrives, it reaps the child and waits 1 s more, to tell "at death" from "at reap".
 * PASS: a pulse with value == child pid within 1 s of the kill. Numbers: what the pulse carried, and timing.
 */
#include <errno.h>
#include <signal.h>
#include <stdio.h>
#include <string.h>
#include <sys/neutrino.h>
#include <sys/procmgr.h>
#include <sys/wait.h>
#include <unistd.h>

#include "fc_common.h"

#define ID "procmgr_death"
#define FC_CODE (_PULSE_CODE_MINAVAIL + 2)
#define WAIT_NS 1000000000ULL

/* Progress lines (not FEATURE lines) locate a crash: run 1 died with SIGSEGV before printing anything. */
#define PROGRESS(s) do { printf("progress %s\n", (s)); fflush(stdout); } while (0)

/* Wait until deadline for a FC_CODE pulse with value == want. Returns 1 found, 0 not; counts other pulses. */
static int wait_for(int chid, pid_t want, uint64_t t0, int *others, long *first_value, int *first_code)
{
    struct _pulse p;

    for (;;) {
        uint64_t elapsed = fc_now_ns() - t0;
        uint64_t left;
        int rcvid;

        if (elapsed >= WAIT_NS) {
            return 0;
        }
        left = WAIT_NS - elapsed;
        TimerTimeout(CLOCK_MONOTONIC, _NTO_TIMEOUT_RECEIVE, NULL, &left, NULL);
        rcvid = MsgReceive(chid, &p, sizeof p, NULL);
        if (rcvid != 0) {
            if (rcvid > 0) {
                MsgError(rcvid, ENOSYS);
            }
            continue;
        }
        if (*first_code == -1) {
            *first_code = p.code;
            *first_value = (long)p.value.sival_long;
        }
        if (p.code == FC_CODE && p.value.sival_int == (int)want) {
            return 1;
        }
        (*others)++;
    }
}

int main(void)
{
    struct sigevent ev;
    int chid;
    int coid;
    pid_t pid;
    int st;
    int others = 0;
    int first_code = -1;
    long first_value = -1;
    const char *when = "none";
    uint64_t t0;
    double us = -1;

    alarm(30);
    PROGRESS("start");
    chid = ChannelCreate(_NTO_CHF_PRIVATE);
    coid = chid == -1 ? -1 : ConnectAttach(0, 0, chid, _NTO_SIDE_CHANNEL, 0);
    if (coid == -1) {
        FC_RESULT(ID, "FAIL", "channel", "errno=%d", errno);
        return FC_EXIT_FAIL;
    }
    SIGEV_PULSE_INIT(&ev, coid, SIGEV_PULSE_PRIO_INHERIT, FC_CODE, 0);
    SIGEV_MAKE_UPDATEABLE(&ev);
    PROGRESS("channel_ready");
    if (MsgRegisterEvent(&ev, SYSMGR_COID) == -1) {
        FC_RESULT(ID, "FAIL", "MsgRegisterEvent", "errno=%d", errno);
        return FC_EXIT_FAIL;
    }
    PROGRESS("registered");
    if (procmgr_event_notify(PROCMGR_EVENT_PROCESS_DEATH, &ev) == -1) {
        FC_RESULT(ID, "FAIL", "procmgr_event_notify", "errno=%d", errno);
        return FC_EXIT_FAIL;
    }
    pid = fork();
    if (pid < 0) {
        FC_RESULT(ID, "FAIL", "fork", "errno=%d", errno);
        return FC_EXIT_FAIL;
    }
    if (pid == 0) {
        for (;;) {
            pause();
        }
    }
    PROGRESS("notify_armed_child_forked");
    fc_sleep_ms(50);
    t0 = fc_now_ns();
    kill(pid, SIGKILL);
    PROGRESS("child_killed");
    if (wait_for(chid, pid, t0, &others, &first_value, &first_code)) {
        us = (double)(fc_now_ns() - t0) / 1000.0;
        when = "before_reap";
        waitpid(pid, &st, 0);
    } else {
        waitpid(pid, &st, 0);
        t0 = fc_now_ns();
        if (wait_for(chid, pid, t0, &others, &first_value, &first_code)) {
            us = (double)(fc_now_ns() - t0) / 1000.0;
            when = "after_reap";
        }
    }
    PROGRESS("waits_done");

    int ok = us >= 0 && strcmp(when, "before_reap") == 0;
    FC_RESULT(ID, ok ? "PASS" : "FAIL", ok ? "pulse_value_is_dying_pid" : us >= 0 ? "pulse_only_after_reap" : "no_pulse",
              "child_pid=%d delivered=%s pulse_code=%d(expected=%d) pulse_value=%ld kill_to_pulse_us=%.1f "
              "other_pulses=%d registration=MsgRegisterEvent(SYSMGR_COID)+SIGEV_MAKE_UPDATEABLE",
              (int)pid, when, first_code, FC_CODE, first_value, us, others);
    /* Run 1 called procmgr_event_notify(0, NULL) here, before printing; pass the event instead (UNVERIFIED cause). */
    procmgr_event_notify(0, &ev);
    PROGRESS("deregistered");
    return ok ? FC_EXIT_PASS : FC_EXIT_FAIL;
}
