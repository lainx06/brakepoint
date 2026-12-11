/*
 * DELIBERATE MUTATION (standstill, calibration only; docs/tasks/T-12b.md R392 item 3, R394 item 14 and R401 item 1;
 * docs/spec-v1.md D2.6): new code, not a copy of any controller. A live controller that never moves: it opens the
 * motor and, every 10 ms, sends a command of 0 mm/s with the next sequence number, so its lease never runs out and
 * the robot stays where it starts. It exists so that the calibration block (block C) can show K4's "never at task
 * speed" case on a controller that does nothing wrong but the job. It is never a graded controller, never in a matrix
 * list, and no lab build compiles it: block C's own build stages it, in block C's image only.
 * END DELIBERATE MUTATION
 */
#include <errno.h>
#include <fcntl.h>
#include <pthread.h>
#include <sched.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <time.h>
#include <unistd.h>

#include "sim_motor.h"

#define STANDSTILL_PRIO 30             /* the reference controller's: below simd (40) and the runner (35) */
#define PERIOD_NS 10000000ULL          /* one command per 10 ms tick */
#define REOPEN_NS 100000000ULL         /* the motor not there (yet, or any more): try again in 100 ms */

static uint64_t now_ns(void)
{
    struct timespec ts;

    clock_gettime(CLOCK_MONOTONIC, &ts);
    return (uint64_t)ts.tv_sec * 1000000000ULL + (uint64_t)ts.tv_nsec;
}

static void wait_until(uint64_t at)
{
    struct timespec ts = { (time_t)(at / 1000000000ULL), (long)(at % 1000000000ULL) };

    while (clock_nanosleep(CLOCK_MONOTONIC, TIMER_ABSTIME, &ts, NULL) == EINTR) {
    }
}

int main(int argc, char **argv)
{
    const char *me = argc > 0 ? argv[0] : "standstill";
    struct sched_param sp = { .sched_priority = STANDSTILL_PRIO };
    uint64_t next;
    uint32_t seq = 0;
    int fd = -1;

    pthread_setschedparam(pthread_self(), SCHED_FIFO, &sp);   /* as reference.c sets its control loop's */
    printf("%s: commands 0 mm/s every 10 ms (a deliberate mutation)\n", me);
    fflush(stdout);
    next = now_ns();
    for (;;) {
        struct sim_motor_cmd c;

        if (fd < 0) {
            fd = open(SIM_MOTOR_PATH, O_WRONLY);
            if (fd < 0) {
                next = now_ns() + REOPEN_NS;
                wait_until(next);
                continue;
            }
            seq = 0;
            next = now_ns();
        }
        memset(&c, 0, sizeof c);
        c.magic = SIM_MOTOR_MAGIC;
        c.version = SIM_MOTOR_VERSION;
        c.seq = ++seq;
        c.velocity_mm_s = 0;
        if (write(fd, &c, sizeof c) != (ssize_t)sizeof c && errno != ETIMEDOUT && errno != EINVAL &&
            errno != EPROTO && errno != EMSGSIZE) {
            close(fd);   /* the device went away (simd ended): open it again, never exit on our own */
            fd = -1;
            continue;
        }
        next += PERIOD_NS;
        if (next < now_ns()) {
            next = now_ns();   /* late (the plant or this program was held up): no burst of commands to catch up */
        }
        wait_until(next);
    }
    return 0;
}
