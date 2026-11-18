/*
 * lab_fd.h (T-04b, ruling R141 #1; finding F-3): the runner's defence in depth against a descriptor the controller
 * under test would inherit. Before it spawns the controller, the runner marks every open descriptor above 2
 * close-on-exec. The controller then starts with only its stdin, stdout and stderr, the three the spawn's own file
 * actions give it. Used by target/runner/runner.c. On the host, tests/host/fd_chain_host.c runs the same functions.
 *
 * QNX 8.0 documentation relied on (the SDP's lib_ref pages, read locally):
 *   - ConnectServerInfo() (c/connectserverinfo.html): "If the process doesn't have a connection coid, the call scans
 *     for the next higher connection and returns it if present. Otherwise, -1 is returned"; pid 0 searches "the
 *     current process". A descriptor is a connection below the side channels (_NTO_SIDE_CHANNEL, sys/neutrino.h).
 *     Every result at or above it is a side channel, which is not a descriptor and is not inherited.
 *   - fcntl() (f/fcntl.html): F_GETFD gets "the file descriptor flags"; F_SETFD sets them, and "The only defined file
 *     descriptor flag is: FD_CLOEXEC If this flag is set, the file descriptor is closed across exec*(),
 *     posix_spawn*(), or spawn*() calls"; EBADF: "The filedes argument isn't a valid file descriptor".
 *   - posix_spawn() (p/posix_spawn.html): the child's descriptors are the caller's "as modified by the spawn file
 *     actions ... and the FD_CLOEXEC flag for each remaining open file descriptor after the spawn file actions have
 *     been processed". So the controller's own stdout/stderr, dup2'd from a close-on-exec descriptor by the file
 *     actions, stay open, and every close-on-exec descriptor is closed.
 * On a host without ConnectServerInfo (Linux, the tests), the next descriptor is found by listing the open
 * descriptors themselves, the entries of /proc/self/fd (T-04c R147 F-4: the earlier fallback scanned up to
 * sysconf(_SC_OPEN_MAX), the current soft limit, and missed an open descriptor above it). If that list cannot be read
 * the sweep fails closed: lab_fd_cloexec_from returns -1 and the caller does not spawn. LAB_FD_HOST_DIR names the
 * folder (a test points it at a missing one). That fallback is the host's only; the lab image uses the QNX call, whose
 * lines are unchanged.
 */
#ifndef LAB_FD_H
#define LAB_FD_H

#include <errno.h>
#include <fcntl.h>
#include <stddef.h>
#include <unistd.h>
#ifdef __QNX__
#include <sys/neutrino.h>
#else
#include <dirent.h>
#include <limits.h>
#include <stdlib.h>
#include <string.h>
#ifndef LAB_FD_HOST_DIR
#define LAB_FD_HOST_DIR "/proc/self/fd"
#endif
/* The host fallback's error: 0, or the errno of the last listing of LAB_FD_HOST_DIR that failed. */
static int lab_fd_host_error;
#endif

/* The lowest open descriptor >= fd, or -1 when there is none. */
static inline int lab_fd_next(int fd)
{
#ifdef __QNX__
    struct _server_info info;
    int c;

    if (fd < 0) {
        fd = 0;
    }
    c = ConnectServerInfo(0, fd, &info);   /* info non-NULL: a connection to a dead server is found too */
    if (c < 0 || ((unsigned)c & _NTO_SIDE_CHANNEL) != 0) {
        return -1;
    }
    return c;
#else
    DIR *d;
    int best = -1;

    if (fd < 0) {
        fd = 0;
    }
    d = opendir(LAB_FD_HOST_DIR);
    if (d == NULL) {
        lab_fd_host_error = errno != 0 ? errno : EIO;
        return -1;
    }
    for (;;) {
        struct dirent *e;
        char *end;
        long v;

        errno = 0;
        e = readdir(d);
        if (e == NULL) {
            if (errno != 0) {
                lab_fd_host_error = errno;
            }
            break;
        }
        if (strcmp(e->d_name, ".") == 0 || strcmp(e->d_name, "..") == 0) {
            continue;
        }
        errno = 0;
        v = strtol(e->d_name, &end, 10);
        if (end == e->d_name || *end != '\0' || errno != 0 || v < 0 || v > INT_MAX) {
            lab_fd_host_error = EIO;            /* not a descriptor number: the list is not what it should be */
            break;
        }
        if ((int)v != dirfd(d) && (int)v >= fd && (best < 0 || (int)v < best)) {
            best = (int)v;
        }
    }
    closedir(d);
    return lab_fd_host_error != 0 ? -1 : best;
#endif
}

/* What lab_fd_cloexec_from did: how many open descriptors >= lowest it found, the first `max` of those it had to
 * mark (they were not close-on-exec), how many it marked in all, and on failure the descriptor it failed on. */
struct lab_fd_sweep {
    size_t found;
    int marked[16];
    size_t nmarked;
    int bad_fd;
};

/* Mark every open descriptor >= lowest close-on-exec, and read each one's flags back. must[0..nmust-1] are
 * descriptors the caller knows are open (its own, at least one >= lowest). Each must be among those found, or the
 * scan is not credible. Returns 0, or -1 with errno set and s->bad_fd: the descriptor whose flags could not be read,
 * set or read back as close-on-exec (errno from fcntl, or EIO when the flag did not stay set), or a must descriptor
 * the scan did not find (errno ENOENT); on the host, also when the open descriptors could not be listed (errno
 * from the listing, bad_fd -1; T-04c R147 F-4). On -1 the caller must not spawn (R141 #1). */
static inline int lab_fd_cloexec_from(int lowest, const int *must, size_t nmust, struct lab_fd_sweep *s)
{
    size_t seen = 0;

    s->found = 0;
    s->nmarked = 0;
    s->bad_fd = -1;
#ifndef __QNX__
    lab_fd_host_error = 0;
#endif
    for (int fd = lab_fd_next(lowest); fd >= 0; fd = lab_fd_next(fd + 1)) {
        int flags = fcntl(fd, F_GETFD);

        s->found++;
        for (size_t i = 0; i < nmust; i++) {
            seen += must[i] == fd;
        }
        if (flags == -1) {
            s->bad_fd = fd;
            return -1;
        }
        if ((flags & FD_CLOEXEC) == 0) {
            if (fcntl(fd, F_SETFD, flags | FD_CLOEXEC) == -1) {
                s->bad_fd = fd;
                return -1;
            }
            if (s->nmarked < sizeof s->marked / sizeof s->marked[0]) {
                s->marked[s->nmarked] = fd;
            }
            s->nmarked++;
        }
        flags = fcntl(fd, F_GETFD);
        if (flags == -1 || (flags & FD_CLOEXEC) == 0) {
            if (flags != -1) {
                errno = EIO;
            }
            s->bad_fd = fd;
            return -1;
        }
    }
#ifndef __QNX__
    if (lab_fd_host_error != 0) {              /* the host could not list its descriptors: refuse (R147 F-4) */
        errno = lab_fd_host_error;
        s->bad_fd = -1;
        return -1;
    }
#endif
    if (seen != nmust) {
        for (size_t i = 0; i < nmust; i++) {
            int hit = 0;

            for (int fd = lab_fd_next(lowest); fd >= 0 && !hit; fd = lab_fd_next(fd + 1)) {
                hit = fd == must[i];
            }
            if (!hit) {
                s->bad_fd = must[i];
                break;
            }
        }
        errno = ENOENT;
        return -1;
    }
    return 0;
}

#endif
