# Review round 3: the big features, triage and the v1.0 shape (lead, 2026-11-18)

Inputs: DeepSeek (only on QNX), ChatGPT deep research (real products), Claude incognito (inventor, "legal-but-hostile
devices"), Gemini (v1.0 product strategy, PDF). Every claim used below was checked by the lead on 2026-11-18;
unchecked ones are marked. Planning is not limited by team size or time (owner's instruction). Real hardware is out
(owner, cost).

## 1. Checks that change the rulings
- **Generic kernel-trace analysis is crowded.** qnx-trace-studio (a hackathon entry, checked) already does Perfetto
  conversion, critical path, priority-inversion detection, trace diff and CI checks. It covers no physical outcome.
  deadline-ci (Developer Tooling, checked) turns traces into pass/fail timing budgets with a GitHub Action, and also
  has baseline and compare. Blueprint checks traces against contracts. **Our explanation feature must therefore be
  about the chain from a kernel state to the robot's physical consequence, not about trace analysis as such.**
- **Plain QEMU icount works for QNX 8.0 x86_64**, per deadline-ci: "two boots of the same image agree to within half a
  microsecond at p99" (their claim; whole-machine record/replay itself is not shown anywhere).
- **The QNX non-commercial licence may not cover build servers.** deadline-ci says so and keeps QNX binaries out of
  its CI. The lead has not read the licence text. **No feature runs QNX in hosted CI until the owner has checked the
  licence**; CI runs only the no-QNX verify.
- **Deferred replies are a documented QNX 8.0 resource-manager mechanism** (checked): leave the client blocked, save
  `ctp->rcvid`, `return (_RESMGR_NOREPLY)`, reply later with `MsgReply()`.
- **The coding-agent N-version paper exists** (arXiv:2606.20158, Ron, Baudry, Monperrus, 18 June 2026; checked). Across
  48 agent-written implementations it found "429 coincident-failure cases where the random independence model predicts
  only 115.36". The correlated failures "can be repeatedly traced back to a small set of specification weaknesses".

## 2. The v1.0 shape: Find it, shrink it, explain it, prove it
One story judges can follow, and that a robotics team would adopt. Every stage reads the frozen checker's verdicts and
never changes them.

| Stage | Feature (source) | Ruling |
|---|---|---|
| **Find** | **Legal-but-hostile devices** (Claude's bet). The device contract states its allowances: how slow a log write may be, how old a lidar frame may be, short reads, EAGAIN/EINTR where allowed. simd's devices then use those allowances to their legal limits, alone and in combination, with deferred replies (`_RESMGR_NOREPLY` + `MsgReply`). Each run carries the **device's own compliance record**: simd's records show it stayed inside the contract, so any FAIL belongs to the controller. | **Accept, the flagship.** The latitude bounds and the contract text are frozen by hash before any campaign. Today's controllers (reference, contract-only-1, the AI patches) are in the pre-registered set. A FAIL in our own reference controller would be a real unplanted catch. "0 found" is published as a coverage result. |
| Find | **Worst-case hunter**: a seeded search over fault combinations, latitude limits and scenario timing (Gemini compound faults, ChatGPT scenario coverage, the lead's hunter) | **Accept.** Seeds and search space pre-registered. Coverage is reported as "points tried", never "all cases". |
| Find | Parallel runs on one PC; faults and campaigns defined in files (ChatGPT) | **Accept** as infrastructure, local only (see the licence note) |
| **Shrink** | **Minimal cause by delta debugging** (Claude, Gemini): fresh QNX runs keep removing differences until the smallest set that still fails remains, e.g. "these 3 delayed log replies are enough; remove any one and it passes" | **Accept.** Worded "1-minimal, in emulation, each trial repeated N times". A trial that disagrees with its repeat is INCONCLUSIVE and reported. |
| **Explain** | **Kernel-to-motion explanation** (DeepSeek, Gemini): from the trace, the chain from the control thread's kernel state to the robot's lost margin, e.g. "REPLY-blocked on the log device for 90 ms at 1.5 m/s: about 0.135 m of braking distance used up" | **Accept, reframed per §1.** Links only along documented kernel relationships; doubtful links are marked "possible". A dropped trace buffer makes the explanation INCONCLUSIVE. Distance is labelled first-order. It never changes a verdict. |
| Explain | **Version diff**: two builds of one controller compared rule by rule, e.g. "this change stops 8 cm later when the log is slow" (Gemini, the lead) | **Accept** |
| **Prove** | **Margins on every verdict** (Gemini "STL robustness"): each rule reports its headroom in metres or milliseconds, not only PASS/FAIL. No combined score. Margins also guide the breaking-point search. | **Accept**, in checker-v8 |
| Prove | **"How this verdict could be wrong"** (Claude, defeater ledger): every verdict lists fixed doubts (ran as root, inherited descriptor, simd ticked late, trace lost, replay diverged, wrote the control device), each marked ruled out by a named record, or open. An open doubt on a PASS makes it INCONCLUSIVE. | **Accept**, in checker-v8. It turns our self-caught bugs into a standing feature. |
| Prove | **Contract both ways** (DeepSeek): simd records every controller message that breaks the contract (wrong size, wrong verb, write to a read-only device) | **Accept as rule K6 "kept the device contract"** in checker-v8. This is a plant-device record, as CONTEXT §4 allows. |
| Prove | **Rewind the whole QNX machine** (Claude): QEMU record/replay; reverse-step to the failing cycle | **Spike first, decide before the freeze.** It changes how runs execute: either every published run uses it, or it stays a separate "replayable FAIL pack". |
| Prove | **Open-format export** (Gemini): each run as an MCAP file (robot, person, kernel states, raw `.kev` attached), plus a signed record bundle | **Accept.** The video shows only our own page (no third-party products, per the trademark rule). Signing is worded "tamper-evident with a local key", never "secure". |
| AI | **Common-failure analysis** (Claude, Knight-Leveson): after the AI campaign, count where controllers fail *together*, trace each cluster to the contract sentence they all misread, reword it, re-run | **Accept into T-09.** A wording-only contract fix doesn't change simd or the checker, so no re-freeze. Small numbers are reported as counts, not statistics. |
| Facts | **Process containment** (DeepSeek): children spawned, mount points added, daemons left behind, recorded with QNX process-manager events | **Accept as facts and doubts, not a K-rule.** It is not plant motion. The API is to be checked in our SDP first. |
| Facts | Control-cycle timing statistics (ChatGPT) | **Accept as "in emulation" facts.** Never "WCET" or "real-time". |
| Product | **One command with `doctor`, `init`, `grade`, `hunt`, `minimize`, `explain`, `diff`, `verify`, `export`**; exit codes 0 PASS, 1 FAIL, 2 INCONCLUSIVE, 3 tampered or broken (Gemini) | **Accept.** Replaces T-10. |
| Product | Who it's for (Gemini's personas) | README section only; no pricing in the submission |

## 3. Deferred and rejected
| Suggestion | Ruling | Why |
|---|---|---|
| Pulse-storm fault (DeepSeek) | **Reject for now** | The device contract has no pulse interface; a controller using read/write has no channel to flood |
| Revoking a running controller's abilities (DeepSeek) | **Defer** | Security work (R127); unverified that one process can revoke another's abilities |
| Fault-path secpol coverage auditor (Gemini) | **Defer, spike** | Strong against Blueprint, but it's security work, and whether libsecpolev ships in our SDP is unverified |
| Requirements and compliance reports (ChatGPT) | **Fold in** | Covered by per-rule margins and the criterion map. The word "compliance" is not used in judge text. |
| QNX in hosted CI (Gemini) | **Hold** | Licence question, §1 |
| EU Machinery Regulation framing (Gemini) | **Not in judge text** | Compliance-adjacent; not checked by the lead |
| Name ideas qanvil, qenvelope, qverdict (Gemini) | **To the rename card** | A "q" prefix may read as QNX-derived; trademark check needed |

## 4. Order (dependency, not time)
1. **Spikes, investigation only:**
   - QEMU record/replay on our image;
   - which of libtraceparser, procmgr events, libsecpolev and the introspection API exist in our installed SDP;
   - does simd record its own tick lateness today;
   - inventory what the current device contract promises.
2. **Lab and checker changes, then one freeze (checker-v8, LAB_FREEZE-4):**
   - T-04d milestone 1;
   - T-07 (F6, F7, HAM, the timing gate, overhead);
   - T-11 (contract version 5 with stated allowances; corrected 2026-11-18, the current contract is version 4, latitude knobs in simd, the device's compliance record, K6 recording);
   - T-12 (checker-v8: margins, the doubts list, K6, the HAM rule);
   - the icount mode, if the spike says go.
3. **Engines around the frozen lab.** These are host tools that drive runs and read records; they change no lab or checker file:
   - T-13: parallel runner, campaign files, hunt, minimize;
   - T-14: explain, diff, export, signing.
4. **Measurements**, all against checker-v8:
   - T-08 planted-bug score and sweeps;
   - the latitude campaign, pre-registered;
   - T-09 AI campaign, ablation and common-failure analysis;
   - the owner's human tests.
5. **Surface:**
   - the command;
   - the page: scrubber plus explanation and allowance lanes;
   - the README, the codelab, the rename, the video.

A CONTEXT.md amendment covering all of §2 comes before T-07.

## 5. The headline this builds toward
"Your controller passed every fault. Then our devices did only what the contract allows, and it hit the person. Here
are the three replies that did it, here is what the kernel shows, and the checker was frozen before it ran."
If the latitude campaign finds nothing unplanted, the headline becomes the coverage result, stated as measured.
