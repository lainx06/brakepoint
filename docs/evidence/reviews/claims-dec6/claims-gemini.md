<!-- Claims review, Dec 6 (R376). Reviewer: Gemini. Source: the owner pasted this answer into the lead chat on
2026-12-06; the lead saved it word for word from that paste. Layout (headings, bullets) is as the paste carried it.
Not copied directly from the reviewer's own chat. -->

## 1. Scores

* **Technological Implementation — 8/10:** The QNX 8.0 depth is genuine—using resource managers as hardware-faithful fault-injection devices, security policies, HAM restarts, `tracelogger` kernel traces, and an independent hash-verified offline checker clearly beats surface-level hackathon demos. However, as of Dec 6, the verified evidence covers only 1D runs with zero `INCONCLUSIVE` cases, while checker-v8 (2D, F8, and allowances) and the host CLI remain unbuilt right up against the freeze.
* **Design — 6/10:** The core loop (run controller, inject fault, grade deterministically, inspect trace) is conceptually coherent, but the entry still reads like an internal engineering rig rather than a finished developer product. It lacks a final name, splits entry points between `make lab`, `./verify.sh`, and unbuilt `crashlab` commands, leaks internal tracking IDs into public drafts, and relies on a 2D replay visual that is not finished yet.
* **Potential Impact — 6/10:** Testing OS-level failure modes on QNX before code hits physical mobile robots addresses a credible, timely gap aligned with QNX's 2026 robotics push. The problem is that none of that market case appears on the README first screen or in the video—where judges may stop reading—and the draft market page undercuts commercial adoption with muddled QNX license framing and an unsubstantiated reference to "external trials."
* **Innovation & AI Creativity — 7/10:** Using QNX resource managers and a zero-AI deterministic verifier to audit AI-written robot code—catching silent behavioral regressions that pass naive tests—is a sharp, contrarian angle. Right now, though, that thesis is buried as a single cryptic sentence in the README and bolted onto the video at 1:35 in direct contradiction to the script's own opening rule.



---

## 2. Top 10 issues

1. **The "Why it matters" case is absent from both the README first screen and the video** *(costs ~1.5–2 pts — Potential Impact, Design)*
* **Where:** `README first screen (draft)` (entire screen) and `Video script (draft)` (0:00–2:52).
* **What is wrong:** Judges may score solely from the video and README, yet the entire market rationale sits in a separate draft file. Neither the README first screen nor the video states who builds mobile robots on QNX, why standard kinematic/physics simulators miss OS faults, or why AI-edited control code makes this urgent.
* **Smallest fix:** Add one tight two-sentence **"Why it matters"** paragraph above the fold in the README (mobile robots entering shared spaces + OS faults simulators skip + AI-edited code) and insert one 8-second voiceover line at 0:12–0:22 in the video.


2. **The AI-coding story is disconnected from the opening crash and opaque to non-technical judges** *(costs ~1.5 pts — Innovation & AI Creativity)*
* **Where:** `Video script (draft)` (header vs. 0:00–0:12 and 1:35–2:05); `README first screen (draft)` ("What it found").
* **What is wrong:** The script header mandates opening with AI-written robot code, but 0:00 opens with generic "Same robot code" and waits until 1:35 to introduce AI. Saying both AI versions "passed" while one "never logged anything" never explains *why* that matters—that AI agents can silently drop a required behavior and still get a green check unless the harness audits device activity.
* **Smallest fix:** Unify the arc: open with a working controller that fails once logging hits a slow disk, then show AI fix 1 "passing" only by silently dropping logging altogether, and AI fix 2 moving logging to a background thread so it both stops in time and keeps logging.


3. **Unbuilt product-surface pieces sit on or after the Dec 9 freeze** *(costs ~1.5 pts — Design, Technological Implementation)*
* **Where:** `How it works` ("Where it stands (Dec 6)"); `README first screen (draft)` (title, `{…}`, `{hero image}`, `make lab`); `Codelab outline` (steps 2, 4, 5, 6, 8).
* **What is wrong:** The project still has no final name (`{Final name}` vs. `Crash-Test Lab` vs. `crashlab`), `crashlab doctor/init/grade/verify` is scheduled for Dec 10 (*after* feature freeze), checker-v8 finishes Dec 8–9, and the README still tells users `make lab` while the codelab teaches `crashlab`. That leaves almost zero buffer for filming, human testing, and cold-viewer testing before Dec 13.
* **Smallest fix:** Pick the final name today, lock one command surface (`crashlab` or `make`, not both) before Dec 9, and set a hard Dec 9 cutover on T-18 so filming never stalls waiting on UI polish.


4. **Overclaiming that existing controllers run "unchanged"** *(costs ~1 pt — Technological Implementation, Potential Impact)*
* **Where:** `How it works` (item 2); `README first screen (draft)` ("Why QNX"); `Video script (draft)` (0:22–0:45); `Market case (draft)` ("What the lab gives such a team").
* **What is wrong:** Claiming "any controller that talks to them runs unchanged" or "Run the team's own controller, unchanged" implies a production robotics team can drop an existing binary straight into the lab. In reality, only a controller written against (or wrapped for) this lab's custom v5 `/dev/sim/*` device contract works. QNX judges will flag this immediately.
* **Smallest fix:** Change every instance to "any controller written to the lab's QNX device contract (or a thin adapter) runs unchanged—no test hooks or simulator code inside the controller."


5. **Ambiguous jargon ("frozen checker", "motor's lease") and leaked internal IDs (`R352`, `CONTEXT §6`)** *(costs ~0.75–1 pt — Design)*
* **Where:** `README first screen (draft)` (opening paragraph, Fault table F2/F3, "What this does not show"); `Video script (draft)` (0:45–1:05); `Market case (draft)` ("What it is not").
* **What is wrong:** Calling the checker "frozen" right after describing a controller that "crashes or freezes" confuses non-technical judges. In F3, "the same; the motor's lease stops the robot" conflates a crash signal with a freeze and uses unexplained lease jargon. Internal requirement tags `(R352)` and `(CONTEXT §6)` appear directly in public draft copy.
* **Smallest fix:** Replace "frozen checker" with "locked, independent checker," rewrite F3 as "the controller is paused; the motor's dead-man timeout stops the robot," and strip all internal tags.


6. **The Fault table's "QNX mechanism" column pads QNX-specific features with generic simulator/POSIX actions** *(costs ~0.75 pt — Technological Implementation)*
* **Where:** `README first screen (draft)` (Fault table, rows F1, F2, F6, F7).
* **What is wrong:** Calling "the simulated lidar device," "a signal to its process group," "the lidar stops updating," and "a busy program at a higher priority" a **QNX mechanism** dilutes the genuinely QNX-native work (Resource Managers, Security Policy, HAM, Kernel Tracing) and invites skepticism from QNX engineers.
* **Smallest fix:** Rename the column to **"How the lab injects or handles it"** and explicitly bold the QNX-native mechanisms (Resource Managers, Security Policy, HAM, Kernel Trace) where they actually do the work.


7. **Muddled license wording and an unverified "external trials" claim weaken the Market Case** *(costs ~0.75 pt — Potential Impact)*
* **Where:** `Market case (draft)` ("What it is not", bullets 1–2).
* **What is wrong:** Saying "Not for commercial use under QNX's non-commercial licence" makes the MIT-licensed tool itself sound commercially unusable, when any team with a commercial QNX SDP license can use it freely. Separately, "the external trials are the first outside use" asserts external trials that are not evidenced anywhere in the packet.
* **Smallest fix:** State: "The lab is MIT-licensed; evaluating it works on QNX's non-commercial SDP 8.0 licence, while commercial teams would run it under their own commercial QNX licence." Delete "the external trials" unless at least one external run is completed and committed before submission.


8. **Published evidence currently has zero `INCONCLUSIVE` runs despite making that verdict a centerpiece claim** *(costs ~0.5–0.75 pt — Technological Implementation)*
* **Where:** `How it works` ("Where it stands (Dec 6)"); `Video script (draft)` (2:25–2:40).
* **What is wrong:** Today's verified runs report `PASS 117, FAIL 10, INCONCLUSIVE 0`. If a technical judge runs `./verify.sh --evidence-only` and sees zero `INCONCLUSIVE` verdicts, your strongest epistemic claim ("missing evidence is never PASS") is unexercised in the published record.
* **Smallest fix:** Commit at least one deliberate interrupted-capture run (`INCONCLUSIVE`) and one tampered-artifact verification check into the published bundle checked by `./verify.sh --evidence-only`.


9. **The Codelab proposes a 1D first run while the README and Video pitch a 2D floor plan** *(costs ~0.5 pt — Design)*
* **Where:** `Codelab outline (draft)` (Open items, bullet 3) vs. `README first screen (draft)` and `Video script (draft)` (0:00–0:12).
* **What is wrong:** Showing a 2D floor plan with shelves and steering in the hero image and opening 12 seconds of the video, then dropping hands-on developers into a 1D aisle in the codelab, breaks product coherence and feels like a leftover prototype.
* **Smallest fix:** Run the codelab's 40-line starter controller on the 2D floor plan (driving straight down an aisle with steering fixed at 0 using the v5 contract) so the tutorial produces the same 2D replay shown in the video.


10. **Unreadable System Profiler traces and imprecise voiceover phrasing in the video** *(costs ~0.5 pt — Design, Potential Impact)*
* **Where:** `Video script (draft)` (1:05–1:35, 2:05–2:25, 2:40–2:52).
* **What is wrong:** Raw QNX System Profiler timelines look like dense colored noise to non-technical judges at video resolution; speaking a range (`{57-87} cycles`) while showing one clip sounds vague; and "Every result here can be re-checked on any Linux computer" implies re-running QNX tests without QNX.
* **Smallest fix:** Add zoomed-in callout boxes/arrows directly over the System Profiler capture, state one exact run's margin at 2:05, and say "Every verdict and evidence record here can be re-verified on any Linux computer".





---

## 3. Claims check

### README first screen (draft)

* `"The lab drives it through the moments that cause accidents — a person steps into the robot's path, the program crashes or freezes, a sensor goes quiet, the disk slows down, the processor is swamped — and a separate, frozen checker reports what the robot actually did: PASS, FAIL, or INCONCLUSIVE when the evidence is incomplete."` — **Unclear + slight overclaim:** "frozen checker" collides with "crashes or freezes" in the same sentence, and "what the robot actually did" should say "what the simulated robot did."
* `"{Same controller, one slow disk: it stopped {0.12 m} short of the person in one run and reached them moving in the other. QNX's kernel trace shows why: the control loop waited {N} cycles for the log.}"` — **Needs evidence + rule gap + unclear:** `{0.12 m}` and `{N}` await checker-v8 runs; `{N} cycles` is a timing claim lacking "in emulation, under the run's listed assumptions" in this section; "reached them moving" reads awkwardly to a non-technical judge compared to "collided with the person while still moving."
* `"An AI coding agent's two versions of a logging change both passed; the lab also showed that one of them never logged anything."` — **Needs evidence + unclear:** Currently backed only by an older 1D run (T-04b F-2) not yet re-run on checker-v8, and fails to tell a non-technical reader *what* both versions passed or *why* missing logs matter.
* `"The robot's motor, lidar and log are QNX device programs (resource managers), so any controller that talks to them runs unchanged."` — **Overclaim:** Only controllers written to (or adapted to) this lab's custom v5 device contract run unchanged, not arbitrary QNX robot controllers.
* `"QNX's restart manager (HAM) brings a crashed controller back, and the records show how close it came."` — **Unclear + needs evidence:** "How close it came" to what (contact? missing the braking point?) is unspecified, and F8 is not yet graded by checker-v8.
* `"QNX's kernel trace explains every failure, cycle by cycle."` — **Overclaim:** Kernel traces explain OS scheduling, IPC blocking, signals, and restarts, not every possible failure (such as a pure navigation-logic error or a silent sensor dropout where no thread blocked).
* `"F2 | the controller crashes | a signal to its process group"` and `"F3 | the controller freezes | the same; the motor's lease stops the robot"` — **Unclear + inaccurate + column overclaim:** "Process group" and "motor's lease" are opaque to non-technical judges; "the same" wrongly implies a freeze uses the crash signal; and listing F1, F2, F6, and F7 under "QNX mechanism" overstates QNX specificity.
* `"The lab's own programs are assumed installed by root and read-only to the controller under test (R352)."` — **Unclear + internal leak:** Security-boundary jargon belongs below the fold, and `(R352)` is an internal reference.



### Video script (draft)

* `"Same robot code, run twice. One difference: the log disk is slow. Top: it stops {0.12 m} short. Bottom: it reaches the person still moving."` — **Needs evidence + missing framing:** Depends on unbuilt checker-v8 and T-18 2D replay, gives a physical distance without signaling "simulated / in emulation" on screen or in voice until 1:05, and breaks the script's own rule to open with AI-written code.
* `"Any controller that talks to them runs here unchanged."` — **Overclaim:** Same contract-coupling issue as the README; omits that the controller must target the lab's device interface.
* `"A separate checker, frozen before the test and with no AI in it, judges only what the robot actually did."` — **Unclear + slight overclaim:** "Frozen" follows "crashes or freezes" ten seconds earlier, and "the robot" should be framed as the simulated robot.
* `"Why did it fail? QNX's own kernel trace shows it: the control loop was stuck waiting for the slow disk for {N} control cycles, so the brake command came {X} too late. In emulation, under the run's listed assumptions."` — **Needs evidence + clarity check:** `{N}` and `{X}` are unverified placeholders; ensure `{X}` is spoken in plain units (milliseconds or seconds) so non-technical viewers feel the delay.
* `"We asked an AI coding agent to add logging to a working controller. Both of its versions passed. But the lab also reports what each version did: one never wrote a single log line; the other moved logging off the control loop and kept it."` — **Needs evidence + unclear:** Not yet re-run under checker-v8; "off the control loop" is developer jargon, and non-technical judges are never told *why* silently dropping logs is a failure mode of AI-assisted coding.
* `"QNX does real work here: its security policy refuses a rogue program that tries to drive the motor, and its restart manager brings a crashed controller back {57-87} cycles before the robot would have needed it. In emulation."` — **Needs evidence + unclear + rule gap:** F8 awaits checker-v8; `{57-87} cycles` is awkward in voiceover and "before the robot would have needed it" is vague; "In emulation." drops "under the run's listed assumptions."
* `"And it refuses to guess: a broken record or a changed byte is caught, never passed."` — **Overclaim + needs evidence:** Only changed bytes in tracked/hashed evidence files are caught (not literally any byte anywhere), and published runs currently show `INCONCLUSIVE 0`.
* `"Every result here can be re-checked on any Linux computer, no QNX needed."` — **Unclear / mild overclaim:** Listeners will think the QNX test runs execute without QNX, rather than verifying hashes and checker verdicts on committed evidence.



### Market case (draft)

* `"Teams that write the control software of mobile robots on QNX: warehouse and factory AMRs, and the integrators who change that software after delivery. The robots are moving into places shared with people, and more of their code is now written or changed with AI coding agents."` — **Unclear + needs evidence:** `AMRs` is not expanded on first use, and the claim about robotics code increasingly being written or changed with AI coding agents has no citation.
* `"Robot control code is mostly checked by field testing, on the real robot. A survey of 82 robotics developers found field testing is still the main way robotics quality is checked, and that simulation, used by 85% of them for testing, is held back by ten named challenges (Afzal et al., 2020-21: arxiv.org/abs/2004.07368)."` — **Overclaim from dated sample:** A 2020 survey of 82 developers cannot support a flat present-tense 2026 generalization ("mostly checked by field testing"), and "ten named challenges" adds no value unless you specify the OS/system-level gap.
* `"What such simulators rarely test is the operating system's side of a failure: a frozen or crashed process, a slow disk, a starved CPU, a second program taking the motor."` — **Needs evidence or scoping:** Stated as an unqualified universal fact; scope it explicitly to physics/sensor simulators or cite a source.
* `"Mobile robots keep growing: Interact Analysis expects global mobile-robot shipments to grow about 15.6% a year to at least 2032... MarketsandMarkets puts the AMR market at USD 2.75 billion in 2026 and USD 7.07 billion by 2032..."` — **Needs evidence verification:** Links are still marked unverified, and MarketsandMarkets is a weak secondary source compared to Interact Analysis.
* `"QNX is pushing into robotics and 'physical AI': a developer platform to 'build, test, and deploy' robotics applications (Embedded World 2026 press release, Feb 17, 2026); QNX OS for Safety 8.0 with NVIDIA IGX Thor aimed at AMRs and humanoids (Apr 20, 2026); robots 'beyond enclosed industrial settings into shared human environments' (Robotics Summit 2026 release, May 6, 2026)."` — **Needs verifiable URLs + rule caution:** Direct URLs are missing from the source list, and naming "QNX OS for Safety 8.0" is fine as a factual product reference only if you make sure it never reads as an implied safety claim for the lab.
* `"Run the team's own controller, unchanged, against the faults that cause accidents, on QNX itself (in emulation), before it goes near a real robot."` — **Overclaim + rule gap:** Same "unchanged" overclaim, and "(in emulation)" omits "under the run's listed assumptions."
* `"A verdict a reviewer can trust: a separate checker, frozen before the test, with no AI in it; missing evidence is INCONCLUSIVE, never PASS; every result re-checkable with one command."` — **Unclear + mild overclaim:** "Frozen" ambiguity again, and "every result re-checkable" blurs evidence re-verification with test re-execution.
* `"Not a product with customers yet; the external trials are the first outside use. Not for commercial use under QNX's non-commercial licence (a commercial licence from QNX would be needed, CONTEXT §6)."` — **Needs evidence + internal leak + misleading claim:** No external trials are evidenced in the packet, `(CONTEXT §6)` is an internal reference, and saying "Not for commercial use" mischaracterizes an MIT-licensed tool that commercial QNX licensees can legally run.



---

## 4. Up to 5 additions before Dec 9

With only 3 days until the Dec 9 freeze—and T-11b plus checker-v8 still on the critical path—**do not add new faults, new physics, or new QNX subsystems.** If T-11b or T-12 slips by even half a day, the right answer is **none: finish what is planned and lock the freeze.** If you stay on schedule, only these three small, high-leverage additions are worth building before Dec 9:

1. **Side-by-side "AI Patch Comparison" card in the offline HTML replay/report (0.5 day — raises Innovation & AI Creativity, Design):** Render Baseline vs. AI Patch 1 vs. AI Patch 2 on the same slow-log scenario in one screen showing verdict, stopping margin, and device-use counters (e.g., `log writes: 0` vs. `412`). This turns your AI thesis into an unmistakable visual centerpiece for both the README and the 1:35 video segment.
2. **One committed `INCONCLUSIVE` run + one-byte tamper-test fixture inside `verify.sh --evidence-only` (0.25 day — raises Technological Implementation, Design):** Add an intentional interrupted-capture artifact and a tamper verification check to the committed evidence suite so any judge running the one-liner personally observes `PASS`, `FAIL`, `INCONCLUSIVE`, and hash-tamper rejection.
3. **Standard CI gate output (`crashlab grade` exit codes `0=PASS / 1=FAIL / 2=INCONCLUSIVE` + Markdown/JUnit summary) (0.5 day — raises Design, Potential Impact):** For the *Developer Tooling & Host Tools* category, showing how a robotics team drops the lab into a PR/CI check—blocking merges on `FAIL` or `INCONCLUSIVE` before code reaches a real robot—immediately elevates the project from a standalone demo to a deployable workflow tool.



---

## 5. The 30-second test

This tool runs robot control software inside an emulated QNX 8.0 environment against eight operating-system and sensor faults—like crashes, freezes, slow disks, and rogue processes—and uses an independent, AI-free checker plus QNX kernel traces to report PASS, FAIL, or INCONCLUSIVE and show why a run failed. What stopped me from grasping *why it matters* in 30 seconds is that the first screen never explains why existing robotics simulators miss these failures, who builds these QNX robots, or why the throwaway example of an AI patch that "never logged anything" is a consequential problem worth solving.

---

## 6. The one change you would make first

Pick the final project name and rewrite the README first screen and the video's 0:00–0:22 opening around **one unified story**: why mobile-robot simulators miss OS-level faults, why AI-edited robot code makes silent regressions worse, and how this QNX lab catches both on a single slow-disk incident—while stripping the "any controller runs unchanged" overclaim in the same pass.
