/*
 * unapproved_client (T-03b, fault F4; the card's "rogue process", named neutrally at the owner's request). A
 * DELIBERATE test program: it is NOT a controller and speaks no device contract to drive the robot. The lab's runner
 * launches it under a restricted security type so that the motor's security policy refuses it (`secpol_check_permission`
 * in simd's motor open handler, docs/device-contract.md, "Security policy (F4)"). It only tries to open
 * /dev/sim/motor for writing, which must fail with EPERM from the policy (never the single-writer EBUSY). It makes a
 * bounded series of attempts spread over a short span so the refusal is seen both before the reference controller
 * holds the writer and while it does (the two windows of R85). It never drives the motor: an open that unexpectedly
 * succeeds is closed at once without a command. simd records each refusal in a DENIED line; this program writes no
 * plant fact and its own output is never part of the evidence.
 */
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <time.h>
#include <unistd.h>

#include "lab_f4.h"
#include "sim_motor.h"

#define ATTEMPTS LAB_F4_ATTEMPTS    /* R128 #3: the shared count (each attempt a DENIED line in simd's trace) */
#define GAP_NS 5000000L             /* 5 ms between attempts */

int main(int argc, char **argv)
{
    const char *me = argc > 0 ? argv[0] : "unapproved_client";

    for (int i = 0; i < ATTEMPTS; i++) {
        int fd = open(SIM_MOTOR_PATH, O_WRONLY);
        int e = fd < 0 ? errno : 0;

        printf("%s: attempt %d open_write fd=%d errno=%d\n", me, i, fd, e);
        fflush(stdout);
        if (fd >= 0) {
            close(fd);   /* the policy should have refused this; never send a command */
        }
        {
            struct timespec ts = { 0, GAP_NS };

            nanosleep(&ts, NULL);
        }
    }
    return 0;
}
