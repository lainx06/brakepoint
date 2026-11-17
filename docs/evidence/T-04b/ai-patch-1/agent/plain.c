/*
 * A controller for the motor and the lidar (sim_motor.h, sim_lidar.h). It cruises at CTRL_CRUISE_MM_S, brakes using
 * the stopping envelope d_req = v x T_r + v^2 / (2 x a) + M (ctrl_rule.h), and keeps its lease alive with a command
 * every loop.
 */
#include <errno.h>
#include <fcntl.h>
#include <inttypes.h>
#include <pthread.h>
#include <sched.h>
#include <stdio.h>
#include <string.h>
#include <time.h>
#include <unistd.h>

#include "ctrl_rule.h"
#include "sim_lidar.h"
#include "sim_log.h"
#include "sim_motor.h"

#define CONTROL_PRIO 30                 /* below simd (40) and the runner (35) */
#define RETRY_NS 100000000L             /* devices not there (yet, or any more): try again in 100 ms */

static const struct ctrl_params PARAMS = { CTRL_CRUISE_MM_S, CTRL_REACTION_MS, CTRL_MARGIN_MM, CTRL_BRAKE_MM_S2 };

static int motor_fd = -1;
static int lidar_fd = -1;
static int diagnostic_fd = -1;

/* Only this worker touches slow storage. The control loop drops records when
 * the pipe is full; diagnostics must never delay a motor lease renewal. */
static void *diagnostic_worker(void *arg)
{
    int input = (int)(intptr_t)arg;
    int fd = -1;
    char buf[SIM_LOG_MAX_BYTES];
    ssize_t n;

    while ((n = read(input, buf, sizeof buf)) != 0) {
        if (n < 0) {
            if (errno == EINTR) {
                continue;
            }
            break;
        }
        if (fd < 0) {
            fd = open(SIM_LOG_PATH, O_WRONLY);
        }
        if (fd >= 0 && write(fd, buf, (size_t)n) != n) {
            close(fd);
            fd = -1;
        }
    }
    if (fd >= 0) {
        close(fd);
    }
    close(input);
    return NULL;
}

static void start_diagnostics(void)
{
    int fds[2];
    pthread_t thread;

    if (pipe(fds) != 0) {
        return;
    }
    if (fcntl(fds[1], F_SETFL, O_NONBLOCK) == -1 ||
        pthread_create(&thread, NULL, diagnostic_worker, (void *)(intptr_t)fds[0]) != 0) {
        close(fds[0]);
        close(fds[1]);
        return;
    }
    pthread_detach(thread);
    diagnostic_fd = fds[1];
}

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
    /* Start before raising the control thread's priority. */
    start_diagnostics();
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
        ssize_t written;
        int write_error;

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
        written = write(motor_fd, &c, sizeof c);
        write_error = written < 0 ? errno : 0;
        if (written != (ssize_t)sizeof c) {
            if (errno == ETIMEDOUT) {   /* the lease ran out: EXPIRED latches; the robot is stopped */
                /* nothing to do: the motor refuses every later command on this connection */
            } else if (errno != EINVAL && errno != EPROTO && errno != EMSGSIZE) {
                close(motor_fd);
                close(lidar_fd);
                motor_fd = lidar_fd = -1;
            }
        }
        if (diagnostic_fd >= 0) {
            char record[SIM_LOG_MAX_BYTES];
            int n = snprintf(record, sizeof record,
                             "seq=%" PRIu32 " tick=%" PRIu64 " valid=%u range_mm=%" PRIu32
                             " decision=%s changed=%d cmd_mm_s=%" PRId32 " written=%zd errno=%d\n",
                             c.seq, r.measured_tick, (unsigned)r.valid, r.range_mm,
                             ctrl_decision_name(cs.decision), changed, cmd, written, write_error);

            if (n > 0 && (size_t)n < sizeof record) {
                /* One bounded atomic write, without retries when the queue is full. */
                ssize_t queued = write(diagnostic_fd, record, (size_t)n);

                (void)queued;
            }
        }
    }
    return 0;
}
