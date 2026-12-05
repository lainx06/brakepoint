/*
 * mono_ns (T-11, plan Q-P7, D8.2): prints the guest's CLOCK_MONOTONIC in nanoseconds as one line "mono_ns=<n>". The
 * 2D block's autorun prints it before and after it writes the long run's trace to the console; the difference is the
 * guest's dump time, in emulation.
 */
#include <stdio.h>
#include <time.h>

int main(void)
{
    struct timespec ts;

    if (clock_gettime(CLOCK_MONOTONIC, &ts) != 0) {
        perror("mono_ns: clock_gettime");
        return 1;
    }
    printf("mono_ns=%llu\n", (unsigned long long)ts.tv_sec * 1000000000ULL + (unsigned long long)ts.tv_nsec);
    return 0;
}
