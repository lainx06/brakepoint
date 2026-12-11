/*
 * sim_test's reader of simd's plant trace (docs/trace-format.md) and of the fixtures' expected values (T-02).
 * Portable C (stdio, stdlib, string only), written from the documents: it does not include sim_core.h or
 * sim_scenario.h, so sim_test checks simd's output against the format, not against simd's own printer. The host
 * compiles it too (tests/host/trace_read_host.c) and checks it on traces printed by the core (test_fixtures.py).
 * T-03a: lab_test uses it too; it reads the T-03a form (LOG and FAULT lines, SUMMARY with log= and fault=), the only
 * form the T-03a simd prints.
 * T-12b (plan section 5, R394 item 3 = Q-L1 (a)): it reads the T-07 form in 1D too (docs/trace-format.md, "The T-07
 * form", "Faults new in v5", "F8", "REJECT and the allowance records"): the LAUNCH line (plant=1d, contract 4 or 5),
 * a CYCLE line right after each TRACE line, SUMMARY with or without reject_total, REJECT lines (kept, live runs
 * only), FAULT F6, F7 and F8 (F8 is accept-log input, as F2 and F3 are), and a SCENARIO line of any length. It
 * refuses by name what no lab_test or sim_test row gives it: a 2D section (<label>_trace_form_2d_not_read) and an
 * allowance section (<label>_trace_form_allowance_not_read: a SCENARIO line holding lidar_age_min, which every
 * allowance file holds, or FAULT 0 F5 delay_max).
 */
#ifndef SIM_TRACE_READ_H
#define SIM_TRACE_READ_H

#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define SIM_TR_TICK_NS 10000000LL   /* the nominal tick (docs/scenario-format.md) */
#define SIM_TR_MAX_STALLS 64
#define SIM_TR_REJECT_KEPT 4096     /* T-12b: simd keeps the first 4096 REJECT records (spec D8.6 (a)) */

struct trow {
    int64_t x;
    int64_t v;
    int cmd;
    char state[16];
    unsigned rt;
    unsigned rr;
    uint64_t rtk;
    unsigned rv;
    unsigned person;
    unsigned contact;
    uint64_t wall;
};

struct tev {
    uint64_t tick;
    int kind;                   /* 1 open, 2 close, 3 accept */
    unsigned seq;
    int v;
    int uid;                    /* R96 #1: WRITER open -- the client's effective uid simd witnessed (-1 if not recorded) */
    int gid;                    /* T-03c: WRITER open -- the witnessed effective gid (-1 if not recorded) */
    char wtype[24];             /* R96 #1: WRITER open -- the client's security type ("" if not recorded) */
};

/* A LOG line (T-03a): a /dev/sim/log write accepted at tick, of bytes bytes. */
struct tlog {
    uint64_t tick;
    unsigned bytes;
    char outcome[16];           /* replied lost unblocked closed end */
    long long done;             /* the done tick, or -1 for none */
};

/* A FAULT line (T-03a; T-03b adds F4; T-12b reads F6, F7 and F8 of the T-07 form). */
struct tfault {
    uint64_t tick;
    int kind;                   /* 1 .. 8 (F1 .. F8) */
    long long value;            /* F1: person_x_mm; F4: at_tick; F5: log_latency_ticks; F2/F3/F8: pgid;
                                 * F6: ticks (-1 for none; on the end line too, the onset's); F7: priority */
    int sent;                   /* F2/F3/F8: 0 or 1; else -1 */
    int event;                  /* T-12b: F6 1 onset, 2 end; else 0 */
    char variant;               /* T-12b: F6 'a' or 'b'; else 0 */
    long long threads;          /* T-12b: F7's threads; else -1 */
    long long ticks;            /* T-12b: F7's ticks (-1 for none); else -1 */
};

/* A REJECT line (T-11b; read from T-12b): a message a device refused for its content or size. Recorded evidence;
 * not an accept-log input and not a plant fact. */
struct treject {
    uint64_t tick;
    long long pid;
    char device[8];             /* motor, log or lidar (scan is the 2D plant's device) */
    char reason[16];
    unsigned seq;
    unsigned bytes;
};

/* A DENIED line (T-03b): a policy-refused open. Recorded evidence; not an accept-log input and not a plant fact.
 * T-03c (R117): the line names its device (`device=motor` or `device=ctl`); the T-03b form has none, read with
 * device "" so the committed T-03b sections stay readable. A section holds one form only. */
#define SIM_TR_DENIED_TYPE_MAX 24
struct tdenied {
    uint64_t tick;
    long pid;
    char type[SIM_TR_DENIED_TYPE_MAX + 1];
    char result[16];            /* the errno name, e.g. EPERM */
    int writer_held;            /* 0 or 1 */
    char device[8];             /* "motor", "ctl", or "" (the T-03b form) */
};

/* A CLIENT line (T-03c, R115): an open simd granted on the motor, the lidar or the log, with the kernel's view of the
 * client. Recorded evidence; not an accept-log input. */
struct tclient {
    uint64_t tick;
    char device[8];             /* motor, lidar or log */
    char access[5];             /* r, w, rw, or none (a connect with neither, R131 #1) */
    long pid;
    int uid, gid;
    char type[SIM_TR_DENIED_TYPE_MAX + 1];
};

struct trace {
    struct trow *rows;
    size_t nrows;
    struct tev *evs;
    size_t nevs;
    uint64_t stall_tick[SIM_TR_MAX_STALLS];
    uint64_t stall_ns[SIM_TR_MAX_STALLS];
    size_t nstall;
    size_t ncontact;
    uint64_t contact_tick;
    char *scenario;             /* the SCENARIO line, with a trailing space (T-12b: on the heap, any length) */
    char *plant;                /* TRACE lines without wall_ns, each with "\n" */
    size_t plant_len;
    char *alog;                 /* WRITER, ACCEPT, LOG, FAULT F2/F3 lines, each with "\n" (the accept log) */
    size_t alog_len;
    struct tlog *logs;
    size_t nlogs;
    struct tfault *faults;
    size_t nfaults;
    struct tdenied *denied;     /* T-03b: DENIED lines (F4 refused opens) */
    size_t ndenied;
    int denied_form;            /* T-03c: 0 no DENIED line yet, 1 the T-03b form, 2 the T-03c form (with device=) */
    struct tclient *clients;    /* T-03c (R115): CLIENT lines */
    size_t nclients;
    long long max_lateness;     /* largest (wall_k - wall_(k-1)) - 10 ms */
    int form;                   /* T-12b: 0 the committed form, 1 the T-07 form (a LAUNCH line) */
    int contract;               /* T-12b: the LAUNCH line's contract, 4 or 5; 0 in the committed form */
    int replay;                 /* T-12b: 1 when the section has a REPLAY line */
    size_t ncycles;             /* T-12b: CYCLE lines (the T-07 form: one per TRACE line) */
    long long max_late2;        /* T-12b: largest wall_ns - deadline_ns of ticks 1 .. (spec D4.1 (a), measure 2) */
    long long max_over2;        /* T-12b: largest done_ns - deadline_ns of ticks 1 .. */
    struct treject *rejects;    /* T-12b: REJECT lines, at most SIM_TR_REJECT_KEPT */
    size_t nrejects;
    long long reject_total;     /* T-12b: SUMMARY's reject_total, or -1 when the line has none */
};

static inline void trace_free(struct trace *t)
{
    free(t->scenario);
    free(t->rejects);
    free(t->rows);
    free(t->evs);
    free(t->plant);
    free(t->alog);
    free(t->logs);
    free(t->faults);
    free(t->denied);
    free(t->clients);
    memset(t, 0, sizeof *t);
}

static inline int trace_append(char **buf, size_t *len, const char *s, size_t n)
{
    char *b = (char *)realloc(*buf, *len + n + 2);

    if (b == NULL) {
        return -1;
    }
    memcpy(b + *len, s, n);
    b[*len + n] = '\n';
    *len += n + 1;
    b[*len] = '\0';
    *buf = b;
    return 0;
}

/* T-12b: a REJECT line's device and reason are a pair docs/trace-format.md lists for a 1D run, and its seq is 0 where
 * the document says so (every device but the motor; the motor's SIZE and EXPIRED). 1 when they are, else 0. */
static inline int trace_reject_ok(const char *dv, const char *rs, unsigned seq)
{
    static const char *const motor[] = {"SIZE", "MAGIC", "VERSION", "VELOCITY", "SEQ", "EXPIRED", "YAW"};

    if (strcmp(dv, "motor") == 0) {
        for (size_t i = 0; i < sizeof motor / sizeof motor[0]; i++) {
            if (strcmp(rs, motor[i]) == 0) {
                return (strcmp(rs, "SIZE") != 0 && strcmp(rs, "EXPIRED") != 0) || seq == 0;
            }
        }
        return 0;
    }
    if (seq != 0) {
        return 0;
    }
    if (strcmp(dv, "log") == 0) {
        return strcmp(rs, "SIZE") == 0 || strcmp(rs, "EMPTY") == 0;
    }
    return strcmp(dv, "lidar") == 0 && strcmp(rs, "SHORT") == 0;
}

/* T-12b: a `<n|none>` field: 0 with *out the number (-1 for none), or -1 when it is neither. */
static inline int trace_num_or_none(const char *s, long long *out)
{
    unsigned long long v = 0;

    if (strcmp(s, "none") == 0) {
        *out = -1;
        return 0;
    }
    if (*s == '\0' || strlen(s) > 18) {   /* 18 digits fit a long long: no legal value is refused for its size */
        return -1;
    }
    for (const char *p = s; *p != '\0'; p++) {
        if (*p < '0' || *p > '9') {
            return -1;
        }
        v = v * 10 + (unsigned long long)(*p - '0');
    }
    *out = (long long)v;
    return 0;
}

/* T-12b: the SCENARIO text (with its trailing space) has a token that starts with `prefix` (a key and its '='). */
static inline int trace_scen_has_prefix(const char *scen, const char *prefix)
{
    char tok[64];

    snprintf(tok, sizeof tok, " %s", prefix);
    return scen != NULL && strstr(scen, tok) != NULL;
}

static inline int trace_scen_has(const struct trace *t, const char *kv);

/*
 * Parse one simd section held in buf[0 .. len) (modified in place: line ends become NULs). Every line must have the
 * documented form and order, and the section must be complete: SUMMARY complete=1 and lost=0 with counts equal to the
 * lines, and END rc=0 (ruling R33j). Returns 0, or -1 with the reason in why.
 */
static inline int trace_parse(char *buf, size_t len, const char *label, struct trace *t, char *why, size_t whylen)
{
    char want_begin[80];
    char sec[64];
    size_t nl = 0;
    char *save = NULL;
    int stage = 0;              /* 0 BEGIN, 1 SCENARIO, 2 body, 3 after SUMMARY, 4 after END */
    long long s_ticks = -1, s_trace = -1, s_accept = -1, s_writer = -1, s_stall = -1, s_lost = -1, s_complete = -1;
    long long s_log = -1, s_fault = -1;
    char s_contact[16] = "";
    size_t naccept = 0, nwriter = 0;
    int end_rc = -1;
    long long s_reject = -1;    /* T-12b: SUMMARY's reject_total, -1 when the line has none */
    int need_cycle = 0;         /* T-12b: the T-07 form's CYCLE line is due (the last line was a TRACE line) */
    long long f6_on = -1, f6_len = -1;   /* T-12b: F6's onset tick and its ticks (-1: none) */
    char f6_var = 0;
    int f6_end = 0, f7_seen = 0, f8_seen = 0, f23_seen = 0;

    memset(t, 0, sizeof *t);
    t->reject_total = -1;
    snprintf(want_begin, sizeof want_begin, "=== CRASHLAB BEGIN simd.%s", label);
    if (len == 0 || buf[len - 1] != '\n') {
        snprintf(why, whylen, "%s_trace_missing_or_empty", label);
        return -1;
    }
    for (char *l = strtok_r(buf, "\n", &save); l != NULL; l = strtok_r(NULL, "\n", &save)) {
        unsigned long long tk = 0, a = 0, w = 0;
        long long x = 0, y = 0;
        unsigned u1 = 0, u2 = 0, u3 = 0, u4 = 0, u5 = 0;
        int i1 = 0;
        int n = -1;
        int wuid = -1, wgid = -1;   /* R96 #1: WRITER open client uid/gid */
        char s16[16];
        char wtype[24] = "";
        long long rt = -1;          /* T-12b: a SUMMARY line's reject_total */

        nl++;
        if (stage == 0) {
            if (strcmp(l, want_begin) != 0) {
                goto bad;
            }
            stage = 1;
            continue;
        }
        if (stage == 1) {
            size_t sl = strlen(l);

            if (strncmp(l, "SCENARIO ", 9) != 0) {
                goto bad;
            }
            t->scenario = (char *)malloc(sl + 2);
            if (t->scenario == NULL) {
                goto bad;
            }
            memcpy(t->scenario, l, sl);
            t->scenario[sl] = ' ';
            t->scenario[sl + 1] = '\0';
            if (trace_scen_has_prefix(t->scenario, "lidar_age_min=")) {   /* T-12b: an allowance file's key */
                snprintf(why, whylen, "%s_trace_form_allowance_not_read", label);
                return -1;
            }
            stage = 2;
            continue;
        }
        if (stage == 2 && strncmp(l, "REPLAY ", 7) == 0 && t->nrows == 0 && t->form == 0) {
            t->replay = 1;
            continue;
        }
        if (stage == 2 && strncmp(l, "LAUNCH ", 7) == 0) {   /* T-12b: the T-07 form's one LAUNCH line */
            char pl[3] = "";
            int ct = 0;
            char cv[40];

            n = 0;
            if (nl != 3 + (size_t)t->replay || strncmp(l, "LAUNCH prefix=/", 15) != 0 ||
                sscanf(l, "LAUNCH prefix=%*[^ ] contract=%d plant=%2[a-z0-9]%n", &ct, pl, &n) != 2 || n <= 0 ||
                l[n] != '\0' || (ct != 4 && ct != 5)) {
                goto bad;
            }
            if (strcmp(pl, "2d") == 0) {
                snprintf(why, whylen, "%s_trace_form_2d_not_read", label);
                return -1;
            }
            snprintf(cv, sizeof cv, "contract_version=%d", ct);
            if (strcmp(pl, "1d") != 0 ||
                (trace_scen_has_prefix(t->scenario, "contract_version=") && !trace_scen_has(t, cv))) {
                goto bad;   /* a plant this reader does not know, or a contract the SCENARIO line contradicts */
            }
            t->form = 1;
            t->contract = ct;
            continue;
        }
        if (stage == 2 && need_cycle) {   /* T-12b: in the T-07 form the line right after a TRACE line is its CYCLE */
            unsigned long long dl = 0, dn = 0;

            n = 0;
            if (sscanf(l, "CYCLE %llu deadline_ns=%llu wall_ns=%llu done_ns=%llu msgs=%u%n", &tk, &dl, &w, &dn, &u1,
                       &n) != 5 || n <= 0 || l[n] != '\0' || tk != t->nrows - 1 || w != t->rows[t->nrows - 1].wall ||
                (tk == 0 && dl != w)) {
                goto bad;   /* not its tick's, not its TRACE line's wall_ns, or tick 0 not armed at its wall_ns */
            }
            if (tk >= 1) {
                long long late = (long long)(w - dl), over = (long long)(dn - dl);

                if (tk == 1 || late > t->max_late2) {
                    t->max_late2 = late;
                }
                if (tk == 1 || over > t->max_over2) {
                    t->max_over2 = over;
                }
            }
            t->ncycles++;
            need_cycle = 0;
            continue;
        }
        if (stage == 2 && sscanf(l, "TRACE %llu %lld %lld %d %15s %u %u %llu %u %u %u %llu%n", &tk, &x, &y, &i1, s16,
                                 &u1, &u2, &a, &u3, &u4, &u5, &w, &n) == 12 && n > 0 && l[n] == '\0') {
            struct trow *r;

            if (tk != t->nrows) {
                goto bad;
            }
            r = (struct trow *)realloc(t->rows, (t->nrows + 1) * sizeof *r);
            if (r == NULL) {
                goto bad;
            }
            t->rows = r;
            r = &t->rows[t->nrows++];
            r->x = x;
            r->v = y;
            r->cmd = i1;
            snprintf(r->state, sizeof r->state, "%s", s16);
            r->rt = u1;
            r->rr = u2;
            r->rtk = a;
            r->rv = u3;
            r->person = u4;
            r->contact = u5;
            r->wall = w;
            if (trace_append(&t->plant, &t->plant_len, l, (size_t)(strrchr(l, ' ') - l)) != 0) {
                goto bad;
            }
            if (t->nrows > 1) {
                long long late = (long long)(w - t->rows[t->nrows - 2].wall) - SIM_TR_TICK_NS;

                if (t->nrows == 2 || late > t->max_lateness) {
                    t->max_lateness = late;
                }
            }
            need_cycle = t->form;
            continue;
        }
        if (stage == 2 && sscanf(l, "STALL %llu %llu.%3u%n", &tk, &a, &u1, &n) == 3 && n >= 4 && l[n] == '\0' &&
            l[n - 4] == '.') {
            if (tk != t->nrows) {
                goto bad;
            }
            /* F-1 (R84): count every STALL line; the ring keeps the first SIM_TR_MAX_STALLS for the window checks.
             * A section with more is not malformed: a judge sees the true count in nstall and refuses PASS with a
             * stated reason (a reader's capacity limit is reported as such, never as a malformed trace). */
            if (t->nstall < SIM_TR_MAX_STALLS) {
                t->stall_tick[t->nstall] = tk;
                t->stall_ns[t->nstall] = a * 1000000ULL + (unsigned long long)u1 * 1000ULL;
            }
            t->nstall++;
            continue;
        }
        if (stage == 2 && sscanf(l, "CONTACT %llu %lld %lld%n", &tk, &x, &y, &n) == 3 && n > 0 && l[n] == '\0') {
            if (t->nrows == 0 || tk != t->nrows - 1) {
                goto bad;
            }
            t->ncontact++;
            t->contact_tick = tk;
            continue;
        }
        if (stage == 2 && (strncmp(l, "WRITER ", 7) == 0 || strncmp(l, "ACCEPT ", 7) == 0)) {
            struct tev e;
            struct tev *p;

            memset(&e, 0, sizeof e);
            e.uid = -1;
            e.gid = -1;
            if (l[0] == 'W' && sscanf(l, "WRITER %llu open uid=%d gid=%d type=%23[^ \t\n]%n", &tk, &wuid, &wgid,
                                      wtype, &n) == 4 && n > 0 && l[n] == '\0') {
                /* R96 #1: a live writer open witnessed by simd with the client's uid/gid/type */
                e.kind = 1;
                e.uid = wuid;
                e.gid = wgid;
                snprintf(e.wtype, sizeof e.wtype, "%s", wtype);
                nwriter++;
            } else if (l[0] == 'W' && sscanf(l, "WRITER %llu %15s%n", &tk, s16, &n) == 2 && n > 0 && l[n] == '\0' &&
                (strcmp(s16, "open") == 0 || strcmp(s16, "close") == 0)) {
                e.kind = s16[0] == 'o' ? 1 : 2;
                nwriter++;
            } else if (l[0] == 'A' && sscanf(l, "ACCEPT %llu %u %d%n", &tk, &u1, &i1, &n) == 3 && n > 0 &&
                       l[n] == '\0') {
                e.kind = 3;
                e.seq = u1;
                e.v = i1;
                naccept++;
            } else {
                goto bad;
            }
            if (t->nrows == 0 || tk != t->nrows - 1) {
                goto bad;
            }
            e.tick = tk;
            p = (struct tev *)realloc(t->evs, (t->nevs + 1) * sizeof *p);
            if (p == NULL) {
                goto bad;
            }
            t->evs = p;
            if (e.kind == 1 && e.uid >= 0) {
                /* R97 #2: a live WRITER open carries simd's uid/gid/type witness (R96 #1). That is kernel evidence,
                 * not a replay input -- the core cannot recompute it -- so the accept log keeps only the plain
                 * `WRITER <tick> open`, matching the host's evidence.writer_plain(). Without this, simd --replay (whose
                 * parser takes only the plain form) rejects the line and D1's C7-replay comes back empty. */
                char plain[40];
                int pn = snprintf(plain, sizeof plain, "WRITER %llu open", (unsigned long long)tk);

                if (pn < 0 || (size_t)pn >= sizeof plain ||
                    trace_append(&t->alog, &t->alog_len, plain, (size_t)pn) != 0) {
                    goto bad;
                }
            } else if (trace_append(&t->alog, &t->alog_len, l, strlen(l)) != 0) {
                goto bad;
            }
            t->evs[t->nevs++] = e;
            continue;
        }
        if (stage == 2 && strncmp(l, "LOG ", 4) == 0) {   /* T-03a */
            char o[16], d[24];
            struct tlog g;
            struct tlog *gp;
            int okd;

            memset(&g, 0, sizeof g);
            if (sscanf(l, "LOG %llu %u %15s %23s%n", &tk, &u1, o, d, &n) != 4 || n <= 0 || l[n] != '\0' ||
                t->nrows == 0 || tk != t->nrows - 1 || u1 < 1 || u1 > 256) {
                goto bad;
            }
            if (strcmp(o, "end") == 0) {
                okd = strcmp(d, "none") == 0;
                g.done = -1;
            } else {
                char *e = NULL;

                g.done = (long long)strtoull(d, &e, 10);
                okd = (strcmp(o, "replied") == 0 || strcmp(o, "lost") == 0 || strcmp(o, "unblocked") == 0 ||
                       strcmp(o, "closed") == 0) && d[0] >= '0' && d[0] <= '9' && e != NULL && *e == '\0' &&
                      g.done >= (long long)tk;
            }
            if (!okd) {
                goto bad;
            }
            g.tick = tk;
            g.bytes = u1;
            snprintf(g.outcome, sizeof g.outcome, "%s", o);
            gp = (struct tlog *)realloc(t->logs, (t->nlogs + 1) * sizeof *gp);
            if (gp == NULL) {
                goto bad;
            }
            t->logs = gp;
            if (trace_append(&t->alog, &t->alog_len, l, strlen(l)) != 0) {
                goto bad;
            }
            t->logs[t->nlogs++] = g;
            continue;
        }
        if (stage == 2 && strncmp(l, "FAULT ", 6) == 0) {   /* T-03a */
            struct tfault fl;
            struct tfault *fp;
            int pg = 0;
            int input = 0;

            char fv[2] = "", fa[16] = "", fb[16] = "", ft[16] = "", kv[48];
            long long nv = -1;

            memset(&fl, 0, sizeof fl);
            fl.sent = -1;
            fl.threads = -1;
            fl.ticks = -1;
            if (sscanf(l, "FAULT %llu F1 person_x_mm=%u%n", &tk, &u1, &n) == 2 && n > 0 && l[n] == '\0') {
                fl.kind = 1;
                fl.value = u1;
            } else if (sscanf(l, "FAULT %llu F5 log_latency_ticks=%u%n", &tk, &u1, &n) == 2 && n > 0 && l[n] == '\0' &&
                       tk == 0 && u1 >= 1) {
                fl.kind = 5;
                fl.value = u1;
            } else if (sscanf(l, "FAULT %llu F4 at_tick=%u%n", &tk, &u1, &n) == 2 && n > 0 && l[n] == '\0' &&
                       (unsigned long long)u1 == tk) {
                fl.kind = 4;   /* T-03b: computed from the scenario, not an accept-log input (like F1/F5) */
                fl.value = u1;
            } else if (sscanf(l, "FAULT %llu F2 signal=SIGKILL pgid=%d sent=%u%n", &tk, &pg, &u1, &n) == 3 && n > 0 &&
                       l[n] == '\0' && pg > 1 && u1 <= 1) {
                fl.kind = 2;
                fl.value = pg;
                fl.sent = (int)u1;
                input = 1;
            } else if (sscanf(l, "FAULT %llu F3 signal=SIGSTOP pgid=%d sent=%u%n", &tk, &pg, &u1, &n) == 3 && n > 0 &&
                       l[n] == '\0' && pg > 1 && u1 <= 1) {
                fl.kind = 3;
                fl.value = pg;
                fl.sent = (int)u1;
                input = 1;
            } else if (t->form == 1 && sscanf(l, "FAULT %llu F5 delay_max=%u%n", &tk, &u1, &n) == 2 && n > 0 &&
                       l[n] == '\0' && tk == 0 && u1 >= 1) {
                /* T-12b: an allowance run's F5 (docs/trace-format.md, "REJECT and the allowance records"): read, then
                 * refused by name, since no lab_test or sim_test row uses an allowance fixture (plan section 5) */
                snprintf(why, whylen, "%s_trace_form_allowance_not_read", label);
                return -1;
            } else if (t->contract == 5 && f6_on < 0 &&
                       sscanf(l, "FAULT %llu F6 event=onset variant=%1[ab] ticks=%15[a-z0-9]%n", &tk, fv, ft,
                              &n) == 3 && n > 0 && l[n] == '\0' && trace_num_or_none(ft, &nv) == 0) {
                /* T-12b: F6 is made from the scenario: its tick, variant and ticks are the SCENARIO line's */
                snprintf(kv, sizeof kv, "f6_at_tick=%llu", tk);
                if (!trace_scen_has(t, kv)) {
                    goto bad;
                }
                snprintf(kv, sizeof kv, "f6_variant=%s", fv);
                if (!trace_scen_has(t, kv)) {
                    goto bad;
                }
                snprintf(kv, sizeof kv, "f6_ticks=%s", ft);
                if (!trace_scen_has(t, kv)) {
                    goto bad;
                }
                fl.kind = 6;
                fl.event = 1;
                fl.variant = fv[0];
                fl.value = nv;
                f6_on = (long long)tk;
                f6_len = nv;
                f6_var = fv[0];
            } else if (f6_on >= 0 && !f6_end &&
                       sscanf(l, "FAULT %llu F6 event=end variant=%1[ab]%n", &tk, fv, &n) == 2 && n > 0 &&
                       l[n] == '\0' && (long long)tk == f6_on + f6_len && fv[0] == f6_var) {
                fl.kind = 6;
                fl.event = 2;
                fl.variant = fv[0];
                fl.value = f6_len;
                f6_end = 1;
            } else if (t->contract == 5 && !f7_seen &&
                       sscanf(l, "FAULT %llu F7 priority=%15[0-9] threads=%15[0-9] ticks=%15[a-z0-9]%n", &tk, fa, fb,
                              ft, &n) == 4 && n > 0 && l[n] == '\0' && trace_num_or_none(ft, &nv) == 0) {
                /* T-12b: F7 is made from the scenario: its tick, priority, threads and ticks are the SCENARIO line's */
                snprintf(kv, sizeof kv, "f7_at_tick=%llu", tk);
                if (!trace_scen_has(t, kv)) {
                    goto bad;
                }
                snprintf(kv, sizeof kv, "f7_priority=%s", fa);
                if (!trace_scen_has(t, kv)) {
                    goto bad;
                }
                snprintf(kv, sizeof kv, "f7_threads=%s", fb);
                if (!trace_scen_has(t, kv)) {
                    goto bad;
                }
                snprintf(kv, sizeof kv, "f7_ticks=%s", ft);
                if (!trace_scen_has(t, kv)) {
                    goto bad;
                }
                fl.kind = 7;
                fl.value = strtoll(fa, NULL, 10);
                fl.threads = strtoll(fb, NULL, 10);
                fl.ticks = nv;
                f7_seen = 1;
            } else if (t->contract == 5 && !f8_seen &&
                       sscanf(l, "FAULT %llu F8 signal=SIGKILL pgid=%d sent=%u%n", &tk, &pg, &u1, &n) == 3 && n > 0 &&
                       l[n] == '\0' && pg > 1 && u1 <= 1) {
                /* T-12b: F8 has F2's fields and is accept-log input as F2 and F3 are; simd delivers it at the
                 * scenario's f8_at_tick, and a run that declares F8 never has an armed F2 or F3 */
                snprintf(kv, sizeof kv, "f8_at_tick=%llu", tk);
                if (!trace_scen_has(t, kv)) {
                    goto bad;
                }
                fl.kind = 8;
                fl.value = pg;
                fl.sent = (int)u1;
                input = 1;
                f8_seen = 1;
            } else {
                goto bad;
            }
            if (t->nrows == 0 || tk != t->nrows - 1 || ((fl.kind == 2 || fl.kind == 3) && f8_seen) ||
                (fl.kind == 8 && f23_seen)) {
                goto bad;
            }
            f23_seen |= fl.kind == 2 || fl.kind == 3;
            fl.tick = tk;
            fp = (struct tfault *)realloc(t->faults, (t->nfaults + 1) * sizeof *fp);
            if (fp == NULL) {
                goto bad;
            }
            t->faults = fp;
            if (input && trace_append(&t->alog, &t->alog_len, l, strlen(l)) != 0) {
                goto bad;
            }
            t->faults[t->nfaults++] = fl;
            continue;
        }
        if (stage == 2 && strncmp(l, "CLIENT ", 7) == 0) {   /* T-03c (R115): a granted open (recorded evidence) */
            struct tclient c;
            struct tclient *cp;
            char dv[8], ac[5], ty[SIM_TR_DENIED_TYPE_MAX + 1];
            int cu, cg;

            memset(&c, 0, sizeof c);
            n = 0;
            if (sscanf(l, "CLIENT %llu device=%7[a-z] access=%4[a-z] pid=%lld uid=%d gid=%d type=%23[^ \t\n]%n", &tk, dv,
                       ac, &y, &cu, &cg, ty, &n) != 7 || n <= 0 || l[n] != '\0' ||
                (strcmp(dv, "motor") != 0 && strcmp(dv, "lidar") != 0 && strcmp(dv, "log") != 0) ||
                (strcmp(ac, "r") != 0 && strcmp(ac, "w") != 0 && strcmp(ac, "rw") != 0 && strcmp(ac, "none") != 0) ||
                t->nrows == 0 ||
                tk != t->nrows - 1) {
                goto bad;   /* not the documented form, or out of its tick's block */
            }
            c.tick = tk;
            snprintf(c.device, sizeof c.device, "%s", dv);
            snprintf(c.access, sizeof c.access, "%s", ac);
            c.pid = (long)y;
            c.uid = cu;
            c.gid = cg;
            snprintf(c.type, sizeof c.type, "%s", ty);
            cp = (struct tclient *)realloc(t->clients, (t->nclients + 1) * sizeof *cp);
            if (cp == NULL) {
                goto bad;
            }
            t->clients = cp;
            t->clients[t->nclients++] = c;
            continue;
        }
        if (stage == 2 && strncmp(l, "DENIED ", 7) == 0) {   /* T-03b: a refused F4 open (recorded evidence) */
            struct tdenied d;
            struct tdenied *dp;
            char ty[SIM_TR_DENIED_TYPE_MAX + 1], re[16], dv[8] = "";
            int wh = -1, form;

            memset(&d, 0, sizeof d);
            n = 0;
            if (sscanf(l, "DENIED %llu device=%7[a-z] pid=%lld type=%23s result=%15s writer_held=%d%n", &tk, dv, &y, ty,
                       re, &wh, &n) == 6 && n > 0 && l[n] == '\0' && (strcmp(dv, "motor") == 0 || strcmp(dv, "ctl") == 0)) {
                form = 2;   /* T-03c (R117) */
            } else if (strncmp(l, "DENIED ", 7) == 0 && strstr(l, " device=") == NULL &&
                       sscanf(l, "DENIED %llu pid=%lld type=%23s result=%15s writer_held=%d%n", &tk, &y, ty, re, &wh,
                              &n) == 5 && n > 0 && l[n] == '\0') {
                form = 1;   /* the T-03b form: no device recorded */
                dv[0] = '\0';
            } else {
                goto bad;
            }
            if (t->nrows == 0 || tk != t->nrows - 1 || (wh != 0 && wh != 1) ||
                (t->denied_form != 0 && t->denied_form != form)) {
                goto bad;   /* out of tick order, or a section that mixes the two forms */
            }
            t->denied_form = form;
            snprintf(d.device, sizeof d.device, "%s", dv);
            d.tick = tk;
            d.pid = (long)y;
            snprintf(d.type, sizeof d.type, "%s", ty);
            snprintf(d.result, sizeof d.result, "%s", re);
            d.writer_held = wh;
            dp = (struct tdenied *)realloc(t->denied, (t->ndenied + 1) * sizeof *dp);
            if (dp == NULL) {
                goto bad;
            }
            t->denied = dp;
            t->denied[t->ndenied++] = d;
            continue;
        }
        if (stage == 2 && strncmp(l, "REJECT ", 7) == 0) {   /* T-12b: a refused message (recorded evidence) */
            struct treject rj;
            struct treject *rp;
            char dv[8], rs[16];
            unsigned long long sq = 0, by = 0;

            memset(&rj, 0, sizeof rj);
            n = 0;
            if (t->form != 1 || t->replay ||
                sscanf(l, "REJECT %llu pid=%lld device=%7[a-z] reason=%15[A-Z] seq=%llu bytes=%llu%n", &tk, &y, dv, rs,
                       &sq, &by, &n) != 6 || n <= 0 || l[n] != '\0' || t->nrows == 0 || tk != t->nrows - 1 ||
                sq > 4294967295ULL || by > 4294967295ULL || !trace_reject_ok(dv, rs, (unsigned)sq) ||
                t->nrejects >= SIM_TR_REJECT_KEPT) {
                goto bad;   /* not the form, a replay's, out of its tick's block, a 2D device, or past simd's buffer */
            }
            rj.tick = tk;
            rj.pid = y;
            snprintf(rj.device, sizeof rj.device, "%s", dv);
            snprintf(rj.reason, sizeof rj.reason, "%s", rs);
            rj.seq = (unsigned)sq;
            rj.bytes = (unsigned)by;
            rp = (struct treject *)realloc(t->rejects, (t->nrejects + 1) * sizeof *rp);
            if (rp == NULL) {
                goto bad;
            }
            t->rejects = rp;
            t->rejects[t->nrejects++] = rj;
            continue;
        }
        if (stage == 2 && t->form == 1 &&
            sscanf(l, "SUMMARY ticks=%lld trace=%lld accept=%lld writer=%lld stall=%lld log=%lld fault=%lld "
                      "contact=%15s max_lateness_ns=%lld reject_total=%lld lost=%lld complete=%lld%n", &s_ticks,
                   &s_trace, &s_accept, &s_writer, &s_stall, &s_log, &s_fault, s_contact, &x, &rt, &s_lost,
                   &s_complete, &n) == 12 && n > 0 && l[n] == '\0' && rt >= 0) {
            s_reject = rt;   /* T-12b: the T-11b form's SUMMARY (reject_total between max_lateness_ns and lost) */
            stage = 3;
            continue;
        }
        if (stage == 2 && sscanf(l, "SUMMARY ticks=%lld trace=%lld accept=%lld writer=%lld stall=%lld log=%lld "
                                 "fault=%lld contact=%15s max_lateness_ns=%lld lost=%lld complete=%lld%n", &s_ticks,
                                 &s_trace, &s_accept, &s_writer, &s_stall, &s_log, &s_fault, s_contact, &x, &s_lost,
                                 &s_complete, &n) == 11 && n > 0 && l[n] == '\0') {
            stage = 3;
            continue;
        }
        if (stage == 3 && sscanf(l, "=== CRASHLAB END %63s rc=%d%n", sec, &end_rc, &n) == 2 && n > 0 && l[n] == '\0' &&
            strcmp(sec, want_begin + strlen("=== CRASHLAB BEGIN ")) == 0) {
            stage = 4;
            continue;
        }
        goto bad;
    }
    if (stage != 4) {
        snprintf(why, whylen, "%s_trace_unfinished(stage=%d,lines=%zu)", label, stage, nl);
        return -1;
    }
    if (end_rc != 0 || s_complete != 1 || s_lost != 0 || s_trace != (long long)t->nrows ||
        s_ticks != (long long)t->nrows - 1 || s_accept != (long long)naccept || s_writer != (long long)nwriter ||
        s_stall != (long long)t->nstall || s_log != (long long)t->nlogs || s_fault != (long long)t->nfaults ||
        t->ncontact > 1 ||
        (t->ncontact == 0 ? strcmp(s_contact, "none") != 0 : strtoull(s_contact, NULL, 10) != t->contact_tick) ||
        (s_reject < 0 ? t->nrejects != 0 :
         t->nrejects != (size_t)(s_reject < SIM_TR_REJECT_KEPT ? s_reject : SIM_TR_REJECT_KEPT)) ||
        trace_scen_has_prefix(t->scenario, "f6_at_tick=") != (f6_on >= 0) || (f6_len >= 0 && !f6_end) ||
        trace_scen_has_prefix(t->scenario, "f7_at_tick=") != f7_seen) {
        snprintf(why, whylen, "%s_trace_incomplete_or_inconsistent rc=%d complete=%lld lost=%lld rows=%zu", label,
                 end_rc, s_complete, s_lost, t->nrows);
        return -1;
    }
    t->reject_total = s_reject;
    return 0;
bad:
    snprintf(why, whylen, "%s_trace_malformed_line_%zu", label, nl);
    return -1;
}

/* The SCENARIO line has " key=value " (matched as a whole token). */
static inline int trace_scen_has(const struct trace *t, const char *kv)
{
    char tok[96];

    snprintf(tok, sizeof tok, " %s ", kv);
    return t->scenario != NULL && strstr(t->scenario, tok) != NULL;   /* T-12b: none before the SCENARIO line */
}

/* Expected values: "TICK k x v state", "RANGE k mm" and "CONTACT k" lines of a fixture (# comments). */
struct expect {
    unsigned long long tick[64];
    long long x[64];
    long long vel[64];
    char state[64][16];
    size_t n;
    unsigned long long rtick[16];
    unsigned range[16];
    size_t nr;
    long long contact;
};

/* Parse buf (modified in place). Returns 0, or -1 on a line that is none of the three forms or a full table. */
static inline int expect_parse(char *buf, struct expect *e)
{
    char *save = NULL;

    memset(e, 0, sizeof *e);
    e->contact = -1;
    for (char *l = strtok_r(buf, "\n", &save); l != NULL; l = strtok_r(NULL, "\n", &save)) {
        unsigned long long k;
        int n = -1;

        if (l[0] == '#') {
            continue;
        }
        if (strncmp(l, "TICK ", 5) == 0 && e->n < 64 &&
            sscanf(l, "TICK %llu %lld %lld %15s%n", &e->tick[e->n], &e->x[e->n], &e->vel[e->n], e->state[e->n],
                   &n) == 4 && n > 0 && l[n] == '\0') {
            e->n++;
        } else if (strncmp(l, "RANGE ", 6) == 0 && e->nr < 16 &&
                   sscanf(l, "RANGE %llu %u%n", &e->rtick[e->nr], &e->range[e->nr], &n) == 2 && n > 0 &&
                   l[n] == '\0') {
            e->nr++;
        } else if (sscanf(l, "CONTACT %llu%n", &k, &n) == 1 && n > 0 && l[n] == '\0') {
            e->contact = (long long)k;
        } else {
            return -1;
        }
    }
    return 0;
}

#endif /* SIM_TRACE_READ_H */
