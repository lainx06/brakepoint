# T-04f stop A7b: the README's order fixed (R295); a7.sh follows it; the owner's second A7 run

Card `docs/tasks/T-04f.md`, A7 ruling R295 (`3fea79e`). NEXT 37 (2026-11-27). Builder: Opus 5.5 / high, fresh
session (compaction: see the hand-off line). Fix commit: `dd269ae`. This note's commit: the one that adds it, with the
trial records.

No code, `docs/checker-rules.md`, CONTEXT.md, threshold, committed run, verdict, report or `tests/baseline/` file was
changed. Nothing was pushed or tagged; QEMU was not run; no network was used.

## 0. A7's first try (R295): kept as `docs/evidence/T-04f/a7-run1/`

The owner's run of 2026-11-26 (`a7.sh` `4263c95f...` at `29b5df1`, OUT `~/t04f-a7`): `A7 FAIL`, step 4 (`make
host-test`, which that order ran after step 2 had loaded the SDP) exit 2, `host-test: FAIL (101 failures, 0 errors)`;
every other step exit 0, the lab run `COMPLETE` with `TESTS total=15 pass=15 fail=0 inconclusive=0`. The first failure's
text (`a7-run1/a7-log/step4.txt` line 1711): `build_tools: refusing: the make running this Makefile is
~/qnx800/host/linux/x86_64/usr/bin/make, neither /usr/bin/make nor the SDP's make (<QNX_HOST>/usr/bin/make); run the
build with one of them (T-01c)`. Cause: R295 (the README's order).

Copied by `docs/evidence/T-04f/copy_a7_run.py` (new, in the fix commit):
```
env -i HOME="$HOME" PATH=/usr/bin:/bin python3 -I -B docs/evidence/T-04f/copy_a7_run.py ~/t04f-a7 lab-20261126T235916Z docs/evidence/T-04f/a7-run1
copy_a7_run: files=22 scan=clean (home path, login name as a word)
```
`a7-run1/a7-log/` (9 files): the home folder written as `~` (`str.replace` on the bytes; 158 replacements, in steps 1,
2, 3, 4 and 7). `a7-run1/run/` (13 files): the clone's `docs/evidence/T-04f/runs/lab-20261126T235916Z/`, byte for byte
(no file there held the home path; the tool refuses if one does, since the run's own hashes cover its files).
`a7-run1/copy.txt` lists each file's source and copy SHA-256 (`run_byte_identical=13`). The source counts, listed for
this note: `ls ~/t04f-a7/a7-log | wc -l` 9; `find .../lab-20261126T235916Z -type f | wc -l` 13. The run is not added to
`docs/verify-runs.txt` and is not a verdict record (as R294 QA2 for the second run's).

## 1. The README (fix commit)

GNU `diff -U0` of `build/t04f/README-3fea79e.md` (made by `git show 3fea79e:README.md`) and the fix commit's
README.md:
```
--- build/t04f/README-3fea79e.md
+++ README.md
@@ -113 +113,3 @@
-The commands, in order:
+The commands, in order. Steps 1 to 4 run in a terminal where the SDP is not loaded: the host tests build with a fake SDP
+of their own, and with the real one loaded its make is first on PATH and their builds refuse it
+(`docs/evidence/T-04f/a7-run1/`).
@@ -118,5 +120,5 @@
-| 2 | `. <your SDP folder>/qnxsdp-env.sh` | The SDP's own script: sets `QNX_HOST` and `QNX_TARGET`, puts the SDP's tools (its make included) first on PATH | it prints `QNX_HOST=`, `QNX_TARGET=` and `MAKEFLAGS=` lines; exit 0 | no |
-| 3 | `make check-prereqs` | Prints where each tool is, its version, disk and memory. Changes nothing | exit 0 | no: it prints the version of the QEMU found on PATH, whatever its hash, and runs no git (`Makefile` 247-258) |
-| 4 | `make host-test` | The host tests (Python and C; no QNX needed); about 11 minutes here | exit 0; each `host-test` line says `PASS (... tests, 0 skipped)` | git: yes, its test T20 fails unless `/usr/bin/git` is the pinned file (`tests/host/test_t01c_build_chain.py` 364-371); QEMU: no, its tests run stand-ins for QEMU, never QEMU |
-| 5 | `make hero-test` | The demo page's script, under nodejs | `hero-test: PASS (... tests, 0 skipped)`, exit 0 | no: nodejs and python3 only (`Makefile` 812-817) |
-| 6 | `./verify.sh --evidence-only` | Checks the eight committed runs of `docs/verify-runs.txt` again, without QNX: their records, the checker's verdicts, the replays and the reports. Needs about 390 MB of temporary space | its summary, exit 0 | no: it runs the git found on PATH (`verify.sh` 87; `host/src_stamp.py` 197-198) and no QEMU; the runs' QEMU is checked against the lock's text, not run |
+| 2 | `make host-test` | The host tests (Python and C; no QNX needed); about 11 minutes here | exit 0; each `host-test` line says `PASS (... tests, 0 skipped)` | git: yes, its test T20 fails unless `/usr/bin/git` is the pinned file (`tests/host/test_t01c_build_chain.py` 364-371); QEMU: no, its tests run stand-ins for QEMU, never QEMU |
+| 3 | `make hero-test` | The demo page's script, under nodejs | `hero-test: PASS (... tests, 0 skipped)`, exit 0 | no: nodejs and python3 only (`Makefile` 812-817) |
+| 4 | `./verify.sh --evidence-only` | Checks the eight committed runs of `docs/verify-runs.txt` again, without QNX: their records, the checker's verdicts, the replays and the reports. Needs about 390 MB of temporary space | its summary, exit 0 | no: it runs the git found on PATH (`verify.sh` 87; `host/src_stamp.py` 197-198) and no QEMU; the runs' QEMU is checked against the lock's text, not run |
+| 5 | `. <your SDP folder>/qnxsdp-env.sh` | The SDP's own script: sets `QNX_HOST` and `QNX_TARGET`, puts the SDP's tools (its make included) first on PATH | it prints `QNX_HOST=`, `QNX_TARGET=` and `MAKEFLAGS=` lines; exit 0 | no |
+| 6 | `make check-prereqs` | Prints where each tool is, its version, disk and memory. Changes nothing | exit 0 | no: it prints the version of the QEMU found on PATH, whatever its hash, and runs no git (`Makefile` 247-258) |
@@ -126,4 +128,4 @@
-Steps 3 to 6 have been run in this repository's sandbox, on this computer only: none was tried on another computer.
-A run that does not finish cleanly is INCONCLUSIVE, never PASS, and `make lab` exits 2. `make help` lists every other
-target. Each run records the SDP version, QEMU's and qcc's versions, the exact commands and the SHA-256 of every binary
-in its `env.txt`, `commands.txt` and `deploy-manifest.txt`.
+Steps 2 to 4 and 6 have been run in this repository's sandbox, on this computer only: none was tried on another
+computer. A run that does not finish cleanly is INCONCLUSIVE, never PASS, and `make lab` exits 2. `make help` lists
+every other target. Each run records the SDP version, QEMU's and qcc's versions, the exact commands and the SHA-256 of
+every binary in its `env.txt`, `commands.txt` and `deploy-manifest.txt`.
```

What changed, and only that:
- The rows' order: host steps first (2 `make host-test`, 3 `make hero-test`, 4 `./verify.sh --evidence-only`), then
  5 the SDP, 6 `make check-prereqs`, 7 `make lab`, 8 `make a6-check`. Each moved row is its old row byte for byte but
  its number (checked by script: `rows=8 identical_after_number=8`, section 3).
- The sentence, after "The commands, in order": steps 1 to 4 run in a terminal where the SDP is not loaded, and why,
  citing `docs/evidence/T-04f/a7-run1/`. Its facts: the scratch helper puts the fake SDP's folders before the caller's
  PATH and sets `QNX_HOST` to the fake SDP (`tests/host/scratch_repo.py` 249-250), its `make` is found on PATH unless
  `minimal_env` (286), so with the real SDP loaded the real SDP's make runs the build, which the build refuses (the
  line above; T-01d `stop-a5.md` section 3.2 recorded the same).
- "Steps 3 to 6 have been run in this repository's sandbox" becomes "Steps 2 to 4 and 6" (the same four commands,
  renumbered); the paragraph and the sentence's paragraph refilled to 120 columns (words unchanged, checked by the
  script that refilled them).

## 2. a7.sh (fix commit)

GNU `diff -U0` of `build/t04f/a7.before-a7b.sh` (a copy made before the edit; `cmp` with `git show
3fea79e:docs/evidence/T-04f/a7.sh`: equal) and the fix commit's:
```
--- build/t04f/a7.before-a7b.sh
+++ docs/evidence/T-04f/a7.sh
@@ -2,2 +2,3 @@
-# a7.sh: card T-04f's acceptance item A7 (R292, R293): the README's "Build and run" steps 1-8, in order, on a fresh
-# clone, each judged by its exit status against the README's "It ends with" column, which says exit 0 for every step.
+# a7.sh: card T-04f's acceptance item A7 (R292, R293, R295): the README's "Build and run" steps 1-8, in order, on a
+# fresh clone, each judged by its exit status against the README's "It ends with" column, which says exit 0 for every
+# step. Steps 2-4 (the host steps) run before step 5 loads the SDP (R295).
@@ -5 +6 @@
-#   bash a7.sh SRC OUT            the owner's run, in the Ubuntu terminal app: steps 1-8; step 2 sources
+#   bash a7.sh SRC OUT            the owner's run, in the Ubuntu terminal app: steps 1-8; step 5 sources
@@ -7 +8 @@
-#   bash a7.sh --trial SRC OUT    the builder's sandbox trial: steps 1 and 3-6 only (no SDP, no QEMU there)
+#   bash a7.sh --trial SRC OUT    the builder's sandbox trial: steps 1-4 and 6 only (no SDP, no QEMU there)
@@ -14 +15 @@
-# Refusals, before anything is written (exit 2): QNX_HOST or QNX_TARGET set (step 2 sets them), a GIT_* variable set,
+# Refusals, before anything is written (exit 2): QNX_HOST or QNX_TARGET set (step 5 sets them), a GIT_* variable set,
@@ -24 +25 @@
-# `A7 TRIAL steps 1,3-6 PASS|FAIL`. Exit 0 for PASS, 1 for FAIL or INCONCLUSIVE, 2 for a refusal.
+# `A7 TRIAL steps 1-4,6 PASS|FAIL`. Exit 0 for PASS, 1 for FAIL or INCONCLUSIVE, 2 for a refusal.
@@ -45 +46 @@
-[ -z "${QNX_HOST+x}" ] && [ -z "${QNX_TARGET+x}" ] || die "QNX_HOST or QNX_TARGET is set: start from a new terminal (the README's step 2 sets them)"
+[ -z "${QNX_HOST+x}" ] && [ -z "${QNX_TARGET+x}" ] || die "QNX_HOST or QNX_TARGET is set: start from a new terminal (the README's step 5 sets them)"
@@ -77,5 +78,5 @@
-  [2]='`. <your SDP folder>/qnxsdp-env.sh`'
-  [3]='`make check-prereqs`'
-  [4]='`make host-test`'
-  [5]='`make hero-test`'
-  [6]='`./verify.sh --evidence-only`'
+  [2]='`make host-test`'
+  [3]='`make hero-test`'
+  [4]='`./verify.sh --evidence-only`'
+  [5]='`. <your SDP folder>/qnxsdp-env.sh`'
+  [6]='`make check-prereqs`'
@@ -85 +86 @@
-declare -A LIMIT=([1]=600 [3]=300 [4]=3600 [5]=900 [6]=3600 [7]=4800 [8]=900)
+declare -A LIMIT=([1]=600 [2]=3600 [3]=900 [4]=3600 [6]=300 [7]=4800 [8]=900)
@@ -137 +138,6 @@
-# step 2: `. <your SDP folder>/qnxsdp-env.sh`, sourced into this shell (it sets the environment of steps 3-8)
+# steps 2-4, before the SDP is loaded (R295: the host tests' scratch builds refuse the real SDP's make)
+run_step 2 make host-test
+run_step 3 make hero-test
+run_step 4 ./verify.sh --evidence-only
+
+# step 5: `. <your SDP folder>/qnxsdp-env.sh`, sourced into this shell (it sets the environment of steps 6-8)
@@ -139 +145 @@
-  not_run 2 trial
+  not_run 5 trial
@@ -141 +147 @@
-  printf 'command: . %s\n' "$(tilde "$sdp_env")" > "$log/step2.txt"
+  printf 'command: . %s\n' "$(tilde "$sdp_env")" > "$log/step5.txt"
@@ -143 +149 @@
-  . "$sdp_env" >> "$log/step2.txt" 2>&1 < /dev/null
+  . "$sdp_env" >> "$log/step5.txt" 2>&1 < /dev/null
@@ -146,2 +152,2 @@
-  printf 'exit=%s\n' "$rc" >> "$log/step2.txt"
-  step_line 2 "$rc"
+  printf 'exit=%s\n' "$rc" >> "$log/step5.txt"
+  step_line 5 "$rc"
@@ -150,4 +156 @@
-run_step 3 make check-prereqs
-run_step 4 make host-test
-run_step 5 make hero-test
-run_step 6 ./verify.sh --evidence-only
+run_step 6 make check-prereqs
@@ -160 +163 @@
-  printf 'A7 TRIAL steps 1,3-6 %s\n' "$verdict" | tee -a "$log/a7.txt"
+  printf 'A7 TRIAL steps 1-4,6 %s\n' "$verdict" | tee -a "$log/a7.txt"
```

Only its rows and order: the `CELL` map (each README row's command cell) and the `LIMIT` map renumbered, each command
keeping its time limit (host-test 3600 s, hero-test 900, verify.sh 3600, check-prereqs 300); steps 2-4 run before
step 5 sources the SDP; the trial runs steps 1-4 and 6 (the same five commands as before) and prints `A7 TRIAL steps
1-4,6`; the comments and the `QNX_HOST` refusal name step 5. SHA-256
`89259ca90cf1237e740cce16b0d84e350cf8859192f2e0528426591a6157ec26`.

## 3. The branch record and the sandbox trial

`a7-branches.sh` (fix commit) follows the new numbers (the trial's label; the row-change case is row 2) and is
stricter in two places: the stub's steps print `QNX_HOST`, so the record shows it empty in steps 2-4 and set in steps
6-8 of the owner path; and a new case runs a7.sh on the stub with the README of `3fea79e` (the old order), which a7.sh
refuses. `a7b-branches.txt`: every case as expected; the lines that show the order:
```
step2: stub host-test QNX_HOST=
step3: stub hero-test QNX_HOST=
step4: stub verify QNX_HOST=
step6: stub check-prereqs QNX_HOST=/stub/host
step7: stub lab QNX_HOST=/stub/host
step8: stub a6-check QNX_HOST=/stub/host
--- case: README in the order before R295 (SDP at step 2)
A7 refused: README.md at 26ef37cd... has 0 rows starting "| 2 | `make host-test` |" (1 needed)
```

The sandbox trial at the fix commit (`a7b-trial.txt`, its command in the first line; `a7b-trial-log/`, the home
folder as `~`), the tree clean, a7.sh run from its committed path:
```
A7 room: disk_free_bytes=945672437760 (needed 20000000000) mem_available_kib=19068440 (needed 4194304)
A7 1 exit=0 expected=0 PASS
A7 2 exit=0 expected=0 PASS
A7 3 exit=0 expected=0 PASS
A7 4 exit=0 expected=0 PASS
A7 5 not run (trial)
A7 6 exit=0 expected=0 PASS
A7 7 not run (trial)
A7 8 not run (trial)
A7 TRIAL steps 1-4,6 PASS
A7 log: ~/dev/crashlab/build/t04f/a7b-trial/a7-log
a7.sh exit=0
```
`a7b-trial-log/a7.txt` records `src_head=dd269aee5a8e5b977376adc3e471e386a537552b`, `a7_sh_sha256=89259ca9...` (the hash
above), git 2.43.0 at `/usr/bin/git` and GNU Make 4.3 at `/usr/bin/make`. Step 2 printed `host-test: PASS (1560 tests,
0 skipped)` and PASS for each of the 8 tools folders (11 min 4 s, from the step logs' modification times); step 3
`hero-test: PASS (56 tests, 0 skipped)`; step 4 the same totals as the first trial and the plan's run, `PASS 117, FAIL
10, INCONCLUSIVE 0`, exit 0; step 6 printed `MISSING` 3 times (no SDP in the sandbox) and exited 0, as before. The
sandbox has no SDP, so the trial cannot show the real SDP's make being kept out of step 2: that is the owner's run.

The rows check (`a7b-rows.txt`, made by `a7b_rows.py`, both in this note's commit; it was first run as an inline
script before the fix commit, with the same output): `rows=8 identical_after_number=8`, exit 0.

## 4. A2, A3 and the suite

- A2 (`a2-a7b.txt`, at the fix commit's tree): the same hits as at QF2 (`a2-qf2.txt`, compared by `diff`, no
  difference past the header): README.md none; `docs/controller-guide.md` 60-63 and 76, quoted records and the
  runner's option.
- A3 (`freeze-a7b.txt`): `env -i HOME="$HOME" PATH=/usr/bin:/bin python3 -I -B host/freeze_check.py . T-04f` printed
  `checker_v7_changed_files=0`, exit 0.
- The suite before the fix commit (`suite-a7b.txt`, `suite-a7b-host.txt`, `suite-a7b-hero.txt`): `host-test: PASS
  (1560 tests, 0 skipped)` and PASS for each of the 8 `docs/evidence/*/tools` folders, `host-test exit=0`;
  `hero-test: PASS (56 tests, 0 skipped)`, `hero-test exit=0`.
- The suite before this note's commit: `suite-a7b-note.txt` and its two files (their result lines, written after the
  run).
- A5: the fix commit lists README.md and `docs/evidence/T-04f/` paths only; this note's commit, `docs/evidence/T-04f/`
  paths only.

## 5. The owner's second A7 (in the Ubuntu terminal app, not VS Code's; after the lead has read the a7.sh diff)

One command per line:
```
cd ~
git -C ~/dev/crashlab status --porcelain
bash ~/dev/crashlab/docs/evidence/T-04f/a7.sh ~/dev/crashlab ~/t04f-a7b
```
The second line must print nothing. Start from a new terminal (a7.sh refuses `QNX_HOST` already set). The run takes
about 11 minutes for `make host-test`, then the lab run's build and boot (QEMU's limit is 1200 s); it needs QNX's
licence (step 7) and changes nothing outside `~/t04f-a7b`. Please paste its `A7` lines back. After it: the copy of
`~/t04f-a7b` into `docs/evidence/T-04f/a7/` (R294 QA2), with `copy_a7_run.py`.

## 6. UNVERIFIED (not run)

Steps 5, 7 and 8 in the new order (the second A7 is their first run in it). Any step on a computer other than this one.
The peak memory of any step. That the real SDP's make stays out of steps 2-4 in the owner's terminal (the sandbox has
no SDP; the stub shows only that a7.sh sources the SDP script after step 4).
