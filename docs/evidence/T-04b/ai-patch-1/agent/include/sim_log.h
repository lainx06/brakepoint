/*
 * /dev/sim/log device contract (contract version 3, T-03a; docs/device-contract.md, "Log"). tests/host/contract_layout.c
 * and tests/host/test_contract_doc.py check the constants below against the doc.
 *
 * A write-only device that stands for slow storage (fault F5). Each write() of 1 .. SIM_LOG_MAX_BYTES bytes is
 * accepted during tick a and replied (with the byte count) at the start of tick a + L, where L is the scenario's
 * log_latency_ticks (ruling R47: a deferred reply; simd's dispatch thread never blocks, only the writer does). With
 * L = 0 the reply is immediate. The bytes are never read or kept: simd's trace records the count only.
 */
#ifndef SIM_LOG_H
#define SIM_LOG_H

#define SIM_LOG_PATH "/dev/sim/log"
#define SIM_LOG_MAX_BYTES 256u           /* a write of 1 .. 256 bytes is accepted */
#define SIM_LOG_PENDING_MAX 32u          /* writes waiting for their reply at once; one more gets EAGAIN */
#define SIM_LOG_LATENCY_MAX 100u         /* the largest log_latency_ticks a scenario may set */

/* What happened to an accepted write (the LOG line's outcome field, docs/trace-format.md). */
enum sim_log_outcome {
    SIM_LOG_PENDING = 0,                 /* not replied yet (never printed: at the end it is END) */
    SIM_LOG_REPLIED = 1,                 /* replied at its due tick */
    SIM_LOG_LOST = 2,                    /* the reply at its due tick failed: the writer was gone */
    SIM_LOG_UNBLOCKED = 3,               /* the writer asked to stop waiting (a signal): replied EINTR */
    SIM_LOG_CLOSED = 4,                  /* its file descriptor was closed while it waited: replied EBADF */
    SIM_LOG_END = 5                      /* still waiting when the run ended (replied EIO afterwards, unrecorded) */
};

#endif /* SIM_LOG_H */
