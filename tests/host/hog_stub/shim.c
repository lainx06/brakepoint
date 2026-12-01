/* Host shim (T-07 tests only): leave the default (inherit) scheduling, so the hog's threads can be created without
 * SCHED_FIFO rights on the host and the go/stop logic can run. */
#include <pthread.h>
int pthread_attr_setinheritsched(pthread_attr_t *a, int i)
{
    (void)a;
    (void)i;
    return 0;
}
int pthread_setschedparam(pthread_t t, int policy, const struct sched_param *p)
{
    (void)t;
    (void)policy;
    (void)p;
    return 0;
}
