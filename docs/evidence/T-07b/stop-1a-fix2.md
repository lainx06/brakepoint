# T-07b stop 1a, second fix: e3_rows.c's scenario-name check (NEXT 71)

Builder: Opus 5.5 / xhigh, a fresh session in a shell that had not loaded the SDP (`compgen -e | grep -c '^QNX_'`
printed 0), HEAD `aba501d`. Compaction: none at the time of writing. Nothing here booted or ran QEMU: section 1 reads
the owner's block A run, and sections 2-5 run host programs and the SDP's compiler driver only. No verdict on anything:
block A run 1 is not an E3 row and gives no learning data (R332 Q-L3; it spends nothing).

## 1. Block A run 1, as data (NEXT 71 step 1): `docs/evidence/T-07b/e3a/run1/`
The owner's block A (2026-12-02T18:38:54Z to 18:39:40Z, at `aba501d`, run folder
`~/t07b-scratch/e3a/runs/e3l-20261202T183854Z`, serial sha256 `8b5cd486…`, 2749173 bytes) booted and ended
`=== CRASHLAB DONE rc=2`. No image and no raw serial log is committed; hashes, sizes and excerpts are.
- **Read checks.** `python3 -I -B docs/evidence/T-07b/e3a/run1/readcheck.py` (record `readcheck.txt`): exit 0,
  `readcheck=PASS (49 checks)`. It checks the build record (sha256 `fd0cc9bf…`, `build_e3a=OK`, clone-ref at
  `aba501d` clean, `trial=SAME` with its six parts, one `a2_sdp=PASS` line, the committed HAM record named), the block
  log (`block-e3a: HEAD aba501d`, the summary line, `run-block: block exit=0`, the run-time check PASS with execs
  checked 174, pinned QEMU programs traced 2, killed 0), the kept block file (`161a8961…`), run.txt (`qemu_rc=0
  stop_how=guest done_lines=1`, the serial hash and size, the image's three files equal to the build record's), the
  QEMU line against T-04d's (only the run folder's paths differ; the word diff changes 5 words), and the 13 od dumps
  the autorun printed against the build record's staged files, with A2's three (`ham`, `hamctrl`, `libham.so.2`)
  against lines 51, 53 and 47 of the committed HAM record, and the staged `rows.txt` and `e3-ham.conf` against their
  blobs at `aba501d`. As data: block log sha256 `9c2bfdac…` (2628 bytes), guard file `43a67427…` (292 bytes); the
  kernel log, 481 lines, 0 matching its fault and I/O-error pattern (the whole log since the WSL boot, R305). NEXT
  70's `blockcheck PASS (6 run forms, 0 deferred)` is not checked: no file the block wrote holds it.
- The facts it checks beyond NEXT 71's (time, commit, folder, serial hash) are NEXT 70's, as the owner pasted them
  to the lead. NEXT 70 is not committed (NEXT 71 replaces it); `e3a/run1/next-70-copy.txt` is the previous session's
  copy, `build/t07b/next-70-draft.txt` (sha256 `34438810…`), copied unchanged. Whether it is NEXT 70 byte for byte is
  UNVERIFIED: no file I have holds NEXT 70's sha256.
- **readcheck.py** is the previous session's file (written, not run; sha256 `bff3d724…` as it was left), read before
  it ran, then changed in four ways only: moved from `e3a/` to `e3a/run1/`; its repository path one folder deeper; its
  docstring names NEXT 71 and the NEXT 70 copy; three lines wrapped to 120 columns (its output before and after the
  wrap: `cmp` equal).
- **learned.py, as committed** (unchanged since stop 1a, `81524d74…`): `python3 -I -B docs/evidence/T-07b/e3/learned.py
  --rev aba501d --run ~/t07b-scratch/e3a/runs/e3l-20261202T183854Z` (record `learned.txt`): exit 0,
  `script_at_rev=same`, `learned=EMPTY kept_a=0 kept_b=0 listed_c=0 left_out=0 comments=31`. The policy section is 33
  lines: its header and 22 commented `mount_point` lines, no statement. The errors section holds two `dumper` lines
  (`/dev/slog2/stderr`, `/dev/slog2/stdout`). 0 driver or launcher lines, 0 HAM log lines.
- **The excerpt.** `python3 -I -B docs/evidence/T-07b/e3a/run1/excerpt.py > docs/evidence/T-07b/e3a/run1/excerpt.txt`:
  exit 0, `excerpt=OK lines_kept=231 dumps=13`. Every line of the serial log with its number, but the od lines inside
  the 13 dump sections (each section's BEGIN and END lines kept, with the number of lines left out). Line 54883
  `e3_rows: usage: e3_rows ROWS_FILE CONF_FILE` comes after the `e3_pidin` and `sshd_disable` sections and before the
  `secpol_generated_policy` section; line 54928 is `=== CRASHLAB DONE rc=2`. No `=== CRASHLAB BEGIN e3_rows` line: the
  usage line is printed before it (e3_rows.c `main`). Line 29, `Memory fault (core dumped)` after `---> Starting sshd`,
  is the lab images' known boot line (S-02 `e1/e1.md` lines 102-104: in all 134 committed serial logs then).
- The autorun starts the driver as `e3_rows "$D/e3/rows.txt" "$D/e3/e3-ham.conf"` (`e3/e3_autorun.sh` line 57: two
  arguments), so of `main`'s `argc != 3 || read_rows(argv[1]) != 0` only `read_rows` can have refused.

## 2. The try (NEXT 71 step 2): `docs/evidence/T-07b/e3/readers_try.sh` with `readers_harness.c`
`bash --norc docs/evidence/T-07b/e3/readers_try.sh red|green`. The harness holds no reader of its own. The try cuts
the readers from the C files by line ranges whose start and anchor must each match exactly once (or it refuses), and
the harness includes the cuts and calls them:
- `e3_rows.c` from `#define D "/data/crashlab"` to `static int nrows;` (settings, both structs, the globals), and
  from `static int word_ok(` to the `}` that ends `read_rows` (every function between: `word_ok`, at green `scn_ok`,
  `read_conf`, `read_rows`);
- `e3_launch.c`'s `read_restart_line`, whole; `main`'s declaration `char restart[256] = "";`; and `main`'s argument
  check, the line `if (argc != 2 || strcmp(argv[1], restart) != 0) {` (the harness closes its brace).
`E3_CONF` (the image's `/data/crashlab/e3/e3-ham.conf`) is given on the compiler's command line as the try's copy of
the committed file. The host cc compiles with `-std=gnu11 -O2 -Wall -Wextra -Werror`. Every program runs under `env -i`
with `PATH=/usr/bin:/bin` and `LC_ALL=C` and stdin `/dev/null`, except the filters that read the script's own pipes.
The try writes only under `build/t07b/readers`, which it removes and makes again first (a clean build each run).
- **red** reads the five files (`e3_rows.c`, `e3_launch.c`, `e3-ham.conf`, `rows-e3l.txt`, `rows-e3.txt`) from git
  at `aba501d`. **green** reads them from the working tree and prints whether each equals HEAD's blob. The harness is
  the working tree's in both. Both make the same 18 tries with the same wanted results (the fixed behaviour).
- **The committed inputs (4 tries):** `read_rows` on `rows-e3l.txt` and `rows-e3.txt`, accepted, with every row read
  back equal to the file's own row line; `read_conf` on `e3-ham.conf`, `rc=0` and its seven values equal to the
  file's seven `key=value` lines; `read_restart_line` on `e3-ham.conf` and then the argument check with one argument,
  the restart line (as HAM starts its `-s` program, `<launcher> <restart line>`, by e3_launch.c's header and the HAM
  guide it cites), accepted.
- **Seeds (14 tries):** NEXT 71's `../f0.scn`, `f0.scn.x`, `.scn`, `f0` and a 64-byte name (60 letters and `.scn`),
  and also `f0..scn`, `a/f0.scn`, `f0.SCN`: refused. The 63-byte name at the bound (59 letters and `.scn`): accepted.
  A label with a dot (`e3.a`) and N=0: refused, as at `aba501d` (nothing else is loosened). The launcher's argument
  check with no argument, two arguments, or another path: refused.
- **Data, no try:** `word_ok("f0.scn", 63, 0)`, the scenario check at `aba501d`; and a row whose scenario token is 64
  bytes (59 letters, `.scn5`) with no N field after it (section 6).
- The predicted red set was written into the script before the first run: `rows_e3l rows_e3 seed_f0 seed_63`.

## 3. Red at `aba501d`: `docs/evidence/T-07b/e3/readers-red.txt`
`bash --norc docs/evidence/T-07b/e3/readers_try.sh red > docs/evidence/T-07b/e3/readers-red.txt 2>&1`, exit 0:
```
readers_try: red: 14 of 18 tries gave what they should; not met: rows_e3l rows_e3 seed_f0 seed_63
red_set_as_predicted=yes (predicted: rows_e3l rows_e3 seed_f0 seed_63)
```
- `read_rows` gave `rows rc=-1 nrows=0` on both committed row files. The data line `word_ok_mode0 f0.scn 0` is the
  cause NEXT 71 names (line 223, mode 0 refuses `.`). `f0` was accepted and the 63-byte name refused, for the same
  reason.
- `read_conf` (`conf rc=0`, the seven values equal) and the launcher (`launch read=ok
  restart=/data/crashlab/bin/reference args=accepted`) accepted their committed input: no other reader refuses one,
  so the fix stays in `e3_rows.c` (NEXT 71 step 3).
- At red the label-dot and N=0 seeds are already refused by their scenario `f0.scn`; they test their own checks only
  at green, where the scenario is accepted.
- The first red run was made before the fix (`build/t07b/readers-red-draft.txt`, not committed). The recorded run
  above was made after one line was added to the script (it prints its own sha256, `c344ec81…`); the two outputs are
  equal but for that line (`diff build/t07b/readers-red-draft.txt <(sed 2d docs/evidence/T-07b/e3/readers-red.txt)`:
  no difference; the same for green's first run). The recorded red reads `aba501d`'s files from git, so the working
  tree's fix does not reach it.

## 4. The fix (NEXT 71 step 3): `docs/evidence/T-07b/e3/e3_rows.c` only
`git diff -U0 -- docs/evidence/T-07b/e3/e3_rows.c`, the whole change:
```
@@ -15 +15,2 @@
- * ROWS_FILE: one row per line, "<label> <scenario file under /data/crashlab/fixtures/> <N>", N in 1 .. 100000.
+ * ROWS_FILE: one row per line, "<label> <scenario file under /data/crashlab/fixtures/> <N>", N in 1 .. 100000; the
+ * label [A-Za-z0-9_-]{1,24}, the scenario [A-Za-z0-9_-]{1,59} followed by ".scn" (scn_ok, NEXT 71).
@@ -120,0 +122,15 @@ static int word_ok(const char *s, size_t max, int path)
+/* A row's scenario field (NEXT 71): [A-Za-z0-9_-]{1,59} (word_ok's mode 0 on the part before the suffix), then
+ * ".scn" exactly; so no '/' and no other '.'. */
+static int scn_ok(const char *s)
+{
+    char base[60];
+    size_t n = strlen(s);
+
+    if (n < 5 || n > 63 || strcmp(s + n - 4, ".scn") != 0) {
+        return 0;
+    }
+    memcpy(base, s, n - 4);
+    base[n - 4] = '\0';
+    return word_ok(base, 59, 0);
+}
+
@@ -223 +239 @@ static int read_rows(const char *path)
-            !word_ok(r->scn, 63, 0) || strchr(r->scn, '/') != NULL || r->n < 1 || r->n > 100000) {
+            !scn_ok(r->scn) || strchr(r->scn, '/') != NULL || r->n < 1 || r->n > 100000) {
```
- `scn_ok` takes 5 to 63 bytes, ending `.scn` exactly (`strcmp`, so case counts), and the part before the suffix
  through `word_ok`'s unchanged mode 0 with a cap of 59: `[A-Za-z0-9_-]{1,59}`, so no `/` and no other `.`. `n <= 63`
  also bounds the copy into `base[60]`.
- `read_rows` calls it in place of `word_ok(r->scn, 63, 0)`. The `strchr(r->scn, '/')` test stays as it was (now
  redundant). `word_ok`, the label's check, N's bounds, the `sscanf` widths, `read_conf` and the rest of the file are
  unchanged; the header comment states the row form.

## 5. Green, and the compile try
`bash --norc docs/evidence/T-07b/e3/readers_try.sh green > docs/evidence/T-07b/e3/readers-green.txt 2>&1`, exit 0:
`readers_try: green: 18 of 18 tries gave what they should; not met: none`. `rows-e3l.txt` read back as `row e3l1
f0.scn 150`, `rows-e3.txt` as `e3a`, `e3b`, `e3c` with `f0.scn` and 120, 150, 180. `e3_rows.c` is the working tree's
(`274edd9f…`, HEAD's blob differs); the other four files equal HEAD's.

The compile try (NEXT 71 step 4, R329), `bash --norc docs/evidence/T-07/compile-try.sh
docs/evidence/T-07b/e3/e3_rows.c docs/evidence/T-07b/e3/e3_launch.c` (each compile in a subshell under `env -i` with
the SDP's two variables, the lab's qcc warning flags, `-c`; record `e3/compile-try-fix2.txt`): `ntox86_64-gcc
(QNX8.0.0-rfe1c11236e8a392fdc575fe111bbc8aa4f10d82b-500) 12.2.0`, `e3_rows.c` (`274edd9f…`) exit=0, `e3_launch.c`
(`eab5c3af…`, unchanged) exit=0, `overall=OK`.

## 6. Finding F-1 (data; nothing changed)
`sscanf`'s widths cut an over-long token instead of refusing the row. Green's data line: the row `s1 <59
letters>.scn5`, with no N field, is read as scenario `<59 letters>.scn` and N = 5 (`rows rc=0 nrows=1`); at red the
same row was refused only because of the `.`. The label's `%24s` cuts in the same way (read in the source, not run).
No committed row file has such a row, so it changes nothing for blocks A and B. NEXT 71 step 3 names one change, so
this one is not made. A possible fix, for the lead's ruling: refuse a row whose label or scenario token fills its
`sscanf` width and is followed by a character other than a space or the line's end (with `%n`), and add that seed.

## 7. What this does not show (UNVERIFIED)
- Everything in `e3_rows` after `read_conf` and `read_rows` (HAM's start, the `pidin` parse in `find_ctl`, the libham
  calls, the views), and everything in `e3_launch` after its argument check, has not run on the target; block A's
  rerun is their first run. The try covers only the readers of committed inputs, as NEXT 71 names them.
- The arguments HAM really gives its `-s` program: the try uses e3_launch.c's header (`<launcher> <restart line>`,
  from the HAM guide), not a HAM run.
- The try runs on the host's gcc 13.3 and glibc; the image runs qcc's gcc 12.2 build on QNX's libc. That `sscanf`,
  `strcmp` and `fgets` treat these inputs the same way there is assumed, not shown.

## 8. Before the owner's rerun (NEXT 71 step 5)
`build-e3a.sh` refuses to start while `~/t07b-scratch/e3a` exists, and `~/t07b-scratch/e3a-a2stop` is taken already.
So the owner moves run 1's folder aside under a new name, for example `mv ~/t07b-scratch/e3a
~/t07b-scratch/e3a-run1`, then runs the same command as before, at the commit that holds this file:
```
bash docs/evidence/T-07b/build-e3a.sh HEAD && tools/loop/run-block.sh docs/evidence/T-07b/block-e3a.sh
```
`readcheck.py` and `excerpt.py` read run 1's files at `~/t07b-scratch/e3a`; after the move they rerun only with that
path changed (their records are committed here).

## 9. Lesson for the report
A scratch reader is tried on its committed inputs before a block, not only compiled: e3_rows compiled clean at stop 1a
(`e3/compile-try.txt`) and still refused `f0.scn`, the one scenario both its row files name (T-07b block A run 1).

## 10. The suite and the files
The suite: `timeout 3700 bash --norc docs/evidence/T-07b/suite-fix2.sh` (`suite-fix1a.sh` with this stop's names;
R311's check before, R305's after; the hash list of the files below checked after the run). Its records
(`suite-fix2-host.txt`, `-hero.txt`, `-times.txt`, `suite-fix2-files.sha256`) and its summary `suite-fix2.txt` are
written after this file and are not in the list below.

Changed: `docs/evidence/T-07b/e3/e3_rows.c`, `c9cdd1488fd8e3c8ccd916437d247f2eb015e9d2837c0e15fe2c8d54a5c37e9f` at
`aba501d`, now:
    274edd9f00f478fd88da60373a564f695b21b42d72be2271123f14f24b748dcb  docs/evidence/T-07b/e3/e3_rows.c
New:
    17755ab58c8006e2583b646f503ec39ade46ae3dd9d0188809c0fb9a169d40ac  docs/evidence/T-07b/next-71.txt
    2496bc6404a1c479eac3c60342ce46e120802705be0ee611a1ba6829ef16be12  docs/evidence/T-07b/e3a/run1/readcheck.py
    b9765bc32247e6f6951f1fe08c38dd2af47c2b5971d58a11bb45827c0f1d7fbd  docs/evidence/T-07b/e3a/run1/readcheck.txt
    4405393e819f796709340eceb840ce99c1bdfde61432ef555a3440ee66445cda  docs/evidence/T-07b/e3a/run1/learned.txt
    1b33bbb494ca5f6b3239b596ec628d84e62baba498102591b8615e631e6bb4ec  docs/evidence/T-07b/e3a/run1/excerpt.py
    a9fd0b5cfd5be01b040c31a1ebf3229ae81a3b9dc7f410635b66dec33dcfe16f  docs/evidence/T-07b/e3a/run1/excerpt.txt
    34438810fd1cbefe31da23d17adb8705720666dbf2ca819dddb001302db2a96d  docs/evidence/T-07b/e3a/run1/next-70-copy.txt
    c344ec81f4cdff1b9bcc92b83503bc9a69c14f6d95be44bdae7f3a2054dbf6e4  docs/evidence/T-07b/e3/readers_try.sh
    68adea76365802948474e40582fbd221739d12b9241a5d7c1a23bcc8e06c10b0  docs/evidence/T-07b/e3/readers_harness.c
    17824567c66d137e274f74a1413d7a7ea7f7c8e86b053944a46c0934e0c4d8e6  docs/evidence/T-07b/e3/readers-red.txt
    d04733d7860fc7f001fc9312d4b0934926b3bdbd567c740b75fdc4e1273972c0  docs/evidence/T-07b/e3/readers-green.txt
    a237c764822b62ada5f2a55477f788ac1be11df18bfdbe96d1d6ce77cf2417df  docs/evidence/T-07b/e3/compile-try-fix2.txt
    c13695c99752ab8ec5a9f912c0acfb3c3a371d2bd016f683d6f8eb3e512f6718  docs/evidence/T-07b/suite-fix2.sh
Unchanged (R335's listing):
    161a896153fc9ac1e419da9aebdb88ef8096e3019a5857b0cb9027e28f92bb36  docs/evidence/T-07b/block-e3a.sh
    0e245f66001123f00ab8ae1415ec09cb7f73ae74ef0916986d7052d06cb2a5f8  docs/evidence/T-07b/e3a-run.sh
`build-e3a.sh` (`511ddc65…`), `e3_launch.c`, `e3-ham.conf`, `rows-e3l.txt`, `rows-e3.txt`, `e3_autorun.sh` and
`learned.py` are unchanged too. `next-71.txt` is NEXT 71 byte for byte: the terminal showed `<` and `>` as `&lt;`
and `&gt;`; the `<`/`>` form hashes to next.sh's printed `17755ab5…`.
