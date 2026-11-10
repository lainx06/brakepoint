/*
 * T-01 feature check: resource manager framework (resmgr_attach, iofunc defaults, a custom read handler).
 *
 * The parent attaches /dev/fc/rm with the iofunc default handlers plus its own read handler and serves it from a
 * dispatch thread. A child (forked before any thread exists) waits for the path, opens it, reads it and stats it,
 * and reports what it saw over a pipe.
 * PASS: the bytes read equal the served text, and stat reports S_IFNAM with st_size equal to the text length.
 */
#include <errno.h>
#include <fcntl.h>
#include <pthread.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/dispatch.h>
#include <sys/iofunc.h>
#include <sys/stat.h>
#include <sys/wait.h>
#include <unistd.h>

#include "fc_common.h"

#define ID "resmgr"
#define PATH "/dev/fc/rm"

static char TEXT[] = "crashlab resmgr check\n";   /* not const: SETIOV takes void * */
static resmgr_connect_funcs_t connect_funcs;
static resmgr_io_funcs_t io_funcs;
static iofunc_attr_t attr;

static int fc_read(resmgr_context_t *ctp, io_read_t *msg, RESMGR_OCB_T *ocb_v)
{
    iofunc_ocb_t *ocb = (iofunc_ocb_t *)ocb_v;   /* RESMGR_OCB_T is void unless redefined */
    int status = iofunc_read_verify(ctp, msg, ocb, NULL);
    size_t len = sizeof TEXT - 1;
    size_t off;
    size_t n;

    if (status != EOK) {
        return status;
    }
    if ((msg->i.xtype & _IO_XTYPE_MASK) != _IO_XTYPE_NONE) {
        return ENOSYS;
    }
    off = ocb->offset < 0 ? len : (size_t)ocb->offset;
    n = off < len ? len - off : 0;
    if (n > msg->i.nbytes) {
        n = msg->i.nbytes;
    }
    _IO_SET_READ_NBYTES(ctp, n);
    if (n == 0) {
        return _RESMGR_NPARTS(0);
    }
    SETIOV(ctp->iov, TEXT + off, n);
    ocb->offset += (off_t)n;
    return _RESMGR_NPARTS(1);
}

static void *serve(void *arg)
{
    dispatch_context_t *ctp = arg;

    for (;;) {
        ctp = dispatch_block(ctp);
        if (ctp == NULL) {
            break;
        }
        dispatch_handler(ctp);
    }
    return NULL;
}

/* Child: open, read, stat; write one status line to fd; exit 0 when everything matched. */
static int client(int fd)
{
    char buf[128];
    char line[200];
    struct stat st;
    ssize_t got;
    int f;
    int ok;

    for (int i = 0; i < 300 && access(PATH, F_OK) != 0; i++) {
        fc_sleep_ms(10);
    }
    f = open(PATH, O_RDONLY);
    if (f < 0) {
        snprintf(line, sizeof line, "open_errno=%d", errno);
        (void)write(fd, line, strlen(line));
        return 2;
    }
    got = read(f, buf, sizeof buf);
    if (fstat(f, &st) != 0) {
        snprintf(line, sizeof line, "fstat_errno=%d", errno);
        (void)write(fd, line, strlen(line));
        return 3;
    }
    close(f);
    ok = got == (ssize_t)(sizeof TEXT - 1) && memcmp(buf, TEXT, sizeof TEXT - 1) == 0 &&
         (st.st_mode & S_IFMT) == S_IFNAM && st.st_size == (off_t)(sizeof TEXT - 1);
    snprintf(line, sizeof line, "read_bytes=%zd text_match=%s st_type=%s st_size=%lld",
             got, (got == (ssize_t)(sizeof TEXT - 1) && memcmp(buf, TEXT, sizeof TEXT - 1) == 0) ? "yes" : "no",
             (st.st_mode & S_IFMT) == S_IFNAM ? "S_IFNAM" : "other", (long long)st.st_size);
    (void)write(fd, line, strlen(line));
    return ok ? 0 : 4;
}

int main(void)
{
    int pfd[2];
    pid_t pid;
    dispatch_t *dpp;
    dispatch_context_t *ctp;
    resmgr_attr_t rattr;
    pthread_t thr;
    char report[256] = "";
    ssize_t n;
    int st;

    alarm(30);
    if (pipe(pfd) != 0) {
        FC_RESULT(ID, "FAIL", "pipe", "errno=%d", errno);
        return FC_EXIT_FAIL;
    }
    pid = fork();
    if (pid < 0) {
        FC_RESULT(ID, "FAIL", "fork", "errno=%d", errno);
        return FC_EXIT_FAIL;
    }
    if (pid == 0) {
        close(pfd[0]);
        _exit(client(pfd[1]));
    }
    close(pfd[1]);

    dpp = dispatch_create();
    if (dpp == NULL) {
        kill(pid, SIGKILL);
        FC_RESULT(ID, "FAIL", "dispatch_create", "errno=%d", errno);
        return FC_EXIT_FAIL;
    }
    iofunc_func_init(_RESMGR_CONNECT_NFUNCS, &connect_funcs, _RESMGR_IO_NFUNCS, &io_funcs);
    io_funcs.read = fc_read;
    iofunc_attr_init(&attr, S_IFNAM | 0444, NULL, NULL);
    attr.nbytes = sizeof TEXT - 1;
    memset(&rattr, 0, sizeof rattr);
    rattr.nparts_max = 1;
    rattr.msg_max_size = 2048;
    if (resmgr_attach(dpp, &rattr, PATH, _FTYPE_ANY, 0, &connect_funcs, &io_funcs, &attr) == -1) {
        kill(pid, SIGKILL);
        FC_RESULT(ID, "FAIL", "resmgr_attach", "errno=%d", errno);
        return FC_EXIT_FAIL;
    }
    ctp = dispatch_context_alloc(dpp);
    if (ctp == NULL || pthread_create(&thr, NULL, serve, ctp) != 0) {
        kill(pid, SIGKILL);
        FC_RESULT(ID, "FAIL", "dispatch_thread", "errno=%d", errno);
        return FC_EXIT_FAIL;
    }

    n = read(pfd[0], report, sizeof report - 1);
    if (n > 0) {
        report[n] = '\0';
    }
    if (waitpid(pid, &st, 0) != pid || !WIFEXITED(st)) {
        FC_RESULT(ID, "FAIL", "child_did_not_exit", "%s", report);
        return FC_EXIT_FAIL;
    }
    if (WEXITSTATUS(st) != 0) {
        FC_RESULT(ID, "FAIL", "client_mismatch", "child_exit=%d %s", WEXITSTATUS(st), report);
        return FC_EXIT_FAIL;
    }
    FC_RESULT(ID, "PASS", "open_read_stat_match", "path=%s %s", PATH, report);
    return FC_EXIT_PASS;
}
