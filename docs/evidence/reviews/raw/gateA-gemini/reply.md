1. **Unauthenticated serial log (`B-T02-01`), root-privileged lab TCB, and non-replayed security records weaken every verdict (especially K5)**
* **File and line:** `checker-rules.md` lines 300–302 ("K5", "What a FAIL or a PASS does not say") and lines 453–454 ("What these rules do not say"); `isolation.md` lines 15–16 ("How the controller is confined") and lines 172–173 ("What this isolation does NOT cover"); `trace-format.md` lines 69–70, 76, 112–120, and 139–144 ("Lines", "Accept log and replay", "Determinism claim").


* **What is wrong:** The host trusts `serial.log` as genuine guest output (`B-T02-01` is open). Inside the guest, `simd`, `runner`, and `lab_test` all run as `root` and base security type `default`, with no dedicated `simd` type. Host replay checks only that `TRACE` matches the recorded `ACCEPT` log; it strips `WRITER` witnesses (`uid`, `gid`, `type`) and excludes `DENIED` and `CLIENT` lines from determinism checks. `SUMMARY` also carries no `DENIED` or `CLIENT` count, and `checker-rules.md` notes that matching `lab_test`'s count only shows internal agreement in the same guest, not who wrote the record.


* **Why it matters:** A judge running evidence-only verification (`verify.sh`) verifies only internal consistency of committed text files, not that a QNX guest generated them or that QNX security policy actually refused a rogue client. Any bug or tampering in the root-privileged lab components or host capture before hashing can fabricate or alter `ACCEPT`, `WRITER`, `DENIED`, or `CLIENT` records without replay catching it.




2. **The checker is coupled to the lab's own judges (`a6_check.py`, `lab_test`), making K5 FAIL unreachable in normal runs and masking unexpected lab failures as INCONCLUSIVE**
* **File and line:** `checker-rules.md` lines 8–9, 39–40, 121–124, 306–308, and 351–364 ("What a rule reads", "K5", "1. The run gate"); `trace-format.md` lines 224–233 ("The controller matrix").


* **What is wrong:** Although the checker claims to share no code with the simulator or controllers, its mandatory Gate 1 invokes the lab's own evidence check (`host/a6_check.py`, which the checker lists among its own files alongside `host/evidence.py`), and K5 reads `lab_test`'s `TEST` line counts. On a full lab run, `a6_check.py` refuses any run where a row deviates from the expected outcome for that known controller or where a second process got the motor (R98 #1), forcing every rule in that run to `INCONCLUSIVE` before K5 (or any rule) executes. Controller-matrix runs (`M1`–`M5`) allow `PASS` or `FAIL` past Gate 1, but `M1`–`M5` cover only `f0`, `f1`, `f2` (F2), `f3` (F3), and `f5` — there is no F4 row in the matrix.


* **Why it matters:** The checker is not independent of the lab's own pass/fail judges (`a6_check.py` and `lab_test`). In normal operation, K5 can never emit `FAIL` unless `a6_check.py` itself malfunctions, and an unexpected failure of a known controller in a lab run is reported as `INCONCLUSIVE` instead of `FAIL`.




3. **Committed matrix runs where the untrusted controller held a live write FD to `runner.<label>.trace` (finding F-3) are grandfathered through the checker's run gate**
* **File and line:** `isolation.md` lines 23–25 and 37–43 ("How the controller is confined"); `checker-rules.md` lines 55–56 and 94 ("checker-v5", "checker-v7"); `CONTEXT.md` lines 246–249 (R176) and line 456 ("Isolation").


* **What is wrong:** Before R141, every controller under test inherited an open write file descriptor to the runner's evidence file `runner.<label>.trace` (and before R142, `l1()` left `/dev/sim/ctl` and `/dev/sim/motor` open across subsequent child forks). Despite this breach, `checker-v5` and `checker-v7` explicitly grandfather `PRE_R141_I1_RUNS` and the four committed `checker-v4` matrix runs (`MATRIX_V4_RUNS`) so they pass the run gate without descriptor checks.


* **Why it matters:** During those four committed matrix runs, the untrusted controller had write access to evidence read by the checker (`RUN`/`SPAWN` identity and hashes). Grandfathering compromised runs instead of marking them `INCONCLUSIVE` violates both the core isolation guarantee ("the code under test never grades itself or touches its own evidence") and R176's rule that an open inherited-descriptor doubt turns a `PASS` into `INCONCLUSIVE`.




4. **The "frozen checker" claim is weakened by post-hoc K5 authoring, seven checker versions with legacy allowlists, and a T-03b `DENIED` loophole that allows a `/dev/sim/ctl` refusal to produce a K5 PASS**
* **File and line:** `checker-rules.md` lines 20–22 ("checker-v2"), lines 26–97 ("checker-v3"–"checker-v7"), and lines 303–305 ("K5"); `CONTEXT.md` lines 78–80 ("The field as checked 2026-11-18"), lines 112–113 ("Engineer pitch"), lines 242–254 (R176), and lines 369–373 (R193); `trace-format.md` line 76 ("DENIED") and lines 397–398 ("What else the check requires").


* **What is wrong:** `checker-rules.md` states that K5's specification was written *after* its author had read the recorded T-03b runs. Between `checker-v1` and `checker-v7` (with `checker-v8` still planned), the project repeatedly modified K5, `host/a6_check.py`, `host/evidence.py`, `host/freeze_check.py`, and `target/include/lab_judge.h`, while preserving older runs via hardcoded name allowlists (`PRE_R141_I1_RUNS`, `MATRIX_V4_RUNS`, `PRE_R166_TRACED_RUNS`, and T-03b `DENIED` lines). In the grandfathered T-03b `DENIED` form, lines omit the device name, so a refused `/dev/sim/ctl` open is counted as a motor refusal.


* **Why it matters:** "Frozen before the code existed / before the test" is the entry's headline differentiator against rival submissions. Writing K5 after inspecting run outputs, iterating through eight checker/gate freezes, and retaining a legacy format where a non-motor refusal can satisfy K5 and yield `PASS` directly undermine verdict integrity.




5. **Rule loopholes allow a non-stopping controller to earn a full run-scope PASS (K2 + K4), allow a broken F2 disconnect path to pass K3, and fail valid controllers on early faults**
* **File and line:** `checker-rules.md` lines 100–103 ("Verdicts"), lines 148–151 ("Where each rule applies"), lines 172–186 ("K2"), lines 209–222 ("K3"), and lines 239–244 ("K4"); `CONTEXT.md` lines 305–307 (R184); `scenario-format.md` lines 37–43 (constants and acceleration defaults).


* **What is wrong:**
* K4 passes if `v_k >= 2000 mm/s` on *any single tick*, and K2 returns "does not apply" if `range_rep_mm` stays at 10000 (the 10 m lidar maximum). A controller can reach 2000 mm/s for one tick, then stop or reverse away before coming within 10 m of the person; K1 passes, K4 passes, K2 does not apply, and the checker emits the full run-scope `PASS` ("No rule broken in this run").


* Because K4 applies unconditionally and reaching 2000 mm/s at standard `1000 mm/s^2` takes 200 ticks, any valid controller killed or frozen before tick 200 fails K4 (acknowledged as an open fix for `spec-v1` in R184).


* K3 evaluates F2 (`SIGKILL`) using the same `N + 10` tick lease deadline as F3 (`SIGSTOP`) and never requires a `DISCONNECTED` transition. If `simd`'s QNX disconnect notification fails under F2 and the robot coasts for 9 extra ticks before lease expiry stops it, K3 still returns `PASS`.




* **Why it matters:** A controller can earn a `PASS` without ever encountering or braking for the obstacle, while a broken QNX disconnect mechanism — touted as the F2 safety proof — escapes K3 undetected.




6. **Severe cross-document contradictions: `README.md` is stuck at T-02 ("in progress"), `controller-guide.md` is at T-03a (contract v3), `trace-format.md` omits required `RUN`/`SPAWN` fields, and `CONTEXT.md` contradicts itself and the specs**
* **File and line:** `README.md` lines 8, 13–16, 32, 34, and 42–43; `controller-guide.md` lines 5, 53–62, and 88–89; `device-contract.md` line 1; `trace-format.md` lines 166–167 ("Runner section"); `checker-rules.md` lines 8–9, 11, 116–118, 274, and 383–384; `isolation.md` line 77; `CONTEXT.md` lines 30–35, 145, 196, 393–408 (R205), 445, 458, and 485–490.


* **What is wrong:**
* `README.md` claims the repo is at card T-02 (in progress), T-02 runs are not recorded yet, the runner/controllers/checker/dashboard come in later cards, and `device-contract.md` is version 2 — contradicting `device-contract.md` (v4, T-03b), `checker-rules.md` (`checker-v7`, T-04d), and `CONTEXT.md` (v4.5). It also uses "independent checker" and "ticks", violating `CONTEXT.md` §4 wording rules.


* `controller-guide.md` cites contract version 3, omits F4 and security confinement, and states verdicts come later in T-04.


* `trace-format.md`'s `RUN` template omits `F4` and its `SPAWN` template omits `cred_uid`, `cred_gid`, and `settypeid`, all of which `checker-rules.md`'s row gate and K5 require.


* `CONTEXT.md` §3 claims the checker runs on "QNX target + host" (contradicting `checker-rules.md`: host-only Python 3) and claims `/data/crashlab/out` is "writable by any process" (contradicting `isolation.md`: root-owned, mode 755). `CONTEXT.md` R205 commits to a 2D plant before the final freeze while `CONTEXT.md` §2/V8 and all technical specs remain 1D.




* **Why it matters:** `CONTEXT.md` notes that judges and automated AI reviewers may score from the README and video alone. A README stating the core lab is unbuilt, paired with schema and architecture contradictions across every doc, directly hurts Technological Implementation and Design scores.




7. **Unverified and contradictory QNX bonus claim: `CONTEXT.md` markets `secpol_resmgr_attach()` for F4, but the T-03b/T-04b specs document `resmgr_attach()` + `secpol_check_permission()**`
* **File and line:** `CONTEXT.md` lines 198 (V10) and 451 ("Architecture"); `device-contract.md` lines 153–171 ("Security policy") and line 284 ("QNX 8.0 documentation relied on"); `isolation.md` lines 15–83; `README.md` lines 32 and 39.


* **What is wrong:** `CONTEXT.md` lists `secpol_resmgr_attach()` (from T-03b) as a confirmed QNX-specific feature and plans to show "`secpol_resmgr_attach()` with the F4 refusal" on screen for the Best Use of QNX-specific Technologies bonus. However, `device-contract.md` (v4, T-03b), `isolation.md` (T-03c/T-04b), and `README.md` never mention `secpol_resmgr_attach()`; they specify that `simd` attaches via `resmgr_attach()` and enforces F4 by calling `secpol_check_permission()` inside its open handler (and `device-contract.md` cites only `resmgr_attach()` in its QNX docs list). (Because the C source is not attached, whether `simd.c` actually calls `secpol_resmgr_attach()` is unsure.)


* **Why it matters:** The QNX bonus ($3,500) is judged by QNX staff. Claiming a specific QNX 8.0 API in the pitch and video plan that does not appear in the actual device contract or isolation spec creates a claim a judge cannot verify from the documentation.




8. **Forked-child motor loophole, K5 vs R134 PID-check contradiction, and unverified process cleanup on QNX**
* **File and line:** `checker-rules.md` lines 40–42 ("checker-v4", R134), line 115 ("What a rule reads"), and lines 298–299 ("K5"); `trace-format.md` line 70 ("CLIENT"); `device-contract.md` lines 146–151 ("Known limitation: `dup()` and `fork()` (R3)"); `isolation.md` lines 55–60, 142–158 ("Containment"), and 175–176 ("What this isolation does NOT cover").


* **What is wrong:**
* `checker-rules.md` (K5) and `isolation.md` state that a forked child opening `/dev/sim/motor` looks identical to the controller because `WRITER` has no PID. This contradicts `checker-rules.md` (R134) and `trace-format.md` (`CLIENT`), which state the run gate pairs every live motor `WRITER` open with a `CLIENT` line whose `pid` must equal `SPAWN`'s `controller_pid`.


* `lab-policy.txt` explicitly grants `default__ctl` both `fork` and `pgrp` abilities, and `device-contract.md` (R3) notes that a forked child inherits an already-open motor writer fd (sharing the OCB without triggering a new `open()`, hence no `WRITER` or `CLIENT` line). A child that calls `setpgid(0, 0)` therefore survives F2 (`SIGKILL` to `-pgid`) and F3 (`SIGSTOP` to `-pgid`) while retaining write access to `/dev/sim/motor` and preventing `DISCONNECTED`.


* Post-run cleanup cannot verify all `ctl_user` processes terminated: there is no `/proc` scan, `user_gone=1` only means the helper called `kill(-1, SIGKILL)`, the post-cleanup `kill(-1, 0)` probe returned `rc=0` on all 13 rows ("uninformative"), and which processes `kill(-1)` reaches on QNX is explicitly `UNVERIFIED`.




* **Why it matters:** A controller can bypass F2/F3 process-group isolation using permitted abilities and fd inheritance, the docs contradict each other on whether forked motor opens are caught, and cleanup completeness is unverified on QNX.




9. **Isolation checks (`I1`, `I2`) rely on self-reported controller stdout, QNX descriptor scans remain unverified on target, and `stat("/dev/sim/log")` behaviour contradicts itself across docs**
* **File and line:** `isolation.md` lines 41–43, 64–83, 87–111 ("The actions row I1 tests", "The descriptors at the probe's start"); `trace-format.md` line 70 ("CLIENT"), line 182 ("EXIT" `escaped_pgid`), and lines 192–194 ("The device wait").


* **What is wrong:**
* In row I1, 7 of 8 boundary actions and the entire inherited-descriptor report (`fd_open`, `fd_scan`, `fd_scan_check`) rely solely on `boundary_probe`'s own stdout with no kernel or `simd` witness (only `open_ctl` has a `DENIED` cross-check). In row I2, `escaped_pid` is taken from `forking_controller`'s own stdout.


* `isolation.md` states that the QNX target side of the R141 `ConnectServerInfo()` descriptor scan and whether QNX copies leaked descriptors in R142 are still `UNVERIFIED` (tested only on Linux host).


* `trace-format.md` ("The device wait") states that `simd`'s `ctl` and `log` open handlers refuse `stat()`/`access()` connects, directly contradicting `trace-format.md` (`CLIENT`) and `isolation.md` (`stat_log`), which state `simd`'s log handler grants `stat()` with `access=none` and `rc=0`.




* **Why it matters:** Relying on the test subject's stdout to verify isolation undercuts the lab's non-self-grading principle; judges cannot verify that the F-3 fix works on QNX; and the `stat("/dev/sim/log")` contradiction leaves the device contract inconsistent.




10. **Kernel trace evidence can be blinded by an unprivileged controller, is ignored by `a6_check.py`/the checker, does not cover matrix runs (`M1`–`M5`), and cannot be decoded by judges without a QNX license**
* **File and line:** `isolation.md` lines 177–179 ("What this isolation does NOT cover"); `trace-format.md` lines 284–285 ("Which rows"), lines 319–320, 345–346 ("Out of the guest"), lines 354–357 ("Decoding"), lines 359–363 ("Markers"), and lines 387–390 ("Who made a marker"); `CONTEXT.md` lines 78–79, 193–194 (V5, V6).


* **What is wrong:**
* Any process can emit QNX user trace events (`TraceEvent(_NTO_TRACE_INSERTSUSEREVENT, ...)`) without `PROCMGR_AID_TRACE`, and user events carry no PID/TID (the decoder infers attribution from the thread last seen running on that CPU). Because a controller can emit arbitrary user events, it can flood the 16 MiB `over_capacity` limit or kernel buffers (unsure whether QNX rate-limits user events, but `isolation.md` confirms isolation does not stop emission). Under `trace-format.md`, a failed capture (`state != ok`) leaves the run `COMPLETE` with `usable=no`, and neither `a6_check.py` nor the checker reads any `KTRACE*` lines.


* `locks/ktrace` accepts only calibration labels `C1`–`C8` (currently `C6 C7`), not controller-matrix rows `M1`–`M5`, contradicting `CONTEXT.md`'s claim of a kernel-trace explanation per `FAIL` for unseen controller code.


* Decoding `.kev` files requires the licensed QNX SDP `traceprinter`, so judges without a QNX license cannot independently verify raw `.kev` evidence through `verify.sh` evidence-only mode or the judge bundle.




* **Why it matters:** A controller can suppress its own kernel trace without causing an `INCONCLUSIVE` run, the promised per-FAIL trace explanation does not yet apply to unseen-controller matrix runs, and unlicensed judges must trust pre-decoded trace outputs rather than verifying `.kev` files directly.