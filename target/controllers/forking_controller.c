/*
 * forking_controller (T-03b, matrix row I2; the card's "escaper", named neutrally at the owner's request). A
 * DELIBERATE containment mutation, labelled as such: it forks a child that leaves the controller's process group
 * (setpgid), so that killing only the original process group would miss it (Codex finding B-T03a-03). The lab's
 * cleanup must end every process the controller started -- here, every process of the controller's dedicated user --
 * so the escaped child is reaped too (R87). Both the parent and the child run under that user.
 *
 * The parent opens the lidar (so simd witnesses it, R115) and drives nothing (it idles; the motor lease stops the robot).
 * The child leaves the group, prints the result, opens the lidar itself (its own witness, R125 Q3b) and keeps running. `group_gone` keeps its meaning (no process of the original group is left). What shows the child ended is
 * the runner's pid check, `escaped_gone` (kill(pid, 0) fails with ESRCH); `user_gone` says only that the cleanup
 * helper ran as the user and sent the signal, ANDed with `escaped_gone` here (R121; docs/isolation.md).
 */
#include <errno.h>
#include <fcntl.h>
#include <signal.h>
#include <stdio.h>
#include <time.h>
#include <unistd.h>

#include "sim_lidar.h"

/* T-03c (R114): every line this program prints is one of the forms lab_test re-makes into the forking_controller
 * section (docs/trace-format.md); its report is the controller's own word, kept for the record only. */
static void idle_forever(const char *who)
{
    printf("forking_controller: running who=%s pid=%d pgid=%d\n", who, (int)getpid(), (int)getpgrp());
    fflush(stdout);
    for (;;) {
        struct timespec ts = { 1, 0 };

        nanosleep(&ts, NULL);
    }
}

/* T-03c (R115, R125 Q3b): open the lidar read-only and keep it open, so that simd witnesses this process (a CLIENT line
 * with its pid, uid, gid and type from the kernel). The program drives nothing, so without this it would open no
 * device and leave no witness. */
static void open_lidar(const char *who)
{
    int fd = open(SIM_LIDAR_PATH, O_RDONLY);

    printf("forking_controller: lidar_open who=%s rc=%d errno=%d\n", who, fd >= 0 ? 0 : -1, fd >= 0 ? 0 : errno);
    fflush(stdout);
}

int main(void)
{
    pid_t child;

    open_lidar("parent");
    child = fork();
    if (child < 0) {
        printf("forking_controller: fork_failed\n");
        fflush(stdout);
        idle_forever("parent");
    }
    if (child == 0) {
        /* leave the controller's process group: killpg(-pgid) would miss this child. T-03c (R114): the result is
         * checked and printed; if setpgid fails the child stays in the group, and the runner's getpgid reads (not
         * this line) then show no escape. */
        int rc = setpgid(0, 0);
        int e = rc == 0 ? 0 : errno;

        printf("forking_controller: setpgid rc=%d errno=%d pid=%d pgid=%d\n", rc, e, (int)getpid(), (int)getpgrp());
        fflush(stdout);
        open_lidar("child");
        idle_forever("child");
    }
    /* R96 #2: the parent reports the escaped child's pid (from fork) so the runner can confirm it is gone after cleanup
     * (kill(pid, 0) == -1 && ESRCH). T-03c (R114): the runner, not this line, shows the escape (getpgid). */
    printf("forking_controller: escaped_child_pid=%d\n", (int)child);
    fflush(stdout);
    idle_forever("parent");
    return 0;
}
