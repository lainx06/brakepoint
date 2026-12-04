/*
 * T-17 (R361 item 3, docs/evidence/T-17/plan.md section 5.1): the replay driver for a 2D section. It replays one
 * section through the core in replay mode, from its scenario file and its accept log, and prints the section as simd
 * prints it: the T-07 form (LAUNCH and CYCLE lines), and for a 2D scenario file the 2D forms (docs/trace-format.md,
 * "The 2D form"), with the full scan's records simd gives every 2D run. tests/host/sim_replay.c, the 1D driver of
 * host/a6_check.py's rule 9, is not edited: it stays in the committed forms and refuses a 2D accept log (rc 2).
 *
 *   sim_replay2d SCENARIO LOG [WALLS|-] [LABEL]
 *     SCENARIO  a scenario file (1D or 2D); LOG an accept log, read in the scenario's form (a 2D file's ACCEPT lines
 *               have five fields, a 1D file's four);
 *     WALLS     one wall_ns per line for ticks 0 .. ticks_total, or "-" (or left out) for a perfect clock: tick k at
 *               1 s + k x 10 ms; each CYCLE record's deadline and done time are the tick's wall time, msgs 0;
 *     LABEL     the section label (default R, as sim_replay).
 * Exit: simd's rc for the run (0, 3 or 4), or 2 on bad input. It never runs QNX code.
 */
#define _POSIX_C_SOURCE 200809L

#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "sim_core.h"
#include "sim_sha256.h"

#define WALL0 1000000000ULL

static char *slurp(const char *path, size_t *len)
{
    FILE *f = fopen(path, "rb");
    char *buf;
    long n;

    if (f == NULL || fseek(f, 0, SEEK_END) != 0 || (n = ftell(f)) < 0 || fseek(f, 0, SEEK_SET) != 0) {
        fprintf(stderr, "sim_replay2d: cannot read %s\n", path);
        exit(2);
    }
    buf = malloc((size_t)n + 1);
    if (buf == NULL || fread(buf, 1, (size_t)n, f) != (size_t)n) {
        fprintf(stderr, "sim_replay2d: cannot read %s\n", path);
        exit(2);
    }
    fclose(f);
    buf[n] = '\0';
    *len = (size_t)n;
    return buf;
}

static const char *base(const char *p)
{
    const char *s = strrchr(p, '/');

    return s ? s + 1 : p;
}

static int read_walls(const char *path, uint64_t *wall, uint32_t ticks_total)
{
    FILE *f = fopen(path, "r");
    unsigned long long w;
    uint64_t k = 0;

    if (f == NULL) {
        fprintf(stderr, "sim_replay2d: cannot read %s\n", path);
        return 2;
    }
    while (fscanf(f, "%llu", &w) == 1) {
        if (k > ticks_total) {
            fprintf(stderr, "sim_replay2d: more than ticks_total + 1 walls\n");
            fclose(f);
            return 2;
        }
        wall[k++] = (uint64_t)w;
    }
    fclose(f);
    if (k != (uint64_t)ticks_total + 1) {
        fprintf(stderr, "sim_replay2d: %llu walls for %llu ticks\n", (unsigned long long)k,
                (unsigned long long)ticks_total + 1);
        return 2;
    }
    return 0;
}

int main(int argc, char **argv)
{
    static struct sim s;
    struct sim_scenario sc;
    char sha[65];
    char rsha[65];
    char err[300];
    size_t len;
    uint32_t n = 0;
    const char *label = argc > 4 ? argv[4] : "R";
    char *buf;

    if (argc < 3 || argc > 5) {
        fprintf(stderr, "usage: sim_replay2d SCENARIO LOG [WALLS|-] [LABEL]\n");
        return 2;
    }
    buf = slurp(argv[1], &len);
    sim_sha256_hex(buf, len, sha);
    if (sim_scenario_parse(buf, len, &sc, err, sizeof err) != 0) {
        fprintf(stderr, "sim_replay2d: scenario: %s\n", err);
        return 2;
    }
    free(buf);

    struct sim_trev *rp = calloc(SIM_REPLAY_MAX_ENTRIES, sizeof *rp);
    struct sim_tick_rec *rec = calloc((size_t)sc.ticks_total + 1, sizeof *rec);
    struct sim_trev *trev = calloc(SIM_TREV_CAP, sizeof *trev);
    struct sim_stall *stalls = calloc(SIM_STALL_CAP, sizeof *stalls);
    struct sim_cycle_rec *cyc = calloc((size_t)sc.ticks_total + 1, sizeof *cyc);
    struct sim_tick2d_rec *rec2d = sc.plant_2d ? calloc((size_t)sc.ticks_total + 1, sizeof *rec2d) : NULL;
    uint64_t *wall = calloc((size_t)sc.ticks_total + 1, sizeof *wall);

    if (rp == NULL || rec == NULL || trev == NULL || stalls == NULL || cyc == NULL || wall == NULL ||
        (sc.plant_2d && rec2d == NULL)) {
        return 2;
    }
    buf = slurp(argv[2], &len);
    sim_sha256_hex(buf, len, rsha);
    if (sim_replay_parse_form(buf, len, sc.ticks_total, (int)sc.plant_2d, rp, SIM_REPLAY_MAX_ENTRIES, &n, err,
                              sizeof err) != 0) {
        fprintf(stderr, "sim_replay2d: accept log: %s\n", err);
        return 2;
    }
    free(buf);
    for (uint64_t k = 0; k <= sc.ticks_total; k++) {
        wall[k] = WALL0 + k * SIM_TICK_NS;
    }
    if (argc > 3 && strcmp(argv[3], "-") != 0 && read_walls(argv[3], wall, sc.ticks_total) != 0) {
        return 2;
    }
    sim_init(&s, &sc, SIM_MODE_REPLAY, rec, trev, SIM_TREV_CAP, stalls, SIM_STALL_CAP, rp, n);
    sim_new_form(&s, cyc);
    if (sc.plant_2d) {
        sim_full_scan(&s, rec2d);
    }
    sim_start(&s, wall[0]);
    sim_cycle_done(&s, wall[0], wall[0], 0);
    for (uint64_t k = 1; k <= sc.ticks_total; k++) {
        int over = sim_tick(&s, wall[k]);

        sim_cycle_done(&s, s.last_wall_ns, s.last_wall_ns, 0);   /* as sim_host's replay-new, also when it ends */
        if (over) {
            break;
        }
    }
    sim_print_head(stdout, label, sha, base(argv[1]), &sc, SIM_MODE_REPLAY, rsha, base(argv[2]), n);
    sim_print_launch(stdout, &s);
    if (s.replay_failed) {
        fprintf(stderr, "sim_replay2d: %s\n", s.replay_err);
    }
    sim_print_trace(&s, stdout, label, sim_exit_code(&s));
    return sim_exit_code(&s);
}
