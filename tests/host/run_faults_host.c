/*
 * Host driver for target/include/run_faults.h (T-07, card scope 6), used by tests/host/test_run_faults.py:
 *   run_faults_host argv ARG...    the runner's argv after its name: "OK" (exit 0) or "REFUSED <reason>" (exit 2)
 *   run_faults_host f7 FILE        "F7 declared=0|1 contract=N at=N ticks=N|none priority=N threads=N" (exit 0) or
 *                                  "REFUSED <reason>" (exit 2)
 */
#define _POSIX_C_SOURCE 200809L

#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "run_faults.h"

int main(int argc, char **argv)
{
    if (argc >= 2 && strcmp(argv[1], "argv") == 0) {
        /* run_faults.h reads argv[1 ..] as the runner's own words: shift by one so "argv" stands for the name */
        const char *why = rf_argv_faults(argc - 1, argv + 1);

        if (why != NULL) {
            printf("REFUSED %s\n", why);
            return 2;
        }
        printf("OK\n");
        return 0;
    }
    if (argc == 3 && strcmp(argv[1], "f7") == 0) {
        FILE *f = fopen(argv[2], "rb");
        static char buf[65537];
        size_t n;
        struct rf_f7 s;
        char why[160];

        if (f == NULL) {
            return 64;
        }
        n = fread(buf, 1, sizeof buf - 1, f);
        fclose(f);
        buf[n] = '\0';
        if (rf_read_f7(buf, &s, why, sizeof why) != 0) {
            printf("REFUSED %s\n", why);
            return 2;
        }
        if (s.ticks == RF_TICKS_TO_END) {
            printf("F7 declared=%d contract=%u at=%u ticks=none priority=%u threads=%u\n", s.declared, s.contract,
                   s.at_tick, s.priority, s.threads);
        } else {
            printf("F7 declared=%d contract=%u at=%u ticks=%u priority=%u threads=%u\n", s.declared, s.contract,
                   s.at_tick, s.ticks, s.priority, s.threads);
        }
        return 0;
    }
    fprintf(stderr, "usage: see the header of tests/host/run_faults_host.c\n");
    return 64;
}
