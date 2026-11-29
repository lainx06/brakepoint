/* e8_monitor.c: throwaway, not product code (S-02 E8, R186; docs/evidence/S-02/plan.md section 3, "E8"; R299 Q6).
 *
 * A scratch policy-event monitor for E8's pass condition (D12.1 (b), docs/spec-v1.md:2195-2213). It is built only for
 * stop Q3's scratch images, never for the lab. It uses libsecpolev as its installed header describes it
 * (~/qnx800/target/qnx/usr/include/secpol/secpolev.h, SDP 8.0, read locally; the local QNX 8.0 help has no page that
 * names secpolev, stop-q3.md section 1). No QNX sample or tutorial code is copied.
 *
 * Usage: e8_monitor <buffer_count> <flush_ms>   (e8_autorun.sh starts it with 64 100, before lab_test)
 * It calls secpolev_init(0, buffer_count, flush_ms) once. If that fails it prints its section and exits 1. Otherwise it
 * waits for events until SIGTERM (sent by e8_autorun.sh after lab_test and its records), then calls secpolev_flush()
 * and secpolev_shutdown(SECPOLEV_SHUTDOWN_NOWAIT) from its signal thread, and keeps reading until
 * secpolev_wait_event() returns SECPOLEV_EVENT_END or SECPOLEV_EVENT_ERROR.
 * Its standard output (a file in /dev/shmem, line-buffered, printed by e8_autorun.sh once the monitor has ended) is its
 * own section. Every string field is one token: "-" for NULL, any byte outside '!'..'~' and '%' itself written %XX.
 *   === CRASHLAB BEGIN e8_monitor
 *   E8MON start pid=<n> prio=<n> sched=<n> buffers=<n> flush_ms=<n> cycles_per_sec=<n>
 *   E8MON init rc=<0|-1> errno=<n>(<name>)
 *   E8MON ready                                            (only after init rc=0)
 *   EV seq=<n> kind=custom_perm flags=<hex> denied=<0|1> cycles=<n> pid=<n> name=<s> ptype=<s> class=<s> perm=<s>
 *     otype=<s> info_rc=<n> dropped=<n>                    (every custom permission event)
 *   EV seq=<n> kind=<path_attach|path_link> flags=.. denied=.. cycles=.. pid=.. name=.. ptype=.. path=<s>
 *     status=<n> info_rc=<n> dropped=<n>                   (every path event)
 *   EV seq=<n> kind=ability flags=.. denied=1 cycles=.. pid=.. name=.. ptype=.. aid=<n> ability=<s> aflags=<hex>
 *     start=<n> end=<n> info_rc=<n> dropped=<n>            (every denied ability test; the others are only counted)
 *   EV seq=<n> kind=other type=<n> flags=.. denied=.. cycles=.. pid=.. name=.. ptype=.. dropped=..
 *   AB ptype=<s> ability=<s> denied=<0|1> count=<n>       (every ability test, counted by these three, after END)
 *   E8MON stop signal=<n|none> flush_rc=<n> shutdown_rc=<n> shutdown_errno=<n>(<name>)
 *   E8MON end how=<end|error> events=<n> custom=<n> custom_denied=<n> path=<n> ability=<n> ability_denied=<n>
 *     other=<n> dropped_last=<n> dropped_after_end=<n> ab_overflow=<n>
 *   === CRASHLAB END e8_monitor rc=<0|1>
 * (An EV or end line is one line; it is shown on two here.) seq counts every event secpolev_wait_event() returned but
 * END and ERROR; "dropped" is secpolev_get_dropped_count() read right after that event (the header: "the number of
 * event fragments that have been dropped"; always 0 when secpolgenerate is in use). rc is 0 only when init succeeded
 * and the stream ended with END after this monitor's own shutdown.
 */
#include <errno.h>
#include <pthread.h>
#include <sched.h>
#include <secpol/secpolev.h>
#include <signal.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/syspage.h>
#include <unistd.h>

#define E8_AB_MAX 512u

struct ab_key {
    char *ptype, *ability;
    unsigned denied;
    unsigned long long count;
};

static struct ab_key ab[E8_AB_MAX];
static unsigned ab_n;
static unsigned long long ab_overflow;

static pthread_mutex_t stop_mx = PTHREAD_MUTEX_INITIALIZER;
static int stop_signal = -1;   /* the signal that started the shutdown, -1 if none came */
static int stop_flush_rc = -1, stop_rc = -1, stop_errno;

static const char *ename(int e)
{
    switch (e) {
    case 0: return "0";
    case EPERM: return "EPERM";
    case ENOENT: return "ENOENT";
    case EINTR: return "EINTR";
    case EAGAIN: return "EAGAIN";
    case ENOMEM: return "ENOMEM";
    case EBUSY: return "EBUSY";
    case EINVAL: return "EINVAL";
    case ENOTSUP: return "ENOTSUP";
    case ENOSYS: return "ENOSYS";
    default: return "other";
    }
}

/* One token: "-" for NULL, bytes outside '!'..'~' and '%' itself as %XX. */
static void tok(const char *s)
{
    if (s == NULL) {
        fputs("-", stdout);
        return;
    }
    if (*s == '\0') {
        fputs("%00", stdout);
        return;
    }
    for (const unsigned char *p = (const unsigned char *)s; *p != '\0'; p++) {
        if (*p < '!' || *p > '~' || *p == '%') {
            printf("%%%02X", *p);
        } else {
            putchar(*p);
        }
    }
}

static void ab_count(const char *ptype, const char *ability, unsigned denied)
{
    const char *pt = ptype != NULL ? ptype : "-";
    const char *an = ability != NULL ? ability : "-";

    for (unsigned i = 0; i < ab_n; i++) {
        if (ab[i].denied == denied && strcmp(ab[i].ptype, pt) == 0 && strcmp(ab[i].ability, an) == 0) {
            ab[i].count++;
            return;
        }
    }
    if (ab_n < E8_AB_MAX) {
        ab[ab_n].ptype = strdup(pt);
        ab[ab_n].ability = strdup(an);
        if (ab[ab_n].ptype != NULL && ab[ab_n].ability != NULL) {
            ab[ab_n].denied = denied;
            ab[ab_n].count = 1;
            ab_n++;
            return;
        }
    }
    ab_overflow++;   /* the table is full (or strdup failed): counted, never printed as a key */
}

/* The signal thread: on SIGTERM (or SIGINT, SIGHUP) flush, then ask for the end of the event stream. */
static void *stopper(void *arg)
{
    sigset_t *set = arg;
    int sig = 0;

    if (sigwait(set, &sig) != 0) {
        return NULL;
    }
    pthread_mutex_lock(&stop_mx);
    stop_signal = sig;
    stop_flush_rc = secpolev_flush();
    errno = 0;
    stop_rc = secpolev_shutdown(SECPOLEV_SHUTDOWN_NOWAIT);
    stop_errno = errno;
    pthread_mutex_unlock(&stop_mx);
    return NULL;
}

static void head(unsigned long long seq, const char *kind, unsigned flags)
{
    printf("EV seq=%llu kind=%s flags=0x%x denied=%u cycles=%llu pid=%d name=", seq, kind, flags,
           (flags & SECPOL_EVENT_FLAG_DENIED) != 0 ? 1u : 0u, (unsigned long long)secpolev_get_timestamp(),
           (int)secpolev_get_pid());
    tok(secpolev_get_process_name());
    fputs(" ptype=", stdout);
    tok(secpolev_get_process_type());
}

int main(int argc, char **argv)
{
    struct sched_param sp;
    sigset_t set;
    pthread_t th;
    char *end1 = NULL, *end2 = NULL;
    unsigned long nbuf, flush;
    unsigned long long seq = 0, custom = 0, custom_denied = 0, path = 0, ability = 0, ability_denied = 0, other = 0;
    unsigned long long dropped = 0;
    const char *how = "error";
    int rc, err, sig, frc, src, serr;

    setvbuf(stdout, NULL, _IOLBF, 0);
    puts("=== CRASHLAB BEGIN e8_monitor");
    if (argc != 3 || (nbuf = strtoul(argv[1], &end1, 10)) == 0 || *end1 != '\0' ||
        ((flush = strtoul(argv[2], &end2, 10)), *end2 != '\0') || nbuf > 4096 || flush > 10000) {
        puts("E8MON usage: e8_monitor <buffer_count 1..4096> <flush_ms 0..10000>");
        puts("=== CRASHLAB END e8_monitor rc=1");
        return 1;
    }
    sigemptyset(&set);
    sigaddset(&set, SIGTERM);
    sigaddset(&set, SIGINT);
    sigaddset(&set, SIGHUP);
    if (pthread_sigmask(SIG_BLOCK, &set, NULL) != 0) {
        puts("E8MON sigmask failed");
        puts("=== CRASHLAB END e8_monitor rc=1");
        return 1;
    }
    memset(&sp, 0, sizeof sp);
    (void)sched_getparam(0, &sp);
    printf("E8MON start pid=%d prio=%d sched=%d buffers=%lu flush_ms=%lu cycles_per_sec=%llu\n", (int)getpid(),
           sp.sched_priority, sched_getscheduler(0), nbuf, flush,
           (unsigned long long)SYSPAGE_ENTRY(qtime)->cycles_per_sec);
    errno = 0;
    rc = secpolev_init(0, (unsigned)nbuf, (unsigned)flush);
    err = errno;
    printf("E8MON init rc=%d errno=%d(%s)\n", rc, rc == 0 ? 0 : err, ename(rc == 0 ? 0 : err));
    if (rc != 0) {
        printf("E8MON end how=init_failed events=0 custom=0 custom_denied=0 path=0 ability=0 ability_denied=0 other=0 "
               "dropped_last=0 dropped_after_end=0 ab_overflow=0\n");
        puts("=== CRASHLAB END e8_monitor rc=1");
        return 1;
    }
    if (pthread_create(&th, NULL, stopper, &set) != 0) {
        puts("E8MON stopper thread failed");
        (void)secpolev_shutdown(SECPOLEV_SHUTDOWN_IMMEDIATE);
        puts("=== CRASHLAB END e8_monitor rc=1");
        return 1;
    }
    puts("E8MON ready");
    for (;;) {
        unsigned flags = 0;
        secpolev_event_type_t t = secpolev_wait_event(&flags);

        if (t == SECPOLEV_EVENT_END) {
            how = "end";
            break;
        }
        if (t == SECPOLEV_EVENT_ERROR) {
            how = "error";
            break;
        }
        seq++;
        if (t == SECPOLEV_EVENT_CUSTOM_PERM) {
            const char *cl = NULL, *pe = NULL, *ot = NULL;
            int irc = secpolev_get_custom_perm_info(&cl, &pe, &ot);

            custom++;
            custom_denied += (flags & SECPOL_EVENT_FLAG_DENIED) != 0;
            head(seq, "custom_perm", flags);
            fputs(" class=", stdout);
            tok(irc == 0 ? cl : NULL);
            fputs(" perm=", stdout);
            tok(irc == 0 ? pe : NULL);
            fputs(" otype=", stdout);
            tok(irc == 0 ? ot : NULL);
            dropped = secpolev_get_dropped_count();
            printf(" info_rc=%d dropped=%llu\n", irc, (unsigned long long)dropped);
        } else if (t == SECPOLEV_EVENT_PATH_ATTACH || t == SECPOLEV_EVENT_PATH_LINK) {
            const char *pa = NULL;
            secpolev_path_event_status_t st = SECPOLEV_PATH_EVENT_UNKNOWN;
            int irc = secpolev_get_path_info(&pa, &st);

            path++;
            head(seq, t == SECPOLEV_EVENT_PATH_ATTACH ? "path_attach" : "path_link", flags);
            fputs(" path=", stdout);
            tok(irc == 0 ? pa : NULL);
            dropped = secpolev_get_dropped_count();
            printf(" status=%d info_rc=%d dropped=%llu\n", (int)st, irc, (unsigned long long)dropped);
        } else if (t == SECPOLEV_EVENT_ABILITY_TEST) {
            unsigned id = 0, af = 0;
            const char *an = NULL;
            uint64_t s = 0, e = 0;
            int irc = secpolev_get_ability_info(&id, &an, &af, &s, &e);
            unsigned denied = (flags & SECPOL_EVENT_FLAG_DENIED) != 0;

            ability++;
            ability_denied += denied;
            ab_count(secpolev_get_process_type(), irc == 0 ? an : NULL, denied);
            dropped = secpolev_get_dropped_count();
            if (denied) {
                head(seq, "ability", flags);
                printf(" aid=%u ability=", id);
                tok(irc == 0 ? an : NULL);
                printf(" aflags=0x%x start=%llu end=%llu info_rc=%d dropped=%llu\n", af, (unsigned long long)s,
                       (unsigned long long)e, irc, (unsigned long long)dropped);
            }
        } else {
            other++;
            printf("EV seq=%llu kind=other type=%d", seq, (int)t);
            dropped = secpolev_get_dropped_count();
            printf(" flags=0x%x dropped=%llu\n", flags, (unsigned long long)dropped);
        }
    }
    {
        uint64_t after = secpolev_get_dropped_count();

        for (unsigned i = 0; i < ab_n; i++) {
            fputs("AB ptype=", stdout);
            tok(ab[i].ptype);
            fputs(" ability=", stdout);
            tok(ab[i].ability);
            printf(" denied=%u count=%llu\n", ab[i].denied, ab[i].count);
        }
        pthread_mutex_lock(&stop_mx);
        sig = stop_signal;
        frc = stop_flush_rc;
        src = stop_rc;
        serr = stop_errno;
        pthread_mutex_unlock(&stop_mx);
        if (sig < 0) {
            printf("E8MON stop signal=none flush_rc=-1 shutdown_rc=-1 shutdown_errno=0(0)\n");
        } else {
            printf("E8MON stop signal=%d flush_rc=%d shutdown_rc=%d shutdown_errno=%d(%s)\n", sig, frc, src,
                   src == 0 ? 0 : serr, ename(src == 0 ? 0 : serr));
        }
        printf("E8MON end how=%s events=%llu custom=%llu custom_denied=%llu path=%llu ability=%llu ability_denied=%llu "
               "other=%llu dropped_last=%llu dropped_after_end=%llu ab_overflow=%llu\n", how, seq, custom,
               custom_denied, path, ability, ability_denied, other, (unsigned long long)dropped,
               (unsigned long long)after, ab_overflow);
        rc = (strcmp(how, "end") == 0 && sig >= 0 && src == 0) ? 0 : 1;
        printf("=== CRASHLAB END e8_monitor rc=%d\n", rc);
    }
    return rc;
}
