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
 * On a host without ConnectServerInfo (Linux, the tests), the next descriptor is found with fcntl(F_GETFD) up to
 * sysconf(_SC_OPEN_MAX). That fallback is the host's only; the lab image uses the QNX call.
 */
#ifndef LAB_FD_H
#define LAB_FD_H

#include <errno.h>
#include <fcntl.h>
#include <stddef.h>
#include <unistd.h>
#ifdef __QNX__
#include <sys/neutrino.h>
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
    long max = sysconf(_SC_OPEN_MAX);

    if (fd < 0) {
        fd = 0;
    }
    for (; max > 0 && fd < max; fd++) {
        if (fcntl(fd, F_GETFD) != -1) {
            return fd;
        }
    }
    return -1;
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
 * the scan did not find (errno ENOENT). On -1 the caller must not spawn (R141 #1). */
static inline int lab_fd_cloexec_from(int lowest, const int *must, size_t nmust, struct lab_fd_sweep *s)
{
    size_t seen = 0;

    s->found = 0;
    s->nmarked = 0;
    s->bad_fd = -1;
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
