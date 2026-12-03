/*
 * Host driver for target/include/run_faults.h (T-07, card scope 6), used by tests/host/test_run_faults.py:
 *   run_faults_host argv ARG...    the runner's argv after its name: "OK" (exit 0) or "REFUSED <reason>" (exit 2)
 *   run_faults_host f7 FILE        "F7 declared=0|1 contract=N at=N ticks=N|none priority=N threads=N" (exit 0) or
 *                                  "REFUSED <reason>" (exit 2)
 *   run_faults_host f8 FILE        T-07b: "F8 declared=0|1 contract=N at=N" (exit 0) or "REFUSED <reason>" (exit 2)
 *   run_faults_host f8argv FILE ARG...  T-07b: FILE's F8 read as above, then the runner's argv after its name
 *                                  checked by rf_f8_alone: "OK" (exit 0) or "REFUSED <reason>" (exit 2)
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
    if ((argc == 3 && strcmp(argv[1], "f8") == 0) || (argc >= 3 && strcmp(argv[1], "f8argv") == 0)) {   /* T-07b */
        FILE *f = fopen(argv[2], "rb");
        static char text[65537];
        size_t n;
        struct rf_f8 s;
        char why[160];
        const char *d72;

        if (f == NULL) {
            return 64;
        }
        n = fread(text, 1, sizeof text - 1, f);
        fclose(f);
        text[n] = '\0';
        if (rf_read_f8(text, &s, why, sizeof why) != 0) {
            printf("REFUSED %s\n", why);
            return 2;
        }
        if (strcmp(argv[1], "f8") == 0) {
            printf("F8 declared=%d contract=%u at=%u\n", s.declared, s.contract, s.at_tick);
            return 0;
        }
        /* argv[2 ..]: argv[2] (the file) stands for the runner's name, as "argv" does above */
        d72 = rf_f8_alone(argc - 2, argv + 2, s.declared);
        if (d72 != NULL) {
            printf("REFUSED %s\n", d72);
            return 2;
        }
        printf("OK\n");
        return 0;
    }
    fprintf(stderr, "usage: see the header of tests/host/run_faults_host.c\n");
    return 64;
}
