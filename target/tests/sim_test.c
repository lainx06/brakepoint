/*
 * T-02 target tests for simd (card T-02 scope 7), run on the QNX target in the sim profile.
 *
 *   sim_test [BIN_DIR [FIXTURE_DIR [OUT_DIR]]]   (defaults /data/crashlab/bin, /data/crashlab/fixtures,
 *                                                 /data/crashlab/out)
 *
 * Prints one line per test, then a summary, and exits 0 only if every test PASSes:
 *     TEST <id> <PASS|FAIL|INCONCLUSIVE> <name> [details]
 *     TESTS total=21 pass=.. fail=.. inconclusive=..
 * T00-T14 are T-01's motor tests (target/tests/motor_test.c at 187a1bb, with T06 and T08 as strengthened in T-01b),
 * ported to simd and to ticks: expiry must come at exactly accept_tick + 10 (the wall time between is recorded, not
 * judged), plus the v2 checks (tick fields, L3, F5). Each T test starts a fresh simd on t-motor.scn and stops it with
 * SIGTERM; its trace is not kept (ruling R32 Q17).
 * S1-S6 run simd to its end and judge its plant trace, which simd writes to OUT_DIR/<label>.trace; autorun.sh prints
 * those files after this program's section, and the host checks them again (host/a6_check.py).
 *
 * INCONCLUSIVE means missing evidence: simd did not start or end in time, a devctl or helper failed, a trace file is
 * missing, malformed or incomplete, or events a test needed were overwritten (R4). A wrong value is FAIL. An S test is
 * PASS only if simd exited 0 and its SUMMARY says complete=1 lost=0 (ruling R33j); otherwise it is INCONCLUSIVE, or
 * FAIL if a value is wrong.
 * This file reads simd only through the device contract and the trace format; it does not include sim_core.h or
 * sim_scenario.h, so it checks simd against the documents, not against simd's own code (checked on the host).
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
#include "sim_lidar.h"
#include "sim_motor.h"
#include "sim_trace_read.h"

#define LEASE SIM_MOTOR_LEASE_TICKS
#define EXPIRE_WAIT_MS 500
#define TRIALS 20
#define SIMD_PRIO 40
#define MAX_LATENESS_NS 5000000LL      /* S5: every tick's lateness <= 5 ms (card; frozen by R33a) */
#define MAX_WINDOW_NS 105000000ULL      /* S5: every 10-tick window <= 105 ms (R33a; frozen) */
#define MIN_GAP_AFTER_STALL_NS 5000000ULL   /* S6: each of the 10 gaps after the STALL tick >= 5 ms (R33b) */

enum verdict { V_PASS = 0, V_FAIL = 1, V_INC = 2 };
static const char *const VNAME[] = { "PASS", "FAIL", "INCONCLUSIVE" };

static char simd_bin[256];
static char client_bin[256];
static char prio_bin[256];
static const char *fix_dir;
static const char *out_dir;
static int rfd = -1;            /* read-only motor fd for status/events while a simd runs */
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

static double ms_of(uint64_t ns)
{
    return (double)ns / 1e6;
}

/* ---- the motor, through the contract ------------------------------------------------------------------------ */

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

/* Poll status every 1 ms until simd's current tick is >= min or ms elapse (T10, T11: R36). Returns 0 reached,
 * ETIMEDOUT, or a devctl error. */
static int wait_tick(uint64_t min, unsigned ms, struct sim_motor_status *s)
{
    uint64_t t0 = fc_now_ns();
    int r;

    for (;;) {
        r = status(s);
        if (r != EOK) {
            return r;
        }
        if (s->tick >= min) {
            return 0;
        }
        if (fc_now_ns() - t0 >= (uint64_t)ms * 1000000ULL) {
            return ETIMEDOUT;
        }
        fc_sleep_ms(1);
    }
}

/* The status pair says EXPIRED came exactly LEASE ticks after the last accept. */
static int expired_on_tick(const struct sim_motor_status *s)
{
    return s->state == SIM_MOTOR_EXPIRED && s->last_state_change_tick - s->last_accept_tick == LEASE;
}

/* ---- simd processes ----------------------------------------------------------------------------------------- */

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

static void fixture(char *buf, size_t n, const char *name)
{
    snprintf(buf, n, "%s/%s", fix_dir, name);
}

static void out_path(char *buf, size_t n, const char *label, const char *ext)
{
    snprintf(buf, n, "%s/%s.%s", out_dir, label, ext);
}

static int paths_present(void)
{
    return access(SIM_MOTOR_PATH, F_OK) == 0 && access(SIM_LIDAR_PATH, F_OK) == 0;
}

/*
 * Start simd: scenario `scen` (a fixture name), accept log `replay` (a full path, or NULL), section label (or NULL),
 * stdout to `out` (a full path, or NULL for /dev/null). Waits for both devices, opens rfd. Returns the pid or -1 (note
 * written).
 */
static pid_t simd_start(const char *scen, const char *replay, const char *label, const char *out)
{
    char sp[300];
    char *argv[8];
    int a = 0;
    int st;
    int fd;
    pid_t pid;

    fixture(sp, sizeof sp, scen);
    argv[a++] = "simd";
    argv[a++] = "--scenario";
    argv[a++] = sp;
    if (replay != NULL) {
        argv[a++] = "--replay";
        argv[a++] = (char *)replay;
    }
    if (label != NULL) {
        argv[a++] = "--label";
        argv[a++] = (char *)label;
    }
    argv[a] = NULL;
    fd = open(out != NULL ? out : "/dev/null", O_WRONLY | O_CREAT | O_TRUNC, 0644);
    if (fd < 0) {
        note("cannot_open_output errno=%d", errno);
        return -1;
    }
    pid = spawn(simd_bin, argv, fd);
    close(fd);
    if (pid <= 0) {
        note("simd_spawn_failed");
        return -1;
    }
    for (int i = 0; i < 600; i++) {
        if (paths_present()) {
            rfd = open(SIM_MOTOR_PATH, O_RDONLY);
            if (rfd >= 0) {
                return pid;
            }
            break;
        }
        if (waitpid(pid, &st, WNOHANG) == pid) {
            note("simd_exited_at_start status=0x%x", (unsigned)st);
            return -1;
        }
        fc_sleep_ms(5);
    }
    note("simd_did_not_start");
    kill(pid, SIGKILL);
    waitpid(pid, NULL, 0);
    return -1;
}

static void wait_paths_gone(void)
{
    for (int i = 0; i < 400 && (access(SIM_MOTOR_PATH, F_OK) == 0 || access(SIM_LIDAR_PATH, F_OK) == 0); i++) {
        fc_sleep_ms(5);
    }
}

static void simd_stop(pid_t pid)
{
    if (rfd >= 0) {
        close(rfd);
        rfd = -1;
    }
    kill(pid, SIGTERM);
    waitpid(pid, NULL, 0);
    wait_paths_gone();
}

/* Wait up to ms for simd to end by itself. Returns its exit status, or -1 (killed; note written). */
static int simd_wait(pid_t pid, unsigned ms)
{
    uint64_t t0 = fc_now_ns();
    int st;

    if (rfd >= 0) {
        close(rfd);
        rfd = -1;
    }
    for (;;) {
        if (waitpid(pid, &st, WNOHANG) == pid) {
            wait_paths_gone();
            return WIFEXITED(st) ? WEXITSTATUS(st) : 128 + (WIFSIGNALED(st) ? WTERMSIG(st) : 0);
        }
        if (fc_now_ns() - t0 >= (uint64_t)ms * 1000000ULL) {
            note("simd_did_not_end_within_%ums", ms);
            kill(pid, SIGKILL);
            waitpid(pid, NULL, 0);
            wait_paths_gone();
            return -1;
        }
        fc_sleep_ms(10);
    }
}

/* ---- the plant trace (docs/trace-format.md), read with sim_trace_read.h (written from the document) -------- */

static char *read_all(const char *path, size_t *len)
{
    FILE *f = fopen(path, "rb");
    char *buf;
    long n;

    if (f == NULL) {
        return NULL;
    }
    if (fseek(f, 0, SEEK_END) != 0 || (n = ftell(f)) < 0 || fseek(f, 0, SEEK_SET) != 0) {
        fclose(f);
        return NULL;
    }
    buf = malloc((size_t)n + 1);
    if (buf != NULL && fread(buf, 1, (size_t)n, f) != (size_t)n) {
        free(buf);
        buf = NULL;
    }
    fclose(f);
    if (buf != NULL) {
        buf[n] = '\0';
        *len = (size_t)n;
    }
    return buf;
}

/* Load OUT_DIR/<label>.trace (trace_parse's rules). Returns 0, or -1 with a note. */
static int trace_load(const char *label, struct trace *t)
{
    char path[300];
    char why[200];
    size_t len = 0;
    char *buf;
    int r;

    out_path(path, sizeof path, label, "trace");
    buf = read_all(path, &len);
    if (buf == NULL) {
        memset(t, 0, sizeof *t);
        note("%s_trace_missing", label);
        return -1;
    }
    r = trace_parse(buf, len, label, t, why, sizeof why);
    free(buf);
    if (r != 0) {
        note("%s", why);
    }
    return r;
}

#define scen_has trace_scen_has

/* Run simd to its end with stdout to OUT_DIR/<label>.trace, call during() while it runs, then load the trace.
 * Returns 0, or -1 (verdict INCONCLUSIVE, note written). */
static int run_sim(const char *scen, const char *replay, const char *label, unsigned max_ms, void (*during)(pid_t),
                   struct trace *t)
{
    char out[300];
    pid_t pid;
    int rc;

    out_path(out, sizeof out, label, "trace");
    pid = simd_start(scen, replay, label, out);
    if (pid < 0) {
        worsen(V_INC);
        return -1;
    }
    if (during != NULL) {
        during(pid);
    }
    rc = simd_wait(pid, max_ms);
    if (rc != 0) {
        note("%s_simd_rc=%d", label, rc);
        worsen(V_INC);
        return -1;
    }
    if (trace_load(label, t) != 0) {
        worsen(V_INC);
        return -1;
    }
    return 0;
}

/* Read a fixture's expected values (expect_parse in sim_trace_read.h). */
static int expect_load(const char *name, struct expect *e)
{
    char path[300];
    size_t len;
    char *buf;
    int r;

    fixture(path, sizeof path, name);
    buf = read_all(path, &len);
    if (buf == NULL) {
        return -1;
    }
    r = expect_parse(buf, e);
    free(buf);
    return r;
}

/* Rows listed in e must equal the trace. Returns the number checked. */
static size_t check_expect(const struct trace *t, const struct expect *e)
{
    size_t n = 0;

    for (size_t i = 0; i < e->n; i++) {
        unsigned long long k = e->tick[i];

        if (k >= t->nrows) {
            CHECK(0, "expected_tick_%llu_missing", k);
            continue;
        }
        CHECK(t->rows[k].x == e->x[i] && t->rows[k].v == e->vel[i] && strcmp(t->rows[k].state, e->state[i]) == 0,
              "tick=%llu x=%lld v=%lld state=%s(expected %lld %lld %s)", k, (long long)t->rows[k].x,
              (long long)t->rows[k].v, t->rows[k].state, e->x[i], e->vel[i], e->state[i]);
        n++;
    }
    for (size_t i = 0; i < e->nr; i++) {
        unsigned long long k = e->rtick[i];

        CHECK(k < t->nrows && t->rows[k].rt == e->range[i], "range_tick=%llu(expected %u)", k, e->range[i]);
        n++;
    }
    return n;
}

/*
 * The lease, from the trace: an accepted command with no newer ACCEPT and no close during ticks a .. a+9 must leave
 * the state OK at tick a+9 and EXPIRED at tick a+10. Returns the number of such commands checked; *bad counts
 * violations and *bad_tick is the first.
 */
static size_t lease_from_trace(const struct trace *t, size_t *bad, unsigned long long *bad_tick)
{
    size_t checked = 0;

    *bad = 0;
    *bad_tick = 0;
    for (size_t i = 0; i < t->nevs; i++) {
        uint64_t a = t->evs[i].tick;
        int renewed = 0;

        if (t->evs[i].kind != 3 || a + LEASE >= t->nrows) {
            continue;
        }
        for (size_t j = i + 1; j < t->nevs && t->evs[j].tick <= a + LEASE - 1; j++) {
            if (t->evs[j].kind != 1) {
                renewed = 1;
            }
        }
        if (renewed) {
            continue;
        }
        checked++;
        if (strcmp(t->rows[a + LEASE - 1].state, "OK") != 0 || strcmp(t->rows[a + LEASE].state, "EXPIRED") != 0) {
            if ((*bad)++ == 0) {
                *bad_tick = a;
            }
        }
    }
    return checked;
}

/* ---- T00-T14 (ported from motor_test.c) --------------------------------------------------------------------- */

static void t00(void)
{
    struct sim_motor_status s;

    NEED(status(&s) == EOK, "status_devctl_failed");
    CHECK(s.struct_version == SIM_MOTOR_STRUCT_VERSION, "struct_version=%u", s.struct_version);
    CHECK(s.state == SIM_MOTOR_IDLE, "state=%u(expected IDLE)", s.state);
    CHECK(s.commanded_velocity_mm_s == 0, "v=%d", s.commanded_velocity_mm_s);
    CHECK(s.accepted == 0 && s.rejected == 0 && s.expired == 0 && s.disconnected == 0,
          "counters=%llu/%llu/%llu/%llu", (unsigned long long)s.accepted, (unsigned long long)s.rejected,
          (unsigned long long)s.expired, (unsigned long long)s.disconnected);
    CHECK(s.writer_connected == 0, "writer_connected=%u", s.writer_connected);
    CHECK(s.mode == SIM_MODE_LIVE, "mode=%u(expected live)", s.mode);
    CHECK(s.last_accept_ns == 0 && s.last_accept_tick == 0 && s.last_write_prio == 0,
          "accept_ns=%llu accept_tick=%llu write_prio=%u", (unsigned long long)s.last_accept_ns,
          (unsigned long long)s.last_accept_tick, s.last_write_prio);
    CHECK(s.last_state_change_tick <= s.tick, "change_tick=%llu > tick=%llu",
          (unsigned long long)s.last_state_change_tick, (unsigned long long)s.tick);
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
    CHECK(s.last_accept_ns != 0 && s.last_accept_tick <= s.tick, "accept_ns=%llu accept_tick=%llu tick=%llu",
          (unsigned long long)s.last_accept_ns, (unsigned long long)s.last_accept_tick, (unsigned long long)s.tick);
    CHECK(s.last_write_prio == SIMD_PRIO, "write_prio=%u(expected %d: fixed priority, R31c)", s.last_write_prio,
          SIMD_PRIO);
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

/* The newest event is a REJECT with this reason and seq (F5: seq 0 for SIZE and EXPIRED). */
static void newest_reject(const char *what, uint32_t reason, uint32_t seq)
{
    static struct sim_motor_events e;

    NEED(events(&e) == EOK, "events_devctl_failed");
    NEED(e.count > 0, "no_events");
    CHECK(e.ev[e.count - 1].type == SIM_MOTOR_EV_REJECT && e.ev[e.count - 1].reason == reason &&
              e.ev[e.count - 1].seq == seq,
          "%s_newest_event type=%u reason=%u seq=%u(expected REJECT/%u/%u)", what, e.ev[e.count - 1].type,
          e.ev[e.count - 1].reason, e.ev[e.count - 1].seq, reason, seq);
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
    newest_reject("11_bytes", SIM_MOTOR_REASON_SIZE, 0);
    r = send_raw(w, 13);
    CHECK(r == EMSGSIZE, "13_bytes_errno=%d(expected EMSGSIZE)", r);
    r = send_cmd(w, 0x1234, SIM_MOTOR_VERSION, 2, 100);
    CHECK(r == EPROTO, "bad_magic_errno=%d(expected EPROTO)", r);
    NEED(status(&s) == EOK, "status_devctl_failed");
    CHECK(s.last_reject_reason == SIM_MOTOR_REASON_MAGIC, "bad_magic_reason=%u", s.last_reject_reason);
    newest_reject("bad_magic", SIM_MOTOR_REASON_MAGIC, 2);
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
    uint64_t accept_tick = s.last_accept_tick;
    uint64_t t0 = fc_now_ns();

    while (s.state != SIM_MOTOR_EXPIRED && fc_now_ns() - t0 < (uint64_t)EXPIRE_WAIT_MS * 1000000ULL) {
        fc_sleep_ms(20);
        SEND(w, 1, 300);   /* repeated seq: rejected, must not renew the lease */
        sent++;
        NEED(status(&s) == EOK, "status_devctl_failed");
    }
    CHECK(s.state == SIM_MOTOR_EXPIRED, "not_expired_after_%dms state=%u", EXPIRE_WAIT_MS, s.state);
    CHECK(s.last_accept_ns == accept_ns && s.last_accept_tick == accept_tick, "lease_renewed_by_rejected_command");
    if (s.state == SIM_MOTOR_EXPIRED) {
        note("expiry_ticks=%llu wall_ms=%.3f repeated_seq_sends=%d",
             (unsigned long long)(s.last_state_change_tick - s.last_accept_tick),
             ms_of(s.last_state_change_ns - s.last_accept_ns), sent);
        CHECK(expired_on_tick(&s), "expiry_not_at_accept_tick+10");
    }
    CHECK(s.commanded_velocity_mm_s == 0, "v=%d", s.commanded_velocity_mm_s);
    close(w);
}

/*
 * T06: a second writer gets EBUSY whatever state the first writer's connection is in. First while IDLE (same process
 * O_WRONLY and O_RDWR, then a child), then (T-01b scope 6) while OK: before each OK probe the original writer sends a
 * fresh accepted command, and the status read right after the probe must still show OK with that seq and no new
 * acceptance. EXPIRED latches until close (R6) and only an open resets the state, so OK after the probe means OK
 * during it. If the lease ran out before the status read, the probe shows nothing: INCONCLUSIVE, never PASS.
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
    char *argv[] = { "sim_client", "open_writer", NULL };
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
    uint64_t tmin = UINT64_MAX;
    uint64_t tmax = 0;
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
            printf("TRIAL T07 n=%d ticks=none motor_ms=>%d client_ms=>%d\n", i + 1, EXPIRE_WAIT_MS, EXPIRE_WAIT_MS);
            CHECK(0, "trial=%d not_expired_after_%dms", i + 1, EXPIRE_WAIT_MS);
            close(w);
            continue;
        }
        uint64_t dt = s.last_state_change_tick - s.last_accept_tick;

        val[n] = s.last_state_change_ns - s.last_accept_ns;
        tmin = dt < tmin ? dt : tmin;
        tmax = dt > tmax ? dt : tmax;
        printf("TRIAL T07 n=%d ticks=%llu motor_ms=%.3f client_ms=%.3f\n", i + 1, (unsigned long long)dt,
               ms_of(val[n]), ms_of(t_seen - t_send));
        CHECK(dt == LEASE, "trial=%d expiry_ticks=%llu(expected %u)", i + 1, (unsigned long long)dt, LEASE);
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
        printf("EXPIRY_TRIALS measured=%d/%d ticks_min=%llu ticks_max=%llu wall_min_ms=%.3f wall_median_ms=%.3f "
               "wall_max_ms=%.3f judged=ticks\n", n, TRIALS, (unsigned long long)tmin, (unsigned long long)tmax,
               ms_of(val[0]), med, ms_of(val[n - 1]));
        fflush(stdout);
        note("measured=%d/%d ticks=%llu..%llu wall_min_ms=%.3f median_ms=%.3f max_ms=%.3f", n, TRIALS,
             (unsigned long long)tmin, (unsigned long long)tmax, ms_of(val[0]), med, ms_of(val[n - 1]));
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
    } else if (!expired_on_tick(s)) {
        note("expiry_ticks=%llu(expected %u)", (unsigned long long)(s->last_state_change_tick - s->last_accept_tick),
             LEASE);
        worsen(V_FAIL);
    }
    return w;
}

/* One rejection on an EXPIRED connection (T08): ETIMEDOUT, counted once with reason EXPIRED, logged as exactly one
 * new REJECT event with reason EXPIRED and seq 0 (F5: rejected before its payload is read), and v stays 0. */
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
        CHECK(e.ev[e.count - 1].type == SIM_MOTOR_EV_REJECT && e.ev[e.count - 1].reason == SIM_MOTOR_REASON_EXPIRED &&
                  e.ev[e.count - 1].seq == 0,
              "%s_newest_event type=%u reason=%u seq=%u(expected REJECT/EXPIRED/0)", what, e.ev[e.count - 1].type,
              e.ev[e.count - 1].reason, e.ev[e.count - 1].seq);
    }
}

/* T08 (R6; T-01b scope 6): after EXPIRED, every command on that connection (a valid next seq, an 11-byte write, a
 * zero-velocity command) is rejected, counted and logged, and v stays 0. */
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

/* T10. R36: the previous writer's last accept is at a tick >= 1 (checked), so a lease field that a reopen kept can't
 * read the same as one it reset; after the reopen both must be 0 (L3). */
static void t10(void)
{
    struct sim_motor_status s;
    uint64_t prev_ns;
    uint64_t prev_tick;
    int w;
    int r;

    NEED(wait_tick(1, 500, &s) == 0, "tick_not_1_within_500ms tick=%llu", (unsigned long long)s.tick);
    w = expired_writer(&s);
    if (w < 0 || v != V_PASS) {
        if (w >= 0) {
            close(w);
        }
        return;
    }
    prev_ns = s.last_accept_ns;     /* status at EXPIRED: the lease fields carry meaning (R33k) */
    prev_tick = s.last_accept_tick;
    close(w);
    NEED(prev_ns != 0 && prev_tick >= 1,
         "previous_writer accept_ns=%llu accept_tick=%llu(precondition: both nonzero)", (unsigned long long)prev_ns,
         (unsigned long long)prev_tick);
    NEED(wait_state(SIM_MOTOR_DISCONNECTED, 500, &s) == 0, "no_DISCONNECTED_after_close state=%u", s.state);
    CHECK(s.commanded_velocity_mm_s == 0, "v=%d", s.commanded_velocity_mm_s);
    w = open_writer();
    NEED(w >= 0, "reopen_errno=%d", errno);
    NEED(status(&s) == EOK, "status_devctl_failed");
    CHECK(s.state == SIM_MOTOR_IDLE && s.last_accepted_seq == 0, "after_reopen state=%u seq=%u", s.state,
          s.last_accepted_seq);
    CHECK(s.last_accept_ns == 0 && s.last_accept_tick == 0,
          "after_reopen accept_ns=%llu accept_tick=%llu(L3: 0) previous_writer accept_ns=%llu accept_tick=%llu",
          (unsigned long long)s.last_accept_ns, (unsigned long long)s.last_accept_tick, (unsigned long long)prev_ns,
          (unsigned long long)prev_tick);
    r = SEND(w, 1, 250);
    CHECK(r == 0, "seq1_after_reopen_errno=%d(seq must restart)", r);
    NEED(status(&s) == EOK, "status_devctl_failed");
    CHECK(s.state == SIM_MOTOR_OK && s.commanded_velocity_mm_s == 250, "state=%u v=%d", s.state,
          s.commanded_velocity_mm_s);
    close(w);
}

/* T11. R36: as T10, the previous writer's last accept is at a tick >= 1 (checked after a successful send only, so
 * an existing FAIL can't turn into INCONCLUSIVE), and after the reopen both lease fields must be 0 (L3). */
static void t11(void)
{
    struct sim_motor_status s;
    uint64_t prev_ns = 0;
    uint64_t prev_tick = 0;
    int w;
    int r;

    NEED(wait_tick(1, 500, &s) == 0, "tick_not_1_within_500ms tick=%llu", (unsigned long long)s.tick);
    w = open_writer();
    NEED(w >= 0, "open_writer_errno=%d", errno);
    CHECK((r = SEND(w, 1, 100)) == 0, "send1_errno=%d", r);
    if (r == 0) {
        int sr = status(&s);

        prev_ns = s.last_accept_ns;
        prev_tick = s.last_accept_tick;
        if (sr != EOK || (s.state != SIM_MOTOR_OK && s.state != SIM_MOTOR_EXPIRED) || prev_ns == 0 || prev_tick < 1) {
            close(w);
            NEED(0, "previous_writer status_rc=%d state=%u accept_ns=%llu accept_tick=%llu(precondition: OK or EXPIRED, "
                 "both nonzero)", sr, s.state, (unsigned long long)prev_ns, (unsigned long long)prev_tick);
        }
    }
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
        CHECK(s.last_accept_ns == 0 && s.last_accept_tick == 0,
              "after_reopen accept_ns=%llu accept_tick=%llu(L3: 0) previous_writer accept_ns=%llu accept_tick=%llu",
              (unsigned long long)s.last_accept_ns, (unsigned long long)s.last_accept_tick,
              (unsigned long long)prev_ns, (unsigned long long)prev_tick);
        close(w);
    }
}

/* Start sim_client stream; returns pid, sets *rd to the read end of its stdout pipe (non-blocking). */
static pid_t stream_client(int *rd)
{
    int p[2];
    char *argv[] = { "sim_client", "stream", "20", "400", NULL };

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
        note("expiry_ticks=%llu wall_ms=%.3f", (unsigned long long)(s.last_state_change_tick - s.last_accept_tick),
             ms_of(s.last_state_change_ns - s.last_accept_ns));
        CHECK(expired_on_tick(&s), "expiry_not_at_accept_tick+10");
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
    CHECK(e.struct_version == SIM_MOTOR_STRUCT_VERSION, "events_struct_version=%u", e.struct_version);
    CHECK(e.count == 5, "count=%u(expected 5)", e.count);
    for (unsigned i = 0; i < 5 && i < e.count; i++) {
        CHECK(e.ev[i].type == want[i], "ev%u_type=%u(expected %u)", i, e.ev[i].type, want[i]);
        CHECK(i == 0 || e.ev[i].t_ns >= e.ev[i - 1].t_ns, "ev%u_time_goes_back", i);
        CHECK(i == 0 || e.ev[i].tick >= e.ev[i - 1].tick, "ev%u_tick_goes_back", i);
    }
    if (e.count >= 4) {
        CHECK(e.ev[1].seq == 1 && e.ev[2].seq == 1 && e.ev[2].reason == SIM_MOTOR_REASON_SEQ,
              "accept/reject fields seq=%u/%u reason=%u", e.ev[1].seq, e.ev[2].seq, e.ev[2].reason);
        CHECK(e.ev[3].velocity_mm_s == 0, "expired_event_velocity=%d", e.ev[3].velocity_mm_s);
        note("accept_to_expired_event ticks=%llu wall_ms=%.3f", (unsigned long long)(e.ev[3].tick - e.ev[1].tick),
             ms_of(e.ev[3].t_ns - e.ev[1].t_ns));
        CHECK(e.ev[3].tick - e.ev[1].tick == LEASE, "event_expiry_not_at_accept_tick+10");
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

/* ---- S1-S6 -------------------------------------------------------------------------------------------------- */

/* S1: a replayed schedule gives the exact values the doc's formulas predict (s1.expect). */
static void s1(void)
{
    static struct trace t;
    static struct expect e;
    char rp[300];
    size_t n;

    fixture(rp, sizeof rp, "s1.accept");
    NEED(expect_load("s1.expect", &e) == 0 && e.n >= 20, "s1.expect_unreadable");
    if (run_sim("s1.scn", rp, "S1", 20000, NULL, &t) != 0) {
        return;
    }
    CHECK(scen_has(&t, "name=s1-physics") && scen_has(&t, "ticks_total=500") && scen_has(&t, "accel_mm_s2=1000") &&
              scen_has(&t, "brake_mm_s2=2000") && scen_has(&t, "mode=replay"),
          "scenario_line_does_not_match_s1.scn");
    CHECK(t.nrows == 501, "rows=%zu(expected 501)", t.nrows);
    n = check_expect(&t, &e);
    note("checked=%zu_expected_rows", n);
    trace_free(&t);
}

/* S2 lidar, while simd runs: the device contract and 20 live reads (compared with the trace afterwards). */
static struct sim_lidar_reading s2_reads[20];
static int s2_nreads;

/* B-T02-06 (Codex round, R39): every live lidar read S2 makes, with simd's status tick read just before (t0) and just
 * after (t1) it, so the read happened during a tick in [t0, t1]. */
#define S2_ALL_MAX 4096

struct lread {
    struct sim_lidar_reading r;
    uint64_t t0;
    uint64_t t1;
};

static struct lread s2_all[S2_ALL_MAX];
static int s2_nall;
static struct lread s2e_all[S2_ALL_MAX];
static int s2e_nall;

static void keep_read(struct lread *xs, int *n, const struct sim_lidar_reading *r, uint64_t t0, uint64_t t1)
{
    if (*n < S2_ALL_MAX) {
        xs[*n].r = *r;
        xs[*n].t0 = t0;
        xs[*n].t1 = t1;
        (*n)++;
    }
}

/* Contract v2's validity rule (docs/device-contract.md, "Lidar"), for a read during a tick in [t0, t1]: valid is 0 or
 * 1; valid 0 means measured_tick 0 and range 10000, and is wrong once the tick is >= L; valid 1 is wrong before tick
 * L, and its measured_tick is the tick - L. NULL if it holds, otherwise what broke. */
static const char *lidar_rule(const struct lread *x, uint64_t L)
{
    if (x->r.valid > 1) {
        return "valid_not_0_or_1";
    }
    if (x->r.valid == 0) {
        if (x->r.measured_tick != 0 || x->r.range_mm != SIM_LIDAR_MAX_MM) {
            return "invalid_reading_not_tick_0_range_10000";
        }
        return x->t0 >= L ? "invalid_reading_during_a_tick>=L" : NULL;
    }
    if (x->t1 < L) {
        return "valid_reading_before_tick_L";
    }
    if (x->r.measured_tick + L < x->t0 || x->r.measured_tick + L > x->t1) {
        return "measured_tick_is_not_the_read_tick-L";
    }
    return NULL;
}

/* Every kept read against the rule, and a valid one's range against the trace's true range at its measured tick.
 * Counts the reads made surely before tick L (t1 < L) and surely after (t0 >= L). */
static void check_reads(const char *what, const struct lread *xs, int n, uint64_t L, const struct trace *t,
                        int *early, int *late)
{
    int bad = 0;
    const char *why = NULL;
    const struct lread *first = NULL;

    for (int i = 0; i < n; i++) {
        const struct lread *x = &xs[i];
        const char *w = lidar_rule(x, L);

        if (w == NULL && x->r.valid == 1 &&
            (x->r.measured_tick >= t->nrows || x->r.range_mm != t->rows[x->r.measured_tick].rt)) {
            w = "range_disagrees_with_the_trace";
        }
        if (w != NULL && bad++ == 0) {
            why = w;
            first = x;
        }
        *early += x->t1 < L;
        *late += x->t0 >= L;
    }
    CHECK(bad == 0, "%s_reads_breaking_the_validity_rule=%d first=%s(valid=%u measured_tick=%llu range=%u ticks=%llu..%llu)",
          what, bad, why ? why : "-", first ? first->r.valid : 0, first ? (unsigned long long)first->r.measured_tick : 0ULL,
          first ? first->r.range_mm : 0, first ? (unsigned long long)first->t0 : 0ULL,
          first ? (unsigned long long)first->t1 : 0ULL);
}

static void s2_during(pid_t pid)
{
    unsigned char buf[64];
    int fd;
    ssize_t r;

    (void)pid;
    s2_nreads = 0;
    s2_nall = 0;
    errno = 0;
    fd = open(SIM_LIDAR_PATH, O_WRONLY);
    CHECK(fd < 0 && errno == EPERM, "lidar_O_WRONLY fd=%d errno=%d(expected EPERM)", fd, errno);
    if (fd >= 0) {
        close(fd);
    }
    errno = 0;
    fd = open(SIM_LIDAR_PATH, O_RDWR);
    CHECK(fd < 0 && errno == EPERM, "lidar_O_RDWR fd=%d errno=%d(expected EPERM)", fd, errno);
    if (fd >= 0) {
        close(fd);
    }
    fd = open(SIM_LIDAR_PATH, O_RDONLY);
    NEED(fd >= 0, "lidar_read_only_open_errno=%d", errno);
    memset(buf, 0, sizeof buf);
    r = write(fd, buf, sizeof(struct sim_lidar_reading));
    CHECK(r == -1 && errno == EBADF, "lidar_write rc=%zd errno=%d(expected EBADF)", r, errno);
    r = read(fd, buf, sizeof(struct sim_lidar_reading) - 1);
    CHECK(r == -1 && errno == EMSGSIZE, "lidar_23_byte_read rc=%zd errno=%d(expected EMSGSIZE)", r, errno);
    struct sim_motor_status st0;
    struct sim_motor_status st1;
    int s0 = status(&st0);

    r = read(fd, buf, sizeof buf);
    int s1 = status(&st1);
    CHECK(r == (ssize_t)sizeof(struct sim_lidar_reading), "lidar_64_byte_read rc=%zd(expected 24)", r);
    if (r == (ssize_t)sizeof(struct sim_lidar_reading)) {
        struct sim_lidar_reading lr;

        memcpy(&lr, buf, sizeof lr);
        CHECK(lr.magic == SIM_LIDAR_MAGIC && lr.version == SIM_LIDAR_VERSION && lr.reserved == 0,
              "lidar_magic=0x%x version=%u reserved=%u", lr.magic, lr.version, lr.reserved);
        if (s0 == EOK && s1 == EOK) {
            keep_read(s2_all, &s2_nall, &lr, st0.tick, st1.tick);   /* B-T02-06: the early read is checked too */
        }
    }
    /* R33i: 20 reads, each with a different measured_tick >= 63 (where the reported range changes every tick). */
    uint64_t t0 = fc_now_ns();
    uint64_t last = 0;

    while (s2_nreads < 20 && fc_now_ns() - t0 < 5000000000ULL) {
        struct sim_lidar_reading lr;
        struct sim_motor_status a;
        struct sim_motor_status b;
        int sa = status(&a);
        ssize_t n = read(fd, &lr, sizeof lr);
        int sb = status(&b);

        if (n == (ssize_t)sizeof lr && sa == EOK && sb == EOK) {
            keep_read(s2_all, &s2_nall, &lr, a.tick, b.tick);       /* B-T02-06: every read is checked */
        }
        if (n == (ssize_t)sizeof lr && lr.valid && lr.measured_tick >= 63 &&
            (s2_nreads == 0 || lr.measured_tick != last)) {
            s2_reads[s2_nreads++] = lr;
            last = lr.measured_tick;
        }
        fc_sleep_ms(2);
    }
    close(fd);
}

/* S2-early (B-T02-06): read the lidar from the first moment until well past tick L = 50, every read bracketed. */
static void s2e_during(pid_t pid)
{
    uint64_t t0 = fc_now_ns();
    int fd;

    (void)pid;
    s2e_nall = 0;
    fd = open(SIM_LIDAR_PATH, O_RDONLY);
    if (fd < 0) {
        return;   /* no reads: S2 is INCONCLUSIVE below */
    }
    while (s2e_nall < S2_ALL_MAX && fc_now_ns() - t0 < 5000000000ULL) {
        struct sim_lidar_reading lr;
        struct sim_motor_status a;
        struct sim_motor_status b;

        if (status(&a) != EOK || read(fd, &lr, sizeof lr) != (ssize_t)sizeof lr || status(&b) != EOK) {
            break;
        }
        keep_read(s2e_all, &s2e_nall, &lr, a.tick, b.tick);
        if (b.tick >= 70) {
            break;   /* well past L: both phases covered */
        }
        fc_sleep_ms(2);
    }
    close(fd);
}

/* S2: reported range at tick k equals the true range at tick k - L; valid 0 before L; the person shows exactly L
 * ticks after person_appear_tick; live reads agree with the trace. B-T02-06 (R39): every live read, the early ones
 * included, against contract v2's validity rule; and on s2-early.scn (L = 50) reads from both phases. */
static void s2(void)
{
    static struct trace t;
    char rp[300];
    const unsigned L = 3;
    const uint64_t appear = 60;
    size_t bad = 0;
    unsigned long long first_bad = 0;
    long long first_seen = -1;
    int valid_reads = 0;
    int person_reads = 0;

    fixture(rp, sizeof rp, "s2.accept");
    if (run_sim("s2.scn", rp, "S2", 10000, s2_during, &t) != 0) {
        return;
    }
    CHECK(scen_has(&t, "lidar_latency_ticks=3") && scen_has(&t, "person_appear_tick=60") &&
              scen_has(&t, "person_x_mm=6000"), "scenario_line_does_not_match_s2.scn");
    NEED(t.nrows == 121, "rows=%zu(expected 121)", t.nrows);
    for (size_t k = 0; k < t.nrows; k++) {
        const struct trow *r = &t.rows[k];
        int ok = k >= L ? r->rv == 1 && r->rtk == k - L && r->rr == t.rows[k - L].rt
                        : r->rv == 0 && r->rtk == 0 && r->rr == SIM_LIDAR_MAX_MM;   /* R33h */

        ok = ok && r->person == (k >= appear) && (k < appear ? r->rt == SIM_LIDAR_MAX_MM : r->rt < SIM_LIDAR_MAX_MM);
        if (!ok && bad++ == 0) {
            first_bad = k;
        }
        if (first_seen < 0 && r->rv == 1 && r->rr < SIM_LIDAR_MAX_MM) {
            first_seen = (long long)k;
        }
    }
    CHECK(bad == 0, "bad_ticks=%zu first=%llu", bad, first_bad);
    CHECK(first_seen == (long long)(appear + L), "person_first_reported_at=%lld(expected %llu)", first_seen,
          (unsigned long long)(appear + L));
    for (size_t k = appear + L + 1; k < t.nrows; k++) {   /* R33i: the fixture's reported range changes every tick */
        NEED(t.rows[k].rr != t.rows[k - 1].rr, "reported_range_unchanged_at_tick_%zu(fixture)", k);
    }
    for (int i = 0; i < s2_nreads; i++) {
        const struct sim_lidar_reading *lr = &s2_reads[i];

        valid_reads += lr->valid == 1;
        person_reads += lr->range_mm < SIM_LIDAR_MAX_MM;
        CHECK(lr->measured_tick < t.nrows && lr->range_mm == t.rows[lr->measured_tick].rt,
              "live_read_%d measured_tick=%llu range=%u disagrees_with_trace", i,
              (unsigned long long)lr->measured_tick, lr->range_mm);
        CHECK(i == 0 || lr->measured_tick > s2_reads[i - 1].measured_tick, "live_reads_not_distinct_ticks");
    }
    note("live_reads=%d valid=%d showing_person=%d first_measured_tick=%llu last=%llu", s2_nreads, valid_reads,
         person_reads, s2_nreads ? (unsigned long long)s2_reads[0].measured_tick : 0ULL,
         s2_nreads ? (unsigned long long)s2_reads[s2_nreads - 1].measured_tick : 0ULL);
    {
        int early = 0;
        int late = 0;

        check_reads("s2", s2_all, s2_nall, L, &t, &early, &late);
        note("all_reads=%d", s2_nall);
    }
    trace_free(&t);
    {
        static struct trace t2;
        int early = 0;
        int late = 0;

        if (run_sim("s2-early.scn", NULL, "S2-early", 10000, s2e_during, &t2) == 0) {
            CHECK(scen_has(&t2, "lidar_latency_ticks=50"), "scenario_line_does_not_match_s2-early.scn");
            check_reads("s2_early", s2e_all, s2e_nall, 50, &t2, &early, &late);
            note("s2_early_reads=%d before_L=%d after_L=%d", s2e_nall, early, late);
            trace_free(&t2);
            NEED(early >= 1 && late >= 1, "s2_early_reads_do_not_cover_both_phases(L=50)");
        }
    }
    NEED(s2_nreads == 20 && valid_reads == 20 && person_reads == 20,
         "fewer_than_20_live_reads_at_distinct_ticks>=63(R33i)");
}

/* S3: driving into the person records exactly one CONTACT; TRACE k keeps the v that moved the robot there, then
 * v = 0 and x stays from tick k+1 on (R33g). */
static void s3(void)
{
    static struct trace t;
    static struct expect e;
    char rp[300];

    fixture(rp, sizeof rp, "s3.accept");
    NEED(expect_load("s3.expect", &e) == 0 && e.contact >= 0 && e.n >= 3, "s3.expect_unreadable");
    if (run_sim("s3.scn", rp, "S3", 12000, NULL, &t) != 0) {
        return;
    }
    CHECK(scen_has(&t, "person_x_mm=1500") && scen_has(&t, "person_appear_tick=0"),
          "scenario_line_does_not_match_s3.scn");
    NEED(t.nrows == 261, "rows=%zu(expected 261)", t.nrows);
    CHECK(t.ncontact == 1 && t.contact_tick == (uint64_t)e.contact, "contacts=%zu tick=%llu(expected 1 at %lld)",
          t.ncontact, (unsigned long long)t.contact_tick, e.contact);
    if (t.ncontact == 1) {
        size_t bad = 0;

        for (size_t k = 0; k < t.nrows; k++) {
            const struct trow *r = &t.rows[k];
            int ok = k < t.contact_tick ? r->contact == 0
                     : k == t.contact_tick ? r->contact == 1
                                           : r->contact == 1 && r->v == 0 && r->x == t.rows[t.contact_tick].x;

            bad += !ok;
        }
        CHECK(bad == 0, "ticks_breaking_the_contact_latch=%zu", bad);
    }
    note("checked=%zu_expected_values contact_tick=%llu", check_expect(&t, &e), (unsigned long long)t.contact_tick);
    trace_free(&t);
}

/* S4, during the first replay: a live writer is refused (EBUSY) and status says replay mode (R32 Q6). */
static void s4_during_replay(pid_t pid)
{
    struct sim_motor_status s;
    int w;

    (void)pid;
    errno = 0;
    w = open(SIM_MOTOR_PATH, O_WRONLY);
    CHECK(w < 0 && errno == EBUSY, "live_writer_during_replay fd=%d errno=%d(expected EBUSY)", w, errno);
    if (w >= 0) {
        close(w);
    }
    NEED(status(&s) == EOK, "status_devctl_failed");
    CHECK(s.mode == SIM_MODE_REPLAY, "mode=%u(expected replay)", s.mode);
}

/* S4, the live run: sim_test is the writer, at wall-clock times. */
static void s4_live(pid_t pid)
{
    uint32_t seq = 0;
    int w = open_writer();
    int r;

    (void)pid;
    NEED(w >= 0, "live_open_errno=%d", errno);
    for (int i = 0; i < 30; i++) {
        CHECK((r = SEND(w, ++seq, 800)) == 0, "live_send_%u_errno=%d", seq, r);
        fc_sleep_ms(30);
    }
    CHECK((r = SEND(w, seq, 800)) == EINVAL, "live_stale_seq_errno=%d(expected EINVAL)", r);
    for (int i = 0; i < 10; i++) {
        CHECK((r = SEND(w, ++seq, 0)) == 0, "live_send_%u_errno=%d", seq, r);
        fc_sleep_ms(30);
    }
    fc_sleep_ms(250);                       /* longer than the lease: EXPIRED */
    CHECK((r = SEND(w, ++seq, 100)) == ETIMEDOUT, "live_send_after_lease_errno=%d(expected ETIMEDOUT)", r);
    close(w);
    fc_sleep_ms(50);
    w = open_writer();
    NEED(w >= 0, "live_reopen_errno=%d", errno);
    seq = 0;
    for (int i = 0; i < 15; i++) {
        CHECK((r = SEND(w, ++seq, -300)) == 0, "live_send_after_reopen_%u_errno=%d", seq, r);
        fc_sleep_ms(30);
    }
    close(w);
}

static int same_plant(const struct trace *a, const struct trace *b)
{
    return a->plant_len > 0 && a->plant_len == b->plant_len && memcmp(a->plant, b->plant, a->plant_len) == 0 &&
           a->alog_len == b->alog_len && (a->alog_len == 0 || memcmp(a->alog, b->alog, a->alog_len) == 0);
}

/* S4: the same replay twice is identical (wall time excluded); a live run's accept log, replayed, reproduces it. */
static void s4(void)
{
    static struct trace r1, r2, live, lr;
    char rp[300];
    char alog[300];
    size_t expired_rows = 0;
    size_t opens = 0;
    size_t accepts = 0;
    FILE *f;

    fixture(rp, sizeof rp, "s4.accept");
    if (run_sim("s4.scn", rp, "S4-replay1", 15000, s4_during_replay, &r1) != 0 ||
        run_sim("s4.scn", rp, "S4-replay2", 15000, NULL, &r2) != 0) {
        return;
    }
    NEED(r1.nrows == 301 && r2.nrows == 301 && r1.alog_len > 0, "replay_rows=%zu/%zu", r1.nrows, r2.nrows);
    CHECK(same_plant(&r1, &r2), "two_replays_differ plant_bytes=%zu/%zu", r1.plant_len, r2.plant_len);
    if (run_sim("s4.scn", NULL, "S4-live", 15000, s4_live, &live) != 0) {
        return;
    }
    for (size_t k = 0; k < live.nrows; k++) {
        expired_rows += strcmp(live.rows[k].state, "EXPIRED") == 0;
    }
    for (size_t i = 0; i < live.nevs; i++) {
        opens += live.evs[i].kind == 1;
        accepts += live.evs[i].kind == 3;
    }
    note("live expired_ticks=%zu opens=%zu accepts=%zu", expired_rows, opens, accepts);
    NEED(expired_rows >= 1 && opens >= 2 && accepts >= 5, "live_run_covers_too_little");
    out_path(alog, sizeof alog, "S4-live", "accept");
    f = fopen(alog, "wb");
    NEED(f != NULL && fwrite(live.alog, 1, live.alog_len, f) == live.alog_len && fclose(f) == 0,
         "cannot_write_live_accept_log");
    if (run_sim("s4.scn", alog, "S4-live-replay", 15000, NULL, &lr) != 0) {
        return;
    }
    CHECK(same_plant(&live, &lr), "live_and_its_replay_differ plant_bytes=%zu/%zu alog_bytes=%zu/%zu",
          live.plant_len, lr.plant_len, live.alog_len, lr.alog_len);
    note("plant_bytes=%zu accept_log_bytes=%zu", r1.plant_len, live.alog_len);
    trace_free(&r1);
    trace_free(&r2);
    trace_free(&live);
    trace_free(&lr);
}

/* S5, while simd runs: prio_break (adapted from Codex's motor_prio_break, M-02). */
static int s5_rc;

static void s5_during(pid_t pid)
{
    char *argv[] = { "prio_break", NULL };
    uint64_t t0 = fc_now_ns();
    pid_t p;
    int st;

    (void)pid;
    s5_rc = -1;
    fflush(stdout);
    p = spawn(prio_bin, argv, -1);
    NEED(p > 0, "prio_break_spawn_failed");
    for (;;) {
        if (waitpid(p, &st, WNOHANG) == p) {
            s5_rc = WIFEXITED(st) ? WEXITSTATUS(st) : -1;
            return;
        }
        if (fc_now_ns() - t0 > 20000000000ULL) {
            kill(p, SIGKILL);
            waitpid(p, NULL, 0);
            NEED(0, "prio_break_did_not_end_within_20s");
        }
        fc_sleep_ms(20);
    }
}

/* S5: a low-priority writer plus two FIFO 30 busy threads: every tick's lateness <= 5 ms and every 10-tick window
 * <= 105 ms (R33a), and the lease expires at exactly accept_tick + 10; prio_break must print no-repro. */
static void s5(void)
{
    static struct trace t;
    size_t bad = 0;
    unsigned long long bad_tick = 0;
    size_t checked;
    size_t over = 0;
    size_t wide = 0;
    uint64_t max_window = 0;

    if (run_sim("s5.scn", NULL, "S5", 30000, s5_during, &t) != 0) {
        return;
    }
    NEED(s5_rc == 0 || s5_rc == 1, "prio_break_rc=%d(setup failed)", s5_rc);
    CHECK(s5_rc == 0, "prio_break_rc=%d(BAD: see the PRIO_BREAK lines)", s5_rc);
    NEED(t.nrows == 901, "rows=%zu(expected 901)", t.nrows);
    for (size_t k = 1; k < t.nrows; k++) {
        long long late = (long long)(t.rows[k].wall - t.rows[k - 1].wall) - (long long)SIM_TICK_NS;

        over += late > MAX_LATENESS_NS;
    }
    for (size_t k = 0; k + LEASE < t.nrows; k++) {   /* R33a: windows of 10 consecutive ticks */
        uint64_t w = t.rows[k + 10].wall - t.rows[k].wall;

        wide += w > MAX_WINDOW_NS;
        max_window = w > max_window ? w : max_window;
    }
    CHECK(t.nstall == 0, "stalls=%zu", t.nstall);
    CHECK(over == 0, "ticks_later_than_5ms=%zu", over);
    CHECK(wide == 0, "10_tick_windows_over_105ms=%zu", wide);
    checked = lease_from_trace(&t, &bad, &bad_tick);
    CHECK(bad == 0, "lease_not_10_ticks bad=%zu first_accept_tick=%llu", bad, bad_tick);
    NEED(checked >= 11, "only_%zu_leases_to_check(expected 11, one per delay)", checked);
    note("max_lateness_us=%lld max_window_us=%llu leases_checked=%zu", t.max_lateness / 1000,
         (unsigned long long)(max_window / 1000), checked);
    trace_free(&t);
}

/* S6, while simd runs: send commands, then stop simd with SIGSTOP for 250 ms right after one is accepted. */
static uint64_t s6_stop_ns;
static int s6_writer = -1;

static void s6_during(pid_t pid)
{
    uint32_t seq = 0;
    int r;

    s6_stop_ns = 0;
    s6_writer = open_writer();
    NEED(s6_writer >= 0, "open_writer_errno=%d", errno);
    for (int i = 0; i < 20; i++) {
        CHECK((r = SEND(s6_writer, ++seq, 1000)) == 0, "send_%u_errno=%d", seq, r);
        fc_sleep_ms(30);
    }
    CHECK((r = SEND(s6_writer, ++seq, 1000)) == 0, "send_before_stop_errno=%d", r);
    uint64_t t0 = fc_now_ns();
    NEED(kill(pid, SIGSTOP) == 0, "SIGSTOP_errno=%d", errno);
    fc_sleep_ms(250);
    uint64_t t1 = fc_now_ns();
    NEED(kill(pid, SIGCONT) == 0, "SIGCONT_errno=%d", errno);
    s6_stop_ns = t1 - t0;
    /* the writer stays open (no close) so the lease, not a disconnect, ends the motion */
}

/* S6: a stopped simd shows a STALL line, no tick is skipped or duplicated, no physics step used the stop, no catch-up
 * burst follows it (each of the 10 gaps after the STALL tick >= 5 ms, R33b), and the lease counts ticks across it. */
static void s6(void)
{
    static struct trace t;
    size_t covering = 0;
    size_t bad = 0;
    unsigned long long first_bad = 0;
    uint64_t stall_tick = 0;
    uint64_t stall_ns = 0;
    uint64_t last_accept = 0;
    int have_accept = 0;
    int rc = run_sim("s6.scn", NULL, "S6", 15000, s6_during, &t);

    if (s6_writer >= 0) {
        close(s6_writer);
        s6_writer = -1;
    }
    if (rc != 0) {
        return;
    }
    NEED(s6_stop_ns >= 250000000ULL, "stop_not_measured");
    NEED(t.nrows == 201, "rows=%zu(expected 201)", t.nrows);
    for (size_t i = 0; i < t.nstall; i++) {
        if (t.stall_ns[i] >= s6_stop_ns) {
            covering++;
            stall_tick = t.stall_tick[i];
            stall_ns = t.stall_ns[i];
        }
    }
    CHECK(covering >= 1, "no_STALL_line_covering_the_%llu_ns_stop(stalls=%zu)", (unsigned long long)s6_stop_ns,
          t.nstall);
    if (covering >= 1) {
        uint64_t min_gap = UINT64_MAX;

        NEED(stall_tick + 10 < t.nrows, "fewer_than_10_ticks_after_the_stall");
        for (uint64_t j = stall_tick + 1; j <= stall_tick + 10; j++) {
            uint64_t g = t.rows[j].wall - t.rows[j - 1].wall;

            min_gap = g < min_gap ? g : min_gap;
        }
        note("min_gap_after_stall_ms=%.3f", ms_of(min_gap));
        CHECK(min_gap >= MIN_GAP_AFTER_STALL_NS, "catch_up_burst_after_stall(min_gap_ns=%llu)",
              (unsigned long long)min_gap);
    }
    for (size_t k = 1; k < t.nrows; k++) {
        int64_t dv = t.rows[k].v - t.rows[k - 1].v;
        int ok = t.rows[k].x - t.rows[k - 1].x == t.rows[k].v / 100 && t.rows[k].v % 100 == 0 && dv <= 20000 &&
                 dv >= -20000;

        if (!ok && bad++ == 0) {
            first_bad = k;
        }
    }
    CHECK(bad == 0, "steps_not_one_tick=%zu first=%llu", bad, first_bad);
    for (size_t i = 0; i < t.nevs; i++) {
        if (t.evs[i].kind == 3) {
            last_accept = t.evs[i].tick;
            have_accept = 1;
        }
    }
    NEED(have_accept && last_accept + LEASE < t.nrows, "no_last_accept_to_check");
    if (covering >= 1) {
        NEED(stall_tick > last_accept && stall_tick <= last_accept + LEASE,
             "stall_tick=%llu_not_inside_the_lease_of_accept_tick=%llu", (unsigned long long)stall_tick,
             (unsigned long long)last_accept);
    }
    CHECK(strcmp(t.rows[last_accept + LEASE - 1].state, "OK") == 0 &&
              strcmp(t.rows[last_accept + LEASE].state, "EXPIRED") == 0,
          "last_command(tick %llu) state_at_+9=%s at_+10=%s(expected OK, EXPIRED)", (unsigned long long)last_accept,
          t.rows[last_accept + LEASE - 1].state, t.rows[last_accept + LEASE].state);
    note("stop_ms=%.3f stall_tick=%llu stall_ms=%.3f stalls=%zu last_accept_tick=%llu", ms_of(s6_stop_ns),
         (unsigned long long)stall_tick, ms_of(stall_ns), t.nstall, (unsigned long long)last_accept);
    trace_free(&t);
}

/* ---- main --------------------------------------------------------------------------------------------------- */

struct test {
    const char *id;
    const char *name;
    void (*fn)(void);
    int own_simd;    /* 0: run against a fresh simd on t-motor.scn; 1: the test starts its own */
};

static const struct test TESTS[] = {
    { "T00", "start_state_idle", t00, 0 },
    { "T01", "valid_command_accepted", t01, 0 },
    { "T02", "velocity_limit_and_boundary", t02, 0 },
    { "T03", "malformed_rejected", t03, 0 },
    { "T04", "stale_seq_rejected", t04, 0 },
    { "T05", "rejected_commands_do_not_renew_lease", t05, 0 },
    { "T06", "single_writer_ebusy", t06, 0 },
    { "T07", "expiry_20_trials", t07, 0 },
    { "T08", "latched_after_expired", t08, 0 },
    { "T09", "expired_writer_keeps_slot", t09, 0 },
    { "T10", "recovery_by_reopen", t10, 0 },
    { "T11", "writer_close_disconnected", t11, 0 },
    { "T12", "sigkill_client_disconnected", t12, 0 },
    { "T13", "sigstop_client_expired_then_etimedout", t13, 0 },
    { "T14", "event_log", t14, 0 },
    { "S1", "physics_replay_exact", s1, 1 },
    { "S2", "lidar_latency_in_ticks", s2, 1 },
    { "S3", "contact_once_then_stopped", s3, 1 },
    { "S4", "determinism_replay_and_live", s4, 1 },
    { "S5", "fixed_priority_under_load", s5, 1 },
    { "S6", "stalled_simd_shows_and_moves_nothing", s6, 1 },
};

int main(int argc, char **argv)
{
    const char *bin = argc > 1 ? argv[1] : "/data/crashlab/bin";
    int counts[3] = { 0, 0, 0 };
    unsigned n = sizeof TESTS / sizeof TESTS[0];

    fix_dir = argc > 2 ? argv[2] : "/data/crashlab/fixtures";
    out_dir = argc > 3 ? argv[3] : "/data/crashlab/out";
    alarm(1000);
    signal(SIGPIPE, SIG_IGN);
    snprintf(simd_bin, sizeof simd_bin, "%s/simd", bin);
    snprintf(client_bin, sizeof client_bin, "%s/sim_client", bin);
    snprintf(prio_bin, sizeof prio_bin, "%s/prio_break", bin);
    for (unsigned i = 0; i < n; i++) {
        v = V_PASS;
        dlen = 0;
        detail[0] = '\0';
        if (TESTS[i].own_simd) {
            TESTS[i].fn();
        } else {
            pid_t m = simd_start("t-motor.scn", NULL, NULL, NULL);

            if (m < 0) {
                worsen(V_INC);
            } else {
                TESTS[i].fn();
                simd_stop(m);
            }
        }
        printf("TEST %s %s %s%s\n", TESTS[i].id, VNAME[v], TESTS[i].name, detail);
        fflush(stdout);
        counts[v]++;
    }
    printf("TESTS total=%u pass=%d fail=%d inconclusive=%d\n", n, counts[V_PASS], counts[V_FAIL], counts[V_INC]);
    fflush(stdout);
    return counts[V_PASS] == (int)n ? 0 : 1;
}
