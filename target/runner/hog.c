/*
 * hog (T-07, card scope 5; spec D7.5 (a); R326; R329 Q-L3, Q-L5 and correction C1): F7, the CPU hog. A lab program
 * started and stopped by the runner (target/runner/runner.c), never by simd, which only records the FAULT F7 line from
 * the scenario. The runner spawns it under its own security type (default__hog, tag "hog") and uid/gid 1001, never root,
 * with SIGUSR1 and SIGTERM blocked, and its stdout on a file in the run's output folder:
 *
 *   hog --priority P --threads N --wall-ms W
 *
 * It opens no device (R329 C1). Steps: N busy threads are created at SCHED_FIFO priority P, each reading back the
 * policy and priority it got and then waiting at a barrier; the main thread raises itself to SCHED_FIFO min(P + 1, 63)
 * (so it can stop them) and waits for SIGUSR1 (go) or SIGTERM. On go it notes CLOCK_MONOTONIC (start_ns) and releases
 * the threads, which spin on one flag and nothing else; it then waits for SIGTERM, or W ms after start_ns (its own
 * bound: the only stop when P is above the runner's 35, R329 Q-L3), sets the flag, notes stop_ns, joins the threads and
 * prints its record. Its ticks are read on the host by placing start_ns and stop_ns on the run's CYCLE wall_ns (the
 * same guest clock, R329 C1). No I/O happens while the threads spin; the record is printed after they stopped.
 *
 * Record (docs/trace-format.md, "The T-07 form", the hog's record):
 *   HOG pid=<n> uid=<n> gid=<n> type=<name|?> type_errno=<n> priority=<P> threads=<N> wall_ms=<W>
 *       start_ns=<n|none> stop_ns=<n> stop_by=<signal|wall|before_go>
 *   HOG-THREAD <i|main> policy=<SCHED_FIFO|SCHED_RR|SCHED_OTHER|?> priority=<n> errno=<n>
 * Exit: 0, or 2 for bad arguments (one line on stderr), or 1 when a thread could not be created (the record says which).
 *
 * QNX 8.0 documentation relied on: pthread_setschedparam() and the Programmer's Guide "Priority range" (an unprivileged
 * thread may use 1 .. 63 by default; PROCMGR_AID_PRIORITY only above), SchedGet() (sched_curpriority), sigtimedwait(),
 * secpol_type_id() and secpol_get_type_name() (Security Developer's Guide), and the lab's lesson that secpol_open(NULL,
 * SECPOL_USE_AS_DEFAULT) comes first (CLAUDE.md, T-01 M5).
 */
#include <dlfcn.h>
#include <errno.h>
#include <pthread.h>
#include <sched.h>
#include <secpol/secpol.h>
#include <signal.h>
#include <stdatomic.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/neutrino.h>
#include <time.h>
#include <unistd.h>

#define HOG_THREADS_MAX 2   /* the scenario grammar's f7_threads bound (OR5) */
#define HOG_PRIO_MAX 63     /* QNX's default unprivileged maximum */

static atomic_int stop_flag;
static pthread_mutex_t go_mu = PTHREAD_MUTEX_INITIALIZER;
static pthread_cond_t go_cv = PTHREAD_COND_INITIALIZER;
static int released;        /* under go_mu: the threads may leave their wait */

struct hog_thread {
    pthread_t t;
    int created;
    int policy;             /* what the thread read back about itself */
    int priority;
    int err;
};

static struct hog_thread th[HOG_THREADS_MAX];

static uint64_t mono_ns(void)
{
    struct timespec ts;

    clock_gettime(CLOCK_MONOTONIC, &ts);
    return (uint64_t)ts.tv_sec * 1000000000ULL + (uint64_t)ts.tv_nsec;
}

static const char *policy_name(int p)
{
    return p == SCHED_FIFO ? "SCHED_FIFO" : p == SCHED_RR ? "SCHED_RR" : p == SCHED_OTHER ? "SCHED_OTHER" : "?";
}

/* What this thread runs at, read back from the kernel. */
static void read_back(int *policy, int *priority, int *err)
{
    struct sched_param sp;

    memset(&sp, 0, sizeof sp);
    *policy = SchedGet(0, 0, &sp);
    *err = *policy == -1 ? errno : 0;
    *priority = sp.sched_curpriority;
}

static void spin(void)
{
    while (!atomic_load_explicit(&stop_flag, memory_order_relaxed)) {
    }
}

static void *busy(void *arg)
{
    struct hog_thread *h = arg;

    read_back(&h->policy, &h->priority, &h->err);
    pthread_mutex_lock(&go_mu);
    while (!released) {
        pthread_cond_wait(&go_cv, &go_mu);
    }
    pthread_mutex_unlock(&go_mu);
    spin();   /* returns at once when the flag was set before the release (no go, or a failed start) */
    return NULL;
}

/* "0" or [1-9][0-9]{0,8} into *out, at most max. */
static int number(const char *s, unsigned max, unsigned *out)
{
    unsigned v = 0;
    size_t n = strlen(s);

    if (n == 0 || n > 9 || (s[0] == '0' && n > 1)) {
        return 0;
    }
    for (size_t i = 0; i < n; i++) {
        if (s[i] < '0' || s[i] > '9') {
            return 0;
        }
        v = v * 10u + (unsigned)(s[i] - '0');
    }
    if (v > max) {
        return 0;
    }
    *out = v;
    return 1;
}

/* Let every waiting thread go: to spin, or, with the flag already set, to end. */
static void release_threads(void)
{
    pthread_mutex_lock(&go_mu);
    released = 1;
    pthread_cond_broadcast(&go_cv);
    pthread_mutex_unlock(&go_mu);
}

static int usage(const char *why)
{
    fprintf(stderr, "hog: %s\nusage: hog --priority 1..63 --threads 1..2 --wall-ms N\n", why);
    return 2;
}

/* This process's security type name, through libsecpol (dlopen, as the runner and simd do). */
static const char *own_type(int *err)
{
    __typeof__(&secpol_open) p_open;
    __typeof__(&secpol_type_id) p_id;
    __typeof__(&secpol_get_type_name) p_name;
    void *lib = dlopen("libsecpol.so.1", RTLD_NOW);
    secpol_file_t *h;
    const char *name;

    *err = 0;
    if (lib == NULL) {
        *err = ENOENT;
        return "?";
    }
    p_open = (__typeof__(p_open))dlsym(lib, "secpol_open");
    p_id = (__typeof__(p_id))dlsym(lib, "secpol_type_id");
    p_name = (__typeof__(p_name))dlsym(lib, "secpol_get_type_name");
    if (p_open == NULL || p_id == NULL || p_name == NULL) {
        *err = ENOSYS;
        return "?";
    }
    h = p_open(NULL, SECPOL_USE_AS_DEFAULT);
    if (h == NULL) {
        *err = errno != 0 ? errno : EINVAL;
        return "?";
    }
    name = p_name(h, p_id());
    if (name == NULL) {
        *err = ESRCH;
        return "?";
    }
    return name;
}

int main(int argc, char **argv)
{
    unsigned prio = 0, nthreads = 0, wall_ms = 0;
    int have_p = 0, have_t = 0, have_w = 0;
    sigset_t set;
    siginfo_t si;
    struct sched_param sp;
    pthread_attr_t at;
    struct timespec limit;
    uint64_t start_ns = 0, stop_ns;
    const char *stop_by;
    const char *type;
    int type_err;
    int mpol, mprio, merr;
    int sig;
    int failed = 0;

    for (int i = 1; i < argc; i += 2) {
        unsigned *slot = NULL;
        int *have = NULL;
        unsigned max = 0;

        if (i + 1 >= argc) {
            return usage("missing value");
        }
        if (strcmp(argv[i], "--priority") == 0) {
            slot = &prio, have = &have_p, max = HOG_PRIO_MAX;
        } else if (strcmp(argv[i], "--threads") == 0) {
            slot = &nthreads, have = &have_t, max = HOG_THREADS_MAX;
        } else if (strcmp(argv[i], "--wall-ms") == 0) {
            slot = &wall_ms, have = &have_w, max = 999999999u;
        }
        if (slot == NULL || *have) {
            return usage("unknown or repeated argument");
        }
        if (!number(argv[i + 1], max, slot)) {
            return usage("a value is not a number in its range");
        }
        *have = 1;
    }
    if (!have_p || !have_t || !have_w || prio < 1 || nthreads < 1 || wall_ms < 1) {
        return usage("--priority, --threads and --wall-ms are required, each at least 1");
    }
    sigemptyset(&set);
    sigaddset(&set, SIGUSR1);
    sigaddset(&set, SIGTERM);
    pthread_sigmask(SIG_BLOCK, &set, NULL);   /* the runner's spawn blocked them already; the threads inherit it */
    type = own_type(&type_err);
    atomic_store(&stop_flag, 0);
    pthread_attr_init(&at);
    pthread_attr_setinheritsched(&at, PTHREAD_EXPLICIT_SCHED);
    pthread_attr_setschedpolicy(&at, SCHED_FIFO);
    memset(&sp, 0, sizeof sp);
    sp.sched_priority = (int)prio;
    pthread_attr_setschedparam(&at, &sp);
    for (unsigned i = 0; i < nthreads; i++) {
        int r = pthread_create(&th[i].t, &at, busy, &th[i]);

        th[i].created = r == 0;
        if (r != 0) {
            th[i].err = r;
            th[i].policy = -1;
            failed = 1;
        }
    }
    memset(&sp, 0, sizeof sp);
    sp.sched_priority = (int)(prio + 1u <= HOG_PRIO_MAX ? prio + 1u : HOG_PRIO_MAX);
    merr = pthread_setschedparam(pthread_self(), SCHED_FIFO, &sp);
    {
        int e;

        read_back(&mpol, &mprio, &e);
        if (merr == 0) {
            merr = e;
        }
    }
    if (failed) {   /* a thread is missing: release the others at once, already stopped, and report */
        atomic_store(&stop_flag, 1);
        stop_by = "thread_create_failed";
    } else {
        sig = sigwaitinfo(&set, &si);
        if (sig == SIGUSR1) {
            start_ns = mono_ns();
            stop_by = NULL;
        } else {
            atomic_store(&stop_flag, 1);
            stop_by = "before_go";
        }
    }
    release_threads();   /* go: the threads spin; before go or after a failed start the flag is set, so they end */
    if (stop_by == NULL) {
        sigemptyset(&set);
        sigaddset(&set, SIGTERM);
        limit.tv_sec = (time_t)(wall_ms / 1000u);
        limit.tv_nsec = (long)(wall_ms % 1000u) * 1000000L;
        sig = sigtimedwait(&set, &si, &limit);
        stop_by = sig == SIGTERM ? "signal" : "wall";
        atomic_store(&stop_flag, 1);
    }
    stop_ns = mono_ns();
    for (unsigned i = 0; i < nthreads; i++) {
        if (th[i].created) {
            pthread_join(th[i].t, NULL);
        }
    }
    printf("HOG pid=%d uid=%d gid=%d type=%s type_errno=%d priority=%u threads=%u wall_ms=%u ", (int)getpid(),
           (int)getuid(), (int)getgid(), type, type_err, prio, nthreads, wall_ms);
    if (start_ns != 0) {
        printf("start_ns=%llu", (unsigned long long)start_ns);
    } else {
        printf("start_ns=none");
    }
    printf(" stop_ns=%llu stop_by=%s\n", (unsigned long long)stop_ns, stop_by);
    for (unsigned i = 0; i < nthreads; i++) {
        printf("HOG-THREAD %u policy=%s priority=%d errno=%d\n", i, policy_name(th[i].policy), th[i].priority,
               th[i].err);
    }
    printf("HOG-THREAD main policy=%s priority=%d errno=%d\n", policy_name(mpol), mprio, merr);
    fflush(stdout);
    return failed ? 1 : 0;
}
