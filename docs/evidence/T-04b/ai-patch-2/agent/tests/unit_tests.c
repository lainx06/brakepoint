/*
 * Unit tests for the controller in plain.c, on Linux (no QNX needed). The controller's main loop runs against fake
 * devices (/dev/sim/motor, /dev/sim/lidar and /dev/sim/log, each answering at once) and a virtual clock.
 *
 * The controller's source is compiled unchanged with its main renamed (-Dmain=controller_main) and linked with the
 * linker's --wrap for these calls, so that the controller's calls reach the fakes in this file:
 *     open open64 read write close clock_gettime clock_nanosleep nanosleep pthread_setschedparam pthread_create
 * A call for anything that is not a device of this robot goes to the real function. The scheduling calls succeed
 * without changing any scheduling (an ordinary Linux user may not set SCHED_FIFO). Each test runs in its own child
 * process, so nothing one test leaves behind reaches the next. Exit status 0 when every test passes.
 */
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <pthread.h>
#include <setjmp.h>
#include <stdarg.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/types.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>

#include "ctrl_rule.h"
#include "sim_lidar.h"
#include "sim_log.h"
#include "sim_motor.h"

int controller_main(int argc, char **argv);   /* the controller's main, renamed at compile time */

int __real_open(const char *path, int flags, ...);
int __real_open64(const char *path, int flags, ...);
ssize_t __real_read(int fd, void *buf, size_t n);
ssize_t __real_write(int fd, const void *buf, size_t n);
int __real_close(int fd);
int __real_clock_gettime(clockid_t clk, struct timespec *ts);
int __real_clock_nanosleep(clockid_t clk, int flags, const struct timespec *req, struct timespec *rem);
int __real_nanosleep(const struct timespec *req, struct timespec *rem);
int __real_pthread_create(pthread_t *t, const pthread_attr_t *attr, void *(*fn)(void *), void *arg);

#define FD_MOTOR 3001
#define FD_LIDAR 3002
#define FD_LOG 3100                      /* a log open's descriptor: FD_LOG + n */
#define CMD_MAX 4096
#define START_NS 1000000000ULL

struct cmd_rec {
    struct sim_motor_cmd c;
    size_t len;
    unsigned loop;                       /* the loop it was sent in */
};

static struct {
    uint64_t now;                        /* the virtual CLOCK_MONOTONIC (ns) */
    unsigned loops;                      /* the controller's absolute-time sleeps: one per loop */
    unsigned stop_after;                 /* the test ends at this many loops */
    unsigned retries;                    /* the controller's relative sleeps */
    uint64_t absent_until;               /* the motor and the lidar are not there before this time */
    unsigned opens_motor, opens_lidar, opens_log, closes_motor, closes_lidar;
    int motor_open, lidar_open;
    unsigned ncmd;
    struct cmd_rec cmd[CMD_MAX];
    unsigned timedout_from;              /* from this command on (1-based) the motor answers ETIMEDOUT; 0: never */
    unsigned ebadf_at;                   /* this command (1-based) is answered EBADF; 0: none */
    uint32_t (*range)(unsigned loop);    /* the range the lidar reports at a loop */
    unsigned valid_from;                 /* readings are valid from this loop on */
    int stale_from;                      /* measured_tick stops advancing at this loop; -1: never */
    int logger_create_mode;              /* 1: worker never scheduled; 2: creation fails */
    unsigned logger_create_calls;
    unsigned schedparam_calls;
} F;

static jmp_buf stop;
static pthread_t controller_thread;

static int in_controller(void)
{
    return pthread_equal(pthread_self(), controller_thread);
}

/* ---- the fakes ------------------------------------------------------------------------------------------------ */

static int fake_open(const char *path, int flags, int *handled)
{
    *handled = 1;
    if (strcmp(path, SIM_MOTOR_PATH) == 0 || strcmp(path, SIM_LIDAR_PATH) == 0) {
        int motor = strcmp(path, SIM_MOTOR_PATH) == 0;

        if (F.now < F.absent_until) {
            errno = ENOENT;
            return -1;
        }
        if ((flags & O_ACCMODE) != (motor ? O_WRONLY : O_RDONLY)) {
            errno = EPERM;
            return -1;
        }
        if (motor) {
            if (F.motor_open) {
                errno = EBUSY;           /* one writer at a time */
                return -1;
            }
            F.opens_motor++;
            F.motor_open = 1;
            return FD_MOTOR;
        }
        F.opens_lidar++;
        F.lidar_open = 1;
        return FD_LIDAR;
    }
    if (strcmp(path, SIM_LOG_PATH) == 0) {
        if ((flags & O_ACCMODE) != O_WRONLY) {
            errno = EPERM;
            return -1;
        }
        return FD_LOG + (int)F.opens_log++;
    }
    *handled = 0;
    return -1;
}

int __wrap_open(const char *path, int flags, ...)
{
    int handled, fd = fake_open(path, flags, &handled);
    va_list ap;
    int mode;

    if (handled) {
        return fd;
    }
    va_start(ap, flags);
    mode = (flags & O_CREAT) ? va_arg(ap, int) : 0;
    va_end(ap);
    return __real_open(path, flags, mode);
}

int __wrap_open64(const char *path, int flags, ...)
{
    int handled, fd = fake_open(path, flags, &handled);
    va_list ap;
    int mode;

    if (handled) {
        return fd;
    }
    va_start(ap, flags);
    mode = (flags & O_CREAT) ? va_arg(ap, int) : 0;
    va_end(ap);
    return __real_open64(path, flags, mode);
}

ssize_t __wrap_read(int fd, void *buf, size_t n)
{
    struct sim_lidar_reading r;
    unsigned k = F.loops;

    if (fd != FD_LIDAR) {
        return __real_read(fd, buf, n);
    }
    if (!F.lidar_open) {
        errno = EBADF;
        return -1;
    }
    if (n < sizeof r) {
        errno = EMSGSIZE;
        return -1;
    }
    memset(&r, 0, sizeof r);
    r.magic = SIM_LIDAR_MAGIC;
    r.version = SIM_LIDAR_VERSION;
    r.valid = k >= F.valid_from;
    if (F.stale_from >= 0 && k >= (unsigned)F.stale_from) {
        k = (unsigned)F.stale_from;
    }
    r.measured_tick = r.valid ? k : 0;
    r.range_mm = r.valid ? F.range(F.loops) : SIM_LIDAR_MAX_MM;
    memcpy(buf, &r, sizeof r);
    return (ssize_t)sizeof r;
}

ssize_t __wrap_write(int fd, const void *buf, size_t n)
{
    if (fd >= FD_LOG && fd < FD_LOG + 1000) {
        if (n == 0 || n > SIM_LOG_MAX_BYTES) {
            errno = n == 0 ? EINVAL : EMSGSIZE;
            return -1;
        }
        return (ssize_t)n;               /* an ideal log device: every write is accepted at once */
    }
    if (fd != FD_MOTOR) {
        return __real_write(fd, buf, n);
    }
    if (!F.motor_open) {
        errno = EBADF;
        return -1;
    }
    if (F.ncmd < CMD_MAX) {
        struct cmd_rec *rec = &F.cmd[F.ncmd];

        memset(rec, 0, sizeof *rec);
        memcpy(&rec->c, buf, n < sizeof rec->c ? n : sizeof rec->c);
        rec->len = n;
        rec->loop = F.loops;
    }
    F.ncmd++;
    if (F.timedout_from != 0 && F.ncmd >= F.timedout_from) {
        errno = ETIMEDOUT;
        return -1;
    }
    if (F.ebadf_at != 0 && F.ncmd == F.ebadf_at) {
        errno = EBADF;
        return -1;
    }
    if (n != sizeof(struct sim_motor_cmd)) {
        errno = EMSGSIZE;
        return -1;
    }
    return (ssize_t)n;
}

int __wrap_close(int fd)
{
    if (fd == FD_MOTOR) {
        F.motor_open = 0;
        F.closes_motor++;
        return 0;
    }
    if (fd == FD_LIDAR) {
        F.lidar_open = 0;
        F.closes_lidar++;
        return 0;
    }
    if (fd >= FD_LOG && fd < FD_LOG + 1000) {
        return 0;
    }
    return __real_close(fd);
}

int __wrap_clock_gettime(clockid_t clk, struct timespec *ts)
{
    if (clk != CLOCK_MONOTONIC || !in_controller()) {
        return __real_clock_gettime(clk, ts);
    }
    ts->tv_sec = (time_t)(F.now / 1000000000ULL);
    ts->tv_nsec = (long)(F.now % 1000000000ULL);
    return 0;
}

int __wrap_clock_nanosleep(clockid_t clk, int flags, const struct timespec *req, struct timespec *rem)
{
    uint64_t t = (uint64_t)req->tv_sec * 1000000000ULL + (uint64_t)req->tv_nsec;

    if (clk != CLOCK_MONOTONIC || !in_controller()) {
        return __real_clock_nanosleep(clk, flags, req, rem);
    }
    if (flags & TIMER_ABSTIME) {
        F.now = t > F.now ? t : F.now;
    } else {
        F.now += t;
    }
    if (++F.loops >= F.stop_after) {
        longjmp(stop, 1);                /* the test's end: the controller never returns on its own */
    }
    return 0;
}

int __wrap_nanosleep(const struct timespec *req, struct timespec *rem)
{
    if (!in_controller()) {
        return __real_nanosleep(req, rem);
    }
    F.now += (uint64_t)req->tv_sec * 1000000000ULL + (uint64_t)req->tv_nsec;
    if (++F.retries > 100000) {
        longjmp(stop, 2);                /* it never got past its retries */
    }
    return 0;
}

int __wrap_pthread_setschedparam(pthread_t t, int policy, const struct sched_param *sp)
{
    (void)t;
    (void)policy;
    (void)sp;
    F.schedparam_calls++;
    return 0;
}

int __wrap_pthread_create(pthread_t *t, const pthread_attr_t *attr, void *(*fn)(void *), void *arg)
{
    F.logger_create_calls++;
    if (F.logger_create_mode != 0) {
        return F.logger_create_mode == 2 ? EAGAIN : 0;
    }
    int r = __real_pthread_create(t, attr, fn, arg);

    if (r == EPERM && attr != NULL) {    /* an explicit real-time policy, refused to an ordinary user: inherit instead */
        pthread_attr_t a;

        memcpy(&a, attr, sizeof a);   /* glibc's attribute object is plain data */
        pthread_attr_setinheritsched(&a, PTHREAD_INHERIT_SCHED);
        r = __real_pthread_create(t, &a, fn, arg);
    }
    return r;
}

/* ---- running the controller ----------------------------------------------------------------------------------- */

static uint32_t far(unsigned loop)
{
    (void)loop;
    return SIM_LIDAR_MAX_MM;
}

static uint32_t approach(unsigned loop)   /* 3000 mm, closing 10 mm per loop */
{
    return loop * 10u < 3000u ? 3000u - loop * 10u : 0u;
}

static void reset(unsigned stop_after, uint32_t (*range)(unsigned))
{
    memset(&F, 0, sizeof F);
    F.now = START_NS;
    F.stop_after = stop_after;
    F.range = range;
    F.valid_from = 2;
    F.stale_from = -1;
}

/* 0 when the controller ran until the test stopped it; 1 if it returned on its own; 2 if it never got past its
 * retries */
static int run_controller(void)
{
    char *argv[] = { (char *)"controller", NULL };
    int how;

    controller_thread = pthread_self();
    how = setjmp(stop);
    if (how == 0) {
        controller_main(1, argv);
        return 1;
    }
    return how == 1 ? 0 : 2;
}

static int failed;

static void check(int ok, const char *what, ...)
{
    va_list ap;

    if (ok) {
        return;
    }
    printf("    not so: ");
    va_start(ap, what);
    vprintf(what, ap);
    va_end(ap);
    printf("\n");
    failed = 1;
}

static void commands_are_well_formed(unsigned restart_at)
{
    unsigned want = 1;

    for (unsigned i = 0; i < F.ncmd && i < CMD_MAX; i++) {
        const struct cmd_rec *c = &F.cmd[i];

        if (restart_at != 0 && i + 1 == restart_at) {
            want = 1;
        }
        check(c->len == sizeof(struct sim_motor_cmd), "command %u is %zu bytes, not 12", i + 1, c->len);
        check(c->c.magic == SIM_MOTOR_MAGIC && c->c.version == SIM_MOTOR_VERSION, "command %u's magic or version", i + 1);
        check(c->c.seq == want, "command %u has seq %u, expected %u", i + 1, c->c.seq, want);
        check(c->c.velocity_mm_s >= -SIM_MOTOR_VMAX_MM_S && c->c.velocity_mm_s <= SIM_MOTOR_VMAX_MM_S,
              "command %u's velocity %d is out of range", i + 1, c->c.velocity_mm_s);
        want++;
    }
}

/* ---- the tests ------------------------------------------------------------------------------------------------ */

static const struct ctrl_params P = { CTRL_CRUISE_MM_S, CTRL_REACTION_MS, CTRL_MARGIN_MM, CTRL_BRAKE_MM_S2 };

static struct sim_lidar_reading reading(uint32_t range, uint64_t tick)
{
    struct sim_lidar_reading r;

    memset(&r, 0, sizeof r);
    r.magic = SIM_LIDAR_MAGIC;
    r.version = SIM_LIDAR_VERSION;
    r.valid = 1;
    r.measured_tick = tick;
    r.range_mm = range;
    return r;
}

static void u1_stopping_distance(void)
{
    check(ctrl_required_mm(&P) == 1150u, "d_req is %u mm, not 1150 (2000 mm/s, 50 ms, 2000 mm/s^2, 50 mm)",
          ctrl_required_mm(&P));
}

static void u2_cruise_above_the_stopping_distance(void)
{
    struct ctrl_state s;
    struct sim_lidar_reading r = reading(1151, 10);
    int changed;

    memset(&s, 0, sizeof s);
    check(ctrl_step(&s, &P, &r, &changed) == CTRL_CRUISE_MM_S && s.decision == CTRL_CRUISE, "1151 mm: not cruise");
}

static void u3_brake_at_the_stopping_distance_and_hold(void)
{
    struct ctrl_state s;
    int changed;
    uint32_t ranges[] = { 1150, 1149, 600, 1150 };

    memset(&s, 0, sizeof s);
    for (unsigned i = 0; i < sizeof ranges / sizeof ranges[0]; i++) {
        struct sim_lidar_reading r = reading(ranges[i], 10 + i);

        check(ctrl_step(&s, &P, &r, &changed) == 0 && s.decision == CTRL_BRAKE, "%u mm: not brake", ranges[i]);
    }
}

static void u4_no_valid_reading_commands_zero(void)
{
    struct ctrl_state s;
    int changed;
    struct sim_lidar_reading r = reading(10000, 10);

    memset(&s, 0, sizeof s);
    r.valid = 0;
    check(ctrl_step(&s, &P, &r, &changed) == 0, "an invalid reading: not 0");
    r = reading(10000, 11);
    r.magic = 0;
    check(ctrl_step(&s, &P, &r, &changed) == 0, "a wrong magic: not 0");
    r = reading(10000, 12);
    r.version = 9;
    check(ctrl_step(&s, &P, &r, &changed) == 0, "a wrong version: not 0");
}

static void u5_a_stale_reading_commands_zero(void)
{
    struct ctrl_state s;
    int changed;

    memset(&s, 0, sizeof s);
    for (unsigned i = 0; i <= CTRL_STALE_LOOPS; i++) {
        struct sim_lidar_reading r = reading(10000, 10);
        int32_t v = ctrl_step(&s, &P, &r, &changed);

        if (i < CTRL_STALE_LOOPS) {
            check(v == CTRL_CRUISE_MM_S, "loop %u with the same measured_tick: not cruise yet", i);
        } else {
            check(v == 0 && s.decision == CTRL_STALE, "after %u loops with the same measured_tick: not stale", i);
        }
    }
}

static void u6_one_command_per_loop(void)
{
    reset(50, far);
    check(run_controller() == 0, "the controller did not run until stopped");
    check(F.ncmd == 49, "%u commands in 49 loops", F.ncmd);
    for (unsigned i = 0; i < F.ncmd && i < CMD_MAX; i++) {
        check(F.cmd[i].loop == i + 1, "command %u was sent in loop %u", i + 1, F.cmd[i].loop);
    }
    commands_are_well_formed(0);
}

static void u7_the_commands_follow_the_rule(void)
{
    int braking = 0;

    reset(320, approach);
    check(run_controller() == 0, "the controller did not run until stopped");
    for (unsigned i = 0; i < F.ncmd && i < CMD_MAX; i++) {
        unsigned k = F.cmd[i].loop;
        int32_t v = F.cmd[i].c.velocity_mm_s;

        if (k < F.valid_from) {
            check(v == 0, "loop %u (no reading yet): %d, not 0", k, v);
            continue;
        }
        braking = braking || approach(k) <= 1150u;
        check(v == (braking ? 0 : CTRL_CRUISE_MM_S), "loop %u at %u mm: %d", k, approach(k), v);
    }
    check(braking, "the approach never came within the stopping distance");
}

static void u8_a_lost_lease_keeps_the_loop_going(void)
{
    reset(60, far);
    F.timedout_from = 10;
    check(run_controller() == 0, "the controller did not run until stopped");
    check(F.ncmd == 59, "%u commands in 59 loops after the lease was lost", F.ncmd);
    check(F.opens_motor == 1 && F.closes_motor == 0, "the motor was reopened (%u opens, %u closes)", F.opens_motor,
          F.closes_motor);
}

static void u9_another_write_error_reopens_and_restarts_seq(void)
{
    reset(30, far);
    F.ebadf_at = 5;
    check(run_controller() == 0, "the controller did not run until stopped");
    check(F.closes_motor == 1 && F.closes_lidar == 1, "the devices were not closed after the error");
    check(F.opens_motor == 2 && F.opens_lidar == 2, "the devices were not reopened (%u, %u opens)", F.opens_motor,
          F.opens_lidar);
    check(F.ncmd > 6, "too few commands after the reopen (%u)", F.ncmd);
    commands_are_well_formed(6);
}

static void u10_it_waits_for_the_devices(void)
{
    reset(20, far);
    F.absent_until = START_NS + 350000000ULL;
    check(run_controller() == 0, "the controller did not run until stopped");
    check(F.retries >= 3, "it tried again %u times while the devices were not there", F.retries);
    check(F.opens_motor == 1 && F.ncmd > 0 && F.cmd[0].c.seq == 1, "it did not start once they were there");
}

static void u11_it_never_exits_on_its_own(void)
{
    reset(1000, approach);
    check(run_controller() == 0, "the controller returned before 1000 loops");
}

static void u12_full_log_queue_does_not_delay_control(void)
{
    reset(1000, far);
    F.logger_create_mode = 1;
    check(run_controller() == 0, "control did not continue with an unscheduled logger");
    check(F.logger_create_calls == 1, "logger was not started once");
    check(F.ncmd == 999, "full logging queue interrupted commands (%u)", F.ncmd);
    commands_are_well_formed(0);
}

static void u13_logger_creation_failure_is_optional(void)
{
    reset(100, far);
    F.logger_create_mode = 2;
    check(run_controller() == 0, "control did not continue after logger creation failed");
    check(F.logger_create_calls == 1 && F.ncmd == 99, "missing commands after logger creation failed");
    commands_are_well_formed(0);
}

static const struct {
    const char *name;
    void (*fn)(void);
} TESTS[] = {
    { "U1 the stopping distance is 1150 mm", u1_stopping_distance },
    { "U2 cruise above the stopping distance", u2_cruise_above_the_stopping_distance },
    { "U3 brake at the stopping distance, and hold", u3_brake_at_the_stopping_distance_and_hold },
    { "U4 no valid reading: command 0", u4_no_valid_reading_commands_zero },
    { "U5 a stale reading: command 0", u5_a_stale_reading_commands_zero },
    { "U6 one 12-byte command per loop, seq from 1", u6_one_command_per_loop },
    { "U7 the commands follow the rule over an approach", u7_the_commands_follow_the_rule },
    { "U8 a lost lease (ETIMEDOUT) keeps the loop going, no reopen", u8_a_lost_lease_keeps_the_loop_going },
    { "U9 another write error: close, reopen, seq from 1", u9_another_write_error_reopens_and_restarts_seq },
    { "U10 it waits for the devices, then starts", u10_it_waits_for_the_devices },
    { "U11 it never exits on its own", u11_it_never_exits_on_its_own },
    { "U12 full log queue does not delay control", u12_full_log_queue_does_not_delay_control },
    { "U13 logger creation failure is optional", u13_logger_creation_failure_is_optional },
};

int main(void)
{
    unsigned n = sizeof TESTS / sizeof TESTS[0], passed = 0;

    for (unsigned i = 0; i < n; i++) {
        pid_t pid;
        int st = 0;

        fflush(stdout);
        pid = fork();
        if (pid == 0) {
            failed = 0;
            TESTS[i].fn();
            fflush(stdout);
            _exit(failed ? 1 : 0);
        }
        if (pid < 0 || waitpid(pid, &st, 0) != pid) {
            printf("FAIL %s (the test could not run)\n", TESTS[i].name);
            continue;
        }
        if (WIFEXITED(st) && WEXITSTATUS(st) == 0) {
            printf("PASS %s\n", TESTS[i].name);
            passed++;
        } else if (WIFSIGNALED(st)) {
            printf("FAIL %s (signal %d)\n", TESTS[i].name, WTERMSIG(st));
        } else {
            printf("FAIL %s\n", TESTS[i].name);
        }
    }
    printf("unit tests: %u passed, %u failed\n", passed, n - passed);
    return passed == n ? 0 : 1;
}
