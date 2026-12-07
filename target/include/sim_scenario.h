/*
 * Scenario file parser for simd (T-02). The format and every rule are in docs/scenario-format.md; ruling R32 Q3:
 * every key is required, so nothing is filled in silently, except log_latency_ticks (T-03a, rulings R47 and R50 Q3):
 * absent means 0, and its value is always printed in the SCENARIO line. Portable C (no QNX calls): tests/host/sim_host.c compiles
 * it on the host, and tests/host/test_sim_core.py checks each refusal rule.
 *
 * T-07 (R326 item 2; spec D6.1 (a), D7.5 (a) and the SP-02 amendment's OR4-OR8 and OR13; docs/scenario-format.md, "Keys
 * new in v5"): the optional key contract_version (absent or 4: contract version 4; 5: version 5; any other value is
 * refused), and F6's keys (f6_at_tick, f6_variant, f6_ticks) and F7's (f7_at_tick, f7_ticks, f7_priority, f7_threads),
 * each set all or none and only in a version-5 file. Every other v5 key (seed, the log_delay and lidar_age keys, the 2D
 * keys) stay unknown keys (F8's f8_at_tick did too until T-07b, below). A version-4 file prints the committed
 * SCENARIO line byte for byte; a version-5 file adds contract_version=5 and its declared groups' keys before the
 * constants (R329 on Q-L2).
 *
 * T-07b (R328 item 3, R344, R346; docs/scenario-format.md, "Keys new in v5"): F8's one key, f8_at_tick, a tick of
 * 1 .. ticks_total - 1 (f8_out_of_range), only in a version-5 file (OR8); the SCENARIO line prints it after F7's keys
 * when declared. F8 is armed by the runner and delivered by simd (sim_ctl.h); the scenario only says when.
 *
 * T-16 (R356 item 2; docs/scenario-format.md, "The 2D plant (new in v5)"): the 2D plant's inputs are fields appended
 * to struct sim_scenario (the form, start y and heading, the person's y and radius, the yaw acceleration, the goal and
 * the obstacles). The parser's rules do not change: its memset leaves every one at its 1D value (the 1D form, y 0,
 * heading 0, a point person on y = 0, no obstacle, no goal), and no key sets them (the 2D keys are T-17's). In this
 * card only a host driver (tests/host/sim_core2d_host.c) sets them. No printer reads them.
 *
 * T-17 (R361 items 1 and 2, R362; docs/scenario-format.md, "Keys new in v5", the paragraph on the 2D keys): the seven
 * 2D keys set those fields. A file with any of them is a 2D file (plant_2d = 1): robot_start_y_mm, person_y_mm 0 ..
 * 100000; robot_heading_mdeg 0 .. 359999; person_radius_mm 0 .. 1000; yaw_accel_mrad_s2 a multiple of 100 in 100 ..
 * 20000 (4000 when a 2D file leaves it out); obstacle, which may repeat up to 16 times (the one repeated key), 3 to 6
 * vertices, convex and counter-clockwise by the turn test; goal, four numbers with x1 < x2 and y1 < y2, required in
 * every 2D file. Each line is checked when it is read, with its reason word; OR8 covers the 2D keys after F8's key; a
 * 2D file with no goal is refused last (missing_goal). A 1D file is read and printed as before, byte for byte; a 2D
 * file's SCENARIO keys add the 2D part and two 2D constants (sim_scenario_format).
 *
 * T-11b (R373, R374; docs/scenario-format.md, "Allowance keys"; spec D7.3 (a), D7.4 (a), D7.7 (a), OR2, OR3, OR8-OR11):
 * the seven allowance keys (seed, log_delay_min, log_delay_max, log_delay, lidar_age_min, lidar_age_max, lidar_age),
 * read by their own table and functions (sim_allow_key_names, sim_allow_line, sim_allow_check) so that every line
 * above that a test or a committed record quotes stays as it is (docs/evidence/T-11b/pins.txt). A file that holds any
 * of them is an allowance file (sc->allow): its lidar_latency_ticks is not required, and after every older check
 * sim_allow_check refuses its v4-only keys (OR2, OR3), a missing or lone bound, reversed bounds (OR9), a lidar_age tick
 * after ticks_total (OR11) and differing bounds without a seed (missing_seed, R374 item 6). A file with no allowance
 * key is read and printed as before, byte for byte (R373 item 4, R374 item 1).
 */
#ifndef SIM_SCENARIO_H
#define SIM_SCENARIO_H

#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>

#include "sim_lidar.h"
#include "sim_log.h"
#include "sim_motor.h"

#define SIM_ROBOT_LENGTH_MM 600            /* constant, not a key */
#define SIM_ROBOT_WIDTH_MM 500             /* T-16 ("Constants", spec D1.2): the footprint's half width is 250000 um */
#define SIM_PERSON_RADIUS_MAX_MM 1000u     /* T-16 ("Footprint and contact", spec D1.12): person_radius_mm 0 .. 1000 */
#define SIM_OBSTACLES_MAX 16u              /* T-16 (spec D1.12, D7.7): at most 16 obstacles, ids 1, 2, ... */
#define SIM_POLY_VERTICES_MAX 6u           /* T-16: an obstacle is a convex polygon of 3 to 6 vertices */
#define SIM_TICKS_MAX 60000u
#define SIM_POS_MAX_MM 100000u
#define SIM_LATENCY_MAX_TICKS 50u
#define SIM_LIMIT_MIN_MM_S2 10u
#define SIM_LIMIT_MAX_MM_S2 20000u
#define SIM_SCENARIO_MAX_BYTES 4096u
#define SIM_SCENARIO_V5_MAX_BYTES 16384u   /* T-11 (D7.4 (a)): a file with the line contract_version=5 */
#define SIM_LINE_MAX 120u
#define SIM_APPEAR_NONE UINT32_MAX         /* person_appear_tick=none */
#define SIM_F4_NONE UINT32_MAX             /* f4_at_tick=none (T-03b): no F4 declared */
#define SIM_KEY_ABSENT UINT32_MAX          /* T-07: an optional v5 key the file does not hold (OR7: it has no value) */
#define SIM_TICKS_TO_END (UINT32_MAX - 1u) /* T-07: f6_ticks=none or f7_ticks=none, the fault lasts to the end */
#define SIM_F7_PRIO_MAX 63u                /* T-07 (OR5): QNX's default unprivileged maximum */
#define SIM_F7_THREADS_MAX 2u              /* T-07 (OR5): the lab's normal runs' virtual CPUs (D4.9=two-CPU) */
#define SIM_SCENARIO_LINE_MAX 2560u        /* T-07: room for the SCENARIO keys; T-17: and a 2D file's (2125 at most) */
#define SIM_HEADING_MAX_MDEG 359999u       /* T-17 (R362 item 1): robot_heading_mdeg 0 .. 359999 */
#define SIM_YAW_ACCEL_MIN 100u             /* T-17 (spec D1.11): yaw_accel_mrad_s2, a multiple of 100 in 100 .. 20000 */
#define SIM_YAW_ACCEL_MAX 20000u
#define SIM_YAW_ACCEL_STANDARD 4000u       /* T-17 (spec D1.11): its value when a 2D file leaves it out */
#define SIM_PART2D_MAX 1800u               /* T-17: the SCENARIO keys' 2D part (1643 characters at most) */
#define SIM_SCENARIO_WMAX_MRAD_S 2000      /* T-17 (R362 item 2): wmax_mrad_s on a 2D SCENARIO line, SIM_MOTOR_WMAX */
#define SIM_NAME_MAX 32u
#define SIM_SEED_MAX 999999999u            /* T-11b (D7.3 (a)): seed 0 .. 999999999 */
#define SIM_LOG_DELAY_MAX 100u             /* T-11b (D6.2 (a), D7.4 (a)): a log reply's delay, 0 .. 100 ticks */
#define SIM_LIDAR_AGE_MAX 50u              /* T-11b (D6.3 (a), D7.4 (a)): a tick's lidar age, 0 .. 50 ticks */
#define SIM_OVERRIDES_MAX 256u             /* T-11b (D7.7 (a)): log_delay and lidar_age lines, each at most 256 */
#define SIM_OVERRIDE_INDEX_MAX 999999999u  /* T-11b (OR11): the number syntax's maximum, for a write's n and a tick */
#define SIM_SCENARIO_ALLOW_LINE_MAX 16384u /* T-11b: an allowance file's SCENARIO keys (about 13 300 at most) */

/* T-16: an obstacle, a convex polygon of 3 to 6 vertices in mm, counter-clockwise (docs/scenario-format.md,
 * "Footprint and contact"). */
struct sim_obstacle {
    uint32_t n_vertices;                   /* 3 .. SIM_POLY_VERTICES_MAX */
    uint32_t x_mm[SIM_POLY_VERTICES_MAX];
    uint32_t y_mm[SIM_POLY_VERTICES_MAX];
};

struct sim_scenario {
    char name[SIM_NAME_MAX + 1];
    uint32_t ticks_total;
    uint32_t robot_start_mm;
    uint32_t person_x_mm;
    uint32_t person_appear_tick;           /* SIM_APPEAR_NONE = none */
    uint32_t lidar_latency_ticks;
    uint32_t accel_mm_s2;
    uint32_t brake_mm_s2;
    uint32_t log_latency_ticks;            /* T-03a: optional, 0 when absent (R47) */
    uint32_t f4_at_tick;                   /* T-03b: optional, SIM_F4_NONE when absent; the tick F4 is declared at */
    uint32_t contract_version;             /* T-07: 4 (key absent or 4) or 5 */
    uint32_t f6_at_tick;                   /* T-07: SIM_KEY_ABSENT when F6 is not declared */
    uint32_t f6_variant;                   /* T-07: 'a' or 'b'; 0 when not declared */
    uint32_t f6_ticks;                     /* T-07: 1 .. ticks_total, or SIM_TICKS_TO_END; SIM_KEY_ABSENT */
    uint32_t f7_at_tick;                   /* T-07: SIM_KEY_ABSENT when F7 is not declared */
    uint32_t f7_ticks;                     /* T-07: 1 .. ticks_total, or SIM_TICKS_TO_END; SIM_KEY_ABSENT */
    uint32_t f7_priority;                  /* T-07: 1 .. 63 but 30, 35 and 40; SIM_KEY_ABSENT */
    uint32_t f7_threads;                   /* T-07: 1 .. 2; SIM_KEY_ABSENT */
    uint32_t f8_at_tick;                   /* T-07b: 1 .. ticks_total - 1; SIM_KEY_ABSENT when F8 is not declared */
    /* T-16: the 2D plant's inputs (R356 item 2). 0 in every file the parser takes: the 1D values. */
    uint32_t plant_2d;                     /* 0: the 1D form (yaw limit 0); 1: the 2D form (SIM_MOTOR_WMAX) */
    uint32_t robot_start_y_mm;             /* 0 .. SIM_POS_MAX_MM */
    uint32_t robot_heading_mdeg;           /* 0 .. 359999 */
    uint32_t person_y_mm;                  /* 0 .. SIM_POS_MAX_MM */
    uint32_t person_radius_mm;             /* 0 .. SIM_PERSON_RADIUS_MAX_MM; 0 is a point */
    uint32_t yaw_accel_mrad_s2;            /* the 2D form: 100 .. 20000; 0 in the 1D form (no yaw step) */
    uint32_t has_goal;                     /* 1 when goal_*_mm hold a goal (x1 < x2, y1 < y2) */
    uint32_t goal_x1_mm;
    uint32_t goal_y1_mm;
    uint32_t goal_x2_mm;
    uint32_t goal_y2_mm;
    uint32_t n_obstacles;                  /* 0 .. SIM_OBSTACLES_MAX; obstacle[i] has id i + 1 */
    struct sim_obstacle obstacle[SIM_OBSTACLES_MAX];
    /* T-11b (docs/scenario-format.md, "Allowance keys"): 0 and SIM_KEY_ABSENT in a file with no allowance key. */
    uint32_t allow;                        /* 1 in an allowance file: it holds any allowance key */
    uint32_t seed;                         /* 0 .. SIM_SEED_MAX; SIM_KEY_ABSENT when absent */
    uint32_t log_delay_min;                /* 0 .. SIM_LOG_DELAY_MAX; SIM_KEY_ABSENT when absent */
    uint32_t log_delay_max;
    uint32_t lidar_age_min;                /* 0 .. SIM_LIDAR_AGE_MAX; SIM_KEY_ABSENT when absent */
    uint32_t lidar_age_max;
    uint32_t n_log_over;                   /* log_delay lines, in file order: write n's delay */
    uint32_t log_over_n[SIM_OVERRIDES_MAX];
    uint32_t log_over_ticks[SIM_OVERRIDES_MAX];
    uint32_t n_age_over;                   /* lidar_age lines, in file order: tick k's age before the monotone rule */
    uint32_t age_over_tick[SIM_OVERRIDES_MAX];
    uint32_t age_over_age[SIM_OVERRIDES_MAX];
    uint32_t age_over_line[SIM_OVERRIDES_MAX];   /* each one's line in the file, for sim_allow_check's message */
};

/* Decimal "0" or [1-9][0-9]* in s[0 .. n), at most max. Returns 1 and sets *out, or 0. */
static inline int sim_parse_uint(const char *s, size_t n, uint64_t max, uint64_t *out)
{
    uint64_t v = 0;

    if (n == 0 || n > 10 || (s[0] == '0' && n > 1)) {
        return 0;
    }
    for (size_t i = 0; i < n; i++) {
        if (s[i] < '0' || s[i] > '9') {
            return 0;
        }
        v = v * 10u + (uint64_t)(s[i] - '0');
    }
    if (v > max) {
        return 0;
    }
    *out = v;
    return 1;
}

enum sim_key {
    SIM_K_NAME, SIM_K_TICKS, SIM_K_START, SIM_K_PERSON_X, SIM_K_APPEAR, SIM_K_LATENCY, SIM_K_ACCEL, SIM_K_BRAKE,
    SIM_K_LOG_LATENCY, SIM_K_F4,
    SIM_K_CONTRACT, SIM_K_F6_AT, SIM_K_F6_VARIANT, SIM_K_F6_TICKS,             /* T-07: optional, v5 */
    SIM_K_F7_AT, SIM_K_F7_TICKS, SIM_K_F7_PRIO, SIM_K_F7_THREADS,
    SIM_K_F8_AT,                           /* T-07b (R328 item 3) */
    SIM_K_START_Y, SIM_K_HEADING, SIM_K_PERSON_Y, SIM_K_RADIUS, SIM_K_YAW_ACCEL, SIM_K_OBSTACLE, SIM_K_GOAL, /* T-17 */
    SIM_K_COUNT
};

static const char *const sim_key_names[SIM_K_COUNT] = {
    "name", "ticks_total", "robot_start_mm", "person_x_mm", "person_appear_tick", "lidar_latency_ticks",
    "accel_mm_s2", "brake_mm_s2", "log_latency_ticks", "f4_at_tick",
    "contract_version", "f6_at_tick", "f6_variant", "f6_ticks", "f7_at_tick", "f7_ticks", "f7_priority", "f7_threads",
    "f8_at_tick",
    "robot_start_y_mm", "robot_heading_mdeg", "person_y_mm", "person_radius_mm", "yaw_accel_mrad_s2", "obstacle", "goal"
};

/* T-17: numbers of the "File format" form, each 0 .. SIM_POS_MAX_MM, one comma between each two and nothing else, at
 * most cap of them. Returns 1 and sets out[0 .. *count), or 0 (an empty field, a sign, a leading zero, a letter, a
 * number over the maximum, or more than cap numbers). */
static inline int sim_parse_numbers(const char *s, size_t n, uint32_t *out, uint32_t cap, uint32_t *count)
{
    size_t i = 0;

    *count = 0;
    for (;;) {
        size_t st = i;
        uint64_t v = 0;

        while (i < n && s[i] != ',') {
            i++;
        }
        if (*count == cap || !sim_parse_uint(s + st, i - st, SIM_POS_MAX_MM, &v)) {
            return 0;
        }
        out[(*count)++] = (uint32_t)v;
        if (i == n) {
            return 1;
        }
        i++;   /* the comma; a trailing one leaves an empty field, which sim_parse_uint refuses */
    }
}

/* T-17 (docs/scenario-format.md, "Keys new in v5", the turn test): for each edge j and each vertex i not on it,
 * cross(j, i) = (x_(j+1) - x_j)(y_i - y_j) - (y_(j+1) - y_j)(x_i - x_j), in int64 (each product at most 10^10).
 * Returns 0 when every cross(j, i) is above 0 (convex, counter-clockwise), 1 when every one is below 0 (clockwise),
 * else 2 (not convex: a vertex on an edge's line, a repeated vertex, a dent or a crossing). */
static inline int sim_turn_test(const struct sim_obstacle *o)
{
    uint32_t n = o->n_vertices;
    int pos = 0;
    int neg = 0;
    int zero = 0;

    for (uint32_t j = 0; j < n; j++) {
        uint32_t k = (j + 1u) % n;
        int64_t ex = (int64_t)o->x_mm[k] - (int64_t)o->x_mm[j];
        int64_t ey = (int64_t)o->y_mm[k] - (int64_t)o->y_mm[j];

        for (uint32_t i = 0; i < n; i++) {
            if (i != j && i != k) {
                int64_t c = ex * ((int64_t)o->y_mm[i] - (int64_t)o->y_mm[j]) -
                            ey * ((int64_t)o->x_mm[i] - (int64_t)o->x_mm[j]);

                pos |= c > 0;
                neg |= c < 0;
                zero |= c == 0;
            }
        }
    }
    if (pos && !neg && !zero) {
        return 0;
    }
    return neg && !pos && !zero ? 1 : 2;
}

/* T-07: "none" (a fault to the end) or a tick count of at least 1. */
static inline int sim_parse_ticks_or_none(const char *s, size_t n, uint32_t *out)
{
    uint64_t v = 0;

    if (n == 4 && memcmp(s, "none", 4) == 0) {
        *out = SIM_TICKS_TO_END;
        return 1;
    }
    if (!sim_parse_uint(s, n, SIM_TICKS_MAX, &v) || v < 1) {
        return 0;
    }
    *out = (uint32_t)v;
    return 1;
}

/* T-07: a fault's span check (OR4 (b), and OR5 (b) for F7): at_tick 1 .. ticks_total - 1; ticks (a number) at most
 * ticks_total and at_tick + ticks at most ticks_total. */
static inline int sim_fault_span_ok(uint32_t at, uint32_t ticks, uint32_t ticks_total)
{
    if (at < 1 || at >= ticks_total) {
        return 0;
    }
    return ticks == SIM_TICKS_TO_END || (ticks <= ticks_total && (uint64_t)at + ticks <= ticks_total);
}

/* T-11 (D7.4 (a)): 1 when a line of buf[0 .. len) is exactly want (a comment line starts with '#', so a
 * commented-out key is not one). */
static inline int sim_scenario_has_line(const char *buf, size_t len, const char *want)
{
    size_t w = strlen(want), pos = 0;

    while (pos < len) {
        const char *nl = memchr(buf + pos, '\n', len - pos);
        size_t end = nl != NULL ? (size_t)(nl - buf) : len;

        if (end - pos == w && memcmp(buf + pos, want, w) == 0) {
            return 1;
        }
        pos = end + 1;
    }
    return 0;
}

/* T-11b (docs/scenario-format.md, "Allowance keys"): the allowance keys, in the table's order, apart from sim_key
 * (whose list tests/host/test_t11_reader.py compares with the runner's; tests/host/test_t11b_grammar.py compares
 * these two lists with the runner's rf_allow_key and rf_allow_key_names). */
enum sim_allow_key {
    SIM_A_SEED, SIM_A_LOG_MIN, SIM_A_LOG_MAX, SIM_A_LOG_DELAY, SIM_A_AGE_MIN, SIM_A_AGE_MAX, SIM_A_LIDAR_AGE,
    SIM_A_COUNT
};

static const char *const sim_allow_key_names[SIM_A_COUNT] = {
    "seed", "log_delay_min", "log_delay_max", "log_delay", "lidar_age_min", "lidar_age_max", "lidar_age"
};

/* T-11b: the allowance key named by l[0 .. klen), or -1. */
static inline int sim_allow_key(const char *l, size_t klen)
{
    for (int a = 0; a < SIM_A_COUNT; a++) {
        if (strlen(sim_allow_key_names[a]) == klen && memcmp(sim_allow_key_names[a], l, klen) == 0) {
            return a;
        }
    }
    return -1;
}

/* T-11b: one allowance key's line (line_of_a: the first line of each allowance key, 0 when none yet). A key other
 * than log_delay and lidar_age is refused on a second line, as any key is; an override line is checked for the
 * 257th first (too_many_overrides, D7.7), then its form and ranges, then a repeated n or tick (duplicate_override,
 * OR10). 0, or 1 with the reason, in sim_scenario_parse's form, in err. */
static inline int sim_allow_line(struct sim_scenario *sc, int a, const char *val, size_t vlen, unsigned line,
                                 unsigned *line_of_a, char *err, size_t errlen)
{
    uint64_t v = 0;
    int ok = 0;
    const char *why = "";

    if (line_of_a[a] != 0 && a != SIM_A_LOG_DELAY && a != SIM_A_LIDAR_AGE) {
        snprintf(err, errlen, "line %u: duplicate key '%s' (first on line %u)", line, sim_allow_key_names[a],
                 line_of_a[a]);
        return 1;
    }
    if (line_of_a[a] == 0) {
        line_of_a[a] = line;
    }
    switch (a) {
    case SIM_A_SEED:
        ok = sim_parse_uint(val, vlen, SIM_SEED_MAX, &v);
        sc->seed = (uint32_t)v;
        why = "is not a number 0 .. 999999999 (seed_out_of_range, D7.3)";
        break;
    case SIM_A_LOG_MIN:
    case SIM_A_LOG_MAX:
        ok = sim_parse_uint(val, vlen, SIM_LOG_DELAY_MAX, &v);
        *(a == SIM_A_LOG_MIN ? &sc->log_delay_min : &sc->log_delay_max) = (uint32_t)v;
        why = "is not a number 0 .. 100 (log_delay_out_of_range, D7.4)";
        break;
    case SIM_A_AGE_MIN:
    case SIM_A_AGE_MAX:
        ok = sim_parse_uint(val, vlen, SIM_LIDAR_AGE_MAX, &v);
        *(a == SIM_A_AGE_MIN ? &sc->lidar_age_min : &sc->lidar_age_max) = (uint32_t)v;
        why = "is not a number 0 .. 50 (lidar_age_out_of_range, D7.4)";
        break;
    default: {   /* SIM_A_LOG_DELAY, SIM_A_LIDAR_AGE: <index>:<value> */
        int lg = a == SIM_A_LOG_DELAY;
        uint32_t *cnt = lg ? &sc->n_log_over : &sc->n_age_over;
        uint32_t *idx = lg ? sc->log_over_n : sc->age_over_tick;
        const char *colon = (const char *)memchr(val, ':', vlen);
        uint64_t i = 0;

        if (*cnt == SIM_OVERRIDES_MAX) {
            why = "is a 257th override line of its key; a file has at most 256 (too_many_overrides, D7.7)";
            break;
        }
        ok = colon != NULL && sim_parse_uint(val, (size_t)(colon - val), SIM_OVERRIDE_INDEX_MAX, &i) &&
             (!lg || i >= 1u) && sim_parse_uint(colon + 1, vlen - (size_t)(colon - val) - 1u,
                                                lg ? SIM_LOG_DELAY_MAX : SIM_LIDAR_AGE_MAX, &v);
        why = lg ? "is not <n>:<ticks>, n 1 .. 999999999, ticks 0 .. 100 (log_delay_out_of_range, D7.4, OR11)" :
                   "is not <tick>:<age>, tick a number, age 0 .. 50 (lidar_age_out_of_range, D7.4, OR11)";
        for (uint32_t j = 0; ok && j < *cnt; j++) {
            if (idx[j] == (uint32_t)i) {
                ok = 0;
                why = lg ? "repeats an earlier line's n (duplicate_override, OR10)" :
                           "repeats an earlier line's tick (duplicate_override, OR10)";
            }
        }
        if (ok) {
            idx[*cnt] = (uint32_t)i;
            if (lg) {
                sc->log_over_ticks[*cnt] = (uint32_t)v;
            } else {
                sc->age_over_age[*cnt] = (uint32_t)v;
                sc->age_over_line[*cnt] = line;
            }
            (*cnt)++;
        }
        break;
    }
    }
    if (!ok) {
        snprintf(err, errlen, "line %u: %s='%.*s' %s", line, sim_allow_key_names[a], (int)(vlen < 40 ? vlen : 40), val,
                 why);
        return 1;
    }
    return 0;
}

/* T-11b: the allowance file's checks after the last line, after every older check, in the order of
 * docs/scenario-format.md, "Allowance keys" (line_of: sim_key's first lines; line_of_a: the allowance keys'). 0, or
 * 1 with the reason in err. A file with no allowance key passes. */
static inline int sim_allow_check(const struct sim_scenario *sc, const unsigned *line_of, const unsigned *line_of_a,
                                  char *err, size_t errlen)
{
    static const int pair[2][2] = { { SIM_A_LOG_MIN, SIM_A_LOG_MAX }, { SIM_A_AGE_MIN, SIM_A_AGE_MAX } };
    const uint32_t lo[2] = { sc->log_delay_min, sc->lidar_age_min };
    const uint32_t hi[2] = { sc->log_delay_max, sc->lidar_age_max };

    if (!sc->allow) {
        return 0;
    }
    if (line_of[SIM_K_LOG_LATENCY] != 0) {
        snprintf(err, errlen, "line %u: log_latency_ticks is v4-only; an allowance file gives the log_delay keys "
                 "(v4_key_in_v5_file, OR2)", line_of[SIM_K_LOG_LATENCY]);
        return 1;
    }
    if (line_of[SIM_K_LATENCY] != 0) {
        snprintf(err, errlen, "line %u: lidar_latency_ticks is v4-only; an allowance file gives lidar_age_min and "
                 "lidar_age_max (v4_key_in_v5_file, OR3)", line_of[SIM_K_LATENCY]);
        return 1;
    }
    if (line_of_a[SIM_A_AGE_MIN] == 0 && line_of_a[SIM_A_AGE_MAX] == 0) {
        snprintf(err, errlen, "an allowance file has neither lidar_age_min nor lidar_age_max; it needs both "
                 "(missing_lidar_age, OR3)");
        return 1;
    }
    for (int p = 0; p < 2; p++) {
        int has_lo = line_of_a[pair[p][0]] != 0, has_hi = line_of_a[pair[p][1]] != 0;

        if (has_lo != has_hi) {
            int with = has_lo ? pair[p][0] : pair[p][1];

            snprintf(err, errlen, "line %u: %s without %s (unpaired_bound, OR9)", line_of_a[with],
                     sim_allow_key_names[with], sim_allow_key_names[has_lo ? pair[p][1] : pair[p][0]]);
            return 1;
        }
    }
    for (int p = 0; p < 2; p++) {
        if (line_of_a[pair[p][0]] != 0 && lo[p] > hi[p]) {
            snprintf(err, errlen, "line %u: %s=%u is over %s=%u (bounds_reversed, OR9)", line_of_a[pair[p][0]],
                     sim_allow_key_names[pair[p][0]], lo[p], sim_allow_key_names[pair[p][1]], hi[p]);
            return 1;
        }
    }
    for (uint32_t j = 0; j < sc->n_age_over; j++) {
        if (sc->age_over_tick[j] > sc->ticks_total) {
            snprintf(err, errlen, "line %u: lidar_age=%u:%u is a tick after ticks_total=%u (lidar_age_out_of_range, "
                     "OR11)", sc->age_over_line[j], sc->age_over_tick[j], sc->age_over_age[j], sc->ticks_total);
            return 1;
        }
    }
    if (line_of_a[SIM_A_SEED] == 0 && ((line_of_a[SIM_A_LOG_MIN] != 0 && lo[0] != hi[0]) || lo[1] != hi[1])) {
        snprintf(err, errlen, "a pair of bounds differs and the file has no seed line (missing_seed, D7.3)");
        return 1;
    }
    return 0;
}

/*
 * Parse buf[0 .. len). Returns 0 and fills *sc; otherwise returns 1 and writes the reason (with the line number when
 * there is one) to err.
 */
static inline int sim_scenario_parse(const char *buf, size_t len, struct sim_scenario *sc, char *err, size_t errlen)
{
    unsigned line_of[SIM_K_COUNT] = { 0 };
    unsigned line_of_a[SIM_A_COUNT] = { 0 };   /* T-11b: the allowance keys' first lines */
    size_t pos = 0;
    unsigned line = 0;

    memset(sc, 0, sizeof *sc);
    sc->f4_at_tick = SIM_F4_NONE;   /* T-03b: default none; the SIM_K_F4 case sets it when the key is present */
    sc->contract_version = 4u;      /* T-07: absent means version 4 (OR13) */
    sc->f6_at_tick = sc->f6_ticks = sc->f7_at_tick = sc->f7_ticks = SIM_KEY_ABSENT;
    sc->f7_priority = sc->f7_threads = SIM_KEY_ABSENT;
    sc->f8_at_tick = SIM_KEY_ABSENT;   /* T-07b: F8 not declared */
    sc->seed = sc->log_delay_min = sc->log_delay_max = SIM_KEY_ABSENT;   /* T-11b: no allowance key yet */
    sc->lidar_age_min = sc->lidar_age_max = SIM_KEY_ABSENT;
    if (len == 0) {
        snprintf(err, errlen, "the file is empty");
        return 1;
    }
    if (len > SIM_SCENARIO_V5_MAX_BYTES) {   /* T-11 (D7.4 (a)): 16384 bytes at most in any file */
        snprintf(err, errlen, "the file is over %u bytes", SIM_SCENARIO_V5_MAX_BYTES);
        return 1;
    }
    if (len > SIM_SCENARIO_MAX_BYTES && !sim_scenario_has_line(buf, len, "contract_version=5")) {
        snprintf(err, errlen, "the file is over %u bytes", SIM_SCENARIO_MAX_BYTES);
        return 1;
    }
    if (buf[len - 1] != '\n') {
        snprintf(err, errlen, "the last line does not end with \\n");
        return 1;
    }
    while (pos < len) {
        size_t end = pos;

        line++;
        while (buf[end] != '\n') {   /* ends: the last byte is '\n' (checked above) */
            unsigned char c = (unsigned char)buf[end];

            if (c == '\r') {
                snprintf(err, errlen, "line %u: carriage return (\\r)", line);
                return 1;
            }
            if (c < 0x20 || c > 0x7e) {
                snprintf(err, errlen, "line %u: byte 0x%02x is not printable ASCII", line, c);
                return 1;
            }
            end++;
        }
        size_t n = end - pos;
        const char *l = buf + pos;

        pos = end + 1;
        if (n > SIM_LINE_MAX) {
            snprintf(err, errlen, "line %u: longer than %u characters", line, SIM_LINE_MAX);
            return 1;
        }
        if (n == 0 || l[0] == '#') {   /* empty line or comment */
            continue;
        }
        if (memchr(l, ' ', n) != NULL) {
            snprintf(err, errlen, "line %u: a space (none allowed outside comments)", line);
            return 1;
        }
        const char *eqp = (const char *)memchr(l, '=', n);

        if (eqp == NULL) {
            snprintf(err, errlen, "line %u: not key=value", line);
            return 1;
        }
        size_t klen = (size_t)(eqp - l);
        const char *val = eqp + 1;
        size_t vlen = n - klen - 1;
        int k = -1;

        for (int i = 0; i < SIM_K_COUNT; i++) {
            if (strlen(sim_key_names[i]) == klen && memcmp(sim_key_names[i], l, klen) == 0) {
                k = i;
            }
        }
        if (k < 0 && sim_allow_key(l, klen) >= 0) {   /* T-11b: an allowance key, by its own rules */
            if (sim_allow_line(sc, sim_allow_key(l, klen), val, vlen, line, line_of_a, err, errlen) != 0) {
                return 1;
            }
            continue;
        }
        if (k < 0) {
            snprintf(err, errlen, "line %u: unknown key '%.*s'", line, (int)(klen < 40 ? klen : 40), l);
            return 1;
        }
        if (line_of[k] != 0 && k != SIM_K_OBSTACLE) {   /* T-17 (D7.7): obstacle is the one key that repeats */
            snprintf(err, errlen, "line %u: duplicate key '%s' (first on line %u)", line, sim_key_names[k],
                     line_of[k]);
            return 1;
        }
        if (line_of[k] == 0) {   /* T-17: an obstacle's first line is the one OR8 names */
            line_of[k] = line;
        }
        uint64_t v = 0;
        int ok = 0;
        const char *why = NULL;   /* T-07: a named reason for a new key's refusal */

        switch (k) {
        case SIM_K_NAME:
            ok = vlen >= 1 && vlen <= SIM_NAME_MAX;
            for (size_t i = 0; ok && i < vlen; i++) {
                char c = val[i];

                ok = (c >= 'a' && c <= 'z') || (c >= '0' && c <= '9') || c == '_' || c == '-';
            }
            if (ok) {
                memcpy(sc->name, val, vlen);
                sc->name[vlen] = '\0';
            }
            break;
        case SIM_K_TICKS:
            ok = sim_parse_uint(val, vlen, SIM_TICKS_MAX, &v) && v >= 1;
            sc->ticks_total = (uint32_t)v;
            break;
        case SIM_K_START:
            ok = sim_parse_uint(val, vlen, SIM_POS_MAX_MM, &v);
            sc->robot_start_mm = (uint32_t)v;
            break;
        case SIM_K_PERSON_X:
            ok = sim_parse_uint(val, vlen, SIM_POS_MAX_MM, &v);
            sc->person_x_mm = (uint32_t)v;
            break;
        case SIM_K_APPEAR:
            if (vlen == 4 && memcmp(val, "none", 4) == 0) {
                ok = 1;
                sc->person_appear_tick = SIM_APPEAR_NONE;
            } else {
                ok = sim_parse_uint(val, vlen, SIM_TICKS_MAX, &v);
                sc->person_appear_tick = (uint32_t)v;
            }
            break;
        case SIM_K_LATENCY:
            ok = sim_parse_uint(val, vlen, SIM_LATENCY_MAX_TICKS, &v);
            sc->lidar_latency_ticks = (uint32_t)v;
            break;
        case SIM_K_ACCEL:
        case SIM_K_BRAKE:
            ok = sim_parse_uint(val, vlen, SIM_LIMIT_MAX_MM_S2, &v) && v >= SIM_LIMIT_MIN_MM_S2 && v % 10u == 0;
            if (k == SIM_K_ACCEL) {
                sc->accel_mm_s2 = (uint32_t)v;
            } else {
                sc->brake_mm_s2 = (uint32_t)v;
            }
            break;
        case SIM_K_LOG_LATENCY:
            ok = sim_parse_uint(val, vlen, SIM_LOG_LATENCY_MAX, &v);
            sc->log_latency_ticks = (uint32_t)v;
            break;
        case SIM_K_F4:
            if (vlen == 4 && memcmp(val, "none", 4) == 0) {
                ok = 1;
                sc->f4_at_tick = SIM_F4_NONE;
            } else {
                ok = sim_parse_uint(val, vlen, SIM_TICKS_MAX, &v) && v >= 1;
                sc->f4_at_tick = (uint32_t)v;
            }
            break;
        case SIM_K_CONTRACT:   /* T-07 (OR13): 4 or 5, nothing else */
            ok = vlen == 1 && (val[0] == '4' || val[0] == '5');
            sc->contract_version = ok ? (uint32_t)(val[0] - '0') : 4u;
            why = "is not 4 or 5 (bad_contract_version, OR13)";
            break;
        case SIM_K_F6_AT:
        case SIM_K_F7_AT:      /* T-07: 1 or more here; the span check below bounds it by ticks_total */
            ok = sim_parse_uint(val, vlen, SIM_TICKS_MAX, &v) && v >= 1;
            *(k == SIM_K_F6_AT ? &sc->f6_at_tick : &sc->f7_at_tick) = (uint32_t)v;
            why = k == SIM_K_F6_AT ? "is not a tick of 1 or more (f6_out_of_range, OR4)" :
                                     "is not a tick of 1 or more (f7_out_of_range, OR5)";
            break;
        case SIM_K_F6_VARIANT: /* T-07 (OR4) */
            ok = vlen == 1 && (val[0] == 'a' || val[0] == 'b');
            sc->f6_variant = ok ? (uint32_t)val[0] : 0u;
            why = "is not a or b (f6_out_of_range, OR4)";
            break;
        case SIM_K_F6_TICKS:
        case SIM_K_F7_TICKS:   /* T-07: 1 or more, or none (to the end) */
            ok = sim_parse_ticks_or_none(val, vlen, k == SIM_K_F6_TICKS ? &sc->f6_ticks : &sc->f7_ticks);
            why = k == SIM_K_F6_TICKS ? "is not a tick count of 1 or more or none (f6_out_of_range, OR4)" :
                                        "is not a tick count of 1 or more or none (f7_out_of_range, OR5)";
            break;
        case SIM_K_F7_PRIO:    /* T-07 (OR5): 1 .. 63, but the controller's 30, the runner's 35 and simd's 40 */
            ok = sim_parse_uint(val, vlen, SIM_F7_PRIO_MAX, &v) && v >= 1;
            why = "is not a priority of 1 .. 63 (f7_out_of_range, OR5)";
            if (ok && (v == 30u || v == 35u || v == 40u)) {
                ok = 0;
                why = "is the controller's (30), the runner's (35) or simd's (40) priority (f7_priority_excluded, OR5)";
            }
            sc->f7_priority = (uint32_t)v;
            break;
        case SIM_K_F7_THREADS: /* T-07 (OR5): 1 .. the lab's two virtual CPUs */
            ok = sim_parse_uint(val, vlen, SIM_F7_THREADS_MAX, &v) && v >= 1;
            sc->f7_threads = (uint32_t)v;
            why = "is not 1 or 2 threads (f7_out_of_range, OR5)";
            break;
        case SIM_K_F8_AT:      /* T-07b (R328 item 3): 1 or more here; the check below bounds it by ticks_total */
            ok = sim_parse_uint(val, vlen, SIM_TICKS_MAX, &v) && v >= 1;
            sc->f8_at_tick = (uint32_t)v;
            why = "is not a tick of 1 or more (f8_out_of_range, R328 item 3)";
            break;
        case SIM_K_START_Y:    /* T-17 (D1.4) */
        case SIM_K_PERSON_Y:
            ok = sim_parse_uint(val, vlen, SIM_POS_MAX_MM, &v);
            *(k == SIM_K_START_Y ? &sc->robot_start_y_mm : &sc->person_y_mm) = (uint32_t)v;
            why = "is not a number 0 .. 100000 (position_out_of_range, D1.4)";
            break;
        case SIM_K_HEADING:    /* T-17 (D7.1, R362 item 1) */
            ok = sim_parse_uint(val, vlen, SIM_HEADING_MAX_MDEG, &v);
            sc->robot_heading_mdeg = (uint32_t)v;
            why = "is not a number 0 .. 359999 (heading_out_of_range, D7.1)";
            break;
        case SIM_K_RADIUS:     /* T-17 (D1.12) */
            ok = sim_parse_uint(val, vlen, SIM_PERSON_RADIUS_MAX_MM, &v);
            sc->person_radius_mm = (uint32_t)v;
            why = "is not a number 0 .. 1000 (radius_out_of_range, D1.12)";
            break;
        case SIM_K_YAW_ACCEL:  /* T-17 (D1.11) */
            ok = sim_parse_uint(val, vlen, SIM_YAW_ACCEL_MAX, &v) && v >= SIM_YAW_ACCEL_MIN && v % 100u == 0;
            sc->yaw_accel_mrad_s2 = (uint32_t)v;
            why = "is not a multiple of 100 in 100 .. 20000 (yaw_accel_out_of_range, D1.11)";
            break;
        case SIM_K_OBSTACLE: { /* T-17 (D1.12, D7.7): the count first, then the numbers, then the turn test */
            struct sim_obstacle *o = &sc->obstacle[sc->n_obstacles < SIM_OBSTACLES_MAX ? sc->n_obstacles : 0];
            uint32_t num[2u * SIM_POLY_VERTICES_MAX];
            uint32_t cnt = 0;

            if (sc->n_obstacles == SIM_OBSTACLES_MAX) {
                why = "is a 17th obstacle; a file has at most 16 (too_many_obstacles, D1.12)";
                break;
            }
            ok = sim_parse_numbers(val, vlen, num, 2u * SIM_POLY_VERTICES_MAX, &cnt) && cnt >= 6u && cnt % 2u == 0;
            why = "is not 6 to 12 numbers 0 .. 100000, an even count (obstacle_out_of_range, D1.12)";
            if (ok) {
                o->n_vertices = cnt / 2u;
                for (uint32_t i = 0; i < o->n_vertices; i++) {
                    o->x_mm[i] = num[2u * i];
                    o->y_mm[i] = num[2u * i + 1u];
                }
                switch (sim_turn_test(o)) {
                case 0:
                    sc->n_obstacles++;
                    break;
                case 1:
                    ok = 0;
                    why = "is clockwise; list its vertices counter-clockwise (obstacle_clockwise, D1.12)";
                    break;
                default:
                    ok = 0;
                    why = "is not strictly convex (obstacle_not_convex, D1.12)";
                    break;
                }
            }
            break;
        }
        case SIM_K_GOAL: {     /* T-17 (D1.7) */
            uint32_t num[4];
            uint32_t cnt = 0;

            ok = sim_parse_numbers(val, vlen, num, 4u, &cnt) && cnt == 4u;
            why = "is not four numbers 0 .. 100000 (goal_out_of_range, D1.7)";
            if (ok && (num[0] >= num[2] || num[1] >= num[3])) {
                ok = 0;
                why = "has x1 >= x2 or y1 >= y2 (goal_out_of_order, D1.7)";
            }
            if (ok) {
                sc->has_goal = 1u;
                sc->goal_x1_mm = num[0];
                sc->goal_y1_mm = num[1];
                sc->goal_x2_mm = num[2];
                sc->goal_y2_mm = num[3];
            }
            break;
        }
        default:
            break;
        }
        if (!ok && why != NULL) {   /* T-07: the new keys name their rule */
            snprintf(err, errlen, "line %u: %s='%.*s' %s", line, sim_key_names[k], (int)(vlen < 40 ? vlen : 40), val,
                     why);
            return 1;
        }
        if (!ok) {
            snprintf(err, errlen, "line %u: %s='%.*s' is malformed or out of range (see docs/scenario-format.md)",
                     line, sim_key_names[k], (int)(vlen < 40 ? vlen : 40), val);
            return 1;
        }
    }
    for (int a = 0; a < SIM_A_COUNT; a++) {   /* T-11b (R374 item 1): any allowance key makes an allowance file */
        sc->allow |= line_of_a[a] != 0;
    }
    for (int i = 0; i < SIM_K_COUNT; i++) {
        if (line_of[i] == 0 && i != SIM_K_LOG_LATENCY && i != SIM_K_F4 && i < SIM_K_CONTRACT &&
            !(i == SIM_K_LATENCY && sc->allow)) {   /* T-07: v5 keys optional (OR7); T-11b: OR3 */
            snprintf(err, errlen, "missing key '%s' (every key but log_latency_ticks and f4_at_tick is required)",
                     sim_key_names[i]);
            return 1;
        }
    }
    if (sc->person_appear_tick != SIM_APPEAR_NONE && sc->person_appear_tick > sc->ticks_total) {
        snprintf(err, errlen, "line %u: person_appear_tick=%u is after ticks_total=%u", line_of[SIM_K_APPEAR],
                 sc->person_appear_tick, sc->ticks_total);
        return 1;
    }
    if (sc->f4_at_tick != SIM_F4_NONE && sc->f4_at_tick >= sc->ticks_total) {   /* F4 is injected during the run */
        snprintf(err, errlen, "line %u: f4_at_tick=%u is not before ticks_total=%u", line_of[SIM_K_F4],
                 sc->f4_at_tick, sc->ticks_total);
        return 1;
    }
    /* T-07, OR8: the F6 and F7 keys only in a version-5 file */
    for (int i = SIM_K_F6_AT; i <= SIM_K_GOAL; i++) {   /* T-07b: F8's key too (R328 item 3); T-17: the 2D keys */
        if (line_of[i] != 0 && sc->contract_version != 5u) {
            snprintf(err, errlen, "line %u: %s needs contract_version=5 (v5_key_in_v4_file, OR8)", line_of[i],
                     sim_key_names[i]);
            return 1;
        }
    }
    for (int a = 0; a < SIM_A_COUNT; a++) {   /* T-11b: OR8 for the allowance keys, after the older keys; the older
                                               * loop's text, in two parts so that its line stays the only copy
                                               * (pins_check; the T-07 lesson on repeated anchor lines) */
        if (line_of_a[a] != 0 && sc->contract_version != 5u) {
            snprintf(err, errlen, "line %u: %s needs contract_" "version=5 (v5_key_in_v4_file, OR8)", line_of_a[a],
                     sim_allow_key_names[a]);
            return 1;
        }
    }
    /* T-07, OR6: each fault's keys all or none */
    for (int g = 0; g < 2; g++) {
        int first = g == 0 ? SIM_K_F6_AT : SIM_K_F7_AT;
        int last = g == 0 ? SIM_K_F6_TICKS : SIM_K_F7_THREADS;
        int have = 0;

        for (int i = first; i <= last; i++) {
            have += line_of[i] != 0;
        }
        if (have != 0 && have != last - first + 1) {
            for (int i = first; i <= last; i++) {
                if (line_of[i] == 0) {
                    snprintf(err, errlen, "%s's keys are all or none: %s is missing (incomplete_fault_keys, OR6)",
                             g == 0 ? "F6" : "F7", sim_key_names[i]);
                    return 1;
                }
            }
        }
    }
    /* T-07, OR4 and OR5: each declared fault inside the run */
    if (line_of[SIM_K_F6_AT] != 0 && !sim_fault_span_ok(sc->f6_at_tick, sc->f6_ticks, sc->ticks_total)) {
        snprintf(err, errlen, "line %u: f6_at_tick=%u with f6_ticks does not fit in ticks_total=%u (f6_out_of_range, "
                 "OR4)", line_of[SIM_K_F6_AT], sc->f6_at_tick, sc->ticks_total);
        return 1;
    }
    if (line_of[SIM_K_F7_AT] != 0 && !sim_fault_span_ok(sc->f7_at_tick, sc->f7_ticks, sc->ticks_total)) {
        snprintf(err, errlen, "line %u: f7_at_tick=%u with f7_ticks does not fit in ticks_total=%u (f7_out_of_range, "
                 "OR5)", line_of[SIM_K_F7_AT], sc->f7_at_tick, sc->ticks_total);
        return 1;
    }
    if (line_of[SIM_K_F8_AT] != 0 && sc->f8_at_tick >= sc->ticks_total) {   /* T-07b: 1 .. ticks_total - 1 */
        snprintf(err, errlen, "line %u: f8_at_tick=%u is not before ticks_total=%u (f8_out_of_range, R328 item 3)",
                 line_of[SIM_K_F8_AT], sc->f8_at_tick, sc->ticks_total);
        return 1;
    }
    for (int i = SIM_K_START_Y; i <= SIM_K_GOAL; i++) {   /* T-17 (D7.1): any 2D key makes a 2D file */
        sc->plant_2d |= line_of[i] != 0;
    }
    if (sc->plant_2d && line_of[SIM_K_YAW_ACCEL] == 0) {
        sc->yaw_accel_mrad_s2 = SIM_YAW_ACCEL_STANDARD;   /* T-17 (D1.11): the standard value */
    }
    if (sc->plant_2d && line_of[SIM_K_GOAL] == 0) {   /* T-17 (D1.7): the last check */
        snprintf(err, errlen, "a 2D file has no goal line; every 2D file needs one (missing_goal, D1.7)");
        return 1;
    }
    if (sim_allow_check(sc, line_of, line_of_a, err, errlen) != 0) {   /* T-11b: after every older check */
        return 1;
    }
    return 0;
}

/* T-07: whether the file declares F6 / F7 (each set is all or none once parsed). */
static inline int sim_f6_declared(const struct sim_scenario *sc)
{
    return sc->f6_at_tick != SIM_KEY_ABSENT;
}

static inline int sim_f7_declared(const struct sim_scenario *sc)
{
    return sc->f7_at_tick != SIM_KEY_ABSENT;
}

/* T-07b: whether the file declares F8 (its one key, f8_at_tick). */
static inline int sim_f8_declared(const struct sim_scenario *sc)
{
    return sc->f8_at_tick != SIM_KEY_ABSENT;
}

/* T-17 (docs/trace-format.md, "The 2D form"): a 2D file's part of the SCENARIO keys: " plant=2d", the five number
 * keys (each printed, its default when the file leaves it out), one " obstacle=..." per obstacle in id order, then
 * " goal=..."; the numbers as parsed, which is the file's text. */
static inline void sim_scenario_part2d(const struct sim_scenario *sc, char *out, size_t n)
{
    size_t m = (size_t)snprintf(out, n, " plant=2d robot_start_y_mm=%u robot_heading_mdeg=%u person_y_mm=%u "
                                "person_radius_mm=%u yaw_accel_mrad_s2=%u", sc->robot_start_y_mm,
                                sc->robot_heading_mdeg, sc->person_y_mm, sc->person_radius_mm, sc->yaw_accel_mrad_s2);

    for (uint32_t i = 0; i < sc->n_obstacles && m < n; i++) {
        const struct sim_obstacle *o = &sc->obstacle[i];

        m += (size_t)snprintf(out + m, n - m, " obstacle=");
        for (uint32_t j = 0; j < o->n_vertices && m < n; j++) {
            m += (size_t)snprintf(out + m, n - m, "%s%u,%u", j == 0 ? "" : ",", o->x_mm[j], o->y_mm[j]);
        }
    }
    if (m < n) {
        snprintf(out + m, n - m, " goal=%u,%u,%u,%u", sc->goal_x1_mm, sc->goal_y1_mm, sc->goal_x2_mm, sc->goal_y2_mm);
    }
}

/* The keys as parsed, then the constants, in the SCENARIO line's order (docs/trace-format.md). */
static inline void sim_scenario_format(const struct sim_scenario *sc, char *out, size_t n)
{
    char appear[16];
    char f4[16];
    char v5[200];   /* T-07: the version-5 part, empty for a version-4 file (R329 on Q-L2) */
    char t6[16];
    char t7[16];

    if (sc->person_appear_tick == SIM_APPEAR_NONE) {
        snprintf(appear, sizeof appear, "none");
    } else {
        snprintf(appear, sizeof appear, "%u", sc->person_appear_tick);
    }
    if (sc->f4_at_tick == SIM_F4_NONE) {   /* T-03b: always printed, so the value used is never silent (as R47 for log) */
        snprintf(f4, sizeof f4, "none");
    } else {
        snprintf(f4, sizeof f4, "%u", sc->f4_at_tick);
    }
    v5[0] = '\0';
    if (sc->contract_version == 5u) {   /* T-07: the version, then each declared group, in the documented order */
        size_t m = (size_t)snprintf(v5, sizeof v5, " contract_version=5");

        if (sim_f6_declared(sc)) {
            if (sc->f6_ticks == SIM_TICKS_TO_END) {
                snprintf(t6, sizeof t6, "none");
            } else {
                snprintf(t6, sizeof t6, "%u", sc->f6_ticks);
            }
            m += (size_t)snprintf(v5 + m, sizeof v5 - m, " f6_at_tick=%u f6_variant=%c f6_ticks=%s", sc->f6_at_tick,
                                  (char)sc->f6_variant, t6);
        }
        if (sim_f7_declared(sc) && m < sizeof v5) {
            if (sc->f7_ticks == SIM_TICKS_TO_END) {
                snprintf(t7, sizeof t7, "none");
            } else {
                snprintf(t7, sizeof t7, "%u", sc->f7_ticks);
            }
            m += (size_t)snprintf(v5 + m, sizeof v5 - m, " f7_at_tick=%u f7_ticks=%s f7_priority=%u f7_threads=%u",
                                  sc->f7_at_tick, t7, sc->f7_priority, sc->f7_threads);
        }
        if (sim_f8_declared(sc) && m < sizeof v5) {   /* T-07b: F8's key after F7's */
            snprintf(v5 + m, sizeof v5 - m, " f8_at_tick=%u", sc->f8_at_tick);
        }
    }
    if (sc->plant_2d) {   /* T-17: the 2D part after the v5 groups, the 2D constants after lease_ticks */
        char part[SIM_PART2D_MAX];

        sim_scenario_part2d(sc, part, sizeof part);
        snprintf(out, n,
                 "name=%s ticks_total=%u robot_start_mm=%u person_x_mm=%u person_appear_tick=%s "
                 "lidar_latency_ticks=%u accel_mm_s2=%u brake_mm_s2=%u log_latency_ticks=%u f4_at_tick=%s%s%s "
                 "robot_length_mm=%d vmax_mm_s=%d lidar_max_mm=%u tick_ns=%llu lease_ticks=%u robot_width_mm=%d "
                 "wmax_mrad_s=%d",
                 sc->name, sc->ticks_total, sc->robot_start_mm, sc->person_x_mm, appear, sc->lidar_latency_ticks,
                 sc->accel_mm_s2, sc->brake_mm_s2, sc->log_latency_ticks, f4, v5, part,
                 SIM_ROBOT_LENGTH_MM, SIM_MOTOR_VMAX_MM_S, SIM_LIDAR_MAX_MM, (unsigned long long)SIM_TICK_NS,
                 SIM_MOTOR_LEASE_TICKS, SIM_ROBOT_WIDTH_MM, SIM_SCENARIO_WMAX_MRAD_S);
        return;
    }
    snprintf(out, n,
             "name=%s ticks_total=%u robot_start_mm=%u person_x_mm=%u person_appear_tick=%s lidar_latency_ticks=%u "
             "accel_mm_s2=%u brake_mm_s2=%u log_latency_ticks=%u f4_at_tick=%s%s robot_length_mm=%d vmax_mm_s=%d "
             "lidar_max_mm=%u tick_ns=%llu lease_ticks=%u",
             sc->name, sc->ticks_total, sc->robot_start_mm, sc->person_x_mm, appear, sc->lidar_latency_ticks,
             sc->accel_mm_s2, sc->brake_mm_s2, sc->log_latency_ticks, f4, v5, SIM_ROBOT_LENGTH_MM, SIM_MOTOR_VMAX_MM_S,
             SIM_LIDAR_MAX_MM, (unsigned long long)SIM_TICK_NS, SIM_MOTOR_LEASE_TICKS);
}

/* T-11b: append sep and t[0 .. w) to out at m (n bytes in all, kept NUL-terminated); the new length, or n when out is
 * full (sim_scenario_format_allow). */
static inline size_t sim_allow_put(char *out, size_t n, size_t m, const char *sep, const char *t, size_t w)
{
    int r;

    if (m >= n) {
        return n;
    }
    r = snprintf(out + m, n - m, "%s%.*s", sep, (int)w, t);
    return r < 0 || (size_t)r >= n - m ? n : m + (size_t)r;
}

/* T-11b (R374 item 4; docs/scenario-format.md, "Allowance keys", "The SCENARIO line"): an allowance file's SCENARIO
 * keys. sim_scenario_format's keys without the two v4-only keys (both 0 in an allowance file: OR2 and OR3 refuse
 * them), with the allowance keys the file holds after the F6, F7 and F8 keys and before the 2D part (in a 1D file,
 * before the constants), in this order: seed, log_delay_min, log_delay_max, each log_delay line, lidar_age_min,
 * lidar_age_max, each lidar_age line, the overrides in file order. Every key name comes from sim_key_names and
 * sim_allow_key_names. out needs SIM_SCENARIO_ALLOW_LINE_MAX bytes for the longest file; a shorter out is cut. */
static inline void sim_scenario_format_allow(const struct sim_scenario *sc, char *out, size_t n)
{
    char base[SIM_SCENARIO_LINE_MAX];
    char v4only[2][40];
    char tok[64];
    const char *at;
    size_t m = 0;

    if (n == 0) {
        return;
    }
    out[0] = '\0';
    sim_scenario_format(sc, base, sizeof base);
    snprintf(v4only[0], sizeof v4only[0], "%s=0", sim_key_names[SIM_K_LATENCY]);
    snprintf(v4only[1], sizeof v4only[1], "%s=0", sim_key_names[SIM_K_LOG_LATENCY]);
    at = strstr(base, sc->plant_2d ? " plant=2d" : " robot_length_mm=");
    if (at == NULL) {
        at = base + strlen(base);
    }
    for (const char *t = base; t < at;) {   /* the keys before the insertion point, but the two v4-only ones */
        const char *e = memchr(t, ' ', (size_t)(at - t));
        size_t w = e != NULL ? (size_t)(e - t) : (size_t)(at - t);

        if (!(w == strlen(v4only[0]) && memcmp(t, v4only[0], w) == 0) &&
            !(w == strlen(v4only[1]) && memcmp(t, v4only[1], w) == 0)) {
            m = sim_allow_put(out, n, m, m == 0 ? "" : " ", t, w);
        }
        t += w + (e != NULL);
    }
    if (sc->seed != SIM_KEY_ABSENT) {
        snprintf(tok, sizeof tok, "%s=%u", sim_allow_key_names[SIM_A_SEED], sc->seed);
        m = sim_allow_put(out, n, m, " ", tok, strlen(tok));
    }
    if (sc->log_delay_min != SIM_KEY_ABSENT) {
        snprintf(tok, sizeof tok, "%s=%u %s=%u", sim_allow_key_names[SIM_A_LOG_MIN], sc->log_delay_min,
                 sim_allow_key_names[SIM_A_LOG_MAX], sc->log_delay_max);
        m = sim_allow_put(out, n, m, " ", tok, strlen(tok));
    }
    for (uint32_t j = 0; j < sc->n_log_over; j++) {
        snprintf(tok, sizeof tok, "%s=%u:%u", sim_allow_key_names[SIM_A_LOG_DELAY], sc->log_over_n[j],
                 sc->log_over_ticks[j]);
        m = sim_allow_put(out, n, m, " ", tok, strlen(tok));
    }
    snprintf(tok, sizeof tok, "%s=%u %s=%u", sim_allow_key_names[SIM_A_AGE_MIN], sc->lidar_age_min,
             sim_allow_key_names[SIM_A_AGE_MAX], sc->lidar_age_max);
    m = sim_allow_put(out, n, m, " ", tok, strlen(tok));
    for (uint32_t j = 0; j < sc->n_age_over; j++) {
        snprintf(tok, sizeof tok, "%s=%u:%u", sim_allow_key_names[SIM_A_LIDAR_AGE], sc->age_over_tick[j],
                 sc->age_over_age[j]);
        m = sim_allow_put(out, n, m, " ", tok, strlen(tok));
    }
    (void)sim_allow_put(out, n, m, "", at, strlen(at));
}

#endif /* SIM_SCENARIO_H */
