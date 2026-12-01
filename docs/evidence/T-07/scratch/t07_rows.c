/*
 * t07_rows.c: throwaway, not product code (T-07 stop 1; card scope 7; plan section 3 with R329). The block's row
 * driver, staged as /data/crashlab/bin/t07_rows in T-07's scratch images only (docs/evidence/T-07/build-t07.sh) and
 * run by the scratch autorun (docs/evidence/T-07/scratch/t07_autorun.sh) as root, after lab_test's M1-M5 in the normal
 * image. It never judges anything: it runs each row through the lab's own runner, simd, controller and hog, and
 * prints what they wrote.
 *
 *   t07_rows ROWS_FILE
 *
 * ROWS_FILE: one row per line, "<label> <scenario file under /data/crashlab/t07/> <traced 0|1> <hog 0|1>". For each row,
 * in order:
 *   1. a traced row: QNX's tracelogger with lab_test's arguments (target/include/lab_ktrace.h: KT_ARGS, the row as its
 *      -A attribute, /dev/shmem/crashlab.<label>.kev), started at SCHED_RR priority 34, between the hog's 33 and the
 *      runner's 35 (R329 Q-L4: fixed before any data, named in every traced row's assumption list); its file awaited
 *      (KT_READY_MS), KT_SETTLE_MS, then TraceEvent(_NTO_TRACE_START), as lab_test's capture does;
 *   2. /data/crashlab/bin/runner --simd .../simd --controller .../<matrix-ctl> --scenario <file> --label <label>
 *      --out /data/crashlab/out [--hog .../hog], its stdout on out/runner.<label>.trace, its stderr on this program's
 *      (the console, inside this program's section), waited for;
 *   3. a traced row: TraceEvent(_NTO_TRACE_STOP), KT_FLUSH_MS, one SIGTERM to tracelogger, at most KT_EXIT_MS for it to
 *      end (then SIGKILL), the file's size and SHA-256 (none over KT_MAX_BYTES), one KTRACE line.
 * Its own section ("t07_rows") holds one ROW line per row and the KTRACE lines. After it ends, for each row: the
 * runner's section, simd's section (each write timed: the dump time, plan Q-P7) and, for an F7 row, the hog's record
 * between "=== CRASHLAB BEGIN hog.<label>" and "=== CRASHLAB END hog.<label> rc=0"; then a "t07_dumptime" section with
 * one "DUMPTIME label=<l> bytes=<n> ns=<n>" line per simd section (CLOCK_MONOTONIC from before its first write to after
 * its fflush: the time the console took the bytes). The kernel traces are dumped by the autorun afterwards.
 * Exit: 0 when every row's runner exited 0 and every traced row's capture was ok; 1 otherwise; 2 for bad input.
 */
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

#include "lab_ktrace.h"
#include "sim_sha256.h"

#define D "/data/crashlab"
#define ROWS_MAX 16
#define TRACELOGGER_PRIO 34   /* R329 Q-L4 */

struct row {
    char label[25];
    char scn[64];
    int traced;
    int hog;
    int runner_rc;
    char ktrace[256];
};

static struct row rows[ROWS_MAX];
static int nrows;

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

static int read_rows(const char *path)
{
    FILE *f = fopen(path, "r");
    char line[200];

    if (f == NULL) {
        return -1;
    }
    while (fgets(line, sizeof line, f) != NULL) {
        struct row *r;

        if (line[0] == '#' || line[0] == '\n') {
            continue;
        }
        if (nrows >= ROWS_MAX) {
            fclose(f);
            return -1;
        }
        r = &rows[nrows];
        memset(r, 0, sizeof *r);
        if (sscanf(line, "%24s %63s %d %d", r->label, r->scn, &r->traced, &r->hog) != 4 || !label_ok(r->label) ||
            (r->traced != 0 && r->traced != 1) || (r->hog != 0 && r->hog != 1) || strchr(r->scn, '/') != NULL) {
            fclose(f);
            return -1;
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
    return label_ok(name) ? 0 : -1;
}

/* A file's size and SHA-256 (none over the capacity limit); -1 when it cannot be read. */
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

/* Run a traced row's capture around the runner; fills r->ktrace. */
static int run_row(struct row *r, const char *ctl)
{
    char scn[160], kev[96], log[96], attr[48], ctl_path[96], tout[160];
    pid_t tl = -1, rp;
    int st = 0;
    int started = 0, ready = 0, tl_exit = -1;
    const char *state = "ok";

    snprintf(scn, sizeof scn, D "/t07/%.63s", r->scn);
    snprintf(kev, sizeof kev, "/dev/shmem/crashlab.%.24s.kev", r->label);
    snprintf(log, sizeof log, "/dev/shmem/crashlab.%.24s.tracelogger.txt", r->label);
    snprintf(attr, sizeof attr, "crashlab_row=%.24s", r->label);
    snprintf(ctl_path, sizeof ctl_path, D "/bin/%.31s", ctl);
    snprintf(tout, sizeof tout, D "/out/runner.%.24s.trace", r->label);
    if (r->traced) {
        unlink(kev);
        unlink(log);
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
    rp = fork();
    if (rp == 0) {
        int ofd = open(tout, O_WRONLY | O_CREAT | O_TRUNC, 0644);
        int nul = open("/dev/null", O_RDONLY);

        if (ofd < 0 || nul < 0 || dup2(nul, 0) != 0 || dup2(ofd, 1) != 1) {
            _exit(127);
        }
        if (r->hog) {
            execl(D "/bin/runner", "runner", "--simd", D "/bin/simd", "--controller", ctl_path, "--scenario", scn,
                  "--label", r->label, "--out", D "/out", "--hog", D "/bin/hog", (char *)NULL);
        } else {
            execl(D "/bin/runner", "runner", "--simd", D "/bin/simd", "--controller", ctl_path, "--scenario", scn,
                  "--label", r->label, "--out", D "/out", (char *)NULL);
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
    return r->runner_rc == 0 && (!r->traced || strcmp(state, "ok") == 0) ? 0 : 1;
}

/* Copy a file to stdout as it is; returns its bytes, or -1. */
static long long print_file(const char *path)
{
    FILE *f = fopen(path, "rb");
    char buf[8192];
    size_t n;
    long long total = 0;

    if (f == NULL) {
        return -1;
    }
    while ((n = fread(buf, 1, sizeof buf, f)) > 0) {
        fwrite(buf, 1, n, stdout);
        total += (long long)n;
    }
    fclose(f);
    fflush(stdout);
    return total;
}

int main(int argc, char **argv)
{
    char ctl[32];
    int rc = 0;
    static char dt[ROWS_MAX][160];

    if (argc != 2 || read_rows(argv[1]) != 0 || read_ctl(ctl, sizeof ctl) != 0) {
        fprintf(stderr, "t07_rows: usage: t07_rows ROWS_FILE (and a valid " D "/matrix-ctl)\n");
        return 2;
    }
    mkdir(D "/out", 0700);
    printf("=== CRASHLAB BEGIN t07_rows\n");
    fflush(stdout);
    for (int i = 0; i < nrows; i++) {
        int r = run_row(&rows[i], ctl);

        printf("ROW %s scenario=%s traced=%d hog=%d runner_rc=%d\n", rows[i].label, rows[i].scn, rows[i].traced,
               rows[i].hog, rows[i].runner_rc);
        if (rows[i].traced) {
            printf("%s\n", rows[i].ktrace);
        }
        fflush(stdout);
        rc |= r;
    }
    printf("=== CRASHLAB END t07_rows rc=%d\n", rc);
    fflush(stdout);
    for (int i = 0; i < nrows; i++) {
        char path[160];
        uint64_t t0, t1;
        long long bytes;

        snprintf(path, sizeof path, D "/out/runner.%.24s.trace", rows[i].label);
        print_file(path);
        snprintf(path, sizeof path, D "/out/simd.%.24s.trace", rows[i].label);
        t0 = mono_ns();
        bytes = print_file(path);
        t1 = mono_ns();
        snprintf(dt[i], sizeof dt[i], "DUMPTIME label=%.24s bytes=%lld ns=%llu", rows[i].label, bytes,
                 (unsigned long long)(t1 - t0));
        if (rows[i].hog) {
            printf("=== CRASHLAB BEGIN hog.%s\n", rows[i].label);
            fflush(stdout);
            snprintf(path, sizeof path, D "/out/hog.%.24s.txt", rows[i].label);
            print_file(path);
            printf("=== CRASHLAB END hog.%s rc=0\n", rows[i].label);
            fflush(stdout);
        }
    }
    printf("=== CRASHLAB BEGIN t07_dumptime\n");
    for (int i = 0; i < nrows; i++) {
        printf("%s\n", dt[i]);
    }
    printf("=== CRASHLAB END t07_dumptime rc=0\n");
    fflush(stdout);
    return rc;
}
