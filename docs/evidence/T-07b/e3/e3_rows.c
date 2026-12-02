/*
 * e3_rows.c: throwaway, not product code (T-07b stop 1; plan section 2.1; R332). E3's row driver, staged as
 * /data/crashlab/bin/e3_rows in E3's scratch images only (docs/evidence/T-07b/build-e3a.sh) and run by the scratch
 * autorun (docs/evidence/T-07b/e3/e3_autorun.sh) as root, with LD_LIBRARY_PATH=/data/crashlab/lib for libham.so.2,
 * which it removes from its own environment before it starts anything. It never judges anything: it starts HAM, runs
 * each row through the lab's own runner, simd and controller with today's F2, asks HAM to watch the controller, and
 * prints what everything wrote.
 *
 *   e3_rows ROWS_FILE CONF_FILE
 *
 * CONF_FILE (docs/evidence/T-07b/e3/e3-ham.conf; plan section 2.4): key=value lines, # comments and blank lines; the
 * keys ham_log, ham_verbosity, ham_launcher, entity_prefix, condition, restart_line, rearm, each exactly once; any
 * other key, a repeated or missing key, or a value outside its form is refused (exit 2). Each line read is echoed as a
 * CONF line.
 * ROWS_FILE: one row per line, "<label> <scenario file under /data/crashlab/fixtures/> <N>", N in 1 .. 100000; the
 * label [A-Za-z0-9_-]{1,24}, the scenario [A-Za-z0-9_-]{1,59} followed by ".scn" (scn_ok, NEXT 71).
 *
 * Once, before the rows: HAM is started (`ham -V <ham_verbosity> -f <ham_log> -s <ham_launcher>`, posix_spawn, as
 * root, with the type tag "ham" through libsecpol's secpol_posix_spawnattr_settypeid, as the runner tags its
 * children; stdin /dev/null, stdout and stderr on out/ham.stdio.txt); HAM's starter is awaited (it daemonizes) for at
 * most 5 s, then /proc/ham/.info for at most 5 s; one HAM line; /proc/ham/.info and `pidin` are printed (plan Q-P5).
 * For each row, in order:
 *   1. /data/crashlab/bin/runner --simd .../simd --controller <restart_line> --scenario <file> --label <label> --out
 *      /data/crashlab/out --fault F2 --at-tick N, its stdout on out/runner.<label>.trace (as T-07's t07_rows);
 *   2. the controller's pid: `pidin -P <runner pid> -f aen` (pid, parent pid, path; the QNX 8.0 pidin page) every
 *      20 ms for at most 1000 ms, the one process whose parent is the runner and whose path's last part is the restart
 *      line's; one FIND line;
 *   3. the libham calls of plan Q-P1 (ham_attach(<entity_prefix><label>, 0, pid, NULL, 0), ham_connect(0),
 *      ham_condition(.., CONDDEATH, "death", 0), ham_action_restart(.., "restart", <restart_line>, 0),
 *      ham_disconnect(0), the three handles freed), one HAMCALL line each with its result and errno, then one ARMED
 *      line with CLOCK_MONOTONIC (simd's clock: the readout compares it with CYCLE N's wall_ns);
 *   4. while the runner runs (polled every 50 ms): the first launcher record (out/e3_launch.<pid>.txt) seen is noted
 *      with the time, and 300 ms later HAM's view of the entity (/proc/ham/.info, /proc/ham/<entity>/.info,
 *      /proc/ham/<entity>/death/.info) and getpgid()/getsid() of each launcher pid are kept (plan Q-P3);
 *   5. after the runner ends: HAM's view again; each launcher pid still alive is killed (SIGKILL) and named
 *      (leftover_killed, plan Q-P3); the launcher records are moved to out/launch.<label>.<pid>.txt; one ROWEND line.
 * After the last row: `hamctrl -stop` (with LD_LIBRARY_PATH for its libham), its exit status, /proc/ham/.info at most
 * 5 s later, and `pidin` again. Its own section ("e3_rows") holds those lines. After it ends: per row the runner's
 * section, simd's section, the launcher records (section "e3_launch.<label>") and HAM's views (section
 * "e3_hamstate.<label>"); then HAM's log (section "e3_ham_log"), HAM's stdout and stderr ("e3_ham_stdio") and
 * hamctrl's output ("e3_hamctrl").
 * Exit: 0 when HAM started and every row's runner exited 0; 1 otherwise; 2 for bad input.
 */
#include <dirent.h>
#include <dlfcn.h>
#include <errno.h>
#include <fcntl.h>
#include <ha/ham.h>
#include <secpol/secpol.h>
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

#define D "/data/crashlab"
#define OUT D "/out"
#define ROWS_MAX 8
#define PIDS_MAX 8

extern char **environ;

struct conf {
    char ham_log[128];
    char ham_verbosity[4];
    char ham_launcher[128];
    char entity_prefix[16];
    char condition[16];
    char restart_line[128];
    char rearm[8];
};

struct row {
    char label[25];
    char scn[64];
    unsigned long n;
    int runner_rc;
};

static struct conf cf;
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

static int word_ok(const char *s, size_t max, int path)
{
    size_t n = strlen(s);

    if (n < 1 || n > max || (path && s[0] != '/')) {
        return 0;
    }
    for (size_t i = 0; i < n; i++) {
        char c = s[i];

        if (!((c >= 'A' && c <= 'Z') || (c >= 'a' && c <= 'z') || (c >= '0' && c <= '9') || c == '-' || c == '_' ||
              (path && (c == '/' || c == '.')))) {
            return 0;
        }
    }
    return 1;
}

/* A row's scenario field (NEXT 71): [A-Za-z0-9_-]{1,59} (word_ok's mode 0 on the part before the suffix), then
 * ".scn" exactly; so no '/' and no other '.'. */
static int scn_ok(const char *s)
{
    char base[60];
    size_t n = strlen(s);

    if (n < 5 || n > 63 || strcmp(s + n - 4, ".scn") != 0) {
        return 0;
    }
    memcpy(base, s, n - 4);
    base[n - 4] = '\0';
    return word_ok(base, 59, 0);
}

/* The configuration file: every key once, nothing else (plan Q-P1, section 2.4). */
static int read_conf(const char *path)
{
    static const char *keys[] = { "ham_log", "ham_verbosity", "ham_launcher", "entity_prefix", "condition",
                                  "restart_line", "rearm" };
    char *dst[] = { cf.ham_log, cf.ham_verbosity, cf.ham_launcher, cf.entity_prefix, cf.condition, cf.restart_line,
                    cf.rearm };
    size_t cap[] = { sizeof cf.ham_log, sizeof cf.ham_verbosity, sizeof cf.ham_launcher, sizeof cf.entity_prefix,
                     sizeof cf.condition, sizeof cf.restart_line, sizeof cf.rearm };
    int seen[7] = { 0 };
    FILE *f = fopen(path, "r");
    char line[300];
    int bad = 0;

    if (f == NULL) {
        printf("CONF refused: cannot open %s (errno=%d)\n", path, errno);
        return -1;
    }
    while (fgets(line, sizeof line, f) != NULL) {
        char *eq;
        int k;

        if (strchr(line, '\n') == NULL) {
            printf("CONF refused: a line over %zu bytes or without a newline\n", sizeof line - 2);
            bad = 1;
            break;
        }
        line[strcspn(line, "\n")] = '\0';
        if (line[0] == '#' || line[0] == '\0') {
            continue;
        }
        eq = strchr(line, '=');
        printf("CONF %s\n", line);
        if (eq == NULL) {
            printf("CONF refused: no '=' in that line\n");
            bad = 1;
            continue;
        }
        *eq = '\0';
        for (k = 0; k < 7 && strcmp(line, keys[k]) != 0; k++) {
        }
        if (k == 7) {
            printf("CONF refused: unknown key %s\n", line);
            bad = 1;
            continue;
        }
        if (seen[k]++ > 0) {
            printf("CONF refused: key %s repeated\n", line);
            bad = 1;
            continue;
        }
        if (strlen(eq + 1) >= cap[k]) {
            printf("CONF refused: value of %s too long\n", line);
            bad = 1;
            continue;
        }
        snprintf(dst[k], cap[k], "%s", eq + 1);
    }
    fclose(f);
    for (int k = 0; k < 7; k++) {
        if (!seen[k]) {
            printf("CONF refused: key %s missing\n", keys[k]);
            bad = 1;
        }
    }
    if (!bad) {
        int v = atoi(cf.ham_verbosity);

        if (!word_ok(cf.ham_log, 120, 1) || !word_ok(cf.ham_launcher, 120, 1) || !word_ok(cf.restart_line, 120, 1) ||
            !word_ok(cf.entity_prefix, 8, 0) || strcmp(cf.condition, "death") != 0 || strcmp(cf.rearm, "no") != 0 ||
            strlen(cf.ham_verbosity) != 1 || cf.ham_verbosity[0] < '0' || cf.ham_verbosity[0] > '9' || v < 0) {
            printf("CONF refused: a value outside its form (paths absolute, entity_prefix [A-Za-z0-9_-]{1,8}, "
                   "condition=death, rearm=no, ham_verbosity one digit)\n");
            bad = 1;
        }
    }
    fflush(stdout);
    return bad ? -1 : 0;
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
        char extra[2];

        if (line[0] == '#' || line[0] == '\n') {
            continue;
        }
        if (nrows >= ROWS_MAX) {
            fclose(f);
            return -1;
        }
        r = &rows[nrows];
        memset(r, 0, sizeof *r);
        if (sscanf(line, "%24s %63s %lu %1s", r->label, r->scn, &r->n, extra) != 3 || !word_ok(r->label, 24, 0) ||
            !scn_ok(r->scn) || strchr(r->scn, '/') != NULL || r->n < 1 || r->n > 100000) {
            fclose(f);
            return -1;
        }
        nrows++;
    }
    fclose(f);
    return nrows > 0 ? 0 : -1;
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

/* Append a file's text to an open stream under a "--- <path>" header, or "--- <path>: not read (errno=N)". */
static void copy_into(FILE *out, const char *path)
{
    FILE *f = fopen(path, "r");
    char buf[512];
    size_t n;

    if (f == NULL) {
        fprintf(out, "--- %s: not read (errno=%d)\n", path, errno);
        return;
    }
    fprintf(out, "--- %s\n", path);
    while ((n = fread(buf, 1, sizeof buf, f)) > 0) {
        fwrite(buf, 1, n, out);
    }
    fclose(f);
    fprintf(out, "--- end\n");
}

/* Spawn a program with stdin /dev/null and stdout+stderr on a file (or on this program's stdout when out is NULL);
 * search: found on PATH (posix_spawnp), else path is the program's path. */
static pid_t spawn_io(const char *path, int search, char *const argv[], char *const envp[], const char *out,
                      posix_spawnattr_t *at, int *err)
{
    posix_spawn_file_actions_t fa;
    pid_t pid = -1;
    int rc;

    posix_spawn_file_actions_init(&fa);
    posix_spawn_file_actions_addopen(&fa, 0, "/dev/null", O_RDONLY, 0);
    if (out != NULL) {
        posix_spawn_file_actions_addopen(&fa, 1, out, O_WRONLY | O_CREAT | O_TRUNC, 0644);
        posix_spawn_file_actions_adddup2(&fa, 1, 2);
    }
    fflush(stdout);
    rc = search ? posix_spawnp(&pid, path, &fa, at, argv, envp) : posix_spawn(&pid, path, &fa, at, argv, envp);
    posix_spawn_file_actions_destroy(&fa);
    *err = rc;
    return rc == 0 ? pid : -1;
}

/* Wait for a child at most ms; returns its status code (exit or 128+signal), or -1 if it has not ended. */
static int wait_ms(pid_t pid, unsigned ms)
{
    int st = 0;

    for (unsigned i = 0; i <= ms; i += 10) {
        pid_t w = waitpid(pid, &st, WNOHANG);

        if (w == pid) {
            return WIFEXITED(st) ? WEXITSTATUS(st) : 128 + WTERMSIG(st);
        }
        if (w < 0) {
            return -2;
        }
        sleep_ms(10);
    }
    return -1;
}

static void run_pidin(void)
{
    char *const argv[] = { "pidin", NULL };
    pid_t p;
    int err;

    p = spawn_io("pidin", 1, argv, environ, NULL, NULL, &err);
    if (p < 0) {
        printf("PIDIN spawn_errno=%d\n", err);
    } else {
        printf("PIDIN exit=%d\n", wait_ms(p, 10000));
    }
    fflush(stdout);
}

/* The controller's pid: the one process whose parent is the runner and whose path ends in /<base>; 0 if none yet,
 * -1 if more than one. Distinct pids are counted: the pidin page does not say whether a format of process codes only
 * prints one line per process or one per thread, and reference has threads. */
static pid_t find_ctl(pid_t runner, const char *base)
{
    char rp[16], pidin_out[64];
    char *const argv[] = { "pidin", "-P", rp, "-f", "aen", NULL };
    FILE *f;
    char line[512];
    pid_t found = 0, p;
    int err, n = 0;

    snprintf(rp, sizeof rp, "%d", (int)runner);
    snprintf(pidin_out, sizeof pidin_out, OUT "/e3_pidin.txt");
    p = spawn_io("pidin", 1, argv, environ, pidin_out, NULL, &err);
    if (p < 0 || wait_ms(p, 2000) != 0) {
        return 0;
    }
    f = fopen(pidin_out, "r");
    if (f == NULL) {
        return 0;
    }
    while (fgets(line, sizeof line, f) != NULL) {
        int a, e;
        char path[400];
        const char *slash;

        if (sscanf(line, "%d %d %399s", &a, &e, path) != 3 || e != (int)runner) {
            continue;
        }
        slash = strrchr(path, '/');
        if (strcmp(slash != NULL ? slash + 1 : path, base) == 0 && (pid_t)a != found) {
            found = (pid_t)a;
            n++;
        }
    }
    fclose(f);
    return n == 1 ? found : n > 1 ? -1 : 0;
}

/* The launcher pids whose records (out/e3_launch.<pid>.txt) exist now. */
static int launch_pids(pid_t *pids, int max)
{
    DIR *d = opendir(OUT);
    struct dirent *de;
    int n = 0;

    if (d == NULL) {
        return 0;
    }
    while ((de = readdir(d)) != NULL && n < max) {
        int pid;
        char tail[8];

        if (sscanf(de->d_name, "e3_launch.%d.%7s", &pid, tail) == 2 && strcmp(tail, "txt") == 0 && pid > 0) {
            pids[n++] = (pid_t)pid;
        }
    }
    closedir(d);
    return n;
}

static void ham_view(const char *path, const char *entity, const char *when, const pid_t *pids, int npids)
{
    FILE *out = fopen(path, "a");
    char p[160];

    if (out == NULL) {
        return;
    }
    fprintf(out, "HAMVIEW when=%s mono_ns=%llu\n", when, (unsigned long long)mono_ns());
    copy_into(out, "/proc/ham/.info");
    snprintf(p, sizeof p, "/proc/ham/%s/.info", entity);
    copy_into(out, p);
    snprintf(p, sizeof p, "/proc/ham/%s/death/.info", entity);
    copy_into(out, p);
    for (int i = 0; i < npids; i++) {
        pid_t g, s;
        int ge, se, alive;

        errno = 0;
        g = getpgid(pids[i]);
        ge = g < 0 ? errno : 0;
        errno = 0;
        s = getsid(pids[i]);
        se = s < 0 ? errno : 0;
        alive = kill(pids[i], 0) == 0;
        fprintf(out, "GROUP when=%s pid=%d alive=%d pgid=%d pgid_errno=%d sid=%d sid_errno=%d\n", when, (int)pids[i],
                alive, (int)g, ge, (int)s, se);
    }
    fclose(out);
}

static __typeof__(&secpol_posix_spawnattr_settypeid) p_settypeid;

int main(int argc, char **argv)
{
    char *hamargv[8];
    char entity[48], path[200];
    posix_spawnattr_t at;
    pid_t hp;
    int rc = 0, err, starter = -1, ham_ok = 0, tid_rc = -2;
    uint64_t t0;
    void *lib;

    if (argc != 3 || read_rows(argv[1]) != 0) {
        fprintf(stderr, "e3_rows: usage: e3_rows ROWS_FILE CONF_FILE\n");
        return 2;
    }
    unsetenv("LD_LIBRARY_PATH");   /* only this program needs libham; nothing it starts inherits the path */
    mkdir(OUT, 0700);
    printf("=== CRASHLAB BEGIN e3_rows\n");
    if (read_conf(argv[2]) != 0) {
        printf("=== CRASHLAB END e3_rows rc=2\n");
        return 2;
    }

    /* HAM, once */
    lib = dlopen("libsecpol.so.1", RTLD_NOW);
    if (lib != NULL) {
        p_settypeid = (__typeof__(p_settypeid))dlsym(lib, "secpol_posix_spawnattr_settypeid");
    }
    posix_spawnattr_init(&at);
    if (p_settypeid != NULL) {
        tid_rc = p_settypeid(NULL, &at, "ham", 0);
    }
    hamargv[0] = "ham";
    hamargv[1] = "-V";
    hamargv[2] = cf.ham_verbosity;
    hamargv[3] = "-f";
    hamargv[4] = cf.ham_log;
    hamargv[5] = "-s";
    hamargv[6] = cf.ham_launcher;
    hamargv[7] = NULL;
    unlink(cf.ham_log);
    t0 = mono_ns();
    hp = spawn_io(D "/bin/ham", 0, hamargv, environ, OUT "/ham.stdio.txt", &at, &err);
    posix_spawnattr_destroy(&at);
    if (hp > 0) {
        starter = wait_ms(hp, 5000);
    }
    {
        unsigned waited = 0;
        int info = 0;

        while (!(info = access("/proc/ham/.info", F_OK) == 0) && waited < 5000) {
            sleep_ms(20);
            waited += 20;
        }
        ham_ok = hp > 0 && info;
        printf("HAM spawn_errno=%d settypeid_rc=%d libsecpol=%d starter_pid=%d starter_exit=%d proc_ham_info=%d "
               "ms=%llu args=%s %s %s %s %s %s\n", hp > 0 ? 0 : err, tid_rc, lib != NULL, (int)hp, starter, info,
               (unsigned long long)((mono_ns() - t0) / 1000000ULL), hamargv[1], hamargv[2], hamargv[3], hamargv[4],
               hamargv[5], hamargv[6]);
    }
    fflush(stdout);
    print_file("/proc/ham/.info");
    run_pidin();

    for (int i = 0; i < nrows; i++) {
        struct row *r = &rows[i];
        char scn[160], tout[160], nstr[16], view[160];
        const char *base = strrchr(cf.restart_line, '/') + 1;
        pid_t rp, ctl = 0, pids[PIDS_MAX];
        int npids = 0, st = 0, tries = 0, calls_ok = 1, seen = 0, killed = 0;
        uint64_t f0, seen_ns = 0, armed = 0;
        ham_entity_t *eh = NULL;
        ham_condition_t *ch = NULL;
        ham_action_t *ah = NULL;

        snprintf(entity, sizeof entity, "%.8s%.24s", cf.entity_prefix, r->label);
        snprintf(scn, sizeof scn, D "/fixtures/%s", r->scn);
        snprintf(tout, sizeof tout, OUT "/runner.%.24s.trace", r->label);
        snprintf(nstr, sizeof nstr, "%lu", r->n);
        snprintf(view, sizeof view, OUT "/hamstate.%.24s.txt", r->label);
        unlink(view);
        fflush(stdout);
        rp = fork();
        if (rp == 0) {
            int ofd = open(tout, O_WRONLY | O_CREAT | O_TRUNC, 0644);
            int nul = open("/dev/null", O_RDONLY);

            if (ofd < 0 || nul < 0 || dup2(nul, 0) != 0 || dup2(ofd, 1) != 1) {
                _exit(127);
            }
            execl(D "/bin/runner", "runner", "--simd", D "/bin/simd", "--controller", cf.restart_line, "--scenario",
                  scn, "--label", r->label, "--out", OUT, "--fault", "F2", "--at-tick", nstr, (char *)NULL);
            _exit(127);
        }
        /* 2. the controller's pid */
        f0 = mono_ns();
        while (rp > 0 && ctl == 0 && mono_ns() - f0 < 1000000000ULL) {
            tries++;
            ctl = find_ctl(rp, base);
            if (ctl == 0) {
                sleep_ms(20);
            }
        }
        printf("FIND row=%s runner_pid=%d tries=%d ms=%llu ctl_pid=%d\n", r->label, (int)rp, tries,
               (unsigned long long)((mono_ns() - f0) / 1000000ULL), (int)ctl);
        fflush(stdout);
        /* 3. the libham calls (plan Q-P1) */
        if (ctl > 0) {
            errno = 0;
            eh = ham_attach(entity, 0, ctl, NULL, 0);
            printf("HAMCALL row=%s call=ham_attach entity=%s pid=%d ok=%d errno=%d\n", r->label, entity, (int)ctl,
                   eh != NULL, eh != NULL ? 0 : errno);
            calls_ok &= eh != NULL;
            errno = 0;
            err = ham_connect(0);
            printf("HAMCALL row=%s call=ham_connect rc=%d errno=%d\n", r->label, err, err == 0 ? 0 : errno);
            calls_ok &= err == 0;
            if (eh != NULL) {
                errno = 0;
                ch = ham_condition(eh, CONDDEATH, cf.condition, 0);
                printf("HAMCALL row=%s call=ham_condition type=CONDDEATH name=%s ok=%d errno=%d\n", r->label,
                       cf.condition, ch != NULL, ch != NULL ? 0 : errno);
            }
            calls_ok &= ch != NULL;
            if (ch != NULL) {
                errno = 0;
                ah = ham_action_restart(ch, "restart", cf.restart_line, 0);
                printf("HAMCALL row=%s call=ham_action_restart name=restart line=%s flags=0 ok=%d errno=%d\n", r->label,
                       cf.restart_line, ah != NULL, ah != NULL ? 0 : errno);
            }
            calls_ok &= ah != NULL;
            errno = 0;
            err = ham_disconnect(0);
            printf("HAMCALL row=%s call=ham_disconnect rc=%d errno=%d\n", r->label, err, err == 0 ? 0 : errno);
            calls_ok &= err == 0;
            if (ah != NULL) {
                ham_action_handle_free(ah);
            }
            if (ch != NULL) {
                ham_condition_handle_free(ch);
            }
            if (eh != NULL) {
                ham_entity_handle_free(eh);
            }
            armed = mono_ns();
        } else {
            calls_ok = 0;
        }
        printf("ARMED row=%s calls_ok=%d armed_ns=%llu\n", r->label, calls_ok, (unsigned long long)armed);
        fflush(stdout);
        /* 4. the runner's run; the first launcher record seen, and HAM's view 300 ms later */
        r->runner_rc = -1;
        while (rp > 0) {
            pid_t w = waitpid(rp, &st, WNOHANG);

            if (w == rp) {
                r->runner_rc = WIFEXITED(st) ? WEXITSTATUS(st) : 128 + WTERMSIG(st);
                break;
            }
            if (w < 0) {
                break;
            }
            if (!seen) {
                npids = launch_pids(pids, PIDS_MAX);
                if (npids > 0) {
                    seen = 1;
                    seen_ns = mono_ns();
                }
            } else if (seen == 1 && mono_ns() - seen_ns >= 300000000ULL) {
                npids = launch_pids(pids, PIDS_MAX);
                ham_view(view, entity, "restart", pids, npids);
                seen = 2;
            }
            sleep_ms(50);
        }
        /* 5. after the runner */
        npids = launch_pids(pids, PIDS_MAX);
        ham_view(view, entity, "end", pids, npids);
        for (int k = 0; k < npids; k++) {
            char from[160], to[160];

            if (kill(pids[k], 0) == 0 && kill(pids[k], SIGKILL) == 0) {
                killed++;
                printf("LEFTOVER row=%s pid=%d killed=1\n", r->label, (int)pids[k]);
            }
            snprintf(from, sizeof from, OUT "/e3_launch.%d.txt", (int)pids[k]);
            snprintf(to, sizeof to, OUT "/launch.%.24s.%d.txt", r->label, (int)pids[k]);
            rename(from, to);
        }
        printf("ROWEND row=%s N=%lu runner_rc=%d ctl_pid=%d launch_records=%d first_seen_ns=%llu leftover_killed=%d\n",
               r->label, r->n, r->runner_rc, (int)ctl, npids, (unsigned long long)seen_ns, killed);
        fflush(stdout);
        if (r->runner_rc != 0) {
            rc = 1;
        }
    }

    /* HAM stopped */
    {
        char *const cargv[] = { "hamctrl", "-stop", NULL };
        char *const cenv[] = { "LD_LIBRARY_PATH=" D "/lib", NULL };
        pid_t cp = spawn_io(D "/bin/hamctrl", 0, cargv, cenv, OUT "/hamctrl.txt", NULL, &err);
        int crc = cp > 0 ? wait_ms(cp, 10000) : -3;
        unsigned waited = 0;

        while (access("/proc/ham/.info", F_OK) == 0 && waited < 5000) {
            sleep_ms(20);
            waited += 20;
        }
        printf("HAMSTOP spawn_errno=%d exit=%d proc_ham_info_after=%d ms=%u\n", cp > 0 ? 0 : err, crc,
               access("/proc/ham/.info", F_OK) == 0, waited);
    }
    run_pidin();
    if (!ham_ok) {
        rc = 1;
    }
    printf("=== CRASHLAB END e3_rows rc=%d\n", rc);
    fflush(stdout);

    for (int i = 0; i < nrows; i++) {
        DIR *d;
        struct dirent *de;
        char prefix[40];

        snprintf(path, sizeof path, OUT "/runner.%.24s.trace", rows[i].label);
        print_file(path);
        snprintf(path, sizeof path, OUT "/simd.%.24s.trace", rows[i].label);
        print_file(path);
        printf("=== CRASHLAB BEGIN e3_launch.%s\n", rows[i].label);
        snprintf(prefix, sizeof prefix, "launch.%.24s.", rows[i].label);
        d = opendir(OUT);
        while (d != NULL && (de = readdir(d)) != NULL) {
            if (strncmp(de->d_name, prefix, strlen(prefix)) == 0) {
                snprintf(path, sizeof path, OUT "/%s", de->d_name);
                print_file(path);
            }
        }
        if (d != NULL) {
            closedir(d);
        }
        printf("=== CRASHLAB END e3_launch.%s rc=0\n", rows[i].label);
        printf("=== CRASHLAB BEGIN e3_hamstate.%s\n", rows[i].label);
        fflush(stdout);
        snprintf(path, sizeof path, OUT "/hamstate.%.24s.txt", rows[i].label);
        print_file(path);
        printf("=== CRASHLAB END e3_hamstate.%s rc=0\n", rows[i].label);
        fflush(stdout);
    }
    printf("=== CRASHLAB BEGIN e3_ham_log\n");
    fflush(stdout);
    {
        long long b = print_file(cf.ham_log);

        printf("\nHAMLOG bytes=%lld\n", b);
    }
    printf("=== CRASHLAB END e3_ham_log rc=0\n");
    printf("=== CRASHLAB BEGIN e3_ham_stdio\n");
    fflush(stdout);
    print_file(OUT "/ham.stdio.txt");
    printf("=== CRASHLAB END e3_ham_stdio rc=0\n");
    printf("=== CRASHLAB BEGIN e3_hamctrl\n");
    fflush(stdout);
    print_file(OUT "/hamctrl.txt");
    printf("=== CRASHLAB END e3_hamctrl rc=0\n");
    fflush(stdout);
    return rc;
}
