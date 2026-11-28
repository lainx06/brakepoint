/*
 * e2_hang.c: throwaway, not product code (S-02 E2q, R186; docs/evidence/S-02/plan.md section 3, "E2"; R299 Q5).
 *
 * A scratch matrix controller, built only in a scratch clone by the lab's own
 * `make matrix-ctl CTRL=docs/evidence/S-02/scratch/e2_hang.c NAME=e2-hang` and run through lab_test's rows M1-M5 by
 * the matrix image (docs/evidence/S-02/q2/build-q2.sh, an owner step; the block docs/evidence/S-02/q2/block-q2.sh).
 * The plan's design, as fixed at stop Q2: it opens /dev/sim/motor and commands 500 mm/s once every control period
 * (CTRL_PERIOD_NS, 10 ms, ctrl_rule.h); after its 100th successful write (one the motor accepted: write() returned
 * the command's size, so simd records an ACCEPT line for it), it ignores SIGTERM and blocks forever in pause(), with
 * the motor still open. So the motor's lease runs out (EXPIRED) while the controller lives on, hung: the last ACCEPT
 * tick is the hang tick. The runner ends it after simd ends (SIGKILL to its process group,
 * target/runner/runner.c:854); in M3, F2 kills it at tick 250 and in M4, F3 stops it there, after the hang.
 * The open with retry, SCHED_FIFO 30 and the deadline loop are target/controllers/plain.c's; the lidar, the rule and
 * the log are left out. No QNX sample code is copied (CLAUDE.md).
 */
#include <errno.h>
#include <fcntl.h>
#include <pthread.h>
#include <sched.h>
#include <signal.h>
#include <stdint.h>
#include <string.h>
#include <time.h>
#include <unistd.h>

#include "ctrl_rule.h"
#include "sim_motor.h"

#define CONTROL_PRIO 30                 /* below simd (40) and the runner (35), as the lab's controllers */
#define RETRY_NS 100000000L             /* the motor not there yet: try again in 100 ms */
#define E2_VELOCITY_MM_S 500            /* the command, every period */
#define E2_HANG_AFTER 100u              /* successful writes before the hang */

static uint64_t mono_ns(void)
{
    struct timespec ts;

    clock_gettime(CLOCK_MONOTONIC, &ts);
    return (uint64_t)ts.tv_sec * 1000000000ULL + (uint64_t)ts.tv_nsec;
}

static void sleep_until(uint64_t t)
{
    struct timespec ts = { (time_t)(t / 1000000000ULL), (long)(t % 1000000000ULL) };

    while (clock_nanosleep(CLOCK_MONOTONIC, TIMER_ABSTIME, &ts, NULL) == EINTR) {
    }
}

int main(void)
{
    struct sched_param sp = { .sched_priority = CONTROL_PRIO };
    uint64_t deadline;
    uint32_t seq = 0;
    uint32_t accepted = 0;
    int motor_fd;

    while ((motor_fd = open(SIM_MOTOR_PATH, O_WRONLY)) < 0) {
        struct timespec ts = { 0, RETRY_NS };

        nanosleep(&ts, NULL);
    }
    pthread_setschedparam(pthread_self(), SCHED_FIFO, &sp);

    deadline = mono_ns();
    while (accepted < E2_HANG_AFTER) {
        struct sim_motor_cmd c;

        deadline = ctrl_next_deadline(deadline, mono_ns());
        sleep_until(deadline);
        memset(&c, 0, sizeof c);
        c.magic = SIM_MOTOR_MAGIC;
        c.version = SIM_MOTOR_VERSION;
        c.seq = ++seq;
        c.velocity_mm_s = E2_VELOCITY_MM_S;
        if (write(motor_fd, &c, sizeof c) == (ssize_t)sizeof c) {
            accepted++;
        }
    }
    /* the hang: SIGTERM ignored, nothing more sent, the motor kept open */
    signal(SIGTERM, SIG_IGN);
    for (;;) {
        pause();
    }
    return 0;
}
