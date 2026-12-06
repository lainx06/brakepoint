# Project context: QNX Global Hackathon entry (working name: Crash-Test Lab)

Source of truth for scope, rules and schedule. **Version 4.9, 2026-12-06 (R173-R210, R310, R317, R350, R377; 4.1-4.6 add amendments
R183-R197, R205 (the 2D plant), R207 (the cold-viewer test), R210 (the competitor watch) and R310 (the grand-prize push) at the end of §2b):** the entry is built as a finished
v1.0 product, not a demo (owner's direction), after review rounds 2 and 3, fact-checked by the lead and approved by the
owner (`docs/evidence/reviews/round2-triage.md`, `round3-triage.md`). **Section 2b states the v1.0 scope and wins
wherever older text in this file disagrees with it.** Planning is not limited by team size or time (owner).
Version 4.8 (2026-12-03): the F7 and F8 rows of the fault table (§2) state what T-07 and T-07b measured; R350 at the
end of §5 keeps the 2D plant in v1.0 and sets the card order from here.
Version 4.9 (2026-12-06): R377 at the end of §5 adds the claims review's approved items, robot profiles and a C++
controller (T-19).
Version 3, 2026-11-14 (R79; §4 checker-scope line amended 2026-11-16, R100): repositioned after three judge-audit
reports (two ChatGPT, one Gemini), fact-checked by the lead against the official rules, the Devpost gallery and our
repository, and approved by the owner (items 1-11 of the lead's triage). Version 2 (2026-11-12) widened scope after two
deep-research reports; version 1 was prepared 2026-11-09. The working name is a placeholder; the user picks the final
name.

## 1. Competition
**QNX Global Hackathon** (Devpost, qnx.devpost.com), QNX's first global hackathon. Solo. Deadline
**Dec 15, 2026, 2:00 PM ET**. Internal target: **Dec 13, 6:00 PM ET**. Winners announced February 2027.

- **Category: Developer Tooling & Host Tools.** The product tests QNX software; the robot is the example workload.
  A submission selects exactly one category (rules, checked 2026-11-14).
- **Prize targets (R79, checked 2026-11-14 on qnx.devpost.com and /rules):** a project can win one Overall prize, one
  Bonus prize and one Community Choice prize.
  - **Overall: aim for the Grand Prize ($10,000)**, drawn from all eligible submissions by the highest judging scores.
    The same scores decide the fallbacks: Best of Developer Tooling ($4,000), runner-up ($2,000), Honorable Mention
    ($1,000 x 3). One plan (raise the four scores) chases all of them.
  - **Bonus: Best Use of QNX-specific Technologies ($3,500) is the primary target**; Best Codelab/Tutorial ($3,500) is
    submitted too as the backup. Only one bonus can be won.
  - **Community Choice** (blog and social feature, QNX swag; no cash listed): public votes, Jan 15-29, 2027, one vote
    per person per submission. A promotion job, not a build job (V11).
  - Whether a Grand Prize winner can also take a category prize is not stated; plan on Grand Prize + one bonus +
    Community Choice as the ceiling.
- Judging may use expert panels, peer review and **automated AI-driven analysis** (rules), so the README is structured
  for a fast, literal reader: claims next to the file, function and output that show them.
- Judging: Stage 1 pass/fail (the idea reasonably fits the theme and reasonably applies QNX 8.0). Stage 2, four
  **equally weighted** criteria, in this order: Technological Implementation, Design, Potential Impact, Innovation &
  AI Creativity. **Ties are broken by the first criterion, Technological Implementation**, then the next.
- Judges may score from the video and description alone. **The video and README carry the entry.**

### Official rules (checked 2026-11-12 on qnx.devpost.com/rules)
- The repository is public and carries an **open-source license file**, visible in the repo page's About section. No
  specific license is required.
- A project may be new or **significantly updated** during the submission period. Only the Open-Source Contribution &
  Ports category requires a new repository. (Ours is new anyway: created Nov 10, 2026.)
- The submission is the entrant's **original work**; third-party SDKs, APIs, data and open-source code are allowed
  only under their licences.
- Must reasonably apply QNX 8.0; the README names the files, APIs and output that show it.
- Video **under 3 minutes** (judges need not watch past 3 minutes), public on YouTube, showing the project working on
  its target. No third-party trademarks, copyrighted music or other material without permission.
- The codelab/tutorial bonus needs the URL of a codelab or tutorial **authored during the submission period** that
  teaches a task on or for QNX 8.0.
- Entrants must be 18 or older.

### Our own stricter rules (our policy, not event rules; never described as event rules)
- **MIT license** (our choice of open-source license).
- **No code copied from QNX samples, tutorials or wikis**; reading them is fine. No RING3 code.
- Build/run instructions name the QNX version, the target (QEMU x86_64) and the toolchain.
- No AI-vendor or distro branding on screen.

### Prior art we must clearly differ from
QNX's 2026 H1 catalog lists **moco** (a deterministic safety layer between AI and robot motors) and **AEGIS** (an
offline QNX safety decision engine), both cuHacking 7 projects. Their exact award status is not stated by us. Both are
**runtime safety layers**: things you deploy to react at runtime. We are the **test lab that breaks controllers and
safety layers before deployment and grades the recorded outcome**. The README speaks of them respectfully, as the kind
of runtime layer this lab is built to test, never as a target of criticism. We build no supervisor or safety layer of
our own (R79, item 1).

**Live competition (Devpost gallery, checked 2026-11-14; entrants' own descriptions):** **qshim** (fault injection,
record and replay in front of an unmodified QNX 8 driver via `_RESMGR_FLAG_BEFORE`, a security policy, Python stdlib
host tools, a seven-step codelab; no PASS/FAIL grading), **Split Loop** (a SCHED_FIFO loop isolated from an untrusted
planner, an enforcing security policy, a naive synchronous `MsgSend` A/B baseline), **qsentry** (sensor fault
detection on QNX in QEMU). Consequence: **"QNX fault injection" is not our headline.** Our headline is the separate,
frozen checker that grades what the robot actually did, with the QNX kernel trace explaining why; faults are only the
test input.

**The field as checked 2026-11-18 (R173; entrants' own pages; detail in round2/round3 triage):** **Faultline** (QNX
fault injection with PASS/FAIL against campaign limits, deep native IPC, a live dashboard, two real unplanted bugs
found; no secpol, tracelogger only as future work): the main threat in our category. **Blueprint** (message contracts
checked against tracelogger traces and compiled into secpol; Pages, codelab): the main threat for the QNX-specific
bonus. **Jolt** (chaos engineering, resource-manager interposition, a 0-100 score, a real bug found in QNX's own
shim-demo). **GENESIS RT** (a hash-linked evidence passport for code it generates). **deadline-ci** (traces to
pass/fail timing budgets in CI; QEMU icount). **qnx-trace-studio** (critical path, priority inversion, Perfetto).
**Timeslice**, **QNX Test Farm**. Consequences: generic trace analysis, fault injection, evidence hashes and a no-QNX
path are common; what no checked entry combines is **grading the robot's physical outcome, for controller code the lab
has never seen, with a frozen checker, secpol isolation and a kernel-trace explanation per FAIL.** The positioning
sentence (R173): "It grades robot code it has never seen, by what the robot did, with a checker frozen before the code
existed." The judges listed on qnx.devpost.com are nine QNX staff. The public gallery usually opens after the deadline,
so the field is incomplete.

Wider prior art to name in the README, as text only and never shown in the video (checked 2026-11-12):
**ros2_fault_injection** (open source, announced Sep 2026) injects faults into ROS 2 topics, transforms and services
and checks assertions. **Rockwell Automation's Emulate3D Factory Test** does virtual factory acceptance testing, with
automated test runners and fault injection. Our difference: faults are injected with **QNX OS mechanisms** (process
kill, stop, security policy, resource-manager latency), and the verdict judges the **simulated robot's physical
motion**, not software messages. Claim the second part only once T-04 shows it.

## 2. The idea
**One sentence a non-technical judge must remember (R79):** "Crash-Test Lab breaks robot software on purpose and
grades what the robot actually did, before the code goes near a real robot."

**Plain-English pitch:** "A crash-test lab for robot software. Before new control code goes near a real robot, this
lab runs it on QNX against the moments that cause accidents: a person stepping out, a frozen program, a slow disk.
A separate checker grades what the robot actually did, and QNX's own kernel trace shows why."

**Who uses it, and when (R79, item 2):** a robotics team whose robot computer runs QNX receives controller code from a
supplier, a colleague or an AI coding agent. Before that code moves a real robot, they run it in this lab on an emulated
QNX target and get a PASS / FAIL / INCONCLUSIVE report card tied to the kernel events behind any failure.

**Why QNX, in its own mechanisms (never a comparison):**
1. **Resource managers:** the robot's devices are path names with a fixed message contract, so the lab's motor, lidar
   and log stand in for real devices and the controller runs unchanged.
2. **Synchronous message passing:** when the controller waits on a device, the kernel records a named thread state
   (REPLY-blocked), so the lab can show why the robot didn't stop, not only that it didn't.
3. **Process isolation in a microkernel:** the lab can kill or freeze the controller while the devices and the
   evidence keep running.

**Engineer pitch:** a QNX 8.0 behavioral test lab for motion controllers. The simulated robot's devices are QNX
resource managers (`/dev/sim/motor`, `/dev/sim/lidar`, `/dev/sim/log`) with a documented device contract; a controller
that uses this contract needs no lab-specific changes. A scenario runner injects faults with QNX mechanisms; a
**separate checker, frozen before any fix it judges,** grades the simulated robot's actual motion (never the
controller's own claims); each run produces a report with an evidence chain and a replay.

### Verdicts (per rule, per run)
- **PASS:** the rule held, and the evidence is complete.
- **FAIL:** the rule broke; the report shows command ID → broken rule → state snapshot → braking → result.
- **INCONCLUSIVE:** missing or incomplete evidence (lost trace events, a run that didn't finish). **Never PASS.**
- A run where the robot never makes task progress is **FAIL (no progress)**, so "never move" can't pass.
- A PASS always states its scope in the report: "no rule broken in this run: this scenario, these faults, these
  assumptions". It never generalizes beyond the runs made (R35).

### Fault suite
| # | Fault | Injected how | Core or stretch |
|---|---|---|---|
| F1 | Person steps into the path | Scenario script moves a person into the lidar's view | Core |
| F2 | Controller crash | `SIGKILL` the controller; `/dev/sim/motor` sees the disconnect | Core |
| F3 | Controller freeze | `SIGSTOP` the controller; the motor's command lease must stop the robot | Core |
| F4 | Unauthorized motor access | A rogue process launched under a restricted security type tries to open `/dev/sim/motor` for writing | Core (QNX bonus) |
| F5 | Slow log device | `/dev/sim/log` adds latency to writes (realistic slow storage) | Core (the AI scene needs it) |
| F6 | Sensor goes silent (R175) | `/dev/sim/lidar` stops producing new measurements (`measured_tick` stops advancing); variant b also stops replying to reads, so a controller without a kernel timeout stays REPLY-blocked | Core (v1.0) |
| F7 | CPU hog (R175, R183; T-07) | Busy `SCHED_FIFO` threads at the scenario's priority (`f7_priority`, never the controller's 30, the runner's 35 or simd's 40), started and stopped by the runner at the scenario's ticks. simd's channel is fixed-priority (R31c), so simd's priority is not inherited from clients. **Measured in emulation on the lab's two virtual CPUs (R331, `F7.m2=KEPT`; `docs/scenario-format.md`):** a hog at 33 with 2 threads takes both CPUs and the trace shows the controller preempted (READY for 10 ms or more) while simd keeps ticking; with 1 thread no such interval was seen (data, no rule). **A hog above simd's priority** stalls the plant, which the timing gate makes INCONCLUSIVE | Core (v1.0) |
| F8 | Supervised restart (R175, R183; T-07b) | QNX's High Availability Manager (`ham`, a QNX 8.0 service the lab starts and configures around F8 runs only; not automatic) restarts the controller after a `SIGKILL`; its launcher runs the new controller under the controller's own security type. The F8 rule (K8, `c <= R_regain`) grades whether the new controller regains control within the stopping envelope; it becomes a checker verdict with checker-v8 (T-12). **Measured in emulation by T-07b's readout (R344, R349):** 4 of 4 F8 runs regained control 57 to 87 ticks inside the envelope, and HAM never opened the motor itself (R342: "the supervisor (QNX HAM) holds the motor right it hands on to the controller it restarts; it never opens the motor itself, and the run's records show that."). The README states how `ham` was configured | Core (v1.0) |

### Physics (so it isn't a toy)
- Metric units, integers only (micrometres); robot footprint; acceleration and braking limits; sensor latency in ticks.
- **Virtual time:** the plant advances on deterministic ticks (nominally 10 ms). Physics, the motor lease and sensor
  latency all count ticks; wall time is recorded but never decides anything, so slow emulation can't flip a verdict
  (R31a). A run's recorded commands replay to a byte-identical plant trace. **Replayable scenarios do not mean
  repeatable scheduling**; the README says so.
- Stopping envelope used by the checker: `d_required = v·T_reaction + v²/(2·a_brake) + margin`.
- The motor resource manager enforces a command lease itself, so a dead controller can't leave the robot moving.
- Labelled honestly as a **simplified one-dimensional software-in-the-loop test plant**.

### Controllers shipped (the report card's subjects)
1. **reference:** a small controller that passes the core suite.
2. **buggy-fast:** a deliberate mutation (labelled as such) that fails F1.
3. **ai-patch:** the real output of an AI coding agent (see the AI scene), kept as committed files.
4. **ai-fix:** the agent's fix, re-run against the frozen checker.
5. **contract-only** (R79, item 1; replaces the supervisor): a controller written by the AI coding agent from
   `docs/device-contract.md` and `docs/controller-guide.md` alone (the prompt and the agent's output committed as
   produced), run unchanged through the matrix. It is the evidence for "a controller that uses this contract needs no
   lab-specific changes"; the codelab (V9) teaches the same path. Its verdicts are whatever the lab finds.
The demo shows swapping controller binaries with **no lab changes**.

**Calibration set (R35, 2026-11-12):** the lab shows that it works instead of claiming it. The reference controller
must PASS every core fault, and one deliberately broken controller per core fault (labelled as a deliberate mutation)
must FAIL that fault. Some faults are handled by the lab's own devices (for example, the motor's command lease stops the
robot in F2/F3 whatever the controller does). For those, the calibration is the lab's own mutants (the m-series), and
the table says so rather than inventing a controller bug. T-03a fixes the first list: `buggy-fast` for F1, `logblock`
(a blocking log write in the control loop) for F5, m1 for F2/F3; T-03b adds F4's. The table appears in the
report card (V4) as "the lab checks itself", and the committed expected results are compared after every change.

### The AI scene (honest version)
1. Prompt a real coding agent: "add diagnostic logging to the controller's control loop".
2. Commit exactly what it produced: the prompt, model and version, the patch, the build output.
3. The patch passes the controller's ordinary unit tests.
4. The lab runs F1 + F5: the blocking log write inside the control loop delays braking, and the robot crosses the
   stopping boundary. FAIL, with the replay and the trace showing the controller thread blocked on the log write.
5. Feed the FAIL report to the agent (the owner approves each step); commit its fix; re-run: PASS on the full suite.
- Headline, once T-04 shows it (R35): **"It catches failures that never crash."** In the AI scene nothing crashes and
  no error is printed; only the robot's motion shows the failure.
- **Provenance is visible:** the frozen checker's commit and tag, the patch and fix hashes, both runs and the report
  that went back to the agent.
- The checker and thresholds are frozen (committed and tagged) **before** step 5. The agent never edits the lab.
- If several attempts were made, the README says so. If the agent never produces the hazard, the scene uses
  `buggy-fast` labelled as a deliberate mutation instead, and never says "the AI discovered this bug".
- **Size (R79, item 6; kill date removed by R178):** 20-25 seconds in the video. The v1.0 AI campaign (§2b) replaces
  steps 1-5; if it produces no clean before/after, the deliberate-mutation story (`logblock`, C7/C6) carries the demo.
- The agent is shown as "an AI coding agent", in an unbranded terminal; no vendor names, logos or editor chrome.

### What judges see (approved 2026-11-12; built in the visible-results cards)
| # | Feature | Why |
|---|---|---|
| V1 | **Hero demo at three levels:** the replay (physical consequence), the FAIL verdict (the lab), and the QNX System Profiler timeline showing the controller thread blocked on the log write (kernel evidence) | One sequence that lifts all four criteria and the QNX bonus |
| V2 | **Trace linked to the replay:** the replay timeline jumps to the tick where the trace shows the block | Ties QNX evidence to the picture |
| V3 | **2D replay with the AI before/after overlay:** red path (patch) against green path (fix), stopping margin in cm, the verdict | Wins the first 30 seconds |
| V4 | **Report card:** every controller × every fault, PASS / FAIL / INCONCLUSIVE in one grid. Each FAIL shows, beside the verdict, the kernel facts of the failing moment ("control thread waiting for log reply, cycles 506-514"), attached by the report generator as evidence, never by the checker and never as the cause (R79, item 4) | "The lab that grades safety layers" in one picture |
| V5 | **`verify.sh`:** two modes (R79, item 5). **Full:** boots the QEMU target headless, runs the fault matrix and prints the summary (TCG default; KVM optional; needs a QNX licence). **Evidence-only:** no QNX needed; re-derives every committed verdict from the committed traces with the stdlib checker and host replay, and prints the same summary and hashes the README and video show | Finished-tool feel; judges can actually run something |
| V6 | **Judge bundle:** a committed folder with one complete report, its JSON, replay, trace, hashes and screenshots, generated at release | Judges without a QNX license can still inspect real results |
| V7 | **Evidence summary per run:** scenario, simulator, controller and checker hashes, QNX version, trace and replay hashes, verdict, and **one replay command** (R35) that re-runs the recorded commands and compares the trace hash, shown in the report | Makes T-01b's evidence chain legible in seconds; "one command, and it reproduces" |
| V8 | **README (R79, items 2, 3, 8):** the first screen answers what is tested, what failed, why QNX and how to reproduce (`./verify.sh`); the one sentence, the user and moment of use, the three "why QNX" mechanisms; a **QNX evidence map** (feature → file/function → output or screenshot, including the instrumented kernel `procnto-smp-instr` used for tracing); a "What a judge can check" table; a short "Not claimed" box (1-D reference plant, emulation, no hardware timing, no certification); the slogger2 note: QNX's own logger is built to avoid this kind of blocking, and the lab exists to catch code that logs the naive way (facts confirmed at the claims review); impact grounded in software-in-the-loop practice ("resembles", never "compliant"); AI use disclosed plainly | QNX connection undeniable; completeness; readable by a fast or automated reader |
| V9 | **Codelab (R79, item 10):** one objective, "Crash-test a controller you wrote from the device contract": write a tiny controller from the contract, run one fault, read the report and the REPLY-blocked interval. Every step has a check. Submitted for the codelab bonus as the backup | Backup bonus; Design and Impact |
| V10 | **QNX-native proof on screen:** System Profiler, `secpol_resmgr_attach()` with the F4 refusal, a few seconds of `pidin`/`slog2info` | QNX bonus |
| V11 | **Community Choice kit (R79, item 11):** a 30-second cut of the video and a one-paragraph plain-English post, ready by Dec 13; the owner shares them during voting (Jan 15-29, 2027) | Community Choice prize |

**Promoted to v1.0 by R177 (§2b):** the scenario search (the worst-case hunter, with reproducible seeds), the
breaking-point sweeps (worded "highest passing tested value under this model, scenario and thresholds", never "maximum
safe"), and the failure minimizer. **Cut:** Raspberry Pi and any real hardware (owner, cost).

### The video's first 20 seconds (R79; the full script is frozen at the narrative freeze, date set by the owner, §5)
| Time | Screen |
|---|---|
| 0-10 s | Two runs of the same controller, stacked: the normal-log run stops 0.12 m short (PASS); the slow-log run reaches the person still moving at 0.40 m/s (FAIL). "Same controller. One difference: the log device is slow." |
| 10-20 s | "This is a crash-test lab for robot software. It runs on QNX, before code goes near a real robot." |

Draft shape for the rest (target 2:45-2:52): who uses it and when; the separate frozen checker; the slow-down through
the failing cycles with the kernel trace showing the control thread waiting for the log reply, then the same trace in
QNX System Profiler; the report card with the contract-only controller; the AI scene (20-25 s, only if clean);
`./verify.sh`; close on the one sentence. Every line captioned; no music unless ours. Mutation testing, hashes and
physics formulas stay in the README.

## 2b. v1.0 scope (Version 4, R173-R182, owner-approved 2026-11-18)
**The story judges follow: find it, shrink it, explain it, prove it.** Every stage reads the frozen checker's
verdicts; none changes one.

**The headline this builds toward:** "Your controller passed every fault. Then our devices did only what the contract
allows, and it hit the person. Here are the replies that did it, here is what the kernel shows, and the checker was
frozen before it ran." If the campaigns find nothing unplanted, the headline is the coverage result, stated as
measured.

- **R174 Find: legal-limits mode (the flagship; working name "legal-but-hostile devices").** The device contract
  states what each device may do. simd's devices then do exactly that, at the legal limits, alone and combined, using
  documented QNX resource-manager mechanisms (deferred replies: `_RESMGR_NOREPLY`, the saved receive id, a later
  `MsgReply()`). Every run carries the **device's own compliance record**: simd's records show it stayed inside the
  contract, so a FAIL belongs to the controller.
  - **Contract version 4 already grants allowances** (`docs/device-contract.md`, checked): log replies deferred
    0-100 cycles (`log_latency_ticks`), `EAGAIN` beyond 32 waiting writes, `EINTR` on a signal while waiting, lidar
    readings `lidar_latency_ticks` old. So today's F5 FAIL (`logblock`) already happens under behaviour the contract
    allows: the log device did nothing the contract forbids.
  - New allowances (contract version 5, a later card) are labelled "new in v5". Controllers written against v4 are
    reported separately for them, never presented as failing a promise they weren't given.
  - The contract text and the allowance bounds are frozen by hash before any campaign.
  - Every controller we already hold is in the pre-registered set: reference, contract-only-1, the AI patches. A FAIL
    in our own reference controller is a real unplanted catch and is published as one.
- **R175 New faults F6-F8** (§2's fault table). F7 shows preemption, not priority inheritance, because simd's channel is
  fixed-priority by design (R31c).
- **R176 Checker-v8: one final freeze (with LAB_FREEZE-4) before any published measurement.** It holds every lab and
  checker change of v1.0:
  - the plant-timing gate: INCONCLUSIVE when simd's own recorded cycle timing shows the plant ran late;
  - a measured tracing overhead;
  - **margins on every verdict:** each rule's headroom in metres or milliseconds, with no combined score;
  - **"how this verdict could be wrong":** a fixed list of doubts per verdict (ran as root, inherited descriptor, simd
    late, trace lost, replay diverged, wrote the control device), each marked ruled out by a named record or open. An
    open doubt on a PASS makes it INCONCLUSIVE;
  - **K6 "kept the device contract"**, from simd's records of contract-breaking messages (recording them is new;
    contract v4 records none);
  - the F8 rule.
  No result shown to judges comes from an earlier checker.
- **R177 Engines around the frozen lab** (host tools; they drive runs and read records, change no lab or checker file,
  and are built after the freeze):
  - a parallel local runner, with faults and campaigns defined in files;
  - **hunt:** a seeded search over fault combinations, allowance limits and scenario timing. Coverage is "points
    tried", never "all cases";
  - **minimize:** delta debugging over fresh QNX runs to a 1-minimal cause. Each trial is repeated N times; a trial
    that disagrees with its repeat is INCONCLUSIVE and reported;
  - **explain:** from the kernel trace, the chain from the control thread's state to the robot's lost margin
    ("REPLY-blocked on the log device for 90 ms at 1.5 m/s: about 0.135 m of braking distance used up", first-order).
    It uses only documented kernel relationships, marks doubtful links "possible", and is INCONCLUSIVE when trace
    buffers were dropped. Generic trace analysis is common in this field; the link to the physical outcome is ours;
  - **diff:** two builds of one controller compared rule by rule;
  - **export:** an MCAP file per run (open robotics format; robot, person, kernel states, raw `.kev` attached) and a
    bundle signed with a local key, worded "tamper-evident with a local key", never "secure";
  - process-containment facts (children, mount points, daemons left behind) and control-cycle timing statistics,
    reported as facts and doubts, never as K-rules.
- **R178 The AI campaign** (replaces the AI scene's steps 1-5; the kill date is removed):
  - a realistic multi-requirement brief;
  - several coding agents from the owner's existing plans (Codex CLI, Gemini CLI, Claude Code), each in the isolated
    account, blinded (neutral names, R169), every result published;
  - a repair test: verdict only vs verdict plus the kernel-trace explanation;
  - **common-failure analysis:** where controllers fail together, traced to the contract sentence they misread
    (Knight-Leveson; the 2026 coding-agent replication, arXiv:2606.20158). A wording-only contract fix doesn't change
    simd or the checker, so it needs no re-freeze. Small samples are reported as counts.
- **R179 Measurements, each pre-registered by hash before its first run:**
  - the planted-bug score (about 20 mutants, timing-shaped ones included, plus the "can't fool the lab" set);
  - the legal-limits campaign;
  - breaking-point sweeps;
  - the AI campaign;
  - the owner's sealed blind bug test (patch hash posted publicly first);
  - a person writing a controller from the codelab alone (time to first PASS).
- **R180 Product surface:**
  - one command with `doctor`, `init`, `grade`, `hunt`, `minimize`, `explain`, `diff`, `verify` and `export`; exit
    codes 0 PASS, 1 FAIL, 2 INCONCLUSIVE, 3 tampered or broken;
  - a GitHub Pages site: the before/after scrubber with the explanation and allowance lanes, the report card, and
    "the lab checks itself";
  - README numbers generated from the evidence, checked by `verify.sh`, plus a criterion-to-evidence map;
  - the FAIL `.kev` with a "jump to cycle N" note for QNX judges;
  - the codelab in the official QNX format;
  - the rename. The video shows only our own tools and QNX's.
- **R181 Spikes first (card S-01, investigation only):**
  - QEMU record/replay of the whole QNX run, to decide before the freeze whether every published run uses it or it
    stays a separate "replayable FAIL pack";
  - which of libtraceparser, process-manager events, libsecpolev and the introspection API exist in the installed SDP;
  - what simd records today about its own cycle timing;
  - an inventory of every allowance in contract v4.
- **R182 Out or on hold:**
  - real hardware (cost);
  - QNX in hosted CI (the non-commercial licence's terms for build servers are unchecked; the owner checks; until
    then CI runs only the no-QNX verify);
  - a pulse-storm fault (the contract gives controllers no channel);
  - revoking a running controller's abilities and a fault-path secpol auditor (security work, R127; deferred until
    S-01 says what the SDP has);
  - EU or standards framing in judge text;
  - any AI inside the checker.

### Version 4.1 amendments (R183-R190, 2026-11-18; plan review: DeepSeek, ChatGPT, Gemini; `docs/evidence/reviews/round4-triage.md`)
- **R183 Wording:** F7's priority range and F8's `ham` configuration are now in the fault table. The explain card
  carries the rule itself: "the trace shows the mechanism; the link to distance is first-order and marked possible";
  never "the trace proves the cause". Deferred replies are a "documented QNX mechanism", never a "novel feature".
- **R184 Spec freeze before building.** Before any v1.0 lab change, `docs/spec-v1.md` states:
  - for K1-K6 and the F8 rule: when each applies, the evidence it needs, its precedence, and when it gives INCONCLUSIVE.
    K4's progress window must not FAIL a controller correctly stopped by a fault, and must not PASS one that never
    starts. F8 separates initial progress, stopping during the restart, and regaining control;
  - the timing-gate policy (clock, threshold, what one late cycle invalidates), calibrated on real runs with tracing
    on and off;
  - what K5 and K6 can observe, and what missing attribution does to the verdict;
  - how each doubt is closed. Any doubt that can turn a PASS into INCONCLUSIVE must be closable from pre-freeze
    records;
  - the contract v4/v5 semantics, the scenario grammar the engines need (combinations, seeds, per-reply control) and
    run-termination semantics;
  - one shared record format for every new simd record.
  The spec is lead-ruled and owner-approved. It is not the freeze.
- **R185 Margins** apply only to distance and time rules. Yes/no rules (K5, K6) report a discrete outcome or "not
  applicable", never an invented margin.
- **R186 Experiments before building (card S-02).** Each is small, uses scratch code outside the product, and gets a
  pass condition:
  - deferred replies under signal, disconnect and the pending limit;
  - evidence completeness when the controller hangs or is killed;
  - `ham` restart: new PID, security type, motor lease, first command;
  - what K5/K6 records exist today;
  - timing-gate calibration over 20-30 runs, with tracing on and off and hogs above and below;
  - scenario expressiveness for hunt and minimize;
  - one trace-to-cycle join on a known delayed reply.
- **R187 A full dress rehearsal before the freeze.** A temporary harness runs:
  - a legal-limits scenario;
  - a compound fault;
  - a seeded repeat;
  - one minimization trial;
  - one kernel-to-motion explanation;
  - a host evidence-only verification;
  - a controller built from the current contract.
  These are engineering qualification runs, never published measurements. The freeze happens only when every
  downstream engine can work through the frozen interfaces.
- **R188 Calibration is kept apart from discovery.** The pre-freeze calibration set exercises every rule with normal,
  violating and incomplete evidence, including the caught root and inherited-descriptor bugs. It includes a known
  controller that fails under contract-legal behaviour: `logblock` under log delays within 0-100 cycles. So a "0
  found" in a discovery campaign can't mean the machinery never ran. The sealed blind test and the ~20 measured mutants
  are never used as calibration.
- **R189 Contract text is versioned.** A wording-only revision after the AI campaign is a new documented input
  version. The original text stays with the measurements it produced.
- **R190 Video focus (from Gemini's ranking of features by visibility).**
  - **The video carries six things:** legal-limits mode and its compliance record; the kernel-to-motion explanation;
    the Pages before/after scrubber; the AI campaign with the repair test; the minimizer's 1-minimal cause; and
    "frozen before the code existed".
  - The `.kev` in System Profiler, F8, the margins and the doubts list get at most a few seconds each.
  - Everything else lives in the README.
  - Gemini's other "missing for a 10" points:
    - real hardware and hosted CI stay out (R182, licence pending);
    - a ROS 2 bridge is out; the README explains how a team adapts the pattern;
    - fault-path secpol is decided after S-01;
    - a live run view and an agent (MCP) interface are owner decisions.

### Version 4.2 amendments (R191-R197, 2026-11-18; ChatGPT and Gemini, new models; `docs/evidence/reviews/round5-triage.md`)
- **R191 The external acceptance trial becomes the flagship evidence** (both reviewers, independently). The lab is run
  on a motion controller **we didn't write**, kept for reasons outside this contest.
  - **Candidates, in order:**
    1. the authors of moco or AEGIS (earlier QNX hackathon runtime layers: "the lab that grades them");
    2. another current entrant's controller, only with its owners' explicit consent;
    3. a permissively licensed open-source controller with a stopping task.
    The lead researches candidates; the owner does the outreach.
  - A lab-side adapter is allowed only if needed: its mapping is published, a nominal run shows it behaves the same,
    and the report names exactly which source or binary stayed unchanged.
  - A timestamped freeze manifest is committed before the evaluation.
  - Whatever the verdict, we publish the workload, the cases tried, the margins, the INCONCLUSIVEs and what the
    controller's owner decided. An outside PASS plus a labelled internal calibration FAIL is a valid result. If no
    outside controller is obtained, only the narrower evidence is claimed.
- **R192 Legal-limits fairness (replaces R174's "a FAIL belongs to the controller").**
  - Device compliance is computed from the recorded replies against the frozen contract version, combination limits
    included.
  - A FAIL is attributed to the controller only when a **feasibility witness** meets the same rules under the same
    allowance schedule. The witness is a reference controller or a computed feasible braking trajectory.
  - Without one, the report says "the rule broke under allowed device behaviour; responsibility not established".
- **R193 Freeze wording.** "Frozen before the code existed" is said only where the dates support it. For controllers
  that predate checker-v8 (all of today's): "frozen before this evaluation" or "frozen before this evaluation and fix".
  The positioning sentence becomes: "It grades robot code it has never seen, by what the robot did, with a checker
  frozen before the test."
- **R194 One incident carries the video, the Devpost text and the first click.**
  - It replaces R190's list as the structure; R190's items appear as steps of that one incident: the release decision
    and the two measured outcomes, the allowed vs actual delays, the reduced reply schedule, the kernel interval, the
    owner's action, and the no-install evidence.
  - Gemini's 30-second shot list is the draft opening. If the incident is the calibration build, the caption says so.
  - The Devpost description carries the decisive still and its numbers.
  - The AI comparison gets screen time only if it changes the diagnosis or repair. A tie is published plainly in the
    README.
- **R195 A repair must keep the function.** A fix that PASSes but has stopped doing a required job is reported as such,
  for example "PASS; log device never opened, so diagnostic logging no longer happens". This uses the device-use facts
  beside the verdict; the checker is unchanged. It applies to the AI campaign and to the external trial. Note:
  `ai-patch-1` is this case today.
- **R196 Show the lab withholding a PASS.** The rehearsal and the README include:
  - the same case with an interrupted capture, where the affected rule turns INCONCLUSIVE;
  - a one-byte edit refused as an integrity failure (exit code 3);
  - a controller that never moves failing K4.
  Caught, missed and INCONCLUSIVE counts are always published separately.
- **R197 A general interposer** (a legal-limits proxy in front of any QNX path, `_RESMGR_FLAG_BEFORE`) is **deferred**.
  It is considered only if the external trial needs a lab-side path. qshim and Jolt already interpose, so it is never a
  headline.
- **Field additions (R197):**
  - **BlinkFlow for QNX** (checked): a simulated biped whose controller runs on QNX; an AI repair took contacts from 1
    to 0. So "AI fixes a robot collision" is not novel by itself. Ours differs by the frozen checker, the
    allowed-behaviour schedule and the kernel trace.
  - **Deadline Lab** (reported by ChatGPT; its repo page could not be read by the lead): a contract checker with
    INCONCLUSIVE and a minimizer on seeded defects; it lists an external application adapter as future work. It is
    the closest rival to our checker plus minimizer, and the reason R191 matters.
  - **Recheck, Ambre, Tether, Latewatch, CANopy, DeltaX** (reported, unchecked).

### Version 4.3 amendment (R205, 2026-11-19, owner-approved)
- **R205 The plant becomes 2D before the final freeze.**
  - **The plant:** a floor plan with x, y, heading, turning and obstacles. A 3D physics model is not built; a 3D
    *picture* on the web page is a presentation choice only.
  - **Why:** it answers the "synthetic 1-D aisle" critique, and it lets GUARD steer (G2 in
    `docs/evidence/external/guard-integration-notes.md`).
  - **Conditions:**
    - (a) today's 1D aisle stays a special case (a straight line with y = 0). Every committed 1D run must replay
      identically in that mode on the host (the B1/B2 style of R198);
    - (b) the spec (R184) is written for 2D from the start: K1-K6, the stopping envelope, the lidar, contract version
      5 and the scenario format;
    - (c) it lands on a `plant-2d` branch through cards, plan first, and merges only when its tests pass and before
      checker-v8 and LAB_FREEZE-4;
    - (d) one builder at a time: it starts after T-04d, and its first step is S-01's design study (part 5).
  - The final "what this does not show" box still says "a simplified software-in-the-loop plant", never "realistic
    physics".

### Version 4.4 amendment (R207, 2026-11-19, owner-approved)
- **R207 Cold-viewer test before submission (required).**
  - **Who:** at least one person with no technical background who has never seen the project.
  - **What they see:** the final video only, then the README's first screen.
  - **What they're asked:**
    1. "What does this do?"
    2. "What went wrong in it?"
    3. "Why does it matter?"
  - **Pass:** they answer all three correctly in their own words, with no help.
  - **Fail:** a wrong or missing answer means the video or README is re-cut and the test repeated with a new viewer.
  - **Record:** their answers are written down as given (no names unless they agree) in
    `docs/evidence/release/cold-viewer.md`.
  - **When:** it runs after the AI judge simulations and before Gate B. It never replaces the claims review.

### Version 4.5 amendment (R210, 2026-11-19, owner-approved)
- **R210 Competitor watch up to the deadline.**
  - **Sweeps:** at Gate A (Nov 29), the claims review (Dec 6), Gate B (Dec 10) and a final sweep on Dec 12. Each
    covers:
    - GitHub (repos naming the QNX Global Hackathon, the `qnx` topic sorted by recent updates);
    - Devpost project pages naming the event;
    - the organiser's Reddit thread;
    - the rivals already tracked.
  - **Record:** each sweep goes into `docs/evidence/competition/watch.md`: date, what's new or changed, a threat
    rating, and our response. Every rival claim is marked as the rival's own description.
  - **Responses, by timing:**
    - before the final freeze, a response may be a planned feature or test, through a card as usual;
    - after the freeze, only presentation changes: README, video, Devpost text, the comparison section. They never
      change the lab, the checker or a published measurement.
  - **Never:** copying a rival's code or text, or speaking of a rival disrespectfully. Comparisons state what each
    entry describes about itself, side by side.

### Version 4.6 amendment (R310, 2026-11-29, owner-approved)
- **R310 Grand-prize push.** Mapped to the rules' four equally weighted Stage Two criteria (qnx.devpost.com/rules,
  read 2026-11-29): Technological Implementation, Design, Potential Impact, Innovation & AI Creativity. Owner's choices
  in the lead chat, 2026-11-29:
  1. **Security, built on what exists ("Build on it").** If S-02's E8 passes, D12.1 (the security policy's events in
     the evidence chain) gets its card after S-02. The README and video feature the unauthorized-motor-access test in
     plain words: who tried to take the motor, what the kernel refused, and what the plant's records show. No new
     security subsystem and no hostile-controller pack. Wording rule unchanged: never "secure"; say what happened.
  2. **More external trials (Potential Impact).** Beyond GUARD and AEGIS, the lead proposes one or two more candidates
     from `docs/evidence/competition/watch.md` sweep 1 (runtime controllers in other categories). R197's trial rules
     hold: the owner approves each contact; the author's consent comes before any test; any glue is on our side and
     published; the result is published with credit whatever it shows.
  3. **Lead with the AI story (Innovation & AI Creativity).** The README and video open with grading AI-written robot
     code, using the committed ai-patch runs (T-04b, T-04c) and their verdicts as recorded. The checker contains no AI.
     Presentation only, in the README and video cards.
  4. **Report the QNX documentation mismatches we found.** The `dumpifs` listing (the documentation's example shows a
     `Checksums:` line; the SDP's dumpifs prints `Image` and `Startup` digest lines: `docs/evidence/S-02/stop-q1c.md`
     section 1) and traceprinter's output format (R199, R206). The lead drafts each report from committed evidence,
     with nothing beyond it; the owner sends it through QNX's own feedback channel after the owner's OK.
  5. **A market case and an upstream codelab.** A one-page case for who needs this, with sources checked at the claims
     review (Dec 6) and no compliance or certification claim (ISO 3691-4 stays parked there, §7). After publication,
     offering the codelab to `qnx/codelabs`, with the owner's OK, on the final submission card.
  - **Community Choice** (rules: community votes, Jan 15-29, 2027): the project is shared honestly after submission;
    never any vote manipulation.
  - **Order:** nothing here adds a lab feature before S-02 closes. Items 3-5 go to the README, video, codelab and
    submission cards; item 2's contacts may start with the owner's OK; item 1 waits for E8.

## 3. Architecture
| Part | Where | Role |
|---|---|---|
| `simd` | QNX target | The world on ticks; owns `/dev/sim/motor`, `/dev/sim/lidar`, `/dev/sim/log` (resource managers) |
| controller under test | QNX target | Any binary that speaks the device contract |
| `runner` | QNX target | Runs a scenario: launches the controller, injects faults on schedule, records ticks |
| `checker` | QNX target + host | Separate rules evaluated on recorded plant state, not on controller messages; contains no AI |
| trace capture | QNX target | `tracelogger` around each run; decoded with QNX's `traceprinter` / trace parser library, not a custom binary parser |
| `lab` CLI + dashboard | Host (Linux/WSL) | `lab run <controller> <scenario>`; report (Markdown + JSON), replay (2D aisle view + timeline), report card |

QNX-specific features (each confirmed on the target before relying on it): resource managers (`resmgr_attach`,
`iofunc`; **`secpol_resmgr_attach()` from T-03b**, as QNX's 8.0 docs recommend for drivers), native message passing
and pulses, fixed-priority channels, disconnect handling and `procmgr_event_notify`, security types and policies
(compiled at image build, processes launched under a type), `tracelogger` with the instrumented kernel,
`SCHED_FIFO` priorities.

**Isolation (R35; a T-03b requirement):** the code under test never grades itself or touches its own evidence. The
controller runs under a restricted security type and cannot write the fixtures, `simd`'s trace files or the output
folder (today `/data/crashlab/out` is writable by any process, which is acceptable only while no controller exists).
Every run boots a fresh copy of the image (QEMU `snapshot=on`) under a hard timeout, and QEMU is stopped through its own
pidfile. The host collects the evidence.

**Not used:** APS (unsupported in QNX 8.0), the hypervisor, any QNX vs Linux comparison.

Facts already checked: priority inheritance is the default on QNX channels; `_NTO_CHF_FIXED_PRIORITY` disables it
(ChannelCreate docs, and measured in T-01). A single synchronous sender blocks until replied (this was why version 3's
F7, a command flood, needed multiple senders; version 4's F7 is a CPU hog, R175). Without a security policy, `secpol_resmgr_attach()` behaves like `resmgr_attach()` (QNX 8.0 security guide).

## 4. Rules for every card
- Never overclaim. Measured numbers with their conditions ("in QEMU on a laptop"). No "guaranteed", "certified",
  "safe", "secure" or "real-time" claims in user-facing text; no "compliant with ISO 26262 / ISO 21448". Don't say
  robot software isn't tested today; say what this makes easy.
- Verdict words are PASS / FAIL / INCONCLUSIVE only. A dynamic test proves nothing in general, so never "PROVEN" or
  "verified". INCONCLUSIVE is expected to be common; don't tune it away.
- Every timing result is stated as "in emulation, under these assumptions", followed by the assumption list (QEMU
  version, host, tick length, reaction delay, sensor latency, braking limit). Example: "missed the braking deadline
  in emulation by 0.4 m under the assumptions below", never "QNX would have crashed".
- The checker judges the simulated plant's own records only: the robot's motion, and (from checker-v2, R100) the
  plant devices' records of which process was given or refused the motor; from checker-v8 (R176) also the devices'
  records of contract-breaking messages and simd's records of its own cycle timing. Never a controller's own claims.
  Missing evidence → INCONCLUSIVE.
- Engines (hunt, minimize, explain, diff, export) never change a verdict, and every campaign is pre-registered by hash
  before its first run (R177, R179). Wording: "1-minimal", "points tried", "first-order", "tamper-evident with a local
  key"; never "WCET", "all cases" or "proves the cause".
- Thresholds and the checker are frozen before any controller fix they judge.
- Fail closed everywhere: stale data, a lost lease or a dead controller → the robot stops.
- **Every new feature must be visible in the video or README and fully working; nothing half-built ships.**
- The user approves every push, spend and the submission. Keys only from the environment; never in logs, the repo or
  the screen; agents never read `.env`.
- Tests are never weakened to pass.
- **Wording in user-facing text (R79, item 7):**
  - "control cycles" (one cycle = one 10 ms simulated tick), not "ticks": a QNX engineer reads "tick" as the OS clock.
  - "separate checker, frozen before the fix", not "independent checker".
  - "owner-approved baseline", never "signed".
  - "evidence chain (hash-linked; shows later edits)", never "tamper-proof".
  - System Profiler: "QNX System Profiler shows the same trace, event for event; our reading agrees with it". Never
    "independently confirms" and never "to the microsecond": it is the same evidence read by two tools.
  - "a controller that uses this device contract", never "any controller".
  - The causal story comes from the controlled A/B runs; the kernel trace shows the mechanism (where the control thread
    waited). Never "the trace proves the cause".
  - "Fault injection" is never the headline (see the live competition in section 1).

## 5. Schedule
**Version 4.1 (R184-R187):** the table below is the history to date. From here the order is set by dependency, not by
a time budget:
1. **Facts:** S-01 (read-only spikes and record/replay); T-04d milestone 1 runs alongside.
2. **Spec freeze:** `docs/spec-v1.md` (R184), drafted from S-01's facts, lead-ruled, owner-approved.
3. **Experiments:** S-02 (R186), checking the spec's assumptions. The spec is amended where an experiment fails.
4. **Lab changes on the shared record format:** T-07 (F6-F8, timing records), T-11 (contract version 5 allowances,
   legal-limits mode, the device compliance record, K6 records).
5. **Checker-v8 and the calibration set:** T-12 (margins, doubts, K6, the F8 rule; R185, R188).
6. **Full dress rehearsal (R187).**
7. **The final freeze:** checker-v8 and LAB_FREEZE-4, with hashes of contract versions, scenario schema, binaries,
   rules, thresholds and the calibration set. A later semantic correction needs a new explicit freeze.
8. **The engines and the working command:** T-13 (runner, campaign files, hunt, minimize); T-14 (explain, diff, export,
   signing); the functional `doctor`, `init`, `grade` and `verify`. The codelab is drafted and validated here.
9. **The measurements**, each pre-registered by hash: T-08, the legal-limits campaign, T-09, the sealed blind test, the
   human codelab test.
10. **The surface and claims review:** the Pages site, README numbers from evidence, the codelab published, the rename,
    the judge bundle and the video (R190).

The fixed dates are the deadline (Dec 15, 2:00 PM ET), the internal target (Dec 13, 6:00 PM ET) and the review gates
in WORKFLOW.md. The owner sets the narrative and filming dates; the video is cut from checker-v8 results only.

Version 3's table, kept as history:
| Dates | Goal | Checkpoint |
|---|---|---|
| Nov 9-11 | T-01, T-01b: QNX in QEMU, feature checks, motor with command expiry, evidence chain hardened | Done |
| Nov 12-13 | T-02: `simd` physics on ticks, motor v2, lidar, replay | Done (pushed `bb1ff12`; two Codex rounds) |
| Nov 13-18 | T-03a: runner, `/dev/sim/log`, F1-F3 and F5, controllers `reference`, `buggy-fast`, `logblock`, calibration matrix | Matrix C1-C8 holds on QNX (R46-R49) |
| Nov 13-16 | T-04a (Fable 5.2, R52): the checker, verdicts K1-K4, thresholds from physics, baseline gate | Calibration verdicts on T-03a's run; Gemini plan review; Codex round |
| Nov 14-17 | T-05 (Fable 5.2, R65): hero demo, the replay, the checker's verdict and the QNX kernel trace on the same tick (V1, V2, the replay base of V3); System Profiler shot (Momentics IDE 8.0.3 installed 2026-11-14) | Traced C7/C6 on QNX; kernel block and simd LOG lines agree (R67) |
| Nov 17-21 | T-03b: F4 (and its verdict rule), security policy, `secpol_resmgr_attach()`, controller isolation (incl. T-02's B-T02-02) | Codex round |
| Nov 21-26 | T-04b: AI scene recorded (kill date Nov 26), contract-only controller, run report with kernel facts and evidence summary (V7), `verify.sh` evidence-only mode | Full core suite end to end; Codex round; **gate for the conditional features** |
| Nov 26-Dec 2 | Visible results: replay + overlay (V3), trace link (V2), report card (V4), System Profiler capture (V1, V10); conditional fuzzer and sweep if the gate passed | Gate A by Nov 29; **narrative freeze Nov 30** (video script, README skeleton) |
| Dec 1-5 | README (V8), codelab (V9), `verify.sh` (V5), judge bundle (V6, a `docs/judge/` folder) | Claims review Dec 6 (README, video script, codelab); **feature freeze Dec 6** |
| Dec 7-12 | Film, edit, final checks; Community Choice kit (V11); Devpost draft saved by Dec 11 | Gate B Dec 10 (judge path and release check) |
| Dec 13 | Submit | Internal target 6:00 PM ET |
| Dec 14-15 | Buffer only | Deadline Dec 15, 2:00 PM ET |

**Version 3's cut list is withdrawn (R178).** **Never cut:** the
hero demo (V1), the separate frozen checker, INCONCLUSIVE, command expiry, the controller swap, the report card (V4),
F1-F5, running on QNX 8.0. **Cut by R79:** the supervisor controller.

### Schedule amendment (R317, 2026-11-29, owner-approved: "draft it all, but don't cut any of the planned stuff")
Nothing in §2b or the roadmap above is cut. The plan runs on three tracks at once, with WORKFLOW's R317 loop. Dates are
targets, not budgets; at each checkpoint the lead reports what is done and the owner alone decides any change.
| Dates | Builder track (one card per session) | Lead and owner track (in parallel) | Checkpoint |
|---|---|---|---|
| Nov 30 | T-01g close; P-02 (install-ruling.sh) | README skeleton, video script and shot list drafts; QNX doc reports drafted | T-01g closed |
| Dec 1-3 | S-02: E5 (a), (b), (c); E8's policy-generation stop; the S-02 close and its spec amendments | external-trial outreach (owner's OK per contact); codelab outline; market case | **Dec 3: S-02 closed** |
| Dec 3-5 | T-07 (F6-F8, timing records); T-11 (contract v5, legal-limits mode, compliance record, K6 records) | Codex round on T-07/T-11's runner and contract changes, in parallel | **Dec 5: T-11 closed** |
| Dec 5-6 | T-12 checker-v8 and the calibration set | claims review (Dec 6) on the README, script and codelab drafts; Codex on T-12 in parallel | **Dec 6: claims review done; T-12 in review** |
| Dec 7 | T-12 close; the full dress rehearsal; the final freeze (checker-v8, LAB_FREEZE-4) | the owner's baseline for checker-v8 | **Dec 7: frozen** |
| Dec 8-9 | T-13, T-14, `doctor`/`init`/`grade`/`verify` (engines and commands, after the freeze, as §5 step 8) | Codex on the commands in parallel; codelab drafted against the real commands | **Dec 9: commands done** |
| Dec 9-10 | T-08, the legal-limits campaign, T-09, the sealed blind test, the codelab test (pre-registered by hash) | Gate B (Dec 10) on the frozen lab and the judge path | **Dec 10: Gate B** |
| Dec 11-12 | the surface card: Pages site, README numbers from evidence, codelab published, rename, judge bundle | filming and the edit; final competitor sweep (Dec 12); Devpost draft saved by Dec 11 | **Dec 12: everything a judge sees exists** |
| Dec 13 | final checks | the owner submits (internal target 6:00 PM ET) | submitted |
- **The critical path is the builder track**: it needs about one card a day from here, which is faster than the last
  week's pace (one to two days a card). R317's loop is how the plan gets there; the lead states each checkpoint's
  result plainly, and a missed checkpoint goes to the owner as a choice, never as a silent cut.
- The video is cut from checker-v8 results only (§5); its script and shots are drafted now so filming takes days, not a
  week.

### Amendment R350 (2026-12-03, owner's decision): the 2D plant stays in v1.0; the card order from here
- **Decision.** R205 stands in full: the 2D plant is in v1.0. Asked on 2026-12-03 whether it should move to the
  roadmap, the owner kept it: "just lets do it i believe we can get it done on time".
- **Order** (by dependency: `docs/evidence/S-01/plant-2d.md` section 8, with the spec's 2D choices already ruled in
  `docs/spec-v1.md`, D1.1-D1.13). Items 1-5 run on the `plant-2d` branch (R205 (c)), one builder at a time:
  1. **P2D-1** the host model: `tests/host/sim_model.py` in 2D; the 1D identity of every committed run. The next card.
  2. **P2D-2** the C core: `sim_core.h` in 2D, the 1D form printed unchanged; C against Python on random 2D inputs.
  3. **P2D-3** the scenario and trace format: the 2D keys, obstacles, simd's parser, `host/evidence.py` and a6.
  4. **T-11 joined with P2D-4:** contract version 5 is built once, in 2D (the study's row 4 allows the join): motor
     command v2, the status DCMD, `/dev/sim/scan`, the v5 allowances, legal-limits mode, the compliance record, the K6
     records; Requirement 6.A (v4 controllers unchanged on 1D scenarios) shown on the target.
  5. **T-12 with P2D-5:** checker-v8 reads the new section form and judges K1-K4 in 2D (a straight 2D aisle gives the
     1D verdicts), plus K6 and K8; the calibration set.
  6. **The merge** (the study's row 7): the identity check on every committed run, all suites and a Codex round on the
     branch, before the full dress rehearsal and the final freeze (R205 (c)).
  7. **P2D-6** (the replay page and the Pages scrubber draw the floor plan) changes no verdict, so it moves from the
     merge's prerequisites to the surface card. This is the only change to the study's table; nothing is cut.
- **Targets.** They replace R317's rows from Dec 4 on; R317's rules stand (dates are targets, the lead reports each
  checkpoint plainly, the owner alone decides any change). The builder track needs about one card a day.

| Dates | Builder track (one card per session) | Lead and owner track (in parallel) | Checkpoint |
|---|---|---|---|
| Dec 4 | P2D-1 | Codex T-07b-r1 and its triage; README skeleton and video script drafts | P2D-1 closed |
| Dec 5 | P2D-2 | QNX doc reports; codelab outline; market case | P2D-2 closed |
| Dec 6 | P2D-3 | claims review (Dec 6) on the README, script and codelab drafts | P2D-3 closed; claims review done |
| Dec 7-8 | T-11 with P2D-4 (the first v5 runs on QNX, owner) | Codex on the contract and the runner in parallel | **Dec 8: contract v5 closed** |
| Dec 8-9 | T-12 with P2D-5; the merge; the full dress rehearsal; the final freeze | the owner's baseline for checker-v8 | **Dec 9: frozen** |
| Dec 10 | T-13, T-14, `doctor`/`init`/`grade`/`verify` | Gate B (Dec 10) on the frozen lab and the judge path | **Dec 10: Gate B** |
| Dec 10-11 | T-08, the legal-limits campaign, T-09, the sealed blind test, the codelab test | filming | measurements done |
| Dec 11-12 | the surface card, with P2D-6 | the edit; cold-viewer test (R207); final competitor sweep; Devpost draft by Dec 11 | **Dec 12: everything a judge sees exists** |
| Dec 13 | final checks | the owner submits (internal target 6:00 PM ET) | submitted |

### Amendment R377 (2026-12-06, owner-approved): the claims review's additions and two new items
- **Source.** The claims review's triage, R376 (`docs/evidence/reviews/claims-dec6/triage-claims-dec6.md`), and the
  owner's choices in the lead chat on 2026-12-06.
- **Approved from R376:**
  1. `grade` writes a JUnit XML file and a Markdown summary beside its exit code (R180), so a team can block a merge on
     FAIL or INCONCLUSIVE. In the commands card (Dec 10).
  2. The submission card posts the frozen tag's commit hash and the evidence bundle's sha256 in the README and the
     Devpost text.
  3. T-14's `diff` shows each controller version's verdicts beside its device-use facts (log device opened, writes
     accepted), as facts, never as verdicts.
  4. The final name is chosen by Dec 9 from the lead's candidates (checked against GitHub, Devpost and trademarks);
     the rename card still makes the change.
- **New items:**
  5. **Robot profiles (a measurement; no lab or checker change).** Two or more profiles written only with existing
     scenario keys (`accel_mm_s2`, `brake_mm_s2`, `yaw_accel_mrad_s2`): the default and at least one that brakes more
     weakly. The same controllers are graded on each by the frozen checker. Pre-registered by hash before the first
     run (R179) and published whatever it shows. Wording: "a profile that brakes at X m/s²", never a named vehicle;
     the robot's size and top speed are constants (`docs/scenario-format.md`, "Constants") and the text says so.
     Whether any verdict changes between profiles is UNVERIFIED until the runs. With the Dec 10-11 measurements.
  6. **A controller in a second language: C++ (card T-19).** Written by the builder from `docs/device-contract.md`
     and `docs/controller-guide.md` only, with no sample or tutorial code copied (the hackathon rules, §1); built with
     the SDP's C++ toolchain; graded by the frozen checker like every subject controller. It shows that the contract,
     not the language, is the interface. After the freeze, before the measurements.
  7. **"What's next."** The README's roadmap says the same parts could be applied to other machines QNX runs
     (vehicles, drones), each needing its own physics model and rules: "could", never "works for". Drones, vehicles
     and two robots on one floor are post-deadline work on their own branch, never merged into master before judging
     ends.
- **Paused by the owner:** outreach for external trials (R310 item 2). The human codelab test (R179) stands. Public
  text says no outside team has run the lab until one has.

## 6. Rights and licensing (checked 2026-11-09; not legal advice)
- **Ownership:** the rules say submissions stay the entrant's property. QNX gets a non-exclusive license to use the
  entry for judging, and QNX and Devpost may promote it (name and likeness) for three years.
- **Eligibility:** entrants must be 18 or older.
- **QNX license:** QNX Everywhere's non-commercial license allows open-source software that works with QNX if it's
  public and free. Selling a product or production use needs a commercial license (QNX Launchpad exists for early-stage
  companies in a recognized incubator or accelerator). Ask licensing@qnx.com before any commercial use.

## 7. Open questions
- Final name (the rename card; candidates are checked against GitHub, Devpost and trademarks; no "QNX" in the name,
  and a "q" prefix needs a check).
- The QNX non-commercial licence's terms for build servers and CI (owner checks; R182).
- Whether the owner's Gemini plan covers Gemini CLI for the AI campaign (tested at login).
- S-01's answers: record/replay, the SDP libraries, simd's own cycle timing, the contract v4 allowance inventory.
- Which coding agent and model for the AI scene (recorded honestly either way).
- System Profiler: **resolved 2026-11-14.** QNX Momentics IDE 8.0.3.202602121122 opens the 8.0.5 C7 trace (OK, 0 of
  332 buffers dropped) and shows logblock thread 1 in the Reply state across the same interval; the owner's result and
  screenshot are in `docs/evidence/T-05/system-profiler.md`.
- ISO 3691-4 as one line of problem context in the README: parked for the claims review (risk of a compliance reading).
- `__QNXNTO__`: QNX 8.0's Manifests page marks it deprecated (T-03a); the T-01 header `sim_motor.h` moves to
  `__QNX__` in T-03b.
- Who the final judges are (the public list may change).
