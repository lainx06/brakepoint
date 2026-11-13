/*
 * log_client (T-03a): the writer of lab_test's log rows, started by the runner like a controller (or by lab_test
 * itself for L1). Not a controller: it never drives the robot. Our own code; it uses only the contract headers.
 *
 *   log_client stream   two connections to /dev/sim/log, two threads on each; every thread writes a 32-byte line,
 *                       waits for the reply, and writes the next, until a write fails (simd ended). Row L2.
 *   log_client block    opens /dev/sim/motor for writing (so its end shows as a WRITER close in the trace) and
 *                       /dev/sim/log, writes one line (which waits log_latency_ticks), then waits to be killed. L3.
 *   log_client idle     waits to be signalled (L1's process group for an armed F3).
 * It never exits on its own after its work: the runner (or lab_test) stops its group.
 */
#include <errno.h>
#include <fcntl.h>
#include <pthread.h>
#include <stdio.h>
#include <string.h>
#include <time.h>
#include <unistd.h>

#include "sim_log.h"
#include "sim_motor.h"

#define THREADS 4

static int fds[2] = { -1, -1 };

static void nap_ms(long ms)
{
    struct timespec ts = { ms / 1000, (ms % 1000) * 1000000L };

    nanosleep(&ts, NULL);
}

static void wait_forever(void)
{
    for (;;) {
        nap_ms(1000);
    }
}

static int open_retry(const char *path, int flags)
{
    for (int i = 0; i < 200; i++) {   /* up to 2 s */
        int fd = open(path, flags);

        if (fd >= 0) {
            return fd;
        }
        nap_ms(10);
    }
    return -1;
}

static void *writer(void *arg)
{
    int fd = fds[(int)(long)arg % 2];
    char line[33];
    unsigned n = 0;

    for (;;) {
        snprintf(line, sizeof line, "thread %ld write %08u ........", (long)arg, n++);
        if (write(fd, line, 32) != 32) {
            return NULL;   /* simd ended (or the device refused): stop */
        }
    }
}

int main(int argc, char **argv)
{
    if (argc == 2 && strcmp(argv[1], "stream") == 0) {
        pthread_t t[THREADS];

        fds[0] = open_retry(SIM_LOG_PATH, O_WRONLY);
        fds[1] = open_retry(SIM_LOG_PATH, O_WRONLY);
        if (fds[0] < 0 || fds[1] < 0) {
            fprintf(stderr, "log_client: cannot open %s: %s\n", SIM_LOG_PATH, strerror(errno));
            return 1;
        }
        for (long i = 0; i < THREADS; i++) {
            pthread_create(&t[i], NULL, writer, (void *)i);
        }
        wait_forever();
    }
    if (argc == 2 && strcmp(argv[1], "block") == 0) {
        int motor = open_retry(SIM_MOTOR_PATH, O_WRONLY);
        int log = open_retry(SIM_LOG_PATH, O_WRONLY);

        if (motor < 0 || log < 0) {
            fprintf(stderr, "log_client: cannot open the devices: %s\n", strerror(errno));
            return 1;
        }
        if (write(log, "block: this write waits for its reply\n", 39) != 39) {
            fprintf(stderr, "log_client: the write returned: %s\n", strerror(errno));
        }
        wait_forever();
    }
    if (argc == 2 && strcmp(argv[1], "idle") == 0) {
        wait_forever();
    }
    fprintf(stderr, "usage: log_client stream|block|idle\n");
    return 2;
}
