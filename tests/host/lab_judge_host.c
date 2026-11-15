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

int main(int argc, char **argv)
{
    static struct lj_ctx cx;
    static struct trace t, t2;
    struct lj_fix f;

    lj_reset(&cx);
    if (argc == 6 && strcmp(argv[1], "L1Z") == 0) {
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
        } else if (strcmp(argv[1], "I1") == 0 && argc == 10) {
            struct lj_probe probes[8];
            size_t np = 0;
            char *save = NULL;

            for (char *tok = strtok_r(argv[9], ";", &save); tok != NULL && np < 8;
                 tok = strtok_r(NULL, ";", &save)) {
                char act[24];
                long rc;
                int err;

                if (sscanf(tok, "%23[^:]:%ld:%d", act, &rc, &err) == 3) {
                    snprintf(probes[np].action, sizeof probes[np].action, "%s", act);
                    probes[np].rc = rc;
                    probes[np].err = err;
                    np++;
                }
            }
            lj_judge_i1(&cx, &t, &f, probes, np);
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
