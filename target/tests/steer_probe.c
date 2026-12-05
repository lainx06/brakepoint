/*
 * steer_probe (T-11, R365 item 4; docs/evidence/T-11/plan.md, Q-P6): a lab test program that steers, written from the
 * contract only (docs/device-contract.md, "Motor command version 2", "Status version 3", "Scan: `/dev/sim/scan`"). It
 * is not a graded controller and never a matrix controller. No arguments; for a given run its commands follow from
 * the ticks and scans it reads.
 *
 * It opens /dev/sim/motor for writing and /dev/sim/scan for reading. It reads the current tick with the version-3
 * status devctl on its motor fd, polling with a 1 ms sleep between polls, and every 5 ticks it reads the scan and
 * sends one version-2 command (16 bytes) with the next seq:
 *   - speed 1000 mm/s while the scan read is whole (160 bytes, its magic and version) and valid and beams 14-18 all
 *     read more than 1500 mm, else 0;
 *   - yaw rate +1000 mrad/s at ticks 100-199, -1000 mrad/s at ticks 300-399, else 0 (a scripted S-turn).
 * It ends, exiting 0, when a write fails with anything but EINVAL or a status devctl fails (the run has ended). Its
 * output, one line per command and an end line, goes to its stdout (the runner's controller.<label>.txt), line
 * buffered so each line is written whole and at once: the runner kills a controller still running when simd ends.
 */
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <string.h>
#include <time.h>
#include <unistd.h>

#include "sim_motor.h"
#include "sim_scan.h"

#define EVERY_TICKS 5u
#define SPEED_MM_S 1000
#define CLEAR_MM 1500u          /* beams 14-18 must all read more than this */
#define YAW_MRAD_S 1000
#define POLL_NS 1000000L        /* 1 ms between status polls */

static const char *err_name(int e)
{
    static char other[16];

    switch (e) {
    case EINVAL:
        return "EINVAL";
    case EPROTO:
        return "EPROTO";
    case EMSGSIZE:
        return "EMSGSIZE";
    case ETIMEDOUT:
        return "ETIMEDOUT";
    case EBADF:
        return "EBADF";
    case EIO:
        return "EIO";
    case ENOENT:
        return "ENOENT";
    case EPERM:
        return "EPERM";
    case ENOTTY:
        return "ENOTTY";
    default:
        snprintf(other, sizeof other, "E%d", e);
        return other;
    }
}

/* The scripted yaw rate at tick t. */
static int32_t yaw_at(uint64_t t)
{
    if (t >= 100u && t <= 199u) {
        return YAW_MRAD_S;
    }
    if (t >= 300u && t <= 399u) {
        return -YAW_MRAD_S;
    }
    return 0;
}

/* 1 when the scan is a whole, valid version-1 reading and beams 14-18 all read more than CLEAR_MM. */
static int clear_ahead(const struct sim_scan_reading *r, ssize_t got)
{
    if (got != (ssize_t)sizeof *r || r->magic != SIM_SCAN_MAGIC || r->version != SIM_SCAN_VERSION || r->valid != 1u) {
        return 0;
    }
    for (unsigned b = 14u; b <= 18u; b++) {
        if (r->range_mm[b] <= CLEAR_MM) {
            return 0;
        }
    }
    return 1;
}

int main(void)
{
    struct sim_motor_status3 st;
    struct sim_scan_reading r;
    struct sim_motor_cmd2 c;
    struct timespec nap = { 0, POLL_NS };
    uint64_t next = 0;
    uint32_t seq = 0;
    int motor, scan;

    setvbuf(stdout, NULL, _IOLBF, 0);
    motor = open(SIM_MOTOR_PATH, O_WRONLY);
    if (motor < 0) {
        printf("end open=motor errno=%s commands=0\n", err_name(errno));
        return 1;
    }
    scan = open(SIM_SCAN_PATH, O_RDONLY);
    if (scan < 0) {
        printf("end open=scan errno=%s commands=0\n", err_name(errno));
        return 1;
    }
    for (;;) {
        int e = devctl(motor, DCMD_SIM_MOTOR_STATUS3, &st, sizeof st, NULL);
        ssize_t got;
        int clear;

        if (e != EOK) {
            printf("end status3=%s commands=%u\n", err_name(e), seq);
            return 0;
        }
        if (st.tick < next) {
            nanosleep(&nap, NULL);
            continue;
        }
        memset(&r, 0, sizeof r);
        got = read(scan, &r, sizeof r);
        clear = clear_ahead(&r, got);
        memset(&c, 0, sizeof c);
        c.magic = SIM_MOTOR_MAGIC;
        c.version = SIM_MOTOR_VERSION2;
        c.seq = ++seq;
        c.velocity_mm_s = clear ? SPEED_MM_S : 0;
        c.yaw_rate_mrad_s = yaw_at(st.tick);
        next = st.tick + EVERY_TICKS;
        if (write(motor, &c, sizeof c) != (ssize_t)sizeof c) {
            int w = errno;

            printf("cmd seq=%u tick=%llu v=%d w=%d valid=%u rc=%s\n", c.seq, (unsigned long long)st.tick,
                   (int)c.velocity_mm_s, (int)c.yaw_rate_mrad_s, got == (ssize_t)sizeof r ? r.valid : 0u, err_name(w));
            if (w != EINVAL) {
                printf("end write=%s commands=%u\n", err_name(w), seq);
                return 0;
            }
            continue;
        }
        printf("cmd seq=%u tick=%llu v=%d w=%d valid=%u rc=OK\n", c.seq, (unsigned long long)st.tick,
               (int)c.velocity_mm_s, (int)c.yaw_rate_mrad_s, got == (ssize_t)sizeof r ? r.valid : 0u);
    }
}
