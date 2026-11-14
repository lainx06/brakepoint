/*
 * lab_test's kernel-trace capture, the portable part (T-05; rulings R66, R70; docs/trace-format.md, "Kernel trace").
 *
 * lab_test records a QNX kernel trace of the rows named in /data/crashlab/ktrace-rows (staged from locks/ktrace): it
 * starts QNX's tracelogger in daemon mode before the row's runner, opens the trace window with
 * TraceEvent(_NTO_TRACE_START), closes it with TraceEvent(_NTO_TRACE_STOP) after the runner has returned, then sends
 * tracelogger one SIGTERM and waits for it to exit (ruling R72: in daemon mode it does not end after the stop;
 * docs/evidence/T-05/stop-u1.md). The QNX calls are in target/tests/lab_test.c. This header holds what can be
 * tested on the host (tests/host/lab_ktrace_host.c, test_lab_ktrace.py): tracelogger's arguments, the limits, the
 * reader of the rows file and the rule that names a capture's state.
 *
 * A capture is "ok" only when every step happened, and tracelogger exited with status 0. That says nothing about
 * whether the trace is complete: only the host's checks decide that (R72). Any other state means
 * the row's kernel trace is not evidence: lab_test removes the file, so it is never dumped. The row itself (its TEST
 * line, its simd section) is judged exactly as without a trace. Portable C, no QNX calls, no simulator code.
 */
#ifndef LAB_KTRACE_H
#define LAB_KTRACE_H

#include <string.h>

#define KT_LOGGER "/system/bin/tracelogger"
/* tracelogger's options, between argv[0] and "-A crashlab_row=<row> -f <file>" (tracelogger's usage text, build
 * QNXOS_805_B132): -d1 daemon mode (the application starts and stops the trace); -E set the events up all the same;
 * -w wide events (the kernel-call arguments the host's alignment reads); -c continuous (no limit on buffers); -k 64
 * kernel buffers per CPU (about 1 MB each CPU); -b 256 buffers in tracelogger; -F 2 the Interrupt class off. */
#define KT_ARGS "-d1", "-E", "-w", "-c", "-k", "64", "-b", "256", "-F", "2"
#define KT_MAX_BYTES (16u * 1024u * 1024u)   /* a capacity limit: a larger trace is not dumped (over_capacity) */
#define KT_READY_MS 5000u                    /* for tracelogger's output file to appear */
#define KT_SETTLE_MS 200u                    /* after it appeared, before the trace is started */
#define KT_START_MS 2000u                    /* for TraceEvent(_NTO_TRACE_START) to succeed */
#define KT_FLUSH_MS 500u                     /* after the stop, before the signal: for what the stop flushed */
#define KT_EXIT_MS 5000u                     /* for tracelogger to exit after lab_test's one SIGTERM (R72) */
#define KT_ROWS_MAX 8
#define KT_LABEL_MAX 24

/* What happened in one capture, in the order it happens. */
struct kt_facts {
    int spawned;        /* tracelogger was started */
    int died_early;     /* it ended before the trace was started */
    int ready;          /* its output file appeared while it was running */
    int started;        /* TraceEvent(_NTO_TRACE_START) returned 0 */
    int stopped;        /* TraceEvent(_NTO_TRACE_STOP) returned 0 */
    int signalled;      /* after the stop, lab_test sent tracelogger its one SIGTERM (R72) */
    int exited;         /* tracelogger then ended within KT_EXIT_MS of that signal, without being killed */
    int exit_code;      /* its exit status; 128 + the signal if a signal ended it; -1 if it never ended */
    long long bytes;    /* the trace file's size: -1 no file; KT_MAX_BYTES + 1 means "over the limit" */
    int hashed;         /* the file was read whole and its SHA-256 taken */
};

/* The state of a capture: "ok", or the first thing that did not happen. Only "ok" is evidence. */
static inline const char *kt_state(const struct kt_facts *f)
{
    if (!f->spawned || f->died_early) {
        return "start_failed";
    }
    if (!f->ready) {
        return "not_ready";
    }
    if (!f->started) {
        return "trace_start_failed";
    }
    if (!f->stopped) {
        return "trace_stop_failed";
    }
    if (!f->signalled) {
        return "stop_signal_failed";
    }
    if (!f->exited) {
        return "stop_timeout";
    }
    if (f->exit_code != 0) {
        return "exit_nonzero";
    }
    if (f->bytes <= 0) {
        return "no_file";
    }
    if (f->bytes > (long long)KT_MAX_BYTES) {
        return "over_capacity";
    }
    if (!f->hashed) {
        return "no_file";
    }
    return "ok";
}

static inline int kt_label_ok(const char *s, size_t n)
{
    if (n < 1 || n > KT_LABEL_MAX) {
        return 0;
    }
    for (size_t i = 0; i < n; i++) {
        char c = s[i];

        if (!((c >= 'A' && c <= 'Z') || (c >= 'a' && c <= 'z') || (c >= '0' && c <= '9') || c == '-')) {
            return 0;
        }
    }
    return 1;
}

/* The rows file: exactly one line, either "none" or 1 .. KT_ROWS_MAX distinct row labels separated by single spaces,
 * ended by one "\n". Returns the number of rows (0 for "none"), or -1 if the text is anything else. */
static inline int kt_rows_parse(const char *text, size_t len, char rows[KT_ROWS_MAX][KT_LABEL_MAX + 1])
{
    size_t i = 0;
    int n = 0;

    if (len < 2 || text[len - 1] != '\n' || memchr(text, '\n', len - 1) != NULL || memchr(text, '\0', len) != NULL) {
        return -1;
    }
    len--;
    if (len == 4 && memcmp(text, "none", 4) == 0) {
        return 0;
    }
    while (i < len) {
        size_t j = i;

        while (j < len && text[j] != ' ') {
            j++;
        }
        if (n >= KT_ROWS_MAX || !kt_label_ok(text + i, j - i) || j + 1 == len) {
            return -1;   /* too many rows, a bad label (an empty one too), or a space at the end */
        }
        memcpy(rows[n], text + i, j - i);
        rows[n][j - i] = '\0';
        if (strcmp(rows[n], "none") == 0) {
            return -1;   /* "none" stands alone */
        }
        for (int k = 0; k < n; k++) {
            if (strcmp(rows[k], rows[n]) == 0) {
                return -1;
            }
        }
        n++;
        i = j + 1;
    }
    return n;
}

static inline int kt_row_listed(char rows[KT_ROWS_MAX][KT_LABEL_MAX + 1], int n, const char *row)
{
    for (int k = 0; k < n; k++) {
        if (strcmp(rows[k], row) == 0) {
            return 1;
        }
    }
    return 0;
}

#endif /* LAB_KTRACE_H */
