/* e5_hog.c: throwaway, not product code (S-02 E5, R186; docs/evidence/S-02/plan.md section 3, "E5"; R255; R299 Q7
 * and Q8). Built only for stop Q4b's scratch images (docs/evidence/S-02/q4b/build-q4b.sh), never for the lab.
 *
 * A busy SCHED_FIFO hog (spec F7, docs/CONTEXT.md's fault table): N threads at priority P, each busy for B ms at the
 * start of every T ms of CLOCK_MONOTONIC (the clock simd's TRACE wall_ns uses, target/sim/simd.c), optionally each
 * pinned to its own CPU (thread i to CPU i), all with the same burst times. Written from the QNX 8.0 references read
 * locally (pthread_attr_setschedparam, pthread_condattr_setclock, clock_gettime, ThreadCtl _NTO_TCTL_RUNMASK; the
 * programmer's guide's "Priority range": unprivileged threads may use 1 .. 63 by default). No QNX sample or tutorial
 * code is copied.
 *
 * Usage: e5_hog --threads N --prio P --burst-ms B --period-ms T [--pin]
 *               [--after-file PATH --delay-ms D --count K]
 *   N 1..8, P 1..63, 1 <= B < T <= 10000; --pin needs N <= 8 CPUs (thread i gets runmask 1<<i).
 *   Without --after-file: the first burst starts 100 ms after the threads are ready, then every T ms until SIGTERM.
 *   With --after-file: the bursts start D ms (0..60000) after PATH first exists (polled every 5 ms), K bursts (1..100)
 *   T ms apart, then the threads sleep until SIGTERM.
 * Output (stdout, flushed at each line; e5_autorun.sh keeps it in a file and prints it after lab_test):
 *   E5HOG START argv=<the arguments> pid=<pid>
 *   E5HOG THREAD i=<i> created=0|1 ready=0|1 policy=<got> prio=<got> runmask=<hex|none> runmask_rc=<rc> errno=<e>
 *   E5HOG READY status=ok|fail threads=N prio=P burst_ms=B period_ms=T pin=0|1 now_ns=<CLOCK_MONOTONIC ns>
 *   E5HOG TRIGGER file=PATH found_ns=<ns> first_burst_ns=<ns>                            (--after-file only)
 *   E5HOG GO first_burst_ns=<ns>
 *   then, after SIGTERM or SIGINT:
 *   E5HOG BURST i=<thread> k=<n> start_ns=<ns> end_ns=<ns>                               (one per burst run)
 *   E5HOG END status=ok|fail bursts=<total> lost=<records not kept> signal=<n>
 * status=fail on READY when any thread could not be created at SCHED_FIFO P, did not get policy SCHED_FIFO at P, or
 * (with --pin) its ThreadCtl returned -1; the threads that exist still run, and the readout calls the run
 * INCONCLUSIVE. Exit 0 after END, 2 on a usage error (one "E5HOG ERROR ..." line), 1 on another error.
 */
#include <errno.h>
#include <pthread.h>
#include <sched.h>
#include <signal.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/neutrino.h>
#include <sys/stat.h>
#include <time.h>
#include <unistd.h>

#define MAX_THREADS 8
#define MAX_BURSTS 4096
#define NS_PER_MS 1000000LL

struct burst { int64_t start, end; };
struct hog {
    pthread_t tid;
    int index, created, policy, prio, runmask_rc, runmask_errno, ready;
    unsigned lost;
    int nb;
    struct burst b[MAX_BURSTS];
};

static int n_threads, prio, burst_ms, period_ms, pin, count, delay_ms;
static const char *after_file;
static struct hog hogs[MAX_THREADS];
static pthread_mutex_t mx = PTHREAD_MUTEX_INITIALIZER;
static pthread_cond_t cv;            /* CLOCK_MONOTONIC: readiness, go, stop and every sleep wait on it */
static int n_ready, go, stop;
static int64_t first_burst;

static int64_t now_ns(void)
{
    struct timespec ts;
    clock_gettime(CLOCK_MONOTONIC, &ts);
    return (int64_t)ts.tv_sec * 1000000000LL + ts.tv_nsec;
}

static struct timespec ts_of(int64_t ns)
{
    struct timespec ts;
    ts.tv_sec = ns / 1000000000LL;
    ts.tv_nsec = ns % 1000000000LL;
    return ts;
}

static void *hog_main(void *arg)
{
    struct hog *h = arg;
    struct sched_param sp;
    int pol = -1;
    if (pin) {
        uint64_t mask = (uint64_t)1 << h->index;
        h->runmask_rc = ThreadCtl(_NTO_TCTL_RUNMASK, (void *)(uintptr_t)mask);
        h->runmask_errno = h->runmask_rc == -1 ? errno : 0;
    }
    if (pthread_getschedparam(pthread_self(), &pol, &sp) == 0) {
        h->policy = pol;
        h->prio = sp.sched_priority;
    }
    pthread_mutex_lock(&mx);
    h->ready = 1;
    n_ready++;
    pthread_cond_broadcast(&cv);
    while (!go && !stop)
        pthread_cond_wait(&cv, &mx);
    int64_t start = first_burst;
    pthread_mutex_unlock(&mx);
    for (int k = 0; count == 0 || k < count; k++) {
        int64_t at = start + (int64_t)k * period_ms * NS_PER_MS;
        struct timespec ts = ts_of(at);
        pthread_mutex_lock(&mx);
        while (!stop && now_ns() < at) {
            if (pthread_cond_timedwait(&cv, &mx, &ts) == ETIMEDOUT)
                break;
        }
        int s = stop;
        pthread_mutex_unlock(&mx);
        if (s)
            break;
        int64_t b0 = now_ns(), end = at + (int64_t)burst_ms * NS_PER_MS, t = b0;
        while (t < end && !__atomic_load_n(&stop, __ATOMIC_RELAXED))
            t = now_ns();
        if (h->nb < MAX_BURSTS) {
            h->b[h->nb].start = b0;
            h->b[h->nb].end = t;
            h->nb++;
        } else {
            h->lost++;
        }
    }
    pthread_mutex_lock(&mx);
    while (!stop)
        pthread_cond_wait(&cv, &mx);
    pthread_mutex_unlock(&mx);
    return NULL;
}

static int num(const char *s, int lo, int hi, int *out)
{
    char *e;
    long v;
    errno = 0;
    v = strtol(s, &e, 10);
    if (errno || e == s || *e || v < lo || v > hi)
        return -1;
    *out = (int)v;
    return 0;
}

static int usage(const char *why)
{
    printf("E5HOG ERROR usage: %s\n", why);
    fflush(stdout);
    return 2;
}

int main(int argc, char **argv)
{
    int have_n = 0, have_p = 0, have_b = 0, have_t = 0, have_d = 0, have_c = 0;
    char line[512];
    size_t off = 0;
    line[0] = '\0';
    for (int i = 1; i < argc; i++) {
        int n = snprintf(line + off, sizeof line - off, "%s%s", i > 1 ? " " : "", argv[i]);
        if (n < 0 || (size_t)n >= sizeof line - off)
            return usage("arguments too long");
        off += (size_t)n;
    }
    for (int i = 1; i < argc; i++) {
        const char *a = argv[i], *v = i + 1 < argc ? argv[i + 1] : NULL;
        if (!strcmp(a, "--pin")) { pin = 1; continue; }
        if (v == NULL)
            return usage("an option without its value");
        if (!strcmp(a, "--threads")) { if (num(v, 1, MAX_THREADS, &n_threads)) return usage("--threads 1..8"); have_n = 1; }
        else if (!strcmp(a, "--prio")) { if (num(v, 1, 63, &prio)) return usage("--prio 1..63"); have_p = 1; }
        else if (!strcmp(a, "--burst-ms")) { if (num(v, 1, 10000, &burst_ms)) return usage("--burst-ms 1..10000"); have_b = 1; }
        else if (!strcmp(a, "--period-ms")) { if (num(v, 2, 10000, &period_ms)) return usage("--period-ms 2..10000"); have_t = 1; }
        else if (!strcmp(a, "--after-file")) { after_file = v; }
        else if (!strcmp(a, "--delay-ms")) { if (num(v, 0, 60000, &delay_ms)) return usage("--delay-ms 0..60000"); have_d = 1; }
        else if (!strcmp(a, "--count")) { if (num(v, 1, 100, &count)) return usage("--count 1..100"); have_c = 1; }
        else return usage("unknown option");
        i++;
    }
    if (!have_n || !have_p || !have_b || !have_t)
        return usage("--threads, --prio, --burst-ms and --period-ms are required");
    if (burst_ms >= period_ms)
        return usage("--burst-ms must be less than --period-ms");
    if ((after_file != NULL) != have_d || have_d != have_c)
        return usage("--after-file, --delay-ms and --count go together");
    printf("E5HOG START argv=%s pid=%d\n", line, (int)getpid());
    fflush(stdout);

    sigset_t set;
    sigemptyset(&set);
    sigaddset(&set, SIGTERM);
    sigaddset(&set, SIGINT);
    if (pthread_sigmask(SIG_BLOCK, &set, NULL) != 0) {
        printf("E5HOG ERROR pthread_sigmask\n");
        return 1;
    }
    pthread_condattr_t ca;
    if (pthread_condattr_init(&ca) != 0 || pthread_condattr_setclock(&ca, CLOCK_MONOTONIC) != 0 ||
        pthread_cond_init(&cv, &ca) != 0) {
        printf("E5HOG ERROR cond init\n");
        return 1;
    }
    int status_ok = 1;
    for (int i = 0; i < n_threads; i++) {
        pthread_attr_t at;
        struct sched_param sp;
        memset(&sp, 0, sizeof sp);
        sp.sched_priority = prio;
        hogs[i].index = i;
        hogs[i].policy = hogs[i].prio = -1;
        int rc = pthread_attr_init(&at);
        if (rc == 0) rc = pthread_attr_setinheritsched(&at, PTHREAD_EXPLICIT_SCHED);
        if (rc == 0) rc = pthread_attr_setschedpolicy(&at, SCHED_FIFO);
        if (rc == 0) rc = pthread_attr_setschedparam(&at, &sp);
        if (rc == 0) rc = pthread_create(&hogs[i].tid, &at, hog_main, &hogs[i]);
        if (rc != 0) {
            printf("E5HOG ERROR create i=%d rc=%d\n", i, rc);
            status_ok = 0;
        } else {
            hogs[i].created = 1;
        }
        pthread_attr_destroy(&at);
    }
    int created = 0;
    for (int i = 0; i < n_threads; i++)
        created += hogs[i].created;
    struct timespec lim = ts_of(now_ns() + 5000 * NS_PER_MS);
    pthread_mutex_lock(&mx);
    while (n_ready < created)
        if (pthread_cond_timedwait(&cv, &mx, &lim) == ETIMEDOUT)
            break;
    pthread_mutex_unlock(&mx);
    for (int i = 0; i < n_threads; i++) {
        struct hog *h = &hogs[i];
        char rm[32];
        if (pin)
            snprintf(rm, sizeof rm, "0x%llx", (unsigned long long)((uint64_t)1 << i));
        else
            snprintf(rm, sizeof rm, "none");
        printf("E5HOG THREAD i=%d created=%d ready=%d policy=%d prio=%d runmask=%s runmask_rc=%d errno=%d\n", i,
               h->created, h->ready, h->policy, h->prio, rm, h->runmask_rc, h->runmask_errno);
        if (!h->created || !h->ready || h->policy != SCHED_FIFO || h->prio != prio || (pin && h->runmask_rc == -1))
            status_ok = 0;
    }
    printf("E5HOG READY status=%s threads=%d prio=%d burst_ms=%d period_ms=%d pin=%d now_ns=%lld\n",
           status_ok ? "ok" : "fail", n_threads, prio, burst_ms, period_ms, pin, (long long)now_ns());
    fflush(stdout);

    int sig = 0;
    int64_t start;
    if (after_file != NULL) {
        struct timespec poll = { 0, 5 * NS_PER_MS };
        struct stat st;
        siginfo_t si;
        for (;;) {
            if (stat(after_file, &st) == 0)
                break;
            int s = sigtimedwait(&set, &si, &poll);
            if (s == SIGTERM || s == SIGINT) {
                sig = s;
                break;
            }
        }
        int64_t found = now_ns();
        start = found + (int64_t)delay_ms * NS_PER_MS;
        if (sig == 0)
            printf("E5HOG TRIGGER file=%s found_ns=%lld first_burst_ns=%lld\n", after_file, (long long)found,
                   (long long)start);
        else
            printf("E5HOG TRIGGER file=%s not_found signal=%d\n", after_file, sig);
        fflush(stdout);
    } else {
        start = now_ns() + 100 * NS_PER_MS;
    }
    pthread_mutex_lock(&mx);
    first_burst = start;
    go = 1;
    if (sig)
        stop = 1;
    pthread_cond_broadcast(&cv);
    pthread_mutex_unlock(&mx);
    if (!sig) {
        printf("E5HOG GO first_burst_ns=%lld\n", (long long)start);
        fflush(stdout);
        while (sig != SIGTERM && sig != SIGINT)
            sigwait(&set, &sig);
    }
    pthread_mutex_lock(&mx);
    __atomic_store_n(&stop, 1, __ATOMIC_RELAXED);
    pthread_cond_broadcast(&cv);
    pthread_mutex_unlock(&mx);
    int total = 0;
    unsigned lost = 0;
    for (int i = 0; i < n_threads; i++) {
        if (!hogs[i].created)
            continue;
        pthread_join(hogs[i].tid, NULL);
        for (int k = 0; k < hogs[i].nb; k++)
            printf("E5HOG BURST i=%d k=%d start_ns=%lld end_ns=%lld\n", i, k, (long long)hogs[i].b[k].start,
                   (long long)hogs[i].b[k].end);
        total += hogs[i].nb;
        lost += hogs[i].lost;
    }
    printf("E5HOG END status=%s bursts=%d lost=%u signal=%d\n", status_ok ? "ok" : "fail", total, lost, sig);
    fflush(stdout);
    return 0;
}
