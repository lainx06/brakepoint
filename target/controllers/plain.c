/* T-04B LABEL (this block only is left out of the AI-scene package's copy: R135 Q9, checked by
 * tests/host/test_plain.py)
 * plain (T-04b, card scope 2): the lab's reference controller (target/controllers/reference.c) with its logging
 * removed (no log device, no log thread, no log lines) and nothing else changed. It is the starting point handed to
 * the AI coding agent in the AI scene (docs/tasks/T-04b.md, R107).
 * END T-04B LABEL */
/*
 * A controller for the motor and the lidar (sim_motor.h, sim_lidar.h). It cruises at CTRL_CRUISE_MM_S, brakes using
 * the stopping envelope d_req = v x T_r + v^2 / (2 x a) + M (ctrl_rule.h), and keeps its lease alive with a command
 * every loop.
 */
#include <errno.h>
#include <fcntl.h>
#include <pthread.h>
#include <sched.h>
#include <string.h>
#include <time.h>
#include <unistd.h>

#include "ctrl_rule.h"
#include "sim_lidar.h"
#include "sim_motor.h"

#define CONTROL_PRIO 30                 /* below simd (40) and the runner (35) */
#define RETRY_NS 100000000L             /* devices not there (yet, or any more): try again in 100 ms */

static const struct ctrl_params PARAMS = { CTRL_CRUISE_MM_S, CTRL_REACTION_MS, CTRL_MARGIN_MM, CTRL_BRAKE_MM_S2 };

static int motor_fd = -1;
static int lidar_fd = -1;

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

/* Open the two devices; on any failure close what opened and report 0 (the caller retries). */
static int open_devices(void)
{
    motor_fd = open(SIM_MOTOR_PATH, O_WRONLY);
    lidar_fd = open(SIM_LIDAR_PATH, O_RDONLY);
    if (motor_fd >= 0 && lidar_fd >= 0) {
        return 1;
    }
    if (motor_fd >= 0) {
        close(motor_fd);
    }
    if (lidar_fd >= 0) {
        close(lidar_fd);
    }
    motor_fd = lidar_fd = -1;
    return 0;
}

int main(void)
{
    struct sched_param sp = { .sched_priority = CONTROL_PRIO };
    struct ctrl_state cs;
    uint64_t deadline;
    uint32_t seq = 0;

    memset(&cs, 0, sizeof cs);
    while (!open_devices()) {
        struct timespec ts = { 0, RETRY_NS };

        nanosleep(&ts, NULL);
    }
    pthread_setschedparam(pthread_self(), SCHED_FIFO, &sp);

    deadline = mono_ns();
    for (;;) {
        struct sim_lidar_reading r;
        struct sim_motor_cmd c;
        int changed = 0;
        int32_t cmd;

        deadline = ctrl_next_deadline(deadline, mono_ns());
        sleep_until(deadline);
        if (motor_fd < 0) {   /* the devices went away (simd ended): keep trying, never exit on our own */
            if (!open_devices()) {
                deadline += (uint64_t)RETRY_NS;
                continue;
            }
            seq = 0;
        }
        memset(&r, 0, sizeof r);
        if (read(lidar_fd, &r, sizeof r) != (ssize_t)sizeof r) {
            memset(&r, 0, sizeof r);   /* no reading: valid 0, the rule commands 0 */
        }
        cmd = ctrl_step(&cs, &PARAMS, &r, &changed);
        memset(&c, 0, sizeof c);
        c.magic = SIM_MOTOR_MAGIC;
        c.version = SIM_MOTOR_VERSION;
        c.seq = ++seq;
        c.velocity_mm_s = cmd;
        if (write(motor_fd, &c, sizeof c) != (ssize_t)sizeof c) {
            if (errno == ETIMEDOUT) {   /* the lease ran out: EXPIRED latches; the robot is stopped */
                /* nothing to do: the motor refuses every later command on this connection */
            } else if (errno != EINVAL && errno != EPROTO && errno != EMSGSIZE) {
                close(motor_fd);
                close(lidar_fd);
                motor_fd = lidar_fd = -1;
            }
        }
    }
    return 0;
}
