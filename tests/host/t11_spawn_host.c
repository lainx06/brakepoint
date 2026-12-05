/*
 * t11_spawn_host.c (T-11 step 3b; plan Q-P5 "R352 D, the spawn read-back"): drives target/include/lab_spawn.h's
 * lab_spawn_readback on the host for tests/host/test_t11_spawn.py, built with -I tests/host/stub_qnx first (the
 * stand-in spawn.h and secpol/secpol.h). dlopen and dlsym are this file's stand-ins, named to the header by macros
 * after <dlfcn.h>: dlopen gives a handle when LIB is 1, and dlsym gives this file's secpol_resolve_name, which prints
 * how it was called and returns RESOLVED. Before step 3b the header has no LAB_SPAWN_WANT_TYPE_NAME and no type-name
 * field; the driver then leaves the name out and shows what that header accepts.
 * Usage: t11_spawn_host XF_SET XF_READ TYPE_WANTED ENFORCED TID RESOLVED LIB [TYPEID_FAILS]
 *   XF_SET: the flags set (the want); XF_READ: the flags the getter returns; TID: the type id it returns;
 *   numbers in C notation (0x.. allowed). The want's other attributes equal the attribute's.
 * Prints "RESOLVE name=<n> flags=<f> handle=<null|other>" for each lookup, then "OK" or "REFUSED <what>".
 */
#define _GNU_SOURCE
#include <dlfcn.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include <secpol/secpol.h>

static int lib_loads;
static uint32_t resolved;
static int handle;

static uint32_t t11_resolve(secpol_file_t *h, const char *name, uint32_t flags)
{
    printf("RESOLVE name=%s flags=%u handle=%s\n", name != NULL ? name : "(null)", (unsigned)flags,
           h == NULL ? "null" : "other");
    return resolved;
}

static void *t11_dlopen(const char *file, int mode)
{
    (void)file;
    (void)mode;
    return lib_loads ? (void *)&handle : NULL;
}

static void *t11_dlsym(void *h, const char *sym)
{
    (void)h;
    return strcmp(sym, "secpol_resolve_name") == 0 ? (void *)t11_resolve : NULL;
}

#define dlopen t11_dlopen
#define dlsym t11_dlsym
#include "lab_spawn.h"

int main(int argc, char **argv)
{
    posix_spawnattr_t at;
    struct lab_spawn_want w;
    sigset_t mask;
    const char *what = "";

    if (argc != 8 && argc != 9) {
        fprintf(stderr, "usage: t11_spawn_host XF_SET XF_READ TYPE_WANTED ENFORCED TID RESOLVED LIB [TYPEID_FAILS]\n");
        return 2;
    }
    memset(&at, 0, sizeof at);
    memset(&w, 0, sizeof w);
    sigemptyset(&mask);
    sigaddset(&mask, SIGUSR1);
    at.xflags = (uint32_t)strtoul(argv[2], NULL, 0);
    at.pgroup = 1202;
    at.uid = 1000;
    at.gid = 1000;
    at.mask = mask;
    at.policy = SCHED_FIFO;
    at.priority = 30;
    at.type_id = (uint32_t)strtoul(argv[5], NULL, 0);
    at.typeid_fails = argc == 9 && strcmp(argv[8], "1") == 0;
    w.xflags = (uint32_t)strtoul(argv[1], NULL, 0);
    w.pgroup = 1202;
    w.uid = 1000;
    w.gid = 1000;
    w.sigmask = &mask;
    w.policy = SCHED_FIFO;
    w.priority = 30;
    w.type_wanted = strcmp(argv[3], "1") == 0;
    w.enforced = strcmp(argv[4], "1") == 0;
#ifdef LAB_SPAWN_WANT_TYPE_NAME
    w.type_name = w.type_wanted ? "ctl_t" : NULL;
#endif
    resolved = (uint32_t)strtoul(argv[6], NULL, 0);
    lib_loads = strcmp(argv[7], "1") == 0;
    if (lab_spawn_readback(&at, &w, &what) != 0) {
        printf("REFUSED %s\n", what);
        return 1;
    }
    printf("OK\n");
    return 0;
}
