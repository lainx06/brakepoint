# S-02 stop Q5r: E8's learning boot (block A), the read stop

Builder: Opus 5.5 / xhigh (R317 item 5). Card `docs/tasks/S-02.md` with R321 (the stop-Q5 ruling). Instruction:
NEXT.md number 56 (2026-12-01), verbatim in `e8q5/next-56.txt` (its SHA-256 is next.sh's, `c61a8b73...`). A fresh
session, started from `~/crashlab-resume.md`, in a shell without the SDP (`compgen -e | grep -c '^QNX_'` printed 0).
Compaction: none. Every file of this stop is under `docs/evidence/S-02/` (`e8q5/` and this note); `locks/card` stays
`T-04f`. Nothing in this session ran qcc, mkqnximage, dumpifs, secpolcompile or QEMU. **Block B is not changed**: its
scripts stay as committed at `50d0713`; it waits for the lead's ruling on section 7.

## 1. The owner's run and the read checks
- The owner's one command at `7a40a64` and block A (NEXT 56): `trial=SAME (... shadow ok)`, build record
  `3f127548...`; block started 2026-12-01T03:28:14Z, `run-block: block exit=0`, run-time check PASS (380 execs, 2
  pinned QEMU programs traced), `qemu_rc=0 stop_how=guest`, `done_lines=1`. Docker Desktop was quit before it.
- **`e8q5/readcheck.txt`: `readcheck=PASS (39 checks)`**
  (`python3 -I -B docs/evidence/S-02/e8q5/readcheck.py`, run under `env -i PATH=/usr/bin:/bin LC_ALL=C HOME=...`):
  - the record: `commit=7a40a64...`, one `trial=SAME`, last line `build_q5a=OK`, `script_sha256=` the blob of
    `q5/build-q5a.sh` at that commit (`daa6849e...`), `e8l_ktrace_rows=none` (R321 Q-Q5-3), and (stricter) e8l's
    mkqnximage line is the clone's with only `--secpol=secure` -> `--secpol=open`. Its SHA-256 is NEXT 56's.
  - the block's log: the two run-block lines, the owner's exec counts, the summary line; the block file run-block kept
    is `f8738f00...` (R321's listing) and `q5/block-q5a.sh` at HEAD.
  - the boot: the log's result line is the owner's; the printed word diff is the run folder's `qemu-word-diff.txt`;
    the two QEMU lines have 32 words each and differ in 5, after `-drive -kernel -pidfile -serial -monitor`, each only
    by the run folder's prefix; `run.txt` names the build record, `e8-run-q5.sh` `cedf0b0b...`, `image=e8l`,
    `repo_head=7a40a64...`; `serial.log` has the owner's SHA-256 and size.
  - R307: the record's `trial_ifs_checksums clone=[] trial=[]`; `grep -c '^Checksums:'` prints 0 for the clone, trial
    and e8l listings.
  - tied to `50d0713`'s blobs, the same at `7a40a64`, HEAD and in the working tree: `q5/build-q5a.sh`,
    `q5/e8-run-q5.sh`, `q5/block-q5a.sh`, `q5/learned.py`, `q5/e8mon-type.txt`, `scratch/e8q5_autorun.sh`. The
    record's source lines are those blobs (`e8_monitor.c` and `e8_lab_test.c` also the same blobs as at `ebde21b`,
    E8's), and (stricter) the record's `policy_copy` is the lab policy followed by `e8mon-type.txt`, and the learning
    image's staged `stage/policy.txt` is that file (`6c3f0cbc...`, 12540 bytes).
  - R312: one `trial_shadow=ok guard1=ok guard2=ok guard3=ok ...` line with `lines clone=2 trial=2`, the two users,
    `lines_left_out clone=1 trial=1`; `trial_build_files=same`; `nofield2_q5a=PASS (4 of 4 pairs PASS)` over the 17
    inputs. `e8q5/nofield2-e8q5.txt`: the same check over every file of `e8q5/` and this note (section 8).
  - Data: the kernel log has **no I/O-error line in the block's window** (60 in the whole log, on `sde`/`sdg`, about
    19:30Z to 22:01Z on 2026-11-30, estimates); its newest line (34044.0 s) is before the window (about 35615.6 s).

## 2. learned.py (NEXT 56 step 2)
`python3 -I -B docs/evidence/S-02/q5/learned.py --rev 50d0713 --run ~/s02-scratch/q5a/runs/e8l-20261201T032815Z`
(exit 0) into `e8q5/learned.txt`: `script_at_rev=same`, the serial log and build record are the ones `run.txt` names,
the env line `e8 secpolgenerate: present`, and:
- **`learned=OK kept_a=1 kept_b=0 left_out=1 comments=34`.**
- **Part A (subject `e8mon_t`), policy line 15, one statement:**
  ```
  allow e8mon_t self:ability {
      prot_exec
      trace
      map_fixed
      channel_connect:devb_t
  };
  ```
- **Part B (other subjects naming `e8mon_t`): none.** No `settypeid:e8mon_t` was recorded for the type that started
  the monitor; the autorun runs as root (F-Q5-13). R321 Q-Q5-2's part B is empty, so the copy's second change does not
  arise.
- Left out (another type's rule; never enters the copy): `allow default__unapproved default:sim_motor { write };`
  (learned from lab_test's C9 in open mode, section 6). The errors section (37 lines: dumper's two `/dev/slog2`
  lines, the runner's `signal:9`/`signal:0` as non-root 24 times, and a suggested `allow default self:ability`) and
  the unused section (410 lines) are data; learned.py marks no line in either as naming `e8mon_t`.
- The same command with `--out build/s02/q5/r1/candidate.txt` printed the same lines plus its `wrote` line
  (`diff`: only that line). `e8q5/candidate.txt` is that file byte for byte (`2eda0c29...`, 480 bytes).
- Records: `e8q5/records.txt` (`python3 -I -B docs/evidence/S-02/e8q5/records_q5.py`, e8/records.py's form): 16
  files in `e8q5/records/`: the boot's `run.txt`, QEMU lines and word diff, the build record, the clone's deploy
  manifest, the 7 non-empty step logs, the block log and guard record, and `e8l/serial-excerpt.txt` (15061 lines; every
  od dump left out; 0 serial lines name a shadow user).

## 3. Q-Q5-1: did the monitor start beside secpolgenerate? Yes.
- **The monitor's `secpolev_init()` succeeded beside secpolgenerate**: `E8MON init rc=0 errno=0(0)` (serial lines
  83908 and 98212), then 2925 events (56 custom, 56 path, 2813 ability, 24 of them denied), `E8MON end how=end`,
  `e8_monitor rc=0 how=term` (lines 98381-98384). R321's condition for its choice (a)/(b) ("if it fails so") did not
  occur. stop-q5.md's reading (section 2: init expected to fail there) was wrong in its outcome.
- **How, as far as the files show** (`e8q5/facts.txt`, `python3 -I -B docs/evidence/S-02/e8q5/facts.py`):
  - the monitor's stderr (line 98385): `e8_monitor: trace system is in use by another program`;
  - that text is not in `e8_monitor.c` (0 times at `50d0713`); it is in the staged `libsecpolev.so.1` (`026671f4...`,
    the build record's `e8_libsecpolev`) at offset 24184, beside `/dev/secpolgenerate/request` (23975),
    `secpolgen_init` and `failed to attach to /dev/name/local/_tracelog: %s` (24336), the text E8's first record printed;
  - the SDP header `secpol/secpolev.h` lines 256-257: "The dropped count is always returned as 0 when secpolgenerate is
    in use".
  - **Reading (UNVERIFIED; from the library's strings and the header, no help page describes it):** libsecpolev found
    the trace system held by secpolgenerate and took its events through secpolgenerate's interface instead of
    attaching `/dev/name/local/_tracelog` itself.
- **What follows for block B (F-Q5r-2):** the learning run did not exercise the monitor's own trace path, the one the
  enforcing images use (they have no secpolgenerate, F-Q5-14). The record holds no
  `allow_attach e8mon_t /dev/name/local/_tracelog;`, and that attach is exactly where E8's first record failed in
  both boots (`E8MON init rc=-1 errno=13`, `failed to attach to /dev/name/local/_tracelog: Permission denied`:
  `e8/e8.md` line 10; `e8/records/e8b/serial-excerpt.txt` log line 98601). Whether the library tried that attach in
  the learning image is not shown. **Block B with part A alone is likely to repeat E8's first record's init failure
  (UNVERIFIED until a run).** The docs' minimum set for secpolgenerate's own type (section 5) also holds abilities
  part A lacks: `pathspace`, `mem_phys`, `interrupt:2147418112`, `io`, `public_channel` (and `nonroot`, which a
  monitor run as root does not use).

## 4. The candidate copy and its whole diff against the lab policy
`e8q5/candidate-copy.txt` (`python3 -I -B docs/evidence/S-02/e8q5/candidate_copy.py`): the copy block B would stage
if part A were committed as `q5/e8mon-learned.txt` unchanged = lab policy + `q5/e8mon-type.txt` + the candidate, in
build-q5b.sh's `cat` order (found once in its blob at `50d0713`): `949d0114...`, 13020 bytes, 501 lines. The whole
`diff -u` of the lab policy against it (GNU diff, exit 1):
```
@@ -480,3 +480,22 @@
 # mount_point ... /dev/pfil;
 # mount_point ... /dev/pf;
 # mount_point ... /dev/sim/motor;
+
+# ---- S-02 E8 stop Q5 (R314 Q-Q4a-6): a SCRATCH copy of the lab policy, never the lab's. Lines above: the lab's
+# ---- target/secpol/lab-policy.txt byte for byte. Below: the one type added for E8's monitor (started by the scratch
+# ---- autorun with `on -T e8mon_t`). In the learning image it has no rule; the enforcing images add only the rules
+# ---- learned for it (docs/evidence/S-02/q5/e8mon-learned.txt), as the lead rules on them.
+type e8mon_t;
+# Candidate only (learned.py): the statements about e8mon_t from the learning run's
+# secpol_generated_policy section, verbatim. Part B is for the lead's ruling (R314: one type added).
+# # This represents policy updates for policy id c753906f.  It contains the rules
+
+# ---- part A: subject e8mon_t
+allow e8mon_t self:ability {
+    prot_exec
+    trace
+    map_fixed
+    channel_connect:devb_t
+};
+
+# ---- part B: other subjects naming e8mon_t (NOT taken without the lead's ruling)
```
- build-q5b.sh's own `learned_check` (its code taken from the blob, run on the file as a try, not build-q5b.sh's
  run): `learned_check=ok statements=1`. On a planted file with choice (ii)'s one added line (section 7):
  `learned_check=ok statements=2`, so build-q5b.sh would take either without a change.

## 5. Q-Q5-6: a guest tool that prints a process's type
- The local docs name one (`e8q5/facts.txt`): **pidin's `_` format code**, "(Underscore) Display the process's
  security type." (`pidin.html`); the System Security Guide uses `pidin -f a_n` "to make sure that all processes have
  a security type" (`using_security_policies.html`; also `setup_security_types.html`).
- **Not proposed for block B:** a `pidin` call while the monitor runs adds a process whose own ability tests the
  monitor would record beside lab_test's, and in an enforcing image pidin's read of another process may itself need
  abilities the lab policy does not give `default` (UNVERIFIED). That is something else added (R321: "only if it adds
  nothing else"). If the lead wants it anyway, it would be one line in the Q5 autorun's `e8_start` section,
  `pidin -p "$opid" -f a_n`, and a second new variable against E8's first record.
- In block A the type is shown another way: secpolgenerate's record names the subject `e8mon_t` for abilities a
  process of that type used, and the autorun started only the monitor as `e8mon_t` (`launched_as=on -T e8mon_t`, line
  83906). In block B the stated limit of stop-q5.md section 8 stays.

## 6. Other data from the boot (block A has no E8 verdict, stop-q5.md section 4)
- Boot 03:28:15Z to 03:30:44Z (2 min 29 s), in emulation: QEMU 8.2.2, TCG, `-smp 2`, WSL2 host.
- lab_test: `TESTS total=14 pass=13 fail=1` (line 83968): `TEST C9 FAIL ... f4_unapproved_client_got_the_motor`
  (line 83953). An open-mode image enforces nothing; secpolgenerate recorded the rule that grant needs (section 2,
  left out). Row I1 skipped: `NOTE lab_test skipped row I1 (policy generation; LAB_POLICY_GEN)` (line 83917).
- `Memory fault (core dumped)` after `---> Starting sshd` (line 29); E8's first two boots each have one such line too.

## 7. Questions for the lead
- **Q-Q5r-1 Part A.** Recommended: commit part A's one statement verbatim as `q5/e8mon-learned.txt`, with comment
  lines naming its source (learned.py at `50d0713` on run `e8l-20261201T032815Z`, policy line 15). Part B: nothing to
  rule (empty).
- **Q-Q5r-2 The attach gap (section 3).** The learning image cannot show the monitor's own trace needs, because
  secpolgenerate serves it there. The choice decides what D12.1 can say, so, as R321 put its (a)/(b), it is laid out
  for the owner:
  - **(i) part A only**, block B as designed. If both enforced inits fail at the attach with the same errno, E8 is
    INCONCLUSIVE by R311's rule, and D12.1 records that a learning run cannot teach a libsecpolev monitor its own trace
    needs (secpolgenerate serves it).
  - **(ii) part A plus one statement from the docs**, `allow_attach e8mon_t /dev/name/local/_tracelog;`, written apart
    in `e8mon-learned.txt` and marked as from the docs (secpolgen_t's minimum set, renamed), not learned: the name E8's
    first record failed on. If the enforced inits then fail on another need (for example `pathspace` or
    `public_channel`), that is data.
  - **(iii) R321 (a) in full:** part A plus every statement of secpolgen_t's documented minimum set that part A lacks,
    renamed, cited as from the docs: the abilities `pathspace mem_phys interrupt:2147418112 io public_channel` and the
    `_tracelog` attach (not `nonroot`; not `/dev/secpolgenerate/...`, which is secpolgenerate's own). A wider grant.
  - **(iv) R321 (b):** E8 stays INCONCLUSIVE, no block B; results.md says why.
  - Recommended: **(ii)**, the narrowest addition aimed at the failure E8's first record shows; one block shows whether
    more is needed. The owner chooses.
- **Q-Q5r-3 Q-Q5-6.** Recommended: keep the stated limit for block B, no pidin line (section 5).
- **Q-Q5r-4 Block B.** `q5/build-q5b.sh` (`c83a3625...`) and `q5/block-q5b.sh` (`500b22c5...`, 2 boots,
  `# timeout: 3000`) stay as committed; they read `q5/e8mon-learned.txt`, which the ruling's commit adds. Please list
  `block-q5b.sh` with that ruling if (i), (ii) or (iii) is chosen. Its 3000 s means run-block refuses a start after
  about 22:50 New York time, so the owner's run would be after 06:00.

## 8. Files and suite
- `e8q5/`: `next-56.txt`; `readcheck.py`, `readcheck.txt`; `nofield2_q5a.py`, `nofield2-e8q5.txt`; `learned.txt`;
  `candidate.txt`; `candidate_copy.py`, `candidate-copy.txt`; `facts.py`, `facts.txt`; `records_q5.py`,
  `records.txt`, `records/` (16 files). Every file's SHA-256: `e8q5-files.sha256`.
- Suite before this note's commit: `suite-q5r.txt` (with `-host`, `-hero`, `-times`), run in a shell without the SDP,
  on the files as committed.
