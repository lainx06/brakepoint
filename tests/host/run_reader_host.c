/*
 * run_reader_host.c (T-11 step 3b; plan Q-P5 "Same reason"): the runner's reading of a scenario file on the host, as
 * target/runner/runner.c does it before anything starts, for tests/host/test_t11_reader.py. From step 3b
 * (RF_SCENARIO_CHECK): the first 16385 bytes (run_snapshot.h's run_read_head), checked by rf_scenario_check, then
 * rf_read_f7 and rf_read_f8 on the same bytes. Before step 3b (the header has no RF_SCENARIO_CHECK): the whole file
 * as hash_file read it (up to 16 MiB, NUL-ended), through rf_read_f7 and rf_read_f8 only, so the same driver shows
 * what the runner accepted before.
 * Usage: run_reader_host FILE   Prints "OK" (exit 0) or "ERR <reason>" (exit 2), the reason as the runner gives it.
 */
#define _GNU_SOURCE
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "run_faults.h"
#ifdef RF_SCENARIO_CHECK
#include "run_snapshot.h"
#endif

#define WHOLE_MAX (16u * 1024u * 1024u)   /* runner.c's MAX_FILE */

int main(int argc, char **argv)
{
    char why[300];
    char *text;
    size_t len = 0;
    struct rf_f7 f7;
    struct rf_f8 f8;

    if (argc != 2) {
        fprintf(stderr, "usage: run_reader_host FILE\n");
        return 1;
    }
#ifdef RF_SCENARIO_CHECK
    text = run_read_head(argv[1], RF_SCENARIO_V5_MAX_BYTES + 1u, &len);
    if (text == NULL) {
        printf("ERR cannot read the scenario\n");
        return 2;
    }
    if (rf_scenario_check(text, len, why, sizeof why) != 0) {
        printf("ERR %s\n", why);
        free(text);
        return 2;
    }
#else
    {
        FILE *f = fopen(argv[1], "rb");

        text = malloc(WHOLE_MAX + 1u);
        if (f == NULL || text == NULL) {
            printf("ERR cannot read the scenario\n");
            return 2;
        }
        len = fread(text, 1, WHOLE_MAX, f);
        fclose(f);
        text[len] = '\0';
    }
#endif
    if (rf_read_f7(text, &f7, why, sizeof why) != 0 || rf_read_f8(text, &f8, why, sizeof why) != 0) {
        printf("ERR %s\n", why);
        free(text);
        return 2;
    }
    free(text);
    printf("OK\n");
    return 0;
}
