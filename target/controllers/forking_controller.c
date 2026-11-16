/*
 * forking_controller (T-03b, matrix row I2; the card's "escaper", named neutrally at the owner's request). A
 * DELIBERATE containment mutation, labelled as such: it forks a child that leaves the controller's process group
 * (setpgid), so that killing only the original process group would miss it (Codex finding B-T03a-03). The lab's
 * cleanup must end every process the controller started -- here, every process of the controller's dedicated user --
 * so the escaped child is reaped too (R87). Both the parent and the child run under that user.
 *
 * The parent drives nothing (it idles; the motor lease stops the robot). The child leaves the group and keeps
 * running. `group_gone` keeps its meaning (no process of the original group is left). What shows the child ended is
 * the runner's pid check, `escaped_gone` (kill(pid, 0) fails with ESRCH); `user_gone` says only that the cleanup
 * helper ran as the user and sent the signal, ANDed with `escaped_gone` here (R121; docs/isolation.md).
 */
#include <signal.h>
#include <stdio.h>
#include <time.h>
#include <unistd.h>

static void idle_forever(const char *who)
{
    printf("forking_controller: %s running, pid=%d pgid=%d\n", who, (int)getpid(), (int)getpgrp());
    fflush(stdout);
    for (;;) {
        struct timespec ts = { 1, 0 };

        nanosleep(&ts, NULL);
    }
}

int main(void)
{
    pid_t child = fork();

    if (child < 0) {
        printf("forking_controller: fork failed\n");
        fflush(stdout);
        idle_forever("parent");
    }
    if (child == 0) {
        setpgid(0, 0);   /* leave the controller's process group: killpg(-pgid) would miss this child */
        idle_forever("escaped child");
    }
    /* R96 #2: the parent reports the escaped child's pid (from fork, reliable) so the runner can confirm it is gone
     * after cleanup (kill(pid, 0) == -1 && ESRCH); containment is proven, not assumed. */
    printf("forking_controller: escaped_child_pid=%d\n", (int)child);
    fflush(stdout);
    idle_forever("parent");
    return 0;
}
