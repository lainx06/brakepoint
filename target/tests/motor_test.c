/*
 * T-01 step-4 tests for /dev/sim/motor, run on the QNX target (plan §6.1, rulings R4, R5, R6, R15).
 *
 * Each test starts a fresh motor (BIN/sim_motor), runs, stops the motor by pid and prints one line:
 *     TEST <id> <PASS|FAIL|INCONCLUSIVE> <name> [details]
 * State is read only through DCMD_SIM_MOTOR_STATUS, plus DCMD_SIM_MOTOR_EVENTS in T14.
 * INCONCLUSIVE means missing evidence: the motor did not start, a devctl failed, a helper process failed, or events
 * a test needed were overwritten (R4). A motor still not EXPIRED 500 ms after its last accepted command is FAIL: the
 * status reads worked and show the 120 ms bound was missed.
 * Expiry values are motor-clock times: last_state_change_ns - last_accept_ns, in [100, 120] ms (A3).
 * Usage: motor_test [BIN_DIR]   (default /data/crashlab/bin). Exit 0 only if every test PASSes.
 */
#include <errno.h>
#include <fcntl.h>
#include <poll.h>
#include <signal.h>
#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/wait.h>
#include <unistd.h>

#include "fc_common.h"
#include "sim_motor.h"

#define WIN_LO_NS 100000000ULL
#define WIN_HI_NS 120000000ULL
#define EXPIRE_WAIT_MS 500
#define TRIALS 20

enum verdict { V_PASS = 0, V_FAIL = 1, V_INC = 2 };
static const char *const VNAME[] = { "PASS", "FAIL", "INCONCLUSIVE" };

static char motor_bin[256];
static char client_bin[256];
static int rfd = -1;            /* read-only fd for status/events, opened after each motor start */
static enum verdict v;          /* current test's verdict */
static char detail[2048];
static size_t dlen;

static void note(const char *fmt, ...)
{
    va_list ap;

    if (dlen + 2 >= sizeof detail) {
        return;
    }
    detail[dlen++] = ' ';
    va_start(ap, fmt);
    int n = vsnprintf(detail + dlen, sizeof detail - dlen, fmt, ap);
    va_end(ap);
    if (n > 0) {
        dlen += (size_t)n < sizeof detail - dlen ? (size_t)n : sizeof detail - dlen - 1;
    }
}

static void worsen(enum verdict w)
{
    if (w > v) {
        v = w;
    }
}

/* Record a failed check as FAIL with a note (fmt describes what was seen). */
#define CHECK(cond, ...)            \
    do {                            \
        if (!(cond)) {              \
            note(__VA_ARGS__);      \
            worsen(V_FAIL);         \
        }                           \
    } while (0)

/* Missing evidence: INCONCLUSIVE, and stop the test. */
#define NEED(cond, ...)             \
    do {                            \
        if (!(cond)) {              \
            note(__VA_ARGS__);      \
            worsen(V_INC);          \
            return;                 \
        }                           \
    } while (0)

static int status(struct sim_motor_status *s)
{
    memset(s, 0, sizeof *s);
    return devctl(rfd, DCMD_SIM_MOTOR_STATUS, s, sizeof *s, NULL);
}

static int events(struct sim_motor_events *e)
{
    memset(e, 0, sizeof *e);
    return devctl(rfd, DCMD_SIM_MOTOR_EVENTS, e, sizeof *e, NULL);
}

static int send_cmd(int fd, uint16_t magic, uint16_t ver, uint32_t seq, int32_t vel)
{
    struct sim_motor_cmd c = { magic, ver, seq, vel };
    ssize_t r = write(fd, &c, sizeof c);

    return r == (ssize_t)sizeof c ? 0 : (r < 0 ? errno : EIO);
}

#define SEND(fd, seq, vel) send_cmd((fd), SIM_MOTOR_MAGIC, SIM_MOTOR_VERSION, (seq), (vel))

static int send_raw(int fd, size_t n)
{
    unsigned char buf[32] = { 0x53, 0x4D, 0x01, 0x00, 0x09, 0, 0, 0, 0x64, 0, 0, 0, 0 };
    ssize_t r = write(fd, buf, n);

    return r == (ssize_t)n ? 0 : (r < 0 ? errno : EIO);
}

static int open_writer(void)
{
    return open(SIM_MOTOR_PATH, O_WRONLY);
}

/* Poll status every 1 ms until state == want or ms elapse. Returns 0 reached, ETIMEDOUT, or a devctl error. */
static int wait_state(uint32_t want, unsigned ms, struct sim_motor_status *s)
{
    uint64_t t0 = fc_now_ns();
    int r;

    for (;;) {
        r = status(s);
        if (r != EOK) {
            return r;
        }
        if (s->state == want) {
            return 0;
        }
        if (fc_now_ns() - t0 >= (uint64_t)ms * 1000000ULL) {
            return ETIMEDOUT;
        }
        fc_sleep_ms(1);
    }
}

static int in_window(uint64_t ns)
{
    return ns >= WIN_LO_NS && ns <= WIN_HI_NS;
}

static double ms_of(uint64_t ns)
{
    return (double)ns / 1e6;
}

static pid_t spawn(const char *path, char *const argv[], int out_fd)
{
    pid_t pid = fork();

    if (pid == 0) {
        if (out_fd >= 0) {
            dup2(out_fd, STDOUT_FILENO);
        }
        execv(path, argv);
        _exit(127);
    }
    return pid;
}

static pid_t motor_start(void)
{
    char *argv[] = { "sim_motor", NULL };
    pid_t pid = spawn(motor_bin, argv, -1);

    if (pid <= 0) {
        return -1;
    }
    for (int i = 0; i < 600; i++) {
        if (access(SIM_MOTOR_PATH, F_OK) == 0) {
            rfd = open(SIM_MOTOR_PATH, O_RDONLY);
            return rfd >= 0 ? pid : -1;
        }
        fc_sleep_ms(5);
    }
    kill(pid, SIGKILL);
    waitpid(pid, NULL, 0);
    return -1;
}

static void motor_stop(pid_t pid)
{
    if (rfd >= 0) {
        close(rfd);
        rfd = -1;
    }
    kill(pid, SIGTERM);
    waitpid(pid, NULL, 0);
    for (int i = 0; i < 400 && access(SIM_MOTOR_PATH, F_OK) == 0; i++) {
        fc_sleep_ms(5);
    }
}

/* ---- the tests ------------------------------------------------------------------------------------------ */

static void t00(void)
{
    struct sim_motor_status s;

    NEED(status(&s) == EOK, "status_devctl_failed");
    CHECK(s.struct_version == 1, "struct_version=%u", s.struct_version);
    CHECK(s.state == SIM_MOTOR_IDLE, "state=%u(expected IDLE)", s.state);
    CHECK(s.commanded_velocity_mm_s == 0, "v=%d", s.commanded_velocity_mm_s);
    CHECK(s.accepted == 0 && s.rejected == 0 && s.expired == 0 && s.disconnected == 0,
          "counters=%llu/%llu/%llu/%llu", (unsigned long long)s.accepted, (unsigned long long)s.rejected,
          (unsigned long long)s.expired, (unsigned long long)s.disconnected);
    CHECK(s.writer_connected == 0, "writer_connected=%u", s.writer_connected);
}

static void t01(void)
{
    struct sim_motor_status s;
    int w = open_writer();
    int r;

    NEED(w >= 0, "open_writer_errno=%d", errno);
    NEED(status(&s) == EOK, "status_devctl_failed");
    CHECK(s.state == SIM_MOTOR_IDLE && s.writer_connected == 1, "after_open state=%u writer=%u", s.state,
          s.writer_connected);
    r = SEND(w, 1, 500);
    CHECK(r == 0, "send_errno=%d", r);
    NEED(status(&s) == EOK, "status_devctl_failed");
    CHECK(s.state == SIM_MOTOR_OK, "state=%u(expected OK)", s.state);
    CHECK(s.commanded_velocity_mm_s == 500, "v=%d", s.commanded_velocity_mm_s);
    CHECK(s.accepted == 1 && s.last_accepted_seq == 1, "accepted=%llu seq=%u", (unsigned long long)s.accepted,
          s.last_accepted_seq);
    close(w);
}

static void t02(void)
{
    struct sim_motor_status s;
    static const int32_t bad[] = { 3000, -3000, 2001, -2001 };
    int w = open_writer();
    int r;

    NEED(w >= 0, "open_writer_errno=%d", errno);
    CHECK((r = SEND(w, 1, 100)) == 0, "send1_errno=%d", r);
    for (unsigned i = 0; i < sizeof bad / sizeof bad[0]; i++) {
        r = SEND(w, 2 + i, bad[i]);
        CHECK(r == EINVAL, "v=%d errno=%d(expected EINVAL)", bad[i], r);
        NEED(status(&s) == EOK, "status_devctl_failed");
        CHECK(s.last_reject_reason == SIM_MOTOR_REASON_VELOCITY, "v=%d reason=%u", bad[i], s.last_reject_reason);
        CHECK(s.commanded_velocity_mm_s == 100, "after v=%d velocity=%d", bad[i], s.commanded_velocity_mm_s);
    }
    CHECK((r = SEND(w, 6, 2000)) == 0, "v=2000 errno=%d", r);
    NEED(status(&s) == EOK, "status_devctl_failed");
    CHECK(s.commanded_velocity_mm_s == 2000, "v=%d(expected 2000)", s.commanded_velocity_mm_s);
    CHECK((r = SEND(w, 7, -2000)) == 0, "v=-2000 errno=%d", r);
    NEED(status(&s) == EOK, "status_devctl_failed");
    CHECK(s.commanded_velocity_mm_s == -2000, "v=%d(expected -2000)", s.commanded_velocity_mm_s);
    CHECK(s.rejected == 4 && s.accepted == 3, "rejected=%llu accepted=%llu", (unsigned long long)s.rejected,
          (unsigned long long)s.accepted);
    close(w);
}

static void t03(void)
{
    struct sim_motor_status s;
    int w = open_writer();
    int r;

    NEED(w >= 0, "open_writer_errno=%d", errno);
    CHECK((r = SEND(w, 1, 100)) == 0, "send1_errno=%d", r);
    r = send_raw(w, 11);
    CHECK(r == EMSGSIZE, "11_bytes_errno=%d(expected EMSGSIZE)", r);
    NEED(status(&s) == EOK, "status_devctl_failed");
    CHECK(s.last_reject_reason == SIM_MOTOR_REASON_SIZE, "11_bytes_reason=%u", s.last_reject_reason);
    r = send_raw(w, 13);
    CHECK(r == EMSGSIZE, "13_bytes_errno=%d(expected EMSGSIZE)", r);
    r = send_cmd(w, 0x1234, SIM_MOTOR_VERSION, 2, 100);
    CHECK(r == EPROTO, "bad_magic_errno=%d(expected EPROTO)", r);
    NEED(status(&s) == EOK, "status_devctl_failed");
    CHECK(s.last_reject_reason == SIM_MOTOR_REASON_MAGIC, "bad_magic_reason=%u", s.last_reject_reason);
    r = send_cmd(w, SIM_MOTOR_MAGIC, 2, 3, 100);
    CHECK(r == EPROTO, "bad_version_errno=%d(expected EPROTO)", r);
    NEED(status(&s) == EOK, "status_devctl_failed");
    CHECK(s.last_reject_reason == SIM_MOTOR_REASON_VERSION, "bad_version_reason=%u", s.last_reject_reason);
    CHECK(s.commanded_velocity_mm_s == 100 && s.last_accepted_seq == 1, "v=%d seq=%u", s.commanded_velocity_mm_s,
          s.last_accepted_seq);
    CHECK(s.rejected == 4 && s.accepted == 1, "rejected=%llu accepted=%llu", (unsigned long long)s.rejected,
          (unsigned long long)s.accepted);
    close(w);
}

static void t04(void)
{
    struct sim_motor_status s;
    static const uint32_t stale[] = { 5, 4, 0 };
    int w = open_writer();
    int r;

    NEED(w >= 0, "open_writer_errno=%d", errno);
    CHECK((r = SEND(w, 5, 100)) == 0, "send5_errno=%d", r);
    for (unsigned i = 0; i < 3; i++) {
        r = SEND(w, stale[i], 200);
        CHECK(r == EINVAL, "seq=%u errno=%d(expected EINVAL)", stale[i], r);
        NEED(status(&s) == EOK, "status_devctl_failed");
        CHECK(s.last_reject_reason == SIM_MOTOR_REASON_SEQ, "seq=%u reason=%u", stale[i], s.last_reject_reason);
    }
    CHECK(s.commanded_velocity_mm_s == 100 && s.last_accepted_seq == 5, "v=%d seq=%u", s.commanded_velocity_mm_s,
          s.last_accepted_seq);
    CHECK((r = SEND(w, 6, 150)) == 0, "send6_errno=%d", r);
    NEED(status(&s) == EOK, "status_devctl_failed");
    CHECK(s.accepted == 2 && s.rejected == 3, "accepted=%llu rejected=%llu", (unsigned long long)s.accepted,
          (unsigned long long)s.rejected);
    close(w);
}

static void t05(void)
{
    struct sim_motor_status s;
    int w = open_writer();
    int r;
    int sent = 0;

    NEED(w >= 0, "open_writer_errno=%d", errno);
    CHECK((r = SEND(w, 1, 300)) == 0, "send1_errno=%d", r);
    NEED(status(&s) == EOK, "status_devctl_failed");
    uint64_t accept_ns = s.last_accept_ns;
    uint64_t t0 = fc_now_ns();

    while (s.state != SIM_MOTOR_EXPIRED && fc_now_ns() - t0 < (uint64_t)EXPIRE_WAIT_MS * 1000000ULL) {
        fc_sleep_ms(20);
        SEND(w, 1, 300);   /* repeated seq: rejected, must not renew the lease */
        sent++;
        NEED(status(&s) == EOK, "status_devctl_failed");
    }
    CHECK(s.state == SIM_MOTOR_EXPIRED, "not_expired_after_%dms state=%u", EXPIRE_WAIT_MS, s.state);
    CHECK(s.last_accept_ns == accept_ns, "lease_renewed_by_rejected_command");
    if (s.state == SIM_MOTOR_EXPIRED) {
        uint64_t d = s.last_state_change_ns - s.last_accept_ns;

        note("expiry_ms=%.3f repeated_seq_sends=%d", ms_of(d), sent);
        CHECK(in_window(d), "expiry_outside_100_120ms");
    }
    CHECK(s.commanded_velocity_mm_s == 0, "v=%d", s.commanded_velocity_mm_s);
    close(w);
}

/*
 * T06: a second writer gets EBUSY whatever state the first writer's connection is in. First while IDLE (same process
 * O_WRONLY and O_RDWR, then a child), then (T-01b scope 6, breaker test gap T-01) while OK: before each OK probe the
 * original writer sends a fresh accepted command, and the status read right after the probe must still show OK with
 * that seq and no new acceptance. EXPIRED latches until close (R6) and only an open resets the state, so OK after the
 * probe means OK during it. If the 100 ms lease ran out before the status read, the probe shows nothing:
 * INCONCLUSIVE, never PASS. A probe that is admitted is FAIL in any state.
 */
static void t06(void)
{
    struct sim_motor_status s;
    static const int ok_modes[] = { O_WRONLY, O_RDWR };
    static const char *const ok_names[] = { "O_WRONLY", "O_RDWR" };
    int w = open_writer();
    int w2;
    int r;
    int st;
    uint32_t seq = 1;

    NEED(w >= 0, "open_writer_errno=%d", errno);
    w2 = open(SIM_MOTOR_PATH, O_WRONLY);
    CHECK(w2 < 0 && errno == EBUSY, "second_O_WRONLY fd=%d errno=%d(expected EBUSY)", w2, errno);
    if (w2 >= 0) {
        close(w2);
    }
    w2 = open(SIM_MOTOR_PATH, O_RDWR);
    CHECK(w2 < 0 && errno == EBUSY, "second_O_RDWR fd=%d errno=%d(expected EBUSY)", w2, errno);
    if (w2 >= 0) {
        close(w2);
    }
    char *argv[] = { "motor_client", "open_writer", NULL };
    pid_t pid = spawn(client_bin, argv, -1);
    NEED(pid > 0 && waitpid(pid, &st, 0) == pid && WIFEXITED(st), "child_failed");
    CHECK(WEXITSTATUS(st) == EBUSY, "child_open_errno=%d(expected EBUSY)", WEXITSTATUS(st));
    int ro = open(SIM_MOTOR_PATH, O_RDONLY);
    CHECK(ro >= 0, "read_only_open_errno=%d", errno);
    if (ro >= 0) {
        CHECK(devctl(ro, DCMD_SIM_MOTOR_STATUS, &s, sizeof s, NULL) == EOK, "devctl_on_read_only_fd_failed");
        close(ro);
    }
    CHECK((r = SEND(w, seq, 100)) == 0, "original_writer_send_errno=%d", r);
    if (v != V_PASS) {   /* a FAIL above stays a FAIL; the OK probes add nothing then */
        close(w);
        return;
    }
    for (unsigned i = 0; i < sizeof ok_modes / sizeof ok_modes[0]; i++) {
        uint64_t accepted;
        int e;

        seq++;
        CHECK((r = SEND(w, seq, 100)) == 0, "send_before_%s_probe_errno=%d", ok_names[i], r);
        NEED(status(&s) == EOK, "status_devctl_failed");
        NEED(s.state != SIM_MOTOR_EXPIRED, "lease_ran_out_before_%s_probe", ok_names[i]);
        CHECK(s.state == SIM_MOTOR_OK, "state=%u_before_%s_probe(expected OK)", s.state, ok_names[i]);
        if (v != V_PASS) {
            break;
        }
        accepted = s.accepted;
        errno = 0;
        w2 = open(SIM_MOTOR_PATH, ok_modes[i]);
        e = errno;
        r = status(&s);   /* read before w2 is closed, so an admitted writer's effect is still visible */
        if (w2 >= 0) {
            close(w2);
        }
        CHECK(w2 < 0 && e == EBUSY, "second_%s_while_OK fd=%d errno=%d(expected EBUSY)", ok_names[i], w2, e);
        NEED(r == EOK, "status_devctl_failed");
        if (w2 >= 0) {
            break;
        }
        NEED(s.state != SIM_MOTOR_EXPIRED, "lease_ran_out_during_%s_probe(no_evidence_it_ran_while_OK)", ok_names[i]);
        CHECK(s.state == SIM_MOTOR_OK && s.writer_connected == 1 && s.last_accepted_seq == seq &&
                  s.accepted == accepted,
              "after_%s_probe state=%u writer=%u seq=%u accepted_delta=%llu", ok_names[i], s.state,
              s.writer_connected, s.last_accepted_seq, (unsigned long long)(s.accepted - accepted));
    }
    if (v == V_PASS) {
        CHECK((r = SEND(w, seq + 1, 100)) == 0, "original_writer_after_OK_probes_send_errno=%d", r);
    }
    close(w);
}

static void t07(void)
{
    uint64_t val[TRIALS];
    struct sim_motor_status s;
    int n = 0;

    for (int i = 0; i < TRIALS; i++) {
        int w = open_writer();
        int r;

        NEED(w >= 0, "trial=%d open_writer_errno=%d", i + 1, errno);
        r = SEND(w, 1, 500);
        uint64_t t_send = fc_now_ns();
        CHECK(r == 0, "trial=%d send_errno=%d", i + 1, r);
        r = wait_state(SIM_MOTOR_EXPIRED, EXPIRE_WAIT_MS, &s);
        uint64_t t_seen = fc_now_ns();
        NEED(r == 0 || r == ETIMEDOUT, "trial=%d status_devctl_failed", i + 1);
        if (r == ETIMEDOUT) {
            printf("TRIAL T07 n=%d motor_ms=>%d client_ms=>%d\n", i + 1, EXPIRE_WAIT_MS, EXPIRE_WAIT_MS);
            CHECK(0, "trial=%d not_expired_after_%dms", i + 1, EXPIRE_WAIT_MS);
            close(w);
            continue;
        }
        val[n] = s.last_state_change_ns - s.last_accept_ns;
        printf("TRIAL T07 n=%d motor_ms=%.3f client_ms=%.3f\n", i + 1, ms_of(val[n]), ms_of(t_seen - t_send));
        CHECK(in_window(val[n]), "trial=%d expiry_ms=%.3f_outside_100_120", i + 1, ms_of(val[n]));
        CHECK(s.commanded_velocity_mm_s == 0 && s.expired == (uint64_t)(i + 1), "trial=%d v=%d expired=%llu", i + 1,
              s.commanded_velocity_mm_s, (unsigned long long)s.expired);
        n++;
        close(w);
    }
    fflush(stdout);
    if (n > 0) {
        for (int i = 1; i < n; i++) {   /* insertion sort, n <= 20 */
            uint64_t x = val[i];
            int j = i - 1;

            for (; j >= 0 && val[j] > x; j--) {
                val[j + 1] = val[j];
            }
            val[j + 1] = x;
        }
        double med = n % 2 ? ms_of(val[n / 2]) : (ms_of(val[n / 2 - 1]) + ms_of(val[n / 2])) / 2.0;
        printf("EXPIRY_TRIALS measured=%d/%d min_ms=%.3f median_ms=%.3f max_ms=%.3f window_ms=[100,120]\n", n, TRIALS,
               ms_of(val[0]), med, ms_of(val[n - 1]));
        fflush(stdout);
        note("measured=%d/%d min_ms=%.3f median_ms=%.3f max_ms=%.3f", n, TRIALS, ms_of(val[0]), med,
             ms_of(val[n - 1]));
    }
    CHECK(n == TRIALS, "only_%d_of_%d_trials_expired", n, TRIALS);
}

/* Shared start for T08-T10: a writer whose connection has EXPIRED. Returns the fd or -1 (verdict set). */
static int expired_writer(struct sim_motor_status *s)
{
    int w = open_writer();
    int r;

    if (w < 0) {
        note("open_writer_errno=%d", errno);
        worsen(V_INC);
        return -1;
    }
    if ((r = SEND(w, 1, 100)) != 0) {
        note("send1_errno=%d", r);
        worsen(V_FAIL);
    }
    r = wait_state(SIM_MOTOR_EXPIRED, EXPIRE_WAIT_MS, s);
    if (r == ETIMEDOUT) {
        note("not_expired_after_%dms", EXPIRE_WAIT_MS);
        worsen(V_FAIL);
    } else if (r != 0) {
        note("status_devctl_failed");
        worsen(V_INC);
    }
    return w;
}

/* One rejection on an EXPIRED connection (T08): ETIMEDOUT, counted once with reason EXPIRED, logged as exactly one
 * new REJECT event with reason EXPIRED (contract: "one REJECT event"; its seq is not checked, ruling R28 Q3), and
 * v stays 0. `before`/`ebefore` were read just before the command. */
static void expired_reject(const char *what, int r, const struct sim_motor_status *before,
                           const struct sim_motor_events *ebefore)
{
    struct sim_motor_status s;
    static struct sim_motor_events e;

    CHECK(r == ETIMEDOUT, "%s_errno=%d(expected ETIMEDOUT)", what, r);
    NEED(status(&s) == EOK, "status_devctl_failed");
    CHECK(s.rejected == before->rejected + 1, "%s_rejected_delta=%llu(expected 1)", what,
          (unsigned long long)(s.rejected - before->rejected));
    CHECK(s.last_reject_reason == SIM_MOTOR_REASON_EXPIRED, "%s_reason=%u(expected EXPIRED)", what,
          s.last_reject_reason);
    CHECK(s.commanded_velocity_mm_s == 0 && s.state == SIM_MOTOR_EXPIRED, "%s v=%d state=%u", what,
          s.commanded_velocity_mm_s, s.state);
    NEED(events(&e) == EOK, "events_devctl_failed");
    NEED(e.total == e.count, "events_lost total=%llu count=%u", (unsigned long long)e.total, e.count);   /* R4 */
    CHECK(e.total == ebefore->total + 1, "%s_event_delta=%llu(expected 1)", what,
          (unsigned long long)(e.total - ebefore->total));
    if (e.count > 0) {
        CHECK(e.ev[e.count - 1].type == SIM_MOTOR_EV_REJECT && e.ev[e.count - 1].reason == SIM_MOTOR_REASON_EXPIRED,
              "%s_newest_event type=%u reason=%u(expected REJECT/EXPIRED)", what, e.ev[e.count - 1].type,
              e.ev[e.count - 1].reason);
    }
}

/* T08 (R6; T-01b scope 6, breaker test gap T-02): after EXPIRED, every command on that connection (a valid next seq,
 * an 11-byte write, a zero-velocity command) is rejected, counted and logged, and v stays 0. */
static void t08(void)
{
    static const char *const what[] = { "next_seq", "malformed_11_bytes", "zero_velocity" };
    struct sim_motor_status s;
    struct sim_motor_status before;
    static struct sim_motor_events ebefore;
    int w = expired_writer(&s);

    if (w < 0 || v != V_PASS) {
        if (w >= 0) {
            close(w);
        }
        return;
    }
    for (unsigned i = 0; i < sizeof what / sizeof what[0]; i++) {
        int r;

        if (status(&before) != EOK || events(&ebefore) != EOK) {
            note("status_or_events_devctl_failed");
            worsen(V_INC);
            break;
        }
        r = i == 0 ? SEND(w, 2, 100) : i == 1 ? send_raw(w, 11) : SEND(w, 3, 0);
        expired_reject(what[i], r, &before, &ebefore);
    }
    close(w);
}

static void t09(void)
{
    struct sim_motor_status s;
    int w = expired_writer(&s);
    int w2;

    if (w < 0 || v != V_PASS) {
        if (w >= 0) {
            close(w);
        }
        return;
    }
    w2 = open(SIM_MOTOR_PATH, O_WRONLY);
    CHECK(w2 < 0 && errno == EBUSY, "second_writer_while_expired fd=%d errno=%d(expected EBUSY)", w2, errno);
    if (w2 >= 0) {
        close(w2);
    }
    NEED(status(&s) == EOK, "status_devctl_failed");
    CHECK(s.commanded_velocity_mm_s == 0 && s.state == SIM_MOTOR_EXPIRED && s.writer_connected == 1,
          "v=%d state=%u writer=%u", s.commanded_velocity_mm_s, s.state, s.writer_connected);
    close(w);
}

static void t10(void)
{
    struct sim_motor_status s;
    int w = expired_writer(&s);
    int r;

    if (w < 0 || v != V_PASS) {
        if (w >= 0) {
            close(w);
        }
        return;
    }
    close(w);
    NEED(wait_state(SIM_MOTOR_DISCONNECTED, 500, &s) == 0, "no_DISCONNECTED_after_close state=%u", s.state);
    CHECK(s.commanded_velocity_mm_s == 0, "v=%d", s.commanded_velocity_mm_s);
    w = open_writer();
    NEED(w >= 0, "reopen_errno=%d", errno);
    NEED(status(&s) == EOK, "status_devctl_failed");
    CHECK(s.state == SIM_MOTOR_IDLE && s.last_accepted_seq == 0, "after_reopen state=%u seq=%u", s.state,
          s.last_accepted_seq);
    r = SEND(w, 1, 250);
    CHECK(r == 0, "seq1_after_reopen_errno=%d(seq must restart)", r);
    NEED(status(&s) == EOK, "status_devctl_failed");
    CHECK(s.state == SIM_MOTOR_OK && s.commanded_velocity_mm_s == 250, "state=%u v=%d", s.state,
          s.commanded_velocity_mm_s);
    close(w);
}

static void t11(void)
{
    struct sim_motor_status s;
    int w = open_writer();
    int r;

    NEED(w >= 0, "open_writer_errno=%d", errno);
    CHECK((r = SEND(w, 1, 100)) == 0, "send1_errno=%d", r);
    close(w);
    NEED(wait_state(SIM_MOTOR_DISCONNECTED, 500, &s) == 0, "no_DISCONNECTED_after_close state=%u", s.state);
    CHECK(s.commanded_velocity_mm_s == 0 && s.disconnected == 1 && s.writer_connected == 0,
          "v=%d disconnected=%llu writer=%u", s.commanded_velocity_mm_s, (unsigned long long)s.disconnected,
          s.writer_connected);
    w = open_writer();
    CHECK(w >= 0, "slot_not_freed errno=%d", errno);
    if (w >= 0) {
        NEED(status(&s) == EOK, "status_devctl_failed");
        CHECK(s.state == SIM_MOTOR_IDLE, "after_reopen state=%u", s.state);
        close(w);
    }
}

/* Start motor_client stream; returns pid, sets *rd to the read end of its stdout pipe (non-blocking). */
static pid_t stream_client(int *rd)
{
    int p[2];
    char *argv[] = { "motor_client", "stream", "20", "400", NULL };

    if (pipe(p) != 0) {
        return -1;
    }
    pid_t pid = spawn(client_bin, argv, p[1]);
    close(p[1]);
    fcntl(p[0], F_SETFL, O_NONBLOCK);
    *rd = p[0];
    return pid;
}

static int wait_accepted(uint64_t n, unsigned ms, struct sim_motor_status *s)
{
    uint64_t t0 = fc_now_ns();

    while (fc_now_ns() - t0 < (uint64_t)ms * 1000000ULL) {
        if (status(s) != EOK) {
            return -1;
        }
        if (s->accepted >= n && s->writer_connected) {
            return 0;
        }
        fc_sleep_ms(2);
    }
    return ETIMEDOUT;
}

static void t12(void)
{
    struct sim_motor_status s;
    int rd;
    pid_t pid = stream_client(&rd);

    NEED(pid > 0, "spawn_failed");
    if (wait_accepted(3, 2000, &s) != 0) {
        kill(pid, SIGKILL);
        waitpid(pid, NULL, 0);
        close(rd);
        NEED(0, "client_not_streaming");
    }
    uint64_t t0 = fc_now_ns();
    kill(pid, SIGKILL);
    int r = wait_state(SIM_MOTOR_DISCONNECTED, 1000, &s);
    uint64_t t1 = fc_now_ns();
    waitpid(pid, NULL, 0);
    close(rd);
    NEED(r == 0 || r == ETIMEDOUT, "status_devctl_failed");
    CHECK(r == 0, "no_DISCONNECTED_within_1s state=%u", s.state);
    note("kill_to_disconnected_ms=%.3f", ms_of(t1 - t0));
    CHECK(s.commanded_velocity_mm_s == 0 && s.disconnected == 1 && s.writer_connected == 0,
          "v=%d disconnected=%llu writer=%u", s.commanded_velocity_mm_s, (unsigned long long)s.disconnected,
          s.writer_connected);
    int w = open_writer();
    CHECK(w >= 0, "slot_not_freed errno=%d", errno);
    if (w >= 0) {
        NEED(status(&s) == EOK, "status_devctl_failed");
        CHECK(s.state == SIM_MOTOR_IDLE, "after_reopen state=%u", s.state);
        close(w);
    }
}

/* Read one "R <seq> <errno>" line from fd within ms. Returns 0 and fills *err, or -1. */
static int read_result(int fd, unsigned ms, unsigned *seq, int *err)
{
    char line[64];
    size_t n = 0;
    uint64_t t0 = fc_now_ns();

    while (fc_now_ns() - t0 < (uint64_t)ms * 1000000ULL && n < sizeof line - 1) {
        struct pollfd pf = { fd, POLLIN, 0 };
        char c;

        if (poll(&pf, 1, 10) == 1 && read(fd, &c, 1) == 1) {
            if (c == '\n') {
                line[n] = '\0';
                return sscanf(line, "R %u %d", seq, err) == 2 ? 0 : -1;
            }
            line[n++] = c;
        }
    }
    return -1;
}

static void t13(void)
{
    struct sim_motor_status s;
    int rd;
    int st;
    char junk[256];
    pid_t pid = stream_client(&rd);

    NEED(pid > 0, "spawn_failed");
    if (wait_accepted(3, 2000, &s) != 0) {
        kill(pid, SIGKILL);
        waitpid(pid, NULL, 0);
        close(rd);
        NEED(0, "client_not_streaming");
    }
    kill(pid, SIGSTOP);
    int stopped = waitpid(pid, &st, WUNTRACED) == pid && WIFSTOPPED(st);
    int r = wait_state(SIM_MOTOR_EXPIRED, EXPIRE_WAIT_MS, &s);
    if (r == 0) {
        uint64_t d = s.last_state_change_ns - s.last_accept_ns;

        note("expiry_ms=%.3f", ms_of(d));
        CHECK(in_window(d), "expiry_outside_100_120ms");
    } else if (r == ETIMEDOUT) {
        CHECK(0, "not_expired_after_%dms", EXPIRE_WAIT_MS);
    } else {
        kill(pid, SIGKILL);
        waitpid(pid, NULL, 0);
        close(rd);
        NEED(0, "status_devctl_failed");
    }
    CHECK(stopped, "client_not_reported_stopped");
    CHECK(s.commanded_velocity_mm_s == 0, "v=%d", s.commanded_velocity_mm_s);
    while (read(rd, junk, sizeof junk) > 0) {   /* drop results written before the stop */
    }
    kill(pid, SIGCONT);
    unsigned seq = 0;
    int err = -1;
    int got = read_result(rd, 1000, &seq, &err);
    int sr = status(&s);   /* read while the client is still alive (before its connection closes) */
    kill(pid, SIGKILL);
    waitpid(pid, NULL, 0);
    close(rd);
    NEED(got == 0, "no_result_line_after_SIGCONT");
    NEED(sr == EOK, "status_devctl_failed");
    note("first_command_after_SIGCONT seq=%u errno=%d", seq, err);
    CHECK(err == ETIMEDOUT, "expected_ETIMEDOUT");
    CHECK(s.commanded_velocity_mm_s == 0 && s.state == SIM_MOTOR_EXPIRED, "after_SIGCONT v=%d state=%u",
          s.commanded_velocity_mm_s, s.state);
}

static void t14(void)
{
    struct sim_motor_status s;
    static struct sim_motor_events e;
    static const uint32_t want[] = { SIM_MOTOR_EV_WRITER_OPEN, SIM_MOTOR_EV_ACCEPT, SIM_MOTOR_EV_REJECT,
                                     SIM_MOTOR_EV_EXPIRED, SIM_MOTOR_EV_DISCONNECTED };
    int w = open_writer();

    NEED(w >= 0, "open_writer_errno=%d", errno);
    SEND(w, 1, 100);
    SEND(w, 1, 100);   /* rejected: SEQ */
    int r = wait_state(SIM_MOTOR_EXPIRED, EXPIRE_WAIT_MS, &s);
    close(w);
    CHECK(r == 0, "not_expired_after_%dms", EXPIRE_WAIT_MS);
    NEED(wait_state(SIM_MOTOR_DISCONNECTED, 500, &s) == 0, "no_DISCONNECTED_after_close");
    NEED(events(&e) == EOK, "events_devctl_failed");
    NEED(e.total == e.count, "events_lost total=%llu count=%u", (unsigned long long)e.total, e.count);   /* R4 */
    CHECK(e.count == 5, "count=%u(expected 5)", e.count);
    for (unsigned i = 0; i < 5 && i < e.count; i++) {
        CHECK(e.ev[i].type == want[i], "ev%u_type=%u(expected %u)", i, e.ev[i].type, want[i]);
        CHECK(i == 0 || e.ev[i].t_ns >= e.ev[i - 1].t_ns, "ev%u_time_goes_back", i);
    }
    if (e.count >= 4) {
        CHECK(e.ev[1].seq == 1 && e.ev[2].seq == 1 && e.ev[2].reason == SIM_MOTOR_REASON_SEQ,
              "accept/reject fields seq=%u/%u reason=%u", e.ev[1].seq, e.ev[2].seq, e.ev[2].reason);
        CHECK(e.ev[3].velocity_mm_s == 0, "expired_event_velocity=%d", e.ev[3].velocity_mm_s);
        uint64_t d = e.ev[3].t_ns - e.ev[1].t_ns;
        note("accept_to_expired_event_ms=%.3f", ms_of(d));
        CHECK(in_window(d), "event_expiry_outside_100_120ms");
    }
    /* Overflow: 70 more rejected commands; the ring keeps the newest 64 and total shows what was dropped. */
    w = open_writer();
    NEED(w >= 0, "reopen_errno=%d", errno);
    for (int i = 0; i < 70; i++) {
        SEND(w, 0, 0);   /* seq 0 is always stale: rejected */
    }
    NEED(events(&e) == EOK, "events_devctl_failed");
    CHECK(e.total == 76 && e.count == SIM_MOTOR_EVENT_RING, "overflow total=%llu count=%u(expected 76/64)",
          (unsigned long long)e.total, e.count);
    CHECK(e.ev[SIM_MOTOR_EVENT_RING - 1].type == SIM_MOTOR_EV_REJECT, "newest_type=%u",
          e.ev[SIM_MOTOR_EVENT_RING - 1].type);
    note("overflow_total=%llu count=%u lost=%llu", (unsigned long long)e.total, e.count,
         (unsigned long long)(e.total - e.count));
    close(w);
}

struct test {
    const char *id;
    const char *name;
    void (*fn)(void);
};

static const struct test TESTS[] = {
    { "T00", "start_state_idle", t00 },
    { "T01", "valid_command_accepted", t01 },
    { "T02", "velocity_limit_and_boundary", t02 },
    { "T03", "malformed_rejected", t03 },
    { "T04", "stale_seq_rejected", t04 },
    { "T05", "rejected_commands_do_not_renew_lease", t05 },
    { "T06", "single_writer_ebusy", t06 },
    { "T07", "expiry_20_trials", t07 },
    { "T08", "latched_after_expired", t08 },
    { "T09", "expired_writer_keeps_slot", t09 },
    { "T10", "recovery_by_reopen", t10 },
    { "T11", "writer_close_disconnected", t11 },
    { "T12", "sigkill_client_disconnected", t12 },
    { "T13", "sigstop_client_expired_then_etimedout", t13 },
    { "T14", "event_log", t14 },
};

int main(int argc, char **argv)
{
    const char *bin = argc > 1 ? argv[1] : "/data/crashlab/bin";
    int counts[3] = { 0, 0, 0 };
    unsigned n = sizeof TESTS / sizeof TESTS[0];

    alarm(600);
    signal(SIGPIPE, SIG_IGN);
    snprintf(motor_bin, sizeof motor_bin, "%s/sim_motor", bin);
    snprintf(client_bin, sizeof client_bin, "%s/motor_client", bin);
    for (unsigned i = 0; i < n; i++) {
        v = V_PASS;
        dlen = 0;
        detail[0] = '\0';
        pid_t m = motor_start();
        if (m < 0) {
            note("motor_did_not_start");
            worsen(V_INC);
        } else {
            TESTS[i].fn();
            motor_stop(m);
        }
        printf("TEST %s %s %s%s\n", TESTS[i].id, VNAME[v], TESTS[i].name, detail);
        fflush(stdout);
        counts[v]++;
    }
    printf("TESTS total=%u pass=%d fail=%d inconclusive=%d\n", n, counts[V_PASS], counts[V_FAIL], counts[V_INC]);
    fflush(stdout);
    return counts[V_PASS] == (int)n ? 0 : 1;
}
