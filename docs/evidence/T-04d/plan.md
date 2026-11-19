# T-04d plan: milestone 1 and scope 2 (R165, R166, R167, LAB_FREEZE 3 and its runs)

Builder: Opus 5.5 / xhigh (the card's setting for milestone 1). Plan only: no code is written before the lead's OK.
Covered: milestone 1 and scope 2, as the owner asked. R168-R171, scopes 3-4 and A4-A5 moved to T-09 (R172), so
they are not planned here. Scope 5 (reports for this card's runs, and the card report) comes after stop 2 and is
planned then. CONTEXT 4.2 changes nothing in this card.

Read for this plan: CLAUDE.md; docs/CONTEXT.md (sections 2, 2b and 4); docs/WORKFLOW.md; docs/tasks/T-04d.md
(R165-R172); docs/tasks/T-04b.md and T-04c.md and their reports; docs/evidence/T-05/report.md;
docs/trace-format.md; docs/checker-rules.md; docs/evidence/T-04c/owner-baseline.md, owner-decode.md and
open-items.md. Code: host/freeze_check.py, host/a6_check.py (the matrix lines), host/ktrace.py, host/run_report.py
(structure), host/verify_compare.py, verify.sh, target/sim/simd.c, target/include/sim_core.h (records, sim_start,
sim_tick, faults), and the Makefile's matrix, ktrace-decode and host-test targets.

## 0. Facts checked for this plan (each with what showed it)
| # | Fact | Shown by |
|---|---|---|
| F1 | `host/freeze_check.py` knows two tags, `CHECKER_TAGS = (("checker_v5", "checker-v5"), ("checker_v4", "checker-v4"))`. a6 fixes the key as `ck = "checker_v4" if run_id in MATRIX_V4_RUNS else "checker_v5"`. After checker-v6, a matrix build would compare the checker paths with checker-v5 and be refused (OI-5). | `host/freeze_check.py` line 46; `host/a6_check.py` line 1339; `docs/evidence/T-04c/open-items.md` OI-5 |
| F2 | Tags `checker-v1` .. `checker-v6` exist. All six are annotated tag objects (v6 is on `dac28f4`). | `git tag -l -n1`; `git cat-file -t checker-vN` |
| F3 | Freeze records are numbered per card, from `lab-freeze.txt`. The first record in a card's folder must be `lab-freeze.txt`. A folder holding only `lab-freeze-3.txt` is refused ("numbered [3]: they must run from 1"), both at build time and by a6's `freeze_expected`. | `host/freeze_check.py` lines 7-10 and 64-82; `host/a6_check.py` `freeze_expected` |
| F4 | **The QNX 8.0 documentation is installed locally**, as the SDP's help plugins (`~/qnx800/target/qnx/usr/help/eclipse/plugins/`, Bundle-Version 8.0.0.20241204). Each page has the same path online under `https://www.qnx.com/developers/docs/8.0/`. The card names no network host, so I read only the local copies. The SHA-256 of each page cited is listed in section 1.2. | `ls`; each plugin's `META-INF/MANIFEST.MF`; `sha256sum` |
| F5 | The `TraceEvent()` page, "User-generated trace events": "The commands in this category do not require the PROCMGR_AID_TRACE ability." It gives `TraceEvent(_NTO_TRACE_INSERTSUSEREVENT, int event, int data0, int data1)`: "Add a user simple event containing the data defined by data0 and data1". "The class is _NTO_TRACE_USER." "The event argument must be in the range from _NTO_TRACE_USERFIRST through _NTO_TRACE_USERLAST, but you can decide what each event means." Return value: "0 for success, or -1 if an error occurs (errno is set)". | `com.qnx.doc.neutrino.lib_ref/topic/t/traceevent.html` |
| F6 | The SAT guide, "User class: _NTO_TRACE_USER": "The traceprinter label for these events is USREVENT; the IDE label is User Event. In both cases, this label is followed by the event type, expressed as an integer." The guide's simple-event tutorial shows its decoded output as `t:0x25497f48 CPU:00 USREVENT:EVENT:111, d0:0x00000001 d1:0x0000000b`. I read the tutorial and copied no code from it. | `com.qnx.doc.sat/topic/events_User_class.html`; `com.qnx.doc.sat/topic/tutorial-intro_USR_EVENT_SIMPLE.C.html` |
| F7 | The SDP header `sys/trace.h` has: line 61, `#define _NTO_TRACE_INSERTSUSEREVENT (((_Uint32t)0x00000004<<28)\|30u)`; the class enum, where `_NTO_TRACE_USER` is the 13th entry (value 12); and lines 168-169, `_NTO_TRACE_USERFIRST (0x00000000u)` and `_NTO_TRACE_USERLAST (0x000003ffu)`. | `~/qnx800/target/qnx/usr/include/sys/trace.h` |
| F8 | The tracelogger page: `-E` "Enable events, even if you're running tracelogger in daemon mode"; `-F 2` "Disable Interrupt class". **The page does not say which classes `-E` enables.** So whether the User class is recorded under lab_ktrace.h's `-d1 -E -w -c -k 64 -b 256 -F 2` is UNVERIFIED (Q2). | `com.qnx.doc.neutrino.utilities/topic/t/tracelogger.html` |
| F9 | traceprinter 1.02, the version the lab decodes with, pads the class to 16 columns and the event name to 19, for example `t:0x426d661fb0 CPU:00 THREAD          :THRUNNING          pid:...`. No decoded trace on this machine holds a USREVENT line. **How 1.02 prints a user event is UNVERIFIED.** | `build/ktrace/matrix-logblock-20261117T223608Z/M5.txt` (the owner's T-04c decode; 342 830 lines; class counts by `grep -o` and `uniq -c`) |
| F10 | `host/ktrace.py`'s `EVENT_RE` needs at least one space before the `:` after the class. A `t:0x...` line that it does not match is read by `CONT_RE` as a field named `t` of the event before it. So a USREVENT line in the guide's unpadded form would disappear into the previous event, with no error. | `host/ktrace.py` lines 59-61 and `parse_text` |
| F11 | `ktrace.py filter` keeps the events of simd and the controller only. It gives a user event to the thread last seen running on its CPU. A user event inserted by a third process would be filtered out before any check could see it. | `filter_lines`, `attribute` |
| F12 | **Two committed live runs with the same simd binary do not have byte-identical plant traces** (data under the table). | `python3 -I -B host/evidence.py trace-hashes <run>` on each run; `join` of the `plant_sha256`/`accept_log_sha256` columns; staged-binary lines of each `deploy-manifest.txt` |
| F13 | `./verify.sh` is not affected by R165-R167. Its committed records (`docs/evidence/T-04c/verdicts/*/matrix.json`) name five checker files: `checker/check.py`, `evidence_in.py`, `report.py`, `rules.py` and `host/evidence.py`. This card changes none of them. a6 at HEAD must still accept the eight listed runs (section 1.1, re-checks). | `python3 -I -B -c` over a record's `checker_sha256` keys; `host/verify_compare.py` lines 84-91 |
| F14 | T-04c's `acceptance-checks.sh` runs `r150_checks.py HEAD`, which remakes T-04c's eight reports with the generator at HEAD and compares them with the committed bytes. Once R167 adds a line, that check gives DIFFERENT at any later HEAD. The script is a record of T-04c's close (`1eb4440`). (Q5) | `docs/evidence/T-04c/acceptance-checks.sh` lines 99-100 |
| F15 | 33 committed runs hold kernel traces (55 `.kev` files). All were made before R166. | `git ls-files 'docs/evidence/*/runs/*/ktrace/*.kev'` |
| F16 | This machine: 927G free disk, 17 GB of memory available. | `df -h --output=avail .`; `free -g` |

**F12, the data.** Plant = SHA-256 of the TRACE lines without `wall_ns`; accept = SHA-256 of the accept log.
- **Lab, `lab-20261117T221738Z` (T-04b, LAB_FREEZE 2) against `lab-20261118T222336Z` (T-04c).** simd `f851a590...`,
  lab_test, buggy-fast, logblock and reference are identical; only the runner differs (T-04c R147).
  - plant DIFFERENT in C3, C4, C5, C7, C7-replay and C9;
  - plant SAME but accept DIFFERENT in C2, C8 and L1;
  - SAME in C1, C6, I1, I2, L2 and L3.
  - In C3 the controller's first command lands at tick 4 in one run and tick 5 in the other (`ACCEPT 4 1 2000` against
    `ACCEPT 5 1 2000`): scheduling, as CONTEXT says ("Replayable scenarios do not mean repeatable scheduling").
- **Sim, `sim-20261117T222852Z` against `sim-20261118T223525Z`.** Only the runner and boundary_probe differ, and the
  sim suite runs neither.
  - S5 and S6 plant DIFFERENT; S4-live and S4-live-replay accept DIFFERENT;
  - S1, S2, S2-early, S3, S4-replay1 and S4-replay2 SAME, in all three committed sim runs.
- **Matrix, `matrix-reference-20261117T045233Z` against `...223046Z`.** M1 and M2 accept DIFFERENT; M3-M5 SAME.

So a live row's plant trace changes from run to run with no change to simd. A comparison of a new live row with the T-04c
row would show differences that markers did not cause (Q1).

## 1. Milestone 1
### 1.1 R165: the run gate learns the newest checker tag
**One rule, one source.** `host/freeze_check.py` gets a pure function:
`newest_checker_tag(names, resolve, reaches)` returns `(key, tag, commit)` or `None`.
- Every tag name starting `checker-v` must match `^checker-v([1-9][0-9]*)$`. Any other name, such as `checker-v07` or
  `checker-v7x`, refuses. It is never skipped (stricter; tests).
- The tags whose commit is the given commit, or an ancestor of it, are kept. The one with the highest N is the newest.
  "Newest" means the highest number, not the tag's date.
- Its key is `checker_vN`.

`freeze_check.py` and a6 each call it with their own git reader. `freeze_check.py` uses `src_stamp.git` at HEAD. a6
uses its rule-9 `git()` at the run's commit (no replace objects, refused while GIT_* is set).

**`freeze_check.py`:**
- Prints `checker_vN=<commit>` and `checker_vN_changed_files=<n>` for the newest tag. Today `CHECKER_PATHS` is
  compared with that tag exactly as it is compared with checker-v5 (R147 F-2: working bytes against git blobs,
  skip-worktree and assume-unchanged refused).
- With no tag at all it prints `checker_v4=none` and `checker_v4_changed_files=none`, as today, so the scratch-repo
  tests and the old records keep their meaning.
- **One behaviour change, which R165's wording requires:** today a newest tag that is not an ancestor of HEAD
  refuses. Under R165 it is passed over, and the newest tag that *is* an ancestor is used. Tested.

**`host/a6_check.py` `matrix_manifest_problems` / `matrix_record_problems`:**
- The expected key comes from git: `newest_checker_tag` at the run's commit C (the manifest's `git_commit`). The
  manifest must have exactly one `checker_vN=` line and one `checker_vN_changed_files=` line for that key, and no
  `checker_vM` line for any other M.
- These are refused, each with its own reason:
  - a key that is not the newest such tag at C (for example `checker_v6` where checker-v7 reaches C);
  - a tag that does not exist (the missing-tag case);
  - a tag that resolves to another commit than the line names;
  - a named commit that is not C or an ancestor of C (the non-ancestor case).
- R147's rules stay as they are, with `ck` general: the tag line names the commit the tag resolves to, that commit
  reaches C, and (S2) `git diff --name-only <tag commit> C` over `freeze_check.CHECKER_PATHS` lists nothing (S3 for
  `none`).
- `MATRIX_V4_RUNS` stays, as a stricter cross-check: a run listed there must derive `checker_v4`. The rule alone
  already gives checker-v4 for those four runs, since checker-v5 (`60132b2`) is not an ancestor of their commits. The
  test in `tests/host/test_t04b_r141.py` keeps working.

**Tests** (`tests/host/test_t04d_r165.py`, scratch repositories from `tests/host/scratch_repo.py`, as T-04c's R147
tests):
- T1: with tags v4-v7 all reaching HEAD, freeze_check prints `checker_v7` lines.
- T2: a matrix manifest at a commit that checker-v7 reaches, carrying `checker_v7` lines, gives no checker-line
  problem.
- T3: it names `checker_v7` but no tag checker-v7 exists: refused.
- T4: it names `checker_v7` and the tag's commit does not reach C: refused.
- T5: it names `checker_v6` where checker-v7 reaches C: refused.
- T6: freeze_check with a `checker-v8` on a side commit uses checker-v7.
- T7: a malformed `checker-v*` name refuses, in both tools.
- T8: a run in `MATRIX_V4_RUNS` must derive checker_v4.
- T9: the `_changed_files` count with a checker file edited after the newest tag is 1 and the line is printed.

**Red/green** (`docs/evidence/T-04d/redgreen_r165.py`, the T-04c pattern):
- The new tests run in clean clones of `88b5dc9` (this card's start) and of the fix commit.
- Red on `88b5dc9`, each for its own reason: T1 prints `checker_v5`; T2 is refused, because the old a6 wants
  `checker_v5`; T6 refuses, because the old code refuses a non-ancestor newest tag; T7 is accepted by the old code.
  T3-T5 and T8 are refused before and after; the script prints them as "refused on both".
- Green on the fix.
- The harness is first run on the old code alone, and its run-1 output is kept (T-05 lesson).

**Mutants** (`docs/evidence/T-04d/mutants_r165.py`). One per condition the check claims (T-01 M5 lesson), each
caught by its named test, and each shown to reach that test (T-04c lesson):
- newest becomes oldest;
- the ancestor filter is dropped;
- a6 takes the manifest's own key without comparing;
- the resolve-to-commit check is dropped;
- the other-key refusal is dropped;
- malformed names are skipped;
- the `MATRIX_V4_RUNS` cross-check is dropped.

**Re-checks** (R148's pattern, no QEMU):
- the new a6 on every committed run folder of every card: every acceptance run gives `A6 PASS`. In that set: the 15
  T-04b runs, the 2 T-04c runs and the 8 runs of `docs/verify-runs.txt`;
- `freeze_check.py . T-04d` gives `checker_v6=dac28f4...` with the changed checker files listed, until the owner's tag;
- `./verify.sh --evidence-only` at the fix commit gives 8 of 8 SAME, exit 0 (F13).

**Docs:** a checker-v7 paragraph in `docs/checker-rules.md`, and its "run gate" sentence about `checker_v5` freeze
lines made general. The Makefile's matrix comment. `checker-v7-approval.md` holds the hashes, as
`checker-v6-approval.md` does.

### 1.2 R166 in simd: the kernel-trace markers
**The call** (F5, F7). From `<sys/neutrino.h>` and `<sys/trace.h>`:
```
TraceEvent(_NTO_TRACE_INSERTSUSEREVENT, int event, int data0, int data1)
```
- The class is `_NTO_TRACE_USER`, which the command sets (value 12 in `sys/trace.h`'s enum).
- The command's value is `((4u << 28) | 30u)`.
- No ability is needed (F5).

**The codes** (in `_NTO_TRACE_USERFIRST` 0 .. `_NTO_TRACE_USERLAST` 1023; Q4):

| Event | Code | data0 | data1 |
|---|---|---|---|
| cycle mark | 1000 | the cycle (simd's tick) k, 0 .. ticks_total | ticks_total |
| fault mark | 1001 | the tick of the FAULT line | the fault's number: 1-5 for F1-F5 |

**Documents cited** (local copies; SHA-256):
| Page | SHA-256 |
|---|---|
| `com.qnx.doc.neutrino.lib_ref/topic/t/traceevent.html` | `06218acf...e5b8fc` |
| `com.qnx.doc.neutrino.lib_ref/topic/t/trace_logi.html` | `0f5aae6c...0915` |
| `com.qnx.doc.sat/topic/events_User_class.html` | `01658527...c9e` |
| `com.qnx.doc.sat/topic/tutorial-intro_USR_EVENT_SIMPLE.C.html` | `52e93d98...0ec4` |
| `com.qnx.doc.neutrino.utilities/topic/t/tracelogger.html` | `77c468c9...aa0f` |
| `sys/trace.h` | `3fc98481...5f4f5f` |

**Where simd makes them.** The core (`sim_core.h`) is not changed. A new header, `target/include/sim_marks.h`, holds:
- `sim_marks_cycle(const struct sim *s, emit)`;
- `sim_marks_faults(const struct sim *s, uint32_t *cursor, emit)`: every FAULT record from `*cursor` to `s->ntrev`,
  in order.

Both only read `S` (a `const` pointer). `simd.c`'s `emit` is the one `TraceEvent` call above, and its return value is
ignored on purpose. simd records nothing about marks, so its serial lines cannot change; the decoder judges whether
the marks are there. The order in each tick is:
- **tick 0, in `main`:** `sim_start` (TRACE 0, and FAULT F5 when the log is slow) → the cycle mark 0 → the fault marks →
  `arm_next` (simd's first TimerSettime, the decoder's T_0);
- **tick k >= 1, in `on_tick`:** `now_ns()` → `sim_tick` → the cycle mark k → the fault marks for the records
  `sim_tick` made (F1, F4, and in replay mode F2/F3) → `arm_next` (when k < ticks_total) → `fire_fault` → the fault
  mark for a live F2/F3 → `reply_due_logs`.

**Why after `sim_tick`:** the mark then carries the tick simd actually recorded, with no prediction. It comes after
`now_ns()`, so `wall_ns` is read before the mark's kernel call. No handler blocks. `TraceEvent` is a kernel call that
does not block, so R31b's design note still holds.

**On the host:** a new C program, `tests/host/sim_marks_host.c`, built by a Python test as `lab_ktrace_host.c` is,
runs the core over committed scenarios and accept logs.
- It records what `emit` receives: the cycle marks are 0 .. N in order, and each FAULT record's mark comes right after
  its tick's cycle mark, as the table says.
- The core's printed trace, made with and without the mark calls, is byte-identical.
- A mutant `sim_marks.h` that writes into `S` (a cast) is caught.

**On QNX:** the `ntox86_64-gcc` compile check in the sandbox (`-Werror`, the lab's flags). The build of record is
`make lab` (section 2).

**Docs:** `docs/trace-format.md`, "Kernel trace": the two codes, their data, their order, and that markers never decide
a row or a verdict. `docs/isolation.md` gets one line: any process can insert user events, so the decoder refuses
marks that do not come from simd's thread.

### 1.3 R166 in the decoder (`host/ktrace.py`)
- **Parsing (stricter, F10).** A line starting `t:0x` that is not an event line refuses the text; it is no longer taken
  as a field. A USREVENT line must match one of two forms, or the text refuses:
  - the guide's form (F6): `USREVENT:EVENT:<n>, d0:0x<8 hex> d1:0x<8 hex>`;
  - the same with 1.02's padding (F9).
  A string event (`STR:"..."`) is parsed and is never a mark.
- **Filter (stricter, F11).** `filter` keeps every USREVENT line, whichever thread it is given.
- **The marker check** applies to every run not in `PRE_R166_TRACED_RUNS`, the 33 runs of F15. A test checks the list
  against each traced run's committed `deploy-manifest.txt`: the `src_blob` of `target/sim/simd.c` without the mark
  call. It uses the alignment T_0..T_N and simd's TimerSettime times, and AGREE needs every item below:
  - M1: every event with code 1000 or 1001 is given to simd's thread 1 (simd's pid from SPAWN). A mark from any other
    thread is DISAGREE.
  - M2: exactly N + 1 cycle marks. Their data0, in time order, is exactly 0 .. N, and every data1 is N.
  - M3: cycle mark 0 is before T_0. For 1 <= k <= N, it is at or after T_k. For k < N, it is before simd's TimerSettime
    entry made in tick k.
  - M4: fault marks pair one to one, in order, with simd's FAULT lines: data0 is the line's tick k, and data1 its
    fault number. Each lies after cycle mark k and before cycle mark k+1 (after mark N for k = N). No mark without
    its line, no line without its mark.
  - After the last tick: no cycle mark after mark N. A fault mark after mark N must belong to a FAULT line of tick N.
    Nothing after the trace stop is expected, because the runner has returned by then (T-05 lesson).
  - Result: `markers: AGREE` or `markers: DISAGREE: <the first reason>`, with the counts. A run after R166 whose trace
    has no marks is DISAGREE.
- **Outputs.** `<row>.crosscheck.txt` gains the markers lines, and `<row>.align.json` gains a `markers` object, only
  for runs after R166. For the pre-R166 runs both files stay byte for byte as committed. A test re-derives T-05's and
  T-04c's committed timeline files and finds them identical. `check` exits 1 when the markers are not AGREE.
- **The kernel fact (run_report).** For a run after R166, a FAIL row whose markers are not AGREE gets "Kernel facts:
  INCONCLUSIVE: the kernel trace's cycle markers disagree with its alignment (<reason>); no kernel fact is shown."
  (R166). Every traced row, PASS rows included, gets one line with its marker result.
- **Tests and mutants** (`tests/host/test_t04d_r166.py`, made-up traceprinter text in both forms). Each case is
  refused for its own reason:
  - a mark missing, doubled, or with the wrong cycle;
  - a mark in the wrong place;
  - a mark given to the controller (a forgery);
  - a fault mark missing, extra, or with the wrong number;
  - a USREVENT line in an unknown form;
  - a `t:0x` line in no known form.
  One mutant per check M1-M4, plus one per parsing rule. The AGREE case gives AGREE.

### 1.4 R166: "the plant trace unchanged byte for byte" (Q1)
By F12, a new live row cannot be compared with a T-04c live row byte for byte: they differ with no change at all. What
can be shown, and what I propose to show:
- **B1, the host replay, every section of every scope-2 run.** The section's scenario and accept log are replayed
  through two cores:
  - (a) the run commit's core, which is a6's rule 9;
  - (b) the core at T-04c's close commit `1eb4440`, built from that commit's `sim_core.h` and `tests/host/sim_replay.c`.
  Both must be SAME on every plant line: TRACE without `wall_ns`, CONTACT, FAULT, ACCEPT, WRITER and LOG. Also `git
  diff 1eb4440 <freeze> -- <the core files>` must be empty, and a seeded one-line core change must make (b) DIFFERENT
  (T-04b's "same code" lesson). The script is `docs/evidence/T-04d/plant_identity.py`.
- **B2, on QEMU, the rows whose inputs are fixed by committed files:**
  - the sim rows S1, S2, S2-early, S3, S4-replay1 and S4-replay2: their plant and accept hashes equal those of T-04c's
    `sim-20261118T223525Z` byte for byte. They were equal in all three committed sim runs.
  - The lab's C7-replay equals the same run's C7. In that pair the markers were recorded in C7 (traced) and not in
    C7-replay (no logger running): the same inputs with and without recorded markers.
  - Every input is first checked to exist, be non-empty and have the expected size.
- **B3, every other section against its earlier counterpart:** T-04c's lab and sim runs, and T-04b's
  `matrix-reference-20261117T223046Z` and `matrix-logblock-20261117T223608Z`. Each is compared and printed as SAME or
  DIFFERENT with its first differing line, as information. It decides nothing, for the reason F12 gives.

### 1.5 R167: device use in the run report (`host/run_report.py`)
**What it reads.** From the row's simd section only: its CLIENT, WRITER and LOG lines. From the runner section: SPAWN's
`controller_pid`, to tell the controller's opens from others'. Nothing from the controller's own output. The checker
is unchanged.

**What it writes, per row, beside the verdicts, as facts and never as a verdict.**
- `report.json`: `device_use`, holding:
  - the controller's opens per device (cycle and access);
  - other processes' opens (cycle, pid, type, device, access);
  - the WRITER open and close counts;
  - the log writes simd accepted, by outcome (`replied`, `lost`, `unblocked`, `closed`, `end`).
- `report.md`, one line, for example: "Devices used (simd's own records; facts, not a verdict): motor opened for
  writing at cycle 3; lidar opened for reading at cycle 3; log opened for writing at cycle 3, 8 writes accepted, 8
  replied."
- A device the controller never opened gets R167's words: "log device: never opened, 0 writes".
- LOG lines name no writer, so the line adds "(simd's LOG lines do not name the writer)", and lists any other process
  that opened the log for writing. In C7 that is the runner's device wait, pid 978965, at cycle 1.
- A row with no CLIENT, WRITER or LOG line says so ("No CLIENT, WRITER or LOG line recorded for this row; simd
  records CLIENT lines only under a security policy").

**The checker tag.** The report's "(checker-v6, ...)" sentence takes `--checker-tag`, so that sentence keeps the same
bytes when made with checker-v6.

**Tests** (`tests/host/test_t04d_r167.py`):
- made-up rows: controller only; runner and controller; the log never opened; every LOG outcome; no CLIENT lines (a
  sim-form section); another pid's opens (I2's child);
- A3's own check: each row's `device_use` equals a count taken separately from `serial.log` with `awk` (CR stripped);
- the eight committed T-04c reports, made again with the device-use lines taken out, equal the committed bytes, so
  nothing else changed;
- mutants: an access miscounted; another pid counted as the controller's; an outcome dropped.

### 1.6 The owner's checker-v7 step, prepared and rehearsed
These are in `docs/evidence/T-04d/`, as T-04c's were:
- **`owner-baseline.md`.**
  - Step 1: make the proposal with checker-v7 on `docs/evidence/T-03c/runs/lab-20261116T222413Z`, rows C1-C9, I1 and
    I2, with the five `--guard` files T-04c used, and compare it.
  - Step 2: the owner's baseline commit.
  - Step 3: the gate, from a copy outside the tree, with every earlier record. That is T-04c's 17, plus `dac28f4`'s
    baseline, plus T-04c's committed checker-v6 records under `docs/evidence/T-04c/verdicts/`.
  - Step 4: the annotated tag: `git tag -a checker-v7 -m "Frozen checker-v7 (T-04d, R165: checker-v6's checker; the
    run gate accepts the newest checker tag that is an ancestor of the run's commit); baseline $B" "$B"`.
- **`proposed-baseline-v7.json`:** 55 cells, cell for cell equal to `dac28f4`'s.
- **`proposal-diff-v7.txt`:** expected to differ in the card (`T-04c` to `T-04d`) and in the hashes of
  `host/a6_check.py`, `host/freeze_check.py` and `docs/checker-rules.md`, and nowhere else.
- **`gate-trial-v7.sh`:** runs blocks 1-3 in a throwaway clone outside the tree and prints `<mktemp -d>`, not the path.
- **`rehearsal-v7.txt`.**
- **`checker-v7-approval.md`.**

`git diff checker-v6 -- checker/` stays empty (K1-K5 and the whole checker unchanged; R165 asks for `rules.py`).

### 1.7 Files milestone 1 changes, and what it does not change
**Changed:**
- `host/freeze_check.py`, `host/a6_check.py` (R165);
- `target/sim/simd.c`, `target/include/sim_marks.h` (new) (R166);
- `host/ktrace.py` (R166), `host/run_report.py` (R166's kernel-fact gate, R167);
- `docs/checker-rules.md`, `docs/trace-format.md`, `docs/isolation.md` (one line);
- the Makefile (a comment);
- new tests under `tests/host/`;
- records under `docs/evidence/T-04d/`.

**Unchanged:**
- `checker/`, including K1-K5 and `thresholds.json`;
- the fixtures and scenarios, the device contract, `sim_core.h`, `tests/host/sim_replay.c`, lab_test, the runner and
  the controllers;
- `tests/baseline/`, CLAUDE.md, `.claude/`.

The baseline gate of `dac28f4` stops passing at HEAD after milestone 1, because guarded files change. Only the owner's
new baseline resolves it, as in T-04c.

**Stop 1** (commit the records, then `stop-m1.md`):
- the R165 red/green and mutant records;
- the R166 host records (marks emitted, trace byte-identical, decoder tests, the pre-R166 timeline files unchanged);
- the R167 records;
- the re-checks;
- the rehearsal;
- the full suite's counts.

Then I wait for the owner's checker-v7 step.

## 2. Scope 2: LAB_FREEZE 3 and its runs
1. **After the owner's tag, a trial run (Q2, recommended).**
   - What: one `make lab`, then the owner's decode of C6/C7. It is labelled an engineering trial, not an acceptance run
     (R187's spirit), and its records go to `docs/evidence/T-04d/trial/`.
   - Why: it answers F8 (does `-E` record the User class?) and F9 (how 1.02 prints a USREVENT line) before anything is
     frozen.
   - If the decoder or lab_ktrace.h needs a change: red on the trial's text, then green, then a commit, all before the
     freeze. If the User class is not recorded, I stop and report: the fix is a lab_test change for the lead to rule.
2. **The freeze record:**
   - `docs/evidence/T-04d/lab-freeze.txt` (Q3), naming the commit whose lab files are final;
   - `freeze_check.py . T-04d` prints `lab_freeze=<it> lab_freeze_changed_files=0` and
     `checker_v7=<the owner's commit> checker_v7_changed_files=0`;
   - from then on, no file under the frozen paths changes in this card.
3. **The pre-run record** (`docs/evidence/T-04d/prerun.md`, written and committed before the runs, never edited
   between runs; notes go under `build/console/`):
   - the commit, and a clean tree;
   - `df -h --output=avail .` and `free -g`;
   - the PC idle (the owner confirms);
   - the four commands below.
4. **The four runs.** The owner runs them in a plain shell, outside the sandbox, one at a time, in this order (QEMU
   cannot run in the sandbox: no `/dev/kvm`, no AF_UNIX):
   ```
   . ~/qnx800/qnxsdp-env.sh
   timeout --kill-after=30 1500 make lab; echo "exit=$?"
   timeout --kill-after=30 1500 make sim; echo "exit=$?"
   timeout --kill-after=30 1500 make matrix CTRL=target/controllers/reference.c NAME=reference; echo "exit=$?"
   timeout --kill-after=30 1500 make matrix CTRL=target/controllers/logblock.c NAME=logblock; echo "exit=$?"
   ```
   Each run lands in `docs/evidence/T-04d/runs/<run>/` and is committed as produced, by explicit path. QEMU is shut down
   by the run wrapper's pidfile, as in every run.
5. **The decodes** (owner, outside the sandbox): `timeout --kill-after=30 900 make ktrace-decode
   RUN_DIR=docs/evidence/T-04d/runs/<run>` for the lab run (C6, C7) and the two matrix runs (M5 each): four traced
   rows.
6. **The builder's checks, in the sandbox.** Every command and its output goes into the records:
   - a6 on each run: `A6 PASS run=<run> (acceptance)` with rule 9;
   - `make lab` 15/15 and `make sim` 21/21, built at the freeze (A6);
   - checker-v7's verdicts compared with the earlier records. Any difference is a finding:
     - the lab run against the checker-v7 baseline's 55 cells and against T-04c's lab record;
     - the two matrices against their T-04b LAB_FREEZE-2 records (25 cells each);
     - the sim TEST lines against T-04c's sim run;
   - `ktrace.py filter` and `check` on the four traced rows: crosscheck AGREE and markers AGREE (A2);
   - B1-B3 as ruled under Q1;
   - `host/a5-check.sh` items on the new `.kev` files (login and home folder; OI-4's cause does not apply to
     `reference` or `logblock`, but the check runs anyway);
   - the checker-v7 baseline gate from outside the tree, with the new records added.
7. **The owner's System Profiler look** (R166):
   - one new `.kev`: C7 of the new lab run, or logblock's M5;
   - `docs/evidence/T-04d/system-profiler.md` records whether User Events 1000 and 1001 show beside the thread states:
     a screenshot (cropped, with no home folder or login), or "not shown" as a fact.
8. **Stop 2**, with `stop-s2.md`.

## 3. Sequencing and stops
1. This plan, then wait.
2. Milestone 1, then stop 1.
3. The owner's checker-v7 step.
4. The trial (if approved).
5. The freeze, the four runs, the decodes, the checks and the System Profiler look, then stop 2.
6. Scope 5 (reports with T-04c's generator; A3 per row) and the report (A7), planned at stop 2.

Before each commit: `make host-test` and `make hero-test`, run in the background with `timeout`. I read both results,
then commit in a separate step, by explicit path.

## 4. Questions for the lead
- **Q1 (blocks A2's wording).** By F12, "plant traces equal the T-04c runs' byte for byte" cannot hold for live rows,
  even with no change to simd. Is R166's byte-identity met by:
  - B1: the host replay of every section through both cores, SAME;
  - B2: the deterministic sim rows equal T-04c's sim run, and C7-replay equals C7;
  - B3: every other section compared and reported, without a verdict?
  Or do you want B4: a new lab-side replay of T-04c's committed accept logs through the new simd on QEMU? That is more
  lab code before the freeze, and more QEMU time.
- **Q2.** A trial `make lab` and decode after the tag and before the freeze, to see the real USREVENT lines and the
  User class (F8, F9)? Without it, a format surprise after the freeze means a new freeze and every run again.
- **Q3.** The record file: freeze_check numbers records per card (F3). So I plan to name it
  `docs/evidence/T-04d/lab-freeze.txt` and call it "LAB_FREEZE 3" in the text. `lab-freeze-3.txt` alone would be
  refused. OK?
- **Q4.** Codes 1000 (cycle) and 1001 (fault), with data1 = ticks_total and the fault number; simple events, not
  string events. OK? (String events could read better in System Profiler, but they cost formatting in the tick
  handler, and the decoder would have to parse them.)
- **Q5.** R167's line goes into every report the generator makes. T-04c's committed reports are not touched, and its
  acceptance script stays a record of `1eb4440` (F14). Or do you want the line only for runs made from this card on?
- **Q6.** OI-3, OI-4 and OI-6 say "at the next lab change, the lead's call". This card is a lab change. I plan no
  change for them unless you rule one.
- **Q7 (observation, no change planned).** a6 imports `host/freeze_check.py` and `host/src_stamp.py`, and neither is in
  `CHECKER_PATHS`. The owner's baseline guards both, but a matrix run's checker lines do not compare them. Do you want
  them added (stricter; every committed matrix run re-checked first)?
- **Q8.** In the sim profile and in untraced rows, simd calls TraceEvent with no logger attached. Its result is
  ignored, and nothing is recorded. OK?

## 5. UNVERIFIED, and what this plan does not cover
**UNVERIFIED until a run shows it:**
- whether `-E` records the User class (F8);
- how traceprinter 1.02 prints a user event (F9);
- whether TraceEvent's user insert succeeds under the enforcing policy for simd's type (the page says no ability is
  needed);
- what the insert returns with no logger;
- how much time a mark adds per cycle. The decoder's existing measurement, from a tick's pulse to its TimerSettime
  entry, will show it in traced rows. It is reported, never required.

**Not covered:** R168-R171 and A4-A5 (T-09, R172); the run reports and the card report (after stop 2); anything about
a real robot or real timing. Every result is in QEMU TCG, under the listed assumptions.
