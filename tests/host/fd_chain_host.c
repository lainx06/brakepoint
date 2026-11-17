/*
 * Host harness for T-04b ruling R141 (finding F-3: the controller under test inherited a write descriptor to the
 * runner's evidence file), used by tests/host/test_t04b_r141.py and docs/evidence/T-04b/r141/redgreen_fds.py.
 *
 * It runs the chain lab_test -> runner -> controller on the host with the lab's own code at each step where that code
 * builds on the host:
 *   - lab_test's side: the real run_runner() of a lab_test.c, extracted from that file's text by the test into
 *     run_runner.inc (with lab_test's three folder globals). It opens runner.<label>.trace, forks, dup2s it onto the
 *     child's stdout and execs <bin_dir>/runner, exactly as on the target.
 *   - the runner's side: a stand-in (lab_test's real runner needs QNX), run as <bin_dir>/runner. It opens the
 *     controller's output file close-on-exec as runner.c does (open_out), runs the real lab_fd.h sweep unless
 *     FD_CHAIN_SWEEP=0 (the runner before R141), and spawns <bin_dir>/<controller> with runner.c's three file actions
 *     (stdin /dev/null, stdout and stderr the output file). A failed sweep refuses the spawn and exits 7, as runner.c.
 *   - the controller: the real boundary_probe.c's probe_fds(), the probe's first step (the file is included below
 *     with its main renamed), run as <bin_dir>/boundary_probe.
 *   - the judgment: the probe's output file read by lab_judge.h's lj_probe_read and judged by lj_i1_fds, the I1 code
 *     lab_test runs; a runner rc by lj_runner_rc_reason.
 *
 * T-04b R142 (F-3's fix for lab_test's other children), built with -DFD_CHAIN_RUN_CHILDREN as well: lab_test's own
 * code for its other children, cut from a lab_test.c's text by tests/host/test_t04b_r142.py into the frag_*.inc files
 * included in the wrappers below, each wrapper giving the locals that code uses:
 *   - L1's simd launch (frag_l1_simd.inc) and D1's (frag_d1_simd.inc): open simd.<id>.trace, fork, dup2, exec simd;
 *   - kt_begin's tracelogger launch (frag_kt.inc): open its log and /dev/null, fork, three dup2s, exec tracelogger;
 *   - L1's device opens and log_client: the real l1_wait() (frag_l1_wait.inc), L1's three log writers
 *     (frag_l1_writers.inc) and the log_client fork (frag_l1_helper.inc); then, still holding ctl and motor as L1
 *     leaves them, D1's simd launch and the I1 runner (run_runner.inc), the rows that follow L1 in a lab run.
 * Each child is this binary again, run as simd, tracelogger or log_client: probe_fds(), the same report as the
 * controller's, judged by lj_i1_fds. The device paths are files in OUT_DIR; NEED and CHECK only print.
 *
 * One binary, its role taken from the name it is run as (argv[0]'s last part):
 *   fd_chain_host labtest BIN_DIR OUT_DIR LABEL     lab_test's run_runner(LABEL, "boundary_probe", ...), exit 0 if it
 *                                                   ran (built only with -DFD_CHAIN_RUN_RUNNER, needs run_runner.inc)
 *   runner ...                                      the stand-in runner (the argv run_runner gives)
 *   boundary_probe, simd, tracelogger, log_client   probe_fds(), then exit 0
 *   fd_chain_host l1simd|d1simd|kt BIN_DIR OUT_DIR  one child's launch (-DFD_CHAIN_RUN_CHILDREN); its report lands in
 *                                                   OUT_DIR/simd.L1.trace, simd.C7-replay.trace or kt.log
 *   fd_chain_host l1 BIN_DIR OUT_DIR                L1's opens and log_client (its report on this stdout), then D1's
 *                                                   simd and the I1 runner chain (-DFD_CHAIN_RUN_CHILDREN)
 *   fd_chain_host judge FILE                        "<VERDICT><notes>" of lj_i1_fds on the report in FILE
 *   fd_chain_host rcreason N                        lj_runner_rc_reason(N)
 *   fd_chain_host sweep N...                        opens N files (the first close-on-exec, the rest not), runs
 *                                                   lab_fd_cloexec_from(3, {the first}, ...), prints the result and
 *                                                   each descriptor's FD_CLOEXEC afterwards
 */
#define _POSIX_C_SOURCE 200809L

#include <errno.h>
#include <fcntl.h>
#include <spawn.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/wait.h>
#include <unistd.h>

#include "lab_fd.h"
#include "lab_judge.h"

#define main boundary_probe_main
#include "boundary_probe.c"
#undef main

extern char **environ;

#ifdef FD_CHAIN_RUN_RUNNER
#include "run_runner.inc"
#endif

#ifdef FD_CHAIN_RUN_CHILDREN
#include <stdint.h>

#include "fc_common.h"

/* what lab_test's cut code uses, given here: the device paths are files in OUT_DIR; NEED and CHECK print only */
static char h_ctl[512], h_log[512], h_motor[512], h_lidar[512], h_kt_logger[512];
#undef SIM_CTL_PATH
#undef SIM_LOG_PATH
#undef SIM_MOTOR_PATH
#undef SIM_LIDAR_PATH
#define SIM_CTL_PATH h_ctl
#define SIM_LOG_PATH h_log
#define SIM_MOTOR_PATH h_motor
#define SIM_LIDAR_PATH h_lidar
#define KT_LOGGER h_kt_logger
#define KT_ARGS "-d1"
#define L1_WAIT_NS 1000000000ULL
#define NEED(cond, ...)                                    \
    do {                                                   \
        if (!(cond)) {                                     \
            fprintf(stderr, "NEED failed: " __VA_ARGS__);  \
            fputc('\n', stderr);                           \
            return -1;                                     \
        }                                                  \
    } while (0)
#define CHECK(cond, ...)                                   \
    do {                                                   \
        if (!(cond)) {                                     \
            fprintf(stderr, "CHECK failed: " __VA_ARGS__); \
            fputc('\n', stderr);                           \
        }                                                  \
    } while (0)

struct h_row {
    const char *id;
    const char *arg;
};
struct h_kt {
    pid_t pid;
    char log[512];
    char kev[512];
};
static int l1_fds[3] = { -1, -1, -1 };

static void wait_note(int failed, const char *path, const char *result, int err, uint64_t t0)
{
    fprintf(stderr, "device_wait%s path=%s result=%s errno=%d t0=%llu\n", failed ? "_failed" : "", path, result, err,
            (unsigned long long)t0);
}

#include "frag_l1_wait.inc"

static int l1_simd_launch(const char *sp, const char *fp, const char *out, const struct h_row *rw)
{
    int fd, st;
    pid_t simd;

#include "frag_l1_simd.inc"
    return waitpid(simd, &st, 0) == simd ? 0 : -1;
}

static int d1_simd_launch(const char *sp, const char *fp, const char *alog, const char *out, const struct h_row *rw)
{
    int st, fd;
    pid_t pid;

#include "frag_d1_simd.inc"
    return 0;
}

static int kt_launch(struct h_kt *k, const char *attr)
{
    int fd, nul, st;

    k->pid = -1;
#include "frag_kt.inc"
    return k->pid > 0 && waitpid(k->pid, &st, 0) == k->pid ? 0 : -1;
}

/* L1 up to its log_client, as l1() runs it; then the three log writers closed and ctl and motor kept, as l1() leaves
 * them (it never closes them) */
static int l1_children(const char *lc, int *ctl_out, int *motor_out)
{
    int motor = -1, ctl, st;
    pid_t helper;

    ctl = l1_wait(getpid(), &motor);
    if (ctl < 0) {
        return -1;
    }
#include "frag_l1_writers.inc"
#include "frag_l1_helper.inc"
    if (helper <= 0 || waitpid(helper, &st, 0) != helper) {
        return -1;
    }
    for (int i = 0; i < 3; i++) {
        if (l1_fds[i] >= 0) {
            close(l1_fds[i]);
        }
    }
    *ctl_out = ctl;
    *motor_out = motor;
    return 0;
}

static int children_main(const char *what, const char *bin, const char *out)
{
    char sp[512], fp[512], path[512], alog[512];
    struct h_row l1row = { "L1", NULL }, d1row = { "D1", "C7-replay" };

    snprintf(sp, sizeof sp, "%s/simd", bin);
    snprintf(fp, sizeof fp, "%s/f5.scn", out);
    snprintf(alog, sizeof alog, "%s/C7.accept", out);
    snprintf(h_kt_logger, sizeof h_kt_logger, "%s/tracelogger", bin);
    snprintf(h_ctl, sizeof h_ctl, "%s/dev.ctl", out);
    snprintf(h_log, sizeof h_log, "%s/dev.log", out);
    snprintf(h_motor, sizeof h_motor, "%s/dev.motor", out);
    snprintf(h_lidar, sizeof h_lidar, "%s/dev.lidar", out);
    if (strcmp(what, "l1simd") == 0) {
        snprintf(path, sizeof path, "%s/simd.%s.trace", out, l1row.id);
        return l1_simd_launch(sp, fp, path, &l1row) == 0 ? 0 : 1;
    }
    if (strcmp(what, "d1simd") == 0) {
        snprintf(path, sizeof path, "%s/simd.%s.trace", out, d1row.arg);
        return d1_simd_launch(sp, fp, alog, path, &d1row) == 0 ? 0 : 1;
    }
    if (strcmp(what, "kt") == 0) {
        struct h_kt k;

        snprintf(k.log, sizeof k.log, "%s/kt.log", out);
        snprintf(k.kev, sizeof k.kev, "%s/kt.kev", out);
        return kt_launch(&k, "crashlab_row=M5") == 0 ? 0 : 1;
    }
    if (strcmp(what, "l1") == 0) {
        int ctl = -1, motor = -1;

        snprintf(path, sizeof path, "%s/log_client", bin);
        if (l1_children(path, &ctl, &motor) != 0) {
            return 1;
        }
        snprintf(path, sizeof path, "%s/simd.%s.trace", out, d1row.arg);
        if (d1_simd_launch(sp, fp, alog, path, &d1row) != 0) {
            return 1;
        }
        snprintf(bin_dir, sizeof bin_dir, "%s", bin);
        out_dir = out;
        fix_dir = out;
        return run_runner("I1", "boundary_probe", "f0.scn", NULL, 0, NULL, 0) == 0 ? 0 : 1;
    }
    return 2;
}
#endif

static const char *base(const char *p)
{
    const char *s = strrchr(p, '/');

    return s != NULL ? s + 1 : p;
}

/* The stand-in runner: argv as run_runner builds it (runner --simd S --controller C --scenario F --label L --out D ...) */
static int stand_in_runner(int argc, char **argv)
{
    const char *ctl = NULL, *label = NULL, *out = NULL, *sw = getenv("FD_CHAIN_SWEEP");
    char path[512];
    int cout_fd;
    posix_spawn_file_actions_t fa;
    pid_t pid;
    int st = 0, r;
    char *cargv[2];

    for (int i = 1; i + 1 < argc; i++) {
        if (strcmp(argv[i], "--controller") == 0) {
            ctl = argv[++i];
        } else if (strcmp(argv[i], "--label") == 0) {
            label = argv[++i];
        } else if (strcmp(argv[i], "--out") == 0) {
            out = argv[++i];
        }
    }
    if (ctl == NULL || label == NULL || out == NULL) {
        printf("RUNNER usage\n");
        return 2;
    }
    snprintf(path, sizeof path, "%s/controller.%s.txt", out, label);
    cout_fd = open(path, O_WRONLY | O_CREAT | O_TRUNC | O_CLOEXEC, 0644);   /* as runner.c's open_out */
    if (cout_fd < 0) {
        printf("RUNNER cannot open %s\n", path);
        return 1;
    }
    if (sw == NULL || strcmp(sw, "0") != 0) {
        const int must[] = { cout_fd };
        struct lab_fd_sweep s;

        if (lab_fd_cloexec_from(3, must, 1, &s) != 0) {
            printf("RUNNER inherited_descriptor fd=%d errno=%d rc=7\n", s.bad_fd, errno);
            fflush(stdout);
            return 7;
        }
        printf("RUNNER sweep found=%zu marked=%zu", s.found, s.nmarked);
        for (size_t i = 0; i < s.nmarked && i < sizeof s.marked / sizeof s.marked[0]; i++) {
            printf("%s%d", i == 0 ? " fds=" : ",", s.marked[i]);
        }
        printf("\n");
    } else {
        printf("RUNNER sweep off\n");
    }
    fflush(stdout);
    posix_spawn_file_actions_init(&fa);
    posix_spawn_file_actions_addopen(&fa, 0, "/dev/null", O_RDONLY, 0);   /* runner.c's start_child: the same three */
    posix_spawn_file_actions_adddup2(&fa, cout_fd, 1);
    posix_spawn_file_actions_adddup2(&fa, cout_fd, 2);
    cargv[0] = (char *)ctl;
    cargv[1] = NULL;
    r = posix_spawn(&pid, ctl, &fa, NULL, cargv, environ);
    posix_spawn_file_actions_destroy(&fa);
    if (r != 0 || waitpid(pid, &st, 0) != pid) {
        printf("RUNNER spawn failed %d\n", r);
        return 1;
    }
    printf("RUNNER rc=0 controller_exit=%d\n", WIFEXITED(st) ? WEXITSTATUS(st) : -1);
    return 0;
}

static int judge_file(const char *path)
{
    static char buf[65536];
    struct lj_probe probes[16];
    struct lj_ctx cx;
    FILE *f = fopen(path, "rb");
    size_t n, np;

    if (f == NULL) {
        printf("ERR cannot read %s\n", path);
        return 2;
    }
    n = fread(buf, 1, sizeof buf - 1, f);
    fclose(f);
    buf[n] = '\0';
    lj_reset(&cx);
    np = lj_probe_read(&cx, buf, probes, sizeof probes / sizeof probes[0]);
    lj_i1_fds(&cx, probes, np);
    printf("%s%s\n", cx.v == LJ_PASS ? "PASS" : cx.v == LJ_FAIL ? "FAIL" : "INCONCLUSIVE", cx.detail);
    return 0;
}

static int sweep_test(int n)
{
    int fds[8];
    struct lab_fd_sweep s;
    int r;

    if (n < 1 || n > 8) {
        return 2;
    }
    for (int i = 0; i < n; i++) {
        fds[i] = open("/dev/null", O_RDONLY | (i == 0 ? O_CLOEXEC : 0));
    }
    r = lab_fd_cloexec_from(3, fds, 1, &s);
    printf("SWEEP r=%d errno=%d found=%zu marked=%zu bad=%d", r, r != 0 ? errno : 0, s.found, s.nmarked, s.bad_fd);
    for (int i = 0; i < n; i++) {
        int fl = fcntl(fds[i], F_GETFD);

        printf(" fd%d=%s", fds[i], fl == -1 ? "closed" : (fl & FD_CLOEXEC) ? "cloexec" : "inherit");
    }
    printf("\n");
    return 0;
}

int main(int argc, char **argv)
{
    const char *me = base(argv[0]);

    if (strcmp(me, "runner") == 0) {
        return stand_in_runner(argc, argv);
    }
    if (strcmp(me, "boundary_probe") == 0 || strcmp(me, "simd") == 0 || strcmp(me, "tracelogger") == 0 ||
        strcmp(me, "log_client") == 0) {
        probe_fds();
        return 0;
    }
    if (argc == 3 && strcmp(argv[1], "judge") == 0) {
        return judge_file(argv[2]);
    }
    if (argc == 3 && strcmp(argv[1], "rcreason") == 0) {
        printf("%s\n", lj_runner_rc_reason(atoi(argv[2])));
        return 0;
    }
    if (argc == 3 && strcmp(argv[1], "sweep") == 0) {
        return sweep_test(atoi(argv[2]));
    }
#ifdef FD_CHAIN_RUN_RUNNER
    if (argc == 5 && strcmp(argv[1], "labtest") == 0) {
        snprintf(bin_dir, sizeof bin_dir, "%s", argv[2]);
        out_dir = argv[3];
        fix_dir = argv[3];
        return run_runner(argv[4], "boundary_probe", "f0.scn", NULL, 0, NULL, 0) == 0 ? 0 : 1;
    }
#endif
#ifdef FD_CHAIN_RUN_CHILDREN
    if (argc == 4) {
        return children_main(argv[1], argv[2], argv[3]);
    }
#endif
    printf("ERR usage\n");
    return 2;
}
