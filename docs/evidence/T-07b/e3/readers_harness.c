/*
 * readers_harness.c: throwaway, not product code (T-07b NEXT 71 step 2). The host harness of
 * docs/evidence/T-07b/e3/readers_try.sh. It holds no reader of its own: the try cuts the readers from the C files
 * themselves (never retyped) into build/t07b/readers/cut/, and this file includes the cuts and calls them:
 *   rows_head.inc       e3_rows.c from `#define D ...` to `static int nrows;` (settings, struct conf, struct row, the
 *                       globals cf, rows and nrows);
 *   rows_readers.inc    e3_rows.c from `static int word_ok(` to the end of `read_rows` (every function between them);
 *   launch_reader.inc   e3_launch.c's read_restart_line, whole;
 *   launch_decl.inc     e3_launch.c main's declaration of its restart buffer;
 *   launch_args.inc     e3_launch.c main's argument check, its `if (...) {` line (this file closes the brace).
 * E3_CONF is given by the try (-DE3_CONF=...): the copy of the committed e3-ham.conf, in place of the image's
 * /data/crashlab/e3/e3-ham.conf. Modes (one per run; each prints its lines and exits 0, or 2 on bad usage):
 *   readers rows FILE      read_rows(FILE): "rows rc=<rc> nrows=<n>", then "row <label> <scenario> <N>" per row kept
 *   readers conf FILE      read_conf(FILE) (it prints its own CONF lines): "conf rc=<rc>", then "confval <key>=<value>"
 *                          for each of its seven keys
 *   readers word TOKEN     word_ok(TOKEN, 63, 0), read_rows' scenario check at aba501d: "word_ok_mode0 <token> <0|1>"
 *   readers launch ARG...  as e3_launch started with these arguments (its argv[0] is "launch"): read_restart_line(),
 *                          then, if it read a line, the argument check: "launch read=<ok|refused:why>
 *                          restart=<line|none> args=<accepted|refused|not_checked>"
 */
#include <errno.h>
#include <stddef.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#ifndef E3_CONF
#error "E3_CONF is given by readers_try.sh"
#endif

#include "rows_head.inc"
#include "rows_readers.inc"
#include "launch_reader.inc"

static void launch(int argc, char **argv)
{
#include "launch_decl.inc"
    const char *why = "?";
    int read_ok = read_restart_line(restart, sizeof restart, &why) == 0;
    int refused = 0;

    if (read_ok) {
#include "launch_args.inc"
            refused = 1;
        }
    }
    printf("launch read=%s%s restart=%s args=%s\n", read_ok ? "ok" : "refused:", read_ok ? "" : why,
           restart[0] != '\0' ? restart : "none", !read_ok ? "not_checked" : refused ? "refused" : "accepted");
}

int main(int argc, char **argv)
{
    if (argc == 3 && strcmp(argv[1], "rows") == 0) {
        int rc = read_rows(argv[2]);

        printf("rows rc=%d nrows=%d\n", rc, nrows);
        for (int i = 0; i < nrows; i++) {
            printf("row %s %s %lu\n", rows[i].label, rows[i].scn, rows[i].n);
        }
        return 0;
    }
    if (argc == 3 && strcmp(argv[1], "conf") == 0) {
        int rc = read_conf(argv[2]);

        printf("conf rc=%d\n", rc);
        printf("confval ham_log=%s\nconfval ham_verbosity=%s\nconfval ham_launcher=%s\nconfval entity_prefix=%s\n"
               "confval condition=%s\nconfval restart_line=%s\nconfval rearm=%s\n", cf.ham_log, cf.ham_verbosity,
               cf.ham_launcher, cf.entity_prefix, cf.condition, cf.restart_line, cf.rearm);
        return 0;
    }
    if (argc == 3 && strcmp(argv[1], "word") == 0) {
        printf("word_ok_mode0 %s %d\n", argv[2], word_ok(argv[2], 63, 0));
        return 0;
    }
    if (argc >= 2 && strcmp(argv[1], "launch") == 0) {
        launch(argc - 1, argv + 1);
        return 0;
    }
    fprintf(stderr, "readers: usage: readers rows FILE | conf FILE | word TOKEN | launch ARG...\n");
    return 2;
}
