<!-- Claims review, Dec 6 (R376). Reviewer: Claude (incognito chat). Source: the owner pasted this answer into the
lead chat on 2026-12-06; the lead saved it word for word from that paste. Layout (headings, tables) is as the paste
carried it; the web-source citation links shown in the reviewer's own chat did not come through the paste. Not copied
directly from the reviewer's own chat. -->

I'll review the packet as a demanding judge. First I'll check the market case's sources, since that's evidence I can test.

1. **Scores**

**Technological Implementation: 8/10.** The core design uses QNX in ways that matter: devices as resource managers, a security policy refusing the motor, HAM restarts, kernel traces as the explanation, and a checker that is independent and re-checkable. It is not a 9 yet because the 2D world, checker v8 and the allowances, which carry the headline numbers, are all still due in the three days before the freeze, and nothing shown so far rules out a controller that passes by never moving.

**Design: 5/10.** The pieces you have built are coherent, but the part a developer would actually use (`doctor`, `init`, `grade`) doesn't exist, is scheduled after the freeze, and five of the codelab's ten steps depend on it. The public story is also split: the video and README use the 2D floor plan, while the codelab's first run uses the 1D aisle.

**Potential Impact: 5/10.** The market case shows that mobile robots are growing and that QNX is moving into robotics. It never shows that the specific gap you fill exists: its key claim, that simulators rarely test OS-side failures, has no source. "Runs unchanged" also hides the real adoption cost: a team's existing controller must be rewritten to your device contract, and the non-commercial licence blocks the users you name.

**Innovation & AI Creativity: 6/10.** Injecting faults through the OS's own device layer, then explaining them with the OS's own trace, is non-obvious and fits QNX well. The AI part is one anecdote about two patches, framed so that it can read as "the checker missed a bug", which is weak for a criterion with "AI" in its name.

2. **Top 10 issues** (ranked by points at risk)

1. **Product features scheduled after the freeze, and the headline depends on unfinished work.** *Where:* architecture page, "Where it stands" (`doctor/init/grade/verify` on Dec 10); codelab steps 2, 4, 5, 6 and 8; the video status note (cut from checker-v8 only). New commands after Dec 9 break your own rule. If T-12 slips, every `{…}` in the README and video and the 2D hero shot all fall together. *Smallest fix:* build `grade` as a thin wrapper over the existing make targets by Dec 9, and drop `doctor`/`init` if needed (the codelab can say "copy this empty file"). By Dec 8, also prepare a fallback hero from the already-published v7 1D runs, so a v8 slip costs polish, not the story.

2. **"Any controller … runs unchanged" overclaims.** *Where:* README "Why QNX"; video 0:22; market case "What the lab gives". Only controllers written to your device contract v5 run unchanged. No existing AMR stack does, and no real robot's drivers offer that contract. A technical judge will catch this, and it costs Impact. *Smallest fix:* "A controller written to the lab's device contract runs here as the same binary. On a real robot, that binary would need drivers offering the same contract." State the porting cost plainly.

3. **The AI segment reads as a checker miss, and its cause is your own lab.** *Where:* README "What it found"; video 1:35-2:05; packet note on T-04b F-2. "Both passed, but one never logged" makes a lay judge wonder whether PASS can be trusted. The deeper cause (`pipe()` refused by your restricted security type) means the log loss happened because of the lab's policy, not purely because of the agent. *Smallest fix:* name the real finding: "One version asked QNX for a pipe, was refused under the controller's restricted permissions, ignored the refusal and silently dropped the feature it was asked to add. The robot rules passed; the lab's device report caught it." Also say why the verdict passed: the checker judges what the robot did, not the requested feature.

4. **The hero incident may look staged.** *Where:* README "What it found"; video 0:00-0:12. Who wrote a controller that logs synchronously inside its control loop? If it was the team, a judge may think you built the bug to show it off. Your own structure note (open with AI-written code, R310 item 3) is also not met: the opening shot never says the code was AI-written. *Smallest fix:* one clause naming where the controller came from and why the pattern is common. If the evidence supports it, use the AI agent's controller as the hero, which merges your two stories into one.

5. **The market case's central claim has no source, and one source is stretched.** *Where:* market case, "The problem" and "Who needs this". See section 3 for the detail. *Smallest fix:* soften the claims to what you can source, or label the gap claim as your own observation.

6. **The README first screen is too long and too technical, and breaks your own rules.** *Where:* README draft. It carries an eight-row table with "process group" and "lease", an internal tag "(R352)", "committed runs", and a timing finding without "in emulation". *Smallest fix:* the first screen should be the title, the one-sentence pitch, the hero image, a two-sentence finding with "in emulation", and the one verify command. Move the table and the limits box just below. Remove every R/T/CONTEXT tag from public text.

7. **Numbers a non-technical judge cannot read.** *Where:* video 1:05 ("{N} control cycles", "{X} too late") and 2:05 ("{57-87} cycles before the robot would have needed it"). "Cycles" is never defined. "Too late" needs a stated reference point. The HAM sentence doesn't say what "needed it" means. *Smallest fix:* give milliseconds and metres ("the brake command left {X} ms after it would have needed to, to stop in time"; "back in {t} ms; meanwhile the motor's lease had already stopped the robot"). Say over how many runs a range was measured.

8. **The video shows results, never the product being used.** *Where:* video, whole table. Design is "a complete product", but no shot shows a developer pointing the lab at their own controller and getting a report. 2:25-2:40 ("a one-byte edit refused") is also unclear to lay viewers. *Smallest fix:* replace 2:25-2:40 with ten seconds of `grade my-ctl` producing the report card, and fold the tamper point into the closing line ("edit even one byte of a result and the check fails").

9. **1D and 2D don't line up.** *Where:* codelab open item 3, versus the README and video (2D). A judge who follows the codelab after the video meets a different world. *Smallest fix:* one sentence at codelab step 4 ("your first run uses the straight-aisle version of the same lab; the full floor plan is step 9"), plus the same sentence in the README.

10. **Wording slips against your own rules.** *Where:* the video says "any Linux computer", and Linux is a third-party trademark (QEMU may also appear on screen at 0:12). The README says the "kernel trace explains every failure". The market case has "a verdict a reviewer can trust" and "the external trials". *Smallest fix:* decide whether nominative "Linux" is allowed under your rule, and if not, say "a standard computer, no QNX needed" and keep the specifics in the README. The other three are covered in section 3.

3. **Claims check**

The banned words are clean: "certification" appears only as a denial, and "security" only as the name of a mechanism. Keep "QNX OS for Safety" (a product name) out of the video.

**README draft**

| Quote | Problem |
|---|---|
| "the moments that cause accidents" | Needs evidence that these faults cause real accidents. Use "faults that can put a person at risk" unless you cite incident data. |
| "reports what the robot actually did" | A lay judge may read this as a real robot. Say "what the simulated robot did". |
| "reached them moving in the other" | Unclear severity. Give the speed at contact. |
| "the control loop waited {N} cycles for the log" | Missing "in emulation" (your rule). "Cycles" is undefined. "Shows why" is your interpretation of the trace. |
| "both passed; the lab also showed that one of them never logged anything" | A lay judge can't tell whether this is good or bad, or passed what. See issue 3. |
| "so any controller that talks to them runs unchanged" | Overclaim (issue 2). |
| "the records show how close it came" | Close to what? Give a distance or time. |
| "QNX's kernel trace explains every failure, cycle by cycle" | "Every" is unproven, and the trace shows events while people explain them. Use "shows, cycle by cycle, what the control loop was doing when it failed". |
| "re-checks the committed runs" | Jargon. Also, a judge may think this re-runs the experiment; it re-checks recorded results. Say "re-checks the published results; it does not re-run them". |
| F3: "the same; the motor's lease stops the robot" | "The same" is ambiguous, and "lease" is jargon. Use "the controller is paused; the motor stops itself after 100 ms without a command". |
| "assumed installed by root and read-only to the controller under test (R352)" | Jargon plus an internal ID. Move it below the fold in plain words. |

**Video script**

| Quote | Problem |
|---|---|
| "Same robot code, run twice. One difference: the log disk is slow." | Needs the run records to show F5 is the only difference, and on screen "disk" should be "the simulated log device". |
| "Any controller that talks to them runs here unchanged." | Overclaim (issue 2). |
| "does what goes wrong in real life" | Implies fidelity to real life. Use "imitates what goes wrong in real life". |
| "judges only what the robot actually did" | Say "the simulated robot". |
| "the brake command came {X} too late" | Needs a defined reference point (issue 7). |
| "Both of its versions passed. But…" / "one never wrote a single log line" | Framing and cause (issue 3). |
| "moved logging off the control loop and kept it" | Needs the device-use facts on screen, re-run under v8, as your own note says. |
| "{57-87} cycles before the robot would have needed it" | Unreadable (issue 7). |
| "a broken record or a changed byte is caught, never passed" | Only true if the hashes are anchored outside the repo. Someone who edits a result and its hash together passes `verify.sh`. Anchor them (section 4) or say "an accidental or partial change is caught". |
| "Every result here can be re-checked on any Linux computer" | Trademark rule, and "re-checked", not "re-run". |

**Market case**

- **"more of their code is now written or changed with AI coding agents"**: unsourced. Cite something or drop it.
- **The Afzal sentence:** the arXiv abstract doesn't say field testing is "the main way" quality is checked. It describes field testing as a manual, widely used process for which simulation may be a cheaper alternative. The numbers do match: 82 developers surveyed, 85% using simulation for testing, 10 high-level challenges. The arXiv title is "A Study on the Challenges of Using Robotics Simulators for Testing", so check that the ICST 2021 version is the same paper before citing it that way.
- **García, 82.1%:** the abstract confirms 18 interviews and a survey with 156 respondents, but not the 82.1% figure. Cite the page or table. Its DOI is the ESEC/FSE 2020 paper.
- **"What such simulators rarely test is the operating system's side of a failure"**: this is your thesis and it has no source. "Those faults live in the OS" is also inaccurate for F1 (a person stepping out).
- **Interact Analysis:** checks out. Global shipments are still expected to grow ~15.6% per year until at least 2032. Keep "shipments": the same article reports a downgraded revenue forecast due to faster than expected price erosion.
- **Apr 20 QNX release:** checks out. At Hannover Messe, QNX announced QNX OS for Safety 8.0 integrated with Nvidia IGX Thor, a platform aimed at uses from AMRs to humanoids.
- **Not verified by me:** MarketsandMarkets USD 2.75B/7.07B, and the Feb 17 and May 6 QNX quotes.
- **"Run the team's own controller, unchanged"**: overclaim (issue 2).
- **"A verdict a reviewer can trust"**: use "a verdict a reviewer can re-check".
- **"the external trials are the first outside use"**: needs evidence they happened. If none run before Dec 13, remove it.

4. **Up to 5 additions** (only if T-12 is green by Dec 8 noon; otherwise "none, finish what is planned")

1. **Baseline controllers: a "never moves" and a "ignores the lidar" controller, both expected to FAIL, shown on the report card.** If a do-nothing controller passes every rule, a sharp judge will say so and the checker loses credibility. That means v8 needs a progress or goal rule. *Cost:* about 0.5 day. *Raises:* Technological Implementation, and Design (the referee visibly catches obvious cheats).
2. **An AI fix-and-regrade loop.** Give the FAIL report to the coding agent, let it patch, regrade, and record every attempt, including any that game the rules (for example, by stopping forever). "The AI proposes, a frozen non-AI checker judges" becomes the AI story instead of one anecdote. *Cost:* 1-1.5 days. *Raises:* Innovation & AI Creativity, and Impact.
3. **Anchor the evidence outside the repo.** A signed tag at the freeze, plus the evidence-index hash pasted in the Devpost description, makes "a changed byte is caught" true against deliberate edits. *Cost:* about 0.1 day; it is arguably process, not a feature. *Raises:* Technological Implementation.

5. **The 30-second test**

"It's a test lab where you run robot control software on QNX, inside an emulator, and it throws problems at it: a person stepping in front, the program crashing, a slow disk. A separate checker then says whether the simulated robot behaved. It matters because you'd rather find a robot that hits someone in a simulation than in a warehouse."

What nearly stopped me: the "What it found" paragraph packs two unrelated findings together, and the AI one reads as bad news about the checker. The fault table uses words I don't know ("process group", "lease", "HAM"), and with placeholders in place the finding has no numbers.

6. **The one change you would make first**

Fix the freeze conflict today: make `crashlab grade` (a thin wrapper over existing make targets) part of the build that freezes on Dec 9, or cut it and rewrite the codelab around make targets. Right now the product a developer would touch is scheduled after your own freeze, and Design, the codelab, the video's missing "use it" shot and the tie-break criterion all depend on it.
