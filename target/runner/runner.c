/*
 * runner (T-03a, extended in T-03b): runs one scenario with one controller and at most one fault F2, F3 or F4, and
 * records how the processes ended. It writes no plant fact: simd records the plant (docs/trace-format.md). F2/F3 are
 * armed by the runner and delivered by simd at the stated tick (ruling R50; docs/device-contract.md, "Control").
 *
 *   runner --simd PATH --controller PATH --scenario FILE --label L --out DIR [--fault F2|F3|F4 --at-tick N] [-- ARG...]
 *   (T-07: and --hog PATH, before the "--", for a scenario that declares F7)
 *
 * Steps: hash the scenario, the controller and simd (the files it is about to run); start simd with its output in
 * DIR/simd.L.trace (stderr DIR/simd.L.err); wait for simd's devices by opening /dev/sim/ctl write-only and
 * close-on-exec (always, so nothing else can take it; R56), then open /dev/sim/log write-only, /dev/sim/motor
 * read-only (its status devctl gives the runner's tick records) and /dev/sim/lidar read-only;
 * start the controller in a new process group (pgid = its pid) and, when the lab image has them, under a dedicated
 * non-root user and a restricted security type (R86), its output in DIR/controller.L.txt, never printed (R50 Q16).
 *
 * T-03b faults (R85, R87):
 *   - F2/F3: write the arm to /dev/sim/ctl, as in T-03a.
 *   - F4: launch unapproved_client (a restricted type) once before the controller is spawned and waited for -- so
 *     no writer is held (writer_held=0) -- and again at tick N while the controller holds the writer (writer_held=1),
 *     deterministically giving both windows (R91 Q6). simd's policy refuses each open and records a DENIED line.
 * Then wait for simd to end its run; SIGKILL the controller's whole group and reap it; and (R87) have a helper drop to
 * the controller's dedicated user and kill(-1, SIGKILL), so a child that left the group is signalled too. A hard
 * wall-time timeout (ticks_total x 10 ms x 4 + 30 s) only ends a hung run (rc 3). The EXIT line reports group_gone
 * (no process of the controller's original group left, old meaning) and user_gone (R121: the helper ran as the user
 * and sent the signal, ANDed with escaped_gone when the controller named an escaped child; not evidence that no
 * process of the user is left). The section ("=== CRASHLAB BEGIN runner.L") goes to stdout.
 *
 * Exit codes: 0 the run finished (whatever the plant did), 1 a system call failed, 2 bad arguments, 3 the hard
 * timeout, 4 simd did not start or exited with rc != 0, 5 the arm was refused, 6 the controller's dedicated user could
 * not be resolved (R94 #2; not spawned), 7 a descriptor the controller would inherit could not be made close-on-exec
 * (T-04b R141 #1, finding F-3; not spawned). For 6 and 7 there is no SPAWN line, so the row is INCONCLUSIVE.
 * T-07b: 8 HAM's set-up failed on an F8 row (HAM not running, or `ham_setup attach` did not exit 0); 2 also for a
 * spawn that R333 F1's checks refused.
 *
 * T-04b R141 #1 (F-3): just before the controller's spawn, every open descriptor above 2 is marked close-on-exec and
 * read back (lab_fd.h, which cites the QNX 8.0 pages for ConnectServerInfo(), fcntl() and posix_spawn()). The
 * controller then starts with only the three the spawn's file actions give it. The runner's own descriptors at that
 * point (the controller's output file, /dev/sim/ctl and /dev/sim/motor) must be among those found, or the scan is not
 * credible. Any failure refuses the spawn (rc 7). Descriptors it had to mark are named on one stderr line.
 *
 * T-07 (card scopes 5 and 6; R326 items 5 and 6; R329): before anything starts the runner refuses a row that breaks
 * D7.2 (run_faults.h's rf_argv_faults) and reads the scenario's F7 keys itself (rf_read_f7; a repeated F7 key is F7
 * twice). For a scenario that declares F7 (and only then) --hog names the hog; the runner spawns it after the device
 * wait and before the controller, under its own security type (tag "hog", default__hog) and uid/gid 1001 (no passwd
 * entry, R329 Q-L5), never root, in its own process group, with SIGUSR1 and SIGTERM blocked and its stdout on
 * DIR/hog.L.txt, with --priority, --threads and --wall-ms. In its wait loop it sends SIGUSR1 (go) at the first poll that
 * reads a tick >= f7_at_tick and SIGTERM at the first that reads >= f7_at_tick + f7_ticks (none: when simd has ended);
 * --wall-ms is f7_ticks x 10 ms (to the end: the ticks left x 10 ms) when the hog's priority is above the runner's 35
 * (nothing else can stop it then, R329 Q-L3), and that plus 2000 ms below it. After simd ends the hog is reaped (a
 * SIGTERM, at most 5 s, then SIGKILL to its group, recorded). One HOG line in the runner section records it.
 *
 * T-07b (R328 items 3-5, R333 F1, R346; docs/evidence/T-07b/stop-3-design.md sections (b) and (e)):
 *   - F8, the controller killed for HAM to restart. The runner reads the scenario's f8_at_tick (rf_read_f8) and refuses
 *     F8 with --fault F2 or F3 (rf_f8_alone, D7.2), before anything starts. On an F8 row it also reads and hashes
 *     LAB_HAM_CONF (ham_conf.h) and refuses a file that does not parse, a restart_line that is not --controller, and
 *     controller arguments (HAM restarts the restart line alone): exit 2. With HAM not running (no LAB_HAM_INFO) it
 *     exits 8 before anything starts. After the controller's spawn it lists the launcher's records, runs
 *     `ham_setup attach <label> <pid>` (at most 5 s; anything but exit 0 is rc 8, no arm), then arms F8 at
 *     f8_at_tick (simd sends SIGKILL to the group and records FAULT F8). After the run, before the cleanup's signals,
 *     it runs `ham_setup detach <label>` (HAM restarts nothing after the run), lists the records again, and SIGKILLs
 *     each controller HAM restarted (a new record names its pid; HAM's group and session, which the group kill
 *     misses); after reap_user it confirms each gone (kill(pid, 0), ESRCH), and user_gone needs that too. In an
 *     overflow (a listing over LAUNCH_MAX) it signals no pid taken from a record and confirms none (T-11, R367;
 *     restarted_pid=overflow, exit 9). A HAM line
 *     (after ARM) and two EXIT fields record it, on F8 rows only; every other row's section is as before.
 *   - R333 F1 (lab_spawn.h): every spawn checks the return of each setter on a free line, then reads every attribute
 *     back and refuses the spawn when one differs (the setter lines that mutants and source guards pin stay as they
 *     were and are checked by the read-back). Whether the image enforces a policy is decided once, before anything
 *     starts (lab_policy_decide); then a missing type setter exits 2 at once, and a restricted spawn whose type did
 *     not take is refused. A refused spawn exits 2, with no SPAWN or HOG line for it (the row is INCONCLUSIVE).
 *
 * QNX 8.0 documentation relied on: posix_spawn() (POSIX_SPAWN_SETPGROUP: a new group whose id is the child's pid;
 * POSIX_SPAWN_SETCRED: the child's uid/gid; FD_CLOEXEC descriptors are closed in the child), posix_spawnattr_setpgroup(),
 * posix_spawnattr_setcred(), secpol_posix_spawnattr_settypeid() (the child's security type), kill() (a pid below -1
 * signals a process group; pid -1 signals every process the caller may signal, used by the cleanup helper),
 * DCMD_PROC_INFO (the SPAWN line's diagnostic euid read only).
 */
#include <dirent.h>
#include <dlfcn.h>
#include <errno.h>
#include <fcntl.h>
#include <pthread.h>
#include <pwd.h>
#include <sched.h>
#include <secpol/secpol.h>
#include <signal.h>
#include <spawn.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/procfs.h>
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
#include "lab_fd.h"
#include "run_faults.h"
#include "run_launch.h"
#include "run_snapshot.h"
#include "ham_conf.h"
#include "lab_spawn.h"

/* T-03b isolation and F4 (R86, R85). The controller under test runs under a dedicated non-root user and a restricted
 * security type; the unapproved_client runs under its own restricted type. These names must match the policy
 * (target/secpol/) and the lab image (its --users and the derive_type rules). In an image without the user or a
 * policy the lookups fail and the runner spawns the controller as before (so the plain path still builds and runs). */
#define LAB_CTL_USER "ctl_user"          /* the controller's dedicated non-root user */
#define LAB_CTL_TYPE "ctl"               /* the controller's derived security type (derive_type ... ctl ctl_t) */
#define LAB_UNAPPROVED_TYPE "unapproved" /* the unapproved_client's derived type (derive_type ... unapproved ...) */
#define LAB_HOG_TYPE "hog"               /* T-07: the hog's derived type (derive_type default hog default__hog) */
#define LAB_HOG_UID 1001                 /* T-07 (R329 Q-L5): the hog's uid and gid; no passwd entry, never root */
#define LAB_HOG_GID 1001
#define HOG_MARGIN_MS 2000u              /* T-07: the hog's backstop beyond its span when the runner can stop it */
#define LAB_HAM_SETUP "/data/crashlab/bin/ham_setup"   /* T-07b: HAM's set-up program (section (c)) */
#define LAB_HAM_INFO "/proc/ham/.info"   /* T-07b: there while HAM runs */
#define LAUNCH_MAX 64                    /* T-07b: launcher records looked at in one listing */
#define HAM_SETUP_WAIT_NS 5000000000ULL  /* T-07b: 5 s for one ham_setup verb */

#define RUNNER_PRIO 35                  /* above the controllers (30), below simd (40) */
#define CHILD_PRIO 10                   /* both children start at the system default; each sets its own threads */
#define POLL_NS 10000000L               /* 10 ms */
#define DEVICE_WAIT_NS 5000000000ULL    /* 5 s for simd's devices to appear */
#define REAP_WAIT_NS 5000000000ULL      /* 5 s for the killed group to be reaped */
#define MAX_FILE (16u * 1024u * 1024u)

extern char **environ;

/* T-07b (R333 F1): whether the image enforces a policy, decided once in main before anything starts. */
static struct lab_policy lab_pol;

/* The controller's dedicated user, looked up once (R86, R87). uid is (uid_t)-1 when LAB_CTL_USER does not exist
 * (an image without it): the runner then spawns the controller as itself, as before. */
static uid_t ctl_uid = (uid_t)-1;
static gid_t ctl_gid = (gid_t)-1;

static int ctl_lookup_errno;   /* R94 #2: errno from getpwnam when the dedicated user is not resolvable (diagnostic) */

static void lookup_ctl_user(void)
{
    struct passwd *pw;

    errno = 0;
    pw = getpwnam(LAB_CTL_USER);
    if (pw != NULL) {
        ctl_uid = pw->pw_uid;
        ctl_gid = pw->pw_gid;
    } else {
        ctl_lookup_errno = errno;   /* 0 = the user simply was not found; otherwise the read failed */
    }
}

/* R86: secpol_posix_spawnattr_settypeid() is reached through dlopen (like simd and fc_secpol), so the Makefile needs
 * no link flag and a build without libsecpol still links. It is NULL in an image with no libsecpol; start_child then
 * spawns the controller with no type restriction (the plain path), as it does without a dedicated user. */
static __typeof__(&secpol_posix_spawnattr_settypeid) p_settypeid;

static void load_secpol(void)
{
    void *lib = dlopen("libsecpol.so.1", RTLD_NOW);

    if (lib != NULL) {
        p_settypeid = (__typeof__(p_settypeid))dlsym(lib, "secpol_posix_spawnattr_settypeid");
    }
}

/* R94 #2 / R96 #2: a /proc read of `pid`'s effective uid (diagnostic). (uid_t)-1 if it cannot be read -- which it is
 * in this image, so the authoritative uid check is simd's WRITER witness, not this. The errno of the open and the
 * devctl are recorded so the SPAWN line can show WHY it reads -1 (QNX 8.0 procfs(5): DCMD_PROC_INFO on /proc/<pid>/as).
 */
static int euid_open_errno;    /* R96 #2: errno from open("/proc/<pid>/as") on the last read_euid */
static int euid_devctl_errno;  /* R96 #2: errno (return) from devctl(DCMD_PROC_INFO) on the last read_euid */

static uid_t read_euid(pid_t pid)
{
    char path[64];
    procfs_info info;
    uid_t euid = (uid_t)-1;

    euid_open_errno = 0;
    euid_devctl_errno = 0;
    snprintf(path, sizeof path, "/proc/%d/as", (int)pid);
    /* Just after posix_spawn the child's /proc entry can lag a moment, so retry briefly (up to ~100 ms). The child is
     * long-lived (it idles or drives), so this races only its appearance, not its exit. */
    for (int tries = 0; tries < 100 && euid == (uid_t)-1; tries++) {
        int fd = open(path, O_RDONLY | O_CLOEXEC);

        if (fd >= 0) {
            int dr = devctl(fd, DCMD_PROC_INFO, &info, sizeof info, NULL);

            if (dr == EOK) {
                euid = info.euid;
            } else {
                euid_devctl_errno = dr;
            }
            close(fd);
        } else {
            euid_open_errno = errno;
        }
        if (euid == (uid_t)-1) {
            struct timespec ts = { 0, 1000000L };   /* 1 ms */

            nanosleep(&ts, NULL);
        }
    }
    return euid;
}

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
            "[--fault F2|F3|F4 --at-tick N] [--give-simd-pid 1] [-- ARG...]\n", why);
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

/* Spawn path with argv, in a new process group if new_group, stdout to out_fd and stderr to err_fd. When restricted
 * (R86), the child runs under the dedicated user (ctl_uid, when it exists) and the derived security type `type`
 * (no-op without a policy), so it cannot reach the lab's evidence. simd is never restricted. */
static int start_child(pid_t *pid, const char *path, char *const argv[], int out_fd, int err_fd, int new_group,
                       int restricted, const char *type)
{
    posix_spawn_file_actions_t fa;
    posix_spawnattr_t at;
    struct sched_param sp;
    /* R97 #1: a 32-bit flag word set with posix_spawnattr_setxflags(), NOT the 16-bit posix_spawnattr_setflags()
     * (spawn.h: it takes a `short`). POSIX_SPAWN_SETCRED is 0x00080000 and POSIX_SPAWN_SETTYPEID is 0x20000000 -- both
     * past bit 15 -- so setflags() would silently truncate them. This was the uid-drop bug: SETTYPEID survived because
     * secpol_posix_spawnattr_settypeid() uses setxflags() (so the type took), but SETCRED was dropped and the
     * controller kept the runner's root uid. QNX 8.0 SDP spawn.h: posix_spawnattr_setxflags()/getxflags(). */
    uint32_t flags = POSIX_SPAWN_SETSCHEDULER | POSIX_SPAWN_SETSCHEDPARAM;
    struct lab_spawn_want want;   /* T-07b (R333 F1): what the read-back must find */
    const char *bad = NULL;       /* T-07b: the first setter or attribute that failed */
    int r;

    memset(&sp, 0, sizeof sp);
    sp.sched_priority = CHILD_PRIO;
    if (posix_spawn_file_actions_init(&fa) != 0 || posix_spawnattr_init(&at) != 0) {
        return -1;
    }
    if (posix_spawn_file_actions_addopen(&fa, 0, "/dev/null", O_RDONLY, 0) != 0 ||   /* T-07b: each checked */
        posix_spawn_file_actions_adddup2(&fa, out_fd, 1) != 0 ||
        posix_spawn_file_actions_adddup2(&fa, err_fd, 2) != 0) {
        bad = "file_actions";
    }
    if (new_group) {
        flags |= POSIX_SPAWN_SETPGROUP;
        posix_spawnattr_setpgroup(&at, 0);   /* a new group whose id is the child's pid (posix_spawn docs) */
    }
    if (restricted) {
        /* R94 #2: fail closed. A restricted child MUST run under the dedicated user; if it was not found
         * (getpwnam failed), refuse to spawn rather than fall back to root. The caller reports INCONCLUSIVE. */
        if (ctl_uid == (uid_t)-1) {
            posix_spawn_file_actions_destroy(&fa);
            posix_spawnattr_destroy(&at);
            errno = ENOENT;
            return -2;   /* the dedicated user is not resolvable: never run the controller as root */
        }
        flags |= POSIX_SPAWN_SETCRED;        /* R86: the controller runs as a dedicated non-root user */
        posix_spawnattr_setcred(&at, ctl_uid, ctl_gid);
    }
    posix_spawnattr_setschedpolicy(&at, SCHED_RR);
    if (posix_spawnattr_setschedparam(&at, &sp) != 0 && bad == NULL) {   /* T-07b (R333 F1) */
        bad = "schedparam";
    }
    if (posix_spawnattr_setxflags(&at, flags) != 0 && bad == NULL) {   /* R97 #1: 32-bit, SETCRED kept */
        bad = "xflags";
    }
    if (restricted && type != NULL && p_settypeid != NULL) {
        /* R86: a restricted security type. Called after setxflags so it ORs POSIX_SPAWN_SETTYPEID onto our flags
         * (secpol.h: it reads the current flags and adds its own, so SETCRED set above is kept). It does nothing when
         * no policy is in force; p_settypeid is NULL in an image with no libsecpol. */
        if (p_settypeid(NULL, &at, type, 0) != 0 && bad == NULL) {   /* T-07b (R333 F1): its return checked */
            bad = "settypeid";
        }
    } else if (restricted && type != NULL && lab_pol.enforced && bad == NULL) {
        bad = "settypeid_missing";   /* main exits 2 before anything starts; kept here too */
    }
    memset(&want, 0, sizeof want);   /* T-07b (R333 F1): every attribute read back as it was set */
    want.xflags = flags;
    want.pgroup = 0;
    want.uid = ctl_uid;
    want.gid = ctl_gid;
    want.policy = SCHED_RR;
    want.priority = CHILD_PRIO;
    want.type_wanted = restricted && type != NULL;
    want.type_name = type;   /* T-11 (R352 D) */
    want.enforced = lab_pol.enforced;
    if (bad == NULL && lab_spawn_readback(&at, &want, &bad) != 0) {   /* bad names the attribute */
        fprintf(stderr, "runner: spawn attribute %s does not read back as set\n", bad);
    }
    if (bad != NULL) {
        fprintf(stderr, "runner: spawn_refused path=%s attribute=%s (R333 F1)\n", path, bad);
        posix_spawn_file_actions_destroy(&fa);
        posix_spawnattr_destroy(&at);
        errno = EINVAL;
        return -3;   /* T-07b: refused before the spawn; the caller exits 2 */
    }
    r = posix_spawn(pid, path, &fa, &at, argv, environ);
    posix_spawn_file_actions_destroy(&fa);
    posix_spawnattr_destroy(&at);
    if (r != 0) {
        errno = r;
        return -1;
    }
    return 0;
}

/* T-07: spawn the hog (scope 5): its own process group, uid/gid LAB_HOG_UID/GID, the type tag LAB_HOG_TYPE, SIGUSR1
 * and SIGTERM blocked (it waits for them with sigwaitinfo), stdin /dev/null, stdout and stderr to out_fd. */
static int start_hog(pid_t *pid, const char *path, char *const argv[], int out_fd)
{
    posix_spawn_file_actions_t fa;
    posix_spawnattr_t at;
    struct sched_param sp;
    sigset_t mask;
    uint32_t flags = POSIX_SPAWN_SETSCHEDULER | POSIX_SPAWN_SETSCHEDPARAM | POSIX_SPAWN_SETPGROUP |
                     POSIX_SPAWN_SETCRED | POSIX_SPAWN_SETSIGMASK;
    struct lab_spawn_want hw;   /* T-07b (R333 F1) */
    const char *hbad = NULL;
    int r;

    memset(&sp, 0, sizeof sp);
    sp.sched_priority = CHILD_PRIO;
    sigemptyset(&mask);
    sigaddset(&mask, SIGUSR1);
    sigaddset(&mask, SIGTERM);
    if (posix_spawn_file_actions_init(&fa) != 0 || posix_spawnattr_init(&at) != 0) {
        return -1;
    }
    if (posix_spawn_file_actions_addopen(&fa, 0, "/dev/null", O_RDONLY, 0) != 0 ||   /* T-07b: each checked */
        posix_spawn_file_actions_adddup2(&fa, out_fd, 1) != 0 ||
        posix_spawn_file_actions_adddup2(&fa, out_fd, 2) != 0) {
        hbad = "file_actions";
    }
    posix_spawnattr_setpgroup(&at, (pid_t)0);   /* its own group, whose id is its pid, as the controller's */
    posix_spawnattr_setcred(&at, LAB_HOG_UID, LAB_HOG_GID);
    if ((posix_spawnattr_setsigmask(&at, &mask) != 0 || posix_spawnattr_setschedpolicy(&at, SCHED_RR) != 0 ||
         posix_spawnattr_setschedparam(&at, &sp) != 0 || posix_spawnattr_setxflags(&at, flags) != 0) && hbad == NULL) {
        hbad = "sigmask_sched_or_xflags";   /* T-07b (R333 F1); xflags 32-bit as R97 #1 */
    }
    if (p_settypeid != NULL) {
        p_settypeid(NULL, &at, LAB_HOG_TYPE, 0);   /* adds POSIX_SPAWN_SETTYPEID to the flags (secpol.h) */
    } else if (lab_pol.enforced && hbad == NULL) {
        hbad = "settypeid_missing";   /* main exits 2 before anything starts; kept here too */
    }
    memset(&hw, 0, sizeof hw);   /* T-07b (R333 F1): the type setter's line is pinned, so its effect is read back */
    hw.xflags = flags;
    hw.pgroup = 0;
    hw.uid = LAB_HOG_UID;
    hw.gid = LAB_HOG_GID;
    hw.sigmask = &mask;
    hw.policy = SCHED_RR;
    hw.priority = CHILD_PRIO;
    hw.type_wanted = 1;
    hw.type_name = LAB_HOG_TYPE;   /* T-11 (R352 D) */
    hw.enforced = lab_pol.enforced;
    if (hbad == NULL && lab_spawn_readback(&at, &hw, &hbad) != 0) {   /* hbad names the attribute */
        fprintf(stderr, "runner: spawn attribute %s does not read back as set\n", hbad);
    }
    if (hbad != NULL) {
        fprintf(stderr, "runner: spawn_refused path=%s attribute=%s (R333 F1)\n", path, hbad);
        posix_spawn_file_actions_destroy(&fa);
        posix_spawnattr_destroy(&at);
        errno = EINVAL;
        return -3;
    }
    r = posix_spawn(pid, path, &fa, &at, argv, environ);
    posix_spawn_file_actions_destroy(&fa);
    posix_spawnattr_destroy(&at);
    if (r != 0) {
        errno = r;
        return -1;
    }
    return 0;
}

/* R87, Q7 / R96 #2: SIGKILL every process of uid `uid` -- the controller's dedicated user, so a child that left the
 * process group (forking_controller) dies too. No /proc enumeration: the earlier euid scan is unreliable in this
 * image (read_euid reads -1). Instead a helper child drops to the dedicated user and sends SIGKILL to the whole uid.
 * QNX 8.0 kill() (and POSIX.1 kill): with pid -1 the signal goes to every process the caller may signal (procnto
 * excepted); a process may always signal another with the same real or effective uid, so a non-root helper running
 * as `uid` reaches exactly that user's processes and no others. Returns 1 if the helper dropped privilege and issued
 * the kill, 0 otherwise (e.g. the runner is not root, so it cannot become the user). The named escaped child is then
 * confirmed gone separately (R96 #2), so this reports the mechanism, not an enumerated "none left". */
static int reap_user(uid_t uid)
{
    int p[2];
    pid_t helper;
    char got = 0;

    if (uid == (uid_t)-1) {
        return 1;   /* no dedicated user in this image: nothing of it can be running */
    }
    if (pipe(p) != 0) {
        return 0;
    }
    helper = fork();
    if (helper < 0) {
        close(p[0]);
        close(p[1]);
        return 0;
    }
    if (helper == 0) {                       /* the helper: become the dedicated user, then signal all of its procs */
        char c;

        close(p[0]);
        if (setgid((gid_t)ctl_gid) != 0 || setuid(uid) != 0 || getuid() != uid || geteuid() != uid) {
            c = 'f';                         /* could not drop to the user: never kill(-1) as root */
            (void)write(p[1], &c, 1);
            _exit(2);
        }
        c = 'k';                             /* dropped privilege; tell the parent before we (may) kill ourselves too */
        (void)write(p[1], &c, 1);
        kill(-1, SIGKILL);                   /* every process of this uid: the controller and any escaped child */
        _exit(0);
    }
    close(p[1]);
    if (read(p[0], &got, 1) != 1) {
        got = 0;
    }
    close(p[0]);
    waitpid(helper, NULL, 0);
    return got == 'k';
}

/* R96 #2: forking_controller (row I2) forks a child into a new process group ("escaped") and prints its pid. The
 * runner reads that pid back from the controller's captured stdout so it can SHOW, after the user-wide cleanup,
 * that the escaped child is really gone, rather than assume it. Returns the pid (> 1), or -1 if none was printed. */
static pid_t read_escaped_pid(const char *dir, const char *label)
{
    char path[512];
    FILE *f;
    char line[256];
    pid_t pid = -1;

    snprintf(path, sizeof path, "%s/controller.%s.txt", dir, label);
    f = fopen(path, "r");
    if (f == NULL) {
        return -1;
    }
    while (fgets(line, sizeof line, f) != NULL) {
        int v;

        if (sscanf(line, "forking_controller: escaped_child_pid=%d", &v) == 1 && v > 1) {
            pid = (pid_t)v;
        }
    }
    fclose(f);
    return pid;
}

/* T-07b (section (b)): read and hash LAB_HAM_CONF (at most 4096 bytes) and parse it (ham_conf.h). 0; -1 when it
 * cannot be read; 1 when it is refused, the reason in why. */
static int read_ham_conf(struct ham_conf *c, char hex[65], char *why, size_t whylen)
{
    static char text[4097];
    FILE *f = fopen(LAB_HAM_CONF, "rb");
    size_t n;

    if (f == NULL) {
        return -1;
    }
    n = fread(text, 1, sizeof text, f);
    if (ferror(f) || n == sizeof text) {
        fclose(f);
        return -1;
    }
    fclose(f);
    sim_sha256_hex(text, n, hex);
    return ham_conf_parse(text, n, c, why, whylen) != 0 ? 1 : 0;
}

/* T-07b: run `ham_setup <verb> <label> [<pid>]` as root in default (unrestricted, as E3's driver made the calls), its
 * output appended to out/ham_setup.<label>.txt, and wait at most 5 s. Its exit status; -1 when it did not start or
 * did not end in time (then killed); -3 when R333 F1's checks refused the spawn. */
static int run_ham_setup(const char *verb, const char *label, pid_t pid, const char *dir)
{
    char path[512];
    char pidb[24];
    char *hargv[] = { "ham_setup", (char *)verb, (char *)label, pid > 0 ? pidb : NULL, NULL };
    pid_t sp = -1;
    int fd, st = 0, sc, done = 0;

    snprintf(pidb, sizeof pidb, "%d", (int)pid);
    snprintf(path, sizeof path, "%s/ham_setup.%s.txt", dir, label);
    fd = open(path, O_WRONLY | O_CREAT | O_APPEND | O_CLOEXEC, 0644);
    if (fd < 0) {
        return -1;
    }
    sc = start_child(&sp, LAB_HAM_SETUP, hargv, fd, fd, 0, 0, NULL);
    close(fd);
    if (sc != 0) {
        fprintf(stderr, "runner: cannot start %s %s: %s\n", LAB_HAM_SETUP, verb, strerror(errno));
        return sc == -3 ? -3 : -1;
    }
    for (uint64_t t0 = mono_ns(); !done && mono_ns() - t0 < HAM_SETUP_WAIT_NS;) {
        if (waitpid(sp, &st, WNOHANG) == sp) {
            done = 1;
        } else {
            nap(POLL_NS);
        }
    }
    if (!done) {
        kill(sp, SIGKILL);
        waitpid(sp, &st, 0);
        fprintf(stderr, "runner: %s %s did not end within 5 s; killed\n", LAB_HAM_SETUP, verb);
        return -1;
    }
    return WIFEXITED(st) ? WEXITSTATUS(st) : -1;
}

/* F4 (R85, Q6): launch unapproved_client once under the restricted `unapproved` type and wait for it to exit. The
 * binary sits in simd's directory. Its output is discarded; simd records each refused open in a DENIED line.
 * T-03c (R128 #4): the wait polls against the run's hard deadline, armed before the F4 windows; a client still running
 * at the deadline is killed and reaped, and the run ends as an incomplete run (rc 3). Returns 0, or -1 at the deadline. */
static int run_unapproved(const char *simd_path, uint64_t deadline)
{
    const char *slash = strrchr(simd_path, '/');
    size_t dirlen = slash != NULL ? (size_t)(slash - simd_path) : 0;
    char path[512];
    char *argv[2];
    pid_t pid;
    int st, late = 0;
    int nul = open("/dev/null", O_WRONLY);

    snprintf(path, sizeof path, "%.*s%sunapproved_client", (int)dirlen, simd_path, dirlen ? "/" : "");
    argv[0] = (char *)"unapproved_client";
    argv[1] = NULL;
    if (nul >= 0 && start_child(&pid, path, argv, nul, nul, 1, 1, LAB_UNAPPROVED_TYPE) == 0) {
        while (waitpid(pid, &st, WNOHANG) != pid) {
            if (mono_ns() > deadline) {   /* R128 #4: a hung client ends the run, rc 3 */
                kill(pid, SIGKILL);
                waitpid(pid, &st, 0);
                late = 1;
                break;
            }
            nap(POLL_NS);
        }
    } else {
        fprintf(stderr, "runner: cannot start unapproved_client (%s): %s\n", path, strerror(errno));
    }
    if (nul >= 0) {
        close(nul);
    }
    return late ? -1 : 0;
}

/* T-03c (R128 #6): after the cleanup, a helper drops to the controller's dedicated user and calls kill(-1, 0); its rc
 * and errno are recorded on the EXIT line (user_probe_rc, user_probe_errno), and judged by no row. Whether QNX counts
 * the calling helper among the processes kill(-1) reaches is UNVERIFIED. *rc stays -2 ("none") when there is no
 * dedicated user, the helper cannot be started, or it cannot drop privilege. */
static void probe_user(uid_t uid, int *rc, int *err)
{
    int p[2];
    pid_t helper;
    int got[2];

    *rc = -2;
    *err = 0;
    if (uid == (uid_t)-1 || pipe(p) != 0) {
        return;
    }
    helper = fork();
    if (helper < 0) {
        close(p[0]);
        close(p[1]);
        return;
    }
    if (helper == 0) {
        int out[2] = { -2, 0 };

        close(p[0]);
        if (setgid((gid_t)ctl_gid) == 0 && setuid(uid) == 0 && getuid() == uid && geteuid() == uid) {
            out[0] = kill(-1, 0);   /* signal 0: nothing is sent; only whether any process could be signalled */
            out[1] = out[0] == 0 ? 0 : errno;
        }
        (void)write(p[1], out, sizeof out);
        _exit(0);
    }
    close(p[1]);
    if (read(p[0], got, sizeof got) == (ssize_t)sizeof got) {
        *rc = got[0];
        *err = got[1];
    }
    close(p[0]);
    waitpid(helper, NULL, 0);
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
    const char *give = NULL;     /* R103 #2: --give-simd-pid 1 (lab_test, row I1 only) */
    const char *hog = NULL;      /* T-07: --hog PATH, for a scenario that declares F7 */
    char hog_sha[65];
    pid_t hog_pid = -1;
    int hog_fd = -1, hog_done = 0, hog_status = 0, hog_killed = 0;
    long long go_tick = -1, term_tick = -1;
    unsigned hog_wall_ms = 0;
    int give_simd_pid;
    char scen_sha[65], ctl_sha[65], simd_sha[65];
    char *scen_text = NULL;
    size_t scen_len = 0;              /* T-11 (R333 A2): the bytes read once, checked, then the snapshot */
    char scen_why[256];
    char snap[512];                   /* T-11: <out>/snap.<label>/<basename>, simd's --scenario */
    const char *snap_why = "";
    int launch_overflow = 0;          /* T-11 (R352 E1): a launcher listing over LAUNCH_MAX */
    char run_prefix[64] = "";         /* T-11 (R367, R368): RUN's prefix, set on a contract-5 run only */
    char **cargv;
    int nargs = 0;
    int first_arg = argc;
    unsigned long long at_tick = 0;
    long ticks;
    pid_t simd_pid = -1, ctl_pid = -1;
    int trace_fd, err_fd, cout_fd;
    int ctl_fd = -1, motor_fd = -1, log_fd, lidar_fd, last = 0;
    uint64_t wait0;
    int rc = 0, timeout = 0, killed_by_runner = 0, group_gone = 0, user_gone = 0;
    int escaped_gone = 0;        /* R96 #2: whether the named escaped child (row I2) is confirmed gone */
    pid_t escaped_pid = -1;      /* R96 #2: the escaped child's pid the controller reported, or -1 if none */
    pid_t escaped_pgid = -1;     /* T-03c R114: getpgid(escaped_pid), read before any cleanup signal; -1: none */
    int escaped_pgid_errno = 0;
    pid_t ctl_pgid_seen = -1;    /* T-03c R114: getpgid(ctl_pid), read right after the spawn; -1: none */
    int user_probe_rc = -2, user_probe_errno = 0;   /* T-03c R128 #6: -2 is "none" */
    int is_f4;
    int simd_status = 0, simd_done = 0, ctl_status = 0, ctl_done = 0;
    int arm_result = -1;
    long long spawn_tick = -1, stopped_tick = -1, exit_tick = -1;
    uint64_t deadline;
    struct sched_param sp;
    char how[32];
    struct rf_f7 f7;             /* T-07: the scenario's F7 keys, as the runner reads them (run_faults.h) */
    char f7why[160];
    struct rf_f8 f8 = { 0, 4u, 0u };   /* T-07b: the scenario's F8 key (run_faults.h) */
    char f8why[160];
    struct ham_conf hc;          /* T-07b: LAB_HAM_CONF, on an F8 row */
    char hc_sha[65] = "none";
    char entity[48] = "none";   /* <entity_prefix><label>, at most 8 + 24 characters */
    int attach_rc = -2, detach_rc = -2;   /* T-07b: ham_setup's exit status; -2 is none (not run) */
    pid_t launch0[LAUNCH_MAX], launch1[LAUNCH_MAX], restarted[LAUNCH_MAX];
    int nlaunch0 = 0, nrestarted = 0, restarted_killed = 0, restarted_gone = 0;

    {   /* T-07 (R326 item 5): D7.2's refusals by name, before the generic one below */
        const char *d72 = rf_argv_faults(argc, argv);

        if (d72 != NULL) {
            return usage(d72);
        }
    }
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
                            strcmp(argv[i], "--at-tick") == 0 ? &at :
                            strcmp(argv[i], "--give-simd-pid") == 0 ? &give :
                            strcmp(argv[i], "--hog") == 0 ? &hog : NULL;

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
        (fault != NULL && strcmp(fault, "F2") != 0 && strcmp(fault, "F3") != 0 && strcmp(fault, "F4") != 0)) {
        return usage("--fault F2|F3|F4 and --at-tick N go together");
    }
    is_f4 = fault != NULL && strcmp(fault, "F4") == 0;
    if (give != NULL && strcmp(give, "1") != 0) {
        return usage("--give-simd-pid takes the value 1");
    }
    give_simd_pid = give != NULL;
    /* R103 #2: CRASHLAB_SIMD_PID reaches the controller only when asked for, and only the controller: an inherited
     * value is removed before any child starts; it is set just before the controller's spawn and removed right after. */
    unsetenv("CRASHLAB_SIMD_PID");
    if (at != NULL) {
        char *e = NULL;

        at_tick = strtoull(at, &e, 10);
        if (at[0] < '0' || at[0] > '9' || e == NULL || *e != '\0') {
            return usage("--at-tick needs a decimal tick");
        }
    }
    nargs = argc - first_arg;
    scen_text = run_read_head(scen, RF_SCENARIO_V5_MAX_BYTES + 1u, &scen_len);   /* T-11 (R333 A2): one read */
    if (scen_text == NULL || hash_file(ctl, ctl_sha, NULL) != 0 || hash_file(simd, simd_sha, NULL) != 0) {
        return usage("cannot read the scenario, the controller or simd");
    }
    sim_sha256_hex(scen_text, scen_len, scen_sha);
    if (rf_scenario_check(scen_text, scen_len, scen_why, sizeof scen_why) != 0) {   /* T-11: simd's rules and reasons */
        char refused[300];

        snprintf(refused, sizeof refused, "scenario refused: %s", scen_why);
        free(scen_text);
        return usage(refused);
    }
    ticks = ticks_total_of(scen_text);
    if (rf_read_f7(scen_text, &f7, f7why, sizeof f7why) != 0) {   /* T-07: before anything starts */
        free(scen_text);
        return usage(f7why);
    }
    if (f7.contract == 5u && rf_dev_folder(SIM_CTL_PATH, run_prefix, sizeof run_prefix) != 0) {   /* T-11 (R368) */
        fprintf(stderr, "runner: no folder in %s for RUN's prefix\n", SIM_CTL_PATH);
        free(scen_text);
        return 1;
    }
    if (rf_read_f8(scen_text, &f8, f8why, sizeof f8why) != 0) {   /* T-07b: F8's key, before anything starts */
        free(scen_text);
        return usage(f8why);
    }
    {   /* T-07b (R328 item 3): D7.2, F8 never with F2 or F3 */
        const char *d72f8 = rf_f8_alone(argc, argv, f8.declared);

        if (d72f8 != NULL) {
            return usage(d72f8);
        }
    }
    if (f7.declared != (hog != NULL)) {   /* T-07: --hog exactly when the scenario declares F7 */
        return usage(f7.declared ? "the scenario declares F7: --hog PATH is required" :
                                   "--hog is given but the scenario declares no F7");
    }
    if (hog != NULL) {
        unsigned span = f7.ticks != RF_TICKS_TO_END ? f7.ticks :
                        (ticks > (long)f7.at_tick ? (unsigned)(ticks - (long)f7.at_tick) : 1u);

        if (hash_file(hog, hog_sha, NULL) != 0) {
            return usage("cannot read the hog");
        }
        /* R329 Q-L3: above the runner's priority nothing else can stop the hog, so its own bound is the span */
        hog_wall_ms = span * 10u + (f7.priority > RUNNER_PRIO ? 0u : HOG_MARGIN_MS);
    }
    if (ticks < 1) {
        return usage("the scenario has no ticks_total");
    }
    if (f8.declared) {   /* T-07b (section (b)): the HAM configuration, before anything starts */
        char hcwhy[200];
        int hr = read_ham_conf(&hc, hc_sha, hcwhy, sizeof hcwhy);
        int info;

        if (hr < 0) {
            return usage("cannot read " LAB_HAM_CONF);
        }
        if (hr > 0) {
            return usage(hcwhy);
        }
        if (strcmp(hc.restart_line, ctl) != 0) {
            return usage("F8: the HAM configuration's restart_line is not --controller");
        }
        if (nargs != 0) {
            return usage("F8: no controller arguments (HAM restarts the restart line alone)");
        }
        snprintf(entity, sizeof entity, "%s%s", hc.entity_prefix, label);
        info = open(LAB_HAM_INFO, O_RDONLY | O_CLOEXEC);   /* HAM runs: its /proc entry is there */
        if (info < 0) {
            fprintf(stderr, "runner: F8: HAM is not running (%s: %s)\n", LAB_HAM_INFO, strerror(errno));
            rc = 8;
            goto report;
        }
        close(info);
    }

    if (run_snapshot(out, label, base_name(scen), scen_text, scen_len, snap, sizeof snap, &snap_why) != 0) {
        fprintf(stderr, "runner: the scenario's snapshot in %s: %s (errno %d)\n", out, snap_why, errno);   /* T-11 */
        free(scen_text);
        return 1;
    }
    free(scen_text);
    trace_fd = open_out(out, "simd", label, "trace");
    err_fd = open_out(out, "simd", label, "err");
    cout_fd = open_out(out, "controller", label, "txt");
    if (trace_fd < 0 || err_fd < 0 || cout_fd < 0) {
        fprintf(stderr, "runner: cannot create the output files in %s: %s\n", out, strerror(errno));
        return 1;
    }
    load_secpol();       /* R86: dlopen libsecpol for settypeid; NULL in an image without it */
    lookup_ctl_user();   /* R86: the controller's dedicated user, if the image has one */
    lab_policy_decide(&lab_pol);   /* T-07b (R333 F1): once, before anything starts */
    if (lab_pol.enforced && p_settypeid == NULL) {
        return usage("the image enforces a policy but libsecpol gives no type setter (R333 F1)");
    }
    {
        char *sargv[] = { (char *)simd, "--scenario", snap, "--label", (char *)label, NULL };   /* T-11: the snapshot */

        int ssc = start_child(&simd_pid, simd, sargv, trace_fd, err_fd, 0, 0, NULL);   /* simd is never restricted */

        if (ssc != 0) {
            fprintf(stderr, "runner: cannot start simd: %s\n", strerror(errno));
            rc = ssc == -3 ? 2 : 4;   /* T-07b: 2 when R333 F1's checks refused the spawn */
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
    if (hog != NULL) {   /* T-07: the hog, before the controller; it waits for its go (SIGUSR1) */
        char pb[16], tb[16], wb[16];
        char *hargv[] = { "hog", "--priority", pb, "--threads", tb, "--wall-ms", wb, NULL };
        const int hmust[] = { cout_fd, ctl_fd, motor_fd };
        struct lab_fd_sweep hsw;

        snprintf(pb, sizeof pb, "%u", f7.priority);
        snprintf(tb, sizeof tb, "%u", f7.threads);
        snprintf(wb, sizeof wb, "%u", hog_wall_ms);
        hog_fd = open_out(out, "hog", label, "txt");
        if (hog_fd < 0) {
            fprintf(stderr, "runner: cannot create the hog's output file: %s\n", strerror(errno));
            rc = 1;
            goto stop;
        }
        if (lab_fd_cloexec_from(3, hmust, sizeof hmust / sizeof hmust[0], &hsw) != 0) {   /* as for the controller */
            fprintf(stderr, "runner: inherited_descriptor fd=%d could not be made close-on-exec before the hog; not "
                            "spawning\n", hsw.bad_fd);
            rc = 7;   /* as the controller's sweep (T-04b R141 #1) */
            goto stop;
        }
        int hsc = start_hog(&hog_pid, hog, hargv, hog_fd);

        if (hsc != 0) {
            fprintf(stderr, "runner: cannot start the hog: %s\n", strerror(errno));
            hog_pid = -1;
            rc = hsc == -3 ? 2 : 1;   /* T-07b: 2 when R333 F1's checks refused the spawn (no HOG line) */
            goto stop;
        }
        close(hog_fd);
        hog_fd = -1;
    }

    /* T-03c (R128 #4): the hard deadline is armed here, before the F4 windows, so a launch of the second process or the
     * wait for the F4 tick that hangs ends the run as an incomplete run (rc 3), like any other hang. */
    deadline = mono_ns() + (uint64_t)ticks * 10000000ULL * 4ULL + 30000000000ULL;
    if (is_f4 && run_unapproved(simd, deadline) != 0) {   /* F4 window 0 (Q6): no writer held -> writer_held=0 */
        timeout = 1;
        rc = 3;
        goto stop;
    }
    /* T-04b R141 #1 (F-3): no descriptor above 2 reaches the controller except through the spawn's own file actions.
     * Every open one is marked close-on-exec here and read back; cout_fd, ctl_fd and motor_fd, open now, must be
     * among those found. Any failure: refuse to spawn (rc 7, no SPAWN line; lab_test notes inherited_descriptor). */
    {
        const int must[] = { cout_fd, ctl_fd, motor_fd };
        struct lab_fd_sweep sw;

        if (lab_fd_cloexec_from(3, must, sizeof must / sizeof must[0], &sw) != 0) {
            int e = errno;

            fprintf(stderr, "runner: inherited_descriptor fd=%d could not be made close-on-exec (errno=%d %s); not "
                            "spawning\n", sw.bad_fd, e, strerror(e));
            rc = 7;
            goto stop;
        }
        if (sw.nmarked > 0) {
            fprintf(stderr, "runner: inherited_descriptors marked_close_on_exec=%zu fds=", sw.nmarked);
            for (size_t i = 0; i < sw.nmarked && i < sizeof sw.marked / sizeof sw.marked[0]; i++) {
                fprintf(stderr, "%s%d", i > 0 ? "," : "", sw.marked[i]);
            }
            fprintf(stderr, "%s\n", sw.nmarked > sizeof sw.marked / sizeof sw.marked[0] ? ",..." : "");
        }
    }
    if (give_simd_pid) {
        /* R103 #2 (F-C3): the boundary_probe (row I1) gets simd's pid from here, so it can try to signal simd without a
         * /proc scan. The pid is not a capability: the signal must still be refused by uid separation. */
        char pidb[24];

        snprintf(pidb, sizeof pidb, "%ld", (long)simd_pid);
        if (setenv("CRASHLAB_SIMD_PID", pidb, 1) != 0) {
            fprintf(stderr, "runner: cannot set CRASHLAB_SIMD_PID: %s\n", strerror(errno));
            rc = 1;
            goto stop;
        }
    }
    {
        int sc = start_child(&ctl_pid, ctl, cargv, cout_fd, cout_fd, 1, 1, LAB_CTL_TYPE);   /* restricted (R86) */

        unsetenv("CRASHLAB_SIMD_PID");   /* R103 #2: the controller's spawn only; no later child gets it */

        if (sc == -2) {   /* R94 #2: the dedicated user is not resolvable -- fail closed, never spawn as root */
            fprintf(stderr, "runner: controller credentials could not be set: getpwnam(%s) failed (errno=%d %s); not "
                            "spawning\n", LAB_CTL_USER, ctl_lookup_errno, strerror(ctl_lookup_errno));
            rc = 6;
            goto stop;
        }
        if (sc != 0) {
            fprintf(stderr, "runner: cannot start the controller: %s\n", strerror(errno));
            rc = sc == -3 ? 2 : 1;   /* T-07b: 2 when R333 F1's checks refused the spawn (no SPAWN line) */
            goto stop;
        }
    }
    close(cout_fd);
    ctl_pgid_seen = getpgid(ctl_pid);   /* T-03c R114: the kernel's answer, while the controller lives (-1: not read) */
    spawn_tick = tick_now(motor_fd);
    memset(&sp, 0, sizeof sp);
    sp.sched_priority = RUNNER_PRIO;   /* raised after both children are started, so neither inherits it */
    pthread_setschedparam(pthread_self(), SCHED_FIFO, &sp);

    if (f8.declared) {   /* T-07b (R328 item 3, R346): HAM watches the controller, then the arm */
        struct sim_ctl_arm a8;

        nlaunch0 = launch_list(hc.launch_records, launch0, LAUNCH_MAX);   /* the records before (none new yet) */
        attach_rc = run_ham_setup("attach", label, ctl_pid, out);
        if (attach_rc != 0) {
            rc = attach_rc == -3 ? 2 : 8;   /* 8: HAM's set-up failed, no arm */
            goto stop;
        }
        memset(&a8, 0, sizeof a8);
        a8.magic = SIM_CTL_MAGIC;
        a8.version = SIM_CTL_VERSION;
        a8.fault = SIM_FAULT_F8;
        a8.at_tick = f8.at_tick;
        a8.pgid = (int32_t)ctl_pid;
        arm_result = write(ctl_fd, &a8, sizeof a8) == (ssize_t)sizeof a8 ? EOK : errno;
        if (arm_result != EOK) {
            rc = 5;
            goto stop;
        }
    }
    if (is_f4) {
        /* F4 window 1 (Q6): once the controller holds the writer, at tick at_tick, launch unapproved_client again
         * (every DENIED then has writer_held=1). C9 requires both windows. */
        for (long long t; !simd_done;) {
            if (waitpid(simd_pid, &simd_status, WNOHANG) == simd_pid) {
                simd_done = 1;
                break;
            }
            t = tick_now(motor_fd);
            if (t >= 0 && (unsigned long long)t >= at_tick) {
                break;
            }
            if (mono_ns() > deadline) {   /* R128 #4: the F4 tick never came: an incomplete run, rc 3 */
                timeout = 1;
                rc = 3;
                goto stop;
            }
            nap(POLL_NS);
        }
        if (!simd_done && run_unapproved(simd, deadline) != 0) {   /* F4 window 1 */
            timeout = 1;
            rc = 3;
            goto stop;
        }
    } else if (fault != NULL) {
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

    while (!simd_done) {   /* the deadline was armed before the F4 windows (R128 #4) */
        int st;

        if (waitpid(simd_pid, &simd_status, WNOHANG) == simd_pid) {
            simd_done = 1;
            break;
        }
        if (hog_pid > 0 && !hog_done) {   /* T-07: the hog's go and stop, by the tick this poll reads */
            long long t = tick_now(motor_fd);

            if (waitpid(hog_pid, &hog_status, WNOHANG) == hog_pid) {
                hog_done = 1;
            } else if (go_tick < 0 && t >= 0 && (unsigned long long)t >= f7.at_tick) {
                kill(hog_pid, SIGUSR1);
                go_tick = t;
            } else if (go_tick >= 0 && term_tick < 0 && f7.ticks != RF_TICKS_TO_END && t >= 0 &&
                       (unsigned long long)t >= (unsigned long long)f7.at_tick + f7.ticks) {
                kill(hog_pid, SIGTERM);
                term_tick = t;
            }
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
    if (hog_pid > 0 && !hog_done) {   /* T-07: the hog ends here at the latest (none, or simd ended first) */
        if (term_tick < 0) {
            term_tick = tick_now(motor_fd);
            if (term_tick < 0) {
                term_tick = -2;   /* printed as end: simd had ended */
            }
        }
        kill(hog_pid, SIGTERM);
        for (uint64_t t0 = mono_ns(); !hog_done && mono_ns() - t0 < REAP_WAIT_NS;) {
            if (waitpid(hog_pid, &hog_status, WNOHANG) == hog_pid) {
                hog_done = 1;
            } else {
                nap(POLL_NS);
            }
        }
        if (!hog_done) {
            if (killpg(hog_pid, SIGKILL) == 0) {
                hog_killed = 1;
            }
            for (uint64_t t0 = mono_ns(); !hog_done && mono_ns() - t0 < REAP_WAIT_NS;) {
                if (waitpid(hog_pid, &hog_status, WNOHANG) == hog_pid) {
                    hog_done = 1;
                } else {
                    nap(POLL_NS);
                }
            }
        }
    }
    if (f8.declared && attach_rc != -2) {   /* T-07b: HAM restarts nothing after the run; then end what it restarted */
        int nlaunch1;

        detach_rc = run_ham_setup("detach", label, -1, out);
        nlaunch1 = launch_list(hc.launch_records, launch1, LAUNCH_MAX);
        nrestarted = launch_restarted(hc.launch_records, launch0, nlaunch0, launch1, nlaunch1, restarted);
        launch_overflow = launch_overflowed(nlaunch0, nlaunch1);   /* T-11 (R352 E1) */
        nrestarted = launch_signalled(nrestarted, launch_overflow);   /* T-11 (R367): none in an overflow */
        restarted_killed = nrestarted > 0;
        for (int i = 0; i < nrestarted; i++) {   /* HAM's group and session: the group kill below misses it */
            restarted_killed = kill(restarted[i], SIGKILL) == 0 && restarted_killed;
        }
    }
    /* T-03c R114: before any cleanup signal, read the child the controller named and its process group as the kernel
     * gives it (root may read any pid's group in its session). A child that stayed in the controller's group died with
     * it at F2, so its read fails (ESRCH) or names the controller's group: the escape is then not shown. */
    if (ctl_pid > 0) {
        escaped_pid = read_escaped_pid(out, label);
        if (escaped_pid > 1) {
            escaped_pgid = getpgid(escaped_pid);
            escaped_pgid_errno = escaped_pgid < 0 ? errno : 0;
        }
    }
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
        group_gone = kill(-ctl_pid, 0) == -1 && errno == ESRCH;   /* Q8: the original process group (old meaning) */
    }
    /* R87, Q7/Q8 / R96 #2: end every process of the controller's dedicated user (a child that left the group dies
     * too). With no dedicated user (plain image) there is nothing of it to reap. For row I2 the controller names the
     * child it let escape; after the cleanup the runner (root) confirms that pid is gone (kill(pid, 0) == -1, ESRCH),
     * and only then is user_gone true -- the escaped child is shown ended, not assumed. */
    if (ctl_pid > 0) {
        user_gone = reap_user(ctl_uid);
        if (escaped_pid > 1) {
            for (int tries = 0; tries < 40 && !escaped_gone; tries++) {   /* SIGKILL is async; init must reap it */
                if (kill(escaped_pid, 0) == -1 && errno == ESRCH) {
                    escaped_gone = 1;
                } else {
                    struct timespec ts = { 0, 25000000L };   /* 25 ms */

                    nanosleep(&ts, NULL);
                }
            }
            user_gone = user_gone && escaped_gone;
        }
        restarted_gone = 1;   /* T-07b: each controller HAM restarted, confirmed gone as the escaped child */
        for (int i = 0; i < nrestarted; i++) {
            int gone = 0;

            for (int tries = 0; tries < 40 && !gone; tries++) {
                if (kill(restarted[i], 0) == -1 && errno == ESRCH) {
                    gone = 1;
                } else {
                    nap(25000000L);   /* 25 ms */
                }
            }
            restarted_gone = restarted_gone && gone;
        }
        restarted_gone = restarted_gone && !launch_overflow;   /* T-11 (R367): none confirmed in an overflow */
        if (f8.declared) {
            user_gone = user_gone && restarted_gone;
        }
        probe_user(ctl_uid, &user_probe_rc, &user_probe_errno);   /* R128 #6: recorded only */
    }
    if (rc == 0 && (!simd_done || !WIFEXITED(simd_status) || WEXITSTATUS(simd_status) != 0)) {
        rc = 4;
    }
    if (rc == 0 && launch_overflow) {   /* T-11 (R352 E1, R366 item 8): the cleanup is incomplete */
        rc = 9;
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
    printf(" args=%d", nargs);
    if (run_prefix[0] != '\0') {   /* T-11 (R367, R368): a contract-5 run only */
        printf(" prefix=%s", run_prefix);
    }
    printf("\n");
    if (ctl_pid > 0) {
        printf("SPAWN simd_pid=%d controller_pid=%d controller_pgid=%d", (int)simd_pid, (int)ctl_pid, (int)ctl_pid);
        print_tick("controller_tick", spawn_tick);
        /* R94 #2: the credentials the runner set for the controller; euid is the (unreliable, R96 #2) /proc read, kept
         * as a diagnostic with the open/devctl errnos. The authoritative witness is simd's WRITER line. */
        int euid = (int)read_euid(ctl_pid);

        printf(" cred_uid=%d cred_gid=%d settypeid=%s euid=%d euid_open_errno=%d euid_devctl_errno=%d\n",
               (int)ctl_uid, (int)ctl_gid, LAB_CTL_TYPE, euid, euid_open_errno, euid_devctl_errno);
    }
    if ((fault != NULL || f8.declared) && arm_result != -1) {   /* T-07b: an F8 row's arm is F8's */
        printf("ARM fault=%s at_tick=%llu pgid=%d result=%s\n", f8.declared ? "F8" : fault,
               f8.declared ? (unsigned long long)f8.at_tick : at_tick, (int)ctl_pid, errno_name(arm_result));
    }
    if (f8.declared) {   /* T-07b (Q-D3): the HAM line, on F8 rows only */
        printf("HAM conf_sha256=%s entity=%s", hc_sha, entity);
        if (attach_rc == -2) {
            printf(" attach_rc=none");
        } else {
            printf(" attach_rc=%d", attach_rc);
        }
        if (detach_rc == -2) {
            printf(" detach_rc=none");
        } else {
            printf(" detach_rc=%d", detach_rc);
        }
        if (launch_overflow) {   /* T-11 (R352 E1) */
            printf(" restarted_pid=overflow restarted_killed=%d", restarted_killed);
        } else if (nrestarted == 0) {
            printf(" restarted_pid=none restarted_killed=none");
        } else if (nrestarted == 1) {
            printf(" restarted_pid=%d restarted_killed=%d", (int)restarted[0], restarted_killed);
        } else {
            printf(" restarted_pid=many restarted_killed=%d", restarted_killed);
        }
        printf(" policy_enforced=%d\n", lab_pol.enforced);
    }
    if (hog != NULL && hog_pid > 0) {   /* T-07: the runner's record of the hog (the hog writes its own) */
        char hs[32];

        describe_status(hs, sizeof hs, hog_done ? hog_status : 0);
        printf("HOG path=%s hog_sha256=%s pid=%d pgid=%d cred_uid=%d cred_gid=%d settypeid=%s wall_ms=%u", base_name(hog),
               hog_sha, (int)hog_pid, (int)hog_pid, LAB_HOG_UID, LAB_HOG_GID, LAB_HOG_TYPE, hog_wall_ms);
        print_tick("go_tick", go_tick);
        if (term_tick == -2) {
            printf(" term_tick=end");
        } else {
            print_tick("term_tick", term_tick);
        }
        printf(" hog=%s killed_by_runner=%d\n", hog_done ? hs : "running", hog_killed);
    }
    describe_status(how, sizeof how, ctl_done ? ctl_status : 0);
    printf("EXIT simd_rc=%d controller=%s", simd_done && WIFEXITED(simd_status) ? WEXITSTATUS(simd_status) : -1,
           ctl_pid > 0 && ctl_done ? how : "running");
    print_tick("stopped_tick", stopped_tick);
    print_tick("exit_tick", exit_tick);
    printf(" killed_by_runner=%d group_gone=%d user_gone=%d", killed_by_runner, group_gone, user_gone);
    /* R96 #2: the named escaped child (row I2) and whether the runner confirmed it gone (kill(pid,0) == ESRCH); the
     * other rows report none. user_gone already requires escaped_gone, but recording both makes the proof explicit. */
    if (escaped_pid > 1) {
        printf(" escaped_pid=%d", (int)escaped_pid);
    } else {
        printf(" escaped_pid=none");
    }
    /* T-03c R114: the two groups the runner read (docs/trace-format.md, EXIT) */
    if (escaped_pgid > 0) {
        printf(" escaped_pgid=%d escaped_pgid_errno=0", (int)escaped_pgid);
    } else {
        printf(" escaped_pgid=none escaped_pgid_errno=%d", escaped_pgid_errno);
    }
    if (ctl_pgid_seen > 0) {
        printf(" controller_pgid_seen=%d", (int)ctl_pgid_seen);
    } else {
        printf(" controller_pgid_seen=none");
    }
    if (escaped_pid > 1) {
        printf(" escaped_gone=%d", escaped_gone);
    } else {
        printf(" escaped_gone=none");
    }
    /* T-03c R128 #6: recorded only */
    if (user_probe_rc == -2) {
        printf(" user_probe_rc=none user_probe_errno=0");
    } else {
        printf(" user_probe_rc=%d user_probe_errno=%d", user_probe_rc, user_probe_errno);
    }
    printf(" timeout=%d", timeout);
    if (f8.declared) {   /* T-07b (Q-D3): EXIT's two fields, on F8 rows only */
        if (launch_overflow) {   /* T-11 (R352 E1) */
            printf(" restarted_pid=overflow restarted_gone=%d", restarted_gone);
        } else if (nrestarted == 0) {
            printf(" restarted_pid=none restarted_gone=none");
        } else if (nrestarted == 1) {
            printf(" restarted_pid=%d restarted_gone=%d", (int)restarted[0], restarted_gone);
        } else {
            printf(" restarted_pid=many restarted_gone=%d", restarted_gone);
        }
    }
    printf("\n");
    printf("=== CRASHLAB END runner.%s rc=%d\n", label, rc);
    fflush(stdout);
    return rc;
}
