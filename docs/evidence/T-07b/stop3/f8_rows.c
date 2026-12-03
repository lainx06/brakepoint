/*
 * f8_rows.c: throwaway, not product code (T-07b stop 3b; card scope 4; docs/evidence/T-07b/stop-3-design.md section (g)
 * with R346). The block's row driver, staged as /data/crashlab/bin/f8_rows in stop 3b's scratch images only
 * (docs/evidence/T-07b/build-t07b.sh) and run by the scratch autorun (docs/evidence/T-07b/stop3/f8_autorun.sh) as root,
 * after lab_test's M1-M5 in the normal image. It is T-07's docs/evidence/T-07/scratch/t07_rows.c in form. It never
 * judges anything: it starts HAM with the lab's own set-up program, runs each row through the lab's own runner, simd and
 * controller (on an F8 row the runner attaches HAM and arms F8 itself), stops HAM, and prints what they all wrote. Its
 * row lists hold rows that declare F8 only, so no HAM runs beside a non-F8 row (R346 Q-D1).
 *
 *   f8_rows ROWS_FILE
 *
 * ROWS_FILE: one row per line, each ending in a newline, "<label> <scenario> <traced> <fault>", the words separated by
 * single spaces: the label [A-Za-z0-9-]{1,24} (the runner's rule), the scenario [A-Za-z0-9_-]{1,59} then ".scn" (a file
 * under /data/crashlab/f8/), traced 0 or 1, fault "none" or "F2:<n>" (n 1 .. 999999: the runner is given --fault F2
 * --at-tick n, a refusal row). A word longer than its field is refused, never cut (R344's F-1 rule); so is a repeated
 * label, a line over 199 bytes, and any other line but a "#" comment (exit 2). /data/crashlab/ham.conf is read with the
 * lab's own reader (ham_conf.h) for the paths of HAM's log and of the launcher's records.
 * Once, before the rows (R346 Q-D1, Q-D5):
 *   - one F8POLICY line: lab_spawn.h's lab_policy_decide() and lab_policy_print(), the decision every lab spawn makes;
 *   - /data/crashlab/bin/ham_setup start, its HAMSTART and POLICY lines on this program's stdout, then one SETUP line
 *     with its exit status; `pidin` into out/f8_pidin.start.txt (HAM's priorities beside the others, data only).
 * For each row, in order:
 *   1. a traced row: QNX's tracelogger as T-07's t07_rows starts it (lab_ktrace.h's KT_ARGS, the row as its -A
 *      attribute, /dev/shmem/crashlab.<label>.kev, SCHED_RR priority 34, R329 Q-L4 (b)), KT_READY_MS, KT_SETTLE_MS,
 *      then TraceEvent(_NTO_TRACE_START);
 *   2. the launcher's records already in the records folder (ham_launch.<pid>.txt) are listed;
 *   3. /data/crashlab/bin/runner --simd .../simd --controller .../<matrix-ctl> --scenario /data/crashlab/f8/<scenario>
 *      --label <label> --out /data/crashlab/out [--fault F2 --at-tick <n>], its stdout on out/runner.<label>.trace,
 *      its stderr on this program's, waited for; the runner runs `ham_setup attach` and `detach` itself (their lines in
 *      out/ham_setup.<label>.txt);
 *   4. a traced row: TraceEvent(_NTO_TRACE_STOP), KT_FLUSH_MS, one SIGTERM, at most KT_EXIT_MS, the file's size and
 *      SHA-256, one KTRACE line (T-07's form);
 *   5. each launcher record that appeared during the row is renamed launch.<label>.<pid>.txt; a pid of one that is
 *      still alive then is killed (SIGKILL) and named in a LEFTOVER line (the runner's own end of it is its EXIT line's
 *      restarted_gone; this only keeps a later row's motor free);
 *   6. one ROW line.
 * Once, after the rows: /data/crashlab/bin/ham_setup stop (its HAMSTOP line), one SETUP line, `pidin` into
 * out/f8_pidin.stop.txt.
 * Its own section ("f8_rows") holds those lines. After it ends, for each row: the runner's section, simd's section, the
 * set-up program's lines for the row (section "ham_setup.<label>") and the launcher's records (section
 * "ham_launch.<label>", a LAUNCHREC line before each); then HAM's log ("f8_ham_log", then a HAMLOG line), HAM's stdout
 * and stderr ("f8_ham_stdio"), the two pidin outputs ("f8_pidin.start", "f8_pidin.stop") and the dump times
 * ("f8_dumptime", T-07's DUMPTIME lines). The kernel traces are dumped by the autorun afterwards.
 * Exit: 0 when ham_setup start and stop exited 0 and every traced row's capture was ok (each runner's exit status is
 * data: the refusal rows exit 2); 1 otherwise; 2 for bad input.
 */
#include <dirent.h>
#include <errno.h>
#include <fcntl.h>
#include <pthread.h>
#include <sched.h>
#include <signal.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <sys/trace.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>

#include "ham_conf.h"
#include "lab_ktrace.h"
#include "lab_spawn.h"
#include "sim_sha256.h"

#define D "/data/crashlab"
#define OUT D "/out"
#define ROWS_MAX 8
#define ROW_LINE_MAX 199u
#define LAUNCH_MAX 16
#define WAIT_SETUP_MS 30000u
#define TRACELOGGER_PRIO 34   /* R329 Q-L4 (b), as T-07's t07_rows */

struct row {
    char label[25];
    char scn[64];
    int traced;
    unsigned f2_at;   /* 0: no --fault; else --fault F2 --at-tick f2_at (a refusal row) */
    int runner_rc;
    int nbefore;
    int nlaunch;
    pid_t launch[LAUNCH_MAX];
    int leftover;
    char ktrace[256];
};

static struct row rows[ROWS_MAX];
static int nrows;
static struct ham_conf hc;

static uint64_t mono_ns(void)
{
    struct timespec ts;

    clock_gettime(CLOCK_MONOTONIC, &ts);
    return (uint64_t)ts.tv_sec * 1000000000ULL + (uint64_t)ts.tv_nsec;
}

static void sleep_ms(unsigned ms)
{
    struct timespec ts = { (time_t)(ms / 1000u), (long)(ms % 1000u) * 1000000L };

    nanosleep(&ts, NULL);
}

static int in_set(char c, const char *extra)
{
    return (c >= 'A' && c <= 'Z') || (c >= 'a' && c <= 'z') || (c >= '0' && c <= '9') ||
           (c != '\0' && strchr(extra, c) != NULL);
}

/* 1 if w[0 .. n) is a label: [A-Za-z0-9-]{1,24}. */
static int label_ok(const char *w, size_t n)
{
    if (n < 1 || n > 24) {
        return 0;
    }
    for (size_t i = 0; i < n; i++) {
        if (!in_set(w[i], "-")) {
            return 0;
        }
    }
    return 1;
}

/* 1 if w[0 .. n) is a scenario file's name: [A-Za-z0-9_-]{1,59} then ".scn". */
static int scn_ok(const char *w, size_t n)
{
    if (n < 5 || n > 63 || memcmp(w + n - 4, ".scn", 4) != 0) {
        return 0;
    }
    for (size_t i = 0; i < n - 4; i++) {
        if (!in_set(w[i], "_-")) {
            return 0;
        }
    }
    return 1;
}

/* The fault word: "none" (0) or "F2:<n>", n 1 .. 999999 with no leading zero (n). -1 when it is neither. */
static long fault_word(const char *w, size_t n)
{
    long v = 0;

    if (n == 4 && memcmp(w, "none", 4) == 0) {
        return 0;
    }
    if (n < 4 || n > 9 || memcmp(w, "F2:", 3) != 0 || w[3] == '0') {
        return -1;
    }
    for (size_t i = 3; i < n; i++) {
        if (w[i] < '0' || w[i] > '9') {
            return -1;
        }
        v = v * 10 + (w[i] - '0');
    }
    return v;
}

/* One row line, its newline removed: exactly four words separated by single spaces, each checked whole. 0, or -1. */
static int parse_row(const char *line, struct row *r)
{
    const char *w[4];
    size_t n[4];
    const char *p = line;
    long f;

    memset(r, 0, sizeof *r);
    for (int k = 0; k < 4; k++) {
        const char *e = strchr(p, ' ');

        w[k] = p;
        n[k] = e != NULL ? (size_t)(e - p) : strlen(p);
        if (n[k] == 0 || (k < 3) != (e != NULL)) {
            return -1;
        }
        p = e != NULL ? e + 1 : p + n[k];
    }
    if (!label_ok(w[0], n[0]) || !scn_ok(w[1], n[1]) || n[2] != 1 || (w[2][0] != '0' && w[2][0] != '1')) {
        return -1;
    }
    f = fault_word(w[3], n[3]);
    if (f < 0) {
        return -1;
    }
    memcpy(r->label, w[0], n[0]);
    memcpy(r->scn, w[1], n[1]);
    r->traced = w[2][0] == '1';
    r->f2_at = (unsigned)f;
    return 0;
}

static int read_rows(const char *path)
{
    FILE *f = fopen(path, "r");
    char line[ROW_LINE_MAX + 2];

    if (f == NULL) {
        return -1;
    }
    while (fgets(line, sizeof line, f) != NULL) {
        size_t len = strlen(line);

        if (len == 0 || line[len - 1] != '\n') {   /* over ROW_LINE_MAX, no newline, or a NUL before it */
            fclose(f);
            return -1;
        }
        line[len - 1] = '\0';
        if (line[0] == '#') {
            continue;
        }
        if (nrows >= ROWS_MAX || parse_row(line, &rows[nrows]) != 0) {
            fclose(f);
            return -1;
        }
        for (int i = 0; i < nrows; i++) {
            if (strcmp(rows[i].label, rows[nrows].label) == 0) {
                fclose(f);
                return -1;
            }
        }
        nrows++;
    }
    fclose(f);
    return nrows > 0 ? 0 : -1;
}

static int read_ctl(char *name, size_t n)
{
    FILE *f = fopen(D "/matrix-ctl", "r");

    if (f == NULL || fgets(name, (int)n, f) == NULL) {
        if (f != NULL) {
            fclose(f);
        }
        return -1;
    }
    fclose(f);
    name[strcspn(name, "\n")] = '\0';
    return label_ok(name, strlen(name)) ? 0 : -1;
}

/* LAB_HAM_CONF with the lab's own reader; 0, or -1 (its reason on stderr). */
static int read_conf(void)
{
    char text[4096], why[160];
    FILE *f = fopen(LAB_HAM_CONF, "rb");
    size_t n;

    if (f == NULL) {
        return -1;
    }
    n = fread(text, 1, sizeof text - 1, f);
    fclose(f);
    text[n] = '\0';
    if (ham_conf_parse(text, n, &hc, why, sizeof why) != 0) {
        fprintf(stderr, "f8_rows: %s: %s\n", LAB_HAM_CONF, why);
        return -1;
    }
    return 0;
}

/* A file's size and SHA-256 (none over the capacity limit); -1 when it cannot be read (T-07's t07_rows). */
static long long hash_kev(const char *path, char hex[65])
{
    struct stat st;
    FILE *f;
    char *buf;
    size_t n;

    snprintf(hex, 65, "none");
    if (stat(path, &st) != 0) {
        return -1;
    }
    if ((unsigned long long)st.st_size > KT_MAX_BYTES) {
        return (long long)KT_MAX_BYTES + 1;
    }
    f = fopen(path, "rb");
    buf = malloc((size_t)st.st_size + 1);
    if (f == NULL || buf == NULL) {
        if (f != NULL) {
            fclose(f);
        }
        free(buf);
        return -1;
    }
    n = fread(buf, 1, (size_t)st.st_size, f);
    fclose(f);
    sim_sha256_hex(buf, n, hex);
    free(buf);
    return (long long)n;
}

/* Run PATH ARG (stdin /dev/null; stdout on OUTFILE, or this program's when OUTFILE is NULL; stderr this program's)
 * and wait at most WAIT_SETUP_MS, then SIGKILL. Its exit status, 128 + its signal, or -1 when it did not start. */
static int run_wait(const char *path, const char *name, const char *arg, const char *outfile)
{
    pid_t p;
    int st = 0, done = 0;

    fflush(stdout);
    p = fork();
    if (p == 0) {
        int nul = open("/dev/null", O_RDONLY);
        int ofd = outfile != NULL ? open(outfile, O_WRONLY | O_CREAT | O_TRUNC, 0644) : 1;

        if (nul < 0 || ofd < 0 || dup2(nul, 0) != 0 || (outfile != NULL && dup2(ofd, 1) != 1)) {
            _exit(127);
        }
        if (arg != NULL) {
            execlp(path, name, arg, (char *)NULL);
        } else {
            execlp(path, name, (char *)NULL);
        }
        _exit(127);
    }
    if (p < 0) {
        return -1;
    }
    for (unsigned i = 0; i < WAIT_SETUP_MS && !done; i += 10) {
        done = waitpid(p, &st, WNOHANG) == p;
        if (!done) {
            sleep_ms(10);
        }
    }
    if (!done) {
        kill(p, SIGKILL);
        waitpid(p, &st, 0);
    }
    return WIFEXITED(st) ? WEXITSTATUS(st) : 128 + WTERMSIG(st);
}

/* The pids of the launcher's records (ham_launch.<pid>.txt, the pid 1-9 digits) in the records folder, at most max;
 * -1 when there are more or the folder cannot be read. */
static int list_launch(pid_t *out, int max)
{
    DIR *d = opendir(hc.launch_records);
    struct dirent *de;
    int n = 0;

    if (d == NULL) {
        return -1;
    }
    while ((de = readdir(d)) != NULL) {
        const char *s = de->d_name;
        size_t len = strlen(s);
        long v = 0;
        int ok = len > 15 && len <= 24 && strncmp(s, "ham_launch.", 11) == 0 && strcmp(s + len - 4, ".txt") == 0 &&
                 s[11] != '0';

        for (size_t i = 11; ok && i < len - 4; i++) {
            ok = s[i] >= '0' && s[i] <= '9';
            v = v * 10 + (s[i] - '0');
        }
        if (!ok) {
            continue;
        }
        if (n >= max) {
            closedir(d);
            return -1;
        }
        out[n++] = (pid_t)v;
    }
    closedir(d);
    return n;
}

/* Run one row (T-07's run_row with the runner's F2 words for a refusal row, and the launcher's records after it). */
static int run_row(struct row *r, const char *ctl)
{
    char scn[160], kev[96], log[96], attr[48], ctl_path[96], tout[160], at[16];
    pid_t tl = -1, rp, before[LAUNCH_MAX], after[LAUNCH_MAX];
    int st = 0;
    int started = 0, ready = 0, tl_exit = -1, nafter;
    const char *state = "ok";

    snprintf(scn, sizeof scn, D "/f8/%.63s", r->scn);
    snprintf(kev, sizeof kev, "/dev/shmem/crashlab.%.24s.kev", r->label);
    snprintf(log, sizeof log, "/dev/shmem/crashlab.%.24s.tracelogger.txt", r->label);
    snprintf(attr, sizeof attr, "crashlab_row=%.24s", r->label);
    snprintf(ctl_path, sizeof ctl_path, D "/bin/%.31s", ctl);
    snprintf(tout, sizeof tout, OUT "/runner.%.24s.trace", r->label);
    snprintf(at, sizeof at, "%u", r->f2_at);
    if (r->traced) {
        unlink(kev);
        unlink(log);
        fflush(stdout);
        tl = fork();
        if (tl == 0) {
            struct sched_param sp;
            int lfd = open(log, O_WRONLY | O_CREAT | O_TRUNC, 0600);
            int nul = open("/dev/null", O_RDONLY);

            memset(&sp, 0, sizeof sp);
            sp.sched_priority = TRACELOGGER_PRIO;
            if (pthread_setschedparam(pthread_self(), SCHED_RR, &sp) != 0 || lfd < 0 || nul < 0 ||
                dup2(nul, 0) != 0 || dup2(lfd, 1) != 1 || dup2(lfd, 2) != 2) {
                _exit(127);
            }
            execl(KT_LOGGER, "tracelogger", KT_ARGS, "-A", attr, "-f", kev, (char *)NULL);
            _exit(127);
        }
        for (unsigned i = 0; tl > 0 && i < KT_READY_MS && !ready; i += 5) {
            ready = access(kev, F_OK) == 0;
            if (!ready) {
                sleep_ms(5);
            }
        }
        if (ready) {
            sleep_ms(KT_SETTLE_MS);
            for (unsigned i = 0; i < KT_START_MS && !started; i += 10) {
                started = TraceEvent(_NTO_TRACE_START) == 0;
                if (!started) {
                    sleep_ms(10);
                }
            }
        }
        state = tl <= 0 ? "start_failed" : !ready ? "not_ready" : !started ? "trace_start_failed" : "ok";
    }
    r->nbefore = list_launch(before, LAUNCH_MAX);
    fflush(stdout);
    rp = fork();
    if (rp == 0) {
        int ofd = open(tout, O_WRONLY | O_CREAT | O_TRUNC, 0644);
        int nul = open("/dev/null", O_RDONLY);

        if (ofd < 0 || nul < 0 || dup2(nul, 0) != 0 || dup2(ofd, 1) != 1) {
            _exit(127);
        }
        if (r->f2_at > 0) {
            execl(D "/bin/runner", "runner", "--simd", D "/bin/simd", "--controller", ctl_path, "--scenario", scn,
                  "--label", r->label, "--out", OUT, "--fault", "F2", "--at-tick", at, (char *)NULL);
        } else {
            execl(D "/bin/runner", "runner", "--simd", D "/bin/simd", "--controller", ctl_path, "--scenario", scn,
                  "--label", r->label, "--out", OUT, (char *)NULL);
        }
        _exit(127);
    }
    if (rp > 0 && waitpid(rp, &st, 0) == rp) {
        r->runner_rc = WIFEXITED(st) ? WEXITSTATUS(st) : 128 + WTERMSIG(st);
    } else {
        r->runner_rc = -1;
    }
    if (r->traced) {
        char hex[65];
        long long bytes;

        if (started && TraceEvent(_NTO_TRACE_STOP) != 0 && strcmp(state, "ok") == 0) {
            state = "trace_stop_failed";
        }
        sleep_ms(KT_FLUSH_MS);
        if (tl > 0) {
            int done = 0;

            kill(tl, SIGTERM);
            for (unsigned i = 0; i < KT_EXIT_MS && !done; i += 10) {
                done = waitpid(tl, &st, WNOHANG) == tl;
                if (!done) {
                    sleep_ms(10);
                }
            }
            if (!done) {
                kill(tl, SIGKILL);
                waitpid(tl, &st, 0);
                if (strcmp(state, "ok") == 0) {
                    state = "stop_timeout";
                }
            }
            tl_exit = WIFEXITED(st) ? WEXITSTATUS(st) : 128 + WTERMSIG(st);
            if (strcmp(state, "ok") == 0 && tl_exit != 0 && tl_exit != 128 + SIGTERM) {
                state = "exit_nonzero";
            }
        }
        bytes = hash_kev(kev, hex);
        if (bytes < 0 && strcmp(state, "ok") == 0) {
            state = "no_file";
        }
        snprintf(r->ktrace, sizeof r->ktrace, "KTRACE row=%.24s state=%.20s tracelogger_exit=%d kev_bytes=%lld kev_sha256=%.64s "
                 "tracelogger_prio=%d", r->label, state, tl_exit, bytes, hex, TRACELOGGER_PRIO);
    }
    nafter = list_launch(after, LAUNCH_MAX);
    for (int i = 0; i < nafter; i++) {
        int old = 0;

        for (int k = 0; k < r->nbefore; k++) {
            old = old || before[k] == after[i];
        }
        if (!old && r->nlaunch < LAUNCH_MAX) {
            char from[160], to[160];

            snprintf(from, sizeof from, "%.63s/ham_launch.%d.txt", hc.launch_records, (int)after[i]);
            snprintf(to, sizeof to, "%.63s/launch.%.24s.%d.txt", hc.launch_records, r->label, (int)after[i]);
            rename(from, to);
            r->launch[r->nlaunch++] = after[i];
        }
    }
    for (int i = 0; i < r->nlaunch; i++) {
        if (kill(r->launch[i], 0) == 0) {
            int gone = 0;

            kill(r->launch[i], SIGKILL);
            for (unsigned k = 0; k < 2000u && !gone; k += 10) {
                gone = kill(r->launch[i], 0) == -1 && errno == ESRCH;
                if (!gone) {
                    sleep_ms(10);
                }
            }
            printf("LEFTOVER row=%s pid=%d killed=1 gone=%d\n", r->label, (int)r->launch[i], gone);
            r->leftover++;
        }
    }
    return !r->traced || strcmp(state, "ok") == 0 ? 0 : 1;
}

/* Copy a file to stdout as it is; returns its bytes, or -1. */
static long long print_file(const char *path)
{
    FILE *f = fopen(path, "rb");
    char buf[8192];
    size_t n;
    long long total = 0;
    int last = '\n';

    if (f == NULL) {
        return -1;
    }
    while ((n = fread(buf, 1, sizeof buf, f)) > 0) {
        fwrite(buf, 1, n, stdout);
        total += (long long)n;
        last = (unsigned char)buf[n - 1];
    }
    fclose(f);
    if (last != '\n') {
        fputc('\n', stdout);
    }
    fflush(stdout);
    return total;
}

/* A file as its own section, then its size on a line: "=== CRASHLAB BEGIN <name>", the file, "<WHAT> bytes=<n>",
 * "=== CRASHLAB END <name> rc=<0 when read, 1 when not>". */
static void print_section(const char *name, const char *path, const char *what)
{
    long long b;

    printf("=== CRASHLAB BEGIN %s\n", name);
    fflush(stdout);
    b = print_file(path);
    printf("%s bytes=%lld\n=== CRASHLAB END %s rc=%d\n", what, b, name, b < 0 ? 1 : 0);
    fflush(stdout);
}

int main(int argc, char **argv)
{
    char ctl[32];
    struct lab_policy pol;
    int rc = 0, start_rc, stop_rc;
    static char dt[ROWS_MAX][160];

    if (argc != 2 || read_rows(argv[1]) != 0 || read_ctl(ctl, sizeof ctl) != 0 || read_conf() != 0) {
        fprintf(stderr, "f8_rows: usage: f8_rows ROWS_FILE (and a valid " D "/matrix-ctl and " LAB_HAM_CONF ")\n");
        return 2;
    }
    mkdir(OUT, 0700);
    printf("=== CRASHLAB BEGIN f8_rows\n");
    lab_policy_decide(&pol);
    printf("F8POLICY ");
    lab_policy_print(stdout, &pol);
    printf("\nF8CONF ham_log=%s launch_records=%s entity_prefix=%s restart_line=%s\n", hc.ham_log, hc.launch_records,
           hc.entity_prefix, hc.restart_line);
    start_rc = run_wait(D "/bin/ham_setup", "ham_setup", "start", NULL);
    printf("SETUP verb=start rc=%d\n", start_rc);
    run_wait("pidin", "pidin", NULL, OUT "/f8_pidin.start.txt");
    fflush(stdout);
    for (int i = 0; i < nrows; i++) {
        int r = run_row(&rows[i], ctl);

        if (rows[i].f2_at > 0) {
            printf("ROW %s scenario=%s traced=%d fault=F2:%u", rows[i].label, rows[i].scn, rows[i].traced, rows[i].f2_at);
        } else {
            printf("ROW %s scenario=%s traced=%d fault=none", rows[i].label, rows[i].scn, rows[i].traced);
        }
        printf(" runner_rc=%d launch_before=%d launch_records=%d leftover=%d\n", rows[i].runner_rc, rows[i].nbefore,
               rows[i].nlaunch, rows[i].leftover);
        if (rows[i].traced) {
            printf("%s\n", rows[i].ktrace);
        }
        fflush(stdout);
        rc |= r;
    }
    stop_rc = run_wait(D "/bin/ham_setup", "ham_setup", "stop", NULL);
    printf("SETUP verb=stop rc=%d\n", stop_rc);
    run_wait("pidin", "pidin", NULL, OUT "/f8_pidin.stop.txt");
    rc |= start_rc != 0 || stop_rc != 0;
    printf("=== CRASHLAB END f8_rows rc=%d\n", rc);
    fflush(stdout);
    for (int i = 0; i < nrows; i++) {
        char path[192], name[64];
        uint64_t t0, t1;
        long long bytes;

        snprintf(path, sizeof path, OUT "/runner.%.24s.trace", rows[i].label);
        print_file(path);
        snprintf(path, sizeof path, OUT "/simd.%.24s.trace", rows[i].label);
        t0 = mono_ns();
        bytes = print_file(path);
        t1 = mono_ns();
        snprintf(dt[i], sizeof dt[i], "DUMPTIME label=%.24s bytes=%lld ns=%llu", rows[i].label, bytes,
                 (unsigned long long)(t1 - t0));
        snprintf(name, sizeof name, "ham_setup.%.24s", rows[i].label);
        snprintf(path, sizeof path, OUT "/ham_setup.%.24s.txt", rows[i].label);
        print_section(name, path, "SETUPFILE");
        printf("=== CRASHLAB BEGIN ham_launch.%s\n", rows[i].label);
        for (int k = 0; k < rows[i].nlaunch; k++) {
            struct stat st;

            snprintf(path, sizeof path, "%.63s/launch.%.24s.%d.txt", hc.launch_records, rows[i].label,
                     (int)rows[i].launch[k]);
            printf("LAUNCHREC pid=%d bytes=%lld\n", (int)rows[i].launch[k],
                   stat(path, &st) == 0 ? (long long)st.st_size : -1LL);
            fflush(stdout);
            print_file(path);
        }
        printf("=== CRASHLAB END ham_launch.%s rc=0\n", rows[i].label);
        fflush(stdout);
    }
    print_section("f8_ham_log", hc.ham_log, "HAMLOG");
    {
        char path[192];

        snprintf(path, sizeof path, "%.63s/ham.stdio.txt", hc.launch_records);
        print_section("f8_ham_stdio", path, "HAMSTDIO");
    }
    print_section("f8_pidin.start", OUT "/f8_pidin.start.txt", "PIDIN");
    print_section("f8_pidin.stop", OUT "/f8_pidin.stop.txt", "PIDIN");
    printf("=== CRASHLAB BEGIN f8_dumptime\n");
    for (int i = 0; i < nrows; i++) {
        printf("%s\n", dt[i]);
    }
    printf("=== CRASHLAB END f8_dumptime rc=0\n");
    fflush(stdout);
    return rc;
}
