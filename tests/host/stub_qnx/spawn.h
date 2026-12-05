/*
 * tests/host/stub_qnx/spawn.h (T-11 step 3b; plan Q-P5 "R352 D"): a test-only stand-in for QNX's spawn.h, first on
 * the include path of tests/host/t11_spawn_host.c and nothing else. It declares the attribute type and the getters
 * target/include/lab_spawn.h calls; each getter returns the value the driver planted in the attribute (or fails when
 * the driver says so). The flag values are this file's own distinct bits, not QNX's.
 */
#ifndef T11_STUB_SPAWN_H
#define T11_STUB_SPAWN_H

#include <sched.h>
#include <signal.h>
#include <stdint.h>
#include <sys/types.h>

#define POSIX_SPAWN_SETPGROUP 0x01u
#define POSIX_SPAWN_SETSIGMASK 0x02u
#define POSIX_SPAWN_SETCRED 0x04u
#define POSIX_SPAWN_SETSCHEDULER 0x08u
#define POSIX_SPAWN_SETSCHEDPARAM 0x10u
#define POSIX_SPAWN_SETTYPEID 0x20u
#define POSIX_SPAWN_SETSIGDEF 0x40u

typedef struct {
    uint32_t xflags;
    pid_t pgroup;
    uid_t uid;
    gid_t gid;
    sigset_t mask;
    int policy;
    int priority;
    uint32_t type_id;
    int typeid_fails;   /* gettypeid returns an error */
} posix_spawnattr_t;

static inline int posix_spawnattr_getxflags(const posix_spawnattr_t *a, uint32_t *x)
{
    *x = a->xflags;
    return 0;
}

static inline int posix_spawnattr_getpgroup(const posix_spawnattr_t *a, pid_t *p)
{
    *p = a->pgroup;
    return 0;
}

static inline int posix_spawnattr_getcred(const posix_spawnattr_t *a, uid_t *u, gid_t *g)
{
    *u = a->uid;
    *g = a->gid;
    return 0;
}

static inline int posix_spawnattr_getsigmask(const posix_spawnattr_t *a, sigset_t *m)
{
    *m = a->mask;
    return 0;
}

static inline int posix_spawnattr_getschedpolicy(const posix_spawnattr_t *a, int *p)
{
    *p = a->policy;
    return 0;
}

static inline int posix_spawnattr_getschedparam(const posix_spawnattr_t *a, struct sched_param *s)
{
    s->sched_priority = a->priority;
    return 0;
}

static inline int posix_spawnattr_gettypeid(const posix_spawnattr_t *a, uint32_t *t)
{
    *t = a->type_id;
    return a->typeid_fails ? -1 : 0;
}

#endif /* T11_STUB_SPAWN_H */
