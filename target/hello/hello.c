/*
 * T-01 M1: the smallest target program. It prints one line so the boot log shows that a binary built here
 * with qcc ran on the QNX target.
 */
#include <stdio.h>
#include <sys/utsname.h>

int main(void)
{
    struct utsname u;

    if (uname(&u) != 0) {
        perror("hello: uname");
        return 1;
    }
    if (printf("hello from crashlab: %s %s %s\n", u.sysname, u.release, u.machine) < 0) {
        return 1;
    }
    return fflush(stdout) == 0 ? 0 : 1;
}
