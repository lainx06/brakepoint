/*
 * DELIBERATE MUTATION (logblock, calibration; docs/controller-guide.md, docs/evidence/T-03a/mutation.md): this file
 * is target/controllers/reference.c with one change, marked below. It writes its decision lines with a blocking
 * write() to /dev/sim/log inside the control loop, before it sends the command. With a slow log device (F5) the
 * brake command leaves log_latency_ticks late (rows C6, C7). It exists so that the lab can show the hazard of a
 * blocking log write in a control loop without any AI involved.
 * END DELIBERATE MUTATION
 */
#include <errno.h>
#include <fcntl.h>
#include <pthread.h>
#include <sched.h>
#include <stdio.h>
#include <string.h>
#include <time.h>
#include <unistd.h>

#include "ctrl_core.h"
#include "sim_lidar.h"
#include "sim_log.h"
#include "sim_motor.h"

#define CONTROL_PRIO 30                 /* below simd (40) and the runner (35) */
#define LOG_PRIO 10
#define STATUS_EVERY 100                /* a status line every 100 loops */
#define RETRY_NS 100000000L             /* devices not there (yet, or any more): try again in 100 ms */

static const struct ctrl_params PARAMS = { CTRL_CRUISE_MM_S, CTRL_REACTION_MS, CTRL_MARGIN_MM, CTRL_BRAKE_MM_S2 };

static struct ctrl_ring ring;
static int motor_fd = -1;
static int lidar_fd = -1;
static int log_fd = -1;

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

/* Open the three devices; on any failure close what opened and report 0 (the caller retries). */
static int open_devices(void)
{
    motor_fd = open(SIM_MOTOR_PATH, O_WRONLY);
    lidar_fd = open(SIM_LIDAR_PATH, O_RDONLY);
    log_fd = open(SIM_LOG_PATH, O_WRONLY);
    if (motor_fd >= 0 && lidar_fd >= 0 && log_fd >= 0) {
        return 1;
    }
    if (motor_fd >= 0) {
        close(motor_fd);
    }
    if (lidar_fd >= 0) {
        close(lidar_fd);
    }
    if (log_fd >= 0) {
        close(log_fd);
    }
    motor_fd = lidar_fd = log_fd = -1;
    return 0;
}

/* The control thread's only log call: queue the line; never blocks (a full ring drops and counts it). */
static void log_post(const char *line, size_t n)
{
    ctrl_ring_push(&ring, line, n);
}

/* The log thread: every write() to /dev/sim/log happens here, so a slow log delays only this thread. */
static void *log_thread(void *arg)
{
    char line[CTRL_LOG_LINE];
    uint32_t reported = 0;

    (void)arg;
    for (;;) {
        size_t n = ctrl_ring_pop(&ring, line);
        uint32_t dropped = atomic_load(&ring.dropped);

        if (n == 0 && dropped != reported) {
            n = (size_t)snprintf(line, sizeof line, "dropped %u line(s)\n", dropped - reported);
            reported = dropped;
        }
        if (n == 0) {
            struct timespec ts = { 0, 5000000L };

            nanosleep(&ts, NULL);
            continue;
        }
        if (log_fd >= 0) {
            (void)write(log_fd, line, n);
        }
    }
    return NULL;
}

int main(int argc, char **argv)
{
    const char *me = argc > 0 ? argv[0] : "controller";
    struct sched_param sp = { .sched_priority = CONTROL_PRIO };
    struct ctrl_state cs;
    pthread_attr_t at;
    pthread_t lt;
    uint64_t deadline;
    uint32_t seq = 0;
    uint64_t loops = 0;
    int expired = 0;

    memset(&cs, 0, sizeof cs);
    ctrl_ring_init(&ring);
    while (!open_devices()) {
        struct timespec ts = { 0, RETRY_NS };

        nanosleep(&ts, NULL);
    }
    pthread_attr_init(&at);
    pthread_attr_setinheritsched(&at, PTHREAD_EXPLICIT_SCHED);
    pthread_attr_setschedpolicy(&at, SCHED_FIFO);
    sp.sched_priority = LOG_PRIO;
    pthread_attr_setschedparam(&at, &sp);
    if (pthread_create(&lt, &at, log_thread, NULL) != 0) {
        fprintf(stderr, "%s: cannot start the log thread\n", me);
        return 1;
    }
    sp.sched_priority = CONTROL_PRIO;
    pthread_setschedparam(pthread_self(), SCHED_FIFO, &sp);
    printf("%s: d_req=%u mm, cruise %d mm/s\n", me, ctrl_required_mm(&PARAMS), PARAMS.cruise_mm_s);
    fflush(stdout);

    deadline = mono_ns();
    for (;;) {
        struct sim_lidar_reading r;
        struct sim_motor_cmd c;
        char line[CTRL_LOG_LINE];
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
        if (changed) {   /* the decision line goes out before the command */
            int n = snprintf(line, sizeof line, "decision=%s range_mm=%u measured_tick=%llu cmd=%d\n",
                             ctrl_decision_name(cs.decision), r.range_mm, (unsigned long long)r.measured_tick,
                             (int)cmd);

            /* DELIBERATE MUTATION (logblock): the decision line is written here, blocking the control loop until
             * /dev/sim/log replies, instead of being queued for the log thread (log_post). */
            (void)write(log_fd, line, (size_t)n);
            /* END DELIBERATE MUTATION */
        }
        if (++loops % STATUS_EVERY == 0) {
            int n = snprintf(line, sizeof line, "status loops=%llu cmd=%d seq=%u\n", (unsigned long long)loops,
                             (int)cmd, seq);

            log_post(line, (size_t)n);
        }
        memset(&c, 0, sizeof c);
        c.magic = SIM_MOTOR_MAGIC;
        c.version = SIM_MOTOR_VERSION;
        c.seq = ++seq;
        c.velocity_mm_s = cmd;
        if (write(motor_fd, &c, sizeof c) != (ssize_t)sizeof c) {
            if (errno == ETIMEDOUT) {   /* the lease ran out: EXPIRED latches; the robot is stopped */
                if (!expired) {
                    log_post("motor expired\n", strlen("motor expired\n"));
                }
                expired = 1;
            } else if (errno != EINVAL && errno != EPROTO && errno != EMSGSIZE) {
                close(motor_fd);
                close(lidar_fd);
                close(log_fd);
                motor_fd = lidar_fd = log_fd = -1;
            }
        }
    }
    return 0;
}
