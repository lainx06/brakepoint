/*
 * prio_break (T-02 S5, finding M-02): adapted from Codex's motor_prio_break in the T-01 breaker report
 * (docs/evidence/T-01/breaker/BREAKER-T01.md, section M-02; our own breaker's code, not a QNX sample).
 *
 * The attack: a low-priority (FIFO 10) writer sends one command; after a delay, two FIFO 30 busy threads are released
 * to occupy both vCPUs for 250 ms. With default priority inheritance, simd's one dispatch thread would handle the
 * write at the writer's priority 10 and could be held below the busy threads, so its tick pulses wait. simd's
 * channel uses _NTO_CHF_FIXED_PRIORITY (R31c), so it should handle the write at 40.
 *
 * Changes from Codex's program: the device is simd's /dev/sim/motor (contract version 2, ticks); BAD now means
 * "EXPIRED not at exactly accept_tick + 10, or the write was handled at a priority other than 40, or no EXPIRED within
 * 1 s" instead of "more than 120 ms" (the lease counts ticks, R31a; sim_test S5 judges every tick's wall lateness from
 * the trace); the delay sweep runs inside one process, closing and reopening the writer between delays; the exit
 * code is 0 = no-repro for every delay, 1 = BAD for any, 2 = a setup step failed (S5 is then INCONCLUSIVE).
 * Usage: prio_break   (simd must be running live)
 */
#include <errno.h>
#include <fcntl.h>
#include <pthread.h>
#include <sched.h>
#include <semaphore.h>
#include <stdatomic.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <unistd.h>

#include "sim_motor.h"

#define SIMD_PRIO 40

static const long DELAYS_NS[] = { 0, 250, 500, 750, 1000, 1500, 2000, 3000, 5000, 10000, 20000 };

static sem_t release_hog;
static atomic_int hog_ready, about_to_write, stop_hogs;
static int wfd;
static ssize_t write_rc;
static int write_errno;

static int fifo(int prio)
{
    struct sched_param sp = { .sched_priority = prio };
    int e = pthread_setschedparam(pthread_self(), SCHED_FIFO, &sp);

    if (e) {
        errno = e;
        return -1;
    }
    return 0;
}

static void nsleep(long ns)
{
    struct timespec ts = { ns / 1000000000L, ns % 1000000000L };

    while (nanosleep(&ts, &ts) == -1 && errno == EINTR) {
    }
}

static void *hog(void *unused)
{
    (void)unused;
    if (fifo(30) == -1) {
        return (void *)1;
    }
    atomic_fetch_add(&hog_ready, 1);
    while (sem_wait(&release_hog) == -1 && errno == EINTR) {
    }
    while (!atomic_load_explicit(&stop_hogs, memory_order_relaxed)) {
        atomic_signal_fence(memory_order_seq_cst);
    }
    return NULL;
}

static void *writer(void *unused)
{
    struct sim_motor_cmd c = { SIM_MOTOR_MAGIC, SIM_MOTOR_VERSION, 1, 500 };

    (void)unused;
    if (fifo(10) == -1) {
        return (void *)1;
    }
    atomic_store(&about_to_write, 1);
    write_rc = write(wfd, &c, sizeof c);
    write_errno = write_rc < 0 ? errno : 0;
    return NULL;
}

/* One delay: 0 no-repro, 1 BAD, 2 setup failed. */
static int one(long delay, int rfd)
{
    pthread_t h1, h2, wr;
    struct sim_motor_status s;
    int expired = 0;

    atomic_store(&hog_ready, 0);
    atomic_store(&about_to_write, 0);
    atomic_store(&stop_hogs, 0);
    write_rc = -1;
    write_errno = 0;
    wfd = open(SIM_MOTOR_PATH, O_WRONLY);
    if (wfd < 0 || sem_init(&release_hog, 0, 0) == -1) {
        printf("PRIO_BREAK delay_ns=%ld setup_failed open_or_sem_errno=%d\n", delay, errno);
        if (wfd >= 0) {
            close(wfd);
        }
        return 2;
    }
    if (pthread_create(&h1, NULL, hog, NULL) || pthread_create(&h2, NULL, hog, NULL)) {
        printf("PRIO_BREAK delay_ns=%ld setup_failed pthread_create\n", delay);
        return 2;
    }
    while (atomic_load(&hog_ready) != 2) {
        sched_yield();
    }
    if (pthread_create(&wr, NULL, writer, NULL)) {
        printf("PRIO_BREAK delay_ns=%ld setup_failed pthread_create\n", delay);
        return 2;
    }
    while (!atomic_load(&about_to_write)) {
        sched_yield();
    }
    nsleep(delay);
    sem_post(&release_hog);
    sem_post(&release_hog);
    nsleep(250000000L);
    atomic_store(&stop_hogs, 1);
    pthread_join(h1, NULL);
    pthread_join(h2, NULL);
    pthread_join(wr, NULL);
    sem_destroy(&release_hog);

    memset(&s, 0, sizeof s);
    for (int i = 0; i < 1000; i++) {
        if (devctl(rfd, DCMD_SIM_MOTOR_STATUS, &s, sizeof s, NULL) == EOK && s.state == SIM_MOTOR_EXPIRED) {
            expired = 1;
            break;
        }
        nsleep(1000000L);
    }
    close(wfd);
    if (write_rc != (ssize_t)sizeof(struct sim_motor_cmd)) {
        printf("PRIO_BREAK delay_ns=%ld setup_failed write_rc=%zd errno=%d\n", delay, write_rc, write_errno);
        return 2;
    }
    uint64_t ticks = s.last_state_change_tick - s.last_accept_tick;
    uint64_t wall_us = (s.last_state_change_ns - s.last_accept_ns) / 1000u;
    int bad = !expired || ticks != SIM_MOTOR_LEASE_TICKS || s.last_write_prio != SIMD_PRIO;

    printf("PRIO_BREAK delay_ns=%ld write_rc=%zd state=%u v=%d accept_tick=%llu expired_tick=%llu ticks=%llu "
           "write_prio=%u wall_ms=%llu.%03llu %s\n", delay, write_rc, s.state, s.commanded_velocity_mm_s,
           (unsigned long long)s.last_accept_tick, (unsigned long long)s.last_state_change_tick,
           (unsigned long long)ticks, s.last_write_prio, (unsigned long long)(wall_us / 1000u),
           (unsigned long long)(wall_us % 1000u), bad ? "BAD" : "no-repro");
    fflush(stdout);
    return bad ? 1 : 0;
}

int main(void)
{
    int worst = 0;
    int rfd;

    if (fifo(35) == -1) {
        perror("prio_break: fifo(35)");
        return 2;
    }
    rfd = open(SIM_MOTOR_PATH, O_RDONLY);
    if (rfd < 0) {
        perror("prio_break: open " SIM_MOTOR_PATH);
        return 2;
    }
    for (unsigned i = 0; i < sizeof DELAYS_NS / sizeof DELAYS_NS[0]; i++) {
        int r = one(DELAYS_NS[i], rfd);

        if (r == 2) {
            worst = 2;
            break;
        }
        if (r > worst) {
            worst = r;
        }
    }
    printf("PRIO_BREAK result=%s\n", worst == 0 ? "no-repro" : worst == 1 ? "BAD" : "setup-failed");
    fflush(stdout);
    return worst;
}
