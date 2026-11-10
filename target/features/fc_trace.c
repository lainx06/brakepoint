/*
 * T-01 feature check (step 5): a short kernel trace with tracelogger (instrumented kernel), decoded with
 * traceprinter on the target. Only meaningful in the trace profile image.
 *
 * The program starts tracelogger for at most 1 s and 4 buffers (about 64 KB) writing to /dev/shmem, runs a burst of
 * 200 MsgSend round trips to its own channel while it logs, waits for tracelogger to exit, and checks the .kev file.
 * Then it runs traceprinter on the file and counts lines; only counts and a few sample lines are printed (no DUMP
 * markers, so host/serial_dump.py is not involved).
 * PASS (R27): tracelogger exited 0, the .kev file is non-empty, traceprinter exited 0, its output has at least one
 * message-send and one message-receive kernel-call line, and it attributes message passing to this check's own
 * process: a thread-state line with this process's pid in RECEIVE state (the echo server in MsgReceive) and one in
 * REPLY or SEND state (the main thread in MsgSend). Kernel-call lines may not carry a pid, hence the state lines.
 * NOT_AVAILABLE: traceprinter is not in the image (the default image has tracelogger only; R27 stages the SDP's
 * traceprinter into /data/crashlab/bin for the trace profile); the capture is still checked and reported.
 */
#include <ctype.h>
#include <errno.h>
#include <pthread.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/neutrino.h>
#include <sys/stat.h>
#include <sys/wait.h>
#include <unistd.h>

#include "fc_common.h"

#define ID "tracelogger"
#define KEV "/dev/shmem/fc_trace.kev"
#define ROUNDS 200

static int chid;

static void *echo_server(void *arg)
{
    char buf[16];

    (void)arg;
    for (int i = 0; i < ROUNDS; i++) {
        int rcvid = MsgReceive(chid, buf, sizeof buf, NULL);

        if (rcvid > 0) {
            MsgReply(rcvid, EOK, buf, sizeof buf);
        }
    }
    return NULL;
}

static const char *find_tool(const char *name)
{
    static char path[64];
    static const char *const dirs[] = { "/data/crashlab/bin", "/system/bin", "/bin", "/usr/bin", "/usr/sbin",
                                        "/proc/boot", "/sbin" };

    for (unsigned i = 0; i < sizeof dirs / sizeof dirs[0]; i++) {
        snprintf(path, sizeof path, "%s/%s", dirs[i], name);
        if (access(path, X_OK) == 0) {
            return path;
        }
    }
    return NULL;
}

int main(void)
{
    char tl_path[64];
    const char *tp;
    struct stat st;
    pthread_t thr;
    int coid;
    int tl_status = -1;
    int sends_ok = 0;

    alarm(60);
    tp = find_tool("tracelogger");
    if (tp == NULL) {
        FC_RESULT(ID, "NOT_AVAILABLE", "tracelogger_not_in_image", "searched=/system/bin,/bin,/usr/bin,/usr/sbin");
        return FC_EXIT_NOT_AVAILABLE;
    }
    snprintf(tl_path, sizeof tl_path, "%s", tp);
    chid = ChannelCreate(_NTO_CHF_PRIVATE);
    coid = chid == -1 ? -1 : ConnectAttach(0, 0, chid, _NTO_SIDE_CHANNEL, 0);
    if (coid == -1 || pthread_create(&thr, NULL, echo_server, NULL) != 0) {
        FC_RESULT(ID, "FAIL", "channel_setup", "errno=%d", errno);
        return FC_EXIT_FAIL;
    }
    unlink(KEV);

    pid_t tl = fork();
    if (tl == 0) {
        execl(tl_path, "tracelogger", "-s", "1", "-n", "4", "-f", KEV, (char *)NULL);
        _exit(127);
    }
    fc_sleep_ms(200);   /* let tracelogger start logging */
    for (int i = 0; i < ROUNDS; i++) {
        char msg[16] = "trace burst";
        char rep[16];

        if (MsgSend(coid, msg, sizeof msg, rep, sizeof rep) != -1) {
            sends_ok++;
        }
    }
    pthread_join(thr, NULL);
    for (int i = 0; i < 1000; i++) {   /* up to 10 s */
        int s;

        if (waitpid(tl, &s, WNOHANG) == tl) {
            tl_status = WIFEXITED(s) ? WEXITSTATUS(s) : 128 + (WIFSIGNALED(s) ? WTERMSIG(s) : 0);
            break;
        }
        fc_sleep_ms(10);
    }
    if (tl_status == -1) {
        kill(tl, SIGTERM);
        waitpid(tl, NULL, 0);
    }
    long long kev_bytes = stat(KEV, &st) == 0 ? (long long)st.st_size : -1;
    int capture_ok = tl_status == 0 && kev_bytes > 0;

    tp = find_tool("traceprinter");
    if (tp == NULL) {
        FC_RESULT(ID, "NOT_AVAILABLE", "traceprinter_not_in_image",
                  "capture_ok=%s tracelogger_exit=%d kev_bytes=%lld msgsend_rounds=%d/%d tracelogger=%s "
                  "searched=/data/crashlab/bin,/system/bin,/bin,/usr/bin,/usr/sbin,/proc/boot,/sbin",
                  capture_ok ? "yes" : "no", tl_status, kev_bytes, sends_ok, ROUNDS, tl_path);
        unlink(KEV);
        return FC_EXIT_NOT_AVAILABLE;
    }

    char cmd[160];
    char mypid[32];
    snprintf(cmd, sizeof cmd, "%s -f %s 2>&1", tp, KEV);
    snprintf(mypid, sizeof mypid, "pid:%d ", (int)getpid());
    FILE *p = popen(cmd, "r");
    long lines = 0, kcalls = 0, sends = 0, receives = 0, own_recv_state = 0, own_send_state = 0, own_lines = 0;
    int samples = 0;
    char line[512];
    char up[512];

    printf("trace: this process pid=%d tracelogger=%s traceprinter=%s\n", (int)getpid(), tl_path, tp);
    while (p != NULL && fgets(line, sizeof line, p) != NULL) {
        lines++;
        line[strcspn(line, "\r\n")] = '\0';
        for (size_t i = 0; i <= strlen(line) && i < sizeof up; i++) {
            up[i] = (char)toupper((unsigned char)line[i]);
        }
        up[sizeof up - 1] = '\0';
        if (lines <= 6) {
            printf("trace head: %.200s\n", line);
        }
        if (strstr(up, "KER_CALL") || strstr(up, "KER_EXIT")) {
            kcalls++;
        }
        int is_send = strstr(up, "MSG_SEND") != NULL || strstr(up, "MSGSEND") != NULL;
        int is_recv = strstr(up, "MSG_RECEIVE") != NULL || strstr(up, "MSGRECEIVE") != NULL;
        /* "pid:N " with a trailing space or at the end of the line, so pid 12 does not match pid:123 */
        size_t pl = strlen(mypid) - 1;
        const char *at = strstr(line, mypid);
        int own = at != NULL || (strlen(line) >= pl && strncmp(line + strlen(line) - pl, mypid, pl) == 0);

        sends += is_send;
        receives += is_recv;
        own_lines += own;
        if (own && strstr(up, "THRECEIVE")) {
            own_recv_state++;
        }
        if (own && (strstr(up, "THREPLY") || strstr(up, "THSEND"))) {
            own_send_state++;
        }
        if ((is_send || is_recv || (own && strstr(up, "THREAD"))) && samples < 8) {
            printf("trace sample: %.200s\n", line);
            samples++;
        }
    }
    int tp_status = p ? pclose(p) : -1;
    tp_status = tp_status >= 0 && WIFEXITED(tp_status) ? WEXITSTATUS(tp_status) : -1;
    unlink(KEV);

    int ok = capture_ok && tp_status == 0 && sends > 0 && receives > 0 && own_recv_state > 0 && own_send_state > 0;
    const char *reason = ok                        ? "decoded_own_msgsend_and_msgreceive_events"
                         : (sends == 0 || receives == 0) ? "no_message_kernel_calls_in_decode"
                         : (own_recv_state == 0 || own_send_state == 0) ? "message_events_not_attributed_to_this_check"
                                                     : "decode_incomplete";
    FC_RESULT(ID, ok ? "PASS" : "FAIL", reason,
              "tracelogger_exit=%d kev_bytes=%lld traceprinter_exit=%d decoded_lines=%ld kernel_call_lines=%ld "
              "msg_send_lines=%ld msg_receive_lines=%ld own_pid_lines=%ld own_receive_state_lines=%ld "
              "own_reply_or_send_state_lines=%ld msgsend_rounds=%d/%d traceprinter=%s",
              tl_status, kev_bytes, tp_status, lines, kcalls, sends, receives, own_lines, own_recv_state, own_send_state,
              sends_ok, ROUNDS, tp);
    return ok ? FC_EXIT_PASS : FC_EXIT_FAIL;
}
