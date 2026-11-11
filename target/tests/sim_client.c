/*
 * Test helper for sim_test (T-02): a separate writer process for /dev/sim/motor. Ported from T-01's
 * target/tests/motor_client.c (same behaviour; simd now owns the motor).
 *
 *   sim_client stream <period_ms> <velocity_mm_s>
 *       Opens the motor for writing and sends seq 1, 2, 3, ... every period_ms. After each write it prints one line
 *       "R <seq> <errno>" (errno 0 = accepted) to stdout, unbuffered, so the parent can read the result of the first
 *       command after a SIGCONT. Prints "OPEN <errno>" and exits 2 if the open fails. Runs until killed.
 *   sim_client open_writer
 *       Tries one write-only open and exits with its errno (0 if it succeeded), for the second-writer test.
 */
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

#include "fc_common.h"
#include "sim_motor.h"

static void say(const char *s)
{
    (void)write(STDOUT_FILENO, s, strlen(s));
}

int main(int argc, char **argv)
{
    char line[64];

    if (argc >= 2 && strcmp(argv[1], "open_writer") == 0) {
        int fd = open(SIM_MOTOR_PATH, O_WRONLY);

        return fd < 0 ? errno : 0;
    }
    if (argc != 4 || strcmp(argv[1], "stream") != 0) {
        fprintf(stderr, "usage: sim_client stream <period_ms> <velocity_mm_s> | open_writer\n");
        return 64;
    }
    unsigned period = (unsigned)strtoul(argv[2], NULL, 10);
    int32_t v = (int32_t)strtol(argv[3], NULL, 10);
    int fd = open(SIM_MOTOR_PATH, O_WRONLY);

    if (fd < 0) {
        snprintf(line, sizeof line, "OPEN %d\n", errno);
        say(line);
        return 2;
    }
    for (uint32_t seq = 1;; seq++) {
        struct sim_motor_cmd c = { SIM_MOTOR_MAGIC, SIM_MOTOR_VERSION, seq, v };
        ssize_t r = write(fd, &c, sizeof c);

        snprintf(line, sizeof line, "R %u %d\n", (unsigned)seq, r == (ssize_t)sizeof c ? 0 : (r < 0 ? errno : EIO));
        say(line);
        fc_sleep_ms(period);
    }
}
