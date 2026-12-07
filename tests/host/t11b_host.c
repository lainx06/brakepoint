/*
 * T-11b host driver (docs/evidence/T-11b/plan.md sections 1 and 6; R374 item 8): the generator and an allowance
 * file's schedule as simd's core computes them (target/include/sim_allow.h and sim_core.h), for
 * tests/host/test_t11b_gen.py and test_t11b_allow.py to compare with tests/host/sim_model.py's, which is written from
 * the documents apart from the C. It holds no rule of its own and never runs QNX code.
 *
 *   t11b_host splitmix STATE I        SplitMix64's I-th output (I from 1) from STATE: "0x<16 hex digits> <decimal>"
 *   t11b_host draws FILE              each line "SEED STREAM I LO HI" of FILE: the stream's I-th value in LO .. HI
 *   t11b_host sched SCENARIO N        an allowance file through the core's rules (refused: "ERR <reason>", exit 2):
 *       "d d_1 .. d_N"                each write's delay, from the core's log rule (N writes accepted during tick 0,
 *                                     each freed at once as unblocked, so none waits)
 *       "eagain d"                    with 32 writes waiting, the 33rd refused (EAGAIN), one freed, the next accepted
 *                                     write's delay (it must be write 33's: a refused write takes no n)
 *       "L L_0 .. L_T"                each tick's applied lidar age, from a run of ticks 0 .. ticks_total with no
 *                                     client (the core's age after each tick's sample rule)
 *       "age_max A"                   the version-3 status's age_max_ticks at the run's end
 *       "rep k valid rep_tick range"  per tick, the TRACE record's reported reading (for the edge cases)
 *   t11b_host head SCENARIO           the section's first lines for SCENARIO as simd prints them (sim_print_head, live)
 */
#define _POSIX_C_SOURCE 200809L

#include <errno.h>
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "sim_allow.h"
#include "sim_core.h"
#include "sim_sha256.h"

#define WALL0 1000000000ULL

static void die(const char *what)
{
    fprintf(stderr, "t11b_host: %s\n", what);
    exit(2);
}

static char *slurp(const char *path, size_t *len)
{
    FILE *f = fopen(path, "rb");
    char *buf;
    long n;

    if (f == NULL || fseek(f, 0, SEEK_END) != 0 || (n = ftell(f)) < 0 || fseek(f, 0, SEEK_SET) != 0) {
        die("cannot read a file");
    }
    buf = malloc((size_t)n + 1);
    if (buf == NULL || fread(buf, 1, (size_t)n, f) != (size_t)n) {
        die("cannot read a file");
    }
    fclose(f);
    buf[n] = '\0';
    *len = (size_t)n;
    return buf;
}

static unsigned long long num(const char *s, unsigned long long hi)
{
    char *end;
    unsigned long long v;

    errno = 0;
    v = strtoull(s, &end, 10);
    if (errno != 0 || end == s || *end != '\0' || s[0] == '-' || v > hi) {
        die("a number is malformed or out of range");
    }
    return v;
}

static int cmd_draws(const char *path)
{
    size_t len;
    char *buf = slurp(path, &len);
    char *save = NULL;

    for (char *l = strtok_r(buf, "\n", &save); l != NULL; l = strtok_r(NULL, "\n", &save)) {
        char *f[5];
        int nf = 0;
        char *fs = NULL;

        for (char *t = strtok_r(l, " ", &fs); t != NULL && nf < 5; t = strtok_r(NULL, " ", &fs)) {
            f[nf++] = t;
        }
        if (nf != 5) {
            die("a draws line is not SEED STREAM I LO HI");
        }
        uint32_t lo = (uint32_t)num(f[3], UINT32_MAX);
        uint32_t hi = (uint32_t)num(f[4], UINT32_MAX);

        if (lo > hi) {
            die("a draws line has LO above HI");
        }
        printf("%" PRIu32 "\n", sim_draw((uint32_t)num(f[0], UINT32_MAX), (uint32_t)num(f[1], UINT32_MAX),
                                         num(f[2], UINT64_MAX), lo, hi));
    }
    free(buf);
    return 0;
}

struct run {
    struct sim s;
    struct sim_tick_rec *rec;
    struct sim_trev *trev;
    struct sim_stall *stalls;
};

static void run_start(struct run *r, const struct sim_scenario *sc)
{
    r->rec = calloc((size_t)sc->ticks_total + 1, sizeof *r->rec);
    r->trev = calloc(SIM_TREV_CAP, sizeof *r->trev);
    r->stalls = calloc(SIM_STALL_CAP, sizeof *r->stalls);
    if (r->rec == NULL || r->trev == NULL || r->stalls == NULL) {
        die("out of memory");
    }
    sim_init(&r->s, sc, SIM_MODE_LIVE, r->rec, r->trev, SIM_TREV_CAP, r->stalls, SIM_STALL_CAP, NULL, 0);
    sim_start(&r->s, WALL0);
}

static void run_free(struct run *r)
{
    free(r->rec);
    free(r->trev);
    free(r->stalls);
}

static int cmd_sched(const char *path, uint32_t nwrites)
{
    static struct run r;
    static struct run q;
    struct sim_scenario sc;
    struct sim_motor_status3 st;
    char err[300];
    size_t len;
    char *buf = slurp(path, &len);
    int slots[SIM_LOG_PENDING_MAX];
    int slot;

    if (sim_scenario_parse(buf, len, &sc, err, sizeof err) != 0) {
        printf("ERR %s\n", err);
        return 2;
    }
    free(buf);

    run_start(&r, &sc);   /* the delays: N writes during tick 0, each freed once its delay is read */
    printf("d");
    for (uint32_t n = 1; n <= nwrites; n++) {
        slot = sim_rule_log_accept(&r.s, 1);
        if (slot < 0) {
            die("a write was refused");
        }
        printf(" %" PRIu64, r.s.logw[slot].due - r.s.tick);
        sim_rule_log_resolve(&r.s, slot, SIM_LOG_UNBLOCKED);
    }
    printf("\n");
    run_free(&r);

    run_start(&q, &sc);   /* a refused write takes no n */
    for (uint32_t i = 0; i < SIM_LOG_PENDING_MAX; i++) {
        slots[i] = sim_rule_log_accept(&q.s, 1);
        if (slots[i] < 0) {
            die("one of the first 32 writes was refused");
        }
    }
    if (sim_rule_log_accept(&q.s, 1) >= 0) {
        die("the 33rd waiting write was accepted");
    }
    sim_rule_log_resolve(&q.s, slots[0], SIM_LOG_UNBLOCKED);
    slot = sim_rule_log_accept(&q.s, 1);
    if (slot < 0) {
        die("the write after a freed slot was refused");
    }
    printf("eagain %" PRIu64 "\n", q.s.logw[slot].due - q.s.tick);
    run_free(&q);

    run_start(&r, &sc);   /* the ages: a run with no client, the core's age after each tick's sample rule */
    printf("L %" PRIu32, r.s.age);
    while (r.s.tick < sc.ticks_total) {
        sim_tick(&r.s, r.s.last_wall_ns + SIM_TICK_NS);
        printf(" %" PRIu32, r.s.age);
    }
    printf("\n");
    sim_status3_copy(&r.s, &st);
    printf("age_max %" PRIu32 "\n", st.age_max_ticks);
    for (uint64_t k = 0; k <= sc.ticks_total; k++) {
        printf("rep %" PRIu64 " %u %" PRIu64 " %u\n", k, (unsigned)r.rec[k].rep_valid, (uint64_t)r.rec[k].rep_tick,
               r.rec[k].range_rep_mm);
    }
    run_free(&r);
    return 0;
}

static int cmd_head(const char *path)
{
    static struct sim_scenario sc;
    char sha[65];
    char err[300];
    size_t len;
    char *buf = slurp(path, &len);
    const char *name = strrchr(path, '/');

    sim_sha256_hex(buf, len, sha);
    if (sim_scenario_parse(buf, len, &sc, err, sizeof err) != 0) {
        printf("ERR %s\n", err);
        return 2;
    }
    free(buf);
    sim_print_head(stdout, NULL, sha, name != NULL ? name + 1 : path, &sc, SIM_MODE_LIVE, NULL, NULL, 0);
    return 0;
}

int main(int argc, char **argv)
{
    if (argc == 4 && strcmp(argv[1], "splitmix") == 0) {
        uint64_t x = sim_splitmix(num(argv[2], UINT64_MAX), num(argv[3], UINT64_MAX));

        printf("0x%016" PRIX64 " %" PRIu64 "\n", x, x);
        return 0;
    }
    if (argc == 3 && strcmp(argv[1], "draws") == 0) {
        return cmd_draws(argv[2]);
    }
    if (argc == 4 && strcmp(argv[1], "sched") == 0) {
        return cmd_sched(argv[2], (uint32_t)num(argv[3], 100000));
    }
    if (argc == 3 && strcmp(argv[1], "head") == 0) {
        return cmd_head(argv[2]);
    }
    fprintf(stderr, "usage: t11b_host splitmix STATE I | draws FILE | sched SCENARIO N | head SCENARIO\n");
    return 2;
}
