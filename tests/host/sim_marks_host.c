/*
 * sim_marks_host: T-04d R166 host test program (built and run by tests/host/test_t04d_r166_marks.py). It runs the
 * plant core (sim_core.h) over a scenario and an accept log with a perfect 10 ms clock, as a replay, and prints the
 * plant trace on stdout. With MODE "marks" it also calls sim_marks.h after tick 0's start and after every tick, as
 * simd.c does, and writes each mark it is handed to MARKS_FILE as one line "MARK <event> <data0> <data1>"; with MODE
 * "plain" it makes no mark call. The test compares the two traces byte for byte and reads the marks.
 *
 *   sim_marks_host SCENARIO ACCEPT_LOG marks|plain MARKS_FILE
 */
#define _POSIX_C_SOURCE 200809L

#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "sim_core.h"
#include "sim_marks.h"
#include "sim_sha256.h"

static FILE *marks_out;

static void record(uint32_t event, uint32_t data0, uint32_t data1)
{
    fprintf(marks_out, "MARK %u %u %u\n", event, data0, data1);
}

static char *read_all(const char *path, size_t *len)
{
    FILE *f = fopen(path, "rb");
    char *buf;
    long n;

    if (f == NULL || fseek(f, 0, SEEK_END) != 0 || (n = ftell(f)) < 0 || fseek(f, 0, SEEK_SET) != 0) {
        fprintf(stderr, "sim_marks_host: cannot read %s\n", path);
        exit(2);
    }
    buf = malloc((size_t)n + 1);
    if (buf == NULL || fread(buf, 1, (size_t)n, f) != (size_t)n) {
        fprintf(stderr, "sim_marks_host: cannot read %s\n", path);
        exit(2);
    }
    fclose(f);
    buf[n] = '\0';
    *len = (size_t)n;
    return buf;
}

int main(int argc, char **argv)
{
    struct sim_scenario sc;
    struct sim s;
    char sha[65];
    char rsha[65];
    char err[300];
    size_t len;
    uint32_t n = 0;
    uint32_t cursor = 0;
    int marks;
    char *buf;

    if (argc != 5 || (strcmp(argv[3], "marks") != 0 && strcmp(argv[3], "plain") != 0)) {
        fprintf(stderr, "usage: sim_marks_host SCENARIO ACCEPT_LOG marks|plain MARKS_FILE\n");
        return 2;
    }
    marks = strcmp(argv[3], "marks") == 0;
    marks_out = fopen(argv[4], "w");
    if (marks_out == NULL) {
        fprintf(stderr, "sim_marks_host: cannot write %s\n", argv[4]);
        return 2;
    }
    buf = read_all(argv[1], &len);
    sim_sha256_hex(buf, len, sha);
    if (sim_scenario_parse(buf, len, &sc, err, sizeof err) != 0) {
        fprintf(stderr, "sim_marks_host: scenario: %s\n", err);
        return 2;
    }
    free(buf);
    struct sim_trev *rp = calloc(SIM_REPLAY_MAX_ENTRIES, sizeof *rp);
    struct sim_tick_rec *rec = calloc((size_t)sc.ticks_total + 1, sizeof *rec);
    struct sim_trev *trev = calloc(SIM_TREV_CAP, sizeof *trev);
    struct sim_stall *stalls = calloc(SIM_STALL_CAP, sizeof *stalls);

    if (rp == NULL || rec == NULL || trev == NULL || stalls == NULL) {
        return 2;
    }
    buf = read_all(argv[2], &len);
    sim_sha256_hex(buf, len, rsha);
    if (sim_replay_parse(buf, len, sc.ticks_total, rp, SIM_REPLAY_MAX_ENTRIES, &n, err, sizeof err) != 0) {
        fprintf(stderr, "sim_marks_host: accept log: %s\n", err);
        return 2;
    }
    free(buf);
    sim_init(&s, &sc, SIM_MODE_REPLAY, rec, trev, SIM_TREV_CAP, stalls, SIM_STALL_CAP, rp, n);
    sim_start(&s, 1000000000ULL);
    if (marks) {
        sim_marks_cycle(&s, record);
        (void)sim_marks_faults(&s, &cursor, record);
    }
    for (uint64_t k = 1; k <= sc.ticks_total; k++) {
        int over = sim_tick(&s, 1000000000ULL + k * SIM_TICK_NS);

        if (marks) {
            sim_marks_cycle(&s, record);
            (void)sim_marks_faults(&s, &cursor, record);
        }
        if (over) {
            break;
        }
    }
    fclose(marks_out);
    sim_print_head(stdout, "M", sha, "scenario", &sc, SIM_MODE_REPLAY, rsha, "acceptlog", n);
    sim_print_trace(&s, stdout, "M", sim_exit_code(&s));
    return sim_exit_code(&s);
}
