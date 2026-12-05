/*
 * run_snapshot_host.c (T-11 step 3b; plan Q-P5 "The snapshot"): drives target/include/run_snapshot.h on the host for
 * tests/host/test_t11_snapshot.py. The header's read() is this file's stand-in, named to it by a macro after
 * <unistd.h>: it calls the real read() and, when the driver is asked to, flips the first byte it returns, so a test
 * can show the read-back comparison refusing a difference.
 *   run_snapshot_host snap OUT LABEL BASE FILE [flip]   "OK <path>" (exit 0) or "ERR <step> errno=<n>" (exit 1)
 *   run_snapshot_host head FILE MAX                      "LEN <n> FIRST <hex of the first byte or none>" or "ERR"
 */
#define _GNU_SOURCE
#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/types.h>
#include <unistd.h>

static int flip;

static ssize_t t11_read(int fd, void *buf, size_t n)
{
    ssize_t r = read(fd, buf, n);

    if (flip && r > 0) {
        ((unsigned char *)buf)[0] ^= 0x01u;
        flip = 0;
    }
    return r;
}

#define read t11_read
#include "run_snapshot.h"

int main(int argc, char **argv)
{
    if ((argc == 6 || argc == 7) && strcmp(argv[1], "snap") == 0) {
        size_t n = 0;
        char *buf = run_read_head(argv[5], 1u << 20, &n);
        char path[512];
        const char *why = "";

        if (buf == NULL) {
            printf("ERR input\n");
            return 1;
        }
        flip = argc == 7 && strcmp(argv[6], "flip") == 0;
        if (run_snapshot(argv[2], argv[3], argv[4], buf, n, path, sizeof path, &why) != 0) {
            printf("ERR %s errno=%d\n", why, errno);
            free(buf);
            return 1;
        }
        printf("OK %s\n", path);
        free(buf);
        return 0;
    }
    if (argc == 4 && strcmp(argv[1], "head") == 0) {
        size_t n = 0;
        char *buf = run_read_head(argv[2], (size_t)strtoul(argv[3], NULL, 10), &n);

        if (buf == NULL) {
            printf("ERR\n");
            return 1;
        }
        if (n > 0) {
            printf("LEN %zu FIRST %02x NUL %d\n", n, (unsigned char)buf[0], buf[n] == '\0');
        } else {
            printf("LEN 0 FIRST none NUL %d\n", buf[0] == '\0');
        }
        free(buf);
        return 0;
    }
    fprintf(stderr, "usage: run_snapshot_host snap OUT LABEL BASE FILE [flip] | head FILE MAX\n");
    return 2;
}
