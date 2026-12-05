/*
 * lab_spawn.h (T-07b, R333 F1, R346 Q-D5; docs/evidence/T-07b/stop-3-design.md section (e)): what every lab spawn
 * checks before it calls posix_spawn(), used by the runner (simd, the controller, the hog, the set-up program) and by
 * ham_setup (HAM). QNX code (secpol, the spawn attribute getters); its users are checked as source text
 * (tests/host/test_t07b_spawn_source.py).
 *
 *   - lab_policy_decide(): "the image enforces a policy", decided once, before anything starts: libsecpol loads,
 *     LAB_SECPOL_GENERATE does not exist (the lab's own test of an open-mode image: target/features/fc_secpol.c,
 *     target/image/autorun.sh), and secpol_open(NULL, SECPOL_USE_AS_DEFAULT) gives a handle or fails with EBUSY (a
 *     default is installed already; QNX 8.0 secpol.h, secpol_open). That this tells the enforcing lab image from the
 *     open-mode one and from an image with no policy is UNVERIFIED on the target (Q-D5).
 *   - lab_spawn_readback(): after every setter, each attribute is read back with its getter
 *     (posix_spawnattr_getxflags, getpgroup, getcred, getsigmask, getschedpolicy, getschedparam, gettypeid; QNX 8.0
 *     spawn.h) and compared with what was set (each attribute whose flag was set; the flags themselves always). A
 *     getter that fails, or a value that differs, refuses the spawn and
 *     names the attribute. This checks every setter, the ones on lines that mutants and source guards pin included, by
 *     its effect. When a type was asked for and the image enforces a policy, the flags must hold
 *     POSIX_SPAWN_SETTYPEID and the type id must not be 0; secpol_posix_spawnattr_settypeid() "does nothing" and
 *     returns 0 when no policy is in force (secpol.h), so its return alone cannot show that the type took. When no
 *     policy is enforced, the type is not required.
 *     T-11 (R352 D; docs/evidence/T-11/plan.md Q-P5): the flags are compared exactly (the flags read back without
 *     POSIX_SPAWN_SETTYPEID must equal the flags set; POSIX_SPAWN_SETTYPEID must be absent when no type was asked
 *     for), and under an enforced policy the type id must equal the id of the type asked for, looked up before the
 *     spawn with secpol_resolve_name(NULL, name, 0) (lab_type_id), and not SECPOL_INVALID_TYPE. With a type asked
 *     for and no policy enforced the bit may be either: settypeid "does nothing" then (secpol.h).
 */
#ifndef LAB_SPAWN_H
#define LAB_SPAWN_H

#include <dlfcn.h>
#include <errno.h>
#include <sched.h>
#include <secpol/secpol.h>
#include <signal.h>
#include <spawn.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <sys/types.h>
#include <unistd.h>

#define LAB_SECPOL_GENERATE "/dev/secpolgenerate/policy"   /* present in an open-mode (policy-learning) image */

struct lab_policy {
    int libsecpol;      /* libsecpol.so.1 loaded */
    int generate;       /* LAB_SECPOL_GENERATE exists */
    int open_ok;        /* secpol_open(NULL, SECPOL_USE_AS_DEFAULT) gave a handle, or EBUSY */
    int open_errno;     /* its errno when it gave none (0 otherwise) */
    int enforced;       /* libsecpol && !generate && open_ok */
};

static inline void lab_policy_decide(struct lab_policy *p)
{
    void *lib = dlopen("libsecpol.so.1", RTLD_NOW);

    memset(p, 0, sizeof *p);
    p->libsecpol = lib != NULL;
    p->generate = access(LAB_SECPOL_GENERATE, F_OK) == 0;
    if (lib != NULL) {
        __typeof__(&secpol_open) op = (__typeof__(op))dlsym(lib, "secpol_open");

        if (op != NULL) {
            errno = 0;
            if (op(NULL, SECPOL_USE_AS_DEFAULT) != NULL) {
                p->open_ok = 1;
            } else {
                p->open_errno = errno;
                p->open_ok = errno == EBUSY;
            }
        }
    }
    p->enforced = p->libsecpol && !p->generate && p->open_ok;
}

/* The decision as one line's fields, the same wherever it is printed. */
static inline void lab_policy_print(FILE *f, const struct lab_policy *p)
{
    fprintf(f, "policy_enforced=%d libsecpol=%d secpolgenerate=%d secpol_open=%d secpol_open_errno=%d", p->enforced,
            p->libsecpol, p->generate, p->open_ok, p->open_errno);
}

/* What a spawn set, to be read back. */
struct lab_spawn_want {
    uint32_t xflags;          /* the flags given to posix_spawnattr_setxflags */
    pid_t pgroup;             /* with POSIX_SPAWN_SETPGROUP */
    uid_t uid;                /* with POSIX_SPAWN_SETCRED */
    gid_t gid;
    const sigset_t *sigmask;  /* with POSIX_SPAWN_SETSIGMASK */
    int policy;
    int priority;
    int type_wanted;          /* a security type was asked for */
    const char *type_name;    /* T-11 (R352 D): its name, for lab_type_id (NULL when none) */
    int enforced;             /* the image enforces a policy (lab_policy_decide) */
};

#define LAB_SPAWN_WANT_TYPE_NAME 1   /* T-11: tests/host/t11_spawn_host.c builds against the header before and after */

/* T-11 (R352 D): the id of the type named name, as secpol_resolve_name(NULL, name, 0) gives it (flags 0: the type
 * "selected based on the process' current type and the name passed in", QNX 8.0 secpol.h, as settypeid with flags 0
 * selects it), reached through dlopen as the type setter is (R86); SECPOL_INVALID_TYPE when name is NULL, libsecpol
 * does not load or has no such function. */
static inline uint32_t lab_type_id(const char *name)
{
    void *lib = name != NULL ? dlopen("libsecpol.so.1", RTLD_NOW) : NULL;
    __typeof__(&secpol_resolve_name) rn = lib != NULL ? (__typeof__(rn))dlsym(lib, "secpol_resolve_name") : NULL;

    return rn != NULL ? rn(NULL, name, 0) : SECPOL_INVALID_TYPE;
}

/* 0 when every attribute reads back as set; -1 with the attribute's name in *what otherwise. */
static inline int lab_spawn_readback(const posix_spawnattr_t *at, const struct lab_spawn_want *w, const char **what)
{
    uint32_t xf = 0;
    uint32_t tid = 0;
    pid_t pg = -1;
    uid_t uid = (uid_t)-1;
    gid_t gid = (gid_t)-1;
    sigset_t mask;
    int pol = -1;
    struct sched_param sp;

    memset(&sp, 0, sizeof sp);
    sigemptyset(&mask);
    if (posix_spawnattr_getxflags(at, &xf) != 0 ||   /* T-11 (R352 D): exactly the flags set, but SETTYPEID */
        (xf & ~(uint32_t)POSIX_SPAWN_SETTYPEID) != (w->xflags & ~(uint32_t)POSIX_SPAWN_SETTYPEID)) {
        *what = "xflags";
        return -1;
    }
    if ((w->xflags & POSIX_SPAWN_SETPGROUP) != 0 && (posix_spawnattr_getpgroup(at, &pg) != 0 || pg != w->pgroup)) {
        *what = "pgroup";
        return -1;
    }
    if ((w->xflags & POSIX_SPAWN_SETCRED) != 0 &&
        (posix_spawnattr_getcred(at, &uid, &gid) != 0 || uid != w->uid || gid != w->gid)) {
        *what = "cred";
        return -1;
    }
    if ((w->xflags & POSIX_SPAWN_SETSIGMASK) != 0) {
        if (w->sigmask == NULL || posix_spawnattr_getsigmask(at, &mask) != 0) {
            *what = "sigmask";
            return -1;
        }
        for (int s = 1; s <= SIGRTMAX; s++) {
            if (sigismember(&mask, s) != sigismember(w->sigmask, s)) {
                *what = "sigmask";
                return -1;
            }
        }
    }
    if ((w->xflags & POSIX_SPAWN_SETSCHEDULER) != 0 &&
        (posix_spawnattr_getschedpolicy(at, &pol) != 0 || pol != w->policy)) {
        *what = "schedpolicy";
        return -1;
    }
    if ((w->xflags & POSIX_SPAWN_SETSCHEDPARAM) != 0 &&
        (posix_spawnattr_getschedparam(at, &sp) != 0 || sp.sched_priority != w->priority)) {
        *what = "schedparam";
        return -1;
    }
    if (!w->type_wanted && (xf & POSIX_SPAWN_SETTYPEID) != 0) {   /* T-11 (R352 D): no type asked for, none set */
        *what = "typeid";
        return -1;
    }
    if (w->type_wanted && w->enforced) {
        uint32_t want_id = lab_type_id(w->type_name);   /* T-11 (R352 D): the id asked for */

        if ((xf & POSIX_SPAWN_SETTYPEID) == 0 || posix_spawnattr_gettypeid(at, &tid) != 0 || tid == 0 ||
            want_id == SECPOL_INVALID_TYPE || tid != want_id) {
            *what = "typeid";
            return -1;
        }
    }
    return 0;
}

#endif /* LAB_SPAWN_H */
