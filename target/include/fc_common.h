/*
 * Shared helpers for the T-01 feature checks (target/features/fc_*.c).
 *
 * Each check prints exactly one result line:
 *     FEATURE <id> <PASS|FAIL|NOT_AVAILABLE> reason=<word> [key=value ...]
 * <word> and every value contain no spaces, so host/features_table.py can split the line on spaces.
 * Exit status: 0 PASS, 1 FAIL, 3 NOT_AVAILABLE. A check that prints no result line counts as INCONCLUSIVE on the host.
 */
#ifndef FC_COMMON_H
#define FC_COMMON_H

#include <errno.h>
#include <stdint.h>
#include <stdio.h>
#include <time.h>

#define FC_EXIT_PASS 0
#define FC_EXIT_FAIL 1
#define FC_EXIT_NOT_AVAILABLE 3

/* CLOCK_MONOTONIC in nanoseconds. */
static inline uint64_t fc_now_ns(void)
{
    struct timespec ts;

    clock_gettime(CLOCK_MONOTONIC, &ts);
    return (uint64_t)ts.tv_sec * 1000000000ULL + (uint64_t)ts.tv_nsec;
}

/* Sleep for ms milliseconds (CLOCK_MONOTONIC, restarted on EINTR). */
static inline void fc_sleep_ms(unsigned ms)
{
    struct timespec ts = { .tv_sec = ms / 1000U, .tv_nsec = (long)(ms % 1000U) * 1000000L };

    while (clock_nanosleep(CLOCK_MONOTONIC, 0, &ts, &ts) == EINTR) {
    }
}

/* Print the one result line; fmt carries the key=value fields after reason=. */
#define FC_RESULT(id, verdict, reason, ...)                                    \
    do {                                                                       \
        printf("FEATURE %s %s reason=%s ", (id), (verdict), (reason));         \
        printf(__VA_ARGS__);                                                   \
        printf("\n");                                                          \
        fflush(stdout);                                                        \
    } while (0)

#endif /* FC_COMMON_H */
