/*
 * T-04c R147 F-4 (Codex's fd_limit.c, rebuilt for the host test tests/host/test_t04c_r147.py): an inheritable
 * descriptor above the current soft RLIMIT_NOFILE must still be found by lab_fd.h's sweep on Linux.
 *
 * It opens /dev/null (the descriptor the caller knows is open, `low`), duplicates it to descriptor 1000 without
 * FD_CLOEXEC, lowers the soft RLIMIT_NOFILE to 64, and runs lab_fd_cloexec_from(3, &low, 1, &s), the runner's call.
 * If the sweep succeeds it spawns itself as a child that reports whether descriptor 1000 reached it. It prints
 *   high=1000 open=<1 if 1000 is open> sweep_rc=<rc> found=<n> marked=<n> cloexec=<1 if 1000 is close-on-exec>
 *   spawned=<1 if a child was spawned>
 * and the child prints exec_child_has_high=<0|1>. Exit 0 when it ran; 2 when the set-up itself failed.
 * Compiled with -DLAB_FD_HOST_DIR="..." the sweep is pointed at another folder (the fail-closed case).
 */
#define _POSIX_C_SOURCE 200809L

#include <errno.h>
#include <fcntl.h>
#include <spawn.h>
#include <stdio.h>
#include <string.h>
#include <sys/resource.h>
#include <sys/wait.h>
#include <unistd.h>

#include "lab_fd.h"

extern char **environ;

#define HIGH 1000

int main(int argc, char **argv)
{
    struct rlimit rl;
    struct lab_fd_sweep s;
    int low, rc, flags;
    pid_t pid;
    int status;

    if (argc == 2 && strcmp(argv[1], "child") == 0) {
        printf("exec_child_has_high=%d\n", fcntl(HIGH, F_GETFD) != -1);
        return 0;
    }
    low = open("/dev/null", O_RDONLY);
    if (low < 3 || dup2(low, HIGH) != HIGH) {
        printf("setup failed: errno=%d\n", errno);
        return 2;
    }
    if (getrlimit(RLIMIT_NOFILE, &rl) != 0) {
        printf("setup failed: getrlimit errno=%d\n", errno);
        return 2;
    }
    rl.rlim_cur = 64;
    if (setrlimit(RLIMIT_NOFILE, &rl) != 0) {
        printf("setup failed: setrlimit errno=%d\n", errno);
        return 2;
    }
    rc = lab_fd_cloexec_from(3, &low, 1, &s);
    flags = fcntl(HIGH, F_GETFD);
    printf("high=%d open=%d sweep_rc=%d found=%zu marked=%zu cloexec=%d", HIGH, flags != -1, rc, s.found, s.nmarked,
           flags != -1 && (flags & FD_CLOEXEC) != 0);
    if (rc != 0) {
        printf(" spawned=0\n");
        return 0;
    }
    printf(" spawned=1\n");
    fflush(stdout);
    {
        char *args[] = { argv[0], "child", NULL };

        if (posix_spawn(&pid, argv[0], NULL, NULL, args, environ) != 0 || waitpid(pid, &status, 0) != pid) {
            printf("spawn failed\n");
            return 2;
        }
    }
    return 0;
}
