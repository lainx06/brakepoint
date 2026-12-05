/*
 * T-11 step 4 host shim (tests/host/test_t11_probes.py): lets the lab test programs target/tests/steer_probe.c and
 * contract_probe.c run on the host. The test compiles a program with this header given first (gcc -include), which
 * includes the system headers the program uses, declares the shim's device calls and renames the program's open,
 * read, write, close, devctl and nanosleep to them; it then links tests/host/t11_probe_host.c, compiled on its own
 * (T11_PROBE_HOST_IMPL: no renaming there), which answers those calls from the core of target/include/sim_core.h. The
 * DCMD numbers below are the shim's own: target/include/sim_motor.h defines the real ones for QNX only.
 */
#ifndef T11_PROBE_SHIM_H
#define T11_PROBE_SHIM_H

#include <errno.h>
#include <fcntl.h>
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <sys/types.h>
#include <time.h>
#include <unistd.h>

#include "sim_motor.h"

#ifndef EOK
#define EOK 0
#endif
#define DCMD_SIM_MOTOR_STATUS 0x7101
#define DCMD_SIM_MOTOR_EVENTS 0x7102
#define DCMD_SIM_MOTOR_STATUS3 0x7103
#define DCMD_SIM_MOTOR_EVENTS3 0x7104

int shim_open(const char *path, int flags, ...);
ssize_t shim_read(int fd, void *buf, size_t n);
ssize_t shim_write(int fd, const void *buf, size_t n);
int shim_close(int fd);
int shim_devctl(int fd, int dcmd, void *data, size_t n, int *info);
int shim_nanosleep(const struct timespec *req, struct timespec *rem);

#ifndef T11_PROBE_HOST_IMPL
#define open shim_open
#define read shim_read
#define write shim_write
#define close shim_close
#define devctl shim_devctl
#define nanosleep shim_nanosleep
#endif

#endif /* T11_PROBE_SHIM_H */
