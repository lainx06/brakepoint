/*
 * contract_probe (T-11, R366 item 7): a lab test program, written from the contract only (docs/device-contract.md),
 * never a graded controller. It runs as the controller of a row (`runner ... --controller contract_probe`), with no
 * arguments, and prints one line per case to its stdout (the runner's controller.<label>.txt): "PROBE <case> <name>"
 * and the result as key=value fields. It decides nothing: the readout compares each line with the contract's expected
 * result for the row's run (docs/evidence/T-11/probe-expect.txt; a contract-5 run of the 2D form, of the 1D form, or a
 * contract-4 run). Every row runs the same cases in the same order, so one program serves the three kinds of run.
 *
 * Order: no command is accepted before the last write case (c21), so no lease runs and no case meets EXPIRED.
 *   c01-c03  the version-3 DCMDs: status with 151 and 152 bytes, events with 2575 bytes
 *   c04-c09  rejected writes: 11 bytes; 12 bytes version 2; 16 bytes version 1; 16 bytes velocity 2001; 16 bytes yaw
 *            2001 and -2001 (each line: the write's errno and the version-2 status's last_reject_reason after it)
 *   c10      events version 3 with 2576 bytes: the header and every event
 *   c11      64 rejected 12-byte commands (velocity 2001, seq 1000-1063): the ring is full afterwards
 *   c12-c13  events version 3 (2576 bytes) and version 2 (2064 bytes) again: the last event is in the reply's last
 *            bytes, so a reply cut short shows (the buffers are filled with 0xA5 first)
 *   c14-c20  the scan: open for writing, open for reading, reads of 159, 160 and 200 bytes, an unknown devctl (a motor
 *            DCMD) and a write on the read-only fd; c16-c20 print rc=SKIPPED when the scan could not be opened
 *   c21-c22  a 16-byte command with yaw 1 (seq 2000), then the version-3 status
 */
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <string.h>
#include <unistd.h>

#include "sim_motor.h"
#include "sim_scan.h"

#define FILL 0xA5

static struct sim_motor_events3 ev3;
static struct sim_motor_events ev2;

static const char *ename(int e)
{
    static char other[16];

    switch (e) {
    case EOK:
        return "EOK";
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
    case ENOENT:
        return "ENOENT";
    case EPERM:
        return "EPERM";
    case EACCES:
        return "EACCES";
    case ENOTTY:
        return "ENOTTY";
    case EBUSY:
        return "EBUSY";
    case ENOSYS:
        return "ENOSYS";
    case EIO:
        return "EIO";
    default:
        snprintf(other, sizeof other, "E%d", e);
        return other;
    }
}

/* The version-2 status's last_reject_reason, or -1 when the devctl fails. */
static int last_reason(int motor)
{
    struct sim_motor_status st;

    memset(&st, 0, sizeof st);
    return devctl(motor, DCMD_SIM_MOTOR_STATUS, &st, sizeof st, NULL) == EOK ? (int)st.last_reject_reason : -1;
}

static void put_cmd1(unsigned char *b, uint16_t version, uint32_t seq, int32_t v)
{
    struct sim_motor_cmd c = { SIM_MOTOR_MAGIC, version, seq, v };

    memcpy(b, &c, sizeof c);
}

static void put_cmd2(unsigned char *b, uint16_t version, uint32_t seq, int32_t v, int32_t w)
{
    struct sim_motor_cmd2 c = { SIM_MOTOR_MAGIC, version, seq, v, w };

    memcpy(b, &c, sizeof c);
}

/* One write case: the write's result (OK, its errno, or SHORT<n>) and the reason the status shows after it. */
static void wcase(const char *id, const char *name, int motor, const unsigned char *b, size_t n)
{
    ssize_t r = write(motor, b, n);
    int e = r < 0 ? errno : 0;
    char rc[24];

    if (r == (ssize_t)n) {
        snprintf(rc, sizeof rc, "OK");
    } else if (r >= 0) {
        snprintf(rc, sizeof rc, "SHORT%d", (int)r);
    } else {
        snprintf(rc, sizeof rc, "%s", ename(e));
    }
    printf("PROBE %s %s bytes=%u rc=%s reason=%d\n", id, name, (unsigned)n, rc, last_reason(motor));
}

static void status3(const char *id, int motor, size_t n)
{
    struct sim_motor_status3 st;
    int e;

    memset(&st, FILL, sizeof st);
    e = devctl(motor, DCMD_SIM_MOTOR_STATUS3, &st, n, NULL);
    if (e != EOK) {
        printf("PROBE %s status3 nbytes=%u rc=%s\n", id, (unsigned)n, ename(e));
        return;
    }
    printf("PROBE %s status3 nbytes=%u rc=EOK struct_version=%u state=%u writer=%u reason=%u seq=%u cmd_v=%d cmd_w=%d "
           "plant=%u wmax=%d accel=%u brake=%u age_max=%u yaw_accel=%u reserved=%u tick=%llu\n", id, (unsigned)n,
           st.struct_version, st.state, st.writer_connected, st.last_reject_reason, st.last_accepted_seq,
           (int)st.commanded_velocity_mm_s, (int)st.cmd_w_mrad_s, st.plant, (int)st.wmax_mrad_s, st.accel_mm_s2,
           st.brake_mm_s2, st.age_max_ticks, st.yaw_accel_mrad_s2, st.reserved, (unsigned long long)st.tick);
}

/* Events version 3 with n bytes; all = 1 prints every event, else the first and the last of the ring. */
static void events3(const char *id, int motor, size_t n, int all)
{
    int e;

    memset(&ev3, FILL, sizeof ev3);
    e = devctl(motor, DCMD_SIM_MOTOR_EVENTS3, &ev3, n, NULL);
    if (e != EOK) {
        printf("PROBE %s events3 nbytes=%u rc=%s\n", id, (unsigned)n, ename(e));
        return;
    }
    printf("PROBE %s events3 nbytes=%u rc=EOK total=%llu count=%u struct_version=%u\n", id, (unsigned)n,
           (unsigned long long)ev3.total, ev3.count, ev3.struct_version);
    for (uint32_t i = 0; i < ev3.count && i < SIM_MOTOR_EVENT_RING; i++) {
        const struct sim_motor_event3 *v = &ev3.ev[i];

        if (all || i == 0 || i + 1 == ev3.count) {
            printf("PROBE %se%u event3 type=%u seq=%u v=%d reason=%u yaw=%d reserved=%u tick=%llu\n", id, i, v->type,
                   v->seq, (int)v->velocity_mm_s, v->reason, (int)v->yaw_rate_mrad_s, v->reserved,
                   (unsigned long long)v->tick);
        }
    }
}

static void events2(const char *id, int motor)
{
    int e;

    memset(&ev2, FILL, sizeof ev2);
    e = devctl(motor, DCMD_SIM_MOTOR_EVENTS, &ev2, sizeof ev2, NULL);
    if (e != EOK) {
        printf("PROBE %s events2 nbytes=%u rc=%s\n", id, (unsigned)sizeof ev2, ename(e));
        return;
    }
    printf("PROBE %s events2 nbytes=%u rc=EOK total=%llu count=%u struct_version=%u\n", id, (unsigned)sizeof ev2,
           (unsigned long long)ev2.total, ev2.count, ev2.struct_version);
    for (uint32_t i = 0; i < ev2.count && i < SIM_MOTOR_EVENT_RING; i++) {
        const struct sim_motor_event *v = &ev2.ev[i];

        if (i == 0 || i + 1 == ev2.count) {
            printf("PROBE %se%u event2 type=%u seq=%u v=%d reason=%u tick=%llu\n", id, i, v->type, v->seq,
                   (int)v->velocity_mm_s, v->reason, (unsigned long long)v->tick);
        }
    }
}

static void scan_read(const char *id, int scan, size_t n)
{
    unsigned char buf[200];
    struct sim_scan_reading r;
    ssize_t got;

    if (scan < 0) {
        printf("PROBE %s scan_read%u rc=SKIPPED\n", id, (unsigned)n);
        return;
    }
    memset(buf, FILL, sizeof buf);
    got = read(scan, buf, n);
    if (got < 0) {
        printf("PROBE %s scan_read%u rc=%s\n", id, (unsigned)n, ename(errno));
        return;
    }
    memcpy(&r, buf, sizeof r);
    printf("PROBE %s scan_read%u rc=OK bytes=%d magic=%u version=%u beams=%u reserved=%u bearing0=%d step=%d valid=%u "
           "measured_tick=%llu beam16=%u\n", id, (unsigned)n, (int)got, r.magic, r.version, r.beams, r.reserved,
           (int)r.bearing0, (int)r.step, r.valid, (unsigned long long)r.measured_tick, r.range_mm[16]);
}

int main(void)
{
    unsigned char b[16];
    struct sim_motor_status3 st;
    int motor, scan, wr, e, einval = 0;

    setvbuf(stdout, NULL, _IOLBF, 0);
    motor = open(SIM_MOTOR_PATH, O_WRONLY);
    if (motor < 0) {
        printf("PROBE c00 open_motor rc=%s\n", ename(errno));
        return 1;
    }
    printf("PROBE c00 open_motor rc=OK\n");
    status3("c01", motor, sizeof st - 1);
    status3("c02", motor, sizeof st);
    events3("c03", motor, sizeof ev3 - 1, 1);

    put_cmd1(b, SIM_MOTOR_VERSION, 4, 0);
    wcase("c04", "w11", motor, b, 11);
    put_cmd1(b, SIM_MOTOR_VERSION2, 5, 0);
    wcase("c05", "w12v2", motor, b, 12);
    put_cmd2(b, SIM_MOTOR_VERSION, 6, 0, 0);
    wcase("c06", "w16v1", motor, b, 16);
    put_cmd2(b, SIM_MOTOR_VERSION2, 7, SIM_MOTOR_VMAX_MM_S + 1, 0);
    wcase("c07", "w16vel", motor, b, 16);
    put_cmd2(b, SIM_MOTOR_VERSION2, 8, 0, SIM_MOTOR_WMAX + 1);
    wcase("c08", "w16yaw", motor, b, 16);
    put_cmd2(b, SIM_MOTOR_VERSION2, 9, 0, -(SIM_MOTOR_WMAX + 1));
    wcase("c09", "w16yawn", motor, b, 16);
    events3("c10", motor, sizeof ev3, 1);

    for (uint32_t i = 0; i < SIM_MOTOR_EVENT_RING; i++) {
        put_cmd1(b, SIM_MOTOR_VERSION, 1000u + i, SIM_MOTOR_VMAX_MM_S + 1);
        einval += write(motor, b, 12) < 0 && errno == EINVAL;
    }
    printf("PROBE c11 burst writes=%u einval=%d reason=%d\n", SIM_MOTOR_EVENT_RING, einval, last_reason(motor));
    events3("c12", motor, sizeof ev3, 0);
    events2("c13", motor);

    wr = open(SIM_SCAN_PATH, O_WRONLY);
    e = wr < 0 ? errno : 0;
    printf("PROBE c14 scan_open_wr rc=%s\n", wr < 0 ? ename(e) : "OK");
    if (wr >= 0) {
        close(wr);
    }
    scan = open(SIM_SCAN_PATH, O_RDONLY);
    e = scan < 0 ? errno : 0;
    printf("PROBE c15 scan_open_rd rc=%s\n", scan < 0 ? ename(e) : "OK");
    scan_read("c16", scan, sizeof(struct sim_scan_reading) - 1);
    scan_read("c17", scan, sizeof(struct sim_scan_reading));
    scan_read("c18", scan, 200);
    if (scan < 0) {
        printf("PROBE c19 scan_devctl rc=SKIPPED\n");
        printf("PROBE c20 scan_write rc=SKIPPED\n");
    } else {
        ssize_t r;

        e = devctl(scan, DCMD_SIM_MOTOR_STATUS3, &st, sizeof st, NULL);
        printf("PROBE c19 scan_devctl rc=%s\n", ename(e));
        r = write(scan, b, 4);
        printf("PROBE c20 scan_write rc=%s\n", r < 0 ? ename(errno) : "OK");
        close(scan);
    }

    put_cmd2(b, SIM_MOTOR_VERSION2, 2000, 0, 1);
    wcase("c21", "w16yaw1", motor, b, 16);
    status3("c22", motor, sizeof st);
    close(motor);
    printf("PROBE c23 end rc=0\n");
    return 0;
}
