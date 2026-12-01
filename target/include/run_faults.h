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
 * tests/host/run_faults_host.c drives both on the host (tests/host/test_run_faults.py).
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

#endif /* RUN_FAULTS_H */
