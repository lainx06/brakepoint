# SP-02 stop 1: the one-CPU measurement (E5d), its block for the owner, and the `PERM_TEST` search

Builder: Opus 5.5 / xhigh. Card `docs/tasks/SP-02.md` (`539e8d3`, R323), plan `plan.md` (`bc71f06`) sections 2.1-2.3
and 3, accepted by NEXT 59 (`next-59.txt` beside this file, byte for byte the text next.sh printed: SHA-256
`f5919f28...9580120`, next.sh's). HEAD `bc71f06`; the session's shell has not loaded the SDP (`compgen -e | grep -c
'^QNX_'` printed 0); `locks/card` stays `T-04f`. No QEMU was run by the builder; no spec text is written; nothing
outside `docs/evidence/SP-02/` is changed. Committed with `stop-2.md` (OR1-OR5) and handed off in the same round
(Q-P7). Two forks of this session (same model) drafted `perm/` and `stop-2.md`; the builder read both in full and
re-ran nothing of theirs but the checks named below.

**Summary.** Stop Q4c's image and build record can be reused (`reuse=YES`, no build step). The block boots that image
six times in the e5o form (one CPU, tracing off); the lead lists its SHA-256 `bd2b9671...` and the owner runs one
command. The readout `e5d/e5d_gate.py` carries R323's rule as its last line, fixed before the data (15 trials as
named, 6 mutants caught). The `PERM_TEST` search over the committed decode of C6 and C7: `perm_test=NONE_FOUND
security_class_enabled_by_args=no`, data for D12.1 with the plan's `-a` note beside it.

## 1. Files (untracked until this stop's commit; `sha256sum`)
| File | SHA-256 | What |
|---|---|---|
| `next-59.txt` | `f5919f28...` | NEXT 59 verbatim (R317 item 3) |
| `e5d/reuse_check.py` | `708b7f74...` | 2.1's reuse check, read only |
| `e5d/reuse-check.txt` | `3b7dbe46...` | its record at `bc71f06`: `reuse=YES` |
| `e5d/reuse_try.py`, `reuse-try.txt` | `50c45e4b...`, `3de44935...` | seed tries on planted copies: `reuse_try=PASS (10 cases)` |
| `e5d/block-e5d.sh` | `bd2b9671...` | the block (6 x e5o) |
| `e5d/block-e5d.diff` | `073c250b...` | `diff -u` against `S-02/q4c/block-q4c.sh` |
| `e5d/blockcheck.txt` | `b55e4dd8...` | blockcheck in the sandbox: only the approval refused |
| `e5d/blockcheck-noicount-try.txt` | `c1d594ab...` | try: without the icount lines, refused (F2) |
| `e5d/e5d_gate.py` | `23d4091a...` | the readout and R323's rule |
| `e5d/readout_trials_d.py` | `c60ca943...` | its trials and mutants |
| `e5d/readout-trials.txt`, `readout-mutants.txt` | `f2386b45...`, `c85fc2de...` | `trials=PASS (15 cases)`, `mutants=PASS (6 mutants)` |
| `perm/perm_search.py`, `perm-search.txt` | `41aa3108...`, `6855c0c0...` | the `PERM_TEST` search and its record |
| `perm/perm_try.py`, `perm-try.txt` | `e7663898...`, `5fcbbc79...` | its seed tries: `perm_try=PASS 25 cases` |
| `stop-2.md` | `fde9cf6b...` | OR1-OR5's options (Q-P7) |

## 2. Reuse of stop Q4c's image and record (plan 2.1, Q-P1)
`python3 -I -B docs/evidence/SP-02/e5d/reuse_check.py > docs/evidence/SP-02/e5d/reuse-check.txt` (exit 0). It reads
the values to compare from HEAD's blob of `S-02/e5c/readcheck.txt` (Q4c's read check), never from this note:
```
reuse.record=PASS ~/s02-scratch/q4c/records/build-q4c.txt: sha256 ok cbe6d1e4fa4d5537...; last_line ok 'build_q4c=OK';
  trial ok ['trial=SAME']; ktrace_rows ok ['e5c_ktrace_rows=none']; commit ok ['commit=5d4586bd8e0d65c6...']
reuse.image=PASS e5c_ifs ok ... bytes=11003472; e5c_vmdk ok ... bytes=169; e5c_disk ok ... bytes=154792448;
  clone_manifest ok records/clone-deploy-manifest.txt ... bytes=18173
reuse: data: the vmdk's extent lines ['RW 302329 FLAT "disk-qemu" 0']; e5c_disk is image-e5c/output/disk-qemu
reuse.since=PASS $ git diff --name-only 5d4586bd8e0d65c645b3f63ff2a1a4e5810f1d1d HEAD (exit 0): 186 paths, 185 under
  docs/, 1 CLAUDE.md, outside them 0
reuse.scripts=PASS e5-run-q4c.sh ok at dfc5464 8c99e8e4d8d11df0, at head ..., tree ...; e5c_gate.py ok at dfc5464
  a9bb705b53e51088 ...; e5_gate.py ok at 0c8112a 77b52010d0b25bbb ...
reuse=YES (no build step, no new image)
```
(Lines wrapped here; the record has one line per check.) Every check runs; none hides another. Seed tries
(`python3 -I -B docs/evidence/SP-02/e5d/reuse_try.py > docs/evidence/SP-02/e5d/reuse-try.txt`, exit 0): planted copies
under `build/sp02/reuse-try/` (large files as links to the real ones, nothing under `~/s02-scratch` written), one
change per case, each needing its exact failed set and the named `WRONG` part: a byte added to the record, two
`trial=SAME` lines, `e5c_ktrace_rows=M5`, other ifs bytes, the disk missing, a changed clone manifest, `--head 4ca846a`
(4 paths outside docs/: `Makefile`, `host/build_tools.py`, two T-01g tests; the scripts absent), a changed working-tree
`e5_gate.py`, an unknown commit line; plus the planted copy unchanged (`reuse=YES`). `reuse_try=PASS (10 cases)`.
e5-run-q4c.sh repeats its own record, image, QEMU-lock, `locks/accel`, disk and memory checks before each boot.

## 3. The block (plan 2.2)
`docs/evidence/SP-02/e5d/block-e5d.sh`, SHA-256 `bd2b9671a336e3a6cdf08d18326c8ae2b152562da464cf394d00e037dcde3ba7`:
block-q4c.sh's form with six calls of `bash docs/evidence/S-02/q4c/e5-run-q4c.sh e5o`, each followed by `rc_NN=$?`;
every boot runs even if an earlier one failed; exit 0 only if all six did; nothing built or deleted; no e5r boot.
Header: `# timeout: 3600`; `# uses: docs/evidence/S-02/q4c/e5-run-q4c.sh 8c99e8e4...` (unchanged since R320's
listing); block-q4c.sh's `# icount-ref:` and `# icount-var:` lines unchanged (F2). Run folders
`~/s02-scratch/q4c/runs/e5o-<UTC>`, beside Q4c's four; each boot copies the three image files into its folder
(about 166 MB a boot, about 1 GB for six).
- `python3 -I tools/loop/blockcheck.py docs/evidence/SP-02/e5d/block-e5d.sh build/sp02/empty-approved.txt .`
  (exit 1, `e5d/blockcheck.txt`): only `REFUSED: sha256 bd2b9671... is not listed in _lead/APPROVED.txt`; `ok uses ...
  8c99e8e4...`; six `ok block line N: runs docs/evidence/S-02/q4c/e5-run-q4c.sh, a declared uses file`; `ok ... line 117:
  icount shift=2,rr=record,rrfile=$RUN/replay.bin matches a reference (only rrfile may differ)`; `run forms: 11
  checked, 0 deferred to run time`; `icount values checked: 1`.
- F2 tried (`e5d/blockcheck-noicount-try.txt`, a copy under `build/sp02/blockcheck-try/` without the two icount
  lines): `REFUSED: docs/evidence/S-02/q4c/e5-run-q4c.sh line 117: icount value shift=2,rr=record,rrfile=$RUN/replay.bin,
  but the block declares no icount-ref`. So the two lines stay, though no e5r is called.
- Timeout: two boots cut at QEMU's 1210 s (1200 s plus the 10 s kill grace) and four at S-01's 124 s estimate is about
  2916 s; Q4c's two e5o boots took 64 s each. run-block.sh's hard stop (its lines 15-17) refuses a block whose timeout
  plus the 60 s grace ends after 23:40 New York time, so this block must start by about 22:39.

## 4. The readout and R323's rule, fixed before the run (plan 2.3, Q-P2, Q-P3)
`docs/evidence/SP-02/e5d/e5d_gate.py` loads `S-02/scratch/e5c_gate.py` by path (which loads `e5_gate.py`) and uses its
driver reproduction (R212), `judge_run` and `config_lines` unchanged. Its own readings (its docstring holds them):
- **Counted runs:** exactly one `image=` line, `image=e5o`, and exactly one `start_utc=` line holding a UTC time later
  than the `--rev` commit's committer time; every other run is named, judged as data, not counted. Stop Q4c's two e5o
  runs never count (they started 2026-12-01T02:09:19Z and 02:11:33Z, before `bc71f06`).
- **`E5d.c3_1cpu`:** E5 (a)'s c3 reading word for word with the counted e5o runs: FAIL at 2 or more withheld readable
  rows (even with a run missing); else INCONCLUSIVE unless exactly 6 counted runs each with inputs and complete met and
  all 5 rows readable; else PASS. A driver that does not reproduce T-04d's verdicts, or no build record, gives
  INCONCLUSIVE.
- **Last line, R323's rule:** PASS `D4.9=one-CPU ...`, FAIL `D4.9=two-CPU ...`, INCONCLUSIVE `D4.9=open ...` (Q-P3);
  each says the 5 ms limit is not changed.
- **Stricter than the plan's text (Q-S1-2):** without `--trial` it refuses unless `--rev` is the commit that last
  changed `e5d_gate.py` (so the time the counted runs must follow cannot be moved later by naming a later commit), and
  unless `e5c_gate.py` and `e5_gate.py` are also their blobs at `dfc5464` and `0c8112a` (plan 2.3 only had it print
  those). So the readout's `--rev` is this stop's commit (or a later builder commit that changes `e5d_gate.py`).

Trials (`python3 -I -B docs/evidence/SP-02/e5d/readout_trials_d.py trials build/sp02/e5d-trials-rec >
docs/evidence/SP-02/e5d/readout-trials.txt`, exit 0): synthetic run folders made by `S-02/q4c/readout_trials_c.py`'s
helpers (imported by path, unchanged) plus a `start_utc=` line; the gate with `--trial --rev bc71f06` (a fixed
committer time, 2026-12-01T18:41:37Z). One change per case, each needing its named lines and its last line:
| Case | Change | E5d.c3_1cpu / last line |
|---|---|---|
| D1 | six clean runs | PASS 0 of 30 / `D4.9=one-CPU` |
| D2 | one row withheld | PASS 1 of 30 / one-CPU |
| D3 | two withheld (two runs) | FAIL / `D4.9=two-CPU` |
| D4 | five runs | INCONCLUSIVE / `D4.9=open` |
| D5 | five runs, two withheld | FAIL / two-CPU |
| D6 | a run started at Q4c's time | not counted; INCONCLUSIVE / open |
| D7 | an e5r run among six e5o | e5r not counted; PASS / one-CPU |
| D8 | a run given twice | judged once; PASS / one-CPU |
| D9 | a run's inputs fail (`-smp 2`) | INCONCLUSIVE (6 counted, 5 met) / open |
| D10 | a start exactly at the rev's time | not counted; INCONCLUSIVE / open |
| D11 | no `start_utc=` line | not counted; INCONCLUSIVE / open |
| D12 | seven counted runs | INCONCLUSIVE / open |
| D13 | two withheld rows only in an uncounted run | PASS 0 of 30 / one-CPU |
| D14 | no `--trial`, `--rev bc71f06` (file not committed) | `e5d=STOPPED readout_not_at_rev`, exit 2 |
| D15 | two `start_utc=` lines | not counted; INCONCLUSIVE / open |

`trials=PASS (15 cases)`. Mutants (`... readout_trials_d.py mutants build/sp02/e5d-mutants-rec >
docs/evidence/SP-02/e5d/readout-mutants.txt`, exit 0), each a copy with one change, run on its named case: m1 FAIL at
3 (D3), m2 the start check removed (D6), m3 e5r counted (D7), m4 the complete count dropped (D9), m5 "at least 6" for
"exactly 6" (D12), m6 a start at the rev's time counted (D10): `mutants=PASS (6 mutants)`, each CAUGHT. A first run of
both (in `build/sp02/`, before the trials script printed its own SHA-256) gave the same results.

## 5. The `PERM_TEST` search (plan section 3, R323 Q-E8-2)
`python3 -I -B docs/evidence/SP-02/perm/perm_search.py > docs/evidence/SP-02/perm/perm-search.txt` (exit 0). Inputs,
all matched: `build/ktrace/lab-20261119T173829Z/decode.txt` (1375 bytes, `66be0ade...`); C6.txt and C7.txt with
decode.txt's `text_bytes` and `text_sha256`; HEAD's blobs of `T-04d/runs/lab-20261119T173829Z/ktrace/C6.kev` and
`C7.kev` with its `kev_sha256`. The record, abridged:
```
manifest git_commit=644b86ea208e61731c9ec8b5762ec9d50da7f599 mutant=none
kt_args_line=#define KT_ARGS "-d1", "-E", "-w", "-c", "-k", "64", "-b", "256", "-F", "2"
kt_args_has_a=no
C6 args_line=TRACE_TRACELOGGER_ARGS:: tracelogger -d1 -E -w -c -k 64 -b 256 -F 2 -A crashlab_row=C6 -f /dev/shmem/crashlab.C6.kev
C6 args_has_a=no
C7 args_has_a=no
C6 lines=348444 cr_lines=0 event_lines=162663 event_lines_read=162663 event_lines_not_read=0
C6 classes=8 (COMM 14517, CONTROL 1147, KER_CALL 20048, KER_EXIT 20037, PROCESS 106, SYSTEM 17699, THREAD 88407,
  USREVENT 702)
C7 lines=344279 cr_lines=0 event_lines=159778 event_lines_read=159778 event_lines_not_read=0
C7 classes=8 (COMM 14483, CONTROL 1130, KER_CALL 19956, KER_EXIT 19948, PROCESS 106, SYSTEM 17206, THREAD 86246,
  USREVENT 703)
C6 perm_test_label_lines=0  perm_test_anywhere_lines=0  perm_any_case_lines=0   (C7 the same)
perm_test=NONE_FOUND security_class_enabled_by_args=no
```
(The record prints one `class` line per class; they are joined here.) **What it means, the plan's reading accepted by
NEXT 59:** the two committed captures hold no `PERM_TEST` line and no line with `perm` in any case, and neither was
taken with `-a`, the tracelogger option that enables the Security class (F5, the utility page). That is what the docs
predict, so the committed traces cannot show whether the kernel would record the policy's checks. An auditor reading
a row's own trace would need `-a` in lab_test's capture, a lab change that R323 leaves for a later choice. What
traceprinter calls the Security class, and whether the kernel records `PERM_TEST` with `-a` here, are UNVERIFIED.
Seed tries (`python3 -I -B docs/evidence/SP-02/perm/perm_try.py > docs/evidence/SP-02/perm/perm-try.txt`, exit 0):
`perm_try=PASS 25 cases`, among them a planted Security-class `PERM_TEST` line (FOUND 1), `-a` in the arguments
(`=yes`), a size that is not decode.txt's (STOPPED), CRLF line ends, and a clean copy (the real counts). The git reads
(HEAD's `.kev` blobs, the manifest's commit, `KT_ARGS`) are not redirected by `--root`, so a missing blob there was
not tried (listed in the record).

## 6. The owner's step (one command; no build)
After the lead lists `bd2b9671a336e3a6cdf08d18326c8ae2b152562da464cf394d00e037dcde3ba7  block-e5d.sh` in
`_lead/APPROVED.txt`: Docker Desktop quit and nothing else heavy running (R318, R319; the readout will ask for the
`wsl -l -v` answer), then in the Ubuntu terminal app, at the repository root, at this stop's commit or a later one that
changes nothing the block uses, started by about 22:39 New York time:
```
tools/loop/run-block.sh docs/evidence/SP-02/e5d/block-e5d.sh
```
No build step comes first (Q-P1: reuse). While it runs, the builder runs no suite, build or test. The block's log
ends `== block-e5d summary: e5-run-q4c 1:e5o exit=... 6:e5o exit=...`. e5-run-q4c.sh's last line after each boot
names stop Q4c's readout (`e5c_gate.py`): that line is stop Q4c's text, kept unchanged, and not this stop's readout.

## 7. After the block (plan 2.4, the next NEXT)
`e5d/readcheck.py` in `S-02/e5c/readcheck.py`'s form with stop 1's values; then `python3 -I -B
docs/evidence/SP-02/e5d/e5d_gate.py --rev <this stop's commit> --work build/sp02/e5d/<new> --run <the six folders>` into
`e5d/readout.txt`; records as `S-02/e5c/records_c.py` makes them into `e5d/records/`; `e5d/e5d.md` with the verdict,
scope and assumptions. If the last line is `D4.9=open`, STOP there (Q-P3).

## 8. Questions for the lead (each with a recommendation)
- **Q-S1-1 The listing.** List `block-e5d.sh` (`bd2b9671...`, `# timeout: 3600`, uses `e5-run-q4c.sh 8c99e8e4...`, the
  icount lines of block-q4c.sh). Recommended: yes.
- **Q-S1-2 Two refusals stricter than plan 2.3's text.** `--rev` must be the commit that last changed `e5d_gate.py`, and
  `e5c_gate.py`/`e5_gate.py` must also be their `dfc5464`/`0c8112a` blobs (section 4). Shown: D14 (refused when the
  file is not at `--rev`); the other branches of that refusal were not tried (the file is not yet committed).
  Recommended: accept as the plan's readout made stricter.
- **Q-S1-3 The readout's runs.** Give the readout only the six new folders (Q4c's two e5o runs are already read in
  `S-02/e5c/readout.txt` and would print as not counted). Recommended: yes.

## 9. UNVERIFIED
- Whether six one-CPU boots complete at this hour as Q4c's two did (64 s each, 0 of 10 rows withheld); E5d's result.
- Why two-CPU TCG runs stalled here (R321). What traceprinter calls the Security class; whether `-a` would record
  `PERM_TEST` (section 5).
- The refusal's branches named in Q-S1-2 other than D14's.

## 10. The suite (A4) and the commit
`suite-stop1{,-host,-hero,-times}.txt` beside this note: `make host-test` and `make hero-test` run as S-02 ran them
(`build/sp02/suite-stop1.sh`, `timeout`, stdin from /dev/null, the SDP not loaded); read before the commit, which is a
separate step by explicit path (only `docs/evidence/SP-02/`).
