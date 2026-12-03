/*
 * ham_conf.h (T-07b, R328 item 4, R346; docs/evidence/T-07b/stop-3-design.md section (b)): the reader of the lab's HAM
 * configuration file, target/image/ham.conf, staged as LAB_HAM_CONF. HAM itself reads no configuration file (R332);
 * the lab's own programs read this one: the runner (on an F8 row, before anything starts), ham_setup and ham_launch.
 * Portable C, standard headers only: tests/host/ham_conf_host.c drives it on the host (tests/host/test_ham_conf.py).
 *
 * The file: lines of key=value, "#" comment lines and empty lines. Every key below exactly once:
 *   ham_log=<path>          HAM's log (-f)
 *   ham_verbosity=<0..9>    HAM's -V level
 *   ham_launcher=<path>     HAM's -s program, the lab's launcher
 *   entity_prefix=<1-8 of [A-Za-z0-9]>   the HAM entity is <prefix><row label> (at most 8 + 24 = 32 characters)
 *   condition=death         the only value
 *   restart_line=<path>     the restart action's line: the controller, with no arguments
 *   rearm=no                the only value (one restart per entity)
 *   launch_records=<path>   the folder where the launcher writes its records
 * A path is absolute, of [A-Za-z0-9/._-], at most HAM_CONF_PATH_MAX bytes. Refused (ham_conf_parse returns 1 and
 * names the reason): an unknown, repeated or missing key; a line over HAM_CONF_LINE_MAX bytes; a carriage return or a
 * NUL; any other byte that is not printable ASCII; a relative path; a value longer than its field, or outside its
 * form. A value is refused, never cut (R344's F-1).
 */
#ifndef HAM_CONF_H
#define HAM_CONF_H

#include <stddef.h>
#include <stdio.h>
#include <string.h>

#define LAB_HAM_CONF "/data/crashlab/ham.conf"
#define HAM_CONF_LINE_MAX 120u          /* bytes in one line, its newline not counted */
#define HAM_CONF_PATH_MAX 63u           /* bytes in a path value */
#define HAM_CONF_PREFIX_MAX 8u          /* bytes in entity_prefix */
#define HAM_CONF_NKEYS 8

struct ham_conf {
    char ham_log[HAM_CONF_PATH_MAX + 1];
    unsigned ham_verbosity;
    char ham_launcher[HAM_CONF_PATH_MAX + 1];
    char entity_prefix[HAM_CONF_PREFIX_MAX + 1];
    char restart_line[HAM_CONF_PATH_MAX + 1];
    char launch_records[HAM_CONF_PATH_MAX + 1];
};

static const char *const ham_conf_keys[HAM_CONF_NKEYS] = {
    "ham_log", "ham_verbosity", "ham_launcher", "entity_prefix", "condition", "restart_line", "rearm", "launch_records"
};

/* 1 if v[0 .. n) is an absolute path of [A-Za-z0-9/._-]. */
static inline int ham_conf_path_ok(const char *v, size_t n)
{
    if (n < 2 || v[0] != '/') {
        return 0;
    }
    for (size_t i = 0; i < n; i++) {
        char c = v[i];

        if (!((c >= 'A' && c <= 'Z') || (c >= 'a' && c <= 'z') || (c >= '0' && c <= '9') || c == '/' || c == '.' ||
              c == '_' || c == '-')) {
            return 0;
        }
    }
    return 1;
}

/* Copy v[0 .. n) into dst (cap bytes with its NUL) when it fits: 1, or 0 (nothing cut, nothing copied). */
static inline int ham_conf_copy(char *dst, size_t cap, const char *v, size_t n)
{
    if (n + 1 > cap) {
        return 0;
    }
    memcpy(dst, v, n);
    dst[n] = '\0';
    return 1;
}

/* Read text[0 .. len) into *c. 0, or 1 with the reason in why. */
static inline int ham_conf_parse(const char *text, size_t len, struct ham_conf *c, char *why, size_t whylen)
{
    int seen[HAM_CONF_NKEYS] = { 0 };
    unsigned line = 0;

    memset(c, 0, sizeof *c);
    if (memchr(text, '\0', len) != NULL) {
        snprintf(why, whylen, "the file holds a NUL byte");
        return 1;
    }
    for (size_t at = 0; at < len;) {
        const char *l = text + at;
        const char *nl = (const char *)memchr(l, '\n', len - at);
        size_t n = nl != NULL ? (size_t)(nl - l) : len - at;
        const char *eq;
        int k = -1;

        line++;
        at += n + (nl != NULL ? 1u : 0u);
        if (n > HAM_CONF_LINE_MAX) {
            snprintf(why, whylen, "line %u is longer than %u bytes", line, HAM_CONF_LINE_MAX);
            return 1;
        }
        for (size_t i = 0; i < n; i++) {
            if (l[i] == '\r') {
                snprintf(why, whylen, "line %u holds a carriage return", line);
                return 1;
            }
            if ((unsigned char)l[i] < 0x20u || (unsigned char)l[i] > 0x7eu) {
                snprintf(why, whylen, "line %u holds a byte that is not printable ASCII", line);
                return 1;
            }
        }
        if (n == 0 || l[0] == '#') {
            continue;
        }
        eq = (const char *)memchr(l, '=', n);
        if (eq == NULL) {
            snprintf(why, whylen, "line %u is not key=value", line);
            return 1;
        }
        for (int i = 0; i < HAM_CONF_NKEYS; i++) {
            if (strlen(ham_conf_keys[i]) == (size_t)(eq - l) && memcmp(l, ham_conf_keys[i], (size_t)(eq - l)) == 0) {
                k = i;
            }
        }
        if (k < 0) {
            snprintf(why, whylen, "line %u: unknown key '%.*s'", line, (int)(eq - l), l);
            return 1;
        }
        if (seen[k]) {
            snprintf(why, whylen, "line %u: key '%s' given twice", line, ham_conf_keys[k]);
            return 1;
        }
        seen[k] = 1;
        {
            const char *v = eq + 1;
            size_t vn = n - (size_t)(eq - l) - 1;
            int ok;

            switch (k) {
            case 1:   /* ham_verbosity */
                ok = vn == 1 && v[0] >= '0' && v[0] <= '9';
                c->ham_verbosity = ok ? (unsigned)(v[0] - '0') : 0u;
                break;
            case 3:   /* entity_prefix */
                ok = vn >= 1 && ham_conf_copy(c->entity_prefix, sizeof c->entity_prefix, v, vn);
                for (size_t i = 0; ok && i < vn; i++) {
                    ok = (v[i] >= 'A' && v[i] <= 'Z') || (v[i] >= 'a' && v[i] <= 'z') || (v[i] >= '0' && v[i] <= '9');
                }
                break;
            case 4:   /* condition */
                ok = vn == 5 && memcmp(v, "death", 5) == 0;
                break;
            case 6:   /* rearm */
                ok = vn == 2 && memcmp(v, "no", 2) == 0;
                break;
            default: {   /* the four paths */
                char *dst = k == 0 ? c->ham_log : k == 2 ? c->ham_launcher : k == 5 ? c->restart_line :
                            c->launch_records;

                ok = ham_conf_path_ok(v, vn) && ham_conf_copy(dst, HAM_CONF_PATH_MAX + 1, v, vn);
                break;
            }
            }
            if (!ok) {
                snprintf(why, whylen, "line %u: %s's value is not of its form (refused, not cut)", line,
                         ham_conf_keys[k]);
                return 1;
            }
        }
    }
    for (int i = 0; i < HAM_CONF_NKEYS; i++) {
        if (!seen[i]) {
            snprintf(why, whylen, "key '%s' is missing", ham_conf_keys[i]);
            return 1;
        }
    }
    return 0;
}

#endif /* HAM_CONF_H */
