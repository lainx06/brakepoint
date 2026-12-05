/*
 * run_snapshot.h (T-11 step 3b; plan Q-P5 "The snapshot", R333 A2 "one read, two readers"; R366): the runner reads
 * the scenario once, checks those bytes (run_faults.h's rf_scenario_check) and writes them to
 * <out>/snap.<label>/<basename>, which is the file simd is started with, so simd parses the bytes the runner
 * checked. Portable POSIX C (fcntl.h, sys/stat.h, unistd.h and the standard headers); no simulator code. Host-tested
 * by tests/host/test_t11_snapshot.py through tests/host/run_snapshot_host.c.
 *   - run_read_head(): at most max bytes of a file, NUL-ended (the NUL is not counted), in a new buffer.
 *   - run_snapshot(): the folder made with mkdir(0700), refused if anything is there already (a folder, a file or a
 *     link); the file opened O_WRONLY | O_CREAT | O_EXCL | O_NOFOLLOW | O_CLOEXEC, mode 0400, written whole,
 *     fsync()ed and closed; then opened again (O_RDONLY | O_NOFOLLOW | O_CLOEXEC), read whole and compared byte for
 *     byte with what was written. Any failed step or difference: -1 and the step's name.
 */
#ifndef RUN_SNAPSHOT_H
#define RUN_SNAPSHOT_H

#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <sys/types.h>
#include <unistd.h>

/* At most max bytes of path into a new buffer (caller frees), with a NUL after them; *len is how many. NULL when the
 * file cannot be opened or read (errno kept) or memory runs out. */
static inline char *run_read_head(const char *path, size_t max, size_t *len)
{
    FILE *f = fopen(path, "rb");
    char *b;
    size_t n;

    if (f == NULL) {
        return NULL;
    }
    b = malloc(max + 1u);
    if (b == NULL) {
        fclose(f);
        return NULL;
    }
    n = fread(b, 1, max, f);
    if (ferror(f)) {
        fclose(f);
        free(b);
        return NULL;
    }
    fclose(f);
    b[n] = '\0';
    *len = n;
    return b;
}

/* Write buf[0 .. n) to <out>/snap.<label>/<base> and read it back. 0 with the file's path in path; -1 with the step
 * that failed in *why (errno is the step's, or 0 for "differs"). */
static inline int run_snapshot(const char *out, const char *label, const char *base, const char *buf, size_t n,
                               char *path, size_t pathlen, const char **why)
{
    char dir[512];
    char *back;
    size_t got = 0;
    int fd;
    int w;

    w = snprintf(dir, sizeof dir, "%s/snap.%s", out, label);
    if (w < 0 || (size_t)w >= sizeof dir) {
        *why = "path too long";
        errno = ENAMETOOLONG;
        return -1;
    }
    w = snprintf(path, pathlen, "%s/%s", dir, base);
    if (w < 0 || (size_t)w >= pathlen) {
        *why = "path too long";
        errno = ENAMETOOLONG;
        return -1;
    }
    if (mkdir(dir, 0700) != 0) {
        *why = "mkdir";
        return -1;
    }
    fd = open(path, O_WRONLY | O_CREAT | O_EXCL | O_NOFOLLOW | O_CLOEXEC, 0400);
    if (fd < 0) {
        *why = "open";
        return -1;
    }
    for (size_t done = 0; done < n;) {
        ssize_t r = write(fd, buf + done, n - done);

        if (r < 0 && errno == EINTR) {
            continue;
        }
        if (r <= 0) {
            *why = "write";
            close(fd);
            return -1;
        }
        done += (size_t)r;
    }
    if (fsync(fd) != 0) {
        *why = "fsync";
        close(fd);
        return -1;
    }
    if (close(fd) != 0) {
        *why = "close";
        return -1;
    }
    fd = open(path, O_RDONLY | O_NOFOLLOW | O_CLOEXEC);
    if (fd < 0) {
        *why = "reopen";
        return -1;
    }
    back = malloc(n + 1u);
    if (back == NULL) {
        *why = "read back";
        close(fd);
        return -1;
    }
    for (;;) {   /* one byte more than written, to see a longer file */
        ssize_t r = read(fd, back + got, n + 1u - got);

        if (r < 0 && errno == EINTR) {
            continue;
        }
        if (r < 0) {
            *why = "read back";
            free(back);
            close(fd);
            return -1;
        }
        if (r == 0 || (got += (size_t)r) == n + 1u) {
            break;
        }
    }
    close(fd);
    if (got != n || memcmp(back, buf, n) != 0) {
        *why = "differs";
        errno = 0;
        free(back);
        return -1;
    }
    free(back);
    return 0;
}

#endif /* RUN_SNAPSHOT_H */
