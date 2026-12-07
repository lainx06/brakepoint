/*
 * run_faults.h (T-07, card scope 6; R326 item 5; R329 on Q-L6): the runner's own checks of a row's faults, before it
 * starts anything (docs/trace-format.md, "Runner section"). Portable C, standard headers only, and no simulator code:
 * the runner never includes simd's rules (tests/host/test_runner_source.py), so the scenario's F7 keys are read here
 * by a small reader of their own; simd's parser stays the grammar's judge, and it has accepted the file before the
 * runner starts the hog (simd attaches its devices only after its parse).
 *   - rf_argv_faults: spec D7.2 (a) as ruled (R253; SP-02's OR1 (b), R324): F2 and F3 cannot share a row (both act on
 *     the controller's group), and no fault is given twice. Any other second --fault is left to the runner's own
 *     refusal of a repeated argument (the runner arms at most one fault; several kinds per row are T-13's).
 *   - rf_read_f7: the scenario's contract_version and F7 keys (comment and empty lines skipped, as simd skips them). A
 *     repeated F7 key is F7 declared twice (D7.2); a value it cannot read, or a set that is not all four keys, is
 *     refused too, since the runner needs all four to run the hog.
 *   - rf_read_f8 (T-07b, R328 item 3, R346; docs/evidence/T-07b/stop-3-design.md section (b)): the scenario's F8
 *     key, f8_at_tick, read by whole key as rf_read_f7 reads F7's. The key on two lines is F8 declared twice
 *     (D7.2); a value rf_number cannot read (which includes any value over 9 digits: refused, never cut, F-1) and
 *     the key without contract_version=5 (OR8; stricter than F7's reader, simd refuses such a file anyway) are
 *     refused.
 *   - rf_f8_alone (T-07b, R328 item 3): F8 cannot share a row with F2 or F3, all three acting on the controller.
 *   - rf_scenario_check (T-11, R333 A1, R352 B1-B4): every file-level rule and every F6, F7 and F8 key rule of
 *     simd's parser, with its reason text, on the bytes the runner read; the runner runs it before rf_read_f7.
 *     T-11b step 4b (R375 T11-01): also every 2D key value rule (T-17's G2-G11), in simd's order.
 *   - rf_dev_folder (T-11 step 3c, R367, R368): a device path's folder, which the runner prints as RUN's prefix on a
 *     contract-5 run (the folder of SIM_CTL_PATH, the paths it opens; tests/host/test_t11_run_prefix.py).
 * tests/host/run_faults_host.c drives them on the host (tests/host/test_run_faults.py).
 */
#ifndef RUN_FAULTS_H
#define RUN_FAULTS_H

#include <stddef.h>
#include <stdio.h>
#include <string.h>

#define RF_TICKS_TO_END 0xFFFFFFFFu   /* f7_ticks=none (0 is no value: F7 not declared) */

struct rf_f7 {
    int declared;            /* any F7 key in the file */
    unsigned contract;       /* contract_version (4 when absent) */
    unsigned at_tick;
    unsigned ticks;          /* RF_TICKS_TO_END for none */
    unsigned priority;
    unsigned threads;
};

/* The reason argv breaks D7.2, or NULL. Only the words before "--" are the runner's own. */
static inline const char *rf_argv_faults(int argc, char *const argv[])
{
    int f2 = 0, f3 = 0, f4 = 0;

    for (int i = 1; i + 1 < argc && strcmp(argv[i], "--") != 0; i++) {
        if (strcmp(argv[i], "--fault") == 0) {
            const char *v = argv[++i];

            f2 += strcmp(v, "F2") == 0;
            f3 += strcmp(v, "F3") == 0;
            f4 += strcmp(v, "F4") == 0;
        }
    }
    if (f2 > 0 && f3 > 0) {
        return "D7.2: F2 and F3 cannot share a row (both act on the controller's group)";
    }
    if (f2 > 1) {
        return "D7.2: fault F2 given twice";
    }
    if (f3 > 1) {
        return "D7.2: fault F3 given twice";
    }
    if (f4 > 1) {
        return "D7.2: fault F4 given twice";
    }
    return NULL;
}

/* A decimal "0" or [1-9][0-9]{0,8} in s[0 .. n), into *out; 1 if it is one. */
static inline int rf_number(const char *s, size_t n, unsigned *out)
{
    unsigned v = 0;

    if (n == 0 || n > 9 || (s[0] == '0' && n > 1)) {
        return 0;
    }
    for (size_t i = 0; i < n; i++) {
        if (s[i] < '0' || s[i] > '9') {
            return 0;
        }
        v = v * 10u + (unsigned)(s[i] - '0');
    }
    *out = v;
    return 1;
}

/* Read the scenario text's contract_version and F7 keys into *f. 0, or 1 with the reason in why. */
static inline int rf_read_f7(const char *text, struct rf_f7 *f, char *why, size_t whylen)
{
    static const char *const keys[5] = { "contract_version", "f7_at_tick", "f7_ticks", "f7_priority", "f7_threads" };
    unsigned *vals[5];
    int seen[5] = { 0, 0, 0, 0, 0 };

    memset(f, 0, sizeof *f);
    f->contract = 4u;
    vals[0] = &f->contract;
    vals[1] = &f->at_tick;
    vals[2] = &f->ticks;
    vals[3] = &f->priority;
    vals[4] = &f->threads;
    for (const char *l = text; *l != '\0';) {
        const char *end = strchr(l, '\n');
        size_t n = end != NULL ? (size_t)(end - l) : strlen(l);

        if (n > 0 && l[0] != '#') {
            for (int k = 0; k < 5; k++) {
                size_t kl = strlen(keys[k]);

                if (n > kl && memcmp(l, keys[k], kl) == 0 && l[kl] == '=') {
                    const char *v = l + kl + 1;
                    size_t vn = n - kl - 1;

                    if (seen[k] && k == 0) {
                        snprintf(why, whylen, "contract_version given twice");
                        return 1;
                    }
                    if (seen[k]) {
                        snprintf(why, whylen, "D7.2: F7 declared twice (%s on two lines)", keys[k]);
                        return 1;
                    }
                    seen[k] = 1;
                    if (k == 2 && vn == 4 && memcmp(v, "none", 4) == 0) {
                        f->ticks = RF_TICKS_TO_END;
                    } else if (!rf_number(v, vn, vals[k]) || (k == 2 && *vals[k] == 0)) {
                        snprintf(why, whylen, "cannot read %s", keys[k]);
                        return 1;
                    }
                }
            }
        }
        l += n;
        if (*l == '\n') {
            l++;
        }
    }
    f->declared = seen[1] || seen[2] || seen[3] || seen[4];
    if (f->declared && !(seen[1] && seen[2] && seen[3] && seen[4])) {
        snprintf(why, whylen, "F7's keys are not all four (f7_at_tick, f7_ticks, f7_priority, f7_threads)");
        return 1;
    }
    return 0;
}

/* T-07b: the scenario's F8, as the runner reads it (rf_read_f8). */
struct rf_f8 {
    int declared;            /* f8_at_tick is in the file */
    unsigned contract;       /* contract_version (4 when absent) */
    unsigned at_tick;        /* f8_at_tick; 0 when not declared */
};

/* T-07b (R328 item 3): read the scenario text's contract_version and f8_at_tick into *f. 0, or 1 with the reason in
 * why. A key matches only whole (its "=" right after it), so a longer key is not this one. */
static inline int rf_read_f8(const char *text, struct rf_f8 *f, char *why, size_t whylen)
{
    static const char *const fkeys[2] = { "contract_version", "f8_at_tick" };
    int got[2] = { 0, 0 };

    memset(f, 0, sizeof *f);
    f->contract = 4u;
    for (const char *l = text; *l != '\0';) {
        const char *nl = strchr(l, '\n');
        size_t len = nl != NULL ? (size_t)(nl - l) : strlen(l);

        for (int k = 0; k < 2 && len > 0 && l[0] != '#'; k++) {
            size_t kl = strlen(fkeys[k]);

            if (len > kl && memcmp(l, fkeys[k], kl) == 0 && l[kl] == '=') {
                if (got[k]) {
                    snprintf(why, whylen, k == 0 ? "contract_version given twice" :
                                                   "D7.2: F8 declared twice (f8_at_tick on two lines)");
                    return 1;
                }
                got[k] = 1;
                if (!rf_number(l + kl + 1, len - kl - 1, k == 0 ? &f->contract : &f->at_tick)) {
                    snprintf(why, whylen, "cannot read %s", fkeys[k]);
                    return 1;
                }
            }
        }
        l += len;
        if (*l == '\n') {
            l++;
        }
    }
    f->declared = got[1];
    if (f->declared && f->contract != 5u) {
        snprintf(why, whylen, "f8_at_tick needs contract_version=5 (OR8)");
        return 1;
    }
    return 0;
}

/* T-07b (R328 item 3): the reason a row that declares F8 breaks D7.2 by its argv, or NULL. Only the words before
 * "--" are the runner's own. F8 with F4 is allowed (R328 item 3 makes F8 exclusive with F2 and F3 only). */
static inline const char *rf_f8_alone(int argc, char *const argv[], int f8_declared)
{
    for (int i = 1; f8_declared && i + 1 < argc && strcmp(argv[i], "--") != 0; i++) {
        if (strcmp(argv[i], "--fault") == 0) {   /* as rf_argv_faults reads them: the value is the next word */
            const char *v = argv[++i];

            if (strcmp(v, "F2") == 0 || strcmp(v, "F3") == 0) {
                return "D7.2: F8 cannot share a row with F2 or F3 (all three act on the controller)";
            }
        }
    }
    return NULL;
}

/* T-11 (plan Q-P5; R333 A1, A2; R352 B1-B4; R366): the runner's own reading of the scenario's file-level rules and
 * its F6, F7 and F8 key rules, in sim_scenario_parse's order and with its reason texts (target/include/sim_scenario.h;
 * the runner never includes simd's rules, tests/host/test_runner_source.py), with the grammar of ticks_total and
 * contract_version those rules need. rf_key_names is a copy of sim_key_names (tests/host/test_t11_reader.py compares
 * the two lists). Every other key is read by name only: a file whose only fault is in such a key's value (or in
 * person_appear_tick or f4_at_tick against ticks_total) is left to simd, which refuses it before it attaches a
 * device. RF_SCENARIO_CHECK names the check for tests/host/run_reader_host.c, which builds against the header before
 * and after T-11. T-11b step 4b (R375 T11-01): the 2D keys are no longer among the keys read by name only; their
 * value rules (T-17's G2-G11) are rf_scenario_check's cases below. */
#define RF_SCENARIO_CHECK 1
#define RF_SCENARIO_MAX_BYTES 4096u       /* sim_scenario.h's SIM_SCENARIO_MAX_BYTES */
#define RF_SCENARIO_V5_MAX_BYTES 16384u   /* SIM_SCENARIO_V5_MAX_BYTES (D7.4 (a)) */
#define RF_LINE_MAX 120u                  /* SIM_LINE_MAX (OR12) */
#define RF_TICKS_MAX 60000u               /* SIM_TICKS_MAX */
#define RF_F7_PRIO_MAX 63u                /* SIM_F7_PRIO_MAX (OR5) */
#define RF_F7_THREADS_MAX 2u              /* SIM_F7_THREADS_MAX (OR5) */
#define RF_SPAN_TO_END 0xFFFFFFFEu        /* SIM_TICKS_TO_END: f6_ticks=none or f7_ticks=none */

enum rf_key {
    RF_K_NAME, RF_K_TICKS, RF_K_START, RF_K_PERSON_X, RF_K_APPEAR, RF_K_LATENCY, RF_K_ACCEL, RF_K_BRAKE,
    RF_K_LOG_LATENCY, RF_K_F4,
    RF_K_CONTRACT, RF_K_F6_AT, RF_K_F6_VARIANT, RF_K_F6_TICKS,
    RF_K_F7_AT, RF_K_F7_TICKS, RF_K_F7_PRIO, RF_K_F7_THREADS,
    RF_K_F8_AT,
    RF_K_START_Y, RF_K_HEADING, RF_K_PERSON_Y, RF_K_RADIUS, RF_K_YAW_ACCEL, RF_K_OBSTACLE, RF_K_GOAL,
    RF_K_COUNT
};

static const char *const rf_key_names[RF_K_COUNT] = {
    "name", "ticks_total", "robot_start_mm", "person_x_mm", "person_appear_tick", "lidar_latency_ticks",
    "accel_mm_s2", "brake_mm_s2", "log_latency_ticks", "f4_at_tick",
    "contract_version", "f6_at_tick", "f6_variant", "f6_ticks", "f7_at_tick", "f7_ticks", "f7_priority", "f7_threads",
    "f8_at_tick",
    "robot_start_y_mm", "robot_heading_mdeg", "person_y_mm", "person_radius_mm", "yaw_accel_mrad_s2", "obstacle", "goal"
};

/* sim_parse_uint's grammar: decimal "0" or [1-9][0-9]* in s[0 .. n), 10 digits at most, at most max. */
static inline int rf_uint(const char *s, size_t n, unsigned max, unsigned *out)
{
    unsigned long long v = 0;

    if (n == 0 || n > 10 || (s[0] == '0' && n > 1)) {
        return 0;
    }
    for (size_t i = 0; i < n; i++) {
        if (s[i] < '0' || s[i] > '9') {
            return 0;
        }
        v = v * 10u + (unsigned long long)(s[i] - '0');
    }
    if (v > max) {
        return 0;
    }
    *out = (unsigned)v;
    return 1;
}

/* sim_parse_ticks_or_none's grammar: 1 .. RF_TICKS_MAX, or none (RF_SPAN_TO_END). */
static inline int rf_ticks_or_none(const char *s, size_t n, unsigned *out)
{
    if (n == 4 && memcmp(s, "none", 4) == 0) {
        *out = RF_SPAN_TO_END;
        return 1;
    }
    return rf_uint(s, n, RF_TICKS_MAX, out) && *out >= 1u;
}

/* sim_fault_span_ok: at 1 .. total - 1; ticks (a number) at most total and at + ticks at most total. */
static inline int rf_span_ok(unsigned at, unsigned ticks, unsigned total)
{
    if (at < 1u || at >= total) {
        return 0;
    }
    return ticks == RF_SPAN_TO_END || (ticks <= total && (unsigned long long)at + ticks <= total);
}

/* sim_scenario_has_line: 1 when a line of buf[0 .. len) is exactly want. */
static inline int rf_has_line(const char *buf, size_t len, const char *want)
{
    size_t w = strlen(want), pos = 0;

    while (pos < len) {
        const char *nl = (const char *)memchr(buf + pos, '\n', len - pos);
        size_t end = nl != NULL ? (size_t)(nl - buf) : len;

        if (end - pos == w && memcmp(buf + pos, want, w) == 0) {
            return 1;
        }
        pos = end + 1;
    }
    return 0;
}

/* T-11b (R373 item 3, R374; docs/scenario-format.md, "Allowance keys"): the allowance keys, read as sim_scenario.h
 * reads them (sim_allow_key_names, sim_allow_line, sim_allow_check) with the same reasons, and apart from rf_key so
 * that every older line stays as it is. rf_allow_key_names is a copy of sim_allow_key_names
 * (tests/host/test_t11b_grammar.py compares the two lists and the two enums). */
#define RF_SEED_MAX 999999999u            /* SIM_SEED_MAX (D7.3 (a)) */
#define RF_LOG_DELAY_MAX 100u             /* SIM_LOG_DELAY_MAX */
#define RF_LIDAR_AGE_MAX 50u              /* SIM_LIDAR_AGE_MAX */
#define RF_OVERRIDES_MAX 256u             /* SIM_OVERRIDES_MAX (D7.7 (a)) */
#define RF_OVERRIDE_INDEX_MAX 999999999u  /* SIM_OVERRIDE_INDEX_MAX (OR11) */

enum rf_allow_key {
    RF_A_SEED, RF_A_LOG_MIN, RF_A_LOG_MAX, RF_A_LOG_DELAY, RF_A_AGE_MIN, RF_A_AGE_MAX, RF_A_LIDAR_AGE,
    RF_A_COUNT
};

static const char *const rf_allow_key_names[RF_A_COUNT] = {
    "seed", "log_delay_min", "log_delay_max", "log_delay", "lidar_age_min", "lidar_age_max", "lidar_age"
};

/* What the runner keeps of the allowance keys while it reads (the overrides' indexes, for OR10 and OR11). */
struct rf_allow {
    unsigned line_of[RF_A_COUNT];
    unsigned val[RF_A_COUNT];             /* seed and the four bounds (the override keys' entries unused) */
    unsigned n_log, log_n[RF_OVERRIDES_MAX];
    unsigned n_age, age_tick[RF_OVERRIDES_MAX], age_age[RF_OVERRIDES_MAX], age_line[RF_OVERRIDES_MAX];
};

/* The allowance key named by l[0 .. klen), or -1. */
static inline int rf_allow_key(const char *l, size_t klen)
{
    for (int a = 0; a < RF_A_COUNT; a++) {
        if (strlen(rf_allow_key_names[a]) == klen && memcmp(rf_allow_key_names[a], l, klen) == 0) {
            return a;
        }
    }
    return -1;
}

/* sim_allow_line's rules and reasons for one allowance key's line. 0, or 1 with the reason in err. */
static inline int rf_allow_line(struct rf_allow *al, int a, const char *val, size_t vlen, unsigned line, char *err,
                                size_t errlen)
{
    unsigned v = 0;
    int ok = 0;
    const char *why = "";

    if (al->line_of[a] != 0 && a != RF_A_LOG_DELAY && a != RF_A_LIDAR_AGE) {
        snprintf(err, errlen, "line %u: duplicate key '%s' (first on line %u)", line, rf_allow_key_names[a],
                 al->line_of[a]);
        return 1;
    }
    if (al->line_of[a] == 0) {
        al->line_of[a] = line;
    }
    if (a == RF_A_SEED) {
        ok = rf_uint(val, vlen, RF_SEED_MAX, &al->val[a]);
        why = "is not a number 0 .. 999999999 (seed_out_of_range, D7.3)";
    } else if (a == RF_A_LOG_MIN || a == RF_A_LOG_MAX) {
        ok = rf_uint(val, vlen, RF_LOG_DELAY_MAX, &al->val[a]);
        why = "is not a number 0 .. 100 (log_delay_out_of_range, D7.4)";
    } else if (a == RF_A_AGE_MIN || a == RF_A_AGE_MAX) {
        ok = rf_uint(val, vlen, RF_LIDAR_AGE_MAX, &al->val[a]);
        why = "is not a number 0 .. 50 (lidar_age_out_of_range, D7.4)";
    } else {   /* RF_A_LOG_DELAY, RF_A_LIDAR_AGE: <index>:<value> */
        int lg = a == RF_A_LOG_DELAY;
        unsigned *cnt = lg ? &al->n_log : &al->n_age;
        unsigned *idx = lg ? al->log_n : al->age_tick;
        const char *colon = (const char *)memchr(val, ':', vlen);
        unsigned i = 0;

        if (*cnt == RF_OVERRIDES_MAX) {
            why = "is a 257th override line of its key; a file has at most 256 (too_many_overrides, D7.7)";
        } else {
            ok = colon != NULL && rf_uint(val, (size_t)(colon - val), RF_OVERRIDE_INDEX_MAX, &i) && (!lg || i >= 1u) &&
                 rf_uint(colon + 1, vlen - (size_t)(colon - val) - 1u, lg ? RF_LOG_DELAY_MAX : RF_LIDAR_AGE_MAX, &v);
            why = lg ? "is not <n>:<ticks>, n 1 .. 999999999, ticks 0 .. 100 (log_delay_out_of_range, D7.4, OR11)" :
                       "is not <tick>:<age>, tick a number, age 0 .. 50 (lidar_age_out_of_range, D7.4, OR11)";
            for (unsigned j = 0; ok && j < *cnt; j++) {
                if (idx[j] == i) {
                    ok = 0;
                    why = lg ? "repeats an earlier line's n (duplicate_override, OR10)" :
                               "repeats an earlier line's tick (duplicate_override, OR10)";
                }
            }
            if (ok) {
                idx[*cnt] = i;
                if (!lg) {
                    al->age_age[*cnt] = v;
                    al->age_line[*cnt] = line;
                }
                (*cnt)++;
            }
        }
    }
    if (!ok) {
        snprintf(err, errlen, "line %u: %s='%.*s' %s", line, rf_allow_key_names[a], (int)(vlen < 40 ? vlen : 40), val,
                 why);
        return 1;
    }
    return 0;
}

/* sim_allow_check's rules and reasons, in its order (line_of: the older keys' first lines). 0, or 1 with the reason
 * in err. A file with no allowance key passes. */
static inline int rf_allow_check(const struct rf_allow *al, const unsigned *line_of, unsigned ticks_total, char *err,
                                 size_t errlen)
{
    static const int pair[2][2] = { { RF_A_LOG_MIN, RF_A_LOG_MAX }, { RF_A_AGE_MIN, RF_A_AGE_MAX } };
    int allow = 0;

    for (int a = 0; a < RF_A_COUNT; a++) {
        allow |= al->line_of[a] != 0;
    }
    if (!allow) {
        return 0;
    }
    if (line_of[RF_K_LOG_LATENCY] != 0) {
        snprintf(err, errlen, "line %u: log_latency_ticks is v4-only; an allowance file gives the log_delay keys "
                 "(v4_key_in_v5_file, OR2)", line_of[RF_K_LOG_LATENCY]);
        return 1;
    }
    if (line_of[RF_K_LATENCY] != 0) {
        snprintf(err, errlen, "line %u: lidar_latency_ticks is v4-only; an allowance file gives lidar_age_min and "
                 "lidar_age_max (v4_key_in_v5_file, OR3)", line_of[RF_K_LATENCY]);
        return 1;
    }
    if (al->line_of[RF_A_AGE_MIN] == 0 && al->line_of[RF_A_AGE_MAX] == 0) {
        snprintf(err, errlen, "an allowance file has neither lidar_age_min nor lidar_age_max; it needs both "
                 "(missing_lidar_age, OR3)");
        return 1;
    }
    for (int p = 0; p < 2; p++) {
        int has_lo = al->line_of[pair[p][0]] != 0, has_hi = al->line_of[pair[p][1]] != 0;

        if (has_lo != has_hi) {
            int with = has_lo ? pair[p][0] : pair[p][1];

            snprintf(err, errlen, "line %u: %s without %s (unpaired_bound, OR9)", al->line_of[with],
                     rf_allow_key_names[with], rf_allow_key_names[has_lo ? pair[p][1] : pair[p][0]]);
            return 1;
        }
    }
    for (int p = 0; p < 2; p++) {
        if (al->line_of[pair[p][0]] != 0 && al->val[pair[p][0]] > al->val[pair[p][1]]) {
            snprintf(err, errlen, "line %u: %s=%u is over %s=%u (bounds_reversed, OR9)", al->line_of[pair[p][0]],
                     rf_allow_key_names[pair[p][0]], al->val[pair[p][0]], rf_allow_key_names[pair[p][1]],
                     al->val[pair[p][1]]);
            return 1;
        }
    }
    for (unsigned j = 0; j < al->n_age; j++) {
        if (al->age_tick[j] > ticks_total) {
            snprintf(err, errlen, "line %u: lidar_age=%u:%u is a tick after ticks_total=%u (lidar_age_out_of_range, "
                     "OR11)", al->age_line[j], al->age_tick[j], al->age_age[j], ticks_total);
            return 1;
        }
    }
    if (al->line_of[RF_A_SEED] == 0 &&
        ((al->line_of[RF_A_LOG_MIN] != 0 && al->val[RF_A_LOG_MIN] != al->val[RF_A_LOG_MAX]) ||
         al->val[RF_A_AGE_MIN] != al->val[RF_A_AGE_MAX])) {
        snprintf(err, errlen, "a pair of bounds differs and the file has no seed line (missing_seed, D7.3)");
        return 1;
    }
    return 0;
}

/* T-11b step 4b (R375 T11-01): the 2D keys' value rules, as sim_scenario.h states them (T-17's G2-G11), written here
 * (the runner never includes simd's rules); the limits are sim_scenario.h's. */
#define RF_POS_MAX_MM 100000u           /* SIM_POS_MAX_MM (D1.4) */
#define RF_HEADING_MAX_MDEG 359999u     /* SIM_HEADING_MAX_MDEG (D7.1) */
#define RF_RADIUS_MAX_MM 1000u          /* SIM_PERSON_RADIUS_MAX_MM (D1.12) */
#define RF_YAW_ACCEL_MIN 100u           /* SIM_YAW_ACCEL_MIN (D1.11) */
#define RF_YAW_ACCEL_MAX 20000u         /* SIM_YAW_ACCEL_MAX */
#define RF_OBSTACLES_MAX 16u            /* SIM_OBSTACLES_MAX (D1.12, D7.7) */
#define RF_POLY_VERTICES_MAX 6u         /* SIM_POLY_VERTICES_MAX */

/* sim_parse_numbers' grammar: numbers 0 .. RF_POS_MAX_MM separated by commas, at most cap of them, into out. 1 with
 * their count in *count, or 0 (an empty field, a trailing comma or one number too many). */
static inline int rf_numbers(const char *s, size_t n, unsigned *out, unsigned cap, unsigned *count)
{
    size_t at = 0;

    *count = 0;
    for (;;) {
        size_t from = at;

        while (at < n && s[at] != ',') {
            at++;
        }
        if (*count == cap || !rf_uint(s + from, at - from, RF_POS_MAX_MM, &out[*count])) {
            return 0;
        }
        (*count)++;
        if (at == n) {
            return 1;
        }
        at++;   /* past the comma */
    }
}

/* sim_turn_test's rule (docs/scenario-format.md, "Keys new in v5", the turn test) on nv vertices xy[2i], xy[2i + 1]:
 * for each edge j and each vertex i off it, cross(j, i) in long long. 0 when every one is above 0 (convex and
 * counter-clockwise), 1 when every one is below 0 (clockwise), else 2 (not strictly convex). */
static inline int rf_turn(const unsigned *xy, unsigned nv)
{
    int above = 0, below = 0, on = 0;

    for (unsigned j = 0; j < nv; j++) {
        unsigned k = (j + 1u) % nv;
        long long ex = (long long)xy[2u * k] - (long long)xy[2u * j];
        long long ey = (long long)xy[2u * k + 1u] - (long long)xy[2u * j + 1u];

        for (unsigned i = 0; i < nv; i++) {
            if (i == j || i == k) {
                continue;
            }
            long long cross = ex * ((long long)xy[2u * i + 1u] - (long long)xy[2u * j + 1u]) -
                              ey * ((long long)xy[2u * i] - (long long)xy[2u * j]);

            above |= cross > 0;
            below |= cross < 0;
            on |= cross == 0;
        }
    }
    if (above && !below && !on) {
        return 0;
    }
    return below && !above && !on ? 1 : 2;
}

/* The check of buf[0 .. len) (the bytes the runner read; a NUL byte is a byte like any other). 0, or 1 with
 * sim_scenario_parse's reason for the same file in err. */
static inline int rf_scenario_check(const char *buf, size_t len, char *err, size_t errlen)
{
    unsigned line_of[RF_K_COUNT];
    unsigned ticks_total = 0, contract = 4u, f6_at = 0, f6_ticks = 0, f7_at = 0, f7_ticks = 0, f8_at = 0;
    int plant_2d = 0;
    size_t pos = 0;
    unsigned line = 0;
    struct rf_allow al;   /* T-11b */
    int allow = 0;
    unsigned n_obstacles = 0;   /* T-11b step 4b: G2 */

    memset(line_of, 0, sizeof line_of);
    memset(&al, 0, sizeof al);
    if (len == 0) {
        snprintf(err, errlen, "the file is empty");
        return 1;
    }
    if (len > RF_SCENARIO_V5_MAX_BYTES) {
        snprintf(err, errlen, "the file is over %u bytes", RF_SCENARIO_V5_MAX_BYTES);
        return 1;
    }
    if (len > RF_SCENARIO_MAX_BYTES && !rf_has_line(buf, len, "contract_version=5")) {
        snprintf(err, errlen, "the file is over %u bytes", RF_SCENARIO_MAX_BYTES);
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
        if (n > RF_LINE_MAX) {
            snprintf(err, errlen, "line %u: longer than %u characters", line, RF_LINE_MAX);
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

        for (int i = 0; i < RF_K_COUNT; i++) {
            if (strlen(rf_key_names[i]) == klen && memcmp(rf_key_names[i], l, klen) == 0) {
                k = i;
            }
        }
        if (k < 0 && rf_allow_key(l, klen) >= 0) {   /* T-11b: an allowance key, by its own rules */
            if (rf_allow_line(&al, rf_allow_key(l, klen), val, vlen, line, err, errlen) != 0) {
                return 1;
            }
            continue;
        }
        if (k < 0) {
            snprintf(err, errlen, "line %u: unknown key '%.*s'", line, (int)(klen < 40 ? klen : 40), l);
            return 1;
        }
        if (line_of[k] != 0 && k != RF_K_OBSTACLE) {   /* obstacle is the one key that repeats (D7.7) */
            snprintf(err, errlen, "line %u: duplicate key '%s' (first on line %u)", line, rf_key_names[k], line_of[k]);
            return 1;
        }
        if (line_of[k] == 0) {
            line_of[k] = line;
        }
        int ok = 1;
        unsigned v = 0;
        const char *why = NULL;

        switch (k) {
        case RF_K_TICKS:
            ok = rf_uint(val, vlen, RF_TICKS_MAX, &ticks_total) && ticks_total >= 1u;
            break;
        case RF_K_CONTRACT:
            ok = vlen == 1 && (val[0] == '4' || val[0] == '5');
            contract = ok ? (unsigned)(val[0] - '0') : 4u;
            why = "is not 4 or 5 (bad_contract_version, OR13)";
            break;
        case RF_K_F6_AT:
        case RF_K_F7_AT:
            ok = rf_uint(val, vlen, RF_TICKS_MAX, &v) && v >= 1u;
            *(k == RF_K_F6_AT ? &f6_at : &f7_at) = v;
            why = k == RF_K_F6_AT ? "is not a tick of 1 or more (f6_out_of_range, OR4)" :
                                    "is not a tick of 1 or more (f7_out_of_range, OR5)";
            break;
        case RF_K_F6_VARIANT:
            ok = vlen == 1 && (val[0] == 'a' || val[0] == 'b');
            why = "is not a or b (f6_out_of_range, OR4)";
            break;
        case RF_K_F6_TICKS:
        case RF_K_F7_TICKS:
            ok = rf_ticks_or_none(val, vlen, k == RF_K_F6_TICKS ? &f6_ticks : &f7_ticks);
            why = k == RF_K_F6_TICKS ? "is not a tick count of 1 or more or none (f6_out_of_range, OR4)" :
                                       "is not a tick count of 1 or more or none (f7_out_of_range, OR5)";
            break;
        case RF_K_F7_PRIO:
            ok = rf_uint(val, vlen, RF_F7_PRIO_MAX, &v) && v >= 1u;
            why = "is not a priority of 1 .. 63 (f7_out_of_range, OR5)";
            if (ok && (v == 30u || v == 35u || v == 40u)) {
                ok = 0;
                why = "is the controller's (30), the runner's (35) or simd's (40) priority (f7_priority_excluded, OR5)";
            }
            break;
        case RF_K_F7_THREADS:
            ok = rf_uint(val, vlen, RF_F7_THREADS_MAX, &v) && v >= 1u;
            why = "is not 1 or 2 threads (f7_out_of_range, OR5)";
            break;
        case RF_K_F8_AT:
            ok = rf_uint(val, vlen, RF_TICKS_MAX, &f8_at) && f8_at >= 1u;
            why = "is not a tick of 1 or more (f8_out_of_range, R328 item 3)";
            break;
        case RF_K_START_Y:   /* T-11b step 4b (R375 T11-01): T-17's G3 */
        case RF_K_PERSON_Y:
            ok = rf_uint(val, vlen, RF_POS_MAX_MM, &v);
            why = "is not a number 0 .. 100000 (position_out_of_range, D1.4)";
            break;
        case RF_K_HEADING:   /* G4 */
            ok = rf_uint(val, vlen, RF_HEADING_MAX_MDEG, &v);
            why = "is not a number 0 .. 359999 (heading_out_of_range, D7.1)";
            break;
        case RF_K_RADIUS:   /* G5 */
            ok = rf_uint(val, vlen, RF_RADIUS_MAX_MM, &v);
            why = "is not a number 0 .. 1000 (radius_out_of_range, D1.12)";
            break;
        case RF_K_YAW_ACCEL:   /* G6 */
            ok = rf_uint(val, vlen, RF_YAW_ACCEL_MAX, &v) && v >= RF_YAW_ACCEL_MIN && v % 100u == 0;
            why = "is not a multiple of 100 in 100 .. 20000 (yaw_accel_out_of_range, D1.11)";
            break;
        case RF_K_OBSTACLE: {   /* G2 first, then G7, then G8 and G9 (simd's order) */
            unsigned xy[2u * RF_POLY_VERTICES_MAX];
            unsigned cnt = 0;

            if (n_obstacles == RF_OBSTACLES_MAX) {
                ok = 0;
                why = "is a 17th obstacle; a file has at most 16 (too_many_obstacles, D1.12)";
                break;
            }
            ok = rf_numbers(val, vlen, xy, 2u * RF_POLY_VERTICES_MAX, &cnt) && cnt >= 6u && cnt % 2u == 0;
            why = "is not 6 to 12 numbers 0 .. 100000, an even count (obstacle_out_of_range, D1.12)";
            if (ok) {
                int turn = rf_turn(xy, cnt / 2u);

                if (turn == 1) {
                    ok = 0;
                    why = "is clockwise; list its vertices counter-clockwise (obstacle_clockwise, D1.12)";
                } else if (turn == 2) {
                    ok = 0;
                    why = "is not strictly convex (obstacle_not_convex, D1.12)";
                } else {
                    n_obstacles++;
                }
            }
            break;
        }
        case RF_K_GOAL: {   /* G10, then G11 */
            unsigned box[4];
            unsigned cnt = 0;

            ok = rf_numbers(val, vlen, box, 4u, &cnt) && cnt == 4u;
            why = "is not four numbers 0 .. 100000 (goal_out_of_range, D1.7)";
            if (ok && (box[0] >= box[2] || box[1] >= box[3])) {
                ok = 0;
                why = "has x1 >= x2 or y1 >= y2 (goal_out_of_order, D1.7)";
            }
            break;
        }
        default:   /* read by name only: simd's parser judges the value */
            break;
        }
        if (!ok && why != NULL) {
            snprintf(err, errlen, "line %u: %s='%.*s' %s", line, rf_key_names[k], (int)(vlen < 40 ? vlen : 40), val,
                     why);
            return 1;
        }
        if (!ok) {
            snprintf(err, errlen, "line %u: %s='%.*s' is malformed or out of range (see docs/scenario-format.md)",
                     line, rf_key_names[k], (int)(vlen < 40 ? vlen : 40), val);
            return 1;
        }
    }
    for (int a = 0; a < RF_A_COUNT; a++) {   /* T-11b (R374 item 1): any allowance key makes an allowance file */
        allow |= al.line_of[a] != 0;
    }
    for (int i = 0; i < RF_K_COUNT; i++) {
        if (line_of[i] == 0 && i != RF_K_LOG_LATENCY && i != RF_K_F4 && i < RF_K_CONTRACT &&
            !(i == RF_K_LATENCY && allow)) {   /* T-11b: OR3 */
            snprintf(err, errlen, "missing key '%s' (every key but log_latency_ticks and f4_at_tick is required)",
                     rf_key_names[i]);
            return 1;
        }
    }
    for (int i = RF_K_F6_AT; i <= RF_K_GOAL; i++) {   /* OR8 */
        if (line_of[i] != 0 && contract != 5u) {
            snprintf(err, errlen, "line %u: %s needs contract_version=5 (v5_key_in_v4_file, OR8)", line_of[i],
                     rf_key_names[i]);
            return 1;
        }
    }
    for (int a = 0; a < RF_A_COUNT; a++) {   /* T-11b: OR8 for the allowance keys, after the older keys; the older
                                              * loop's text, in two parts so that its line stays the only copy
                                              * (pins_check; the T-07 lesson on repeated anchor lines) */
        if (al.line_of[a] != 0 && contract != 5u) {
            snprintf(err, errlen, "line %u: %s needs contract_" "version=5 (v5_key_in_v4_file, OR8)", al.line_of[a],
                     rf_allow_key_names[a]);
            return 1;
        }
    }
    for (int g = 0; g < 2; g++) {   /* OR6 */
        int first = g == 0 ? RF_K_F6_AT : RF_K_F7_AT;
        int last = g == 0 ? RF_K_F6_TICKS : RF_K_F7_THREADS;
        int have = 0;

        for (int i = first; i <= last; i++) {
            have += line_of[i] != 0;
        }
        if (have != 0 && have != last - first + 1) {
            for (int i = first; i <= last; i++) {
                if (line_of[i] == 0) {
                    snprintf(err, errlen, "%s's keys are all or none: %s is missing (incomplete_fault_keys, OR6)",
                             g == 0 ? "F6" : "F7", rf_key_names[i]);
                    return 1;
                }
            }
        }
    }
    if (line_of[RF_K_F6_AT] != 0 && !rf_span_ok(f6_at, f6_ticks, ticks_total)) {   /* OR4 */
        snprintf(err, errlen, "line %u: f6_at_tick=%u with f6_ticks does not fit in ticks_total=%u (f6_out_of_range, "
                 "OR4)", line_of[RF_K_F6_AT], f6_at, ticks_total);
        return 1;
    }
    if (line_of[RF_K_F7_AT] != 0 && !rf_span_ok(f7_at, f7_ticks, ticks_total)) {   /* OR5 */
        snprintf(err, errlen, "line %u: f7_at_tick=%u with f7_ticks does not fit in ticks_total=%u (f7_out_of_range, "
                 "OR5)", line_of[RF_K_F7_AT], f7_at, ticks_total);
        return 1;
    }
    if (line_of[RF_K_F8_AT] != 0 && f8_at >= ticks_total) {   /* R328 item 3: 1 .. ticks_total - 1 */
        snprintf(err, errlen, "line %u: f8_at_tick=%u is not before ticks_total=%u (f8_out_of_range, R328 item 3)",
                 line_of[RF_K_F8_AT], f8_at, ticks_total);
        return 1;
    }
    for (int i = RF_K_START_Y; i <= RF_K_GOAL; i++) {   /* D7.1: any 2D key makes a 2D file */
        plant_2d |= line_of[i] != 0;
    }
    if (plant_2d && line_of[RF_K_GOAL] == 0) {   /* D1.7 */
        snprintf(err, errlen, "a 2D file has no goal line; every 2D file needs one (missing_goal, D1.7)");
        return 1;
    }
    if (rf_allow_check(&al, line_of, ticks_total, err, errlen) != 0) {   /* T-11b: after every older check */
        return 1;
    }
    return 0;
}

/* T-11 step 3c (R367, R368): the folder of a device path, its text before the last '/', into out as a string. 0, or
 * -1 with nothing written when the path has no '/', the folder would be empty, or it does not fit in outlen bytes. */
static inline int rf_dev_folder(const char *path, char *out, size_t outlen)
{
    const char *slash = strrchr(path, '/');
    size_t n;

    if (slash == NULL || slash == path) {
        return -1;
    }
    n = (size_t)(slash - path);
    if (n + 1u > outlen) {
        return -1;
    }
    memcpy(out, path, n);
    out[n] = '\0';
    return 0;
}

#endif /* RUN_FAULTS_H */
