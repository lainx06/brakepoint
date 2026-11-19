# Review round 2: triage (lead, 2026-11-18)

Inputs: DeepSeek (QNX depth), ChatGPT deep research (competition), Claude incognito (first-place version), Gemini (judge
critique, PDF). Every claim used below was checked by the lead against its source on 2026-11-18; unchecked claims are
marked. Planning is not limited by team size or time (owner's instruction).

## 1. Verified facts that change the picture

**Rules (qnx.devpost.com/rules, checked):**
- the four criteria are equally weighted; ties go to Technological Implementation;
- judging runs Jan 15-29, 2027; winners are announced about Feb 4, 2027;
- judging "may utilize ... automated AI-driven analysis";
- prizes: Grand Prize $10,000; best per category $4,000; two bonus prizes $3,500 each;
- the codelab doesn't need to relate to the project;
- the repo must show the project "genuinely builds for or runs on QNX 8.0";
- there is no explicit ban on copied sample code. Our own rule against it stays.

**Judges (qnx.devpost.com, checked):** nine QNX staff, including Andy Gryc (Director, Developer Ecosystem) and Mike
Shane (Senior Systems Software Developer). The judges are QNX insiders. The page says "QEMU works, and so does a
Raspberry Pi 5."

**QNX docs (checked):** QNX OS 8.0 does not support adaptive partitioning. HAM is documented for 8.0, with no
deprecation notice.

**Competitors (checked against their own pages; each is the team's self-description):**

| Entry | What it has | Threat |
|---|---|---|
| **Faultline** (Devpost, zuhairhalawa) | QNX fault injection with PASS/FAIL against campaign limits. Deep native IPC: name_attach, MsgSend/Reply, pulses, TimerTimeout, `_NTO_CHF_UNBLOCK`. SCHED_FIFO CPU flood. A live browser dashboard. `expect_fail` steps that check the checker. **Found and fixed two real, unplanted bugs.** No secpol, and tracelogger only as future work. | **Highest for the category** |
| **Blueprint** (DmitriyTopka) | Message contracts checked against tracelogger kernel traces, and the same contract compiled into secpol. A parser matched against traceprinter on 1,071,509 events. GitHub Pages reports, a codelab, a 1:49 video. Built with Claude Code; optional AI "explain" and MCP. | **Highest for the QNX-specific bonus** |
| **Jolt** (mukeshkbj, Developer Tooling) | Chaos engineering: kill/freeze/starve/delay/error faults; resource-manager interposition (`_RESMGR_FLAG_BEFORE`); a 0-100 resilience score; a CI gate; a codelab; a Pi 5 target. **Ran against QNX's own shim-demo and found a real bug.** LLM explains only. No tracelogger or secpol mentioned. | High |
| **GENESIS RT** (toskaman, Developer Tooling) | Generates a QNX controller from a machine description; seeded fault campaigns; a hash-linked evidence passport; a fail-closed gate; a no-SDK path. | Medium-high (grades only its own generated code) |
| Timeslice | Host-side web profiler for QNX captures; zero-QNX path | Low-medium (UX bar) |
| QNX Test Farm | Parallel QEMU regression grid, HTML dashboard | Low |
| Split Loop, qsentry, Siege (siege-qnx), Shadow Lap, resfuzz, ipcbench | Neighbours, as described in the reports | Low-medium |

What no checked entry combines (all three reviewers agree):
1. grading the **physical outcome** (did the robot reach the person, and how fast);
2. grading **code the lab has never seen**, AI-written included, unchanged, through a device contract;
3. a **frozen checker** plus **secpol** isolation plus a **kernel-trace cause** per FAIL plus **no-QNX re-verification**.

## 2. Confirmed gaps (where a judge ranks someone else first)
1. **No unplanted catch.** Faultline and Jolt each show real bugs they didn't plant. We show one planted mutation.
2. **The QNX depth reads as POSIX.** SIGKILL, SIGSTOP and a slow write break any OS. Faultline goes deeper on QNX
   IPC; Blueprint goes deeper on trace + secpol.
3. **It looks like plumbing, not a product.** Faultline has a live dashboard, Timeslice a web UI, Jolt and GENESIS
   one-command flows.
4. **The AI story is unfinished.** No AI-made failure, and nothing measures what the kernel trace adds.
5. **Unanswered expert questions:**
   - (a) emulator timing: did the plant tick on time? A controller FAIL versus host jitter;
   - (b) tracing overhead on the 10 ms loop;
   - (c) the replay claim's scope;
   - (d) the baseline is a regression gate, not an oracle;
   - (e) the physical-model assumptions;
   - (f) "why does this need QNX?"

## 3. Rulings on every suggestion
| # | Suggestion (source) | Ruling | Note |
|---|---|---|---|
| 1 | Pre-registered planted-bug score, about 20 mutants including timing-shaped ones; report caught, missed and INCONCLUSIVE (Claude, Gemini, ours) | **Accept** | List and hash committed before any run; the checker never sees it |
| 2 | Breaking-point sweep, e.g. "holds until log writes exceed N ms" (Claude C1) | **Accept, corrected** | Claude said replay makes this cheap. **Wrong:** a different delay changes the controller's commands, so each point is a fresh QNX run. Still worth it. |
| 3 | Realistic multi-requirement AI brief, several agents and models, blinded; publish every result (Gemini #1) | **Accept** | Aims for an unplanted, AI-made defect. Needs a CONTEXT §2 amendment and the owner's spend on model access. |
| 4 | Trace-guided AI repair ablation: verdict only vs verdict plus kernel-trace packet (Gemini) | **Accept** | Answers "did the agent use the trace or just know the pattern?". QNX-tied AI result. Small samples are reported as such. |
| 5 | QNX-native faults (DeepSeek, Gemini) | **Accept, adapted** | F6 "sensor goes silent": the lidar device stops answering or answers late, and kernel timeouts decide the outcome. F7 "CPU hog": SCHED_FIFO load above and below the controller, with the kernel trace showing **message-driven priority inheritance** through simd. `_NTO_CHF_UNBLOCK` is not used as our headline (Faultline's finding). |
| 6 | HAM supervised restart (Gemini F8) | **Owner decision** | Needs a new rule for "regained control"; checker change |
| 7 | Plant-timing gate: INCONCLUSIVE when simd's own ticks run late (Gemini, ipcbench precedent) | **Accept** | Lead to check what simd records today; checker change |
| 8 | Measure tracing overhead (trace-on vs trace-off) (Gemini) | **Accept** | Published as "in emulation" |
| 9 | Replay wording: "the plant replays deterministically from recorded commands; the QNX run is recorded, not replayed" (DeepSeek) | **Accept** | Wording rule for README, page and captions |
| 10 | Call the baseline a regression gate approved before results, not an oracle (DeepSeek) | **Accept** | Wording; the timestamps already exist |
| 11 | "Can't fool the lab" controllers: creeping, false "STOPPED" claims, opening the control device, skipping logs (Gemini) | **Accept** | Folded into #1 as a labelled adversarial set |
| 12 | Numbers bound to evidence + a criterion-to-evidence map for the AI judging pass (Claude C2) | **Accept** | Extends the banned-word gate to numbers |
| 13 | Ship the FAIL `.kev` with a "jump to cycle 506" note for QNX judges (Claude C3) | **Accept** | Lands with T-04d's markers |
| 14 | Interactive before/after scrubber page (Gemini) | **Accept** | T-06 amendment |
| 15 | Bring-your-own-controller command (`init`, `grade`, `diff`, `verify`) (Gemini) | **Accept** | New card; Design score |
| 16 | Video: first 20 s split screen; one-byte tamper rejected on camera (Claude, Gemini) | **Accept** | Filming plan |
| 17 | Sealed blind bug test: a hash posted publicly before the run (Claude) | **Accept** | Owner-run; no code |
| 18 | A human writes a controller from the codelab alone; time to first PASS (Claude, Gemini) | **Accept** | Owner-run; codelab evidence |
| 19 | Official claat codelab format | **Already decided** | |
| 20 | Raspberry Pi 5 lane, same lab on real QNX hardware (Gemini #8) | **Owner decision** | Answers the emulator-timing doubt; hardware spend; QNX 8.0 Pi 5 image not checked by the lead |
| 21 | System-wide least privilege: per-process types, procmgr abilities (DeepSeek) | **Defer** | Security work, never Fable (R127). Reconsider after Phase A. |
| 22 | Process Introspection API checks (DeepSeek) | **Defer, unverified** | Lead to check it exists in our installed SDP before any card |
| 23 | Replace SIGKILL/SIGSTOP with pulses (DeepSeek) | **Reject** | They model crash and freeze; a pulse models neither. The QNX depth comes from #5. |
| 24 | "Incorruptible QNX oracle" tagline (Gemini) | **Reject** | Overclaim. Use: "grades robot code it has never seen, by what the robot did, with a checker frozen before the code existed." |
| 25 | Agent submission CLI or MCP (Gemini) | **Defer** | After #15 |
| 26 | Grade an outside project through an adapter | **Reject** | Breaks "unchanged"; #3 and #18 prove generality better |
| 27 | ChatGPT's past winners (AgniSense, Trident, Omni-Assist) and its Siege description | **Reject** | The winners are unsourced; Siege is a QNX entry (siege-qnx), not a GitLab tool |
| 28 | GUARD uses `/dev/sim/motor` (Claude) | **Unverified** | Not in its README |

## 4. Architecture rule this creates
Every lab and checker change (T-04d milestone 1, F6, F7, the plant-timing gate, and HAM if approved) lands first,
then **one final freeze (checker-v8, LAB_FREEZE-4)**. Every measurement after that runs against that single frozen
checker: the planted-bug score, the sweeps, the AI campaign and ablation, the adversarial set and the human tests. No
result shown to judges comes from an earlier checker.

## 5. Card plan (proposed; needs the owner's OK)
- **Phase A, lab changes:**
  - T-04d milestone 1 as written: newest-tag gate, trace markers, device use. T-04d's AI attempts move to T-09 (amendment R172).
  - T-07: F6 sensor goes silent, F7 CPU hog with priority inheritance, the plant-timing gate, trace overhead, the replay wording; HAM if approved.
  - Freeze: checker-v8 and LAB_FREEZE-4.
- **Phase B, measurements:**
  - T-08: planted-bug score with the adversarial set, plus breaking-point sweeps.
  - T-09: AI campaign (realistic brief, several models, blinded) and the repair ablation.
  - Owner-run: the sealed blind test and the human codelab controller.
  - Optional: the Pi 5 lane.
- **Phase C, presentation:**
  - T-06, amended: scrubber page, criterion map, numbers-from-evidence gate.
  - T-10: bring-your-own-controller command.
  - The README card, the codelab, the judge `.kev` pack, the rename, the video.
- A CONTEXT.md amendment (new faults, the AI campaign) comes before T-07.
