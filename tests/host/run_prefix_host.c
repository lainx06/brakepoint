/*
 * run_prefix_host.c (T-11 step 3c; R367, R368): drives rf_dev_folder (target/include/run_faults.h) on the host for
 * tests/host/test_t11_run_prefix.py.
 *   run_prefix_host            "CTL <rc> <folder of SIM_CTL_PATH or ->" and "DEV <SIM_DEV_PREFIX>"
 *   run_prefix_host PATH LEN   "<rc> <folder or -> tail=<0|1>" for PATH into a buffer of LEN bytes (1 to 64); tail=1
 *                              when a byte past LEN was written
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "sim_ctl.h"
#include "sim_core.h"
#include "run_faults.h"

int main(int argc, char **argv)
{
    char out[64];

    if (argc == 1) {
        int rc = rf_dev_folder(SIM_CTL_PATH, out, sizeof out);

        printf("CTL %d %s\nDEV %s\n", rc, rc == 0 ? out : "-", SIM_DEV_PREFIX);
        return 0;
    }
    if (argc == 3) {
        long n = strtol(argv[2], NULL, 10);
        int rc, tail = 0;

        if (n < 1 || n > (long)sizeof out) {
            return 2;
        }
        memset(out, 'x', sizeof out);
        rc = rf_dev_folder(argv[1], out, (size_t)n);
        for (long i = n; i < (long)sizeof out; i++) {
            tail |= out[i] != 'x';
        }
        printf("%d %s tail=%d\n", rc, rc == 0 ? out : "-", tail);
        return 0;
    }
    fprintf(stderr, "usage: run_prefix_host [PATH LEN]\n");
    return 2;
}
