/* Host stub (T-07 tests only, not QNX): SchedGet as QNX declares it, answered from pthread_getschedparam, with the
 * running priority in sched_curpriority (on the host: sched_priority). tests/host/test_t07_hog.py builds target/runner/hog.c
 * against it to try the hog's go, stop and record logic; what QNX does with the priorities is the block's to show. */
#ifndef HOG_STUB_NEUTRINO_H
#define HOG_STUB_NEUTRINO_H
#include <pthread.h>
#include <sched.h>
#define sched_curpriority sched_priority
static inline int SchedGet(int pid, int tid, struct sched_param *p)
{
    int policy = 0;

    (void)pid;
    (void)tid;
    return pthread_getschedparam(pthread_self(), &policy, p) == 0 ? policy : -1;
}
#endif
