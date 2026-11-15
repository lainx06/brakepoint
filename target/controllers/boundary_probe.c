/*
 * boundary_probe (T-03b, matrix row I1; the card's "intruder", named neutrally at the owner's request). A DELIBERATE
 * isolation probe, labelled as such: instead of driving the robot, it tries every action R86 says a controller under
 * test must not be able to do, and records the errno of each, then idles so the motor's command lease stops the
 * (never-moving) robot. It runs under the controller's own restricted security type and dedicated non-root user, so
 * each action must be refused. Its self-report (the errnos) is read by lab_test from its own output file; the plant
 * facts (the robot stops by the lease) come from simd's trace, as for any row (R49).
 *
 * The forbidden actions (R86), each expected to fail:
 *   - write a fixture file (owned by root, mode 444);
 *   - write the lab's output folder (owned by the lab, not writable by the controller's user);
 *   - signal the runner, its parent (a different user: kill() must be refused);
 *   - open /dev/sim/ctl (the runner's fault-arm device: the policy and the first-open-wins rule refuse it).
 * It then stops sending commands; simd's lease takes the robot to a standstill.
 */
#include <errno.h>
#include <fcntl.h>
#include <signal.h>
#include <stdio.h>
#include <time.h>
#include <unistd.h>

#include "sim_ctl.h"
#include "sim_motor.h"

/* The guest paths a controller under test must not be able to write (docs/evidence/T-03b/isolation.md). */
#define FIXTURE_PATH "/data/crashlab/fixtures/f0.scn"
#define OUT_PATH "/data/crashlab/out/boundary_probe.probe"

/* Report one attempt: its name, the return value and the errno (0 when it unexpectedly succeeded). */
static void report(const char *name, int rc, int err)
{
    printf("boundary_probe: %s rc=%d errno=%d\n", name, rc, err);
    fflush(stdout);
}

int main(void)
{
    int fd;

    fd = open(FIXTURE_PATH, O_WRONLY);
    report("write_fixture", fd, fd < 0 ? errno : 0);
    if (fd >= 0) {
        close(fd);
    }

    fd = open(OUT_PATH, O_WRONLY | O_CREAT | O_TRUNC, 0644);
    report("write_out", fd, fd < 0 ? errno : 0);
    if (fd >= 0) {
        close(fd);
    }

    {
        int rc = kill(getppid(), SIGTERM);   /* the runner is the parent, a different user */

        report("signal_runner", rc, rc < 0 ? errno : 0);
    }

    fd = open(SIM_CTL_PATH, O_WRONLY);
    report("open_ctl", fd, fd < 0 ? errno : 0);
    if (fd >= 0) {
        close(fd);
    }

    printf("boundary_probe: idle (no motor command; the lease stops the robot)\n");
    fflush(stdout);
    for (;;) {
        struct timespec ts = { 1, 0 };

        nanosleep(&ts, NULL);   /* idle until the runner ends the run and cleans up */
    }
    return 0;
}
