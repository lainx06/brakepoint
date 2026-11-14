/*
 * Host harness for target/include/lab_ktrace.h (lab_test's kernel-trace capture, the portable part; T-05), used by
 * tests/host/test_lab_ktrace.py.
 *
 *   lab_ktrace_host state SPAWNED DIED_EARLY READY STARTED STOPPED SIGNALLED EXITED EXIT_CODE BYTES HASHED
 *       prints the capture's state (kt_state)
 *   lab_ktrace_host rows FILE
 *       prints "<n>" and the rows kt_rows_parse reads from FILE, or "-1"; "listed <row>" lines follow for C6 and C9
 *   lab_ktrace_host constants
 *       prints tracelogger's path, its options and the limits
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "lab_ktrace.h"

int main(int argc, char **argv)
{
    if (argc == 12 && strcmp(argv[1], "state") == 0) {
        struct kt_facts f;

        memset(&f, 0, sizeof f);
        f.spawned = atoi(argv[2]);
        f.died_early = atoi(argv[3]);
        f.ready = atoi(argv[4]);
        f.started = atoi(argv[5]);
        f.stopped = atoi(argv[6]);
        f.signalled = atoi(argv[7]);
        f.exited = atoi(argv[8]);
        f.exit_code = atoi(argv[9]);
        f.bytes = atoll(argv[10]);
        f.hashed = atoi(argv[11]);
        printf("%s\n", kt_state(&f));
        return 0;
    }
    if (argc == 3 && strcmp(argv[1], "rows") == 0) {
        static char buf[4096];
        char rows[KT_ROWS_MAX][KT_LABEL_MAX + 1];
        FILE *fp = fopen(argv[2], "rb");
        size_t n;
        int r;

        if (fp == NULL) {
            printf("ERR cannot read %s\n", argv[2]);
            return 2;
        }
        n = fread(buf, 1, sizeof buf, fp);
        fclose(fp);
        r = kt_rows_parse(buf, n, rows);
        printf("%d", r);
        for (int i = 0; i < r; i++) {
            printf(" %s", rows[i]);
        }
        printf("\n");
        if (r > 0) {
            printf("listed C6 %d\nlisted C9 %d\n", kt_row_listed(rows, r, "C6"), kt_row_listed(rows, r, "C9"));
        }
        return 0;
    }
    if (argc == 2 && strcmp(argv[1], "constants") == 0) {
        const char *const args[] = { KT_ARGS };

        printf("logger %s\nargs", KT_LOGGER);
        for (size_t i = 0; i < sizeof args / sizeof args[0]; i++) {
            printf(" %s", args[i]);
        }
        printf("\nmax_bytes %u\nready_ms %u\nsettle_ms %u\nstart_ms %u\nflush_ms %u\nexit_ms %u\nrows_max %d\n"
               "label_max %d\n", KT_MAX_BYTES, KT_READY_MS, KT_SETTLE_MS, KT_START_MS, KT_FLUSH_MS, KT_EXIT_MS,
               KT_ROWS_MAX, KT_LABEL_MAX);
        return 0;
    }
    printf("ERR usage\n");
    return 2;
}
