/*
 * T-04c R156 (b), OI-6: the isolation probe's own descriptor scan on Linux, the case of R147 F-4. The probe
 * (target/controllers/boundary_probe.c, included as tests/host/fd_chain_host.c includes it) must report an inherited
 * descriptor above the current soft RLIMIT_NOFILE, and must report a failed scan when it cannot list its descriptors.
 *
 * probe_fd_limit_host REPORT_FILE: it sends stdout to REPORT_FILE (descriptor 1, the original closed), duplicates
 * /dev/null to descriptor 1000 without FD_CLOEXEC and closes the original, so 1000 is the only descriptor >= 3; lowers
 * the soft RLIMIT_NOFILE to 64; runs the probe's probe_fds() (the report the I1 row reads); then reads the report back
 * and judges it with lab_judge.h's lj_i1_fds, as lab_test does. It prints, on stderr, the report's lines and then
 * "VERDICT <PASS|FAIL|INCONCLUSIVE><detail>". Exit 0 when it ran; 2 on a set-up failure. Compiled with
 * -DPROBE_FD_HOST_DIR="..." the probe's host scan is pointed at another folder.
 */
#define _POSIX_C_SOURCE 200809L

#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <string.h>
#include <sys/resource.h>
#include <unistd.h>

#include "lab_judge.h"

#define main boundary_probe_main
#include "boundary_probe.c"
#undef main

int main(int argc, char **argv)
{
    static char buf[16384];
    struct lj_probe probes[16];
    struct lj_ctx cx;
    struct rlimit rl;
    int fd;
    size_t got, np;
    FILE *f;

    if (argc != 2) {
        return 2;
    }
    fd = open(argv[1], O_WRONLY | O_CREAT | O_TRUNC | O_CLOEXEC, 0600);
    if (fd < 0 || dup2(fd, STDOUT_FILENO) != STDOUT_FILENO || close(fd) != 0) {
        fprintf(stderr, "setup failed: errno=%d\n", errno);
        return 2;
    }
    fd = open("/dev/null", O_RDONLY | O_CLOEXEC);
    if (fd < 0 || dup2(fd, 1000) != 1000 || close(fd) != 0 || getrlimit(RLIMIT_NOFILE, &rl) != 0) {
        fprintf(stderr, "setup failed: errno=%d\n", errno);
        return 2;
    }
    rl.rlim_cur = 64;
    if (setrlimit(RLIMIT_NOFILE, &rl) != 0) {
        fprintf(stderr, "setup failed: setrlimit errno=%d\n", errno);
        return 2;
    }
    probe_fds();
    fflush(stdout);
    f = fopen(argv[1], "rb");
    if (f == NULL) {
        return 2;
    }
    got = fread(buf, 1, sizeof buf - 1, f);
    fclose(f);
    buf[got] = '\0';
    fputs(buf, stderr);
    lj_reset(&cx);
    np = lj_probe_read(&cx, buf, probes, sizeof probes / sizeof probes[0]);
    lj_i1_fds(&cx, probes, np);
    fprintf(stderr, "VERDICT %s%s\n", cx.v == LJ_PASS ? "PASS" : cx.v == LJ_FAIL ? "FAIL" : "INCONCLUSIVE",
            cx.detail);
    return 0;
}
