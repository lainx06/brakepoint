/*
 * T-01 feature check: native message passing (MsgSend / MsgReceive / MsgReply) and pulses (MsgSendPulse).
 *
 * A server thread receives on a private channel. The main thread connects as the client, sends "ping 42", and
 * expects the reply "PING 42!" (the server upper-cases the payload and appends '!'). Then it sends a pulse with
 * code FC_CODE and value 12345; the server must receive it with rcvid 0 and the same code and value.
 * PASS: the reply matches and the pulse arrives intact. Numbers: the MsgSend round trip in microseconds.
 */
#include <ctype.h>
#include <errno.h>
#include <pthread.h>
#include <stdio.h>
#include <string.h>
#include <sys/neutrino.h>
#include <unistd.h>

#include "fc_common.h"

#define ID "msgpass"
#define FC_CODE (_PULSE_CODE_MINAVAIL + 1)
#define FC_VALUE 12345

static int chid;
static int srv_err;            /* errno of a failed server call, 0 if none */
static int pulse_rcvid = -2;   /* rcvid of the second receive */
static int pulse_code = -1;
static long pulse_value = -1;

static void *server(void *arg)
{
    union {
        struct _pulse pulse;
        char data[64];
    } buf;
    char reply[64];
    int rcvid;

    (void)arg;
    memset(&buf, 0, sizeof buf);
    rcvid = MsgReceive(chid, &buf, sizeof buf - 1, NULL);
    if (rcvid <= 0) {
        srv_err = rcvid == -1 ? errno : EINVAL;
        return NULL;
    }
    buf.data[sizeof buf.data - 1] = '\0';
    size_t n = strnlen(buf.data, sizeof reply - 2);
    for (size_t i = 0; i < n; i++) {
        reply[i] = (char)toupper((unsigned char)buf.data[i]);
    }
    reply[n] = '!';
    reply[n + 1] = '\0';
    if (MsgReply(rcvid, EOK, reply, n + 2) == -1) {
        srv_err = errno;
        return NULL;
    }
    memset(&buf, 0, sizeof buf);
    pulse_rcvid = MsgReceive(chid, &buf, sizeof buf, NULL);
    if (pulse_rcvid == 0) {
        pulse_code = buf.pulse.code;
        pulse_value = (long)buf.pulse.value.sival_long;
    } else if (pulse_rcvid == -1) {
        srv_err = errno;
    }
    return NULL;
}

int main(void)
{
    static const char payload[] = "ping 42";
    char reply[64] = "";
    pthread_t thr;
    uint64_t t0;
    uint64_t t1;
    int coid;

    alarm(30);
    chid = ChannelCreate(_NTO_CHF_PRIVATE);
    if (chid == -1) {
        FC_RESULT(ID, "FAIL", "ChannelCreate", "errno=%d", errno);
        return FC_EXIT_FAIL;
    }
    if (pthread_create(&thr, NULL, server, NULL) != 0) {
        FC_RESULT(ID, "FAIL", "pthread_create", "errno=%d", errno);
        return FC_EXIT_FAIL;
    }
    coid = ConnectAttach(0, 0, chid, _NTO_SIDE_CHANNEL, 0);
    if (coid == -1) {
        FC_RESULT(ID, "FAIL", "ConnectAttach", "errno=%d", errno);
        return FC_EXIT_FAIL;
    }
    t0 = fc_now_ns();
    if (MsgSend(coid, payload, sizeof payload, reply, sizeof reply - 1) == -1) {
        FC_RESULT(ID, "FAIL", "MsgSend", "errno=%d", errno);
        return FC_EXIT_FAIL;
    }
    t1 = fc_now_ns();
    if (MsgSendPulse(coid, -1, FC_CODE, FC_VALUE) == -1) {
        FC_RESULT(ID, "FAIL", "MsgSendPulse", "errno=%d", errno);
        return FC_EXIT_FAIL;
    }
    pthread_join(thr, NULL);

    int reply_ok = strcmp(reply, "PING 42!") == 0;
    int pulse_ok = pulse_rcvid == 0 && pulse_code == FC_CODE && pulse_value == FC_VALUE;
    const char *verdict = reply_ok && pulse_ok && srv_err == 0 ? "PASS" : "FAIL";
    const char *reason = !reply_ok ? "reply_mismatch" : !pulse_ok ? "pulse_mismatch" : srv_err ? "server_error"
                                                                                               : "reply_and_pulse_match";
    FC_RESULT(ID, verdict, reason,
              "reply_ok=%s pulse_rcvid=%d pulse_code=%d(expected=%d) pulse_value=%ld(expected=%d) "
              "send_roundtrip_us=%.1f server_errno=%d",
              reply_ok ? "yes" : "no", pulse_rcvid, pulse_code, FC_CODE, pulse_value, FC_VALUE,
              (double)(t1 - t0) / 1000.0, srv_err);
    return verdict[0] == 'P' ? FC_EXIT_PASS : FC_EXIT_FAIL;
}
