/*
 * e3_launch.c: throwaway, not product code (T-07b stop 1; plan section 2.2; R332 Q-L1 (a); the order of R334). HAM's
 * -s program in E3's scratch images only, staged as /data/crashlab/bin/e3_launch by docs/evidence/T-07b/build-e3a.sh.
 * With `ham -s <this program>`, HAM runs every launch but its Guardian's as `<this program> <restart line>` in a pid it
 * spawns (QNX 8.0 HAM guide, hamover_SECURELAUNCH.html). This program decides nothing about when or whether to restart:
 * HAM does. In the pid HAM spawned (root, under default__ham__run, the type HAM's children start in: R340), in R334's
 * order (the ids first, then the type):
 *   1. it reads the restart line from /data/crashlab/e3/e3-ham.conf (its one restart_line= line) and opens its record
 *      /data/crashlab/out/e3_launch.<pid>.txt (O_CLOEXEC, so the program it execs does not inherit it: T-04b F-3);
 *      it refuses unless its arguments are exactly that restart line (one word, an absolute path);
 *   2. it reaches libsecpol through dlopen (as the runner, simd and the hog do), opens the policy handle
 *      (secpol_open(NULL, SECPOL_USE_AS_DEFAULT): CLAUDE.md's T-01 M5 lesson) while it still runs as HAM started it,
 *      and records the type it started with (type0, data only); the handle is kept for step 5's read-back, so that
 *      read-back asks default__ctl for nothing;
 *   3. setgid() then setuid() to ctl_user's gid and uid, from getpwnam("ctl_user") as the runner looks it up
 *      (runner.c lookup_ctl_user): abilities of default__ham__run (R334, R340);
 *   4. secpol_transition_type(NULL, "ctl", 0): the runner's own tag (target/runner/runner.c LAB_CTL_TYPE), derived from
 *      default__ham__run by `derive_type default__ham__run ctl default__ctl;` in block B's policy part (R340);
 *   5. reads back its type name, uid, euid, gid and egid, and refuses unless the type is default__ctl, all four ids are
 *      ctl_user's and the uid is not 0;
 *   6. writes one E3LAUNCH line to its record: pid, ppid, CLOCK_MONOTONIC at its start, then each step's result and
 *      errno in the order above, the read-back, its process group and session, and the result;
 *   7. execv()s the restart line in the same pid, so HAM's Entity Pid is the pid simd records for the restarted
 *      controller. If execv returns, one E3LAUNCH_EXEC line with its errno, and exit 2.
 * Any refused step: the E3LAUNCH line names it (result=refused:<step>) and the program exits 2 without executing
 * anything; it never execs as another type, as another user or as root. Whether a non-root process may make the
 * derived transition under the enforcing policy is UNVERIFIED (R334): block A runs in open mode and cannot show a
 * refusal (R322's lesson); block B shows it.
 */
#include <dlfcn.h>
#include <errno.h>
#include <fcntl.h>
#include <pwd.h>
#include <secpol/secpol.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <unistd.h>

#define E3_CONF "/data/crashlab/e3/e3-ham.conf"
#define E3_OUT "/data/crashlab/out"
#define E3_USER "ctl_user"
#define E3_TAG "ctl"
#define E3_TYPE "default__ctl"

static char line_out[1024];

static void add(const char *fmt, const char *s, long long v)
{
    size_t n = strlen(line_out);

    if (n < sizeof line_out) {
        if (s != NULL) {
            snprintf(line_out + n, sizeof line_out - n, fmt, s);
        } else {
            snprintf(line_out + n, sizeof line_out - n, fmt, v);
        }
    }
}

/* The value of the conf file's one restart_line= line; 0 on success, -1 with why set otherwise. */
static int read_restart_line(char *out, size_t n, const char **why)
{
    FILE *f = fopen(E3_CONF, "r");
    char buf[512];
    int found = 0;

    if (f == NULL) {
        *why = "conf_open";
        return -1;
    }
    while (fgets(buf, sizeof buf, f) != NULL) {
        if (strncmp(buf, "restart_line=", 13) == 0) {
            size_t len;

            if (found++ > 0) {
                break;
            }
            buf[strcspn(buf, "\r\n")] = '\0';
            len = strlen(buf + 13);
            if (len >= n) {   /* too long for out: refused, never cut short */
                found = 2;
                break;
            }
            memcpy(out, buf + 13, len + 1);
        }
    }
    fclose(f);
    if (found != 1 || out[0] != '/' || strchr(out, ' ') != NULL) {
        *why = "conf_restart_line";
        return -1;
    }
    return 0;
}

int main(int argc, char **argv)
{
    char restart[256] = "";
    char path[96];
    const char *why = NULL;
    const char *type0 = "?";
    const char *type = "?";
    struct timespec ts;
    unsigned long long t0;
    int fd, oerr = 0, pwerr = 0, grc = -2, gerr = 0, urc = -2, uerr = 0, trc = -2, terr = 0, tnerr = 0;
    uid_t want_uid = (uid_t)-1;
    gid_t want_gid = (gid_t)-1;
    struct passwd *pw;
    void *lib;
    __typeof__(&secpol_transition_type) p_tr = NULL;
    __typeof__(&secpol_open) p_open = NULL;
    __typeof__(&secpol_type_id) p_id = NULL;
    __typeof__(&secpol_get_type_name) p_name = NULL;
    secpol_file_t *h = NULL;
    const char *name;

    clock_gettime(CLOCK_MONOTONIC, &ts);
    t0 = (unsigned long long)ts.tv_sec * 1000000000ULL + (unsigned long long)ts.tv_nsec;
    snprintf(path, sizeof path, E3_OUT "/e3_launch.%d.txt", (int)getpid());
    fd = open(path, O_WRONLY | O_CREAT | O_EXCL | O_CLOEXEC, 0644);
    if (read_restart_line(restart, sizeof restart, &why) != 0) {
        goto done;
    }
    if (argc != 2 || strcmp(argv[1], restart) != 0) {
        why = "args";
        goto done;
    }
    if (fd < 0) {
        why = "record_open";
        goto done;
    }

    /* 2. libsecpol and the policy handle, while this pid runs as HAM started it; the type it started with (data) */
    lib = dlopen("libsecpol.so.1", RTLD_NOW);
    if (lib == NULL) {
        why = "dlopen_libsecpol";
        goto done;
    }
    p_tr = (__typeof__(p_tr))dlsym(lib, "secpol_transition_type");
    p_open = (__typeof__(p_open))dlsym(lib, "secpol_open");
    p_id = (__typeof__(p_id))dlsym(lib, "secpol_type_id");
    p_name = (__typeof__(p_name))dlsym(lib, "secpol_get_type_name");
    if (p_tr == NULL || p_open == NULL || p_id == NULL || p_name == NULL) {
        why = "dlsym_libsecpol";
        goto done;
    }
    errno = 0;
    h = p_open(NULL, SECPOL_USE_AS_DEFAULT);
    if (h == NULL) {
        oerr = errno != 0 ? errno : EINVAL;
        why = "secpol_open";
        goto done;
    }
    name = p_name(h, p_id());
    if (name != NULL) {
        type0 = name;
    }

    /* 3. the ids: ctl_user's gid, then its uid (as the runner looks them up; abilities of default__ham__run, R340) */
    errno = 0;
    pw = getpwnam(E3_USER);
    if (pw == NULL) {
        pwerr = errno != 0 ? errno : ENOENT;
        why = "getpwnam";
        goto done;
    }
    want_uid = pw->pw_uid;
    want_gid = pw->pw_gid;
    errno = 0;
    grc = setgid(want_gid);
    gerr = grc == 0 ? 0 : errno;
    if (grc != 0) {
        why = "setgid";
        goto done;
    }
    errno = 0;
    urc = setuid(want_uid);
    uerr = urc == 0 ? 0 : errno;
    if (urc != 0) {
        why = "setuid";
        goto done;
    }

    /* 4. the type: the runner's tag, derived from default__ham__run (R340) */
    errno = 0;
    trc = p_tr(NULL, E3_TAG, 0);
    terr = trc == 0 ? 0 : errno;
    if (trc != 0) {
        why = "transition";
        goto done;
    }

    /* 5. the read-back: type, then the ids */
    name = p_name(h, p_id());
    if (name == NULL) {
        tnerr = ESRCH;
        why = "type_name";
        goto done;
    }
    type = name;
    if (strcmp(type, E3_TYPE) != 0) {
        why = "type_not_" E3_TYPE;
        goto done;
    }
    if (getuid() != want_uid || geteuid() != want_uid || getgid() != want_gid || getegid() != want_gid ||
        getuid() == 0 || geteuid() == 0) {
        why = "ids_read_back";
        goto done;
    }

done:
    snprintf(line_out, sizeof line_out, "E3LAUNCH pid=%d ppid=%d mono_ns=%llu argc=%d", (int)getpid(), (int)getppid(),
             t0, argc);
    add(" arg1=%s", argc >= 2 ? argv[1] : "none", 0);
    add(" restart_line=%s", restart[0] != '\0' ? restart : "none", 0);
    add(" secpol_open_errno=%lld", NULL, oerr);
    add(" type0=%s", type0, 0);
    add(" getpwnam_errno=%lld", NULL, pwerr);
    add(" want_uid=%lld", NULL, (long long)(int)want_uid);
    add(" want_gid=%lld", NULL, (long long)(int)want_gid);
    add(" setgid_rc=%lld", NULL, grc);
    add(" setgid_errno=%lld", NULL, gerr);
    add(" setuid_rc=%lld", NULL, urc);
    add(" setuid_errno=%lld", NULL, uerr);
    add(" transition_rc=%lld", NULL, trc);
    add(" transition_errno=%lld", NULL, terr);
    add(" type=%s", type, 0);
    add(" type_errno=%lld", NULL, tnerr);
    add(" uid=%lld", NULL, (long long)(int)getuid());
    add(" euid=%lld", NULL, (long long)(int)geteuid());
    add(" gid=%lld", NULL, (long long)(int)getgid());
    add(" egid=%lld", NULL, (long long)(int)getegid());
    add(" pgid=%lld", NULL, (long long)(int)getpgid(0));
    add(" sid=%lld", NULL, (long long)(int)getsid(0));
    if (why != NULL) {
        add(" result=refused:%s\n", why, 0);
    } else {
        add(" result=%s\n", "exec", 0);
    }
    if (fd >= 0) {
        (void)!write(fd, line_out, strlen(line_out));
    }
    if (why != NULL) {
        return 2;
    }
    {
        char *const nargv[] = { restart, NULL };

        execv(restart, nargv);
    }
    snprintf(line_out, sizeof line_out, "E3LAUNCH_EXEC pid=%d errno=%d\n", (int)getpid(), errno);
    (void)!write(fd, line_out, strlen(line_out));
    return 2;
}
