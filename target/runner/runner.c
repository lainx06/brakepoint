/*
 * runner (T-03a, card scope 2): runs one scenario with one controller and at most one fault F2 or F3, and records how
 * the processes ended. It writes no plant fact: simd records the plant (docs/trace-format.md), and faults F2/F3 are
 * armed by the runner and delivered by simd at the stated tick (ruling R50, amending R48;
 * docs/device-contract.md, "Control").
 *
 *   runner --simd PATH --controller PATH --scenario FILE --label L --out DIR [--fault F2|F3 --at-tick N] [-- ARG...]
 *
 * Steps: hash the scenario, the controller and simd (the files it is about to run); start simd with its output in
 * DIR/simd.L.trace (stderr DIR/simd.L.err); wait for simd's devices by opening /dev/sim/ctl write-only and
 * close-on-exec (always, so nothing else can take it; R56), then open /dev/sim/log write-only, /dev/sim/motor
 * read-only (its status devctl gives the runner's tick records) and /dev/sim/lidar read-only;
 * start the controller in a new process group (pgid = its pid), its output in DIR/controller.L.txt, never printed
 * (R50 Q16); write the arm for F2/F3; wait for simd to end its run; then SIGKILL the controller's whole group, reap it
 * and check that no process of the group is left. A hard wall-time timeout (ticks_total x 10 ms x 4 + 30 s) only ends
 * a hung run (rc 3); wall time decides nothing about the plant. The section ("=== CRASHLAB BEGIN runner.L") goes to
 * stdout.
 *
 * Exit codes: 0 the run finished (whatever the plant did), 1 a system call failed, 2 bad arguments, 3 the hard
 * timeout, 4 simd did not start or exited with rc != 0, 5 the arm was refused.
 *
 * QNX 8.0 documentation relied on (cited in docs/evidence/T-03a/plan.md, R50 notes): posix_spawn() (a process group
 * of 0 with POSIX_SPAWN_SETPGROUP puts the child in a new group whose id is its pid; FD_CLOEXEC descriptors are closed
 * in the child), posix_spawnattr_setpgroup(), kill() (a pid below -1 signals a process group).
 */
#include <errno.h>
#include <fcntl.h>
#include <pthread.h>
#include <sched.h>
#include <signal.h>
#include <spawn.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>
#include <devctl.h>

#include "sim_ctl.h"
#include "sim_log.h"
#include "sim_lidar.h"
#include "sim_motor.h"
#include "sim_sha256.h"

#define RUNNER_PRIO 35                  /* above the controllers (30), below simd (40) */
#define CHILD_PRIO 10                   /* both children start at the system default; each sets its own threads */
#define POLL_NS 10000000L               /* 10 ms */
#define DEVICE_WAIT_NS 5000000000ULL    /* 5 s for simd's devices to appear */
#define REAP_WAIT_NS 5000000000ULL      /* 5 s for the killed group to be reaped */
#define MAX_FILE (16u * 1024u * 1024u)

extern char **environ;

static uint64_t mono_ns(void)
{
    struct timespec ts;

    clock_gettime(CLOCK_MONOTONIC, &ts);
    return (uint64_t)ts.tv_sec * 1000000000ULL + (uint64_t)ts.tv_nsec;
}

static void nap(long ns)
{
    struct timespec ts = { 0, ns };

    nanosleep(&ts, NULL);
}

static int usage(const char *why)
{
    fprintf(stderr, "runner: %s\nusage: runner --simd PATH --controller PATH --scenario FILE --label L --out DIR "
            "[--fault F2|F3 --at-tick N] [-- ARG...]\n", why);
    return 2;
}

static int label_ok(const char *l)
{
    size_t n = strlen(l);

    if (n < 1 || n > 24) {
        return 0;
    }
    for (size_t i = 0; i < n; i++) {
        char c = l[i];

        if (!((c >= 'A' && c <= 'Z') || (c >= 'a' && c <= 'z') || (c >= '0' && c <= '9') || c == '-')) {
            return 0;
        }
    }
    return 1;
}

static const char *base_name(const char *p)
{
    const char *s = strrchr(p, '/');

    return s != NULL ? s + 1 : p;
}

/* SHA-256 of a whole file into hex; the file's bytes stay in *buf (caller frees) when buf is not NULL. */
static int hash_file(const char *path, char hex[65], char **buf)
{
    FILE *f = fopen(path, "rb");
    char *b;
    size_t n;

    if (f == NULL) {
        return -1;
    }
    b = malloc(MAX_FILE + 1);
    if (b == NULL) {
        fclose(f);
        return -1;
    }
    n = fread(b, 1, MAX_FILE + 1, f);
    if (ferror(f) || n > MAX_FILE) {
        fclose(f);
        free(b);
        return -1;
    }
    fclose(f);
    sim_sha256_hex(b, n, hex);
    b[n] = '\0';
    if (buf != NULL) {
        *buf = b;
    } else {
        free(b);
    }
    return 0;
}

/* ticks_total from the scenario text (only to size the hard timeout; simd parses the scenario). */
static long ticks_total_of(const char *text)
{
    const char *p = strstr(text, "\nticks_total=");
    const char *v = p != NULL ? p + strlen("\nticks_total=") :
                    (strncmp(text, "ticks_total=", 12) == 0 ? text + 12 : NULL);

    return v != NULL ? strtol(v, NULL, 10) : -1;
}

static long long tick_now(int motor_fd)
{
    struct sim_motor_status st;

    if (motor_fd < 0 || devctl(motor_fd, DCMD_SIM_MOTOR_STATUS, &st, sizeof st, NULL) != EOK) {
        return -1;
    }
    return (long long)st.tick;
}

static void print_tick(const char *key, long long t)
{
    if (t < 0) {
        printf(" %s=none", key);
    } else {
        printf(" %s=%lld", key, t);
    }
}

static const char *errno_name(int e)
{
    switch (e) {
    case EOK:
        return "OK";
    case EBUSY:
        return "EBUSY";
    case EINVAL:
        return "EINVAL";
    case EMSGSIZE:
        return "EMSGSIZE";
    case EPROTO:
        return "EPROTO";
    case EPERM:
        return "EPERM";
    case EBADF:
        return "EBADF";
    case ENOENT:
        return "ENOENT";
    default:
        return "E?";
    }
}

/* The device wait's line on stderr (R56): the path waited for or opened, the result (ok, simd_ended, timeout,
 * open_failed), the last errno (none if the first try succeeded) and the time since the wait began. Under lab_test
 * it reaches the serial log inside the lab_test section. */
static void device_wait_line(const char *path, const char *result, int err, uint64_t wait0)
{
    char num[16];
    const char *name = err == 0 ? "none" : errno_name(err);

    if (strcmp(name, "E?") == 0) {
        snprintf(num, sizeof num, "E%d", err);
        name = num;
    }
    fprintf(stderr, "runner: device_wait path=%s result=%s errno=%s elapsed_ms=%llu\n", path, result, name,
            (unsigned long long)((mono_ns() - wait0) / 1000000ULL));
}

static int open_out(const char *dir, const char *prefix, const char *label, const char *suffix)
{
    char path[512];

    snprintf(path, sizeof path, "%s/%s.%s.%s", dir, prefix, label, suffix);
    return open(path, O_WRONLY | O_CREAT | O_TRUNC | O_CLOEXEC, 0644);
}

/* Spawn path with argv, in a new process group if new_group, stdout to out_fd and stderr to err_fd. */
static int start_child(pid_t *pid, const char *path, char *const argv[], int out_fd, int err_fd, int new_group)
{
    posix_spawn_file_actions_t fa;
    posix_spawnattr_t at;
    struct sched_param sp;
    short flags = POSIX_SPAWN_SETSCHEDULER | POSIX_SPAWN_SETSCHEDPARAM;
    int r;

    memset(&sp, 0, sizeof sp);
    sp.sched_priority = CHILD_PRIO;
    if (posix_spawn_file_actions_init(&fa) != 0 || posix_spawnattr_init(&at) != 0) {
        return -1;
    }
    posix_spawn_file_actions_addopen(&fa, 0, "/dev/null", O_RDONLY, 0);
    posix_spawn_file_actions_adddup2(&fa, out_fd, 1);
    posix_spawn_file_actions_adddup2(&fa, err_fd, 2);
    if (new_group) {
        flags |= POSIX_SPAWN_SETPGROUP;
        posix_spawnattr_setpgroup(&at, 0);   /* a new group whose id is the child's pid (posix_spawn docs) */
    }
    posix_spawnattr_setschedpolicy(&at, SCHED_RR);
    posix_spawnattr_setschedparam(&at, &sp);
    posix_spawnattr_setflags(&at, flags);
    r = posix_spawn(pid, path, &fa, &at, argv, environ);
    posix_spawn_file_actions_destroy(&fa);
    posix_spawnattr_destroy(&at);
    if (r != 0) {
        errno = r;
        return -1;
    }
    return 0;
}

static void describe_status(char *out, size_t n, int st)
{
    if (WIFEXITED(st)) {
        snprintf(out, n, "exited:%d", WEXITSTATUS(st));
    } else if (WIFSIGNALED(st)) {
        snprintf(out, n, "signaled:%d", WTERMSIG(st));
    } else {
        snprintf(out, n, "running");
    }
}

int main(int argc, char **argv)
{
    const char *simd = NULL, *ctl = NULL, *scen = NULL, *label = NULL, *out = NULL, *fault = NULL, *at = NULL;
    char scen_sha[65], ctl_sha[65], simd_sha[65];
    char *scen_text = NULL;
    char **cargv;
    int nargs = 0;
    int first_arg = argc;
    unsigned long long at_tick = 0;
    long ticks;
    pid_t simd_pid = -1, ctl_pid = -1;
    int trace_fd, err_fd, cout_fd;
    int ctl_fd = -1, motor_fd = -1, log_fd, lidar_fd, last = 0;
    uint64_t wait0;
    int rc = 0, timeout = 0, killed_by_runner = 0, group_gone = 0;
    int simd_status = 0, simd_done = 0, ctl_status = 0, ctl_done = 0;
    int arm_result = -1;
    long long spawn_tick = -1, stopped_tick = -1, exit_tick = -1;
    uint64_t deadline;
    struct sched_param sp;
    char how[32];

    for (int i = 1; i < argc; i++) {
        if (strcmp(argv[i], "--") == 0) {
            first_arg = i + 1;
            break;
        }
        if (i + 1 >= argc) {
            return usage("missing value");
        }
        const char **slot = strcmp(argv[i], "--simd") == 0 ? &simd : strcmp(argv[i], "--controller") == 0 ? &ctl :
                            strcmp(argv[i], "--scenario") == 0 ? &scen : strcmp(argv[i], "--label") == 0 ? &label :
                            strcmp(argv[i], "--out") == 0 ? &out : strcmp(argv[i], "--fault") == 0 ? &fault :
                            strcmp(argv[i], "--at-tick") == 0 ? &at : NULL;

        if (slot == NULL || *slot != NULL) {
            return usage("unknown or repeated argument");
        }
        *slot = argv[++i];
    }
    if (simd == NULL || ctl == NULL || scen == NULL || label == NULL || out == NULL) {
        return usage("--simd, --controller, --scenario, --label and --out are required");
    }
    if (!label_ok(label)) {
        return usage("--label must be [A-Za-z0-9-]{1,24}");
    }
    if ((fault == NULL) != (at == NULL) ||
        (fault != NULL && strcmp(fault, "F2") != 0 && strcmp(fault, "F3") != 0)) {
        return usage("--fault F2|F3 and --at-tick N go together");
    }
    if (at != NULL) {
        char *e = NULL;

        at_tick = strtoull(at, &e, 10);
        if (at[0] < '0' || at[0] > '9' || e == NULL || *e != '\0') {
            return usage("--at-tick needs a decimal tick");
        }
    }
    nargs = argc - first_arg;
    if (hash_file(scen, scen_sha, &scen_text) != 0 || hash_file(ctl, ctl_sha, NULL) != 0 ||
        hash_file(simd, simd_sha, NULL) != 0) {
        return usage("cannot read the scenario, the controller or simd");
    }
    ticks = ticks_total_of(scen_text);
    free(scen_text);
    if (ticks < 1) {
        return usage("the scenario has no ticks_total");
    }

    trace_fd = open_out(out, "simd", label, "trace");
    err_fd = open_out(out, "simd", label, "err");
    cout_fd = open_out(out, "controller", label, "txt");
    if (trace_fd < 0 || err_fd < 0 || cout_fd < 0) {
        fprintf(stderr, "runner: cannot create the output files in %s: %s\n", out, strerror(errno));
        return 1;
    }
    {
        char *sargv[] = { (char *)simd, "--scenario", (char *)scen, "--label", (char *)label, NULL };

        if (start_child(&simd_pid, simd, sargv, trace_fd, err_fd, 0) != 0) {
            fprintf(stderr, "runner: cannot start simd: %s\n", strerror(errno));
            rc = 4;
            goto report;
        }
    }
    close(trace_fd);
    close(err_fd);

    /* simd's devices (R56). Wait by opening /dev/sim/ctl write-only, the open the runner needs next anyway: simd
     * attaches all four paths before its one dispatch thread serves any open (simd.c, main), so once ctl opens, the
     * others are attached. stat() and access() can't be used: simd's ctl and log open handlers refuse the connects
     * they send (docs/evidence/T-03a/stop-u1.md). Then log, motor and lidar, each with its allowed access. Every
     * outcome prints one stderr line; every failure is rc 4 (simd did not start). */
    wait0 = mono_ns();
    for (;;) {
        ctl_fd = open(SIM_CTL_PATH, O_WRONLY | O_CLOEXEC);
        if (ctl_fd >= 0) {
            break;
        }
        last = errno;
        if (waitpid(simd_pid, &simd_status, WNOHANG) == simd_pid) {
            simd_done = 1;
            device_wait_line(SIM_CTL_PATH, "simd_ended", last, wait0);
            rc = 4;
            goto report;
        }
        if (mono_ns() - wait0 > DEVICE_WAIT_NS) {
            device_wait_line(SIM_CTL_PATH, "timeout", last, wait0);
            rc = 4;
            goto stop;
        }
        nap(5000000L);
    }
    device_wait_line(SIM_CTL_PATH, "ok", last, wait0);
    log_fd = open(SIM_LOG_PATH, O_WRONLY | O_CLOEXEC);
    if (log_fd < 0) {
        device_wait_line(SIM_LOG_PATH, "open_failed", errno, wait0);
        rc = 4;
        goto stop;
    }
    close(log_fd);
    motor_fd = open(SIM_MOTOR_PATH, O_RDONLY | O_CLOEXEC);
    if (motor_fd < 0) {
        device_wait_line(SIM_MOTOR_PATH, "open_failed", errno, wait0);
        rc = 4;
        goto stop;
    }
    lidar_fd = open(SIM_LIDAR_PATH, O_RDONLY | O_CLOEXEC);
    if (lidar_fd < 0) {
        device_wait_line(SIM_LIDAR_PATH, "open_failed", errno, wait0);
        rc = 4;
        goto stop;
    }
    close(lidar_fd);

    cargv = calloc((size_t)nargs + 2, sizeof *cargv);
    if (cargv == NULL) {
        rc = 1;
        goto stop;
    }
    cargv[0] = (char *)ctl;
    for (int i = 0; i < nargs; i++) {
        cargv[i + 1] = argv[first_arg + i];
    }
    if (start_child(&ctl_pid, ctl, cargv, cout_fd, cout_fd, 1) != 0) {
        fprintf(stderr, "runner: cannot start the controller: %s\n", strerror(errno));
        rc = 1;
        goto stop;
    }
    close(cout_fd);
    spawn_tick = tick_now(motor_fd);
    memset(&sp, 0, sizeof sp);
    sp.sched_priority = RUNNER_PRIO;   /* raised after both children are started, so neither inherits it */
    pthread_setschedparam(pthread_self(), SCHED_FIFO, &sp);

    if (fault != NULL) {
        struct sim_ctl_arm a;

        memset(&a, 0, sizeof a);
        a.magic = SIM_CTL_MAGIC;
        a.version = SIM_CTL_VERSION;
        a.fault = fault[1] == '2' ? SIM_FAULT_F2 : SIM_FAULT_F3;
        a.at_tick = at_tick;
        a.pgid = (int32_t)ctl_pid;
        arm_result = write(ctl_fd, &a, sizeof a) == (ssize_t)sizeof a ? EOK : errno;
        if (arm_result != EOK) {
            rc = 5;
            goto stop;
        }
    }

    deadline = mono_ns() + (uint64_t)ticks * 10000000ULL * 4ULL + 30000000000ULL;
    while (!simd_done) {
        int st;

        if (waitpid(simd_pid, &simd_status, WNOHANG) == simd_pid) {
            simd_done = 1;
            break;
        }
        if (!ctl_done) {
            pid_t w = waitpid(ctl_pid, &st, WNOHANG | WUNTRACED);

            if (w == ctl_pid && WIFSTOPPED(st)) {
                if (stopped_tick < 0) {
                    stopped_tick = tick_now(motor_fd);
                }
            } else if (w == ctl_pid) {
                ctl_done = 1;
                ctl_status = st;
                exit_tick = tick_now(motor_fd);
            }
        }
        if (mono_ns() > deadline) {
            timeout = 1;
            rc = 3;
            break;
        }
        nap(POLL_NS);
    }

stop:
    if (ctl_pid > 0 && !ctl_done) {
        if (killpg(ctl_pid, SIGKILL) == 0) {   /* the whole group; a stopped process dies too */
            killed_by_runner = 1;
        }
        for (uint64_t t0 = mono_ns(); !ctl_done && mono_ns() - t0 < REAP_WAIT_NS;) {
            if (waitpid(ctl_pid, &ctl_status, WNOHANG) == ctl_pid) {
                ctl_done = 1;
            } else {
                nap(POLL_NS);
            }
        }
    }
    if (simd_pid > 0 && !simd_done) {
        kill(simd_pid, SIGKILL);
        for (uint64_t t0 = mono_ns(); !simd_done && mono_ns() - t0 < REAP_WAIT_NS;) {
            if (waitpid(simd_pid, &simd_status, WNOHANG) == simd_pid) {
                simd_done = 1;
            } else {
                nap(POLL_NS);
            }
        }
    }
    if (ctl_pid > 0) {
        group_gone = kill(-ctl_pid, 0) == -1 && errno == ESRCH;
    }
    if (rc == 0 && (!simd_done || !WIFEXITED(simd_status) || WEXITSTATUS(simd_status) != 0)) {
        rc = 4;
    }

report:
    printf("=== CRASHLAB BEGIN runner.%s\n", label);
    printf("RUN scenario=%s scenario_sha256=%s controller=%s controller_sha256=%s simd_sha256=%s fault=%s at_tick=",
           base_name(scen), scen_sha, base_name(ctl), ctl_sha, simd_sha, fault != NULL ? fault : "none");
    if (at != NULL) {
        printf("%llu", at_tick);
    } else {
        printf("none");
    }
    printf(" args=%d\n", nargs);
    if (ctl_pid > 0) {
        printf("SPAWN simd_pid=%d controller_pid=%d controller_pgid=%d", (int)simd_pid, (int)ctl_pid, (int)ctl_pid);
        print_tick("controller_tick", spawn_tick);
        printf("\n");
    }
    if (fault != NULL && arm_result != -1) {
        printf("ARM fault=%s at_tick=%llu pgid=%d result=%s\n", fault, at_tick, (int)ctl_pid, errno_name(arm_result));
    }
    describe_status(how, sizeof how, ctl_done ? ctl_status : 0);
    printf("EXIT simd_rc=%d controller=%s", simd_done && WIFEXITED(simd_status) ? WEXITSTATUS(simd_status) : -1,
           ctl_pid > 0 && ctl_done ? how : "running");
    print_tick("stopped_tick", stopped_tick);
    print_tick("exit_tick", exit_tick);
    printf(" killed_by_runner=%d group_gone=%d timeout=%d\n", killed_by_runner, group_gone, timeout);
    printf("=== CRASHLAB END runner.%s rc=%d\n", label, rc);
    fflush(stdout);
    return rc;
}
