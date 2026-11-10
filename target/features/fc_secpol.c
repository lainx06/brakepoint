/*
 * T-01 feature check (step 5): security types and policies, including a resource-manager-side permission check
 * (the mechanism F4 will use). Only meaningful in the secpol profile image (ruling R8).
 *
 *   fc_secpol            orchestrator (run by autorun.sh); prints the one FEATURE line
 *   fc_secpol server T   resource manager at /dev/fc/guarded; an open for writing needs permission fc_guard:write
 *                        (secpol_check_permission against its own type), else EPERM. Exits 200 at once if its own
 *                        type name is not T.
 *   fc_secpol client T   prints its own type name, tries to open /dev/fc/guarded for writing and exits with the
 *                        errno, or with 200 if its own type name is not T (type readback failed).
 *
 * The orchestrator starts the server as type fc_guard_t and the client twice, as fc_allowed_t and fc_rogue_t, each
 * with `on -T <type>`. PASS needs: a policy in force (enforcing mode: no /dev/secpolgenerate), both clients read back
 * the type they were launched as, fc_allowed_t's open succeeds and fc_rogue_t's open fails with EPERM.
 * In open mode (pass 1, policy generation) nothing is constrained, so no denial is expected: that run is FAIL by
 * this rule and is used only to record the rules the system needs.
 * Run 2 (first enforcing-mode run) printed PASS although every type name read back as "unknown": the readback was
 * in the comment above but not in the code. Fixed: the readback is now part of the PASS rule (exit 200 above), and
 * each process prints diagnostics (type ID, secpol_open of the default policy file) to find why names failed.
 *
 * libsecpol is loaded with dlopen() so the Makefile needs no extra link flag. API: <secpol/secpol.h>.
 */
#include <dlfcn.h>
#include <errno.h>
#include <fcntl.h>
#include <pthread.h>
#include <secpol/secpol.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/dispatch.h>
#include <sys/iofunc.h>
#include <sys/wait.h>
#include <unistd.h>

#include "fc_common.h"

#define ID "secpol"
#define PATH "/dev/fc/guarded"
#define BIN "/data/crashlab/bin/fc_secpol"
#define TYPE_MISMATCH 200

static __typeof__(&secpol_get_permission) p_get_permission;
static __typeof__(&secpol_check_permission) p_check_permission;
static __typeof__(&secpol_type_id) p_type_id;
static __typeof__(&secpol_get_type_name) p_get_type_name;
static __typeof__(&secpol_open) p_open;
static secpol_file_t *pol;   /* default handle installed by load_secpol() */
static int pol_errno;

static int load_secpol(void)
{
    void *h = dlopen("libsecpol.so.1", RTLD_NOW);

    if (h == NULL) {
        return -1;
    }
    p_get_permission = (__typeof__(p_get_permission))dlsym(h, "secpol_get_permission");
    p_check_permission = (__typeof__(p_check_permission))dlsym(h, "secpol_check_permission");
    p_type_id = (__typeof__(p_type_id))dlsym(h, "secpol_type_id");
    p_get_type_name = (__typeof__(p_get_type_name))dlsym(h, "secpol_get_type_name");
    p_open = (__typeof__(p_open))dlsym(h, "secpol_open");
    if (!(p_get_permission && p_check_permission && p_type_id && p_get_type_name && p_open)) {
        return -1;
    }
    /* Run 3: names read back NULL with a NULL handle (which opens and closes the file per call) although the
     * type IDs were right. Install one default handle for the process and look names up through it. */
    errno = 0;
    pol = p_open(NULL, SECPOL_USE_AS_DEFAULT);
    pol_errno = pol ? 0 : errno;
    return 0;
}

static const char *my_type(void)
{
    const char *n = p_get_type_name(pol, p_type_id());

    return n ? n : "unknown";
}

/* Diagnostics for the type readback: numeric type ID and whether the default policy file opens. */
static void diag(const char *who)
{
    printf("fc_secpol %s: type_id=%u default_handle=%s errno=%d name_via_handle=%s\n", who, (unsigned)p_type_id(),
           pol ? "ok" : "NULL", pol_errno, my_type());
    fflush(stdout);
}

/* ---- server ---- */
static resmgr_connect_funcs_t connect_funcs;
static resmgr_io_funcs_t io_funcs;
static iofunc_attr_t attr;
static const secpol_permission_t *perm_write;

static int guarded_open(resmgr_context_t *ctp, io_open_t *msg, RESMGR_HANDLE_T *handle, void *extra)
{
    if ((msg->connect.ioflag & _IO_FLAG_WR) &&
        (perm_write == NULL || p_check_permission(&ctp->info, p_type_id(), perm_write) != 0)) {
        return EPERM;
    }
    return iofunc_open_default(ctp, msg, handle, extra);
}

static int server(const char *want)
{
    resmgr_attr_t rattr;
    dispatch_t *dpp = dispatch_create();
    dispatch_context_t *ctp;

    perm_write = p_get_permission(NULL, "fc_guard", "write", 0);
    printf("fc_secpol server: type=%s get_permission=%s errno=%d\n", my_type(), perm_write ? "ok" : "NULL",
           perm_write ? 0 : errno);
    fflush(stdout);
    diag("server");
    if (strcmp(my_type(), want) != 0) {
        return TYPE_MISMATCH;   /* not launched as the expected type: the orchestrator sees no server */
    }
    iofunc_func_init(_RESMGR_CONNECT_NFUNCS, &connect_funcs, _RESMGR_IO_NFUNCS, &io_funcs);
    connect_funcs.open = guarded_open;
    iofunc_attr_init(&attr, S_IFCHR | 0666, NULL, NULL);
    memset(&rattr, 0, sizeof rattr);
    rattr.nparts_max = 1;
    rattr.msg_max_size = 2048;
    if (dpp == NULL || resmgr_attach(dpp, &rattr, PATH, _FTYPE_ANY, 0, &connect_funcs, &io_funcs, &attr) == -1) {
        printf("fc_secpol server: resmgr_attach errno=%d\n", errno);
        return 1;
    }
    ctp = dispatch_context_alloc(dpp);
    for (;;) {
        ctp = dispatch_block(ctp);
        if (ctp == NULL) {
            return 1;
        }
        dispatch_handler(ctp);
    }
}

/* ---- client ---- */
static int client(const char *want)
{
    int fd = open(PATH, O_WRONLY);
    int err = fd < 0 ? errno : 0;

    printf("fc_secpol client: type=%s expected=%s open_write_errno=%d\n", my_type(), want, err);
    fflush(stdout);
    diag("client");
    if (fd >= 0) {
        close(fd);
    }
    if (strcmp(my_type(), want) != 0) {
        return TYPE_MISMATCH;
    }
    return err > 199 ? 199 : err;   /* exit status carries the errno */
}

/* ---- orchestrator ---- */
static pid_t on_type(const char *type, const char *mode)
{
    pid_t pid = fork();

    if (pid == 0) {
        execl("/bin/on", "on", "-T", type, BIN, mode, type, (char *)NULL);
        execl("/proc/boot/on", "on", "-T", type, BIN, mode, type, (char *)NULL);
        _exit(127);
    }
    return pid;
}

/* Run the client as `type`; return its exit status (the open errno) or -1. Its type line goes to stdout. */
static int run_client(const char *type)
{
    int st;
    pid_t pid = on_type(type, "client");

    if (pid < 0 || waitpid(pid, &st, 0) != pid || !WIFEXITED(st)) {
        return -1;
    }
    return WEXITSTATUS(st);
}

static int orchestrate(void)
{
    int enforced = access("/dev/secpolgenerate/policy", F_OK) != 0;
    const char *mode = enforced ? "policy_enforced" : "open_generation";
    pid_t srv;
    int up = 0;

    printf("fc_secpol: orchestrator type=%s mode=%s policy_file_exists=%s policy_file_readable=%s\n", my_type(), mode,
           access(SECPOL_DEFAULT_POLICY_FILE, F_OK) == 0 ? "yes" : "no",
           access(SECPOL_DEFAULT_POLICY_FILE, R_OK) == 0 ? "yes" : "no");
    fflush(stdout);
    diag("orchestrator");
    srv = on_type("fc_guard_t", "server");
    for (int i = 0; i < 300 && !(up = access(PATH, F_OK) == 0); i++) {
        fc_sleep_ms(10);
    }
    if (srv < 0 || !up) {
        int st = 0;

        if (srv > 0) {
            kill(srv, SIGKILL);
            waitpid(srv, &st, 0);
        }
        FC_RESULT(ID, "FAIL", "guarded_server_not_up", "mode=%s server_exit=%d", mode, WIFEXITED(st) ? WEXITSTATUS(st) : -1);
        return FC_EXIT_FAIL;
    }
    int allowed = run_client("fc_allowed_t");
    int rogue = run_client("fc_rogue_t");

    kill(srv, SIGTERM);
    waitpid(srv, NULL, 0);
    int readback_ok = allowed != TYPE_MISMATCH && rogue != TYPE_MISMATCH;
    int ok = enforced && readback_ok && allowed == 0 && rogue == EPERM;
    const char *reason = !enforced     ? "open_mode_records_rules_no_enforcement"
                         : !readback_ok ? "type_readback_failed"
                         : ok           ? "types_read_back_rogue_denied_allowed_permitted"
                                        : "unexpected_results";
    FC_RESULT(ID, ok ? "PASS" : "FAIL", reason,
              "mode=%s type_readback=%s allowed_exit=%d(expected=0) rogue_exit=%d(expected=%d,EPERM) "
              "types_launched=fc_guard_t,fc_allowed_t,fc_rogue_t mechanism=secpol_check_permission(fc_guard:write)",
              mode, readback_ok ? "ok" : "failed", allowed, rogue, EPERM);
    return ok ? FC_EXIT_PASS : FC_EXIT_FAIL;
}

int main(int argc, char **argv)
{
    alarm(60);
    if (load_secpol() != 0) {
        FC_RESULT(ID, "NOT_AVAILABLE", "libsecpol_not_loadable", "dlerror=%s", dlerror() ? "set" : "none");
        return FC_EXIT_NOT_AVAILABLE;
    }
    if (argc > 2 && strcmp(argv[1], "server") == 0) {
        alarm(0);
        return server(argv[2]);
    }
    if (argc > 2 && strcmp(argv[1], "client") == 0) {
        return client(argv[2]);
    }
    return orchestrate();
}
