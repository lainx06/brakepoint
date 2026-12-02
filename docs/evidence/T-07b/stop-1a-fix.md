# T-07b stop 1a fix: build-e3a.sh's `a2_sdp=PASS` line and its A2 reader (NEXT 69)

Builder: Opus 5.5 / xhigh, a fresh session in a shell that had not loaded the SDP (`compgen -e | grep -c '^QNX_'`
printed 0), HEAD `ea6cfa6` (the owner's commit of R338). Compaction: none at the time of writing. Nothing here booted
or ran an SDP program: the try in section 3 runs the build script with stand-ins for the SDP's programs, and its
results are about the scripts' own text, never about the target.

## 1. What block A showed (NEXT 69, the lead's read)
The owner's block A run (2026-12-02T03:41Z, at `4b6d591`): the build ended `trial=SAME` and `build_e3a=OK` (record
sha256 `2aa13f65…`), then `e3a-run: STOPPED: the build record has no a2_sdp=PASS line`, block exit 1, no QEMU
started. `build-e3a.sh` line 207 wrote `a2_sdp=PASS (the three SDP files ...)` as one line; `e3a-run.sh` line 47 asks
for the exact line `a2_sdp=PASS` (`grep -qx`). Separately, R338 rewrote the owner's HAM record with `~/` paths, which
the A2 reader `hamline` (line 163) did not take.

## 2. The change (NEXT 69 step 1): `docs/evidence/T-07b/build-e3a.sh` only
`git diff -U0`, the whole change:
```
@@ -163 +163 @@ n, suffix = int(sys.argv[2]), sys.argv[3]
-m = re.fullmatch(r"([0-9a-f]{64})  (/\S+)", lines[n - 1]) if 0 < n <= len(lines) else None
+m = re.fullmatch(r"([0-9a-f]{64})  (~?/\S+)", lines[n - 1]) if 0 < n <= len(lines) else None
@@ -207 +207,2 @@ done
-rec "a2_sdp=PASS (the three SDP files equal their lines of the owner's record; the staged copies are checked in step 5)"
+rec "a2_sdp=PASS"
+rec "(the three SDP files equal their lines of the owner's record; the staged copies are checked in step 5)"
```
- (a) `a2_sdp=PASS` is a line of its own; the explanation follows on the next line, word for word as before.
- (b) `hamline` takes a path written `/...` or `~/...` (one optional `~` right before the first `/`), and still
  compares only the part from `/target/qnx/` on (`endswith(suffix)`, unchanged). `~name/`, a relative path, `~~/` and
  every other form are refused as before. The comment above it (lines 156-158) still reads true and is unchanged.
- Nothing else changes. Every line after 207 moves down by one (the trial block, lines 272-448 at stop 1a, is now
  273-449; `stop-1a.md` and `e3/try-e3a.txt` record the stop 1a commit).
- `block-e3a.sh` and `e3a-run.sh` are byte for byte as at stop 1a, so R335's listing stands: `161a8961…` and
  `0e245f66…` (section 6).

## 3. The try, red then green (NEXT 69 step 2): `docs/evidence/T-07b/try-fix1a.sh`
**How the record is made.** `build-e3a.sh` itself runs, whole and unchanged, with `HOME=<trial-home>`
(`build/t07b/fix1a-<mode>/home`), in a clone of this repository at `<trial-home>/repo`, under `env -i` with the SDP's
four variable names set. The SDP programs it calls by full path (make, qcc, ntox86_64-gcc, dumpifs, mkqnximage) are
`docs/evidence/T-07b/fix1a/sdp_stand_in.py` under each name: made-up outputs in the shape the build script checks, no
QNX program or copy of one. Its A2 inputs are copies of the SDP's own `ham`, `hamctrl` and `libham.so.2`, so its A2
check runs on the real bytes. So every line of the record is printed by the build script's own `rec` calls (and its
`filerec`, `run_in` and trial-record copy); only values that come from the SDP's programs are stand-ins. In these
records `~` is `<trial-home>`, the build's own HOME.
- **red** tries `build-e3a.sh` as committed at `4b6d591` (sha256 `1002f82e…`, the script the owner ran), in a clone
  at `4b6d591`, whose HAM record is the `/`-form one that script's `hamline` takes (sha256 `d1f96887…`), so the build
  gets past A2 as the owner's did.
- **green** tries the working tree's `build-e3a.sh` (sha256 `511ddc65…`), in a clone at HEAD (`ea6cfa6`, the `~/`
  record `86573b18…`) with that file committed in the clone only.
- Both modes make the same 24 tries with the same wanted lines (the fixed behaviour), and red adds one: its
  `a2_sdp` line is the owner's record's line 17, byte for byte. The red set was written into the script before the
  first run.

**The tries.**
- Part 1: the build's exit status 0 and last line `build_e3a=OK`; exactly one line `a2_sdp=PASS`; the explanation on
  the line after it; no real home path or repository path in the record.
- Part 2: `e3a-run.sh`'s lines 42-58 (NEXT 69's range), read from the file with the lines they need before them
  (16-34, settings and functions; 38, `N=$1` with `$1=e3l`), under `env -i` with `HOME=<trial-home>`, from the
  repository root. Lines 52-58 check the host (QEMU's hash against `locks/host-tools.lock`, `locks/accel`, free disk),
  not the record; lines 59-64 (memory, and the record's three image file lines with their files' hashes) do check the
  record, so the try runs 42-64 as well (stricter than NEXT 69 names). Also stricter: `e3/learned.py`'s own
  build-record checks (its lines 220-224, read from the file and run on the same record), since the read stop's tool
  also asks for the exact line `a2_sdp=PASS`.
- Part 3: `hamline`, cut from the build script under test (its lines 159-167 in both), on the committed record's
  lines 51, 53 and 47; on the same lines of the `/`-form record as committed at `4b6d591`; and on planted lines: the
  `~/` form and the `/` form taken; `~u/`, a relative path, another file's name, 63 hex digits, one space, a second
  word and `~~/` refused.
- Part 4: the record's line keys (the text before the first `=` or the first word pair of `file`, `cmd`, `rc`,
  `a2_sdp` lines) against the owner's block A record (`~/t07b-scratch/e3a/records/build-e3a.txt`, read only when it
  hashes to NEXT 69's `2aa13f65…`): the same keys in the same order once a line right after `a2_sdp=PASS` that holds
  the explanation is set aside.

**Run red** (`bash --norc docs/evidence/T-07b/try-fix1a.sh red > docs/evidence/T-07b/fix1a/try-red.txt 2>&1`, exit
0; record `fix1a/red-build-e3a.txt`, 115 lines): last line `try-fix1a: red: 16 of 25 tries gave the line they
should`; not met: `a2_line_alone a2_note_next e3a_42_58 e3a_42_64 learned_220_224 hamline_committed_51
hamline_committed_53 hamline_committed_47 hamline_planted_tilde`; `red_set_as_predicted=yes`; lines 42-58 stopped with
`e3a-run: STOPPED: the build record has no a2_sdp=PASS line`, the owner's line (`owner_line=yes`); `learned.py` gave
`the build record has not one a2_sdp=PASS and one e3l_secpol=open line`; the `/`-form record's three lines and the
planted `/` line were taken, each refused form refused; keys equal to the owner's record line for line (115 and 115),
and the `a2_sdp` line equal to the owner's line 17.
An earlier red run, the same command with its output sent to `build/t07b/try-red-draft.txt`, gave the same last line
and the same not-met set; its record copy was removed and the recorded run above made with the usage line's command.

**Run green** (`bash --norc docs/evidence/T-07b/try-fix1a.sh green > docs/evidence/T-07b/fix1a/try-green.txt 2>&1`,
exit 0; record `fix1a/green-build-e3a.txt`, 116 lines): last line `try-fix1a: green: 24 of 24 tries gave the line
they should`; not met: none. Lines 42-58 and 42-64 printed `e3a-run: checks passed`; `learned.py`'s checks
`problems=[]`; `hamline` gave lines 51, 53 and 47's hashes from the committed `~/` record and from the `/` record;
keys equal to the owner's record with one line set aside (115 and 116).

## 4. What this does not show (UNVERIFIED)
- The SDP's real make, qcc, mkqnximage and dumpifs did not run (their licence check fails in the sandbox): the
  record's tool versions, hashes, listings and trial values are stand-ins. That the owner's rebuild ends `trial=SAME`
  and `build_e3a=OK` again is UNVERIFIED until it runs.
- `e3a-run.sh` after line 64 (the run folder, QEMU) did not run, and `learned.py` ran only its lines 220-224.
- Part 4 compares the lines' keys, not their values.

## 5. Before the owner's rerun
`build-e3a.sh` refuses to start when `~/t07b-scratch/e3a` exists (line 177: "exists already (rename it to repeat)"),
and block A's build left it there. So the owner renames it first, for example
`mv ~/t07b-scratch/e3a ~/t07b-scratch/e3a-a2stop` (keeping block A's first build and record), then runs the same
command as before, at the commit that holds this file:
```
bash docs/evidence/T-07b/build-e3a.sh HEAD && tools/loop/run-block.sh docs/evidence/T-07b/block-e3a.sh
```

## 6. The suite and the files
The suite: `timeout 3700 bash --norc docs/evidence/T-07b/suite-fix1a.sh` (stop 1a's `suite-stop1a.sh` with this
stop's names; R311's check before, R305's after; the hash list of the files below checked after the run). Its records
(`suite-fix1a-host.txt`, `-hero.txt`, `-times.txt`, `suite-fix1a-files.sha256`) and its summary `suite-fix1a.txt`
are written after this file and are not in the list below. The one commit holds this file too (NEXT 69's step 3
names the commit before this file; writing it first lets the suite run beside it).

Changed: `docs/evidence/T-07b/build-e3a.sh`, `1002f82eb0589f6cb4e401601c043d9deb2cadc56f831d0b601c0f1e84d8e85b` at
stop 1a, now:
    511ddc652abe5801161a0139b63cb005f760adc604abfae6139f447433efc4ce  docs/evidence/T-07b/build-e3a.sh
New:
    ccc96dd9b4d2591a769f11c0dbc403b60e2fdb79798ac5b11acd29be2ed426ee  docs/evidence/T-07b/next-69.txt
    95dabf44b2eba858a44812eee2eb3f8f2bbc174e566c971d8b6c95465ec7e007  docs/evidence/T-07b/try-fix1a.sh
    0d3d700ac85a6c7af33fc18c96925214a6e20c390c5999d7bdac7ad7ee979a16  docs/evidence/T-07b/fix1a/sdp_stand_in.py
    cdab5b0077f1d866b416e2f1a4883fba9f8f096984250eb954b8d24d9a222714  docs/evidence/T-07b/fix1a/try-red.txt
    7eb51f133a1025b420914499c7524548cd687615c985a52df12502acf2748d4e  docs/evidence/T-07b/fix1a/red-build-e3a.txt
    62765af4ad11c13473d3a2655a922893e01afdb91ae20a0e15f139103829b677  docs/evidence/T-07b/fix1a/try-green.txt
    5cd95458def020a66e5ec248535b80a02caabd681d94a639e6a94f6154f0487e  docs/evidence/T-07b/fix1a/green-build-e3a.txt
    e48f4909b0fcf6c9a3a7ab2b8a6fcef30a4cdbe9aed29575766f00c76005abb1  docs/evidence/T-07b/suite-fix1a.sh
Unchanged (R335's listing; the try asserts both before it runs):
    161a896153fc9ac1e419da9aebdb88ef8096e3019a5857b0cb9027e28f92bb36  docs/evidence/T-07b/block-e3a.sh
    0e245f66001123f00ab8ae1415ec09cb7f73ae74ef0916986d7052d06cb2a5f8  docs/evidence/T-07b/e3a-run.sh
`next-69.txt` is NEXT 69 byte for byte: the terminal showed `<step>` as `&lt;step&gt;`; the `<step>` form hashes to
next.sh's printed `ccc96dd9…`. The HAM record (`86573b18…`, R338's) is unchanged here.
