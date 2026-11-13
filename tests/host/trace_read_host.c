/*
 * Host harness for target/include/sim_trace_read.h (sim_test's trace and expect readers), used by
 * tests/host/test_fixtures.py.
 *
 *   trace_read_host trace FILE LABEL   "OK rows=.. events=.. stalls=.. contacts=.. contact_tick=.. max_lateness=..
 *                                      logs=.. faults=.." then the plant text, a line "--", the accept log, a line
 *                                      "--", one line per parsed LOG and FAULT (T-03a) (exit 0); or "ERR why" (2)
 *   trace_read_host expect FILE        one line per parsed entry (exit 0), or "ERR" (2)
 */
#define _POSIX_C_SOURCE 200809L

#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "sim_trace_read.h"

static char *slurp(const char *path, size_t *len)
{
    FILE *f = fopen(path, "rb");
    char *buf;
    long n;

    if (f == NULL || fseek(f, 0, SEEK_END) != 0 || (n = ftell(f)) < 0 || fseek(f, 0, SEEK_SET) != 0) {
        exit(3);
    }
    buf = malloc((size_t)n + 1);
    if (buf == NULL || fread(buf, 1, (size_t)n, f) != (size_t)n) {
        exit(3);
    }
    fclose(f);
    buf[n] = '\0';
    *len = (size_t)n;
    return buf;
}

int main(int argc, char **argv)
{
    size_t len;

    if (argc == 4 && strcmp(argv[1], "trace") == 0) {
        static struct trace t;
        char why[200];
        char *buf = slurp(argv[2], &len);

        if (trace_parse(buf, len, argv[3], &t, why, sizeof why) != 0) {
            printf("ERR %s\n", why);
            return 2;
        }
        printf("OK rows=%zu events=%zu stalls=%zu contacts=%zu contact_tick=%llu max_lateness=%lld logs=%zu "
               "faults=%zu\n", t.nrows, t.nevs, t.nstall, t.ncontact, (unsigned long long)t.contact_tick,
               t.max_lateness, t.nlogs, t.nfaults);
        fputs(t.plant ? t.plant : "", stdout);
        printf("--\n");
        fputs(t.alog ? t.alog : "", stdout);
        printf("--\n");
        for (size_t i = 0; i < t.nlogs; i++) {
            printf("log %llu %u %s %lld\n", (unsigned long long)t.logs[i].tick, t.logs[i].bytes, t.logs[i].outcome,
                   t.logs[i].done);
        }
        for (size_t i = 0; i < t.nfaults; i++) {
            printf("fault %llu F%d %lld %d\n", (unsigned long long)t.faults[i].tick, t.faults[i].kind,
                   t.faults[i].value, t.faults[i].sent);
        }
        return 0;
    }
    if (argc == 3 && strcmp(argv[1], "expect") == 0) {
        static struct expect e;
        char *buf = slurp(argv[2], &len);

        if (expect_parse(buf, &e) != 0) {
            printf("ERR\n");
            return 2;
        }
        for (size_t i = 0; i < e.n; i++) {
            printf("TICK %llu %lld %lld %s\n", e.tick[i], e.x[i], e.vel[i], e.state[i]);
        }
        for (size_t i = 0; i < e.nr; i++) {
            printf("RANGE %llu %u\n", e.rtick[i], e.range[i]);
        }
        if (e.contact >= 0) {
            printf("CONTACT %lld\n", e.contact);
        }
        return 0;
    }
    fprintf(stderr, "usage: see tests/host/trace_read_host.c\n");
    return 64;
}
