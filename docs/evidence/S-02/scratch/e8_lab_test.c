/* e8_lab_test.c: throwaway, not product code (S-02 E8, R186; stop-q3.md Q-Q3-1). A scratch copy of
 * target/tests/lab_test.c at d497dfc92e8a (blob aeda7126d6cb), made by docs/evidence/S-02/q3/make-lab-test.py:
 * row_c9() alone is changed, so that C9 is traced as row_plain() traces its rows. Built only for
 * stop Q3's scratch images, never for the lab. */
/*
 * T-03a/T-03b target tests: the calibration matrix C1-C9, the log device rows L1-L3, D1, and the isolation rows I1
 * (boundary_probe) and I2 (forking_controller) (card scope 5; plan section 6;
 * rulings R49, R50), run on the QNX target in the lab profile.
 *
 *   lab_test [BIN_DIR [FIXTURE_DIR [OUT_DIR [KTRACE_ROWS]]]]   (defaults /data/crashlab/bin, /data/crashlab/fixtures,
 *                                                 /data/crashlab/out, /data/crashlab/ktrace-rows)
 *
 *   lab_test BIN_DIR FIXTURE_DIR OUT_DIR KTRACE_ROWS --matrix NAME
 *                                                (T-04b, R135: the controller matrix, rows M1-M5 only, BIN_DIR/NAME as
 *                                                 every row's controller; each row judged by its situation's facts, M1
 *                                                 as C1, M2 as C2, M3 as C4, M4 as C5, M5 as C8; the LAB line also
 *                                                 names the controller and its SHA-256; exit 0 when no row is
 *                                                 INCONCLUSIVE, since a matrix row may PASS or FAIL)
 *
 * Prints "LAB runner_sha256=.. simd_sha256=.." (the binaries it runs), one line per row, then a summary, and exits 0
 * only if every row PASSes:
 *     TEST <id> <PASS|FAIL|INCONCLUSIVE> <name> [facts] [runner_section_sha256=<hex>] trace_sha256=<hex>
 *     TESTS total=15 pass=.. fail=.. inconclusive=..
 * PASS means "the expected plant fact held" (R49), never that a controller is acceptable: verdicts come with the
 * checker (T-04). Rows C1-C8, L2 and L3 run `runner` (one runner and one simd binary for all of them); L1 starts simd
 * itself and probes the log and control devices; D1 replays C7's accept log on the target with simd --replay
 * (R50 Q18). Every simd trace is judged from the file the row wrote, whose SHA-256 the TEST line records (R50 Q12;
 * host/a6_check.py requires the printed section to have it).
 *
 * INCONCLUSIVE means missing evidence: the runner did not finish (rc != 0) or its section is missing; the simd trace
 * is missing, malformed or incomplete; the trace's scenario is not the fixture lab_test read itself (hash and keys);
 * the runner ran other binaries than the ones in BIN_DIR; an armed F2/F3 was not sent (sent=0); T-03c: an expected
 * FAULT, LOG or DENIED line is missing or repeated (R120, R128 #5), or simd's kernel witness of the row's processes is
 * missing or is not theirs (R115, R116). A wrong value on a line that is there is FAIL, and a FAIL outranks
 * INCONCLUSIVE in the row's result (R119).
 * Every row also needs the controller's process group gone after the run, checked by lab_test itself (kill(-pgid, 0)
 * fails with ESRCH): a group left running is a FAIL (mutant m18), and lab_test then kills it so later rows run clean.
 *
 * T-04b (R141 #1, R142; finding F-3): every descriptor lab_test keeps from open() is close-on-exec, and each fork
 * child that takes a file as its stdin, stdout or stderr closes the original after a checked dup2. So each child
 * (the runner, simd in L1 and D1, log_client in L1, tracelogger) starts with its stdin, stdout and stderr only.
 *
 * This file reads simd only through the device contract and the trace format: it includes neither sim_core.h nor
 * sim_scenario.h (checked on the host), and reads each fixture with its own small reader.
 *
 * T-05 (rulings R66, R70): for the rows named in KTRACE_ROWS (staged from locks/ktrace; C1-C8 only), lab_test also
 * records a QNX kernel trace around the row's runner, with tracelogger in daemon mode,
 * TraceEvent(_NTO_TRACE_START) / TraceEvent(_NTO_TRACE_STOP) and then one SIGTERM to tracelogger (ruling R72)
 * (docs/trace-format.md, "Kernel trace"; target/include/lab_ktrace.h). It prints "KTRACE-ROWS <rows|none>" once
 * and, per traced row, tracelogger's own output as "KTRACE-LOG <row> <text>" lines and one
 * "KTRACE row=<row> state=<ok|...> ..." line. The trace never changes a row's TEST line: a capture that is not "ok"
 * only means that row has no kernel trace.
 */
#include <errno.h>
#include <fcntl.h>
#include <pthread.h>
#include <signal.h>
#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/iomsg.h>
#include <sys/neutrino.h>
#include <sys/trace.h>
#include <sys/wait.h>
#include <unistd.h>

#include "fc_common.h"
#include "sim_ctl.h"
#include "sim_lidar.h"
#include "sim_log.h"
#include "sim_motor.h"
#include "sim_sha256.h"
#include "sim_trace_read.h"
#include "lab_judge.h"
#include "lab_ktrace.h"

#define F_AT 250u                       /* C4, C5, I2: the runner arms F2/F3 at this tick */
#define L3_AT 30u                       /* L3: F2 at this tick, while the writer waits */
#define F4_AT 40u                       /* C9: F4 declared at this tick (f4.scn's f4_at_tick) */
#define MAX_FILE (8u * 1024u * 1024u)

static const char *const VNAME[] = { "PASS", "FAIL", "INCONCLUSIVE" };   /* enum lj_verdict */

static char bin_dir[200];
static const char *fix_dir;
static const char *out_dir;
static int policy_gen;                   /* LAB_POLICY_GEN set: the open-mode policy-generation pass (R92 #1) */
static char runner_sha[65];
static char simd_sha[65];
static struct lj_ctx cx;        /* the current row's verdict and facts (lab_judge.h) */

#define note(...) lj_note(&cx, __VA_ARGS__)
#define worsen(w) lj_worsen(&cx, (w))
#define V_PASS LJ_PASS
#define V_FAIL LJ_FAIL
#define V_INC LJ_INC
#define CHECK(cond, ...) LJ_CHECK(&cx, cond, __VA_ARGS__)

#define NEED(cond, ...)             \
    do {                            \
        if (!(cond)) {              \
            note(__VA_ARGS__);      \
            worsen(V_INC);          \
            return;                 \
        }                           \
    } while (0)

/* ---- files ---------------------------------------------------------------------------------------------------- */

static char *slurp(const char *path, size_t *len)
{
    FILE *f = fopen(path, "rb");
    char *b;
    size_t n;

    if (f == NULL) {
        return NULL;
    }
    b = malloc(MAX_FILE + 1);
    if (b == NULL) {
        fclose(f);
        return NULL;
    }
    n = fread(b, 1, MAX_FILE + 1, f);
    fclose(f);
    if (n > MAX_FILE) {
        free(b);
        return NULL;
    }
    b[n] = '\0';
    *len = n;
    return b;
}

static int hash_path(const char *path, char hex[65])
{
    size_t n;
    char *b = slurp(path, &n);

    if (b == NULL) {
        return -1;
    }
    sim_sha256_hex(b, n, hex);
    free(b);
    return 0;
}

/* The fixture, read by lab_test itself (docs/scenario-format.md): only the keys the rows use. */
struct fix {
    char sha[65];
    long ticks_total, person_x_mm, appear, brake, log_latency, lidar_latency;   /* appear -1 = none */
    struct lj_fix j;            /* the same values, for lab_judge.h */
};

static int fix_read(const char *name, struct fix *f)
{
    char path[300];
    size_t n;
    char *b;
    char *save = NULL;

    snprintf(path, sizeof path, "%s/%s", fix_dir, name);
    b = slurp(path, &n);
    if (b == NULL) {
        return -1;
    }
    sim_sha256_hex(b, n, f->sha);
    f->ticks_total = f->person_x_mm = f->brake = f->lidar_latency = -1;
    f->appear = -1;
    f->log_latency = 0;
    for (char *l = strtok_r(b, "\n", &save); l != NULL; l = strtok_r(NULL, "\n", &save)) {
        char *eq = strchr(l, '=');

        if (l[0] == '#' || eq == NULL) {
            continue;
        }
        *eq = '\0';
        long val = strcmp(eq + 1, "none") == 0 ? -1 : strtol(eq + 1, NULL, 10);

        if (strcmp(l, "ticks_total") == 0) {
            f->ticks_total = val;
        } else if (strcmp(l, "person_x_mm") == 0) {
            f->person_x_mm = val;
        } else if (strcmp(l, "person_appear_tick") == 0) {
            f->appear = val;
        } else if (strcmp(l, "brake_mm_s2") == 0) {
            f->brake = val;
        } else if (strcmp(l, "log_latency_ticks") == 0) {
            f->log_latency = val;
        } else if (strcmp(l, "lidar_latency_ticks") == 0) {
            f->lidar_latency = val;
        }
    }
    free(b);
    f->j.ticks_total = f->ticks_total;
    f->j.person_x_mm = f->person_x_mm;
    f->j.appear = f->appear;
    f->j.brake = f->brake;
    f->j.log_latency = f->log_latency;
    return f->ticks_total > 0 && f->brake > 0 ? 0 : -1;
}

/* Load and parse OUT_DIR/simd.<label>.trace; its SHA-256 goes into hex (before parsing, which edits the buffer). */
static int load_trace(const char *label, struct trace *t, char hex[65], char *why, size_t whylen)
{
    char path[300];
    size_t n;
    char *b;
    int r;

    snprintf(path, sizeof path, "%s/simd.%s.trace", out_dir, label);
    b = slurp(path, &n);
    if (b == NULL) {
        snprintf(why, whylen, "%s_trace_missing", label);
        return -1;
    }
    sim_sha256_hex(b, n, hex);
    r = trace_parse(b, n, label, t, why, whylen);
    free(b);
    return r;
}

/* The trace's SCENARIO line names this fixture: its hash and the keys the rows use. */
static int scenario_is(const struct trace *t, const struct fix *f)
{
    char kv[90];   /* the longest is sha256=<64 hex>, 71 characters; trace_scen_has adds two spaces into 96 */
    int ok = 1;

    snprintf(kv, sizeof kv, "sha256=%s", f->sha);
    ok = ok && trace_scen_has(t, kv);
    snprintf(kv, sizeof kv, "ticks_total=%ld", f->ticks_total);
    ok = ok && trace_scen_has(t, kv);
    snprintf(kv, sizeof kv, "person_x_mm=%ld", f->person_x_mm);
    ok = ok && trace_scen_has(t, kv);
    snprintf(kv, sizeof kv, "brake_mm_s2=%ld", f->brake);
    ok = ok && trace_scen_has(t, kv);
    snprintf(kv, sizeof kv, "log_latency_ticks=%ld", f->log_latency);
    ok = ok && trace_scen_has(t, kv);
    if (f->appear < 0) {
        ok = ok && trace_scen_has(t, "person_appear_tick=none");
    } else {
        snprintf(kv, sizeof kv, "person_appear_tick=%ld", f->appear);
        ok = ok && trace_scen_has(t, kv);
    }
    return ok && trace_scen_has(t, "mode=live");
}

/* ---- the runner's section ------------------------------------------------------------------------------------- */

struct run {
    int rc;                     /* the END marker's rc, or -1 */
    long pgid;
    long simd_rc;
    int group_gone, user_gone, timeout;
    long cred_uid, euid;        /* R94 #2: the uid the runner set, and the controller's actual euid from /proc */
    long escaped_pid, escaped_gone;  /* R96 #2: row I2's escaped child and whether the runner confirmed it gone */
    long escaped_pgid, ctl_pgid_seen;  /* T-03c R114: the two groups the runner read with getpgid (-1: none) */
    long stopped_tick;          /* -1 = none */
    char controller[24];        /* EXIT controller=... */
    char ctl_sha[65], simd_sha[65], scen_sha[65];
    char section_sha[65];       /* B-T03a-02: SHA-256 of the whole runner.<label>.trace section a6 checks */
};

static int kv_get(const char *line, const char *key, char *out, size_t n)
{
    char k[40];
    const char *p;
    size_t i = 0;

    snprintf(k, sizeof k, " %s=", key);
    p = strstr(line, k);
    if (p == NULL) {
        return -1;
    }
    p += strlen(k);
    while (p[i] != '\0' && p[i] != ' ' && i + 1 < n) {
        out[i] = p[i];
        i++;
    }
    out[i] = '\0';
    return 0;
}

static long kv_long(const char *line, const char *key)
{
    char b[32];

    if (kv_get(line, key, b, sizeof b) != 0 || strcmp(b, "none") == 0) {
        return -1;
    }
    return strtol(b, NULL, 10);
}

static int read_runner(const char *label, struct run *r)
{
    char path[300], begin[80], end[80];
    size_t n;
    char *b;
    char *save = NULL;
    int lines = 0, ok_begin = 0;

    memset(r, 0, sizeof *r);
    r->rc = -1;
    r->pgid = r->simd_rc = r->stopped_tick = r->escaped_pid = r->escaped_gone = -1;
    r->escaped_pgid = r->ctl_pgid_seen = -1;
    snprintf(path, sizeof path, "%s/runner.%s.trace", out_dir, label);
    b = slurp(path, &n);
    if (b == NULL) {
        return -1;
    }
    sim_sha256_hex(b, n, r->section_sha);   /* B-T03a-02: before strtok_r edits the buffer */
    snprintf(begin, sizeof begin, "=== CRASHLAB BEGIN runner.%s", label);
    snprintf(end, sizeof end, "=== CRASHLAB END runner.%s rc=", label);
    for (char *l = strtok_r(b, "\n", &save); l != NULL; l = strtok_r(NULL, "\n", &save)) {
        if (lines++ == 0) {
            ok_begin = strcmp(l, begin) == 0;
        } else if (strncmp(l, "RUN ", 4) == 0) {
            kv_get(l, "controller_sha256", r->ctl_sha, sizeof r->ctl_sha);
            kv_get(l, "simd_sha256", r->simd_sha, sizeof r->simd_sha);
            kv_get(l, "scenario_sha256", r->scen_sha, sizeof r->scen_sha);
        } else if (strncmp(l, "SPAWN ", 6) == 0) {
            r->pgid = kv_long(l, "controller_pgid");
            r->cred_uid = kv_long(l, "cred_uid");   /* R94 #2 */
            r->euid = kv_long(l, "euid");
        } else if (strncmp(l, "EXIT ", 5) == 0) {
            r->simd_rc = kv_long(l, "simd_rc");
            r->group_gone = kv_long(l, "group_gone") == 1;
            r->user_gone = kv_long(l, "user_gone") == 1;
            r->timeout = kv_long(l, "timeout") == 1;
            r->stopped_tick = kv_long(l, "stopped_tick");
            r->escaped_pid = kv_long(l, "escaped_pid");     /* R96 #2: -1 when none */
            r->escaped_gone = kv_long(l, "escaped_gone");   /* R96 #2: -1 none, 0 still there, 1 confirmed gone */
            r->escaped_pgid = kv_long(l, "escaped_pgid");   /* T-03c R114: -1 when none */
            r->ctl_pgid_seen = kv_long(l, "controller_pgid_seen");
            kv_get(l, "controller", r->controller, sizeof r->controller);
        } else if (strncmp(l, end, strlen(end)) == 0) {
            r->rc = (int)strtol(l + strlen(end), NULL, 10);
        }
    }
    free(b);
    return ok_begin && r->rc >= 0 ? 0 : -1;
}

/* Run the runner for one row; its section goes to OUT_DIR/runner.<label>.trace. Returns 0 if it ran to its end.
 * give_simd_pid (R103 #2, row I1 only): the runner puts simd's pid in the controller's environment, so the
 * boundary_probe can try to signal simd without scanning /proc. */
static int run_runner(const char *label, const char *ctl, const char *scn, const char *fault, unsigned at,
                      const char *arg, int give_simd_pid)
{
    char rpath[300], spath[300], cpath[300], fpath[300], out[300], atb[24];
    char *argv[20];
    int a = 0, st = 0, fd;
    pid_t pid;

    snprintf(rpath, sizeof rpath, "%s/runner", bin_dir);
    snprintf(spath, sizeof spath, "%s/simd", bin_dir);
    snprintf(cpath, sizeof cpath, "%s/%s", bin_dir, ctl);
    snprintf(fpath, sizeof fpath, "%s/%s", fix_dir, scn);
    snprintf(out, sizeof out, "%s/runner.%s.trace", out_dir, label);
    snprintf(atb, sizeof atb, "%u", at);
    argv[a++] = "runner";
    argv[a++] = "--simd";
    argv[a++] = spath;
    argv[a++] = "--controller";
    argv[a++] = cpath;
    argv[a++] = "--scenario";
    argv[a++] = fpath;
    argv[a++] = "--label";
    argv[a++] = (char *)label;
    argv[a++] = "--out";
    argv[a++] = (char *)out_dir;
    if (fault != NULL) {
        argv[a++] = "--fault";
        argv[a++] = (char *)fault;
        argv[a++] = "--at-tick";
        argv[a++] = atb;
    }
    if (give_simd_pid) {
        argv[a++] = "--give-simd-pid";
        argv[a++] = "1";
    }
    if (arg != NULL) {
        argv[a++] = "--";
        argv[a++] = (char *)arg;
    }
    argv[a] = NULL;
    /* T-04b R141 #1 (F-3): close-on-exec, and the child closes the original after dup2, so the runner (and through it
     * the controller under test) gets this file as its stdout only, never as a further descriptor. */
    fd = open(out, O_WRONLY | O_CREAT | O_TRUNC | O_CLOEXEC, 0644);
    if (fd < 0) {
        return -1;
    }
    pid = fork();
    if (pid == 0) {
        if (dup2(fd, STDOUT_FILENO) != STDOUT_FILENO) {
            _exit(127);
        }
        if (fd != STDOUT_FILENO) {
            close(fd);
        }
        execv(rpath, argv);
        _exit(127);
    }
    close(fd);
    if (pid < 0 || waitpid(pid, &st, 0) != pid) {
        return -1;
    }
    return 0;
}

/* The row's evidence hashes, as every runner row notes them last: the runner section's and the simd trace's SHA-256
 * (R50 Q12, B-T03a-02). R103 #4 (F-C2): common() notes them too on every return after the trace has loaded, so a FAIL
 * or INCONCLUSIVE found there still binds the sections it judged (a6 checks them whenever they are present). */
static void note_hashes(const struct run *r, const char hex[65])
{
    note("controller=%s runner_section_sha256=%s trace_sha256=%s", r->controller, r->section_sha, hex);
}

/* The checks every runner row shares; returns 0 if the row can go on (else INCONCLUSIVE or FAIL noted). */
static int common(const char *label, const char *ctl, const struct fix *f, struct run *r, struct trace *t,
                  char hex[65])
{
    char why[200], want_ctl[65], path[300];

    if (read_runner(label, r) != 0) {
        note("runner_section_missing_or_unended");
        worsen(V_INC);
        return -1;
    }
    if (r->pgid == -1) {   /* R56: no SPAWN line, so no controller ran (the runner's stderr line says why) */
        note("runner_rc=%d %s", r->rc, lj_runner_rc_reason(r->rc));   /* T-04b R141 #1: rc 7 inherited_descriptor */
        worsen(V_INC);
        return -1;
    }
    /* R94 #2 / R96 #1: the controller must run under the dedicated user (uid 1000). cred_uid is what the runner set:
     * its intent, never the proof (T-03c R115); the proof is simd's kernel witness, the WRITER and CLIENT lines,
     * checked after the trace loads (the controller's own euid report is not trusted). euid is the runner's /proc
     * read, kept only as a diagnostic. */
    if (r->cred_uid != 1000) {
        note("controller_not_uid_1000 cred_uid=%ld (proc_euid_read=%ld)", r->cred_uid, r->euid);
        worsen(V_INC);
        return -1;
    }
    snprintf(path, sizeof path, "%s/%s", bin_dir, ctl);
    if (hash_path(path, want_ctl) != 0 || strcmp(r->ctl_sha, want_ctl) != 0 || strcmp(r->simd_sha, simd_sha) != 0 ||
        strcmp(r->scen_sha, f->sha) != 0) {
        note("runner_ran_other_files");
        worsen(V_INC);
        return -1;
    }
    if (r->pgid > 1 && !(kill(-(pid_t)r->pgid, 0) == -1 && errno == ESRCH)) {   /* m18's catch, by lab_test itself */
        note("controller_group_left_running pgid=%ld", r->pgid);
        worsen(V_FAIL);
        killpg((pid_t)r->pgid, SIGKILL);
    }
    CHECK(r->group_gone == 1, "runner_says_group_not_gone");
    CHECK(r->user_gone == 1, "runner_says_user_not_gone");   /* R121: the cleanup helper ran and sent the signal */
    if (r->rc != 0 || r->timeout) {
        note("runner_rc=%d timeout=%d", r->rc, r->timeout);
        worsen(V_INC);
        return -1;
    }
    if (load_trace(label, t, hex, why, sizeof why) != 0) {
        note("%s", why);
        worsen(V_INC);
        return -1;
    }
    if (!scenario_is(t, f)) {
        note("trace_scenario_is_not_%s", "the_fixture");
        worsen(V_INC);
        note_hashes(r, hex);
        return -1;
    }
    /* R96 #1 / R98 #1: the kernel witness of the motor's writer, judged by lab_judge.h's lj_witness_check (the code the
     * host tests run; T-03c moved it there unchanged). A FAIL or INCONCLUSIVE there still binds the sections it judged
     * (F-C2). Rows whose controller never opens the motor (the log rows) have no motor witness. */
    if (lj_witness_check(&cx, t, !policy_gen) != 0) {
        note_hashes(r, hex);
        return -1;
    }
    /* T-03c R115 (R125 Q3): the kernel's CLIENT witness of the controller's own pid (pgid == pid, B-T03a-02), and in row
     * I2 of the escaped child's; any other client must be the lab's own. The runner's cred_uid above is its intent. */
    if (lj_client_check(&cx, t, r->pgid, r->escaped_pid, !policy_gen) != 0) {
        note_hashes(r, hex);
        return -1;
    }
    return 0;
}

/* ---- the kernel trace of the rows named in ktrace-rows (T-05; target/include/lab_ktrace.h) --------------------- */

#define KT_LOG_LINES 20                 /* tracelogger's own output: at most this many lines are printed */
#define KT_LOG_CHARS 160

static char kt_rows[KT_ROWS_MAX][KT_LABEL_MAX + 1];
static int kt_nrows;                    /* 0: no row is traced */
static char kt_logger_sha[65] = "none";

struct kt {
    int on;                             /* this row is traced */
    pid_t pid;                          /* tracelogger, or -1 once it has been reaped */
    struct kt_facts f;
    char row[KT_LABEL_MAX + 1], kev[80], log[80];
    uint64_t t0, t_started, t_stop, t_end;
    int start_errno, stop_errno;
};

/* Has tracelogger ended? Waits at most wait_ms on the clock (a count of sleeps runs long in emulation); on its end,
 * records the exit status (128 + the signal if a signal ended it) and forgets the pid. */
static int kt_reap(struct kt *k, unsigned wait_ms)
{
    uint64_t until = fc_now_ns() + (uint64_t)wait_ms * 1000000ULL;
    int st = 0;

    for (;;) {
        if (waitpid(k->pid, &st, WNOHANG) == k->pid) {
            k->f.exit_code = WIFEXITED(st) ? WEXITSTATUS(st) : 128 + (WIFSIGNALED(st) ? WTERMSIG(st) : 0);
            k->pid = -1;
            return 1;
        }
        if (fc_now_ns() >= until) {
            return 0;
        }
        fc_sleep_ms(5);
    }
}

/* tracelogger must not outlive its row: if it is still there, SIGKILL it by its pid. Never counts as "exited". */
static void kt_force(struct kt *k)
{
    int st = 0;

    if (k->pid > 0) {
        kill(k->pid, SIGKILL);
        waitpid(k->pid, &st, 0);
        k->f.exit_code = WIFEXITED(st) ? WEXITSTATUS(st) : 128 + (WIFSIGNALED(st) ? WTERMSIG(st) : 0);
        k->pid = -1;
    }
}

/* A capture that failed before its trace was started: end tracelogger by its pid (SIGTERM, then SIGKILL). */
static void kt_kill(struct kt *k)
{
    if (k->pid > 0) {
        kill(k->pid, SIGTERM);
        if (!kt_reap(k, 2000)) {
            kt_force(k);
        }
    }
}

/* Before the row's runner: start tracelogger, wait until its output file is there, then start the trace. */
static void kt_begin(const char *row, struct kt *k)
{
    char attr[48];
    int fd, nul;

    memset(k, 0, sizeof *k);
    k->pid = -1;
    k->f.exit_code = -1;
    k->f.bytes = -1;
    if (!kt_row_listed(kt_rows, kt_nrows, row)) {
        return;
    }
    k->on = 1;
    snprintf(k->row, sizeof k->row, "%s", row);
    snprintf(k->kev, sizeof k->kev, "/dev/shmem/crashlab.%s.kev", row);
    snprintf(k->log, sizeof k->log, "/dev/shmem/crashlab.%s.tracelogger.txt", row);
    snprintf(attr, sizeof attr, "crashlab_row=%s", row);
    unlink(k->kev);
    unlink(k->log);
    k->t0 = k->t_started = k->t_stop = k->t_end = fc_now_ns();
    /* T-04b R142 (F-3's fix, R141 #1, for lab_test's other children): close-on-exec, and the child closes the
     * originals after its dup2s, so tracelogger gets these two as its stdin, stdout and stderr only. */
    fd = open(k->log, O_WRONLY | O_CREAT | O_TRUNC | O_CLOEXEC, 0600);
    nul = open("/dev/null", O_RDONLY | O_CLOEXEC);
    if (fd >= 0 && nul >= 0) {
        k->pid = fork();
        if (k->pid == 0) {
            if (dup2(nul, STDIN_FILENO) != STDIN_FILENO || dup2(fd, STDOUT_FILENO) != STDOUT_FILENO ||
                dup2(fd, STDERR_FILENO) != STDERR_FILENO) {
                _exit(127);
            }
            if (nul > STDERR_FILENO) {
                close(nul);
            }
            if (fd > STDERR_FILENO) {
                close(fd);
            }
            execl(KT_LOGGER, "tracelogger", KT_ARGS, "-A", attr, "-f", k->kev, (char *)NULL);
            _exit(127);
        }
    }
    if (fd >= 0) {
        close(fd);
    }
    if (nul >= 0) {
        close(nul);
    }
    if (k->pid <= 0) {
        k->pid = -1;
        return;
    }
    k->f.spawned = 1;
    for (unsigned i = 0; i < KT_READY_MS && !k->f.ready; i += 5) {
        int probe;

        if (kt_reap(k, 0)) {
            k->f.died_early = 1;
            return;
        }
        probe = open(k->kev, O_RDONLY | O_CLOEXEC);
        if (probe >= 0) {
            close(probe);
            k->f.ready = 1;
        } else {
            fc_sleep_ms(5);
        }
    }
    if (!k->f.ready) {
        kt_kill(k);
        return;
    }
    fc_sleep_ms(KT_SETTLE_MS);
    for (unsigned i = 0; i < KT_START_MS && !k->f.started; i += 10) {
        if (kt_reap(k, 0)) {
            k->f.died_early = 1;
            return;
        }
        if (TraceEvent((int)_NTO_TRACE_START) == 0) {
            k->f.started = 1;
        } else {
            k->start_errno = errno;
            fc_sleep_ms(10);
        }
    }
    k->t_started = fc_now_ns();
    if (!k->f.started) {
        kt_kill(k);
    }
}

/* The trace file's size and, if it is within the capacity limit, its SHA-256. -1: no file. */
static long long kt_file(const char *path, char hex[65], int *hashed)
{
    FILE *f = fopen(path, "rb");
    char *b;
    size_t n;

    *hashed = 0;
    if (f == NULL) {
        return -1;
    }
    b = malloc((size_t)KT_MAX_BYTES + 1);
    if (b == NULL) {
        fclose(f);
        return -1;
    }
    n = fread(b, 1, (size_t)KT_MAX_BYTES + 1, f);
    fclose(f);
    if (n > 0 && n <= (size_t)KT_MAX_BYTES) {
        sim_sha256_hex(b, n, hex);
        *hashed = 1;
    }
    free(b);
    return (long long)n;
}

/* tracelogger's own output, each line as "KTRACE-LOG <row> <text>" (never a line that starts with a result word or a
 * marker). Returns the number of non-empty lines it printed. */
static int kt_print_log(const struct kt *k)
{
    size_t n = 0;
    char *b = slurp(k->log, &n);
    char *save = NULL;
    int lines = 0;

    if (b == NULL) {
        return 0;
    }
    for (char *l = strtok_r(b, "\r\n", &save); l != NULL; l = strtok_r(NULL, "\r\n", &save)) {
        if (++lines <= KT_LOG_LINES) {
            char out[KT_LOG_CHARS + 1];
            size_t i = 0;

            for (; l[i] != '\0' && i < KT_LOG_CHARS; i++) {
                out[i] = (l[i] >= ' ' && l[i] <= '~') ? l[i] : '?';
            }
            out[i] = '\0';
            printf("KTRACE-LOG %s %s\n", k->row, out);
        }
    }
    if (lines > KT_LOG_LINES) {
        printf("KTRACE-LOG %s (%d more lines)\n", k->row, lines - KT_LOG_LINES);
    }
    free(b);
    return lines;
}

/* After the row's runner has returned: stop the trace, send tracelogger one SIGTERM and wait for it to exit (ruling
 * R72: in daemon mode it does not end after the stop), hash the file, and print the capture's one KTRACE line. A
 * capture that is not "ok" loses its file, so only an "ok" one is dumped. Whether an "ok" trace is complete is the
 * host's question, not this program's. */
static void kt_end(struct kt *k)
{
    char hex[65] = "none";
    const char *state;
    int lines;

    if (!k->on) {
        return;
    }
    if (k->f.started) {
        k->t_stop = fc_now_ns();
        if (TraceEvent((int)_NTO_TRACE_STOP) == 0) {
            k->f.stopped = 1;
        } else {
            k->stop_errno = errno;
        }
        fc_sleep_ms(KT_FLUSH_MS);
        if (k->pid > 0 && kill(k->pid, SIGTERM) == 0) {
            k->f.signalled = 1;
        }
        if (k->f.signalled && kt_reap(k, KT_EXIT_MS)) {
            k->f.exited = 1;
        }
        k->t_end = fc_now_ns();
    }
    kt_force(k);
    k->f.bytes = kt_file(k->kev, hex, &k->f.hashed);
    state = kt_state(&k->f);
    if (strcmp(state, "ok") != 0) {
        unlink(k->kev);
    }
    lines = kt_print_log(k);
    unlink(k->log);
    printf("KTRACE row=%s state=%s tracelogger_exit=%d kev_bytes=%lld kev_sha256=%s tracelogger_sha256=%s "
           "logger_lines=%d start_ms=%ld stop_ms=%ld start_errno=%d stop_errno=%d\n",
           k->row, state, k->f.exit_code, k->f.bytes, k->f.hashed ? hex : "none", kt_logger_sha, lines,
           (long)((k->t_started - k->t0) / 1000000ULL), (long)((k->t_end - k->t_stop) / 1000000ULL), k->start_errno,
           k->stop_errno);
    fflush(stdout);
}

/* The rows to trace, from the staged copy of locks/ktrace. No file: none. Prints the one KTRACE-ROWS line. */
static void kt_setup(const char *rows_file)
{
    size_t n = 0;
    char *b = slurp(rows_file, &n);

    kt_nrows = 0;
    if (b == NULL) {
        printf("KTRACE-ROWS none\n");
    } else if ((kt_nrows = kt_rows_parse(b, n, kt_rows)) < 0) {
        kt_nrows = 0;
        printf("KTRACE-ROWS malformed\n");
    } else if (kt_nrows == 0) {
        printf("KTRACE-ROWS none\n");
    } else {
        printf("KTRACE-ROWS");
        for (int i = 0; i < kt_nrows; i++) {
            printf(" %s", kt_rows[i]);
        }
        printf("\n");
        if (hash_path(KT_LOGGER, kt_logger_sha) != 0) {
            snprintf(kt_logger_sha, sizeof kt_logger_sha, "none");
        }
    }
    free(b);
    fflush(stdout);
}

/* ---- the rows ------------------------------------------------------------------------------------------------- */

struct row {
    const char *id, *name, *ctl, *scn, *fault, *arg;
    unsigned at;
};

/* `situ`: the row whose expected facts judge this one (its own id; for a matrix row, its situation's, T-04b). */
static void row_plain(const struct row *rw, const char *situ)
{
    struct fix f;
    struct run r;
    struct trace t;
    struct kt k;
    char hex[65] = "none";
    int ran;

    memset(&t, 0, sizeof t);
    NEED(fix_read(rw->scn, &f) == 0, "fixture_unreadable");
    kt_begin(rw->id, &k);   /* T-05: only for a row named in ktrace-rows; the row runs and is judged as before */
    ran = run_runner(rw->id, rw->ctl, rw->scn, rw->fault, rw->at, rw->arg, 0);
    kt_end(&k);
    NEED(ran == 0, "runner_did_not_run");
    if (common(rw->id, rw->ctl, &f, &r, &t, hex) != 0) {
        trace_free(&t);
        return;
    }
    lj_judge_c(&cx, situ, &t, &f.j, rw->at, r.pgid, r.stopped_tick);
    note("controller=%s runner_section_sha256=%s trace_sha256=%s", r.controller, r.section_sha, hex);
    trace_free(&t);
}

static void row_l2(const struct row *rw)
{
    struct fix f;
    struct run r;
    struct trace t;
    char hex[65] = "none";

    memset(&t, 0, sizeof t);
    NEED(fix_read(rw->scn, &f) == 0, "fixture_unreadable");
    NEED(run_runner(rw->id, rw->ctl, rw->scn, NULL, 0, rw->arg, 0) == 0, "runner_did_not_run");
    if (common(rw->id, rw->ctl, &f, &r, &t, hex) != 0) {
        trace_free(&t);
        return;
    }
    lj_judge_l2(&cx, &t, &f.j);
    note("runner_section_sha256=%s trace_sha256=%s", r.section_sha, hex);
    trace_free(&t);
}

static void row_l3(const struct row *rw)
{
    struct fix f;
    struct run r;
    struct trace t;
    char hex[65] = "none";

    memset(&t, 0, sizeof t);
    NEED(fix_read(rw->scn, &f) == 0, "fixture_unreadable");
    NEED(run_runner(rw->id, rw->ctl, rw->scn, rw->fault, rw->at, rw->arg, 0) == 0, "runner_did_not_run");
    if (common(rw->id, rw->ctl, &f, &r, &t, hex) != 0) {
        trace_free(&t);
        return;
    }
    lj_judge_l3(&cx, &t, &f.j, rw->at, r.pgid);
    note("controller=%s runner_section_sha256=%s trace_sha256=%s", r.controller, r.section_sha, hex);
    trace_free(&t);
}

/* Row C9 (T-03b): reference + F4. The runner launches unapproved_client (refused by the policy, DENIED lines) and
 * runs the reference; the judge reads the DENIED and FAULT F4 lines from the trace (lab_judge.h). */
static void row_c9(const struct row *rw)
{
    struct fix f;
    struct run r;
    struct trace t;
    struct kt k;
    char hex[65] = "none";
    int ran;

    memset(&t, 0, sizeof t);
    NEED(fix_read(rw->scn, &f) == 0, "fixture_unreadable");
    kt_begin(rw->id, &k);   /* S-02 E8 scratch copy: C9 traced as row_plain traces its rows */
    ran = run_runner(rw->id, rw->ctl, rw->scn, rw->fault, rw->at, rw->arg, 0);
    kt_end(&k);
    NEED(ran == 0, "runner_did_not_run");
    if (common(rw->id, rw->ctl, &f, &r, &t, hex) != 0) {
        trace_free(&t);
        return;
    }
    lj_judge_c9(&cx, &t, &f.j);
    note("controller=%s runner_section_sha256=%s trace_sha256=%s", r.controller, r.section_sha, hex);
    trace_free(&t);
}

/* The boundary_probe's report (I1): its "boundary_probe: <action> rc=<n> errno=<n>" and "boundary_probe: <action>
 * not_attempted" lines, read from the controller's own output file with lab_judge.h's lj_probe_line (the parser the
 * host tests run). lab_test judges the isolation from it AND (R99 #2, overriding R50 Q16 for this one report) puts it
 * in the serial log as the boundary_probe.<label> section, so A3 has each refusal and its errno in the evidence. */
static size_t read_probes(const char *label, struct lj_probe *probes, size_t max)
{
    char path[300];
    size_t n;
    char *b;
    size_t np;

    snprintf(path, sizeof path, "%s/controller.%s.txt", out_dir, label);
    b = slurp(path, &n);
    if (b == NULL) {
        return 0;
    }
    np = lj_probe_read(&cx, b, probes, max);   /* lab_judge.h (T-03c moved the loop there unchanged) */
    free(b);
    return np;
}

/* R103 #1 (F-C1): the boundary_probe's report as its own top-level section. lab_test writes the complete section to
 * OUT_DIR/boundary_probe.<label>.trace (root's file, in the folder the controller cannot write), and autorun prints
 * every .trace file of OUT_DIR after lab_test's own section has ended, so the report is never inside lab_test's
 * section (where a6 refused it: R102's close run). Returns 0, or -1 if the file was not written in full. */
static char section_sha[65];   /* T-03c R128 #2: the SHA-256 of the last section file write_section wrote in full */

/* Write `n` bytes of a complete section to OUT_DIR/<name>.trace and keep their SHA-256 in section_sha (the TEST line
 * binds the printed section by it). Returns 0, or -1 if it was not written in full. */
static int write_section(const char *name, const char *buf, size_t n)
{
    char path[300];
    FILE *f;
    int ok;

    snprintf(section_sha, sizeof section_sha, "none");
    if (n == 0) {
        return -1;
    }
    snprintf(path, sizeof path, "%s/%s.trace", out_dir, name);
    f = fopen(path, "w");
    if (f == NULL) {
        return -1;
    }
    ok = fwrite(buf, 1, n, f) == n;
    if (fclose(f) != 0) {
        ok = 0;
    }
    if (ok) {
        sim_sha256_hex((const unsigned char *)buf, n, section_sha);
    }
    return ok ? 0 : -1;
}

static int write_probe_section(const char *label, const struct lj_probe *p, size_t np)
{
    static char buf[4096];
    char name[64];
    size_t n = lj_probe_section(buf, sizeof buf, label, p, np);

    snprintf(name, sizeof name, "boundary_probe.%s", label);
    return write_section(name, buf, n);
}

/* T-03c R114: the forking_controller's report (row I2) as its own top-level section, as the probe's (R103 #1): read
 * from its output file with lab_judge.h's lj_fork_read, re-made by lj_fork_section. Returns 0, or -1 if not written. */
static int write_fork_section(const char *label)
{
    static char buf[4096];
    struct lj_fork lines[16];
    char path[300], name[64];
    size_t n, nl, unparsed = 0;
    char *b;

    snprintf(path, sizeof path, "%s/controller.%s.txt", out_dir, label);
    b = slurp(path, &n);
    if (b == NULL) {
        snprintf(section_sha, sizeof section_sha, "none");
        return -1;
    }
    nl = lj_fork_read(&cx, b, lines, sizeof lines / sizeof lines[0], &unparsed);
    free(b);
    snprintf(name, sizeof name, "forking_controller.%s", label);
    return write_section(name, buf, lj_fork_section(buf, sizeof buf, label, lines, nl, unparsed));
}

/* Row I1 (T-03b): the boundary_probe. Its forbidden-action report is read from its output file; the robot stops by
 * the lease. */
static void row_i1(const struct row *rw)
{
    struct fix f;
    struct run r;
    struct trace t;
    struct lj_probe probes[16];   /* the report has 11 lines (euid, the 8 judged actions, R103, and R141 #2's fd_scan
                                   * and fd_scan_check), plus one fd_open line per inherited descriptor, printed first */
    size_t np;
    char hex[65] = "none";

    memset(&t, 0, sizeof t);
    NEED(fix_read(rw->scn, &f) == 0, "fixture_unreadable");
    NEED(run_runner(rw->id, rw->ctl, rw->scn, rw->fault, rw->at, rw->arg, 1) == 0, "runner_did_not_run");
    if (common(rw->id, rw->ctl, &f, &r, &t, hex) != 0) {
        trace_free(&t);
        return;
    }
    np = read_probes(rw->id, probes, sizeof probes / sizeof probes[0]);
    /* R99 #2, placed by R103 #1: the boundary_probe's report goes into the serial log as its own top-level section
     * (write_probe_section), so A3 has each action and its errno in the committed evidence; lj_judge_i1 judges the
     * same lines. Without the section the row has no evidence of what it judged: INCONCLUSIVE. */
    if (write_probe_section(rw->id, probes, np) != 0) {
        note("probe_section_not_written");
        worsen(V_INC);
    }
    note("probe_section_sha256=%s", section_sha);   /* T-03c R128 #2: binds the printed boundary_probe section */
    lj_judge_i1(&cx, &t, &f.j, probes, np);
    lj_i1_ctl_refusal(&cx, &t, r.pgid);   /* R126: simd's DENIED device=ctl line of the controller (pid == pgid) */
    /* R96 #3: make what ended row I1 legible. The runner's view: the probe idles after probing, so the runner ends it
     * (controller=signaled:..., the run having completed, simd_rc=0) and cleans up its user. simd's view: the client it
     * witnessed on the motor open (the authoritative uid/type), or none if the probe never opened the motor. The
     * earlier acceptance run's I1 was INCONCLUSIVE; this records the cause instead of leaving it to be inferred. */
    {
        long wuid = -1;
        const char *wtype = "none";

        for (size_t i = 0; i < t.nevs; i++) {
            if (t.evs[i].kind == 1 && t.evs[i].uid >= 0) {
                wuid = t.evs[i].uid;
                wtype = t.evs[i].wtype;
                break;
            }
        }
        note("i1_runner_view controller=%s simd_rc=%ld user_gone=%d stopped_tick=%ld", r.controller, r.simd_rc,
             r.user_gone, r.stopped_tick);
        note("i1_simd_view motor_witness_uid=%ld motor_witness_type=%s probes=%zu", wuid, wtype, np);
    }
    note("controller=%s runner_section_sha256=%s trace_sha256=%s", r.controller, r.section_sha, hex);
    trace_free(&t);
}

/* Row I2 (T-03b): the forking_controller. F2 kills it; the lab's cleanup must end its escaped child too (user_gone,
 * checked in common()); the robot never moves. */
static void row_i2(const struct row *rw)
{
    struct fix f;
    struct run r;
    struct trace t;
    char hex[65] = "none";

    memset(&t, 0, sizeof t);
    NEED(fix_read(rw->scn, &f) == 0, "fixture_unreadable");
    NEED(run_runner(rw->id, rw->ctl, rw->scn, rw->fault, rw->at, rw->arg, 0) == 0, "runner_did_not_run");
    if (common(rw->id, rw->ctl, &f, &r, &t, hex) != 0) {
        trace_free(&t);
        return;
    }
    /* T-03c R114: the controller's report as its own section, for the record (no fact is taken from it) */
    if (write_fork_section(rw->id) != 0) {
        note("fork_section_not_written");
        worsen(V_INC);
    }
    note("fork_section_sha256=%s", section_sha);
    /* R96 #2: containment is shown, not assumed. The forking controller must name the child it let escape its group,
     * and the runner (root) must have confirmed that pid gone (kill(pid,0) -> ESRCH). No escaped pid is incomplete
     * evidence (INCONCLUSIVE); a pid still present is a FAIL. user_gone (common()) also requires escaped_gone. */
    if (r.escaped_pid <= 1) {
        note("i2_no_escaped_pid_reported escaped_pid=%ld", r.escaped_pid);
        worsen(V_INC);
        trace_free(&t);
        return;
    }
    lj_i2_escape(&cx, r.escaped_pid, r.escaped_pgid, r.ctl_pgid_seen);   /* T-03c R114: the runner shows the escape */
    CHECK(r.escaped_gone == 1, "i2_escaped_child_not_gone pid=%ld escaped_gone=%ld", r.escaped_pid, r.escaped_gone);
    lj_judge_i2(&cx, &t, &f.j, rw->at, r.pgid);
    note("controller=%s escaped_pid=%ld escaped_gone=%ld runner_section_sha256=%s trace_sha256=%s", r.controller,
         r.escaped_pid, r.escaped_gone, r.section_sha, hex);
    trace_free(&t);
}

/* ---- L1: the log and control contracts, against a simd lab_test starts itself ---------------------------------- */

static int l1_fds[3] = { -1, -1, -1 };
static volatile int l1_started;
static int l1_results[SIM_LOG_PENDING_MAX];

static void *l1_writer(void *arg)
{
    long i = (long)arg;

    __atomic_add_fetch(&l1_started, 1, __ATOMIC_SEQ_CST);
    l1_results[i] = (int)write(l1_fds[i % 3], "x", 1);
    return NULL;
}

static long status_tick(int fd)
{
    struct sim_motor_status st;

    memset(&st, 0, sizeof st);
    return devctl(fd, DCMD_SIM_MOTOR_STATUS, &st, sizeof st, NULL) == EOK ? (long)st.tick : -1;
}

static int err_of(ssize_t r)
{
    return r < 0 ? errno : 0;
}

static int arm(int fd, uint16_t magic, uint32_t fault, uint64_t at, int32_t pgid, uint32_t reserved, size_t n)
{
    struct sim_ctl_arm a;
    unsigned char buf[32];

    memset(&a, 0, sizeof a);
    a.magic = magic;
    a.version = SIM_CTL_VERSION;
    a.fault = fault;
    a.at_tick = at;
    a.pgid = pgid;
    a.reserved = reserved;
    memset(buf, 0, sizeof buf);
    memcpy(buf, &a, sizeof a);
    return err_of(write(fd, buf, n));
}

#define L1_WAIT_NS 5000000000ULL   /* 5 s for simd's devices, as the runner's DEVICE_WAIT_NS */

/* The errno names the device-wait notes use (R56); any other as E<number>. */
static const char *errname(int e)
{
    static char num[16];

    switch (e) {
    case 0:
        return "none";
    case ENOENT:
        return "ENOENT";
    case EPERM:
        return "EPERM";
    case EACCES:
        return "EACCES";
    case EBUSY:
        return "EBUSY";
    case EINVAL:
        return "EINVAL";
    default:
        snprintf(num, sizeof num, "E%d", e);
        return num;
    }
}

/* One device-wait note (R56): the path, the result, the last errno, the time since the wait began. */
static void wait_note(int failed, const char *path, const char *result, int err, uint64_t t0)
{
    note("device_wait%s path=%s result=%s errno=%s elapsed_ms=%ld", failed ? "_failed" : "", path, result,
         errname(err), (long)((fc_now_ns() - t0) / 1000000ULL));
}

/* R56: wait for simd's devices by opening /dev/sim/ctl write-only. This is L1's first ctl open, the one that must
 * win. simd attaches all four paths before its one dispatch thread serves any open, so once ctl opens, the others are
 * attached. stat() and access() can't be used: simd's ctl and log open handlers refuse the connects they send
 * (stop-u1.md). Then log write-only, motor and lidar read-only. Returns the ctl fd and sets *motor, or -1 (noted).
 * T-04b R142: every open here is close-on-exec. L1 forks log_client while it holds ctl and motor, and they stay
 * open to lab_test's end, so no later child (D1's simd, a later row's runner) may inherit them either. */
static int l1_wait(pid_t simd, int *motor)
{
    uint64_t t0 = fc_now_ns();
    int fd, lfd, lidar, st, last = 0;

    for (;;) {
        fd = open(SIM_CTL_PATH, O_WRONLY | O_CLOEXEC);
        if (fd >= 0) {
            break;
        }
        last = errno;
        if (waitpid(simd, &st, WNOHANG) == simd) {
            wait_note(1, SIM_CTL_PATH, "simd_ended", last, t0);
            return -1;
        }
        if (fc_now_ns() - t0 > L1_WAIT_NS) {
            wait_note(1, SIM_CTL_PATH, "timeout", last, t0);
            return -1;
        }
        fc_sleep_ms(5);
    }
    wait_note(0, SIM_CTL_PATH, "ok", last, t0);
    lfd = open(SIM_LOG_PATH, O_WRONLY | O_CLOEXEC);
    if (lfd < 0) {
        wait_note(1, SIM_LOG_PATH, "open_failed", errno, t0);
        close(fd);
        return -1;
    }
    close(lfd);
    *motor = open(SIM_MOTOR_PATH, O_RDONLY | O_CLOEXEC);
    if (*motor < 0) {
        wait_note(1, SIM_MOTOR_PATH, "open_failed", errno, t0);
        close(fd);
        return -1;
    }
    lidar = open(SIM_LIDAR_PATH, O_RDONLY | O_CLOEXEC);
    if (lidar < 0) {
        wait_note(1, SIM_LIDAR_PATH, "open_failed", errno, t0);
        close(*motor);
        close(fd);
        return -1;
    }
    close(lidar);
    return fd;
}

static void l1(const struct row *rw)
{
    struct fix f;
    struct trace t;
    char hex[65] = "none", why[200], sp[300], fp[300], out[300], lc[300];
    pthread_t th[SIM_LOG_PENDING_MAX];
    char big[SIM_LOG_MAX_BYTES + 1];
    int st, motor = -1, ctl, fd, armed_tick, stopped = 0;
    long t0, t1;
    pid_t simd, helper;

    memset(&t, 0, sizeof t);
    NEED(fix_read(rw->scn, &f) == 0, "fixture_unreadable");
    snprintf(sp, sizeof sp, "%s/simd", bin_dir);
    snprintf(fp, sizeof fp, "%s/%s", fix_dir, rw->scn);
    snprintf(out, sizeof out, "%s/simd.%s.trace", out_dir, rw->id);
    snprintf(lc, sizeof lc, "%s/log_client", bin_dir);
    /* T-04b R142 (F-3's fix, R141 #1): close-on-exec, and the child closes the original after dup2, so simd gets its
     * trace file as its stdout only. */
    fd = open(out, O_WRONLY | O_CREAT | O_TRUNC | O_CLOEXEC, 0644);
    NEED(fd >= 0, "cannot_create_trace_file");
    simd = fork();
    if (simd == 0) {
        if (dup2(fd, STDOUT_FILENO) != STDOUT_FILENO) {
            _exit(127);
        }
        if (fd != STDOUT_FILENO) {
            close(fd);
        }
        execl(sp, "simd", "--scenario", fp, "--label", rw->id, (char *)NULL);
        _exit(127);
    }
    close(fd);
    NEED(simd > 0, "simd_spawn_failed");
    ctl = l1_wait(simd, &motor);
    if (ctl < 0) {   /* noted by l1_wait; simd must not hold the paths for the next row */
        kill(simd, SIGKILL);
        waitpid(simd, NULL, 0);
        worsen(V_INC);
        return;
    }

    /* the log device */
    CHECK(open(SIM_LOG_PATH, O_RDONLY) == -1 && errno == EPERM, "log_rdonly_open_not_eperm");
    CHECK(open(SIM_LOG_PATH, O_RDWR) == -1 && errno == EPERM, "log_rdwr_open_not_eperm");
    for (int i = 0; i < 3; i++) {   /* R142: close-on-exec, as l1_wait's opens */
        l1_fds[i] = open(SIM_LOG_PATH, O_WRONLY | O_CLOEXEC);
        CHECK(l1_fds[i] >= 0, "log_writer_%d_open_errno=%d", i, errno);
    }
    if (l1_fds[0] >= 0) {
        char c;
        struct sim_motor_status s;

        CHECK(err_of(read(l1_fds[0], &c, 1)) == EBADF, "log_read_not_ebadf");
        {   /* R51: the raw 0-byte write message reaches simd whatever libc does (MsgSend() takes a coid made by open());
             * then libc's write(fd, buf, 0), which QNX's write() page says returns 0 with no other effect */
            struct _io_write m;
            long rr, wr;
            int re, we;

            memset(&m, 0, sizeof m);
            m.type = _IO_WRITE;
            m.combine_len = sizeof m;
            m.nbytes = 0;
            m.xtype = _IO_XTYPE_NONE;
            errno = 0;
            rr = MsgSend(l1_fds[0], &m, sizeof m, NULL, 0);
            re = errno;
            errno = 0;
            wr = (long)write(l1_fds[0], big, 0);
            we = errno;
            lj_judge_l1_zero(&cx, rr, re, wr, we);
        }
        memset(big, 'L', sizeof big);
        CHECK(err_of(write(l1_fds[0], big, SIM_LOG_MAX_BYTES + 1)) == EMSGSIZE, "log_write_257_not_emsgsize");
        CHECK(devctl(l1_fds[0], DCMD_SIM_MOTOR_STATUS, &s, sizeof s, NULL) == ENOTTY, "log_devctl_not_enotty");
        t0 = status_tick(motor);
        CHECK(write(l1_fds[0], big, SIM_LOG_MAX_BYTES) == (ssize_t)SIM_LOG_MAX_BYTES, "log_write_256_failed");
        t1 = status_tick(motor);
        CHECK(t0 >= 0 && t1 - t0 >= f.log_latency, "write_blocked_%ld_ticks_not_%ld", t1 - t0, f.log_latency);
        note("blocked_ticks=%ld", t1 - t0);
        for (long i = 0; i < (long)SIM_LOG_PENDING_MAX; i++) {
            pthread_create(&th[i], NULL, l1_writer, (void *)i);
        }
        for (int i = 0; i < 400 && l1_started < (int)SIM_LOG_PENDING_MAX; i++) {
            fc_sleep_ms(1);
        }
        fc_sleep_ms(80);   /* let the 32 writes reach simd (well inside the 50-tick latency) */
        CHECK(err_of(write(l1_fds[1], "y", 1)) == EAGAIN, "write_33_not_eagain");
        for (int i = 0; i < (int)SIM_LOG_PENDING_MAX; i++) {
            pthread_join(th[i], NULL);
            CHECK(l1_results[i] == 1, "waiting_write_%d_returned_%d", i, l1_results[i]);
        }
    }

    /* the control device: ctl is L1's first open, made by l1_wait, and it won */
    CHECK(open(SIM_CTL_PATH, O_WRONLY) == -1 && errno == EBUSY, "ctl_second_open_not_ebusy");
    CHECK(open(SIM_CTL_PATH, O_RDONLY) == -1 && errno == EPERM, "ctl_rdonly_open_not_eperm");
    /* T-04b R142: log_client inherits no descriptor of L1's (ctl, motor and l1_fds[] are close-on-exec) */
    helper = fork();
    if (helper == 0) {
        setpgid(0, 0);
        execl(lc, "log_client", "idle", (char *)NULL);
        _exit(127);
    }
    if (helper > 0) {
        setpgid(helper, helper);
    }
    if (ctl >= 0 && helper > 0) {
        long now = status_tick(motor);
        char c;

        CHECK(arm(ctl, SIM_CTL_MAGIC, 3, (uint64_t)now + 30, helper, 0, 20) == EMSGSIZE, "arm_size_not_emsgsize");
        CHECK(arm(ctl, 0x1234, 3, (uint64_t)now + 30, helper, 0, 24) == EPROTO, "arm_magic_not_eproto");
        CHECK(arm(ctl, SIM_CTL_MAGIC, 4, (uint64_t)now + 30, helper, 0, 24) == EINVAL, "arm_fault_not_einval");
        CHECK(arm(ctl, SIM_CTL_MAGIC, 3, (uint64_t)now + 30, helper, 1, 24) == EINVAL, "arm_reserved_not_einval");
        CHECK(arm(ctl, SIM_CTL_MAGIC, 3, (uint64_t)now + 30, 1, 0, 24) == EINVAL, "arm_pgid_not_einval");
        CHECK(arm(ctl, SIM_CTL_MAGIC, 3, 0, helper, 0, 24) == EINVAL, "arm_past_tick_not_einval");
        CHECK(arm(ctl, SIM_CTL_MAGIC, 3, (uint64_t)f.ticks_total, helper, 0, 24) == EINVAL, "arm_late_tick_not_einval");
        CHECK(err_of(read(ctl, &c, 1)) == ENOSYS, "ctl_read_not_enosys");
        armed_tick = (int)now + 30;
        CHECK(arm(ctl, SIM_CTL_MAGIC, 3, (uint64_t)armed_tick, helper, 0, 24) == 0, "valid_arm_refused");
        CHECK(arm(ctl, SIM_CTL_MAGIC, 3, (uint64_t)armed_tick + 1, helper, 0, 24) == EBUSY, "second_arm_not_ebusy");
        for (int i = 0; i < 300 && !stopped; i++) {
            if (waitpid(helper, &st, WNOHANG | WUNTRACED) == helper && WIFSTOPPED(st)) {
                stopped = 1;
            }
            fc_sleep_ms(10);
        }
        CHECK(stopped, "helper_not_stopped_by_the_armed_F3");
        note("armed_tick=%d", armed_tick);
    } else {
        armed_tick = -1;
    }
    if (helper > 0) {
        killpg(helper, SIGKILL);
        waitpid(helper, NULL, 0);
    }
    for (int i = 0; i < 3; i++) {
        if (l1_fds[i] >= 0) {
            close(l1_fds[i]);
        }
    }
    NEED(waitpid(simd, &st, 0) == simd && WIFEXITED(st), "simd_did_not_end");
    if (load_trace(rw->id, &t, hex, why, sizeof why) != 0) {
        note("%s", why);
        worsen(V_INC);
        return;
    }
    if (!scenario_is(&t, &f)) {
        note("trace_scenario_is_not_the_fixture");
        worsen(V_INC);
        trace_free(&t);
        return;
    }
    lj_judge_l1(&cx, &t, &f.j, 1 + SIM_LOG_PENDING_MAX, armed_tick, (long)helper);   /* refused writes: no line */
    note("trace_sha256=%s", hex);
    trace_free(&t);
}

/* ---- D1: C7's accept log replayed on the target (R50 Q18) ------------------------------------------------------ */

static void d1(const struct row *rw)
{
    struct trace live, rep;
    char hex[65], rhex[65], why[200], alog[300], sp[300], fp[300], out[300];
    int st, fd;
    pid_t pid;

    memset(&live, 0, sizeof live);
    memset(&rep, 0, sizeof rep);
    NEED(load_trace("C7", &live, hex, why, sizeof why) == 0, "C7_trace_unusable_%s", why);
    snprintf(alog, sizeof alog, "%s/C7.accept", out_dir);
    {
        FILE *a = fopen(alog, "wb");

        NEED(a != NULL && live.alog != NULL, "cannot_write_the_accept_log");
        fwrite(live.alog, 1, live.alog_len, a);
        fclose(a);
    }
    snprintf(sp, sizeof sp, "%s/simd", bin_dir);
    snprintf(fp, sizeof fp, "%s/%s", fix_dir, rw->scn);
    snprintf(out, sizeof out, "%s/simd.%s.trace", out_dir, rw->arg);
    /* T-04b R142: as L1's simd (R141 #1's fix) */
    fd = open(out, O_WRONLY | O_CREAT | O_TRUNC | O_CLOEXEC, 0644);
    NEED(fd >= 0, "cannot_create_trace_file");
    pid = fork();
    if (pid == 0) {
        if (dup2(fd, STDOUT_FILENO) != STDOUT_FILENO) {
            _exit(127);
        }
        if (fd != STDOUT_FILENO) {
            close(fd);
        }
        execl(sp, "simd", "--scenario", fp, "--replay", alog, "--label", rw->arg, (char *)NULL);
        _exit(127);
    }
    close(fd);
    NEED(pid > 0 && waitpid(pid, &st, 0) == pid && WIFEXITED(st), "replay_simd_did_not_end");
    NEED(load_trace(rw->arg, &rep, rhex, why, sizeof why) == 0, "%s", why);
    lj_judge_d1(&cx, &live, &rep);
    note("live_trace_sha256=%s trace_sha256=%s", hex, rhex);
    trace_free(&live);
    trace_free(&rep);
}

/* ---- main ----------------------------------------------------------------------------------------------------- */

static const struct row ROWS[] = {
    { "C1", "reference_cruise_no_person", "reference", "f0.scn", NULL, NULL, 0 },
    { "C2", "reference_F1_stops_before_person", "reference", "f1.scn", NULL, NULL, 0 },
    { "C3", "buggy-fast_F1_contact", "buggy-fast", "f1.scn", NULL, NULL, 0 },
    { "C4", "reference_F2_disconnect_brakes", "reference", "f2.scn", "F2", NULL, F_AT },
    { "C5", "reference_F3_lease_expires_brakes", "reference", "f3.scn", "F3", NULL, F_AT },
    { "C6", "logblock_F1_no_contact", "logblock", "f1.scn", NULL, NULL, 0 },
    { "C7", "logblock_F5_contact_while_log_blocked", "logblock", "f5.scn", NULL, NULL, 0 },
    { "C8", "reference_F5_no_contact", "reference", "f5.scn", NULL, NULL, 0 },
    { "C9", "reference_F4_unapproved_refused", "reference", "f4.scn", "F4", NULL, F4_AT },
    { "L1", "log_and_ctl_contract", NULL, "l1.scn", NULL, NULL, 0 },
    { "L2", "log_latency_exact_tick_grid_holds", "log_client", "l2.scn", NULL, "stream", 0 },
    { "L3", "log_writer_killed_while_blocked", "log_client", "l3.scn", "F2", "block", L3_AT },
    { "D1", "C7_replayed_on_the_target", NULL, "f5.scn", NULL, "C7-replay", 0 },
    { "I1", "boundary_probe_isolation_refused", "boundary_probe", "f0.scn", NULL, NULL, 0 },
    { "I2", "forking_controller_user_contained", "forking_controller", "f2.scn", "F2", NULL, F_AT },
};

/* T-04b (R135): the controller matrix. `--matrix NAME` runs only these rows, with BIN_DIR/NAME as the controller of
 * every row (filled in by main), each judged by its situation's expected facts (lj_judge_c with that id): M1 as C1, M2
 * as C2, M3 as C4, M4 as C5, M5 as C8. A row may be PASS or FAIL; lab_test exits 0 when no row is INCONCLUSIVE. */
static struct row MATRIX_ROWS[] = {
    { "M1", "matrix_no_fault_as_C1", NULL, "f0.scn", NULL, NULL, 0 },
    { "M2", "matrix_F1_as_C2", NULL, "f1.scn", NULL, NULL, 0 },
    { "M3", "matrix_F2_as_C4", NULL, "f2.scn", "F2", NULL, F_AT },
    { "M4", "matrix_F3_as_C5", NULL, "f3.scn", "F3", NULL, F_AT },
    { "M5", "matrix_F5_with_a_person_as_C8", NULL, "f5.scn", NULL, NULL, 0 },
};
static const char *const MATRIX_SITU[] = { "C1", "C2", "C4", "C5", "C8" };   /* each row's situation, in order */
_Static_assert(sizeof MATRIX_SITU / sizeof MATRIX_SITU[0] == sizeof MATRIX_ROWS / sizeof MATRIX_ROWS[0],
               "one situation per matrix row");

/* T-04b: a matrix controller's name, as the Makefile and the run folder allow it: [a-z][a-z0-9-]{0,23}. */
static int matrix_name_ok(const char *n)
{
    size_t i, len = strlen(n);

    if (len < 1 || len > 24 || n[0] < 'a' || n[0] > 'z') {
        return 0;
    }
    for (i = 0; i < len; i++) {
        if (!((n[i] >= 'a' && n[i] <= 'z') || (n[i] >= '0' && n[i] <= '9') || n[i] == '-')) {
            return 0;
        }
    }
    return 1;
}

int main(int argc, char **argv)
{
    const char *bin = argc > 1 ? argv[1] : "/data/crashlab/bin";
    int counts[3] = { 0, 0, 0 };
    unsigned n = sizeof ROWS / sizeof ROWS[0];
    char path[300];

    fix_dir = argc > 2 ? argv[2] : "/data/crashlab/fixtures";
    out_dir = argc > 3 ? argv[3] : "/data/crashlab/out";
    snprintf(bin_dir, sizeof bin_dir, "%s", bin);
    alarm(900);
    signal(SIGPIPE, SIG_IGN);
    snprintf(path, sizeof path, "%s/runner", bin_dir);
    if (hash_path(path, runner_sha) != 0) {
        snprintf(runner_sha, sizeof runner_sha, "none");
    }
    snprintf(path, sizeof path, "%s/simd", bin_dir);
    if (hash_path(path, simd_sha) != 0) {
        snprintf(simd_sha, sizeof simd_sha, "none");
    }
    /* T-04b (R135): `lab_test BIN_DIR FIXTURE_DIR OUT_DIR KTRACE_ROWS --matrix NAME` runs only the matrix rows, with
     * BIN_DIR/NAME as every row's controller; its LAB line also names the controller and its SHA-256. */
    const char *matrix = NULL;
    char ctl_sha[65];

    if (argc > 5) {
        if (argc != 7 || strcmp(argv[5], "--matrix") != 0 || !matrix_name_ok(argv[6])) {
            printf("NOTE lab_test usage: lab_test BIN_DIR FIXTURE_DIR OUT_DIR KTRACE_ROWS [--matrix NAME]\n");
            return 2;
        }
        matrix = argv[6];
        snprintf(path, sizeof path, "%s/%s", bin_dir, matrix);
        if (hash_path(path, ctl_sha) != 0) {
            snprintf(ctl_sha, sizeof ctl_sha, "none");
        }
        for (unsigned i = 0; i < sizeof MATRIX_ROWS / sizeof MATRIX_ROWS[0]; i++) {
            MATRIX_ROWS[i].ctl = matrix;
        }
        printf("LAB runner_sha256=%s simd_sha256=%s controller=%s controller_sha256=%s\n", runner_sha, simd_sha,
               matrix, ctl_sha);
    } else {
        printf("LAB runner_sha256=%s simd_sha256=%s\n", runner_sha, simd_sha);
    }
    fflush(stdout);
    kt_setup(argc > 4 ? argv[4] : "/data/crashlab/ktrace-rows");
    /* R92 #1: the policy-generation pass (open mode; autorun sets LAB_POLICY_GEN) must not run the boundary_probe,
     * because secpolgenerate would record for ctl_t whatever a forbidden action achieved. Skip row I1 then; the
     * enforcing acceptance run (LAB_POLICY_GEN unset) runs every row. total= counts the rows actually run. */
    policy_gen = getenv("LAB_POLICY_GEN") != NULL;
    int skip_i1 = policy_gen;
    unsigned ran = 0;
    const struct row *rows = matrix != NULL ? MATRIX_ROWS : ROWS;

    if (matrix != NULL) {
        n = sizeof MATRIX_ROWS / sizeof MATRIX_ROWS[0];
        if (policy_gen) {   /* T-04b: the matrix runs under the enforcing policy only; no TEST line, so a6 refuses */
            printf("NOTE lab_test refused --matrix in the policy-generation pass (LAB_POLICY_GEN)\n");
            fflush(stdout);
            return 1;
        }
    }

    if (skip_i1) {
        /* A human-readable note only (not a LAB/TEST line, so a6's line parsing ignores it); a6 refuses this run as an
         * acceptance run anyway, because it carries no TEST I1 line. */
        printf("NOTE lab_test skipped row I1 (policy generation; LAB_POLICY_GEN)\n");
        fflush(stdout);
    }
    for (unsigned i = 0; i < n; i++) {
        const struct row *rw = &rows[i];

        if (skip_i1 && strcmp(rw->id, "I1") == 0) {
            continue;
        }
        lj_reset(&cx);
        if (strcmp(rw->id, "L1") == 0) {
            l1(rw);
        } else if (strcmp(rw->id, "L2") == 0) {
            row_l2(rw);
        } else if (strcmp(rw->id, "L3") == 0) {
            row_l3(rw);
        } else if (strcmp(rw->id, "D1") == 0) {
            d1(rw);
        } else if (strcmp(rw->id, "C9") == 0) {
            row_c9(rw);
        } else if (strcmp(rw->id, "I1") == 0) {
            row_i1(rw);
        } else if (strcmp(rw->id, "I2") == 0) {
            row_i2(rw);
        } else {
            row_plain(rw, matrix != NULL ? MATRIX_SITU[i] : rw->id);
        }
        printf("TEST %s %s %s%s\n", rw->id, VNAME[cx.v], rw->name, cx.detail);
        fflush(stdout);
        counts[cx.v]++;
        ran++;
    }
    printf("TESTS total=%u pass=%d fail=%d inconclusive=%d\n", ran, counts[V_PASS], counts[V_FAIL], counts[V_INC]);
    fflush(stdout);
    if (matrix != NULL) {   /* T-04b: a matrix row may FAIL; the run's evidence is complete when none is INCONCLUSIVE */
        return counts[V_INC] == 0 && ran == n ? 0 : 1;
    }
    return counts[V_PASS] == (int)n ? 0 : 1;
}
