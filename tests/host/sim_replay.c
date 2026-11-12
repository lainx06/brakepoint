/*
 * The replay driver for host/a6_check.py's rule 9 (T-02, Codex finding B-T02-01, rulings R39 and R40). It replays one
 * simd section through the core in replay mode and prints the section as simd would, so a run's serial log can be
 * compared with what the core computes from the scenario and the section's own WRITER/ACCEPT lines.
 *
 *   sim_replay SCENARIO LOG [WALLS] [LABEL]
 *     SCENARIO  a scenario file; LOG an accept log (WRITER/ACCEPT lines);
 *     WALLS     one wall_ns per line for ticks 0 .. ticks_total (a run's recorded TRACE wall_ns), or "-" (or left
 *               out) for a perfect clock: tick k at 1 s + k x 10 ms;
 *     LABEL     the section label (default R).
 * Exit: simd's rc for the run (0, 3 or 4), or 2 on bad input.
 *
 * It uses only core API that every T-02 core since c500dd0 has (sim_scenario_parse, sim_replay_parse, sim_init,
 * sim_start, sim_tick, sim_print_head, sim_print_trace, sim_exit_code), so a6 compiles it against a run commit's own
 * headers (git show <commit>:target/include/...). tests/host/test_sim_replay.py builds it against the headers of
 * 2eaa949, 7f579c5 and HEAD (R40).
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
        fprintf(stderr, "sim_replay: cannot read %s\n", path);
        exit(2);
    }
    buf = malloc((size_t)n + 1);
    if (buf == NULL || fread(buf, 1, (size_t)n, f) != (size_t)n) {
        fprintf(stderr, "sim_replay: cannot read %s\n", path);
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

int main(int argc, char **argv)
{
    struct sim_scenario sc;
    struct sim s;
    char sha[65];
    char rsha[65];
    char err[300];
    size_t len;
    uint32_t n = 0;
    const char *label = argc > 4 ? argv[4] : "R";
    char *buf;

    if (argc < 3 || argc > 5) {
        fprintf(stderr, "usage: sim_replay SCENARIO LOG [WALLS|-] [LABEL]\n");
        return 2;
    }
    buf = slurp(argv[1], &len);
    sim_sha256_hex(buf, len, sha);
    if (sim_scenario_parse(buf, len, &sc, err, sizeof err) != 0) {
        fprintf(stderr, "sim_replay: scenario: %s\n", err);
        return 2;
    }
    free(buf);

    struct sim_trev *rp = calloc(SIM_REPLAY_MAX_ENTRIES, sizeof *rp);
    struct sim_tick_rec *rec = calloc((size_t)sc.ticks_total + 1, sizeof *rec);
    struct sim_trev *trev = calloc(SIM_TREV_CAP, sizeof *trev);
    struct sim_stall *stalls = calloc(SIM_STALL_CAP, sizeof *stalls);
    uint64_t *wall = calloc((size_t)sc.ticks_total + 1, sizeof *wall);

    if (rp == NULL || rec == NULL || trev == NULL || stalls == NULL || wall == NULL) {
        return 2;
    }
    buf = slurp(argv[2], &len);
    sim_sha256_hex(buf, len, rsha);
    if (sim_replay_parse(buf, len, sc.ticks_total, rp, SIM_REPLAY_MAX_ENTRIES, &n, err, sizeof err) != 0) {
        fprintf(stderr, "sim_replay: accept log: %s\n", err);
        return 2;
    }
    free(buf);
    for (uint64_t k = 0; k <= sc.ticks_total; k++) {
        wall[k] = WALL0 + k * SIM_TICK_NS;
    }
    if (argc > 3 && strcmp(argv[3], "-") != 0) {   /* the recorded wall_ns, one per tick */
        FILE *f = fopen(argv[3], "r");
        unsigned long long w;
        uint64_t k = 0;

        if (f == NULL) {
            fprintf(stderr, "sim_replay: cannot read %s\n", argv[3]);
            return 2;
        }
        while (fscanf(f, "%llu", &w) == 1) {
            if (k > sc.ticks_total) {
                fprintf(stderr, "sim_replay: more than ticks_total + 1 walls\n");
                return 2;
            }
            wall[k++] = (uint64_t)w;
        }
        fclose(f);
        if (k != (uint64_t)sc.ticks_total + 1) {
            fprintf(stderr, "sim_replay: %llu walls for %llu ticks\n", (unsigned long long)k,
                    (unsigned long long)sc.ticks_total + 1);
            return 2;
        }
    }
    sim_init(&s, &sc, SIM_MODE_REPLAY, rec, trev, SIM_TREV_CAP, stalls, SIM_STALL_CAP, rp, n);
    sim_start(&s, wall[0]);
    for (uint64_t k = 1; k <= sc.ticks_total; k++) {
        if (sim_tick(&s, wall[k])) {
            break;
        }
    }
    sim_print_head(stdout, label, sha, base(argv[1]), &sc, SIM_MODE_REPLAY, rsha, base(argv[2]), n);
    if (s.replay_failed) {
        fprintf(stderr, "sim_replay: %s\n", s.replay_err);
    }
    sim_print_trace(&s, stdout, label, sim_exit_code(&s));
    return sim_exit_code(&s);
}
