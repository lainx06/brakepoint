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
#include <stdatomic.h>
#include <stdio.h>
#include <string.h>
#include <time.h>
#include <unistd.h>

#include "ctrl_rule.h"
#include "sim_lidar.h"
#include "sim_motor.h"
#include "sim_log.h"

#define CONTROL_PRIO 30                 /* below simd (40) and the runner (35) */
#define RETRY_NS 100000000L             /* devices not there (yet, or any more): try again in 100 ms */

static const struct ctrl_params PARAMS = { CTRL_CRUISE_MM_S, CTRL_REACTION_MS, CTRL_MARGIN_MM, CTRL_BRAKE_MM_S2 };

static int motor_fd = -1;
static int lidar_fd = -1;

/* Single producer/consumer queue. Full queues drop new records; storage never blocks control. */
#define LOG_CAPACITY 32u
struct diagnostic {
    uint64_t t_ns;
    struct sim_lidar_reading reading;
    uint32_t seq, decision;
    int32_t cmd;
    int write_error;
};
static struct diagnostic log_queue[LOG_CAPACITY];
static atomic_uint log_head, log_tail;
static int logging_enabled;

static void *log_worker(void *unused)
{
    int fd = -1;
    (void)unused;
    for (;;) {
        unsigned tail = atomic_load_explicit(&log_tail, memory_order_relaxed);
        if (tail == atomic_load_explicit(&log_head, memory_order_acquire)) {
            struct timespec pause = { 0, CTRL_PERIOD_NS };
            nanosleep(&pause, NULL);
            continue;
        }
        struct diagnostic d = log_queue[tail % LOG_CAPACITY];
        char line[SIM_LOG_MAX_BYTES];
        int n;

        atomic_store_explicit(&log_tail, tail + 1, memory_order_release);
        n = snprintf(line, sizeof line,
                     "t_ns=%" PRIu64 " seq=%" PRIu32 " valid=%" PRIu32
                     " tick=%" PRIu64 " range_mm=%" PRIu32 " decision=%s cmd_mm_s=%" PRId32
                     " write_error=%d\n",
                     d.t_ns, d.seq, d.reading.valid, d.reading.measured_tick, d.reading.range_mm,
                     ctrl_decision_name(d.decision), d.cmd, d.write_error);
        if (fd < 0) {
            fd = open(SIM_LOG_PATH, O_WRONLY);
        }
        if (fd >= 0 && n > 0 &&
            write(fd, line, (size_t)n < sizeof line ? (size_t)n : sizeof line - 1) < 0) {
            close(fd);
            fd = -1;
        }
    }
    return NULL;
}

static void start_logging(void)
{
    pthread_attr_t attr;
    pthread_t thread;

    /* Explicit ordinary scheduling, even if the controller already has FIFO priority. */
    if (pthread_attr_init(&attr) != 0) {
        return;
    }
    if (pthread_attr_setinheritsched(&attr, PTHREAD_EXPLICIT_SCHED) == 0 &&
        pthread_attr_setschedpolicy(&attr, SCHED_OTHER) == 0 &&
        pthread_attr_setdetachstate(&attr, PTHREAD_CREATE_DETACHED) == 0) {
        logging_enabled = pthread_create(&thread, &attr, log_worker, NULL) == 0;
    }
    pthread_attr_destroy(&attr);
}

static void log_diagnostic(const struct diagnostic *d)
{
    unsigned head = atomic_load_explicit(&log_head, memory_order_relaxed);
    if (!logging_enabled || head - atomic_load_explicit(&log_tail, memory_order_acquire) >= LOG_CAPACITY) {
        return;
    }
    log_queue[head % LOG_CAPACITY] = *d;
    atomic_store_explicit(&log_head, head + 1, memory_order_release);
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

    start_logging();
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
        int write_error = 0;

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
        ssize_t written = write(motor_fd, &c, sizeof c);
        if (written != (ssize_t)sizeof c) {
            write_error = written < 0 ? errno : EIO;
            if (write_error == ETIMEDOUT) {   /* the lease ran out: EXPIRED latches; the robot is stopped */
                /* nothing to do: the motor refuses every later command on this connection */
            } else if (write_error != EINVAL && write_error != EPROTO && write_error != EMSGSIZE) {
                close(motor_fd);
                close(lidar_fd);
                motor_fd = lidar_fd = -1;
            }
        }
        struct diagnostic d = { mono_ns(), r, c.seq, cs.decision, cmd, write_error };
        log_diagnostic(&d);
    }
    return 0;
}
