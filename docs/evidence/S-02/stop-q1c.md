# S-02 stop Q1c: build-q1.sh's trial comparison (R304)

Builder: Opus 5.5 / xhigh. Card `docs/tasks/S-02.md` with R304 (the owner's second step-B run). Instruction: NEXT.md
number 43. A fresh session, started from `~/crashlab-resume.md`; compaction: none. After the first suite run for this
note crashed (section 6), a second fresh session (Opus 5.5; compaction: none) recorded that run and the owner's machine
check, under R305, in section 6 and its new files; it changed only this sentence and section 6 of this note. After
R306, a third fresh session (Opus 5.5 / xhigh; NEXT.md number 44; compaction: none) added the owner's EXPO-off step
and run 4 to section 6, with new files (commit `c7de002`), then R306's re-checks as section 7; it changed only this
sentence, section 6 before `c7de002`, and section 7. Every
file of this note is under `docs/evidence/S-02/`; `locks/card` stays `T-04f`. Nothing was built and no QEMU ran at this
stop; no SDP tool ran.

## 1. What the second run showed (R304)
The owner's second run of `q1/build-q1.sh` (at `76ef222`, script `369709fa...`, 2026-11-28 16:04:28Z to 16:04:42Z)
ended `trial=DIFFERS` and `build_q1=OK`; nothing was booted. Read in the sandbox from `~/s02-scratch` (record
`records/build-q1.txt`, SHA-256 `ed0ad511fa9f7839e4141dc7326704d5adfeea1546ddf39014d40607ed40c211`), as R304 says:
- `trial-cmp/list-diff.txt`: only lines 114-115 of the 117-line listing, `Image SHA512=` and `Image cksum=`.
- `diff trial-cmp/files-clone.txt trial-cmp/files-trial.txt`: only `./proc/boot/build.date` (98 entries each); the two
  files are 26 bytes each, `2026-11-28T11:04:36-05:00` and `2026-11-28T11:04:39-05:00`, each with one newline (`od -c`).
- `trial_build_files=same` (17 files of `output/build/` but `build.date`).
- **Finding (information):** the listing has no `Checksums:` line, so R303's left-out line matched nothing in this
  run (`trial_ifs_checksums clone=[] trial=[]`). The listing ends with four digest lines: `Image SHA512=` (128 hex
  digits), `Image cksum=0x` (8 hex digits), `Startup SHA512=` and `Startup cksum=`; the two Startup lines were the
  same in both listings and stay compared. The QNX 8.0 Utilities Reference's dumpifs example does print
  `Checksums: image=0x6d5fb484 startup=0x274d7c89` (its page text, line 215, read again at this stop): the SDP's
  installed dumpifs prints a different form from its documentation's example. `stop-q1b.md` section 2 quoted the
  documentation correctly; its expectation of the tool's output was wrong. See question Q-Q1c-1.

## 2. The change (commit `295c507`): the trial comparison only
`q1/build-q1.sh` is now SHA-256 `2b573ea66bae3c5b1a13beb0fc020381fa530eb10bef4204fedbd9f5b4be5304` (335 lines;
`bash -n` passes). Only step 3's comparison and the header comment that describes it change:
- **Listing (t1):** compared without the `Checksums:` line (R303, kept) and without the `Image SHA512=` and
  `Image cksum=` lines, each left out only in its exact form: `Image SHA512=` and 128 lowercase hex digits, and
  `Image cksum=0x` and 1 to 8 lowercase hex digits (`grep` under `LC_ALL=C`).
- **Guard g1 (my reading of "exactly these"; stricter than R304's text, tested):** each listing holds exactly one
  line of each exact form and no other line starting with `Image SHA512=` or `Image cksum=`; otherwise
  `trial=DIFFERS`. So at most those two lines are left out of each listing.
- **Extracted files (t2):** compared without the one line `<sha256>  ./proc/boot/build.date` of each file list.
- **Guard g2 (R304):** in both extracted trees `proc/boot/build.date` is a plain file (not a link), and its whole
  content is one line `YYYY-MM-DDThh:mm:ss` then `+` or `-` then `hh:mm`, then one newline (Python `re.fullmatch` on
  its bytes, ASCII digits; no calendar check), and that line is the only line left out of each file list (a count:
  without it a `proc/boot` reached through a link would pass unlisted); otherwise `trial=DIFFERS`.
- **Decision:** `trial=SAME` only when t1, t2 and t3 are `same` and g1 and g2 are `ok`.
- **Record, as data:** `trial_ifs_image_lines=<ok|failed> clone=[<both lines>] trial=[<both lines>]` and
  `trial_build_date=<ok|failed> clone=[<date>] trial=[<date>] lines_left_out clone=<n> trial=<n>`; when a guard fails
  the brackets say why (the counts, "missing or not a plain file", or the bytes and SHA-256 of a malformed file), never
  the raw text. The `say` line names all five terms. The files compared are new (`trial-cmp/list-*-cmp.txt`,
  `files-*-cmp.txt`); `list-*.txt` and `files-*.txt` are kept whole, and `list-diff.txt` is the diff of what is compared.
- Unchanged: every other step; the E1-against-clone listing line (data, still with its Image lines);
  `digest_check=not_run`; the block `q1/block-q1.sh` (`6c0cedc9...`, still listed) and `q1/e1-run.sh`
  (`baa7b821...`). From the record, `e1-run.sh` and `e1_readout.py` read the whole lines `trial=SAME` and
  `build_q1=OK` and the `file <role> ...` lines of E1's image files (read at this stop: `e1-run.sh` lines 30, 38-39;
  `e1_readout.py` lines 226, 236-238); the change adds no `file` line and no line starting `trial=`.
- The whole diff (`q1c/build-q1.diff`, GNU `diff -U0`):

```
# S-02 NEXT 43 (R304): GNU diff -U0 of docs/evidence/S-02/q1/build-q1.sh, committed at e3fb374 (sha256 369709fa9693590378f28219f0b1df1a602782f4c3fdf95c938478a2e65285b0) against this change (sha256 2b573ea66bae3c5b1a13beb0fc020381fa530eb10bef4204fedbd9f5b4be5304)
# $ diff -U0 --label build-q1.sh@e3fb374 --label build-q1.sh@R304 <committed copy> docs/evidence/S-02/q1/build-q1.sh
--- build-q1.sh@e3fb374
+++ build-q1.sh@R304
@@ -25,3 +25,5 @@
-# the plain listing, is the same but for its Checksums line (R302, step 3 below), (2) every file `dumpifs -x`
-# extracts has the same SHA-256 and the same file list,
-# and (3) every file of output/build/ but build.date (mkqnximage's date stamp) is byte-equal. The bytes of ifs.bin,
+# the plain listing, is the same but for its Checksums line (R302) and its two image-wide lines Image SHA512= and
+# Image cksum= (R304), (2) every file `dumpifs -x` extracts but proc/boot/build.date (R304) has the same SHA-256 and
+# the same file list, (3) every file of output/build/ but build.date (mkqnximage's date stamp) is byte-equal, and
+# (4) R304's guards hold: each listing has exactly one of each image-wide line in its form, and build.date is a plain
+# file in both images holding one line YYYY-MM-DDThh:mm:ss[+-]hh:mm (step 3 below). The bytes of ifs.bin,
@@ -215,0 +218,52 @@
+# R304 (the owner's second run, at 76ef222: trial=DIFFERS, build_q1=OK): the two images differed only in
+# proc/boot/build.date, which holds the build's time (mkqnximage's date stamp, which (3) leaves out of output/build/),
+# and in the listing's two image-wide lines Image SHA512= and Image cksum=, digests over every byte of the image, which
+# the date stamp changes. That run's listing had no Checksums line (trial_ifs_checksums clone=[] trial=[]); its other
+# two digest lines, Startup SHA512= and Startup cksum=, were the same and stay compared. Decided after seeing that
+# run's difference: the trial leaves out exactly these, each written into the record as data, under guards: each
+# listing holds exactly one Image SHA512= line (128 hex digits) and one Image cksum= line (0x and 1-8 hex digits) and
+# no other line starting so, and build.date is a plain file in both images holding exactly one line of the form
+# YYYY-MM-DDThh:mm:ss[+-]hh:mm, the only line left out of each file list. Otherwise trial=DIFFERS.
+noimg() {   # noimg IN OUT: IN without its Image SHA512= and Image cksum= lines, each only in its exact form (R304)
+  LC_ALL=C grep -v -E -e '^Image SHA512=[0-9a-f]{128}$' -e '^Image cksum=0x[0-9a-f]{1,8}$' -- "$1" > "$2"
+}
+imglines() {   # imglines LISTING: its two image-wide lines if it holds one of each in its exact form and no other line
+  # starting with "Image SHA512=" or "Image cksum=" (R304); otherwise the counts, and status 1
+  local a b n
+  n=$(LC_ALL=C grep -c -E '^Image (SHA512|cksum)=' -- "$1")
+  a=$(LC_ALL=C grep -c -E '^Image SHA512=[0-9a-f]{128}$' -- "$1")
+  b=$(LC_ALL=C grep -c -E '^Image cksum=0x[0-9a-f]{1,8}$' -- "$1")
+  if [ "$n $a $b" != "2 1 1" ]; then echo "not one of each: image_lines=$n sha512_form=$a cksum_form=$b"; return 1; fi
+  LC_ALL=C grep -E '^Image (SHA512|cksum)=' -- "$1" | paste -s -d ' '
+}
+nodate() {   # nodate IN OUT: a file list without its ./proc/boot/build.date line (R304)
+  LC_ALL=C grep -v -x -E '[0-9a-f]{64}  \./proc/boot/build\.date' -- "$1" > "$2"
+}
+bdate() {   # bdate DIR: the date in DIR/proc/boot/build.date if it is a plain file holding exactly one line of the
+  # form YYYY-MM-DDThh:mm:ss[+-]hh:mm (R304); otherwise why not, and status 1
+  local f=$1/proc/boot/build.date
+  if [ -L "$f" ] || [ ! -f "$f" ]; then echo "missing or not a plain file"; return 1; fi
+  python3 -I -c 'import hashlib, re, sys
+d = open(sys.argv[1], "rb").read()
+m = re.fullmatch(rb"(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}[+-]\d{2}:\d{2})\n", d)
+if m is None:
+    print("not one line of the form: bytes=%d sha256=%s" % (len(d), hashlib.sha256(d).hexdigest()))
+    sys.exit(1)
+print(m.group(1).decode())' "$f"
+}
+noimg "$X/list-clone.txt" "$X/list-clone-cmp.txt"
+noimg "$X/list-trial.txt" "$X/list-trial-cmp.txt"
+nodate "$X/files-clone.txt" "$X/files-clone-cmp.txt"
+nodate "$X/files-trial.txt" "$X/files-trial-cmp.txt"
+for f in list-clone-cmp.txt list-trial-cmp.txt files-clone-cmp.txt files-trial-cmp.txt; do
+  [ -s "$X/$f" ] || stop "the trial comparison $f is empty"
+done
+g1=ok
+ic=$(imglines "$X/list-clone.txt") || g1=failed
+it=$(imglines "$X/list-trial.txt") || g1=failed
+g2=ok
+dc=$(bdate "$X/x-clone") || g2=failed
+dt=$(bdate "$X/x-trial") || g2=failed
+nc=$(( $(wc -l < "$X/files-clone.txt") - $(wc -l < "$X/files-clone-cmp.txt") ))
+nt=$(( $(wc -l < "$X/files-trial.txt") - $(wc -l < "$X/files-trial-cmp.txt") ))
+[ "$nc $nt" = "1 1" ] || g2=failed
@@ -217,3 +271,3 @@
-t1=$(same "$X/list-clone.txt" "$X/list-trial.txt")
-[ "$t1" = same ] || diff -- "$X/list-clone.txt" "$X/list-trial.txt" > "$X/list-diff.txt"
-t2=$(same "$X/files-clone.txt" "$X/files-trial.txt")
+t1=$(same "$X/list-clone-cmp.txt" "$X/list-trial-cmp.txt")
+[ "$t1" = same ] || diff -- "$X/list-clone-cmp.txt" "$X/list-trial-cmp.txt" > "$X/list-diff.txt"
+t2=$(same "$X/files-clone-cmp.txt" "$X/files-trial-cmp.txt")
@@ -221 +275 @@
-rec "trial_ifs_listing=$t1 (dumpifs ifs.bin, the plain listing without its Checksums line, $(wc -l < "$X/list-clone.txt") lines)"
+rec "trial_ifs_listing=$t1 (dumpifs ifs.bin, the plain listing without its Checksums line and its Image SHA512= and Image cksum= lines, $(wc -l < "$X/list-clone-cmp.txt") lines)"
@@ -222,0 +277 @@
+rec "trial_ifs_image_lines=$g1 clone=[$ic] trial=[$it] (R304: left out of trial_ifs_listing; data: digests over every byte of the image)"
@@ -224 +279,2 @@
-rec "trial_ifs_files=$t2 ($(wc -l < "$X/files-clone.txt") entries extracted by dumpifs -x)"
+rec "trial_ifs_files=$t2 ($(wc -l < "$X/files-clone-cmp.txt") entries extracted by dumpifs -x, without proc/boot/build.date)"
+rec "trial_build_date=$g2 clone=[$dc] trial=[$dt] lines_left_out clone=$nc trial=$nt (R304: proc/boot/build.date, left out of trial_ifs_files; data: the build's time)"
@@ -229 +285,5 @@
-if [ "$t1" = same ] && [ "$t2" = same ] && [ "$t3" = same ]; then trial=SAME; else trial=DIFFERS; fi
+if [ "$t1" = same ] && [ "$t2" = same ] && [ "$t3" = same ] && [ "$g1" = ok ] && [ "$g2" = ok ]; then
+  trial=SAME
+else
+  trial=DIFFERS
+fi
@@ -231 +291 @@
-say "trial=$trial (listing $t1, files $t2, build files $t3)"
+say "trial=$trial (listing $t1, image lines $g1, files $t2, build.date $g2, build files $t3)"
# diff exit=1
```

## 3. Tries (`q1c/`)
- **`q1c/compare-try.sh`** reads build-q1.sh's own `say`, `rec` and `stop` and its step-3 comparison (from its one
  line `listfiles() {` to its one line `say "trial=$trial ...`; 91 lines) and runs them in a subshell per case, so the
  try runs the script's text, not a copy. 13 synthetic cases in the second run's form (section 1), the base case being
  that run's difference; the want is the whole `say` line, so each case is judged by which terms failed. With the
  second run's folder it adds case `replay`: that run's own listings, extracted trees (copied under `build/`, their
  file lists then equal to the run's own), `clone/build/image` and `image-trial`, read only.
- **`q1c/compare-try.txt` (the change): `compare-try=PASS`**, exit 0. `pass` and `replay` give `trial=SAME`;
  `replay` records `clone=[2026-11-28T11:04:36-05:00] trial=[2026-11-28T11:04:39-05:00]` and both pairs of Image
  lines, 115 listing lines and 97 file entries compared. Each term fails alone at least once: t1 `other-line`; g1
  `image-line-twice`, `image-lines-missing`; t2 `other-file`; g2 `date-malformed`, `date-missing`, `date-two-lines`,
  `date-no-newline`, `date-not-listed`; t3 `build-file`; and `date-link` (t2 and g2), `image-line-malformed` (t1 and g1).
- **`q1c/compare-try-head.txt` (HEAD `e3fb374`'s script, the one the second run used; `--info`, not judged):** every
  case gives `trial=DIFFERS`; `replay` gives `trial=DIFFERS (listing differ, files differ, build files same)`, the
  second run's own result.
- **Mutants (`q1c/mutants.diff`, `q1c/mutant-g1.txt`, `q1c/mutant-g2.txt`):** with `[ "$g1" = ok ]` taken out of the
  decision, `compare-try=FAIL` on `image-line-twice` and `image-lines-missing` only; with `[ "$g2" = ok ]` taken out,
  on `date-malformed`, `date-missing`, `date-two-lines`, `date-no-newline` and `date-not-listed` only.
- **UNVERIFIED until the owner's third run:** that a third build's `build.date` and Image lines take the same forms
  (dumpifs can't run in the sandbox: its licence check, `q1b/dumpifs-try.txt`); that nothing else differs between two
  builds made seconds apart other than what the second run showed.

## 4. The owner's third run
In the Ubuntu terminal app (not VS Code's: R43), at the repository root, with a clean tree at HEAD (this note's commit
or a later ruling commit), one command at a time:
1. `mv ~/s02-scratch ~/s02-scratch-try2` (the second run's folder is kept, R304; then `ls ~/s02-scratch` must print
   "No such file or directory").
2. `. ~/qnx800/qnxsdp-env.sh`
3. `unset MAKEFLAGS` (`qnxsdp-env.sh` sets it and the build refuses it; R301)
4. `bash docs/evidence/S-02/q1/build-q1.sh HEAD` (step B). It should end with `trial=SAME` and `build_q1=OK`. If it
   stops or prints `trial=DIFFERS`, please send its last lines, the record's `trial` lines
   (`grep '^trial' ~/s02-scratch/records/build-q1.txt`) and, if it exists, `~/s02-scratch/trial-cmp/list-diff.txt`.
5. Only after `trial=SAME`: `tools/loop/run-block.sh docs/evidence/S-02/q1/block-q1.sh` (step Q, unchanged; it refuses
   to boot unless the record says `build_q1=OK` and `trial=SAME`).
Then the builder: `python3 -I -B docs/evidence/S-02/scratch/e1_readout.py --rev 88fa041 --run
~/s02-scratch/runs/e1-<UTC>` into `e1/readout.txt`, with the run and build records in `e1/records/`; the report names
`~/s02-scratch-try1` (R302) and `~/s02-scratch-try2` (R304).

## 5. Question
- **Q-Q1c-1:** R303's `Checksums:` exclusion matched no line in the second run (section 1). It is kept as approved;
  for this dumpifs it changes nothing. Keep it, or take it out (stricter) in a later change?

## 6. Suite
- Before `295c507`, **run 1 (`suite-q1c1-run1-host.txt`, `suite-q1c1-run1-hero.txt`): host-test FAIL**, 1 failure of
  1560 in `tests/host`: `test_checker_baseline_gate.RealTree.test_codex_gcc_wrapper_changes_a_guarded_file_while_the_gate_runs`
  (subTest `where="HEAD's snapshot"`). The gate's `git clone --bare --no-local` of the test's scratch clone failed:
  `error: inflate: data stream error (incorrect data check)`, `fatal: pack has bad object at offset 90703067: inflate
  returned -3`, `fatal: fetch-pack: invalid index-pack output`. make stopped there, so no tools folder ran; hero-test
  56 PASS. Triage (`q1c/suite-run1-triage.txt`): the repository's objects check intact (`git fsck --full` rc 0, only
  dangling objects; `verify-pack` of the main pack rc 0); the failed clone read the test's own scratch clone (its own
  pack, removed with the test class); the class alone, three more times on the same tree: 13 of 13 OK each; the kernel
  log shows no I/O or memory error. Not reproduced; the cause is UNVERIFIED (a one-off corrupt read of that pack
  stream fits). Nothing was changed; the whole suite ran again. Information from the triage: the main pack file has 10
  hard links (7 are T-04f scratch clones under `build/t04f/`), and its times changed at 11:20:54 local during run 1
  (git freshening an object through a clone that shares it); its content is what fsck checked.
- Before `295c507`, run 2 (`suite-q1c1.txt`): host 1560 + tools 56/35/31/39/62/3/42/7/4, hero 56, 0 skipped, exits 0.
- Before this note's commit, **run 1 (`suite-q1c2-run1.txt`, `suite-q1c2-run1-host.txt`, `suite-q1c2-run1-hero.txt`):
  host-test CRASHED**, at `295c507` plus this note's first version (SHA-256 `7a825c67...`, sections 1-5 as now),
  2026-11-28 16:50:49Z to 16:53:48Z. python3 ended on signal 11 while
  `test_ktrace.TestAgreePath.test_a_reply_missing_in_the_kernel_trace_disagrees` ran, after 633 `ok` lines and no FAIL
  or ERROR; `make: *** [Makefile:796: host-test] Error 139`, so no tools folder ran; hero-test 56 PASS. The kernel
  logged a general protection fault in python3.12 on `mov rax,QWORD PTR [rdi+0x8]` with `RDI=4000000000b37088`, not a
  canonical address; without its one set bit above bit 46 (bit 62), RDI is 73280 bytes from R09's value. Triage
  (`q1c/suite2-run1-triage.txt`, written by the committed `q1c/suite2-triage.sh`): the same test passed in run 2 before
  `295c507`, on the same code, after the same 633 `ok` lines; `git fsck --full` right after the crash and again in
  this session (after WSL restarted): 228 lines, all `dangling` (rc 0); every tracked file equals HEAD's blob
  (`host/src_stamp.py tracked`: 4468 files, 0 mismatches); the 15 files of `295c507` equal their blobs, and the 8 whose
  SHA-256 was recorded before its suite run equal those records. A memory bit flip fits, as a reading; the cause is
  UNVERIFIED (a fault in python3.12 or in the code the test ran is not ruled out). WSL captured a crash dump; it was
  not looked at. Both faults (this one and run 1's before `295c507`) were on 2026-11-28.
- The owner then checked the machine (2026-11-28, the owner's words): "I checked the machine. git fsck --full shows no
  errors (dangling objects only), Windows logged no WHEA hardware events, my RAM runs EXPO and passed memtest when I
  bought it in the summer. I'm keeping EXPO on." The lead's machine-fault rule R305 (`71a227b`, CLAUDE.md and the card)
  applies: the crashed run is rerun once, both runs are recorded, and the commit waits for a clean run; a second such
  fault on another day means EXPO off before more heavy runs. Nothing in the lab, the tests or sections 1-5 was changed.
- Before this note's commit, **run 2 (`suite-q1c2-run2.txt`, `suite-q1c2-run2-host.txt`, `-hero.txt`, `-tools.txt`,
  `-times.txt`): host-test FAIL**, at `71a227b` (R305's commit) plus this note as it was then (SHA-256 `e0c3c2eb...`)
  and the run-1 records (all checked unchanged after the run), 2026-11-28 20:17:30Z to 20:28:07Z. 1 failure of 1560:
  `test_t01d_makefile.M2.test_m2_the_frozen_readers_skip_the_program_lines`, `AssertionError: M2: host/a6_check.py
  differs with the program lines` (the message does not show the two outputs it compares). No crash; the kernel logged
  no fault line (`q1c/run2-checks.txt`: 0 such lines; journald's "Time jumped backwards" lines, two of them in the
  run's time). make stopped after `tests/host`; the tools folders, run directly afterwards (`suite-q1c2-run2-tools.txt`),
  all PASS (56/35/31/39/62/3/42/7/4); hero-test 56 PASS. Not reproduced on the same tree: M2 alone, 1 of 1 OK
  (`q1c/m2-alone.txt`); `q1c/m2-diag.py`, M2's steps with M2's own helpers 20 times keeping both `a6_check` outputs of
  each try, 20 of 20 equal (`q1c/m2-diag.txt`; a try of the same code from `build/` before it was committed gave 20 of
  20 too); the T-01c and T-01d test files together, 89 of 89 OK, M2 included (`q1c/t01cd.txt`). No automatic git gc
  ran (packs of 2026-11-22, no `gc.log`; `q1c/run2-checks.txt`). The cause is UNVERIFIED.
- The owner and the lead (2026-11-28, after run 2): run 2's one-time M2 failure is counted as a third machine-fault
  event today under R305 (a different answer on unchanged inputs). The owner keeps EXPO on for one more run; if run 3,
  or any later run, shows a crash, a corruption or a test that fails once and does not reproduce, nothing is committed
  and EXPO goes off before any more heavy runs.
- **Run 3 (`suite-q1c2-run3.txt`, `suite-q1c2-run3-host.txt`, `-hero.txt`, `-times.txt`): host-test FAIL**, at
  `71a227b` plus this note as it was then and the run-1 and run-2 records (16 files, all checked unchanged after the
  run), 2026-11-28 20:42:09Z to 20:52:36Z. 1 failure of 1560, another test than run 2's:
  `test_t04g_verify.R2AndControl.test_g12_control_the_unmodified_run_list`, `G12 (the control: the unmodified run
  list): verify.sh exit 1, not 0`, because verify.sh's own fresh generator clone of `2d1e7d0` held
  `docs/evidence/T-04c/timeline/lab-20261116T222413Z/C7.filtered.txt` with content other than its git blob
  (`generator clone: ...: not 2d1e7d0's`, `host/verify_report.py` line 214), so the run's report was made again
  DIFFERENT. The control printed `ok` in run 2 and in each of the 10 earlier S-02 suite records but run 1 before this
  note's commit, which crashed before reaching it (a `grep -c` of each `suite-*-host.txt`). hero-test 56 PASS; make stopped after
  `tests/host`, so no tools folder ran. Read-only checks right after (`q1c/run3-checks.txt`): that file is the same
  blob in `2d1e7d0`, in HEAD and in the working tree (`b58944d0...`, 9306054 bytes, SHA-256 `6c94d489...`);
  `git fsck --full` rc 0, 228 lines, all `dangling`; every tracked file equals HEAD's blob (4468, 0 mismatches); the
  kernel logged no fault line. The clone (a `git clone --shared` of the test's checkout in verify.sh's `mktemp -d`
  folder, removed by its exit trap: `tools/verify.sh` lines 20-21, 109-110) could not be read afterwards. The cause is
  UNVERIFIED; a clone's copy of a 9 MB file that once differs from its blob is a corruption of the kind R305 names.
- **Under the owner's and the lead's ruling, nothing is committed** after run 3, no test or suite runs again, and the
  tools folders of run 3 stay unrun (UNVERIFIED for this tree) until EXPO is off. The next suite run (run 4) waits for
  the owner's EXPO-off step; this note is committed only after a clean run, with its lines in the commit message.
- **R306** (`fa2c185`, the lead, on runs 2 and 3): the four events of 2026-11-28 (run 1 before `295c507`, and runs 1,
  2 and 3 here) are machine-fault events, none of them recurring; R305 is amended (a test that fails once and does not
  reproduce on unchanged inputs is a fault kind too); EXPO goes off before any more heavy runs; four re-checks follow
  the next clean full suite, in a later commit.
- The owner then turned EXPO off (2026-11-28, the owner's words): "I set the memory profile (EXPO) to Auto in the
  BIOS, since there was no Off/Default option. Task Manager now shows the memory speed as 4800 MT/s (it was 6000 MT/s
  with EXPO). I restarted Windows and WSL afterwards." The two speeds are the owner's readings; the builder read
  neither of them or the BIOS setting (UNVERIFIED by the builder). WSL's own boot time (`uptime -s` and
  `/proc/uptime`, in `q1c/run4-pre.txt`): about 16:03 local (21:03Z) on 2026-11-28, after R306's commit (15:59:35
  local), to the minute (`uptime -s` read 16:02:50 at this session's start; later readings, the record's included,
  were seconds later).
- **Run 4** (`suite-q1c2.txt`, `suite-q1c2-host.txt`, `suite-q1c2-hero.txt`, `suite-q1c2-times.txt`): the full suite
  at `fa2c185` (R306) plus this note as it is now and the other untracked files under `docs/evidence/S-02/` (the 20
  other files of runs 1-3, and `q1c/run4-pre.sh` with its record `q1c/run4-pre.txt`; the SHA-256 of each but that
  record is in that record, and all of them are checked after the run in `suite-q1c2-times.txt`), in the builder's
  sandbox, with the command lines of runs 1-3. Before it (`q1c/run4-pre.txt`): the 15 files of run 3's hash list
  other than this note are unchanged since run 3 (this note changed after run 3: run 3, the ruling, this note's
  opening sentence and these three bullets); a word diff of run 3's and run 4's
  command lines shows no difference. This note was written before run 4: run 4's result is in those records and in
  this note's commit message, and if run 4 is not clean, nothing is committed (R306).

## 7. R306's re-checks (after run 4)
- **Run 4 was clean** (`suite-q1c2.txt`, 2026-11-28T21:12:23Z to 21:24:01Z): host 1560 + tools 56/35/31/39/62/3/42/7/4,
  hero 56, 0 skipped, exits 0; the 23 untracked files' `sha256sum -c` OK after it (`suite-q1c2-times.txt`); after it,
  0 fault lines in the kernel log. This note's sections 1-6 and their records were committed as `c7de002`.
- **Re-checks 1, 2 and 4** (R306), by the committed `recheck/recheck.sh` at HEAD `c7de002`, in the builder's sandbox;
  record `recheck/recheck.txt` (2026-11-28T21:26:40Z; each command and its output are there):
  1. `git fsck --full --no-progress` with an environment built for it (`recheck/fsck.txt`): rc 0, 228 lines, all
     `dangling commit|tree|blob <id>`: **recheck1=PASS**.
  2. `./verify.sh --evidence-only` with T-04f's command (`docs/evidence/T-04f/report.md`, "verify-close.txt"), into
     `recheck/verify.txt`: `verify.sh exit=0`; its totals line is verify-close.txt's (`PASS 117, FAIL 10,
     INCONCLUSIVE 0 (does not apply 88)`); both files 28 lines and 3422 bytes, byte for byte the same past line 1,
     the commit verify.sh ran at (`073e90d` there, `c7de002` here): **recheck2=PASS**.
  4. E4, E2h, E6's readout and E6's red/green re-made by their committed scripts at `--rev d2e41d9`, and E7's join
     on the owner's decode, still in `build/ktrace/lab-20261119T173829Z/` (decode.txt 2026-11-27 14:40:20 local,
     SHA-256 `66be0ade1da6...`; C7.txt `b28c0a89579d...`, the text_sha256 decode.txt names), into
     `recheck/e4-records.txt`, `e2h.txt`, `e6-readout.txt`, `e6-redgreen.txt` and `e7-join.txt`. Each was compared
     byte for byte with its committed record (HEAD's blob) past line 1, the header line (command, HEAD, UTC time);
     the only other lines set aside are E6 red/green's two `Ran 39 tests in S.SSSs` lines, unittest's own durations
     (0.008s and 0.007s committed, 0.007s twice now), on both sides. All five SAME, each exit 0 with empty stderr:
     **recheck4=PASS**.
- **The script's try before that record** (outputs kept under `build/s02/recheck-try1/`, not committed): re-checks 1
  and 2 gave PASS; re-check 4 gave FAIL from the script's own fault: it read each committed record at a wrong path
  (`HEAD:e4/records.txt`, not `HEAD:docs/evidence/S-02/e4/records.txt`), so the committed side was empty and the size
  guard made all five DIFFERENT. The fix: the full path, and a failed `git show` now named in the record and counted
  as DIFFERENT; nothing else changed. The record is the whole script run again.
- **Planted differences** (`recheck/seed.sh`, record `recheck/seed.txt`: **seed=PASS**): the same `recheck.sh`,
  unchanged (same SHA-256), run in a scratch clone of `c7de002` with one scratch commit: one byte of `e4/records.txt`
  changed gives e4 DIFFERENT (one diff line on each side); E6 red/green's first duration line replaced by the mask's
  own text gives DIFFERENT on the count of duration lines alone (the masked texts are equal, `cmp`); one run line of
  `verify-close.txt` changed (`a6 PASS` to `a6 FAIL`), its totals line unchanged, gives recheck2=FAIL with equal
  totals lines; a loose object of garbage bytes gives fsck rc 1 with 3 lines that are not `dangling`, recheck1=FAIL;
  e2h and E6's readout stay SAME (the controls); with no decode in the clone, E7's line says INCONCLUSIVE; and
  recheck4=FAIL. Not shown failing alone: re-check 2's totals conditions (equal totals follow from the comparison past
  line 1, and the text is fixed in the script) and fsck's exit status apart from its lines.
- **Re-check 3 is the owner's** (R306: `baseline gate: PASS`, `exit=0`). In the Ubuntu terminal app (not VS Code's:
  R43), at the repository root, with a clean tree at HEAD (this note's commit or a later one), one command: T-01d's
  B4 command (`docs/evidence/T-01d/report.md` line 79) with `B=$(git rev-parse HEAD)` replaced by fbc7860's full
  hash, the only change (`recheck/recheck.txt`, its word diff; the line below is copied from that record):
  ```
  B=fbc7860d4ed33a72640e1a640c97d865e23f1854; D=$(mktemp -d); git show "$B:host/baseline_gate.py" > "$D/baseline_gate.py"; python3 -I "$D/baseline_gate.py" --repo . --baseline-commit "$B" --previous 52c59b5:tests/baseline/verdicts.json --previous 8d32963:docs/evidence/T-05/verdicts/lab-20261114T043339Z/matrix.json --previous 4552fdc:tests/baseline/verdicts.json --previous 61385e5:tests/baseline/verdicts.json --previous 2dbbe4a:tests/baseline/verdicts.json --previous 60132b2:tests/baseline/verdicts.json --previous dac28f4:tests/baseline/verdicts.json --previous d416d11:tests/baseline/verdicts.json --previous 6af950bed8f6586dfcaf6abcdf6383069aeb43d7:tests/baseline/verdicts.json --previous 8911cd1:docs/evidence/T-04b/verdicts/matrix-reference-20261117T045233Z/matrix.json --previous 8911cd1:docs/evidence/T-04b/verdicts/matrix-logblock-20261117T045803Z/matrix.json --previous 8911cd1:docs/evidence/T-04b/verdicts/matrix-plain-20261117T050323Z/matrix.json --previous 7b2170e:docs/evidence/T-04b/verdicts/matrix-ai-patch-1-20261117T165358Z/matrix.json --previous f19a98a:docs/evidence/T-04b/verdicts/matrix-reference-20261117T223046Z/matrix.json --previous f19a98a:docs/evidence/T-04b/verdicts/matrix-logblock-20261117T223608Z/matrix.json --previous f19a98a:docs/evidence/T-04b/verdicts/matrix-plain-20261117T224144Z/matrix.json --previous f19a98a:docs/evidence/T-04b/verdicts/matrix-ai-patch-1-20261117T224649Z/matrix.json --previous f19a98a:docs/evidence/T-04b/verdicts/matrix-ai-patch-2-20261117T225154Z/matrix.json --previous 5bd9abd:docs/evidence/T-04b/verdicts/matrix-ai-patch-3-20261118T032550Z/matrix.json --previous fd430c2:docs/evidence/T-04b/verdicts/matrix-contract-only-1-20261118T044640Z/matrix.json --previous 0939642:docs/evidence/T-04c/verdicts/lab-20261114T043339Z/matrix.json --previous 0939642:docs/evidence/T-04c/verdicts/lab-20261116T222413Z/matrix.json --previous 0939642:docs/evidence/T-04c/verdicts/matrix-reference-20261117T223046Z/matrix.json --previous 0939642:docs/evidence/T-04c/verdicts/matrix-logblock-20261117T223608Z/matrix.json --previous 0939642:docs/evidence/T-04c/verdicts/matrix-ai-patch-1-20261117T224649Z/matrix.json --previous 0939642:docs/evidence/T-04c/verdicts/matrix-ai-patch-2-20261117T225154Z/matrix.json --previous 0939642:docs/evidence/T-04c/verdicts/matrix-ai-patch-3-20261118T032550Z/matrix.json --previous 0939642:docs/evidence/T-04c/verdicts/matrix-contract-only-1-20261118T044640Z/matrix.json --previous a62120b:docs/evidence/T-04c/verdicts/lab-20261118T222336Z/matrix.json --previous 61384c1:docs/evidence/T-04d/scope2/verdicts/lab-20261119T173829Z/matrix.json --previous 61384c1:docs/evidence/T-04d/scope2/verdicts/matrix-reference-20261119T175128Z/matrix.json --previous 61384c1:docs/evidence/T-04d/scope2/verdicts/matrix-logblock-20261119T175705Z/matrix.json --previous dc4e33a:docs/evidence/T-04d/verdicts/lab-20261119T173829Z/matrix.json --previous dc4e33a:docs/evidence/T-04d/verdicts/matrix-reference-20261119T175128Z/matrix.json --previous dc4e33a:docs/evidence/T-04d/verdicts/matrix-logblock-20261119T175705Z/matrix.json; echo "exit=$?"; rm -rf -- "${D:?}"
  ```
  Expected, as at T-01d's close (R279): one `previous <record>: <n> of <n> cells equal` line for each of the 35
  records, the last `25 of 25 cells equal`, no `GATE FAIL` line, then `baseline gate: PASS (every row equal, every
  guarded file unchanged before and after the checker ran)` and `exit=0`. Information (this session, not in a
  record): `git diff --stat fbc7860 HEAD --` over the 19 files fbc7860's baseline guards printed nothing, and
  `git diff --quiet fbc7860 HEAD -- tests/baseline/verdicts.json` exited 0. Please send the lines it prints; a
  difference in any re-check stops the card, and the lead rules on it (R306).
