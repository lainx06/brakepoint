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

#endif /* RUN_FAULTS_H */
