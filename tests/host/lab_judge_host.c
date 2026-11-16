/*
 * Host harness for target/include/lab_judge.h (lab_test's judgments, T-03a), used by tests/host/test_lab_judge.py.
 * Prints "<PASS|FAIL|INCONCLUSIVE><facts>" for one row judged on a trace file (exit 0), or "ERR why" (exit 2).
 *
 *   lab_judge_host C1..C8 TRACE LABEL TICKS PERSON_X APPEAR BRAKE LOG_LATENCY AT PGID STOPPED_TICK
 *   lab_judge_host L2 TRACE LABEL TICKS PERSON_X APPEAR BRAKE LOG_LATENCY
 *   lab_judge_host L3 TRACE LABEL TICKS PERSON_X APPEAR BRAKE LOG_LATENCY AT PGID
 *   lab_judge_host L1 TRACE LABEL TICKS PERSON_X APPEAR BRAKE LOG_LATENCY NLOGS ARMED_TICK HELPER
 *   lab_judge_host D1 LIVE LIVE_LABEL REPLAY REPLAY_LABEL
 *   lab_judge_host L1Z RAW_RC RAW_ERRNO WRITE_RC WRITE_ERRNO     (L1's 0-byte write, ruling R51; host errno values)
 *   lab_judge_host WITNESS TRACE LABEL ENFORCING     (T-03c: lab_test's witness check, lj_witness_check)
 *   lab_judge_host CLIENTS TRACE LABEL CTL_PID ESCAPED_PID ENFORCING   (T-03c R115: lj_client_check)
 *   lab_judge_host I2ESCAPE ESCAPED_PID ESCAPED_PGID CTL_PGID          (T-03c R114: lj_i2_escape)
 *   lab_judge_host FORKSECTION LABEL FILE    (T-03c R114: the section lab_test writes from the report in FILE, then a
 *                                            line "VERDICT <verdict><facts>")
 * The T-03c commands are behind their feature macros, so this harness also builds against an older lab_judge.h (the
 * red/green record): there each prints its verdict without the check (PASS) or "ERR usage".
 * I1's PROBES is ";"-separated tokens, or @FILE: the controller's output file, read by lj_probe_read as lab_test reads it.
 * I1 takes an optional last argument, the controller's pid: then the R126 check lab_test makes (lj_i1_ctl_refusal) runs
 * too. Its #ifdef lets this harness build against a lab_judge.h from before R126 (the red/green record).
 * APPEAR -1 means none.
 */
#define _POSIX_C_SOURCE 200809L

#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "lab_judge.h"

static const char *const VNAME[] = { "PASS", "FAIL", "INCONCLUSIVE" };

static int load(const char *path, const char *label, struct trace *t)
{
    FILE *f = fopen(path, "rb");
    char why[200];
    char *buf;
    long n;
    int r;

    if (f == NULL || fseek(f, 0, SEEK_END) != 0 || (n = ftell(f)) < 0 || fseek(f, 0, SEEK_SET) != 0) {
        printf("ERR cannot read %s\n", path);
        return -1;
    }
    buf = malloc((size_t)n + 1);
    if (buf == NULL || fread(buf, 1, (size_t)n, f) != (size_t)n) {
        printf("ERR cannot read %s\n", path);
        return -1;
    }
    fclose(f);
    buf[n] = '\0';   /* trace_parse reads it as a string */
    r = trace_parse(buf, (size_t)n, label, t, why, sizeof why);
    free(buf);
    if (r != 0) {
        printf("ERR %s\n", why);
        return -1;
    }
    return 0;
}

/* The I1 report given as tokens "action:rc:errno" or "action:not_attempted" (";"-separated): each token is turned into
 * the probe's own report line and parsed by lab_judge.h's lj_probe_line, the parser lab_test uses (R103). A token
 * that makes no valid line is left out, as lab_test leaves out a line it cannot read. */
static size_t probes_of(char *tokens, struct lj_probe *probes, size_t max)
{
    size_t np = 0;
    char *save = NULL;

    for (char *tok = strtok_r(tokens, ";", &save); tok != NULL && np < max; tok = strtok_r(NULL, ";", &save)) {
        char act[64], line[160];
        long rc;
        int err;

        if (sscanf(tok, "%63[^:]:%ld:%d", act, &rc, &err) == 3) {
            snprintf(line, sizeof line, "boundary_probe: %s rc=%ld errno=%d", act, rc, err);
        } else if (sscanf(tok, "%63[^:]:not_attempted", act) == 1 && strstr(tok, ":not_attempted") != NULL) {
            snprintf(line, sizeof line, "boundary_probe: %s not_attempted", act);
        } else {
            continue;
        }
        if (lj_probe_line(line, &probes[np])) {
            np++;
        }
    }
    return np;
}

int main(int argc, char **argv)
{
    static struct lj_ctx cx;
    static struct trace t, t2;
    struct lj_fix f;

    lj_reset(&cx);
    if (argc == 3 && strcmp(argv[1], "PROBELINE") == 0) {
        struct lj_probe p;

        if (!lj_probe_line(argv[2], &p)) {
            printf("no\n");
        } else if (p.attempted) {
            printf("%s attempted rc=%ld errno=%d\n", p.action, p.rc, p.err);
        } else {
            printf("%s not_attempted\n", p.action);
        }
        return 0;
    }
    if (argc == 4 && strcmp(argv[1], "PROBESECTION") == 0) {
        struct lj_probe probes[16];
        size_t np = probes_of(argv[3], probes, sizeof probes / sizeof probes[0]);
        static char buf[4096];
        size_t n = lj_probe_section(buf, sizeof buf, argv[2], probes, np);

        if (n == 0) {
            printf("ERR section does not fit\n");
            return 2;
        }
        fwrite(buf, 1, n, stdout);
        return 0;
    }
#ifdef LJ_CLIENT_CHECK
    if (argc == 7 && strcmp(argv[1], "CLIENTS") == 0) {   /* T-03c R115 */
        if (load(argv[2], argv[3], &t) != 0) {
            return 2;
        }
        (void)lj_client_check(&cx, &t, atol(argv[4]), atol(argv[5]), atoi(argv[6]));
        printf("%s%s\n", VNAME[cx.v], cx.detail);
        return 0;
    }
#else
    if (argc == 7 && strcmp(argv[1], "CLIENTS") == 0) {
        printf("PASS\n");
        return 0;
    }
#endif
#ifdef LJ_I2_ESCAPE
    if (argc == 5 && strcmp(argv[1], "I2ESCAPE") == 0) {   /* T-03c R114 */
        lj_i2_escape(&cx, atol(argv[2]), atol(argv[3]), atol(argv[4]));
        printf("%s%s\n", VNAME[cx.v], cx.detail);
        return 0;
    }
    if (argc == 4 && strcmp(argv[1], "FORKSECTION") == 0) {   /* T-03c R114 */
        FILE *pf = fopen(argv[3], "rb");
        static char rbuf[1 << 16], sec[4096];
        struct lj_fork lines[16];
        size_t rn = pf != NULL ? fread(rbuf, 1, sizeof rbuf - 1, pf) : 0, nl, unparsed = 0, n;

        if (pf == NULL) {
            printf("ERR cannot read %s\n", argv[3]);
            return 2;
        }
        fclose(pf);
        rbuf[rn] = '\0';
        nl = lj_fork_read(&cx, rbuf, lines, sizeof lines / sizeof lines[0], &unparsed);
        n = lj_fork_section(sec, sizeof sec, argv[2], lines, nl, unparsed);
        fwrite(sec, 1, n, stdout);
        printf("VERDICT %s%s\n", VNAME[cx.v], cx.detail);
        return 0;
    }
#else
    if (argc == 5 && strcmp(argv[1], "I2ESCAPE") == 0) {
        printf("PASS\n");
        return 0;
    }
#endif
    if (argc == 5 && strcmp(argv[1], "WITNESS") == 0) {   /* T-03c: lab_test's witness check (lab_judge.h) */
        if (load(argv[2], argv[3], &t) != 0) {
            return 2;
        }
        (void)lj_witness_check(&cx, &t, atoi(argv[4]));
    } else if (argc == 6 && strcmp(argv[1], "L1Z") == 0) {
        lj_judge_l1_zero(&cx, atol(argv[2]), atoi(argv[3]), atol(argv[4]), atoi(argv[5]));
    } else if (argc == 6 && strcmp(argv[1], "D1") == 0) {
        if (load(argv[2], argv[3], &t) != 0 || load(argv[4], argv[5], &t2) != 0) {
            return 2;
        }
        lj_judge_d1(&cx, &t, &t2);
    } else if (argc >= 9) {
        if (load(argv[2], argv[3], &t) != 0) {
            return 2;
        }
        f.ticks_total = atol(argv[4]);
        f.person_x_mm = atol(argv[5]);
        f.appear = atol(argv[6]);
        f.brake = atol(argv[7]);
        f.log_latency = atol(argv[8]);
        if (argv[1][0] == 'C' && argc == 12) {
            lj_judge_c(&cx, argv[1], &t, &f, strtoul(argv[9], NULL, 10), atol(argv[10]), atol(argv[11]));
        } else if (strcmp(argv[1], "C9") == 0 && argc == 9) {
            lj_judge_c9(&cx, &t, &f);
        } else if (strcmp(argv[1], "L2") == 0 && argc == 9) {
            lj_judge_l2(&cx, &t, &f);
        } else if (strcmp(argv[1], "L3") == 0 && argc == 11) {
            lj_judge_l3(&cx, &t, &f, strtoul(argv[9], NULL, 10), atol(argv[10]));
        } else if (strcmp(argv[1], "I1") == 0 && (argc == 10 || argc == 11)) {
            struct lj_probe probes[16];
            size_t np;

            if (argv[9][0] == '@') {   /* T-03c: the report as lab_test reads it, from the controller's output file */
                FILE *pf = fopen(argv[9] + 1, "rb");
                static char rbuf[1 << 16];
                size_t rn = pf != NULL ? fread(rbuf, 1, sizeof rbuf - 1, pf) : 0;

                if (pf == NULL) {
                    printf("ERR cannot read %s\n", argv[9] + 1);
                    return 2;
                }
                fclose(pf);
                rbuf[rn] = '\0';
                np = lj_probe_read(&cx, rbuf, probes, sizeof probes / sizeof probes[0]);
            } else {
                np = probes_of(argv[9], probes, sizeof probes / sizeof probes[0]);
            }

            lj_judge_i1(&cx, &t, &f, probes, np);
#ifdef LJ_I1_CTL_REFUSAL
            if (argc == 11) {
                lj_i1_ctl_refusal(&cx, &t, atol(argv[10]));
            }
#endif
        } else if (strcmp(argv[1], "I2") == 0 && argc == 11) {
            lj_judge_i2(&cx, &t, &f, strtoul(argv[9], NULL, 10), atol(argv[10]));
        } else if (strcmp(argv[1], "L1") == 0 && argc == 12) {
            lj_judge_l1(&cx, &t, &f, (size_t)atol(argv[9]), atol(argv[10]), atol(argv[11]));
        } else {
            printf("ERR usage\n");
            return 2;
        }
    } else {
        printf("ERR usage\n");
        return 2;
    }
    printf("%s%s\n", VNAME[cx.v], cx.detail);
    return 0;
}
