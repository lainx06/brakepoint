/*
 * sim_test's reader of simd's plant trace (docs/trace-format.md) and of the fixtures' expected values (T-02).
 * Portable C (stdio, stdlib, string only), written from the documents: it does not include sim_core.h or
 * sim_scenario.h, so sim_test checks simd's output against the format, not against simd's own printer. The host
 * compiles it too (tests/host/trace_read_host.c) and checks it on traces printed by the core (test_fixtures.py).
 * T-03a: lab_test uses it too; it reads the T-03a form (LOG and FAULT lines, SUMMARY with log= and fault=), the only
 * form the T-03a simd prints.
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

/* A FAULT line (T-03a; T-03b adds F4). */
struct tfault {
    uint64_t tick;
    int kind;                   /* 1, 2, 3, 4 or 5 (F1, F2, F3, F4, F5) */
    long long value;            /* F1: person_x_mm; F4: at_tick; F5: log_latency_ticks; F2/F3: pgid */
    int sent;                   /* F2/F3: 0 or 1; else -1 */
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
    char scenario[800];         /* the SCENARIO line, with a trailing space */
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
};

static inline void trace_free(struct trace *t)
{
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

    memset(t, 0, sizeof *t);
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

        nl++;
        if (stage == 0) {
            if (strcmp(l, want_begin) != 0) {
                goto bad;
            }
            stage = 1;
            continue;
        }
        if (stage == 1) {
            if (strncmp(l, "SCENARIO ", 9) != 0 || strlen(l) >= sizeof t->scenario - 1) {
                goto bad;
            }
            snprintf(t->scenario, sizeof t->scenario, "%s ", l);
            stage = 2;
            continue;
        }
        if (stage == 2 && strncmp(l, "REPLAY ", 7) == 0 && t->nrows == 0) {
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

            memset(&fl, 0, sizeof fl);
            fl.sent = -1;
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
            } else {
                goto bad;
            }
            if (t->nrows == 0 || tk != t->nrows - 1) {
                goto bad;
            }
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
        (t->ncontact == 0 ? strcmp(s_contact, "none") != 0 : strtoull(s_contact, NULL, 10) != t->contact_tick)) {
        snprintf(why, whylen, "%s_trace_incomplete_or_inconsistent rc=%d complete=%lld lost=%lld rows=%zu", label,
                 end_rc, s_complete, s_lost, t->nrows);
        return -1;
    }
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
    return strstr(t->scenario, tok) != NULL;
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
