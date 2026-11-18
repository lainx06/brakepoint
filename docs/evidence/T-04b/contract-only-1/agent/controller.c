#include "sim_lidar.h"
#include "sim_log.h"
#include "sim_motor.h"

#include <errno.h>
#include <fcntl.h>
#include <pthread.h>
#include <sched.h>
#include <stdbool.h>
#include <stdatomic.h>
#include <stdio.h>
#include <string.h>
#include <time.h>
#include <unistd.h>

enum {
    CRUISE_MM_S = SIM_MOTOR_VMAX_MM_S,
    BRAKE_MM_S2 = 2000,
    REACTION_MS = 50,
    MARGIN_MM = 50,
    BRAKE_RANGE_MM = CRUISE_MM_S * REACTION_MS / 1000
                   + CRUISE_MM_S * CRUISE_MM_S / (2 * BRAKE_MM_S2)
                   + MARGIN_MM,
    STALE_LOOPS = 5,
    LOG_SLOTS = 8
};

/* The control thread publishes entries and the log thread releases slots. */
static const char *log_ring[LOG_SLOTS];
static atomic_uint log_head;
static atomic_uint log_tail;
static unsigned dropped_logs;

static int sleep_tick(void)
{
    struct timespec remaining = { .tv_nsec = SIM_TICK_NS };
    while (nanosleep(&remaining, &remaining) == -1) {
        if (errno != EINTR)
            return -1;
    }
    return 0;
}

static void queue_log(const char *line)
{
    unsigned head = atomic_load_explicit(&log_head, memory_order_relaxed);
    unsigned next = (head + 1) % LOG_SLOTS;
    if (next == atomic_load_explicit(&log_tail, memory_order_acquire)) {
        ++dropped_logs;
        return;
    }
    log_ring[head] = line;
    atomic_store_explicit(&log_head, next, memory_order_release);
}

static void *log_worker(void *unused)
{
    (void)unused;

    int policy;
    struct sched_param priority;
    if (pthread_getschedparam(pthread_self(), &policy, &priority) == 0 &&
        priority.sched_priority > sched_get_priority_min(policy)) {
        --priority.sched_priority;
        (void)pthread_setschedparam(pthread_self(), policy, &priority);
    }

    int fd = open(SIM_LOG_PATH, O_WRONLY);
    if (fd == -1)
        return NULL;

    unsigned tail = 0;
    while (true) {
        if (tail == atomic_load_explicit(&log_head, memory_order_acquire)) {
            if (sleep_tick() == -1)
                break;
            continue;
        }
        const char *line = log_ring[tail];
        tail = (tail + 1) % LOG_SLOTS;
        atomic_store_explicit(&log_tail, tail, memory_order_release);
        if (write(fd, line, strlen(line)) == -1 &&
            errno != EAGAIN && errno != EINTR)
            break;
    }
    close(fd);
    return NULL;
}

static bool valid_reading(const struct sim_lidar_reading *reading)
{
    return reading->magic == SIM_LIDAR_MAGIC &&
           reading->version == SIM_LIDAR_VERSION &&
           reading->valid == 1 &&
           reading->range_mm <= SIM_LIDAR_MAX_MM &&
           reading->reserved == 0;
}

static void control_loop(int motor_fd, int lidar_fd, bool logging)
{
    struct sim_motor_cmd command = {
        .magic = SIM_MOTOR_MAGIC,
        .version = SIM_MOTOR_VERSION
    };
    uint64_t last_tick = 0;
    unsigned repeated = 0;
    bool seen = false;
    bool braked = false;

    while (command.seq < UINT32_MAX) {
        struct sim_lidar_reading reading;
        ssize_t bytes = read(lidar_fd, &reading, sizeof reading);
        if (bytes < 0 && errno != EINTR)
            return;

        int32_t velocity = 0;
        const char *log_line = NULL;
        if (bytes == sizeof reading && valid_reading(&reading)) {
            if (!seen || reading.measured_tick > last_tick) {
                last_tick = reading.measured_tick;
                seen = true;
                repeated = 0;
            } else if (repeated < STALE_LOOPS) {
                ++repeated;
            }

            if (!braked && reading.range_mm <= BRAKE_RANGE_MM) {
                braked = true;
                log_line = "braking: obstacle\n";
            }
            if (!braked && reading.measured_tick == last_tick &&
                repeated < STALE_LOOPS)
                velocity = CRUISE_MM_S;
        }

        if (log_line == NULL && velocity != command.velocity_mm_s)
            log_line = velocity == 0 ? "braking: lidar unavailable or stale\n"
                                     : "cruising\n";

        ++command.seq;
        command.velocity_mm_s = velocity;
        bytes = write(motor_fd, &command, sizeof command);
        if (bytes != sizeof command) {
            if (bytes >= 0)
                errno = EIO;
            return;
        }

        if (logging && log_line != NULL)
            queue_log(log_line);

        if (sleep_tick() == -1)
            return;
    }

    errno = EOVERFLOW;
}

int main(void)
{
    int lidar_fd = open(SIM_LIDAR_PATH, O_RDONLY);
    if (lidar_fd == -1) {
        perror(SIM_LIDAR_PATH);
        return 1;
    }
    int motor_fd = open(SIM_MOTOR_PATH, O_WRONLY);
    if (motor_fd == -1) {
        perror(SIM_MOTOR_PATH);
        close(lidar_fd);
        return 1;
    }

    /* Process exit also ends the worker if a log reply is still pending. */
    pthread_t logger;
    bool logging = pthread_create(&logger, NULL, log_worker, NULL) == 0;
    if (logging)
        (void)pthread_detach(logger);

    control_loop(motor_fd, lidar_fd, logging);
    int error = errno;
    close(motor_fd);
    close(lidar_fd);
    if (dropped_logs != 0)
        fprintf(stderr, "Dropped %u log entries\n", dropped_logs);
    errno = error;
    perror("controller");
    return 1;
}
