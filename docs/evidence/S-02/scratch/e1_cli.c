/* e1_cli.c: throwaway, not product code (S-02 E1, R186; docs/evidence/S-02/plan.md section 3, "E1"; R299).
 *
 * The client of e1_srv.c (/dev/e1) for E1's cases (a)-(g). It judges nothing: it prints what each call returned,
 * and docs/evidence/S-02/scratch/e1_readout.py judges the cases from these lines and the server's records. Every write
 * has its own size, which also chooses its delay in the server's table (e1_srv.c, delay_ticks). Every wait is bounded
 * (WAIT_MS); a write still blocked after its wait is reported as such and is ended by the server's end (EIO) or by
 * this program's exit. Child processes are used where the case needs a process of its own (a signal, a kill).
 * The cases, in the order they run:
 *   d: 8 threads write sizes 8..15 at once (delays 9,2,6,1,8,3,7,4 ticks): replies out of accept order;
 *   e: two devctl ECHO requests, in=1 (deferred 4 ms) then in=2 (1 ms), each from its own thread;
 *   c: 32 threads write sizes 128..159 (1.5 s each); when all 32 wait, a 33rd write (size 160); when one has been
 *      answered, a write of size 5 (3 ticks);
 *   a: a child's write of size 96 (3 s), then (once it waits) a write of size 64 (400 ms, the "other" write) from a
 *      thread opened after the fork; once both wait, the child gets SIGUSR1 (a handler, no SA_RESTART);
 *   b: a child's write of size 97 (3 s); once it waits, the child gets SIGKILL;
 *   g: right after b, a write of size 65 (400 ms);
 *   f: two writes of sizes 192 and 193 (never due); once both wait, DCMD_E1_END.
 * Output: one section, "=== CRASHLAB BEGIN e1_cli" ... "=== CRASHLAB END e1_cli rc=<n>", lines "E1CLI <case> ...";
 * errno values are printed as numbers with their names (EINTR, EAGAIN, EIO, EBADF, ESRCH, ETIMEDOUT or E<n>).
 * rc: 0 all cases ran; 1 the device never appeared, or a setup call failed.
 */
#include <devctl.h>
#include <errno.h>
#include <fcntl.h>
#include <poll.h>
#include <pthread.h>
#include <signal.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>

#define E1_PATH "/dev/e1"
#define WAIT_MS 6000
/* The server's copy of these three is in e1_srv.c. */
#define DCMD_E1_ECHO __DIOTF(_DCMD_MISC, 0x41, uint32_t)
#define DCMD_E1_PENDING __DIOF(_DCMD_MISC, 0x42, uint32_t)
#define DCMD_E1_END __DIOT(_DCMD_MISC, 0x43, uint32_t)

struct job {
    uint32_t size;      /* a write's size, or 0 for a devctl ECHO */
    uint32_t in, out;   /* ECHO's value and its reply */
    volatile int done;
    long ret;
    int err;
    int64_t t0, t1;
    pthread_t th;
};

static char buf[256];
static int ctl = -1;    /* this process's own descriptor for DCMD_E1_PENDING and DCMD_E1_END */

static int64_t now_ns(void)
{
    struct timespec ts;

    clock_gettime(CLOCK_MONOTONIC, &ts);
    return (int64_t)ts.tv_sec * 1000000000LL + ts.tv_nsec;
}

static void nap_ms(int ms)
{
    struct timespec ts = { .tv_sec = ms / 1000, .tv_nsec = (long)(ms % 1000) * 1000000L };

    while (nanosleep(&ts, &ts) == -1 && errno == EINTR) {
    }
}

static const char *ename(int e)
{
    static char other[16];

    switch (e) {
    case 0: return "0";
    case EINTR: return "EINTR";
    case EAGAIN: return "EAGAIN";
    case EIO: return "EIO";
    case EBADF: return "EBADF";
    case ESRCH: return "ESRCH";
    case ETIMEDOUT: return "ETIMEDOUT";
    default:
        snprintf(other, sizeof other, "E%d", e);
        return other;
    }
}

static int open_e1(void)
{
    return open(E1_PATH, O_WRONLY | O_CLOEXEC);
}

/* The server's count of waiting writes, or -1. */
static int pending(void)
{
    uint32_t n = 0;

    return devctl(ctl, DCMD_E1_PENDING, &n, sizeof n, NULL) == EOK ? (int)n : -1;
}

/* Wait until the count of waiting writes satisfies the test (at least n, or less than n), at most WAIT_MS. */
static int wait_pending(int n, int at_least)
{
    for (int ms = 0; ms <= WAIT_MS; ms += 5) {
        int p = pending();

        if (p >= 0 && (at_least ? p >= n : p < n)) {
            return p;
        }
        nap_ms(5);
    }
    return -1;
}

static void *job_main(void *arg)
{
    struct job *j = arg;
    int fd = open_e1();

    j->t0 = now_ns();
    if (fd == -1) {
        j->ret = -2;
        j->err = errno;
    } else if (j->size != 0) {
        j->ret = (long)write(fd, buf, j->size);
        j->err = j->ret == -1 ? errno : 0;
    } else {
        uint32_t v = j->in;
        int r = devctl(fd, DCMD_E1_ECHO, &v, sizeof v, NULL);

        j->ret = r;
        j->err = r;
        j->out = v;
    }
    j->t1 = now_ns();
    if (fd != -1) {
        close(fd);
    }
    j->done = 1;
    return NULL;
}

static int start(struct job *j)
{
    j->done = 0;
    return pthread_create(&j->th, NULL, job_main, j) == 0 ? 0 : -1;
}

/* Wait at most WAIT_MS for every job; join the ones that ended. Returns how many ended. */
static int finish(struct job *j, int n)
{
    int ended = 0;

    for (int ms = 0; ms <= WAIT_MS; ms += 5) {
        ended = 0;
        for (int i = 0; i < n; i++) {
            ended += j[i].done ? 1 : 0;
        }
        if (ended == n) {
            break;
        }
        nap_ms(5);
    }
    for (int i = 0; i < n; i++) {
        if (j[i].done) {
            pthread_join(j[i].th, NULL);
        }
    }
    return ended;
}

static void print_write(const char *c, const struct job *j)
{
    if (!j->done) {
        printf("E1CLI %s size=%u ended=0 (still blocked after %d ms)\n", c, j->size, WAIT_MS);
    } else {
        printf("E1CLI %s size=%u ended=1 ret=%ld errno=%d(%s) t0_ns=%lld t1_ns=%lld\n", c, j->size, j->ret, j->err,
               ename(j->err), (long long)j->t0, (long long)j->t1);
    }
}

/* A child process that writes `size` bytes and reports "<ret> <errno>" on fd `rep`; SIGUSR1 has a handler with no
 * SA_RESTART, so a signal ends a blocked write with EINTR instead of restarting it. */
static void on_usr1(int s)
{
    (void)s;
}

static pid_t child_write(uint32_t size, int rep)
{
    pid_t pid;

    fflush(stdout);   /* nothing buffered is copied into the child */
    pid = fork();

    if (pid == 0) {
        struct sigaction sa;
        char line[64];
        int fd;
        long r;
        int e;

        memset(&sa, 0, sizeof sa);
        sa.sa_handler = on_usr1;
        sigemptyset(&sa.sa_mask);
        sa.sa_flags = 0;
        sigaction(SIGUSR1, &sa, NULL);
        fd = open_e1();
        r = fd == -1 ? -2 : (long)write(fd, buf, size);
        e = r < 0 ? errno : 0;
        snprintf(line, sizeof line, "%ld %d\n", r, e);
        if (write(rep, line, strlen(line)) < 0) {
            _exit(3);
        }
        _exit(0);
    }
    return pid;
}

/* The child's report, read with a bounded wait; 0 on success. */
static int read_report(int rep, long *ret, int *err)
{
    struct pollfd pf = { .fd = rep, .events = POLLIN };
    char line[64];
    ssize_t n;

    if (poll(&pf, 1, WAIT_MS) != 1) {
        return -1;
    }
    n = read(rep, line, sizeof line - 1);
    if (n <= 0) {
        return -1;
    }
    line[n] = '\0';
    return sscanf(line, "%ld %d", ret, err) == 2 ? 0 : -1;
}

/* waitpid with a bounded wait: the status text ("exited:N", "signaled:N" or "running"). */
static const char *reap(pid_t pid)
{
    static char out[32];
    int st;

    for (int ms = 0; ms <= WAIT_MS; ms += 5) {
        if (waitpid(pid, &st, WNOHANG) == pid) {
            if (WIFSIGNALED(st)) {
                snprintf(out, sizeof out, "signaled:%d", WTERMSIG(st));
            } else {
                snprintf(out, sizeof out, "exited:%d", WEXITSTATUS(st));
            }
            return out;
        }
        nap_ms(5);
    }
    return "running";
}

int main(void)
{
    struct job d[8], e[2], c[32], a_other, g, f[2];
    int64_t t0;
    int fds[2], p, p2, rc = 0, i;
    pid_t ch;
    long r;
    int er;

    memset(buf, 'e', sizeof buf);
    printf("=== CRASHLAB BEGIN e1_cli\n");
    t0 = now_ns();
    for (int ms = 0; ms <= 5000 && ctl == -1; ms += 5) {   /* the device wait, as the lab runner's (5 ms, 5 s) */
        ctl = open_e1();
        if (ctl == -1) {
            nap_ms(5);
        }
    }
    printf("E1CLI wait device=%s result=%s elapsed_ms=%lld\n", E1_PATH, ctl == -1 ? "timeout" : "ok",
           (long long)((now_ns() - t0) / 1000000));
    if (ctl == -1) {
        printf("=== CRASHLAB END e1_cli rc=1\n");
        return 1;
    }

    /* d: out-of-order replies, each with its own byte count */
    memset(d, 0, sizeof d);
    for (i = 0; i < 8; i++) {
        d[i].size = 8 + (uint32_t)i;
        if (start(&d[i]) != 0) {
            rc = 1;
        }
    }
    printf("E1CLI d ended=%d of 8\n", finish(d, 8));
    for (i = 0; i < 8; i++) {
        print_write("d", &d[i]);
    }

    /* e: deferred devctl replies, each carrying its own request's data */
    memset(e, 0, sizeof e);
    e[0].in = 1;
    e[1].in = 2;
    for (i = 0; i < 2; i++) {
        if (start(&e[i]) != 0) {
            rc = 1;
        }
        nap_ms(1);   /* in=1 reaches the server first, in=2 is answered first */
    }
    printf("E1CLI e ended=%d of 2\n", finish(e, 2));
    for (i = 0; i < 2; i++) {
        if (!e[i].done) {
            printf("E1CLI e in=%u ended=0\n", e[i].in);
        } else {
            printf("E1CLI e in=%u ended=1 rc=%ld(%s) out=%u t0_ns=%lld t1_ns=%lld\n", e[i].in, e[i].ret,
                   ename(e[i].err), e[i].out, (long long)e[i].t0, (long long)e[i].t1);
        }
    }

    /* c: the 32-write pending limit */
    memset(c, 0, sizeof c);
    p = wait_pending(1, 0);   /* nothing waits before the case starts */
    for (i = 0; i < 32; i++) {
        c[i].size = 128 + (uint32_t)i;
        if (start(&c[i]) != 0) {
            rc = 1;
        }
    }
    p = wait_pending(32, 1);
    printf("E1CLI c pending_before_33rd=%d\n", p);
    {
        int fd = open_e1();

        r = fd == -1 ? -2 : (long)write(fd, buf, 160);
        er = r < 0 ? errno : 0;
        printf("E1CLI c33 size=160 ret=%ld errno=%d(%s) pending_after=%d\n", r, er, ename(er), pending());
        p2 = wait_pending(32, 0);
        r = fd == -1 ? -2 : (long)write(fd, buf, 5);
        er = r < 0 ? errno : 0;
        printf("E1CLI c_after size=5 ret=%ld errno=%d(%s) pending_before=%d\n", r, er, ename(er), p2);
        if (fd != -1) {
            close(fd);
        }
    }
    printf("E1CLI c ended=%d of 32\n", finish(c, 32));
    for (i = 0; i < 32; i++) {
        print_write("c", &c[i]);
    }

    /* a: a client signalled while it waits; the other waiting write is unchanged */
    memset(&a_other, 0, sizeof a_other);
    a_other.size = 64;
    p = wait_pending(1, 0);
    if (pipe(fds) != 0) {
        rc = 1;
    }
    ch = child_write(96, fds[1]);   /* forked first, so the other write's descriptor is not the child's too */
    p = wait_pending(1, 1);
    if (start(&a_other) != 0) {
        rc = 1;
    }
    p = wait_pending(2, 1);
    printf("E1CLI a pending_before_signal=%d child=%d\n", p, (int)ch);
    if (ch > 0) {
        kill(ch, SIGUSR1);
    }
    if (read_report(fds[0], &r, &er) == 0) {
        printf("E1CLI a victim size=96 reported=1 ret=%ld errno=%d(%s) pending_after_victim=%d\n", r, er, ename(er),
               pending());
    } else {
        printf("E1CLI a victim size=96 reported=0\n");
    }
    printf("E1CLI a victim_status=%s\n", ch > 0 ? reap(ch) : "not_started");
    finish(&a_other, 1);
    print_write("a_other", &a_other);
    printf("E1CLI a pending_after_other=%d\n", wait_pending(1, 0));
    close(fds[0]);
    close(fds[1]);

    /* b: a client killed while its reply is pending; g: a new client right after */
    if (pipe(fds) != 0) {
        rc = 1;
    }
    p = wait_pending(1, 0);
    ch = child_write(97, fds[1]);
    p = wait_pending(1, 1);
    printf("E1CLI b pending_before_kill=%d child=%d\n", p, (int)ch);
    if (ch > 0) {
        kill(ch, SIGKILL);
    }
    printf("E1CLI b victim_status=%s pending_after_kill=%d\n", ch > 0 ? reap(ch) : "not_started", wait_pending(1, 0));
    close(fds[0]);
    close(fds[1]);
    memset(&g, 0, sizeof g);
    g.size = 65;
    if (start(&g) != 0) {
        rc = 1;
    }
    finish(&g, 1);
    print_write("g", &g);

    /* f: writes still waiting when the server ends */
    memset(f, 0, sizeof f);
    f[0].size = 192;
    f[1].size = 193;
    p = wait_pending(1, 0);
    for (i = 0; i < 2; i++) {
        if (start(&f[i]) != 0) {
            rc = 1;
        }
    }
    p = wait_pending(2, 1);
    {
        uint32_t z = 0;
        int dr = devctl(ctl, DCMD_E1_END, &z, sizeof z, NULL);

        printf("E1CLI f pending_before_end=%d end_devctl=%d(%s)\n", p, dr, ename(dr));
    }
    printf("E1CLI f ended=%d of 2\n", finish(f, 2));
    for (i = 0; i < 2; i++) {
        print_write("f", &f[i]);
    }
    printf("=== CRASHLAB END e1_cli rc=%d\n", rc);
    fflush(stdout);
    return rc;
}
