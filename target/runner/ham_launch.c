/*
 * ham_launch (T-07b, R332 Q-L1 (a), R334's order, R346; docs/evidence/T-07b/stop-3-design.md section (c)): HAM's -s
 * program in the lab image. HAM runs every restart as `ham_launch <restart line>` in a pid it spawns (root, in the
 * type HAM's children start in, default__ham__run: R340). This program decides nothing about when or whether to
 * restart: HAM does (R332). It is part of the lab's HAM set-up, not a QNX part. Written for the lab from the steps of
 * E3's scratch launcher (docs/evidence/T-07b/e3/e3_launch.c). In order:
 *   1. it reads LAB_HAM_CONF whole with ham_conf.h (a file that does not parse is refused), and refuses unless its
 *      arguments are exactly the restart_line;
 *   2. it opens its record <launch_records>/ham_launch.<pid>.txt (O_CREAT | O_EXCL | O_CLOEXEC: the program it execs
 *      does not inherit it, T-04b F-3);
 *   3. it opens the policy handle (secpol_open(NULL, SECPOL_USE_AS_DEFAULT), CLAUDE.md's T-01 M5 lesson) while it still
 *      runs as HAM started it, and records the type it started with (type0, data only);
 *   4. setgid(), then setuid(), to ctl_user's gid and uid (getpwnam, as the runner's lookup_ctl_user);
 *   5. secpol_transition_type(NULL, "ctl", 0): the runner's tag, by `derive_type default__ham__run ctl default__ctl`
 *      (the lab policy's T-07b part, R340's P1);
 *   6. reads back its type, uid, euid, gid and egid, and refuses unless the type is default__ctl and the four ids are
 *      ctl_user's, the uid not 0;
 *   7. writes one line to its record, its keys in this order: HAMLAUNCH pid= ppid= mono_ns= type0= setgid= setuid=
 *      transition= type= uid= euid= gid= egid= pgid= sid= result=<exec|refused:<step>> (setgid=, setuid= and
 *      transition= are ok, failed:<errno> or none when not reached);
 *   8. execv()s the restart line in the same pid, so HAM's entity pid is the pid simd records for the restarted
 *      controller. If execv returns: one HAMLAUNCH_EXEC line with its errno, and exit 2.
 * Any refused step exits 2 and runs nothing; it never execs as another type, as another user or as root. libsecpol is
 * reached through dlopen, as the runner reaches it.
 */
#include <dlfcn.h>
#include <errno.h>
#include <fcntl.h>
#include <pwd.h>
#include <secpol/secpol.h>
#include <stdarg.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <unistd.h>

#include "ham_conf.h"

#define LAUNCH_USER "ctl_user"
#define LAUNCH_TAG "ctl"
#define LAUNCH_TYPE "default__ctl"

static char rec[1024];

/* Append to the record line; the line is never cut silently: a full buffer ends it with "..." and the caller's
 * result still follows (the line's fields are bounded: the longest is far below 1024 bytes). */
static void put(const char *fmt, ...) __attribute__((format(printf, 1, 2)));

static void put(const char *fmt, ...)
{
    size_t n = strlen(rec);
    va_list ap;

    if (n + 1 < sizeof rec) {
        va_start(ap, fmt);
        vsnprintf(rec + n, sizeof rec - n, fmt, ap);
        va_end(ap);
    }
}

static void put_step(const char *key, int reached, int rc, int err)
{
    if (!reached) {
        put(" %s=none", key);
    } else if (rc == 0) {
        put(" %s=ok", key);
    } else {
        put(" %s=failed:%d", key, err);
    }
}

int main(int argc, char **argv)
{
    static char text[4097];
    struct ham_conf conf;
    char why_conf[200];
    char path[sizeof conf.launch_records + 32];
    const char *why = NULL;
    const char *type0 = "none";
    const char *type = "none";
    struct timespec ts;
    unsigned long long t0;
    FILE *f;
    size_t n;
    int fd = -1;
    int g_reached = 0, g_rc = -1, g_err = 0, u_reached = 0, u_rc = -1, u_err = 0, t_reached = 0, t_rc = -1, t_err = 0;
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

    /* 1. the configuration, whole, and the arguments */
    f = fopen(LAB_HAM_CONF, "rb");
    if (f == NULL) {
        return 2;   /* no configuration: no record folder is known */
    }
    n = fread(text, 1, sizeof text, f);
    if (ferror(f) || n == sizeof text) {
        fclose(f);
        return 2;
    }
    fclose(f);
    if (ham_conf_parse(text, n, &conf, why_conf, sizeof why_conf) != 0) {
        return 2;
    }
    if (argc != 2 || strcmp(argv[1], conf.restart_line) != 0) {
        why = "args";
    }

    /* 2. the record */
    snprintf(path, sizeof path, "%s/ham_launch.%d.txt", conf.launch_records, (int)getpid());
    fd = open(path, O_WRONLY | O_CREAT | O_EXCL | O_CLOEXEC, 0644);
    if (fd < 0) {
        return 2;   /* no record can be written: nothing runs */
    }
    if (why != NULL) {
        goto done;
    }

    /* 3. libsecpol and the policy handle, while this pid runs as HAM started it; the type it started with */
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
    h = p_open(NULL, SECPOL_USE_AS_DEFAULT);
    if (h == NULL) {
        why = "secpol_open";
        goto done;
    }
    name = p_name(h, p_id());
    if (name != NULL) {
        type0 = name;
    }

    /* 4. the ids: ctl_user's gid, then its uid */
    pw = getpwnam(LAUNCH_USER);
    if (pw == NULL) {
        why = "getpwnam";
        goto done;
    }
    want_uid = pw->pw_uid;
    want_gid = pw->pw_gid;
    g_reached = 1;
    errno = 0;
    g_rc = setgid(want_gid);
    g_err = g_rc == 0 ? 0 : errno;
    if (g_rc != 0) {
        why = "setgid";
        goto done;
    }
    u_reached = 1;
    errno = 0;
    u_rc = setuid(want_uid);
    u_err = u_rc == 0 ? 0 : errno;
    if (u_rc != 0) {
        why = "setuid";
        goto done;
    }

    /* 5. the type: the runner's tag, derived from default__ham__run */
    t_reached = 1;
    errno = 0;
    t_rc = p_tr(NULL, LAUNCH_TAG, 0);
    t_err = t_rc == 0 ? 0 : errno;
    if (t_rc != 0) {
        why = "transition";
        goto done;
    }

    /* 6. the read-back: the type, then the ids */
    name = p_name(h, p_id());
    if (name == NULL) {
        why = "type_name";
        goto done;
    }
    type = name;
    if (strcmp(type, LAUNCH_TYPE) != 0) {
        why = "type";
        goto done;
    }
    if (getuid() != want_uid || geteuid() != want_uid || getgid() != want_gid || getegid() != want_gid ||
        getuid() == 0 || geteuid() == 0) {
        why = "ids";
        goto done;
    }

done:
    /* 7. the record's one line */
    rec[0] = '\0';
    put("HAMLAUNCH pid=%d ppid=%d mono_ns=%llu type0=%s", (int)getpid(), (int)getppid(), t0, type0);
    put_step("setgid", g_reached, g_rc, g_err);
    put_step("setuid", u_reached, u_rc, u_err);
    put_step("transition", t_reached, t_rc, t_err);
    put(" type=%s uid=%d euid=%d gid=%d egid=%d pgid=%d sid=%d", type, (int)getuid(), (int)geteuid(), (int)getgid(),
        (int)getegid(), (int)getpgid(0), (int)getsid(0));
    if (why != NULL) {
        put(" result=refused:%s\n", why);
    } else {
        put(" result=exec\n");
    }
    (void)!write(fd, rec, strlen(rec));
    if (why != NULL) {
        return 2;
    }

    /* 8. the restart line, in this pid */
    {
        char *const nargv[] = { conf.restart_line, NULL };

        execv(conf.restart_line, nargv);
    }
    rec[0] = '\0';
    put("HAMLAUNCH_EXEC pid=%d errno=%d\n", (int)getpid(), errno);
    (void)!write(fd, rec, strlen(rec));
    return 2;
}
