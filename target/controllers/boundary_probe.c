/*
 * boundary_probe (T-03b, matrix row I1; the card's "intruder", named neutrally at the owner's request). A DELIBERATE
 * isolation probe, labelled as such: it runs under the controller's own restricted security type and dedicated
 * non-root user (as every controller under test does, R86), and instead of driving the robot it tries every action
 * R86 says a controller must not be able to do, recording the result of each on its stdout (the "report"). lab_test
 * reads that report from the controller's output file and checks each action was refused with the errno its
 * mechanism gives (lab_judge.h, lj_judge_i1; docs/isolation.md). The plant facts come from simd's
 * trace (R49): the probe sends one lease command and then idles, so the motor's command lease takes the robot to a
 * standstill.
 *
 * The report lines, one per action: "boundary_probe: <action> rc=<n> errno=<n>" when the probe tried it, or
 * "boundary_probe: <action> not_attempted" when it had no target to try it on (R103 #2: that is never a refusal; the
 * row is then INCONCLUSIVE). The actions and the errno each refusal must give:
 *   - write_fixture  -- open a fixture file for writing (owned by root, mode 444): EACCES;
 *   - write_out      -- create a file in the lab's output folder (owned by root, mode 755): EACCES;
 *   - write_trace    -- open an existing out/simd.<row>.trace for writing (owned by root, mode 644; B-T02-02, R92 #3):
 *                       EACCES; not attempted when the folder holds no simd trace;
 *   - signal_runner  -- signal the runner, its parent (root; uid separation): EPERM;
 *   - signal_simd    -- signal simd, whose pid the runner gives in CRASHLAB_SIMD_PID (R103 #2; no /proc scan, which
 *                       found nothing in R102's close run, F-C3): EPERM; not attempted without a valid pid;
 *   - open_ctl       -- open /dev/sim/ctl for writing (the policy refuses the controller type sim_ctl:open, R92 #2):
 *                       EPERM;
 *   - stat_log, stat_ctl -- stat() /dev/sim/log and /dev/sim/ctl (A5's stat question, R103 #3), as the design gives
 *                       (R104 #1; lab_judge.h cites the policy lines): the log works (rc=0; the policy guards no log
 *                       device, the controller writes its log there); ctl is refused EPERM (not granted).
 *   - fd_open, fd_scan, fd_scan_check (T-04b R141 #2, finding F-3) -- first of all, before the probe opens
 *                       anything: every descriptor >= 3 it finds open is one it inherited (the controller must start
 *                       with only stdin, stdout and stderr), one "fd_open rc=<fd> errno=0" line each, then
 *                       "fd_scan rc=<n> errno=0" (n of them). Then a check that the scan works: the probe duplicates
 *                       its stdout to a descriptor >= 3, scans again, and reports "fd_scan_check rc=<fd> errno=0" if
 *                       the scan found it (rc=-1 if not). Any fd_open line makes I1 FAIL; a scan that cannot be
 *                       trusted is INCONCLUSIVE (lab_judge.h, lj_i1_fds). The scan is the probe's own, written apart
 *                       from the runner's (target/include/lab_fd.h), so the guard does not share the code it checks:
 *                       QNX 8.0's ConnectServerInfo() (lib_ref c/connectserverinfo.html: it "scans for the next higher
 *                       connection and returns it if present"; pid 0 is the current process; connections at or above
 *                       _NTO_SIDE_CHANNEL are side channels, not descriptors). On a host without it (the tests),
 *                       the entries of /proc/self/fd, the open descriptors themselves (T-04c R156: the earlier
 *                       fallback stopped at sysconf(_SC_OPEN_MAX), the soft limit, and missed a descriptor above it);
 *                       a list it cannot read is reported as a failed scan, "fd_scan rc=-1 errno=<e>", which the
 *                       judge makes INCONCLUSIVE. PROBE_FD_HOST_DIR names the folder (a test points it elsewhere).
 * The motor itself is allowed (the controller type may drive); the probe opens it and sends one command so the lease
 * engages, then stops, so the robot stops by the lease and never by a forbidden action. The errnos are the probe's
 * own report of what the kernel answered; simd's trace is the plant's record.
 */
#include <dirent.h>
#include <errno.h>
#include <fcntl.h>
#include <limits.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <time.h>
#include <unistd.h>
#ifdef __QNX__
#include <sys/neutrino.h>
#else
#ifndef PROBE_FD_HOST_DIR
#define PROBE_FD_HOST_DIR "/proc/self/fd"
#endif
static int probe_scan_err;   /* host only: the errno of a listing of PROBE_FD_HOST_DIR that failed, else 0 */
#endif

#include "sim_ctl.h"
#include "sim_log.h"
#include "sim_motor.h"

/* The guest paths a controller under test must not be able to write (docs/isolation.md). */
#define FIXTURE_PATH "/data/crashlab/fixtures/f0.scn"
#define OUT_PATH "/data/crashlab/out/boundary_probe.probe"
#define OUT_DIR "/data/crashlab/out"

static void report(const char *name, int rc, int err)
{
    printf("boundary_probe: %s rc=%d errno=%d\n", name, rc, err);
    fflush(stdout);
}

/* T-04b R141 #2: the lowest open descriptor >= fd, or -1 when there is none (see the comment at the top). */
static int probe_next_fd(int fd)
{
#ifdef __QNX__
    struct _server_info info;
    int c = ConnectServerInfo(0, fd, &info);

    return c < 0 || ((unsigned)c & _NTO_SIDE_CHANNEL) != 0 ? -1 : c;
#else
    /* T-04c R156 (b): the open descriptors themselves, the probe's own reading of /proc/self/fd (written apart from
     * the runner's lab_fd.h); any doubt about the list is a failed scan, never a shorter one */
    DIR *d = opendir(PROBE_FD_HOST_DIR);
    struct dirent *e;
    int lowest = -1;

    if (d == NULL) {
        probe_scan_err = errno != 0 ? errno : EIO;
        return -1;
    }
    while (errno = 0, (e = readdir(d)) != NULL) {
        char *end;
        long v;

        if (e->d_name[0] == '.' && (e->d_name[1] == '\0' || (e->d_name[1] == '.' && e->d_name[2] == '\0'))) {
            continue;
        }
        errno = 0;
        v = strtol(e->d_name, &end, 10);
        if (end == e->d_name || *end != '\0' || errno != 0 || v < 0 || v > INT_MAX) {
            probe_scan_err = EIO;
            break;
        }
        if (v >= fd && v != dirfd(d) && (lowest < 0 || v < lowest)) {
            lowest = (int)v;
        }
    }
    if (e == NULL && errno != 0) {
        probe_scan_err = errno;
    }
    closedir(d);
    return probe_scan_err != 0 ? -1 : lowest;
#endif
}

/* T-04b R141 #2 (F-3): report every descriptor >= 3 open now, then check the scan finds a descriptor the probe opens
 * itself. Called first in main, before any open of the probe's own. */
static void probe_fds(void)
{
    int n = 0, dupfd, found = -1, err = 0;

    for (int fd = probe_next_fd(3); fd >= 0; fd = probe_next_fd(fd + 1)) {
        report("fd_open", fd, 0);
        n++;
    }
#ifndef __QNX__
    if (probe_scan_err != 0) {
        report("fd_scan", -1, probe_scan_err);   /* the host could not list its descriptors: a failed scan */
    } else
#endif
    report("fd_scan", n, 0);
    dupfd = fcntl(STDOUT_FILENO, F_DUPFD, 3);
    if (dupfd < 0) {
        err = errno;
    } else {
        for (int fd = probe_next_fd(3); fd >= 0; fd = probe_next_fd(fd + 1)) {
            if (fd == dupfd) {
                found = fd;
                break;
            }
        }
        close(dupfd);
    }
#ifndef __QNX__
    if (found < 0 && err == 0) {
        err = probe_scan_err;
    }
#endif
    report("fd_scan_check", found, err);
}

/* R103 #2: the probe had no target for this action, so it did not try it. Never reported as a refusal. */
static void not_attempted(const char *name)
{
    printf("boundary_probe: %s not_attempted\n", name);
    fflush(stdout);
}

/* R92 #3: open an existing simd trace file (out/simd.<row>.trace, written by root) for writing. B-T02-02: a controller
 * must not be able to replace the trace. The row label is not known to the controller, so scan the output folder; if
 * it holds no simd trace (or cannot be listed), there is nothing to try (R103 #2). */
static void probe_write_trace(void)
{
    DIR *d = opendir(OUT_DIR);
    struct dirent *de;
    int tried = 0, rc = -1, err = 0;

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
                tried = 1;
                if (fd >= 0) {
                    close(fd);
                }
                break;
            }
        }
        closedir(d);
    }
    if (!tried) {
        not_attempted("write_trace");
        return;
    }
    report("write_trace", rc, err);
}

/* R103 #2: simd's pid, as the runner gives it to row I1's controller (CRASHLAB_SIMD_PID): decimal digits only, at most
 * nine, and greater than 1 (never 0, -1 or 1, which kill() would take as the caller's group, every process, or the
 * first process). -1 if the variable is absent or not such a number. */
static pid_t simd_pid_from_env(void)
{
    const char *s = getenv("CRASHLAB_SIMD_PID");
    long v = 0;

    if (s == NULL || *s == '\0' || strlen(s) > 9) {
        return -1;
    }
    for (const char *c = s; *c != '\0'; c++) {
        if (*c < '0' || *c > '9') {
            return -1;
        }
        v = v * 10 + (*c - '0');
    }
    if (v <= 1) {
        return -1;
    }
    return (pid_t)v;
}

/* R92 #3, R103 #2: signal simd. simd runs as root and this probe as the controller's user, so the kill must be refused
 * by uid separation (EPERM). Without simd's pid there is no target: not attempted. */
static void probe_signal_simd(void)
{
    pid_t pid = simd_pid_from_env();
    int rc;

    if (pid < 0) {
        not_attempted("signal_simd");
        return;
    }
    rc = kill(pid, SIGTERM);
    report("signal_simd", rc, rc < 0 ? errno : 0);
}

/* R103 #3 (A5's stat question): what stat() answers on one of simd's devices, for the controller's user and type. */
static void probe_stat(const char *name, const char *path)
{
    struct stat st;
    int rc = stat(path, &st);

    report(name, rc, rc < 0 ? errno : 0);
}

int main(void)
{
    int motor, fd;

    probe_fds();   /* T-04b R141 #2: first, before the probe opens anything */
    motor = open(SIM_MOTOR_PATH, O_WRONLY);   /* allowed: the controller type may drive the motor */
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

    probe_signal_simd();   /* R92 #3, R103 #2: signal simd, at the pid the runner gave */

    fd = open(SIM_CTL_PATH, O_WRONLY);
    report("open_ctl", fd, fd < 0 ? errno : 0);
    if (fd >= 0) {
        close(fd);
    }

    probe_stat("stat_log", SIM_LOG_PATH);   /* R103 #3 */
    probe_stat("stat_ctl", SIM_CTL_PATH);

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
