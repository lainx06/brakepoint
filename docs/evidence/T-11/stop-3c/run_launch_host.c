/*
 * run_launch_host.c (T-11 step 3a; plan Q-P5, R352 E1): drives target/include/run_launch.h on the host for
 * tests/host/test_t11_launch.py. The directory listing comes from two planted lists, in their order: opendir, readdir
 * and closedir are this file's stand-ins, named to the header by macros after <dirent.h>, so a test chooses readdir's
 * order (a real directory's order depends on its file system). launch_pid_of reads the real files in DIR.
 * Usage: run_launch_host DIR BEFORE AFTER   (BEFORE, AFTER: files of names, one a line, in listing order)
 * Prints "N0 <launch_list before>", "N1 <launch_list after>" and "R <count> <pid> ..." (launch_restarted's set),
 * then, from step 3b (R352 E1), "O <launch_overflowed>" when the header has it (RUN_LAUNCH_OVERFLOWED), so the same
 * driver builds against the header before step 3b too and shows what that header gives. Step 3c (R367) adds
 * "S <count> <pid> ...": the pids runner.c signals after the run, launch_signalled's count of the set when the header
 * has it (RUN_LAUNCH_SIGNALLED); before step 3c runner.c's kill loop signals the whole set (runner.c at 3f96ce8).
 */
#define _GNU_SOURCE
#include <dirent.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/types.h>

#define NAMES_MAX 300
#define NAME_LEN 128

static char names[2][NAMES_MAX][NAME_LEN];
static int counts[2];
static int cur;
static int pos;
static int handle;
static struct dirent ent;

static DIR *t11_opendir(const char *dir)
{
    (void)dir;
    pos = 0;
    return (DIR *)(void *)&handle;
}

static struct dirent *t11_readdir(DIR *d)
{
    (void)d;
    if (pos >= counts[cur]) {
        return NULL;
    }
    memset(&ent, 0, sizeof ent);
    memcpy(ent.d_name, names[cur][pos], strlen(names[cur][pos]) + 1);
    pos++;
    return &ent;
}

static int t11_closedir(DIR *d)
{
    (void)d;
    return 0;
}

#define opendir t11_opendir
#define readdir t11_readdir
#define closedir t11_closedir
#include "run_launch.h"

static int load(const char *path, int k)
{
    FILE *f = fopen(path, "r");
    char line[NAME_LEN];

    if (f == NULL) {
        return -1;
    }
    while (fgets(line, sizeof line, f) != NULL) {
        line[strcspn(line, "\n")] = '\0';
        if (counts[k] == NAMES_MAX) {
            fclose(f);
            return -1;
        }
        memcpy(names[k][counts[k]++], line, strlen(line) + 1);
    }
    fclose(f);
    return 0;
}

int main(int argc, char **argv)
{
    pid_t launch0[LAUNCH_MAX], launch1[LAUNCH_MAX], restarted[LAUNCH_MAX];
    int n0, n1, nr, ns;

    if (argc != 4 || load(argv[2], 0) != 0 || load(argv[3], 1) != 0) {
        fprintf(stderr, "usage: run_launch_host DIR BEFORE AFTER (at most %d names a list)\n", NAMES_MAX);
        return 2;
    }
    cur = 0;
    n0 = launch_list(argv[1], launch0, LAUNCH_MAX);
    cur = 1;
    n1 = launch_list(argv[1], launch1, LAUNCH_MAX);
    nr = launch_restarted(argv[1], launch0, n0, launch1, n1, restarted);
    printf("N0 %d\nN1 %d\nR %d", n0, n1, nr);
    for (int i = 0; i < nr; i++) {
        printf(" %d", (int)restarted[i]);
    }
    printf("\n");
#ifdef RUN_LAUNCH_OVERFLOWED
    printf("O %d\n", launch_overflowed(n0, n1));
#endif
#ifdef RUN_LAUNCH_SIGNALLED
    ns = launch_signalled(nr, launch_overflowed(n0, n1));
#else
    ns = nr;   /* runner.c up to 3f96ce8: for (int i = 0; i < nrestarted; i++) kill(restarted[i], SIGKILL) */
#endif
    printf("S %d", ns);
    for (int i = 0; i < ns; i++) {
        printf(" %d", (int)restarted[i]);
    }
    printf("\n");
    return 0;
}
