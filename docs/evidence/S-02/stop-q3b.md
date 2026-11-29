# S-02 stop Q3b: build-q3.sh's trial comparison leaves out shadow's fields 2 and 3 under guards (R312)

Builder: Opus 5.5 / xhigh. Card `docs/tasks/S-02.md` with R311 (stop Q3) and R312 (the owner's E8 build). Instruction:
NEXT.md number 48 (2026-11-29). A fresh session, started from `~/crashlab-resume.md`, in a shell with no `QNX_` name
set (`compgen -e | grep -c '^QNX_'` printed 0 at its start); compaction: none. Every file of this stop is under
`docs/evidence/S-02/`; `locks/card` stays `T-04f` (R299 Q1). Only `q3/build-q3.sh` changes (R312); everything else here
is new: `q3b/` (tries and records) and this note. Nothing was built and no QEMU ran; no SDP tool ran. No field 2 of a
shadow line is in any file of this stop, in its tries' outputs or in this session's messages (section 4).

## 1. What the owner's build showed (`q3b/facts.py`, `q3b/facts.txt`)
`facts.py` reads the owner's `~/s02-scratch/q3` in place and prints only yes/no results, counts, the user names and
field 3. Its record, `facts.txt`:
- The build record `records/build-q3.txt` has SHA-256 `37c2d88b8c03207e3b4efa6e42a7d8f5c6279a9d9d09bbde7ab041db83abbcc2`
  (the owner's paste), `commit=46f87e3...`, `script_sha256=24e6a779...` (stop Q3's `build-q3.sh`). It holds
  `trial_build_files=differ (18 files of output/build/ but build.date)`, `trial=DIFFERS` and `build_q3=OK`. Every
  other trial term is `same` or `ok`. `trial_build_date` is `ok`, `13:32:22` against `13:32:24`.
- `trial-cmp/build-clone.txt` and `build-trial.txt` name the same 18 files in the same order. Only `./shadow` has
  another SHA-256, which agrees with the owner's diff (line 15 only).
- Both `output/build/shadow` files are plain, ASCII-only files that end in a newline and hold no CR, with **2 lines
  each**: line 1 is `rootish`, line 2 is `ctl_user`. Each line has 9 fields, and in both files field 2 is in the
  form `@S@` base64 `@` base64 on every line. Fields 4-9 are `0 0 0 0 0 0`.
  - Line 1: fields 2 and 3 differ and the other seven are equal. Field 3 is `1795977141` (clone) against
    `1795977144` (trial).
  - Line 2: byte-equal in both, field 3 `1795977141`.
- `@S@` is in none of the 29 files of `records/`, `records/build-q3-logs/` and `trial-cmp/` (not counting its `x-*`
  trees). The files named `*shadow*` under `clone/build/image` (names only) are `local/misc_files/shadow`,
  `output/build/shadow`, `output/inc/_shadow_file.inc`, `output/option_files/shadow_file.opt_secpol` and
  `shadow_file.standard`.
- **Finding F-Q3b-1:** R312 and the owner's paste describe `./shadow` as one line for `rootish`. It has two lines, and
  the second, `ctl_user`'s, is the same in both builds. R312's guards are written per line ("on each line", "in
  both"), so they apply as ruled and the design does not change. Why `ctl_user`'s line repeats is UNVERIFIED. A
  reading, not checked: it comes from `local/misc_files/shadow`, which the trial's copy of `clone/build/image`
  carries, while `rootish`'s line is made anew by mkqnximage.

## 2. The change: `q3/build-q3.sh`, step 3's comparison only
`q3/build-q3.sh` was `24e6a779...` (380 lines) and is now SHA-256
`0f2a00e9b587f4a198dd3732699174e71d824aa2319cf2c8e66484341edd2af1` (437 lines); `bash -n` passes. The header comment
that called the comparison build-q1.sh's "byte for byte" now names R312's change. In step 3:
- **The list of `output/build/` (t3)** is compared without its one line `<sha256>  ./shadow` (`noshadow`: `grep -v -x`
  of `[0-9a-f]{64}  \./shadow`, `LC_ALL=C`). A file named `shadow` in a subfolder stays compared.
- **`shadowf`** (Python, `python3 -I`, on the bytes of both files) applies R312's guards 1-3:
  1. both files are lines that each end in a newline, with the same number of lines, and each line has the same
     number of `:`-separated fields in both;
  2. on each line, field 1 and every field after the third are equal;
  3. on every line of both files, field 2 fully matches `@S@[A-Za-z0-9+/]+={0,2}@[A-Za-z0-9+/]+={0,2}` and field 3
     fully matches `[0-9]+`.
- **Guard 4:** the shell checks that exactly one line was left out of each list. `find -type f` lists no link, so
  this count fails for a missing `./shadow` and for a link. `shadowf` reads through a link (`os.path.isfile`), so this
  count is the one place where a link is refused (mutant m4, section 3). Every other file stays in t3, and a second
  differing file gives `build files differ`.
- **Guard 5 (the decision):** `trial=SAME` only when t1, t2 and t3 are `same` and g1, g2 and g3 (the shadow guards)
  are `ok`. The `say` line adds `, shadow <ok|failed>`.
- **Stricter than R312's words (each tested, section 3):**
  - A file whose last byte is not a newline fails guard 1 (case `shadow-no-newline`). Without this, `a\n` and `a`
    would read as the same lines.
  - Guard 3 holds on every line, including the lines equal in both files.
  - The two new compared lists (`build-*-cmp.txt`) must not be empty, as the other compared lists must not be;
    otherwise the build stops.
  - The record shows a user name and field 3 only for a line in its form, else `<not shown>`, so a malformed line's
    bytes are never written.
- **Record, as data:** `trial_build_files` now says `... but build.date and shadow`. A new line follows it:
  `trial_shadow=<ok|failed> guard1=.. guard2=.. guard3=.. ends_newline clone=.. trial=.. lines clone=N trial=N
  fields clone=[..] trial=[..] users clone=[..] trial=[..] field3 clone=[..] trial=[..] lines_left_out clone=N
  trial=N (R312: ...)`. When a file can't be read, `not read: the <side> file is missing or not a file` replaces the
  guard words. No field 2 is in any line.
- **Unchanged:** every other step; the block `q3/block-q3.sh` (`1be7351118d6...`, the SHA-256 R311 lists; the
  mirror's `_lead/APPROVED.txt` was not read here) and `q3/e8-run.sh` (`42195c35...`), both checked again at this
  stop. From the record, `e8-run.sh` reads the whole lines `build_q3=OK` and `trial=SAME` (lines 41, 44) and the
  `file <role> ...` lines; `scratch/e8_readout.py` reads `^build_q3=OK$` and `^trial=SAME$` (line 215) and the
  `file` lines. The change adds no `file` line and no line `trial=` (the new line starts `trial_shadow=`). The block
  still needs `trial=SAME`.
- `q3/try-scripts.txt` part 3 (a record of `ebde21b`) said build-q3.sh's block was build-q1.sh's byte for byte. After
  this change it differs: 146 lines against 91 (`q3b/try-scripts-r312.txt`, the last lines). The tries in
  `q1c/` (R304) stay a record of build-q1.sh, which is unchanged.
- The whole diff (`q3b/build-q3.diff`, GNU `diff -U0` of HEAD `f9857dc`'s blob against the change):

```
# S-02 NEXT 48 (R312): GNU diff -U0 of docs/evidence/S-02/q3/build-q3.sh at HEAD f9857dc (sha256 24e6a77911f9dd55bc94efc9db7c29faeb85d47c82a73d1eaf5e1ce6861baead) against this change (sha256 0f2a00e9b587f4a198dd3732699174e71d824aa2319cf2c8e66484341edd2af1)
# $ diff -U0 --label build-q3.sh@f9857dc --label build-q3.sh@R312 <HEAD's copy> docs/evidence/S-02/q3/build-q3.sh
--- build-q3.sh@f9857dc
+++ build-q3.sh@R312
@@ -32,2 +32,4 @@
-# The trial is build-q1.sh's step 3 (plan section 2.2; R302, R304), copied unchanged: its comparison lines, from
-# `listfiles() {` to `say "trial=$trial ...`, are build-q1.sh's byte for byte, made here on the lab profile's image.
+# The trial is build-q1.sh's step 3 (plan section 2.2; R302, R304), made here on the lab profile's image: its
+# comparison lines, from `listfiles() {` to `say "trial=$trial ...`, are build-q1.sh's byte for byte but for R312's
+# change (step 3 below): the lab profile's output/build/shadow holds a salted password hash, new at each build, so
+# the trial leaves out exactly that file's fields 2 and 3, under guards.
@@ -260,0 +263,46 @@
+# R312 (the owner's first build here, at 46f87e3: trial=DIFFERS, build_q3=OK): of the files of output/build/ but
+# build.date only ./shadow differed. It holds a line for each user of the image (rootish and ctl_user in that build);
+# between the two builds only rootish's line differed, in its field 2 (the password hash, @S@<salt and hash>@<salt>,
+# with a new random salt at each build) and its field 3 (a time in seconds, 3 s apart). Decided after seeing that
+# build's difference: the trial leaves out exactly those two fields of ./shadow, under guards: (1) both files are
+# lines, each ending in a newline, with the same number of lines and on each line the same number of :-separated
+# fields; (2) on each line field 1 (the user) and every field after the third are equal; (3) on every line of both,
+# field 2 is @S@, base64, @, base64 and field 3 is ASCII digits only; (4) ./shadow is the one line left out of each
+# list of output/build/ (so a plain file in both), every other file staying in trial_build_files; (5) trial=SAME
+# needs (1)-(4). No field 2 is written anywhere: the record gets each guard's result, the line and field counts, and
+# the user names and field 3's values of the lines in their form.
+noshadow() {   # noshadow IN OUT: a list of output/build/ without its ./shadow line (R312)
+  LC_ALL=C grep -v -x -E '[0-9a-f]{64}  \./shadow' -- "$1" > "$2"
+}
+shadowf() {   # shadowf CLONE TRIAL: R312's guards 1-3 on the two shadow files; prints each guard's result and the data
+  # the record may hold (line and field counts; the user names and field 3's values of the lines in their form),
+  # never a field 2; status 1 if a guard fails
+  python3 -I -c 'import os, re, sys
+b64 = rb"[A-Za-z0-9+/]+={0,2}"
+f2form = re.compile(rb"@S@" + b64 + rb"@" + b64)
+f3form = re.compile(rb"[0-9]+")
+nameform = re.compile(rb"[A-Za-z0-9_.-]{1,32}")
+side = []
+for i, p in enumerate(sys.argv[1:3]):
+    if not os.path.isfile(p):
+        print("not read: the %s file is missing or not a file" % ("clone", "trial")[i])
+        sys.exit(1)
+    with open(p, "rb") as f:
+        d = f.read()
+    nl = d.endswith(b"\n")
+    side.append((nl, [l.split(b":") for l in (d[:-1] if nl else d).split(b"\n")]))
+(nc, c), (nt, t) = side
+form = lambda r: len(r) >= 3 and f2form.fullmatch(r[1]) is not None and f3form.fullmatch(r[2]) is not None
+g1 = nc and nt and len(c) == len(t) and all(len(x) == len(y) for x, y in zip(c, t))
+g2 = all(x[0] == y[0] and x[3:] == y[3:] for x, y in zip(c, t))
+g3 = all(form(r) for r in c + t)
+ok = lambda b: "ok" if b else "failed"
+yn = lambda b: "yes" if b else "no"
+nf = lambda s: " ".join(str(len(r)) for r in s)
+users = lambda s: " ".join(r[0].decode() if form(r) and nameform.fullmatch(r[0]) else "<not shown>" for r in s)
+times = lambda s: " ".join(r[2].decode() if form(r) else "<not shown>" for r in s)
+print("guard1=%s guard2=%s guard3=%s ends_newline clone=%s trial=%s lines clone=%d trial=%d fields clone=[%s] "
+      "trial=[%s] users clone=[%s] trial=[%s] field3 clone=[%s] trial=[%s]" % (ok(g1), ok(g2), ok(g3), yn(nc),
+      yn(nt), len(c), len(t), nf(c), nf(t), users(c), users(t), times(c), times(t)))
+sys.exit(0 if g1 and g2 and g3 else 1)' "$1" "$2"
+}
@@ -265 +313,4 @@
-for f in list-clone-cmp.txt list-trial-cmp.txt files-clone-cmp.txt files-trial-cmp.txt; do
+noshadow "$X/build-clone.txt" "$X/build-clone-cmp.txt"
+noshadow "$X/build-trial.txt" "$X/build-trial-cmp.txt"
+for f in list-clone-cmp.txt list-trial-cmp.txt files-clone-cmp.txt files-trial-cmp.txt build-clone-cmp.txt \
+  build-trial-cmp.txt; do
@@ -276,0 +328,5 @@
+g3=ok
+sv=$(shadowf "$C/build/image/output/build/shadow" "$T/output/build/shadow") || g3=failed
+ns_c=$(( $(wc -l < "$X/build-clone.txt") - $(wc -l < "$X/build-clone-cmp.txt") ))
+ns_t=$(( $(wc -l < "$X/build-trial.txt") - $(wc -l < "$X/build-trial-cmp.txt") ))
+[ "$ns_c $ns_t" = "1 1" ] || g3=failed
@@ -281 +337 @@
-t3=$(same "$X/build-clone.txt" "$X/build-trial.txt")
+t3=$(same "$X/build-clone-cmp.txt" "$X/build-trial-cmp.txt")
@@ -288 +344,2 @@
-rec "trial_build_files=$t3 ($(wc -l < "$X/build-clone.txt") files of output/build/ but build.date)"
+rec "trial_build_files=$t3 ($(wc -l < "$X/build-clone-cmp.txt") files of output/build/ but build.date and shadow)"
+rec "trial_shadow=$g3 $sv lines_left_out clone=$ns_c trial=$ns_t (R312: output/build/shadow, left out of trial_build_files under guards 1-4; data: field 3 is a time; no field 2 is written)"
@@ -292 +349 @@
-if [ "$t1" = same ] && [ "$t2" = same ] && [ "$t3" = same ] && [ "$g1" = ok ] && [ "$g2" = ok ]; then
+if [ "$t1" = same ] && [ "$t2" = same ] && [ "$t3" = same ] && [ "$g1" = ok ] && [ "$g2" = ok ] && [ "$g3" = ok ]; then
@@ -298 +355 @@
-say "trial=$trial (listing $t1, image lines $g1, files $t2, build.date $g2, build files $t3)"
+say "trial=$trial (listing $t1, image lines $g1, files $t2, build.date $g2, build files $t3, shadow $g3)"
# diff exit=1
```

## 3. Tries (`q3b/`; all made by `q3b/run-tries.sh`, except `facts.txt` and `nofield2.txt`)
- **`q3b/compare-try.sh`** follows `q1c/compare-try.sh`. It reads build-q3.sh's own `say`, `rec` and `stop` and its
  step-3 comparison, from its one line `listfiles() {` to its one line `say "trial=$trial ...` (146 lines), and runs
  them in a subshell per case. 26 synthetic cases use R304's world, whose `output/build/` also holds a `passwd` and a
  made-up `shadow` in the form of the owner's build (two lines, nine fields; between clone and trial only rootish's
  fields 2 and 3 differ; every field 2 there is `FAKE...`). Each case is judged by its whole `say` line and by the
  record's `trial_shadow` line: how it starts (the result and guards 1-3) and its `lines_left_out` counts.
- **`q3b/compare-try.txt` (the change): `compare-try=PASS`, exit 0.**
  - R304's 13 cases come out as before, each with `shadow ok`; `pass` gives `trial=SAME`.
  - `shadow-equal` gives `trial=SAME`.
  - Each guard fails alone:
    - guard 2: `shadow-other-user`, `shadow-later-field`;
    - guard 1: `shadow-extra-line` (a third line, in its form), `shadow-no-newline`;
    - guard 3: `shadow-f2-malformed`, `shadow-f2-malformed-clone` (the clone's side), `shadow-f3-nondigit`;
    - guard 4: `shadow-second-file` and `shadow-named-other` (an `etc/shadow` differs) give `build files differ,
      shadow ok`; `shadow-link` and `shadow-missing` give `shadow failed` with `lines_left_out clone=1 trial=0`.
  - `shadow-field-count` fails guards 1 and 2 together. A field after the third is compared by guard 2, so a
    difference in field count can't fail guard 1 alone.
- **The replay of the owner's `~/s02-scratch/q3`, read in place (in `compare-try.txt`):**
  - Its inputs are printed with their SHA-256: the record `37c2d88b...`, both dumpifs listings and the four lists of
    `trial-cmp/`. Each shadow file is the one whose SHA-256 its `./shadow` list line holds: yes for both, with
    neither value printed.
  - The extracted trees are read through links made under `build/`, not copied. A listing of the whole folder (type,
    size, modification time and path of every entry) has the same SHA-256 before and after (`e135f8b3...`).
  - This try's eight lists are the same as the build's own in `trial-cmp/`.
  - Result: `build-q3: trial=SAME (listing same, image lines ok, files same, build.date ok, build files same,
    shadow ok)`, with `trial_build_files=same (17 files of output/build/ but build.date and shadow)` and
    `trial_shadow=ok guard1=ok guard2=ok guard3=ok ... users clone=[rootish ctl_user] trial=[rootish ctl_user]
    field3 clone=[1795977141 1795977141] trial=[1795977144 1795977141] lines_left_out clone=1 trial=1`.
- **`q3b/compare-try-head.txt`:** HEAD `f9857dc`'s script (`24e6a779...`, from `git show`), with `--head`, so the
  cases are not judged. The replay gives exactly the owner's line, `trial=DIFFERS (listing same, image lines ok, files
  same, build.date ok, build files differ)`, with `compare-try=PASS` and the folder listing the same before and after.
- **Mutants (`q3b/mutants.diff`, `q3b/mutant-m1.txt` ... `mutant-m5.txt`, `q3b/mutants.txt`): `mutants=PASS`.** Each
  mutant takes one guard out of the decision, made by `str.replace` of its one place. Each gives `compare-try=FAIL`,
  and each turns at least one case that wants `trial=DIFFERS` into `trial=SAME`:
  - m1 (guard 1 out of `shadowf`'s exit status): `shadow-extra-line`, `shadow-no-newline`;
  - m2 (guard 2 out): `shadow-other-user`, `shadow-later-field`;
  - m3 (guard 3 out): `shadow-f2-malformed`, `shadow-f2-malformed-clone`, `shadow-f3-nondigit`;
  - m4 (guard 4's count line removed): `shadow-link`;
  - m5 (`[ "$g3" = ok ]` out of the decision): all 10 shadow cases that want `shadow failed`.
- **Whole-script try with fake SDP tools (`q3b/try-scripts-r312.sh`, `.diff`, `.txt`), exit 0.** This is
  `q3/try-scripts.sh` with three changes:
  - its fake mkqnximage also writes `output/build/shadow` in the owner's form: rootish's field 2 is made up from a new
    random fake salt, and field 3 is the time in seconds, at each build;
  - a planted fault `shadow` makes image-trial's rootish line name another user;
  - its scratch folder is `build/s02/q3b/try/`.

  Results:
  - Try 9 (`ok`) runs to `build_q3=OK` with `trial=SAME` and `trial_shadow=ok`. Both of its fake builds fell in the
    same second, so field 3 was equal there; the base case of `compare-try.txt` covers a field 3 that differs.
  - `fault-shadow` gives `trial=DIFFERS`, `build_q3=OK`, and `trial_shadow=failed guard1=ok guard2=failed guard3=ok`.
  - Every refusal and planted fault of stop Q3's try stops as before.
- **`q3b/nofield2-seed.txt`:** `nofield2.py` (section 4) on made-up shadow files. A clean folder gives
  `nofield2=PASS`; a planted part and a planted whole field 2 each give `nofield2=FAIL` and name the file; a part
  shorter than 8 bytes gives `nofield2=NOT_RUN` (nothing searched).

## 4. No field 2 written (`q3b/nofield2.py`, `q3b/nofield2.txt`)
`nofield2.py` reads the owner's two shadow files in place and takes every line's field 2 and both of its base64 parts
as needles. It prints none of them, nor their lengths or counts. It then reads every file it is given, without
following links. `nofield2.txt` covers:
- this note;
- `q3/build-q3.sh`;
- every file of `q3b/`;
- the tries' scratch folders under `build/s02/` (`q3b-run/`, `q3b-try/`, `q3b-try-m1/` ... `q3b-try-m5/`,
  `q3b/try/`, `q3b-scratch/`).

Result: **`nofield2=PASS`**, exit 0; 7748 files read, 0 holding a field 2 or a part of one. The scan was run again
after this paragraph was written, and its result lines were the same. This session printed no field 2:
every look at the two files printed only yes/no results, counts, user names and field 3 (`facts.py`, and two earlier
reads in this session's scratchpad that printed the same facts).

## 5. The owner's next steps
In the Ubuntu terminal app (not VS Code's: R43), at the repository root, with a clean tree at HEAD (this note's commit,
or a later ruling commit), one command at a time:
1. `mv ~/s02-scratch/q3 ~/s02-scratch-q3-try1` (the first E8 build's folder, kept and not used; R312). Then
   `ls ~/s02-scratch/q3` must print "No such file or directory": build-q3.sh refuses a folder that exists.
2. `. ~/qnx800/qnxsdp-env.sh`
3. `unset MAKEFLAGS` (`qnxsdp-env.sh` sets it, and the build refuses it; R301)
4. `bash docs/evidence/S-02/q3/build-q3.sh HEAD` (step B). It should print `build-q3: trial=SAME (listing same, image
   lines ok, files same, build.date ok, build files same, shadow ok)`, and the record's last line should be
   `build_q3=OK`. If it stops or prints `trial=DIFFERS`, please send:
   - its last lines;
   - `grep '^trial' ~/s02-scratch/q3/records/build-q3.txt` (these lines hold no field 2);
   - for `build files differ`: `diff ~/s02-scratch/q3/trial-cmp/build-clone-cmp.txt
     ~/s02-scratch/q3/trial-cmp/build-trial-cmp.txt`;
   - for `listing differ`: `~/s02-scratch/q3/trial-cmp/list-diff.txt`.

   Please paste no line of any shadow file.
5. Only after `trial=SAME` and `build_q3=OK`, and started before about 22:49 (R311):
   `tools/loop/run-block.sh docs/evidence/S-02/q3/block-q3.sh` (unchanged; it refuses to boot unless the record says
   `build_q3=OK` last and `trial=SAME`).

Then the builder, in a session started in a shell that has not loaded the SDP (R311):
- the read checks, in the form of `e1/run2/readcheck.py`;
- `python3 -I -B docs/evidence/S-02/scratch/e8_readout.py --rev ebde21b --run-a ~/s02-scratch/q3/runs/e8a-<UTC>
  --run-b ~/s02-scratch/q3/runs/e8b-<UTC>`;
- the records, the suite and a commit (R311's order, item 4).

The report names `~/s02-scratch-q3-try1` (R312).

## 6. UNVERIFIED
- That the owner's next build gives `trial=SAME`. That the next build's shadow takes the same form and differs only
  in rootish's fields 2 and 3 is shown for one build (section 1). The SDP's mkqnximage and dumpifs can't run in the
  sandbox (licence check).
- That nothing else differs between two lab-profile builds made seconds apart, other than what that build showed.
- Why `ctl_user`'s line repeats between builds (F-Q3b-1).

## 7. Questions for the lead
None. F-Q3b-1 needs no change to R312's guards: they apply per line as ruled. The stricter readings in section 2 are
tested in section 3.

## 8. Suite
Before this note's commit, with no `QNX_` name set (R311): `suite-q3b.txt`, with `suite-q3b-host.txt`,
`suite-q3b-hero.txt` and `suite-q3b-times.txt`. Its lines are in the commit message.
