/*
 * ham_setup (T-07b, R328 item 4, R346 Q-D1; docs/evidence/T-07b/stop-3-design.md sections (b), (c) and (e)): HAM's
 * set-up in the lab image, written for the lab from the steps of E3's scratch driver
 * (docs/evidence/T-07b/e3/e3_rows.c). It runs as root in `default`, as E3's driver made the calls. Four verbs:
 *
 *   ham_setup start                once per boot, before the boot's first F8 row (the row driver runs it)
 *   ham_setup attach LABEL PID     per F8 row, by the runner, after the controller's spawn and before the arm
 *   ham_setup detach LABEL         per F8 row, by the runner, after the run and before the cleanup's signals
 *   ham_setup stop                 once per boot, after the boot's last F8 row
 *
 * Every verb first reads LAB_HAM_CONF with ham_conf.h (a file that does not parse is refused: exit 2).
 *   - start: refuses when HAM already runs (/proc/ham exists). Spawns HAM_BIN -V <ham_verbosity> -f <ham_log>
 *     -s <ham_launcher> as root with the type tag "ham" (libsecpol's settypeid, P1), stdin /dev/null, its output in
 *     ham.stdio.txt in launch_records' folder; lab_spawn.h's checks apply to that spawn. Waits at most 5 s for HAM's
 *     starter (HAM daemonizes) and at most 5 s for /proc/ham/.info, and reads HAM's pid from its "Ham Pid" line. Prints
 *     HAMSTART conf_sha256= ham_sha256= libham_sha256= pid= ms= result=<OK|step> (one line).
 *   - attach: ham_attach(<entity>, 0, PID, NULL, 0), ham_connect(0), ham_condition(eh, CONDDEATH, "death", 0),
 *     ham_action_restart(ch, "restart", <restart_line>, 0), ham_disconnect(0), then frees the handles (E3's calls in
 *     E3's order; R340's five HAMCALL lines). <entity> is <entity_prefix><LABEL>.
 *   - detach: ham_detach_name(0, <entity>, 0), so HAM restarts nothing after the run and the name is free again.
 *   - stop: runs HAMCTL_BIN -stop with LD_LIBRARY_PATH=HAM_DIR for that child only, then waits at most 5 s for HAM's
 *     pid (read before the stop) to be gone and /proc/ham/.info with it. Prints HAMSTOP rc= ham_gone=<0|1>.
 * Each libham call prints HAMCALL <call> rc=<n> errno=<n> (rc 0 or -1 for a call that returns a handle).
 *
 * libham is loaded by its full path with dlopen (the Makefile's compile line links no library per program);
 * <ha/ham.h> gives its types and CONDDEATH. ham_setup never restarts anything, never signals the controller and never
 * opens a plant device. Exit status: 0 every step done; 1 a call or step failed (its line says which); 2 refused
 * (usage, the configuration, HAM already running, or a spawn that lab_spawn.h's checks refused).
 */
#include <dlfcn.h>
#include <errno.h>
#include <fcntl.h>
#include <signal.h>
#include <spawn.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/types.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>

#include <ha/ham.h>
#include <secpol/secpol.h>

#include "ham_conf.h"
#include "lab_spawn.h"
#include "run_faults.h"
#include "sim_sha256.h"

#define HAM_DIR "/data/crashlab/ham"
#define HAM_BIN HAM_DIR "/ham"
#define HAMCTL_BIN HAM_DIR "/hamctrl"
#define LIBHAM HAM_DIR "/libham.so.2"
#define HAM_INFO "/proc/ham/.info"
#define HAM_TYPE "ham"
#define WAIT_MS 5000u
#define MAX_BIN (16u * 1024u * 1024u)

extern char **environ;

static struct ham_conf conf;
static char conf_hex[65];

typedef ham_entity_t *(*attach_fn)(const char *, int, pid_t, const char *, unsigned);
typedef int (*flags_fn)(unsigned);
typedef ham_condition_t *(*condition_fn)(ham_entity_t *, int, const char *, unsigned);
typedef ham_action_t *(*restart_fn)(ham_condition_t *, const char *, const char *, unsigned);
typedef int (*detach_name_fn)(int, const char *, unsigned);
typedef int (*entity_free_fn)(ham_entity_t *);
typedef int (*condition_free_fn)(ham_condition_t *);
typedef int (*action_free_fn)(ham_action_t *);
typedef int (*settypeid_fn)(secpol_file_t *, posix_spawnattr_t *, const char *, unsigned);

static int usage(const char *why)
{
    fprintf(stderr, "ham_setup: %s\nusage: ham_setup start | attach LABEL PID | detach LABEL | stop\n", why);
    return 2;
}

static uint64_t mono_ms(void)
{
    struct timespec ts;

    clock_gettime(CLOCK_MONOTONIC, &ts);
    return (uint64_t)ts.tv_sec * 1000u + (uint64_t)ts.tv_nsec / 1000000u;
}

static void nap_ms(unsigned ms)
{
    struct timespec ts = { 0, (long)ms * 1000000L };

    while (nanosleep(&ts, &ts) == -1 && errno == EINTR) {
    }
}

/* The SHA-256 of a whole file (at most cap bytes) into hex; -1 when it cannot be read or is longer. */
static int hash_path(const char *path, size_t cap, char hex[65])
{
    FILE *f = fopen(path, "rb");
    char *b;
    size_t n;

    if (f == NULL) {
        return -1;
    }
    b = malloc(cap + 1);
    if (b == NULL) {
        fclose(f);
        return -1;
    }
    n = fread(b, 1, cap + 1, f);
    if (ferror(f) || n > cap) {
        fclose(f);
        free(b);
        return -1;
    }
    fclose(f);
    sim_sha256_hex(b, n, hex);
    free(b);
    return 0;
}

/* LAB_HAM_CONF read, hashed and parsed into conf; 0, or exit status 2 with the reason on stderr. */
static int read_conf(void)
{
    static char text[4097];
    char why[200];
    FILE *f = fopen(LAB_HAM_CONF, "rb");
    size_t n;

    if (f == NULL) {
        return usage("cannot read " LAB_HAM_CONF);
    }
    n = fread(text, 1, sizeof text, f);
    if (ferror(f) || n == sizeof text) {
        fclose(f);
        return usage("cannot read " LAB_HAM_CONF " (or it is over 4096 bytes)");
    }
    fclose(f);
    sim_sha256_hex(text, n, conf_hex);
    if (ham_conf_parse(text, n, &conf, why, sizeof why) != 0) {
        return usage(why);
    }
    return 0;
}

/* The runner's label rule: 1-24 letters, digits or '-'. */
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

/* HAM's pid from the "Ham Pid" line of HAM_INFO ("Ham Pid", spaces, ": ", 1-9 digits, the line's end); -1 if none. */
static pid_t ham_pid(void)
{
    char line[256];
    FILE *f = fopen(HAM_INFO, "r");
    pid_t pid = -1;

    if (f == NULL) {
        return -1;
    }
    while (pid < 0 && fgets(line, sizeof line, f) != NULL) {
        size_t i = 7;
        size_t n;
        unsigned v;

        if (strncmp(line, "Ham Pid", 7) != 0) {
            continue;
        }
        while (line[i] == ' ') {
            i++;
        }
        if (i == 7 || line[i] != ':' || line[i + 1] != ' ') {
            continue;
        }
        n = strcspn(line + i + 2, "\r\n");
        if (rf_number(line + i + 2, n, &v) && v > 1u) {
            pid = (pid_t)v;
        }
    }
    fclose(f);
    return pid;
}

/* Spawn path with argv and envp, stdin /dev/null, stdout and stderr on out_fd; with a type tag when type is not
 * NULL. lab_spawn.h's checks: each setter's return, then every attribute read back. 0, -1 when posix_spawn failed
 * (its errno), -3 when the checks refused the spawn (the attribute named on stderr). */
static int spawn_checked(pid_t *pid, const char *path, char *const argv[], char *const envp[], int out_fd,
                         const char *type, const struct lab_policy *pol, settypeid_fn settype)
{
    posix_spawn_file_actions_t fa;
    posix_spawnattr_t at;
    struct lab_spawn_want want;
    const char *bad = NULL;
    int r;

    if (posix_spawn_file_actions_init(&fa) != 0) {
        return -1;
    }
    if (posix_spawnattr_init(&at) != 0) {
        posix_spawn_file_actions_destroy(&fa);
        return -1;
    }
    if (posix_spawn_file_actions_addopen(&fa, 0, "/dev/null", O_RDONLY, 0) != 0 ||
        posix_spawn_file_actions_adddup2(&fa, out_fd, 1) != 0 ||
        posix_spawn_file_actions_adddup2(&fa, out_fd, 2) != 0) {
        bad = "file_actions";
    }
    if (type != NULL && bad == NULL) {
        if (settype == NULL) {
            bad = pol->enforced ? "settypeid_missing" : NULL;   /* no policy enforced: the type is not required */
        } else if (settype(NULL, &at, type, 0) != 0) {
            bad = "settypeid";
        }
    }
    memset(&want, 0, sizeof want);
    want.type_wanted = type != NULL;
    want.type_name = type;   /* T-11 (R352 D) */
    want.enforced = pol->enforced;
    if (bad == NULL && lab_spawn_readback(&at, &want, &bad) != 0) {
        fprintf(stderr, "ham_setup: spawn attribute %s does not read back as set\n", bad);
    }
    if (bad != NULL) {
        fprintf(stderr, "ham_setup: spawn_refused path=%s attribute=%s (R333 F1)\n", path, bad);
        posix_spawn_file_actions_destroy(&fa);
        posix_spawnattr_destroy(&at);
        return -3;
    }
    fflush(stdout);
    r = posix_spawn(pid, path, &fa, &at, argv, envp);
    posix_spawn_file_actions_destroy(&fa);
    posix_spawnattr_destroy(&at);
    if (r != 0) {
        errno = r;
        return -1;
    }
    return 0;
}

/* Wait at most WAIT_MS for pid; its exit status, 128 + its signal, or -1 when it has not ended (then killed). */
static int wait_child(pid_t pid)
{
    int st = 0;
    uint64_t t0 = mono_ms();

    while (mono_ms() - t0 <= WAIT_MS) {
        pid_t w = waitpid(pid, &st, WNOHANG);

        if (w == pid) {
            return WIFEXITED(st) ? WEXITSTATUS(st) : 128 + WTERMSIG(st);
        }
        if (w < 0) {
            return -1;
        }
        nap_ms(10);
    }
    kill(pid, SIGKILL);
    waitpid(pid, &st, 0);
    return -1;
}

static int verb_start(void)
{
    char ham_hex[65] = "none";
    char lib_hex[65] = "none";
    char verb[4];
    char *const hargv[] = { "ham", "-V", verb, "-f", conf.ham_log, "-s", conf.ham_launcher, NULL };
    char stdio_path[sizeof conf.launch_records + 16];
    struct lab_policy pol;
    void *sp_lib;
    settypeid_fn settype = NULL;
    const char *result = "OK";
    pid_t starter = -1;
    pid_t hp = -1;
    uint64_t t0 = mono_ms();
    int fd, sc, src;

    if (access("/proc/ham", F_OK) == 0) {
        fprintf(stderr, "ham_setup: HAM already runs (/proc/ham exists)\n");
        return 2;
    }
    snprintf(verb, sizeof verb, "%d", conf.ham_verbosity);
    if (hash_path(HAM_BIN, MAX_BIN, ham_hex) != 0) {
        result = "ham_unreadable";
    } else if (hash_path(LIBHAM, MAX_BIN, lib_hex) != 0) {
        result = "libham_unreadable";
    }
    lab_policy_decide(&pol);
    sp_lib = dlopen("libsecpol.so.1", RTLD_NOW);
    if (sp_lib != NULL) {
        settype = (settypeid_fn)dlsym(sp_lib, "secpol_posix_spawnattr_settypeid");
    }
    if (strcmp(result, "OK") == 0) {
        snprintf(stdio_path, sizeof stdio_path, "%s/ham.stdio.txt", conf.launch_records);
        fd = open(stdio_path, O_WRONLY | O_CREAT | O_TRUNC | O_CLOEXEC, 0644);
        if (fd < 0) {
            result = "stdio_open";
        } else {
            sc = spawn_checked(&starter, HAM_BIN, hargv, environ, fd, HAM_TYPE, &pol, settype);
            close(fd);
            if (sc == -3) {
                printf("HAMSTART conf_sha256=%s ham_sha256=%s libham_sha256=%s pid=none ms=%llu result=spawn_refused\n",
                       conf_hex, ham_hex, lib_hex, (unsigned long long)(mono_ms() - t0));
                return 2;
            }
            if (sc != 0) {
                result = "spawn";
            }
        }
    }
    if (strcmp(result, "OK") == 0) {
        src = wait_child(starter);   /* HAM daemonizes: its starter exits */
        if (src != 0) {
            result = src < 0 ? "starter_wait" : "starter_exit";
        }
    }
    if (strcmp(result, "OK") == 0) {
        uint64_t t1 = mono_ms();

        while ((hp = ham_pid()) < 0 && mono_ms() - t1 <= WAIT_MS) {
            nap_ms(20);
        }
        if (hp < 0) {
            result = "ham_info";
        }
    }
    if (hp > 0) {
        printf("HAMSTART conf_sha256=%s ham_sha256=%s libham_sha256=%s pid=%d ms=%llu result=%s\n", conf_hex, ham_hex,
               lib_hex, (int)hp, (unsigned long long)(mono_ms() - t0), result);
    } else {
        printf("HAMSTART conf_sha256=%s ham_sha256=%s libham_sha256=%s pid=none ms=%llu result=%s\n", conf_hex,
               ham_hex, lib_hex, (unsigned long long)(mono_ms() - t0), result);
    }
    printf("POLICY ");
    lab_policy_print(stdout, &pol);
    printf("\n");
    return strcmp(result, "OK") == 0 ? 0 : 1;
}

static void call_line(const char *call, int ok)
{
    int e = errno;

    printf("HAMCALL %s rc=%d errno=%d\n", call, ok ? 0 : -1, ok ? 0 : e);
}

static int verb_attach(const char *entity, pid_t pid)
{
    void *lib = dlopen(LIBHAM, RTLD_NOW);
    attach_fn f_attach;
    flags_fn f_connect, f_disconnect;
    condition_fn f_condition;
    restart_fn f_restart;
    entity_free_fn f_efree;
    condition_free_fn f_cfree;
    action_free_fn f_afree;
    ham_entity_t *eh = NULL;
    ham_condition_t *ch = NULL;
    ham_action_t *ah = NULL;
    int ok = 1, r;

    if (lib == NULL) {
        printf("HAMCALL dlopen rc=-1 errno=0\n");
        return 1;
    }
    f_attach = (attach_fn)dlsym(lib, "ham_attach");
    f_connect = (flags_fn)dlsym(lib, "ham_connect");
    f_condition = (condition_fn)dlsym(lib, "ham_condition");
    f_restart = (restart_fn)dlsym(lib, "ham_action_restart");
    f_disconnect = (flags_fn)dlsym(lib, "ham_disconnect");
    f_efree = (entity_free_fn)dlsym(lib, "ham_entity_handle_free");
    f_cfree = (condition_free_fn)dlsym(lib, "ham_condition_handle_free");
    f_afree = (action_free_fn)dlsym(lib, "ham_action_handle_free");
    if (f_attach == NULL || f_connect == NULL || f_condition == NULL || f_restart == NULL || f_disconnect == NULL ||
        f_efree == NULL || f_cfree == NULL || f_afree == NULL) {
        printf("HAMCALL dlsym rc=-1 errno=0\n");
        return 1;
    }
    errno = 0;
    eh = f_attach(entity, 0, pid, NULL, 0);
    call_line("ham_attach", eh != NULL);
    ok = ok && eh != NULL;
    errno = 0;
    r = f_connect(0);
    call_line("ham_connect", r == 0);
    ok = ok && r == 0;
    if (eh != NULL) {
        errno = 0;
        ch = f_condition(eh, CONDDEATH, "death", 0);
        call_line("ham_condition", ch != NULL);
    }
    ok = ok && ch != NULL;
    if (ch != NULL) {
        errno = 0;
        ah = f_restart(ch, "restart", conf.restart_line, 0);
        call_line("ham_action_restart", ah != NULL);
    }
    ok = ok && ah != NULL;
    errno = 0;
    r = f_disconnect(0);
    call_line("ham_disconnect", r == 0);
    ok = ok && r == 0;
    if (ah != NULL) {
        f_afree(ah);
    }
    if (ch != NULL) {
        f_cfree(ch);
    }
    if (eh != NULL) {
        f_efree(eh);
    }
    return ok ? 0 : 1;
}

static int verb_detach(const char *entity)
{
    void *lib = dlopen(LIBHAM, RTLD_NOW);
    detach_name_fn f_detach;
    int r;

    if (lib == NULL) {
        printf("HAMCALL dlopen rc=-1 errno=0\n");
        return 1;
    }
    f_detach = (detach_name_fn)dlsym(lib, "ham_detach_name");
    if (f_detach == NULL) {
        printf("HAMCALL dlsym rc=-1 errno=0\n");
        return 1;
    }
    errno = 0;
    r = f_detach(0, entity, 0);
    call_line("ham_detach_name", r == 0);
    return r == 0 ? 0 : 1;
}

static int verb_stop(void)
{
    char *const cargv[] = { "hamctrl", "-stop", NULL };
    char *const cenv[] = { "LD_LIBRARY_PATH=" HAM_DIR, NULL };
    struct lab_policy pol;
    pid_t hp = ham_pid();
    pid_t cp = -1;
    int crc = -1, sc, gone = 0;
    uint64_t t0;

    lab_policy_decide(&pol);
    sc = spawn_checked(&cp, HAMCTL_BIN, cargv, cenv, 1, NULL, &pol, NULL);
    if (sc == -3) {
        printf("HAMSTOP rc=none ham_gone=0\n");
        return 2;
    }
    if (sc == 0) {
        crc = wait_child(cp);
    }
    t0 = mono_ms();
    while (!gone && mono_ms() - t0 <= WAIT_MS) {
        gone = access(HAM_INFO, F_OK) != 0 && (hp < 0 || (kill(hp, 0) == -1 && errno == ESRCH));
        if (!gone) {
            nap_ms(20);
        }
    }
    printf("HAMSTOP rc=%d ham_gone=%d\n", crc, gone);
    return crc == 0 && gone ? 0 : 1;
}

int main(int argc, char **argv)
{
    char entity[sizeof conf.entity_prefix + 25];
    unsigned v = 0;
    int r;

    if (argc < 2) {
        return usage("no verb");
    }
    if (!((strcmp(argv[1], "start") == 0 && argc == 2) || (strcmp(argv[1], "stop") == 0 && argc == 2) ||
          (strcmp(argv[1], "attach") == 0 && argc == 4) || (strcmp(argv[1], "detach") == 0 && argc == 3))) {
        return usage("unknown verb or wrong number of arguments");
    }
    r = read_conf();
    if (r != 0) {
        return r;
    }
    if (strcmp(argv[1], "start") == 0) {
        return verb_start();
    }
    if (strcmp(argv[1], "stop") == 0) {
        return verb_stop();
    }
    if (!label_ok(argv[2])) {
        return usage("LABEL is not 1-24 letters, digits or '-'");
    }
    snprintf(entity, sizeof entity, "%s%s", conf.entity_prefix, argv[2]);
    if (strcmp(argv[1], "detach") == 0) {
        return verb_detach(entity);
    }
    if (!rf_number(argv[3], strlen(argv[3]), &v) || v < 2u) {
        return usage("PID is not a number of 2 or more");
    }
    return verb_attach(entity, (pid_t)v);
}
