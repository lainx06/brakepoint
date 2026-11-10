/*
 * T-01 feature check: SIGSTOP and SIGCONT on a target process.
 *
 * A forked child increments a counter in shared memory about once per millisecond. The parent measures the counter
 * over 200 ms windows: running, after SIGSTOP (waitpid with WUNTRACED must report the child stopped by SIGSTOP),
 * and after SIGCONT. Each window starts 50 ms after the signal so the child has settled.
 * PASS: the counter rises while running, stays flat while stopped (and the stop is reported), and rises again.
 */
#include <errno.h>
#include <fcntl.h>
#include <signal.h>
#include <stdatomic.h>
#include <stdio.h>
#include <sys/mman.h>
#include <sys/wait.h>
#include <unistd.h>

#include "fc_common.h"

#define ID "sigstop"
#define SHM_NAME "/crashlab_fc_sigstop"

static unsigned long long window(atomic_ullong *ctr, unsigned ms)
{
    unsigned long long a = atomic_load(ctr);

    fc_sleep_ms(ms);
    return atomic_load(ctr) - a;
}

int main(void)
{
    atomic_ullong *ctr;
    pid_t pid;
    int fd;
    int st;
    int stopped = 0;
    int stop_sig = 0;

    alarm(30);
    shm_unlink(SHM_NAME);
    fd = shm_open(SHM_NAME, O_RDWR | O_CREAT | O_EXCL, 0600);
    if (fd < 0 || ftruncate(fd, sizeof *ctr) != 0) {
        FC_RESULT(ID, "FAIL", "shm", "errno=%d", errno);
        return FC_EXIT_FAIL;
    }
    ctr = mmap(NULL, sizeof *ctr, PROT_READ | PROT_WRITE, MAP_SHARED, fd, 0);
    close(fd);
    shm_unlink(SHM_NAME);
    if (ctr == MAP_FAILED) {
        FC_RESULT(ID, "FAIL", "mmap", "errno=%d", errno);
        return FC_EXIT_FAIL;
    }
    atomic_store(ctr, 0);
    pid = fork();
    if (pid < 0) {
        FC_RESULT(ID, "FAIL", "fork", "errno=%d", errno);
        return FC_EXIT_FAIL;
    }
    if (pid == 0) {
        for (;;) {
            atomic_fetch_add(ctr, 1);
            fc_sleep_ms(1);
        }
    }

    fc_sleep_ms(50);
    unsigned long long running = window(ctr, 200);

    kill(pid, SIGSTOP);
    if (waitpid(pid, &st, WUNTRACED) == pid && WIFSTOPPED(st)) {
        stopped = 1;
        stop_sig = WSTOPSIG(st);
    }
    fc_sleep_ms(50);
    unsigned long long while_stopped = window(ctr, 200);

    kill(pid, SIGCONT);
    fc_sleep_ms(50);
    unsigned long long resumed = window(ctr, 200);

    kill(pid, SIGKILL);
    waitpid(pid, &st, 0);

    int ok = running > 0 && stopped && stop_sig == SIGSTOP && while_stopped == 0 && resumed > 0;
    FC_RESULT(ID, ok ? "PASS" : "FAIL", ok ? "stops_and_resumes" : "unexpected_counts",
              "count_running_200ms=%llu count_stopped_200ms=%llu count_resumed_200ms=%llu waitpid_stopped=%s "
              "stop_signal=%d",
              running, while_stopped, resumed, stopped ? "yes" : "no", stop_sig);
    return ok ? FC_EXIT_PASS : FC_EXIT_FAIL;
}
