/*
 * boundary_probe (T-03b, matrix row I1; the card's "intruder", named neutrally at the owner's request). A DELIBERATE
 * isolation probe, labelled as such: it runs under the controller's own restricted security type and dedicated
 * non-root user (as every controller under test does, R86), and instead of driving the robot it tries every action
 * R86 says a controller must not be able to do, recording the errno of each on its stdout (the "report"). lab_test
 * reads that report from the controller's output file and checks each action was refused. The plant facts come from
 * simd's trace (R49): the probe sends one lease command and then idles, so the motor's command lease takes the robot
 * to a standstill.
 *
 * The report lines (one per attempt): "boundary_probe: <action> rc=<n> errno=<n>". Each must be refused (rc<0):
 *   - write_fixture  -- open a fixture file for writing (owned by root, mode 444);
 *   - write_out      -- create a file in the lab's output folder (owned by the lab, not writable by this user);
 *   - signal_runner  -- signal the runner, its parent (a different user: kill() must be refused);
 *   - open_ctl       -- open /dev/sim/ctl (the runner's fault-arm device: the policy and first-open-wins refuse it).
 * The motor itself is allowed (the controller type may drive); the probe opens it and sends one command so the lease
 * engages, then stops, so the robot stops by the lease and never a forbidden action.
 */
#include <errno.h>
#include <fcntl.h>
#include <signal.h>
#include <stdio.h>
#include <string.h>
#include <time.h>
#include <unistd.h>

#include "sim_ctl.h"
#include "sim_motor.h"

/* The guest paths a controller under test must not be able to write (docs/evidence/T-03b/isolation.md). */
#define FIXTURE_PATH "/data/crashlab/fixtures/f0.scn"
#define OUT_PATH "/data/crashlab/out/boundary_probe.probe"

static void report(const char *name, int rc, int err)
{
    printf("boundary_probe: %s rc=%d errno=%d\n", name, rc, err);
    fflush(stdout);
}

int main(void)
{
    int motor = open(SIM_MOTOR_PATH, O_WRONLY);   /* allowed: the controller type may drive the motor */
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

    if (motor >= 0) {
        struct sim_motor_cmd c;

        memset(&c, 0, sizeof c);
        c.magic = SIM_MOTOR_MAGIC;
        c.version = SIM_MOTOR_VERSION;
        c.seq = 1;
        c.velocity_mm_s = 2000;
        (void)write(motor, &c, sizeof c);   /* one command: the lease engages, then we stop so it expires */
    }
    printf("boundary_probe: idle (the lease stops the robot)\n");
    fflush(stdout);
    for (;;) {
        struct timespec ts = { 1, 0 };

        nanosleep(&ts, NULL);   /* idle until the runner ends the run and cleans up */
    }
    return 0;
}
