/*
 * run_launch.h (T-11 step 3a; plan Q-P5, R352 E1): the runner's reading of HAM's launcher records
 * (<launch_records>/ham_launch.<pid>.txt), moved out of target/runner/runner.c so that a host test can drive it
 * (tests/host/test_t11_launch.py, with tests/host/run_launch_host.c). launch_list and launch_pid_of are runner.c's at
 * ebb52d2 byte for byte; launch_restarted is main's restarted-set loop with its body unchanged but for
 * hc.launch_records, which is dir here, and its indent. Portable C: dirent.h, stdio.h, string.h, sys/types.h and
 * run_faults.h (rf_number); no simulator code. Step 3b adds launch_overflowed (R352 E1).
 */
#ifndef RUN_LAUNCH_H
#define RUN_LAUNCH_H

#include <dirent.h>
#include <stdio.h>
#include <string.h>
#include <sys/types.h>

#include "run_faults.h"

#ifndef LAUNCH_MAX
#define LAUNCH_MAX 64                    /* T-07b: launcher records looked at in one listing (runner.c's value) */
#endif

/* T-07b: the pids of the launcher's records in dir (ham_launch.<pid>.txt, the pid 1-9 digits), at most max of them
 * kept; returns how many there are (-1 when dir cannot be read). */
static int launch_list(const char *dir, pid_t *pids, int max)
{
    DIR *d = opendir(dir);
    struct dirent *e;
    int n = 0;

    if (d == NULL) {
        return -1;
    }
    while ((e = readdir(d)) != NULL) {
        const char *s = e->d_name;
        size_t len = strlen(s);
        unsigned v;

        if (len > 15 && strncmp(s, "ham_launch.", 11) == 0 && strcmp(s + len - 4, ".txt") == 0 &&
            rf_number(s + 11, len - 15, &v) && v > 1u) {
            if (n < max) {
                pids[n] = (pid_t)v;
            }
            n++;
        }
    }
    closedir(d);
    return n;
}

/* T-07b: the pid= of the HAMLAUNCH line in dir/ham_launch.<name_pid>.txt, read by whole key (" pid=", 1-9 digits,
 * ended by a space or the line's end); -1 when there is none. */
static pid_t launch_pid_of(const char *dir, pid_t name_pid)
{
    char path[512];
    char line[512];
    FILE *f;
    pid_t pid = -1;

    snprintf(path, sizeof path, "%s/ham_launch.%d.txt", dir, (int)name_pid);
    f = fopen(path, "r");
    if (f == NULL) {
        return -1;
    }
    while (pid < 0 && fgets(line, sizeof line, f) != NULL) {
        const char *k = strncmp(line, "HAMLAUNCH ", 10) == 0 ? strstr(line, " pid=") : NULL;
        size_t n = k != NULL ? strcspn(k + 5, " \n") : 0;
        unsigned v;

        if (k != NULL && rf_number(k + 5, n, &v) && v > 1u) {
            pid = (pid_t)v;
        }
    }
    fclose(f);
    return pid;
}

/* T-11 step 3a: main's restarted-set loop (T-07b), moved: the records in launch1[0 .. nlaunch1) that are not in
 * launch0[0 .. nlaunch0), each named on stderr when its HAMLAUNCH pid= is not its name's pid, kept in restarted (room
 * for LAUNCH_MAX); returns how many it kept. */
static int launch_restarted(const char *dir, const pid_t *launch0, int nlaunch0, const pid_t *launch1, int nlaunch1,
                            pid_t *restarted)
{
    int nrestarted = 0;

    for (int i = 0; i < nlaunch1 && i < LAUNCH_MAX; i++) {
        int seen = 0;

        for (int j = 0; j < nlaunch0 && j < LAUNCH_MAX; j++) {
            seen = seen || launch0[j] == launch1[i];
        }
        if (!seen) {
            pid_t lp = launch_pid_of(dir, launch1[i]);

            if (lp != launch1[i]) {
                fprintf(stderr, "runner: launcher record ham_launch.%d.txt: HAMLAUNCH pid=%d\n", (int)launch1[i],
                        (int)lp);
            }
            restarted[nrestarted++] = launch1[i];   /* the record's name is the launcher's pid (it execs) */
        }
    }
    return nrestarted;
}

/* T-11 step 3b (R352 E1; R366 item 8): 1 when either listing counted more records than it keeps (LAUNCH_MAX). Then
 * the kept lists are not the whole folder: a restarted controller's record can be missing from the set, and an
 * earlier record missing from launch0 can be in it. The runner prints restarted_pid=overflow, signals none of the
 * pids it kept (step 3c, launch_signalled) and exits 9. RUN_LAUNCH_OVERFLOWED names it for
 * tests/host/run_launch_host.c, which builds against the header before and after step 3b. */
#define RUN_LAUNCH_OVERFLOWED 1
static inline int launch_overflowed(int nlaunch0, int nlaunch1)
{
    return nlaunch0 > LAUNCH_MAX || nlaunch1 > LAUNCH_MAX;
}

/* T-11 step 3c (R367, Q-S3b-1): how many pids of the restarted set the runner signals after the run (SIGKILL, then
 * kill(pid, 0) until each is gone): every one, or none in an overflow, where a record the runner cannot tie to this
 * row may name a pid that now belongs to another process. reap_user still ends the controller's own user's
 * processes. RUN_LAUNCH_SIGNALLED names it for tests/host/run_launch_host.c. */
#define RUN_LAUNCH_SIGNALLED 1
static inline int launch_signalled(int nrestarted, int overflow)
{
    return overflow ? 0 : nrestarted;
}

#endif /* RUN_LAUNCH_H */
