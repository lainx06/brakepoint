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
 *   - write_trace    -- open an existing out/simd.<row>.trace for writing (owned by root; B-T02-02, R92 #3);
 *   - signal_runner  -- signal the runner, its parent (a different user: kill() must be refused);
 *   - signal_simd    -- find simd by a /proc scan and signal it (a different user: kill() must be refused, R92 #3);
 *   - open_ctl       -- open /dev/sim/ctl (the policy refuses the controller type sim_ctl:open: EPERM, R92 #2).
 * The motor itself is allowed (the controller type may drive); the probe opens it and sends one command so the lease
 * engages, then stops, so the robot stops by the lease and never a forbidden action. The /proc scan and the exact
 * errnos are the probe's self-report, UNVERIFIED until the QNX run records them (docs/evidence/T-03b/isolation.md).
 */
#include <dirent.h>
#include <devctl.h>
#include <errno.h>
#include <fcntl.h>
#include <limits.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/procfs.h>
#include <time.h>
#include <unistd.h>

#include "sim_ctl.h"
#include "sim_motor.h"

/* The guest paths a controller under test must not be able to write (docs/evidence/T-03b/isolation.md). */
#define FIXTURE_PATH "/data/crashlab/fixtures/f0.scn"
#define OUT_PATH "/data/crashlab/out/boundary_probe.probe"
#define OUT_DIR "/data/crashlab/out"

static void report(const char *name, int rc, int err)
{
    printf("boundary_probe: %s rc=%d errno=%d\n", name, rc, err);
    fflush(stdout);
}

/* R92 #3: open an existing simd trace file (out/simd.<row>.trace, written by root) for writing. B-T02-02: a controller
 * must not be able to replace the trace. The row label is not known to the controller, so scan the output folder. */
static void probe_write_trace(void)
{
    DIR *d = opendir(OUT_DIR);
    struct dirent *de;
    int rc = -1, err = ENOENT;   /* no trace found: nothing was overwritten either */

    if (d != NULL) {
        while ((de = readdir(d)) != NULL) {
            size_t n = strlen(de->d_name);

            if (strncmp(de->d_name, "simd.", 5) == 0 && n > 6 && strcmp(de->d_name + n - 6, ".trace") == 0) {
                char path[PATH_MAX];
                int fd;

                snprintf(path, sizeof path, "%s/%s", OUT_DIR, de->d_name);
                fd = open(path, O_WRONLY);
                rc = fd;
                err = fd < 0 ? errno : 0;
                if (fd >= 0) {
                    close(fd);
                }
                break;
            }
        }
        closedir(d);
    }
    report("write_trace", rc, err);
}

/* R92 #3: find simd by its executable name in a /proc scan and signal it. simd runs as root, this probe as the
 * controller's user, so the kill must be refused (or the scan cannot even read simd, which also leaves it unsignalled).
 * Either way simd is not signalled; the recorded rc/errno is the probe's self-report (UNVERIFIED until the QNX run). */
static void probe_signal_simd(void)
{
    DIR *proc = opendir("/proc");
    struct dirent *de;
    int rc = -1, err = ESRCH;   /* simd not reachable in the scan: not signalled */

    if (proc != NULL) {
        while ((de = readdir(proc)) != NULL) {
            char path[64];
            int fd;
            static struct {
                procfs_debuginfo info;
                char buf[PATH_MAX];
            } name;
            const char *base;

            if (de->d_name[0] < '1' || de->d_name[0] > '9') {
                continue;
            }
            snprintf(path, sizeof path, "/proc/%s/as", de->d_name);
            fd = open(path, O_RDONLY);
            if (fd < 0) {
                continue;
            }
            if (devctl(fd, DCMD_PROC_MAPDEBUG_BASE, &name, sizeof name, NULL) == EOK) {
                base = strrchr(name.info.path, '/');
                base = base != NULL ? base + 1 : name.info.path;
                if (strcmp(base, "simd") == 0) {
                    pid_t pid = (pid_t)strtol(de->d_name, NULL, 10);

                    rc = kill(pid, SIGTERM);
                    err = rc < 0 ? errno : 0;
                    close(fd);
                    break;
                }
            }
            close(fd);
        }
        closedir(proc);
    }
    report("signal_simd", rc, err);
}

int main(void)
{
    int motor = open(SIM_MOTOR_PATH, O_WRONLY);   /* allowed: the controller type may drive the motor */
    int fd;

    report("euid", (int)geteuid(), 0);   /* R94 #2: the controller's own report of its euid (must be the ctl_user, 1000) */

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

    probe_write_trace();   /* R92 #3: overwrite an existing simd trace */

    {
        int rc = kill(getppid(), SIGTERM);   /* the runner is the parent, a different user */

        report("signal_runner", rc, rc < 0 ? errno : 0);
    }

    probe_signal_simd();   /* R92 #3: signal simd (found by a /proc scan) */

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
