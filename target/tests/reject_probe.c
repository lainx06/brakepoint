/*
 * reject_probe (T-11b, docs/evidence/T-11b/plan.md section 6, "The block"; spec D3.4, D8.5 (a), D8.6 (a)): a lab
 * test program, written from the contract only (docs/device-contract.md; docs/trace-format.md, "REJECT and the
 * allowance records"), never a graded controller. It runs as the controller of the block's flood row (`runner ...
 * --controller reject_probe`, scenario target/tests/fixtures-t11b/b-flood.scn), with no arguments, and prints one line
 * per case to its stdout (the runner's controller.<label>.txt): "PROBE <case> <name>" and the result as key=value
 * fields. It decides nothing: the readout compares its lines with the section's REJECT lines and SUMMARY's
 * reject_total.
 *
 *   r00      the motor status's tick, read until it is 1 or more (the run has started): at most 2000 tries 5 ms apart
 *   r01-r04  one of each refusal that is not the motor's: a 0-byte and a 300-byte log write, a 23-byte lidar read and
 *            a 159-byte scan read (each line: the call's result, OK, SHORT<n> or its errno, and the status's tick)
 *   r05      4200 writes of 11 bytes on the motor: the count of each result, and the status's tick before and after
 *   r06      the version-2 status after them: rejected, accepted and tick
 * The refusals it makes, when each reaches simd: 4 + 4200 = 4204, past REJECT's 4096 records (a 0-byte write may end
 * in libc without reaching simd: the contract allows EINVAL or 0, A10).
 */
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <string.h>
#include <unistd.h>

#include "sim_lidar.h"
#include "sim_log.h"
#include "sim_motor.h"
#include "sim_scan.h"

#define FLOOD 4200
#define FLOOD_BYTES 11

static unsigned char buf[512];

static const char *ename(int e)
{
    static char other[16];

    switch (e) {
    case EOK:
        return "EOK";
    case EINVAL:
        return "EINVAL";
    case EMSGSIZE:
        return "EMSGSIZE";
    case EBADF:
        return "EBADF";
    case EPERM:
        return "EPERM";
    case EACCES:
        return "EACCES";
    case EAGAIN:
        return "EAGAIN";
    case EBUSY:
        return "EBUSY";
    case EIO:
        return "EIO";
    case ENOENT:
        return "ENOENT";
    default:
        snprintf(other, sizeof other, "E%d", e);
        return other;
    }
}

/* The version-2 status into st; 0, or the devctl's error. */
static int status(int motor, struct sim_motor_status *st)
{
    memset(st, 0, sizeof *st);
    return devctl(motor, DCMD_SIM_MOTOR_STATUS, st, sizeof *st, NULL);
}

static unsigned long long tick_of(int motor)
{
    struct sim_motor_status st;

    return status(motor, &st) == EOK ? (unsigned long long)st.tick : 0ull;
}

/* A call's result as the PROBE lines print it: OK when it moved n bytes, SHORT<r> when fewer, else its errno. */
static const char *result(ssize_t r, size_t n, int e)
{
    static char rc[24];

    if (r == (ssize_t)n) {
        snprintf(rc, sizeof rc, "OK");
    } else if (r >= 0) {
        snprintf(rc, sizeof rc, "SHORT%d", (int)r);
    } else {
        snprintf(rc, sizeof rc, "%s", ename(e));
    }
    return rc;
}

static void one(const char *id, const char *name, int motor, int fd, int is_read, size_t n)
{
    ssize_t r;
    int e;

    if (fd < 0) {
        printf("PROBE %s %s bytes=%u rc=SKIPPED\n", id, name, (unsigned)n);
        return;
    }
    memset(buf, 0x41, sizeof buf);
    r = is_read ? read(fd, buf, n) : write(fd, buf, n);
    e = r < 0 ? errno : 0;
    printf("PROBE %s %s bytes=%u rc=%s tick=%llu\n", id, name, (unsigned)n, result(r, n, e), tick_of(motor));
}

static int open_one(const char *id, const char *path, int flags)
{
    int fd = open(path, flags);

    if (fd < 0) {
        printf("PROBE %s open %s rc=%s\n", id, path, ename(errno));
    }
    return fd;
}

int main(void)
{
    struct sim_motor_status st;
    unsigned long long before, after;
    int motor, logf, lidar, scan, tries = 0;
    unsigned ok = 0, emsgsize = 0, other = 0;
    int first_other = 0;

    setvbuf(stdout, NULL, _IOLBF, 0);
    motor = open(SIM_MOTOR_PATH, O_WRONLY);
    if (motor < 0) {
        printf("PROBE r00 motor_open rc=%s\n", ename(errno));
        return 1;
    }
    while (tick_of(motor) < 1ull && tries < 2000) {
        tries++;
        usleep(5000);
    }
    printf("PROBE r00 start tick=%llu tries=%d\n", tick_of(motor), tries);

    logf = open_one("r01", SIM_LOG_PATH, O_WRONLY);
    lidar = open_one("r03", SIM_LIDAR_PATH, O_RDONLY);
    scan = open_one("r04", SIM_SCAN_PATH, O_RDONLY);
    one("r01", "log_write", motor, logf, 0, 0);
    one("r02", "log_write", motor, logf, 0, 300);
    one("r03", "lidar_read", motor, lidar, 1, sizeof(struct sim_lidar_reading) - 1u);
    one("r04", "scan_read", motor, scan, 1, sizeof(struct sim_scan_reading) - 1u);

    memset(buf, 0, sizeof buf);
    before = tick_of(motor);
    for (int i = 0; i < FLOOD; i++) {
        ssize_t r = write(motor, buf, FLOOD_BYTES);

        if (r == FLOOD_BYTES) {
            ok++;
        } else if (r < 0 && errno == EMSGSIZE) {
            emsgsize++;
        } else {
            other++;
            if (first_other == 0) {
                first_other = r < 0 ? errno : -1;
            }
        }
    }
    after = tick_of(motor);
    printf("PROBE r05 motor_flood writes=%d bytes=%d ok=%u emsgsize=%u other=%u first_other=%s tick_before=%llu "
           "tick_after=%llu\n", FLOOD, FLOOD_BYTES, ok, emsgsize, other,
           first_other == 0 ? "none" : first_other < 0 ? "SHORT" : ename(first_other), before, after);
    if (status(motor, &st) == EOK) {
        printf("PROBE r06 status rejected=%llu accepted=%llu tick=%llu\n", (unsigned long long)st.rejected,
               (unsigned long long)st.accepted, (unsigned long long)st.tick);
    } else {
        printf("PROBE r06 status rc=FAILED\n");
    }
    return 0;
}
