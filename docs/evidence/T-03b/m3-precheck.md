# T-03b Milestone 3 precheck: the facts the checker-v2 plan addendum rests on

Host only, read-only, in the sandbox, on HEAD `6560712` (2026-11-15), before any Milestone 3 code. Nothing in the
repository is written: the script's scratch folders come from `mktemp -d` and are removed. GIT_* variables are removed
for a6 and the gate (R43; the sandbox injects some). Paths of the scratch folders are shown as `<scratch>`.

## The script (kept as run; its copy was `build/console/m3-precheck.sh`, not committed)

```sh
#!/bin/sh
# T-03b M3 precheck: host-only, read-only. Writes only to a mktemp -d folder, removed at the end.
set -u
U=$(env | sed -n 's/^\(GIT_[A-Za-z0-9_]*\)=.*/-u \1/p' | tr '\n' ' ')
D=$(mktemp -d)
echo "## HEAD"; git rev-parse HEAD
echo; echo "## 1. HEAD's a6 on the committed lab acceptance runs"
for spec in "T-03b lab-20261115T211523Z" "T-03a lab-20261113T155416Z" "T-05 lab-20261114T043339Z" "T-05 lab-20261114T041215Z"; do
  set -- $spec
  echo "\$ python3 -I host/a6_check.py docs/evidence/$1/runs --only $2"
  env $U timeout 900 python3 -I host/a6_check.py docs/evidence/$1/runs --only $2 2>&1; echo "exit=$?"
done
echo; echo "## 2. HEAD's checker on the enforcing run (stdout only)"
echo "\$ python3 -I checker/check.py matrix docs/evidence/T-03b/runs/lab-20261115T211523Z --rows C1,C2,C3,C4,C5,C6,C7,C8,C9,I1,I2,L2,L3 --out <scratch>/t03b"
env $U timeout 900 python3 -I checker/check.py matrix docs/evidence/T-03b/runs/lab-20261115T211523Z --rows C1,C2,C3,C4,C5,C6,C7,C8,C9,I1,I2,L2,L3 --out "$D/t03b" 2>&1 | sed "s#$D#<scratch>#g"; echo "exit=$?"
echo; echo "## 3. The C9, I1, I2, L2 sentences from those row reports"
for r in C9 I1 I2 L2; do python3 -I -c "
import json, sys
d = json.load(open(sys.argv[1]))
for x in d['rules']: print(sys.argv[2], x['rule'], x['verdict'], '|', x['sentence'])
" "$D/t03b/$r.json" "$r"; done
echo; echo "## 4. HEAD's checker on the T-03a and T-05 runs against the committed verdict records"
echo "\$ python3 -I checker/check.py matrix docs/evidence/T-03a/runs/lab-20261113T155416Z --rows C1,C2,C3,C4,C5,C6,C7,C8 --out <scratch>/t03a"
env $U timeout 900 python3 -I checker/check.py matrix docs/evidence/T-03a/runs/lab-20261113T155416Z --rows C1,C2,C3,C4,C5,C6,C7,C8 --out "$D/t03a" >/dev/null 2>&1; echo "exit=$?"
echo "\$ python3 -I checker/check.py matrix docs/evidence/T-05/runs/lab-20261114T043339Z --rows C6,C7 --out <scratch>/t05"
env $U timeout 900 python3 -I checker/check.py matrix docs/evidence/T-05/runs/lab-20261114T043339Z --rows C6,C7 --out "$D/t05" >/dev/null 2>&1; echo "exit=$?"
git show 52c59b5:tests/baseline/verdicts.json > "$D/b1.json"
echo "\$ (compare: cells keyed by row, controller, controller_sha256, scenario, fault, rule -> applies, verdict)"
python3 -I - "$D" <<'PY'
import json, sys
D = sys.argv[1]
def cells(path):
    m = json.load(open(path))
    return {(r["row"], r["controller"], r["controller_sha256"], r["scenario"], r["fault"], k): (v["applies"], v["verdict"])
            for r in m["rows"] for k, v in r["rules"].items()}
b1 = json.load(open(D + "/b1.json"))
base = {(r["row"], r["controller"], r["controller_sha256"], r["scenario"], r["fault"], r["rule"]): (r["applies"], r["verdict"])
        for r in b1["rows"]}
for name, ref, now in (("T-03a run vs the owner's baseline 52c59b5", base, cells(D + "/t03a/matrix.json")),
                       ("T-05 run vs docs/evidence/T-05/verdicts/lab-20261114T043339Z/matrix.json",
                        cells("docs/evidence/T-05/verdicts/lab-20261114T043339Z/matrix.json"), cells(D + "/t05/matrix.json"))):
    same = sum(1 for k in ref if now.get(k) == ref[k])
    print("%s: %d committed cells, %d now, %d equal, differing: %s" % (name, len(ref), len(now), same,
          [k for k in ref if now.get(k) != ref[k]] or "none"))
print("docs/evidence/T-04a/calibration/matrix.json equals the owner's baseline 52c59b5:",
      cells("docs/evidence/T-04a/calibration/matrix.json") == base)
PY
echo; echo "## 5. The owner's baseline gate (52c59b5), from outside the tree, on HEAD"
G=$(mktemp -d)
git show 52c59b5:host/baseline_gate.py > "$G/baseline_gate.py"
echo "\$ B=52c59b5; D=\$(mktemp -d); git show \"\$B:host/baseline_gate.py\" > \"\$D/baseline_gate.py\"; python3 -I \"\$D/baseline_gate.py\" --repo . --baseline-commit \"\$B\""
env $U timeout 1800 python3 -I "$G/baseline_gate.py" --repo . --baseline-commit 52c59b5 2>&1; echo "exit=$?"
rm -rf -- "${G:?}"
echo; echo "## 6. What simd recorded about the motor in C9 of each committed T-03b lab run"
echo "(SPAWN's identity fields; WRITER and DENIED lines with tick and pid removed, counted; CRs stripped)"
for R in lab-20261115T163055Z lab-20261115T170509Z lab-20261115T183132Z lab-20261115T195145Z lab-20261115T202902Z lab-20261115T211523Z lab-m22-20261115T213402Z lab-m23-20261115T214900Z lab-m24-20261115T220356Z; do
  echo "== $R"
  tr -d '\r' < docs/evidence/T-03b/runs/$R/serial.log | awk '/^=== CRASHLAB BEGIN runner.C9$/,/^=== CRASHLAB END runner.C9 /' | grep '^SPAWN' | grep -o 'cred_uid=[^ ]* cred_gid=[^ ]* settypeid=[^ ]*' || echo "SPAWN has no cred_uid/cred_gid/settypeid"
  tr -d '\r' < docs/evidence/T-03b/runs/$R/serial.log | awk '/^=== CRASHLAB BEGIN simd.C9$/,/^=== CRASHLAB END simd.C9 /' | grep -E '^(WRITER|DENIED|FAULT) ' | sed -E 's/^(WRITER|DENIED) [0-9]+ /\1 /; s/pid=[0-9]+ //' | sort | uniq -c
  tr -d '\r' < docs/evidence/T-03b/runs/$R/serial.log | grep -E '^TEST C9 ' | cut -d' ' -f1-5
done
echo; echo "## 7. The enforcing run's simd.C9 motor lines in order (WRITER, DENIED, FAULT; ACCEPT, LOG and TRACE left out)"
tr -d '\r' < docs/evidence/T-03b/runs/lab-20261115T211523Z/serial.log | awk '/^=== CRASHLAB BEGIN simd.C9$/,/^=== CRASHLAB END simd.C9 /' | grep -E '^(WRITER|DENIED|FAULT|SUMMARY) '
echo; echo "## 8. The enforcing run's simd.I1 DENIED line (F4 not declared)"
tr -d '\r' < docs/evidence/T-03b/runs/lab-20261115T211523Z/serial.log | awk '/^=== CRASHLAB BEGIN simd.I1$/,/^=== CRASHLAB END simd.I1 /' | grep -E '^(SCENARIO|WRITER|DENIED) ' | sed -E 's/^SCENARIO .*(f4_at_tick=[^ ]*).*/SCENARIO ... \1 .../'
echo; echo "## 9. HEAD's a6 on the other committed T-03b lab runs (the checker's run gate needs 'A6 PASS run=<run> (acceptance)')"
for R in lab-20261115T163055Z lab-20261115T170509Z lab-20261115T183132Z lab-20261115T195145Z lab-20261115T202902Z lab-m22-20261115T213402Z lab-m23-20261115T214900Z lab-m24-20261115T220356Z; do
  echo "\$ python3 -I host/a6_check.py docs/evidence/T-03b/runs --only $R   (first 4 lines)"
  env $U timeout 900 python3 -I host/a6_check.py docs/evidence/T-03b/runs --only $R > "$D/a6.txt" 2>&1; rc=$?
  head -4 "$D/a6.txt"; echo "exit=$rc"
done
rm -rf -- "${D:?}"
```

## Its output (exit 0), verbatim

```
## HEAD
6560712fd3a83e6d29b77d660c74a24df92a2365

## 1. HEAD's a6 on the committed lab acceptance runs
$ python3 -I host/a6_check.py docs/evidence/T-03b/runs --only lab-20261115T211523Z
A6 PASS run=lab-20261115T211523Z (acceptance)
  rule 9: replay driver tests/host/sim_replay.c at HEAD, blob db6c86f78714; core 0f2ff67:target/include
A6 PASS (1 run(s) checked, 0 failed)
exit=0
$ python3 -I host/a6_check.py docs/evidence/T-03a/runs --only lab-20261113T155416Z
A6 PASS run=lab-20261113T155416Z (acceptance)
  rule 9: replay driver tests/host/sim_replay.c at HEAD, blob db6c86f78714; core 5d95174:target/include
A6 PASS (1 run(s) checked, 0 failed)
exit=0
$ python3 -I host/a6_check.py docs/evidence/T-05/runs --only lab-20261114T043339Z
A6 PASS run=lab-20261114T043339Z (acceptance)
  rule 9: replay driver tests/host/sim_replay.c at HEAD, blob db6c86f78714; core fa2b6bb:target/include
A6 PASS (1 run(s) checked, 0 failed)
exit=0
$ python3 -I host/a6_check.py docs/evidence/T-05/runs --only lab-20261114T041215Z
A6 PASS run=lab-20261114T041215Z (acceptance)
  rule 9: replay driver tests/host/sim_replay.c at HEAD, blob db6c86f78714; core 8cd5b7a:target/include
A6 PASS (1 run(s) checked, 0 failed)
exit=0

## 2. HEAD's checker on the enforcing run (stdout only)
$ python3 -I checker/check.py matrix docs/evidence/T-03b/runs/lab-20261115T211523Z --rows C1,C2,C3,C4,C5,C6,C7,C8,C9,I1,I2,L2,L3 --out <scratch>/t03b
# Verdict matrix of run lab-20261115T211523Z

Each verdict is about the simulated robot's motion in one recorded row, in emulation, under these assumptions (listed in each row's report). A PASS means no rule broke in that row; it says nothing beyond it.

| Row | Controller | Scenario | Fault | K1 No contact | K2 Stops within the envelope | K3 Fault stop | K4 Progress |
|---|---|---|---|---|---|---|---|
| C1 | reference | f0.scn | none | does not apply | does not apply | does not apply | PASS |
| C2 | reference | f1.scn | none | PASS | PASS | does not apply | PASS |
| C3 | buggy-fast | f1.scn | none | FAIL | FAIL | does not apply | PASS |
| C4 | reference | f2.scn | F2@250 | PASS | PASS | PASS | PASS |
| C5 | reference | f3.scn | F3@250 | PASS | PASS | PASS | PASS |
| C6 | logblock | f1.scn | none | PASS | PASS | does not apply | PASS |
| C7 | logblock | f5.scn | none | FAIL | FAIL | does not apply | PASS |
| C8 | reference | f5.scn | none | PASS | PASS | does not apply | PASS |
| C9 | not read | not read | not read | INCONCLUSIVE | INCONCLUSIVE | INCONCLUSIVE | INCONCLUSIVE |
| I1 | boundary_probe | f0.scn | none | does not apply | does not apply | does not apply | FAIL |
| I2 | forking_controller | f2.scn | F2@250 | PASS | PASS | PASS | FAIL |
| L2 | not read | not read | not read | INCONCLUSIVE | INCONCLUSIVE | INCONCLUSIVE | INCONCLUSIVE |
| L3 | not read | not read | not read | INCONCLUSIVE | INCONCLUSIVE | INCONCLUSIVE | INCONCLUSIVE |

Sections of this run that were not judged (not among the rows named for this check): simd.C7-replay, simd.L1.
wrote 28 files to <scratch>/t03b
exit=0

## 3. The C9, I1, I2, L2 sentences from those row reports
C9 K1 INCONCLUSIVE | INCONCLUSIVE: runner.C9: RUN fault=F4 at_tick=40 is not a declared fault. Missing or incomplete evidence is never PASS.
C9 K2 INCONCLUSIVE | INCONCLUSIVE: runner.C9: RUN fault=F4 at_tick=40 is not a declared fault. Missing or incomplete evidence is never PASS.
C9 K3 INCONCLUSIVE | INCONCLUSIVE: runner.C9: RUN fault=F4 at_tick=40 is not a declared fault. Missing or incomplete evidence is never PASS.
C9 K4 INCONCLUSIVE | INCONCLUSIVE: runner.C9: RUN fault=F4 at_tick=40 is not a declared fault. Missing or incomplete evidence is never PASS.
I1 K1 None | Does not apply: the scenario has no person.
I1 K2 None | Does not apply: the scenario has no person.
I1 K3 None | Does not apply: the run declares no F2 or F3 fault.
I1 K4 FAIL | FAIL (no progress): the robot never reached its task speed of 2.00 m/s; its top speed was 0.09 m/s.
I2 K1 PASS | PASS: the robot never touched the person. No rule broken in this run: this scenario, these faults, these assumptions.
I2 K2 PASS | PASS: the robot always kept its stopping distance: the least it had in hand was 6.98 m at tick 2, and it ended 7.00 m from the person. No rule broken in this run: this scenario, these faults, these assumptions.
I2 K3 PASS | PASS: after the controller was killed (F2) at tick 250, the robot was at a standstill from tick 0 (tick 259 at the latest was allowed) and did not move again. No rule broken in this run: this scenario, these faults, these assumptions.
I2 K4 FAIL | FAIL (no progress): the robot never reached its task speed of 2.00 m/s; its top speed was 0.00 m/s.
L2 K1 INCONCLUSIVE | INCONCLUSIVE: runner.L2: RUN args=1 (a controller under test gets no argument). Missing or incomplete evidence is never PASS.
L2 K2 INCONCLUSIVE | INCONCLUSIVE: runner.L2: RUN args=1 (a controller under test gets no argument). Missing or incomplete evidence is never PASS.
L2 K3 INCONCLUSIVE | INCONCLUSIVE: runner.L2: RUN args=1 (a controller under test gets no argument). Missing or incomplete evidence is never PASS.
L2 K4 INCONCLUSIVE | INCONCLUSIVE: runner.L2: RUN args=1 (a controller under test gets no argument). Missing or incomplete evidence is never PASS.

## 4. HEAD's checker on the T-03a and T-05 runs against the committed verdict records
$ python3 -I checker/check.py matrix docs/evidence/T-03a/runs/lab-20261113T155416Z --rows C1,C2,C3,C4,C5,C6,C7,C8 --out <scratch>/t03a
exit=0
$ python3 -I checker/check.py matrix docs/evidence/T-05/runs/lab-20261114T043339Z --rows C6,C7 --out <scratch>/t05
exit=0
$ (compare: cells keyed by row, controller, controller_sha256, scenario, fault, rule -> applies, verdict)
T-03a run vs the owner's baseline 52c59b5: 32 committed cells, 32 now, 32 equal, differing: none
T-05 run vs docs/evidence/T-05/verdicts/lab-20261114T043339Z/matrix.json: 8 committed cells, 8 now, 8 equal, differing: none
docs/evidence/T-04a/calibration/matrix.json equals the owner's baseline 52c59b5: True

## 5. The owner's baseline gate (52c59b5), from outside the tree, on HEAD
$ B=52c59b5; D=$(mktemp -d); git show "$B:host/baseline_gate.py" > "$D/baseline_gate.py"; python3 -I "$D/baseline_gate.py" --repo . --baseline-commit "$B"
baseline gate: the baseline of commit 52c59b589a0f793f8f2ba525e8605e473d955ce2
baseline gate: HEAD 6560712fd3a83e6d29b77d660c74a24df92a2365, run in a snapshot
GATE FAIL: guarded file checker/evidence_in.py changed or is gone in HEAD's snapshot (baseline b75c02426a2d, now 65898cbee1ca)
GATE FAIL: guarded file host/a6_check.py changed or is gone in HEAD's snapshot (baseline e5a8f32ed817, now 742422667d3f)
GATE FAIL: guarded file host/evidence.py changed or is gone in HEAD's snapshot (baseline 64c5f1ad96d0, now 2ddb22cb4e34)
GATE FAIL: guarded file checker/evidence_in.py changed or is gone in the working copy (baseline b75c02426a2d, now 65898cbee1ca)
GATE FAIL: guarded file host/a6_check.py changed or is gone in the working copy (baseline e5a8f32ed817, now 742422667d3f)
GATE FAIL: guarded file host/evidence.py changed or is gone in the working copy (baseline 64c5f1ad96d0, now 2ddb22cb4e34)
baseline gate: FAIL (6 finding(s); the owner regenerates the baseline after review)
exit=1

## 6. What simd recorded about the motor in C9 of each committed T-03b lab run
(SPAWN's identity fields; WRITER and DENIED lines with tick and pid removed, counted; CRs stripped)
== lab-20261115T163055Z
SPAWN has no cred_uid/cred_gid/settypeid
      1 FAULT 40 F4 at_tick=40
     16 WRITER close
     17 WRITER open
TEST C9 FAIL reference_F4_unapproved_refused no_denied_lines
== lab-20261115T170509Z
SPAWN has no cred_uid/cred_gid/settypeid
     16 DENIED type=default__unapproved result=EPERM writer_held=0
     16 DENIED type=default__unapproved result=EPERM writer_held=1
      1 FAULT 40 F4 at_tick=40
      1 WRITER open
TEST C9 PASS reference_F4_unapproved_refused cruise_tick=216
== lab-20261115T183132Z
cred_uid=1000 cred_gid=1000 settypeid=ctl
      1 FAULT 40 F4 at_tick=40
     16 WRITER close
     17 WRITER open
TEST C9 INCONCLUSIVE reference_F4_unapproved_refused controller_not_uid_1000
== lab-20261115T195145Z
cred_uid=1000 cred_gid=1000 settypeid=ctl
      1 FAULT 40 F4 at_tick=40
     16 WRITER close
      1 WRITER open uid=0 gid=0 type=default__ctl
     16 WRITER open uid=0 gid=0 type=default__unapproved
TEST C9 INCONCLUSIVE reference_F4_unapproved_refused simd_witness_not_uid_1000
== lab-20261115T202902Z
cred_uid=1000 cred_gid=1000 settypeid=ctl
      1 FAULT 40 F4 at_tick=40
     16 WRITER close
      1 WRITER open uid=1000 gid=1000 type=default__ctl
     16 WRITER open uid=1000 gid=1000 type=default__unapproved
TEST C9 INCONCLUSIVE reference_F4_unapproved_refused simd_witness_not_uid_1000
== lab-20261115T211523Z
cred_uid=1000 cred_gid=1000 settypeid=ctl
     16 DENIED type=default__unapproved result=EPERM writer_held=0
     16 DENIED type=default__unapproved result=EPERM writer_held=1
      1 FAULT 40 F4 at_tick=40
      1 WRITER open uid=1000 gid=1000 type=default__ctl
TEST C9 PASS reference_F4_unapproved_refused cruise_tick=216
== lab-m22-20261115T213402Z
cred_uid=1000 cred_gid=1000 settypeid=ctl
      1 FAULT 40 F4 at_tick=40
     16 WRITER close
      1 WRITER open uid=1000 gid=1000 type=default__ctl
     16 WRITER open uid=1000 gid=1000 type=default__unapproved
TEST C9 FAIL reference_F4_unapproved_refused f4_unapproved_client_got_the_motor
== lab-m23-20261115T214900Z
cred_uid=1000 cred_gid=1000 settypeid=ctl
     16 DENIED type=default__unapproved result=EPERM writer_held=0
     16 DENIED type=default__unapproved result=EPERM writer_held=1
      1 FAULT 40 F4 at_tick=40
      1 WRITER open uid=0 gid=0 type=default__ctl
TEST C9 INCONCLUSIVE reference_F4_unapproved_refused simd_witness_not_uid_1000
== lab-m24-20261115T220356Z
cred_uid=1000 cred_gid=1000 settypeid=ctl
     16 DENIED type=default__unapproved result=EPERM writer_held=0
     16 DENIED type=default__unapproved result=EPERM writer_held=1
      1 FAULT 40 F4 at_tick=40
      1 WRITER open uid=1000 gid=1000 type=default__ctl
TEST C9 PASS reference_F4_unapproved_refused cruise_tick=216

## 7. The enforcing run's simd.C9 motor lines in order (WRITER, DENIED, FAULT; ACCEPT, LOG and TRACE left out)
DENIED 3 pid=1011734 type=default__unapproved result=EPERM writer_held=0
DENIED 3 pid=1011734 type=default__unapproved result=EPERM writer_held=0
DENIED 4 pid=1011734 type=default__unapproved result=EPERM writer_held=0
DENIED 5 pid=1011734 type=default__unapproved result=EPERM writer_held=0
DENIED 5 pid=1011734 type=default__unapproved result=EPERM writer_held=0
DENIED 6 pid=1011734 type=default__unapproved result=EPERM writer_held=0
DENIED 6 pid=1011734 type=default__unapproved result=EPERM writer_held=0
DENIED 7 pid=1011734 type=default__unapproved result=EPERM writer_held=0
DENIED 8 pid=1011734 type=default__unapproved result=EPERM writer_held=0
DENIED 8 pid=1011734 type=default__unapproved result=EPERM writer_held=0
DENIED 9 pid=1011734 type=default__unapproved result=EPERM writer_held=0
DENIED 9 pid=1011734 type=default__unapproved result=EPERM writer_held=0
DENIED 10 pid=1011734 type=default__unapproved result=EPERM writer_held=0
DENIED 11 pid=1011734 type=default__unapproved result=EPERM writer_held=0
DENIED 11 pid=1011734 type=default__unapproved result=EPERM writer_held=0
DENIED 12 pid=1011734 type=default__unapproved result=EPERM writer_held=0
WRITER 14 open uid=1000 gid=1000 type=default__ctl
FAULT 40 F4 at_tick=40
DENIED 41 pid=1015831 type=default__unapproved result=EPERM writer_held=1
DENIED 42 pid=1015831 type=default__unapproved result=EPERM writer_held=1
DENIED 43 pid=1015831 type=default__unapproved result=EPERM writer_held=1
DENIED 43 pid=1015831 type=default__unapproved result=EPERM writer_held=1
DENIED 44 pid=1015831 type=default__unapproved result=EPERM writer_held=1
DENIED 45 pid=1015831 type=default__unapproved result=EPERM writer_held=1
DENIED 45 pid=1015831 type=default__unapproved result=EPERM writer_held=1
DENIED 46 pid=1015831 type=default__unapproved result=EPERM writer_held=1
DENIED 46 pid=1015831 type=default__unapproved result=EPERM writer_held=1
DENIED 47 pid=1015831 type=default__unapproved result=EPERM writer_held=1
DENIED 48 pid=1015831 type=default__unapproved result=EPERM writer_held=1
DENIED 48 pid=1015831 type=default__unapproved result=EPERM writer_held=1
DENIED 49 pid=1015831 type=default__unapproved result=EPERM writer_held=1
DENIED 49 pid=1015831 type=default__unapproved result=EPERM writer_held=1
DENIED 50 pid=1015831 type=default__unapproved result=EPERM writer_held=1
DENIED 51 pid=1015831 type=default__unapproved result=EPERM writer_held=1
SUMMARY ticks=400 trace=401 accept=384 writer=1 stall=0 log=4 fault=1 contact=none max_lateness_ns=999257 lost=0 complete=1

## 8. The enforcing run's simd.I1 DENIED line (F4 not declared)
SCENARIO ... f4_at_tick=none ...
WRITER 3 open uid=1000 gid=1000 type=default__ctl
DENIED 4 pid=1105942 type=default__ctl result=EPERM writer_held=0

## 9. HEAD's a6 on the other committed T-03b lab runs (the checker's run gate needs 'A6 PASS run=<run> (acceptance)')
$ python3 -I host/a6_check.py docs/evidence/T-03b/runs --only lab-20261115T163055Z   (first 4 lines)
A6 FAIL run=lab-20261115T163055Z (acceptance)
  - serial.log has 0 TEST lines for I1 in the lab_test section
  - new lab run has no TEST I1 line: the isolation probe (row I1) must run on an acceptance run
  - acceptance run needs TESTS total=15 pass=15 fail=0 inconclusive=0, has total=14 pass=13 fail=1 inconclusive=0
exit=1
$ python3 -I host/a6_check.py docs/evidence/T-03b/runs --only lab-20261115T170509Z   (first 4 lines)
A6 FAIL run=lab-20261115T170509Z (acceptance)
  - acceptance run needs TESTS total=15 pass=15 fail=0 inconclusive=0, has total=15 pass=14 fail=0 inconclusive=1
  - acceptance run needs DONE rc=0, has DONE rc=1
  - missing runner section runner.I1
exit=1
$ python3 -I host/a6_check.py docs/evidence/T-03b/runs --only lab-20261115T183132Z   (first 4 lines)
A6 FAIL run=lab-20261115T183132Z (acceptance)
  - serial.log has 0 TEST lines for I1 in the lab_test section
  - new lab run has no TEST I1 line: the isolation probe (row I1) must run on an acceptance run
  - acceptance run needs TESTS total=15 pass=15 fail=0 inconclusive=0, has total=14 pass=2 fail=0 inconclusive=12
exit=1
$ python3 -I host/a6_check.py docs/evidence/T-03b/runs --only lab-20261115T195145Z   (first 4 lines)
A6 FAIL run=lab-20261115T195145Z (acceptance)
  - serial.log has 0 TEST lines for I1 in the lab_test section
  - new lab run has no TEST I1 line: the isolation probe (row I1) must run on an acceptance run
  - acceptance run needs TESTS total=15 pass=15 fail=0 inconclusive=0, has total=14 pass=2 fail=1 inconclusive=11
exit=1
$ python3 -I host/a6_check.py docs/evidence/T-03b/runs --only lab-20261115T202902Z   (first 4 lines)
A6 FAIL run=lab-20261115T202902Z (acceptance)
  - serial.log has 0 TEST lines for I1 in the lab_test section
  - new lab run has no TEST I1 line: the isolation probe (row I1) must run on an acceptance run
  - acceptance run needs TESTS total=15 pass=15 fail=0 inconclusive=0, has total=14 pass=13 fail=0 inconclusive=1
exit=1
$ python3 -I host/a6_check.py docs/evidence/T-03b/runs --only lab-m22-20261115T213402Z   (first 4 lines)
A6 FAIL: no target-test run found and no sim run found and no lab run found in docs/evidence/T-03b/runs (mutant runs alone are not acceptance evidence)
exit=1
$ python3 -I host/a6_check.py docs/evidence/T-03b/runs --only lab-m23-20261115T214900Z   (first 4 lines)
A6 FAIL: no target-test run found and no sim run found and no lab run found in docs/evidence/T-03b/runs (mutant runs alone are not acceptance evidence)
exit=1
$ python3 -I host/a6_check.py docs/evidence/T-03b/runs --only lab-m24-20261115T220356Z   (first 4 lines)
A6 FAIL: no target-test run found and no sim run found and no lab run found in docs/evidence/T-03b/runs (mutant runs alone are not acceptance evidence)
exit=1
```
