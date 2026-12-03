/*
 * Host driver for target/include/ham_conf.h (T-07b M2, R346), used by tests/host/test_ham_conf.py:
 *   ham_conf_host FILE   "CONF ham_log=... ham_verbosity=N ham_launcher=... entity_prefix=... restart_line=...
 *                        launch_records=..." (exit 0) or "REFUSED <reason>" (exit 2); the whole file is read, so a
 *                        NUL byte in it reaches the parser
 */
#define _POSIX_C_SOURCE 200809L

#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "ham_conf.h"

int main(int argc, char **argv)
{
    static char buf[65536];
    struct ham_conf c;
    char why[200];
    size_t n;
    FILE *f;

    if (argc != 2) {
        fprintf(stderr, "usage: see the header of tests/host/ham_conf_host.c\n");
        return 64;
    }
    f = fopen(argv[1], "rb");
    if (f == NULL) {
        return 64;
    }
    n = fread(buf, 1, sizeof buf, f);
    fclose(f);
    if (n == sizeof buf) {
        printf("REFUSED the file is larger than the harness reads\n");
        return 2;
    }
    if (ham_conf_parse(buf, n, &c, why, sizeof why) != 0) {
        printf("REFUSED %s\n", why);
        return 2;
    }
    printf("CONF ham_log=%s ham_verbosity=%u ham_launcher=%s entity_prefix=%s restart_line=%s launch_records=%s\n",
           c.ham_log, c.ham_verbosity, c.ham_launcher, c.entity_prefix, c.restart_line, c.launch_records);
    return 0;
}
