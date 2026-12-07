<!-- Claims review, Dec 6 (R376). Reviewer: DeepSeek. Source: the owner pasted this answer into the lead chat on
2026-12-06; the lead saved it word for word from that paste. Layout (headings, tables) is as the paste carried it.
Not copied directly from the reviewer's own chat. -->

1. **Scores**

| Criterion | Score | Two-sentence reason |
|---|---:|---|
| Technological Implementation | 7/10 | Strong QNX-specific implementation: resource managers, security-policy refusal, HAM restart, kernel trace, frozen checker, and `verify.sh --evidence-only` are exactly the kind of QNX 8.0 use judges should reward. It loses points because checker v8 is not frozen, the codelab commands do not exist yet, and the packet itself says some commands arrive after the Dec 9 freeze. |
| Design | 5/10 | The concept is coherent and the documents fit together, but this is still a draft product: README placeholders, missing final name/hero, codelab outline only, and pending checker-v8 results mean a judge cannot see a complete entry. The first screen is not yet self-contained enough for a non-technical judge scoring from README alone. |
| Potential Impact | 6/10 | The market case names a credible niche—QNX mobile-robot controllers and integrators—and cites real survey/market sources. It is weakened by no visible customer/trial evidence, broad unsourced claims about AI-written robot code, and the fact that the lab is explicitly not a product or certification tool. |
| Innovation & AI Creativity | 7/10 | The non-obvious part is using QNX mechanisms—device resource managers, security policy, HAM, kernel trace—as the fault surface, plus the AI-agent logging incident. The core crash-test/simulation idea is not novel by itself, and the AI segment depends on old T-04b evidence and placeholders that must be re-run under v8. |

2. **Top 10 issues, ranked by estimated points cost**

| Rank | Est. cost | Issue | Where | Smallest fix |
|---:|---:|---|---|---|
| 1 | -2.5 | The entry is still full of `{…}` placeholders and depends on checker v8, T-18, and final incident numbers that are not frozen. Judges scoring from README/video alone will see a draft, not a finished tool. | README first screen, “What it found” and all `{…}`; Video script table; Codelab steps 5–8 | Freeze v8 early and fill every brace with a run ID and verdict; if v8 slips, rewrite the first screen around v7’s eight published 1D runs and remove 2D/AI claims. |
| 2 | -1.5 | The packet says features stop at the Dec 9 freeze, but the architecture says `doctor`, `init`, `grade`, `verify` arrive Dec 10; the codelab depends on those non-existent commands. That is either a freeze violation or a product gap. | Architecture, “Where it stands / After the freeze”; Codelab steps 2, 4, 5, 6, 8 | Implement minimal wrappers before Dec 9, or rewrite the codelab and README to use existing `make` targets and drop the command claims. |
| 3 | -1.5 | Checker v7 judges only 1D runs, while the README hero, video incident, F8 margin, and market case lean on 2D/F8/allowance results that only v8 will judge. Until v8 is frozen, the flagship claims are not backed. | Architecture status; README “What it found”; Video 0:00–0:12 and 2:05–2:25 | Freeze v8 before the README/video lock, or explicitly frame the submission around v7’s proven 1D evidence and label 2D/F8 as post-freeze work. |
| 4 | -1.0 | The codelab is an outline, not an authored/tested codelab, and it depends on missing commands. The category rewards a complete developer tool, not a plan for one. | Codelab outline, entire table and open items | Author the shortest viable codelab using existing targets, run one human through it, and publish the measured time-to-first-PASS. |
| 5 | -1.0 | Several claims are broader than the evidence: “any controller … runs unchanged,” “kernel trace explains every failure,” and “every result … re-checked” overstate what the contract and `--evidence-only` actually cover. | README “Why QNX” and “Check it yourself”; Video 0:22–0:45 and 2:40–2:52; Market case “What the lab gives” | Replace with “controllers that implement device contract v5,” “each traced failure,” and “committed evidence-only results,” and link each to a run ID. |
| 6 | -1.0 | The AI segment’s strongest line—“one never wrote a single log line”—rests on T-04b’s F-2, not v8, and “never” is absolute. If it is not re-run, it can read as an unsupported AI claim. | README “What it found”; Video 1:35–2:05; open item on T-04b | Re-run the two AI patches under checker v8 and say “in that run, its log device never opened” with the run ID; otherwise drop the line. |
| 7 | -0.8 | The market case has no visible customer/trial evidence and includes unsourced broad claims: “more of their code is now written or changed with AI coding agents” and “what such simulators rarely test is the OS’s side.” | Market case, “Who needs this,” “The problem,” “What it is not” | Cite or remove the AI-code sentence; soften “rarely” to “the cited surveys do not measure”; add one outside trial artifact or state “no external trial yet.” |
| 8 | -0.7 | The README first screen still lacks the final name and hero image, so the judge’s first impression is a template rather than a product. | README title `{Final name}` and `{hero image}` | Choose the name now and use the existing 1D replay page as the hero until T-18 exists; remove the T-18 dependency from the first screen. |
| 9 | -0.7 | The video script contains causal/counterfactual claims—“brake command came {X} too late” and “before the robot would have needed it”—that a kernel trace showing waiting does not by itself prove. | Video 1:05–1:35 and 2:05–2:25 | Use trace timestamps to show the exact command/contact cycle, or drop “too late” and “would have needed it” and report only the observed margin. |
| 10 | -0.5 | The README table and market case do not expose run IDs or an evidence index, so “a verdict a reviewer can trust” is asserted rather than shown. | README fault table; Market case “What the lab gives such a team” | Add a one-line evidence index after the table: claim → run ID → checker verdict → `verify.sh` output. |

3. **Claims check**

**README first screen**
- “**Any controller that talks to them runs unchanged.**” Overclaim: only controllers that implement the v5 device contract and QNX resource-manager interface run unchanged. Fix: “Any controller that implements device contract v5 runs here without lab-specific changes.”
- “**QNX’s kernel trace explains every failure, cycle by cycle.**” Overclaim: traces explain traced runs, not every possible failure. Fix: “QNX’s kernel trace explains each traced failure, cycle by cycle.”
- “**An AI coding agent’s two versions of a logging change both passed; the lab also showed that one of them never logged anything.**” Needs evidence you cannot see in the packet: “both passed” is only for the runs made, and “never” rests on T-04b F-2, not v8. Fix: re-run under v8 and say “in that run, its log device never opened”; otherwise drop.
- “**Same controller, one slow disk: it stopped {0.12 m} short … and reached them moving in the other.**” Not yet a claim because braces are placeholders, but if published it needs the exact v8 incident and run IDs. Fix: fill from the frozen v8 incident and name the runs.
- “**Check it yourself in one command … re-checks the committed runs and the checker’s verdicts.**” This is precise in README; keep it, but do not let the video/market case shorten it to “every result.”
- “**QNX’s security policy refuses a rogue program that tries to drive the motor.**” Acceptable if tied to F4 run evidence; otherwise a judge cannot see it. Fix: add F4 run ID.
- “**QNX’s restart manager (HAM) brings a crashed controller back, and the records show how close it came.**” Acceptable only if the margin is measured and shown. Fix: link the F8 run and define “close.”
- “**With QNX SDP 8.0 installed, `make lab` boots the lab in QEMU and runs it.**” Clear and bounded; keep.

**Video script**
- “**Any controller that talks to them runs here unchanged.**” Same overclaim as README. Fix: add “that implements the device contract.”
- “**The control loop was stuck waiting for the slow disk for {N} control cycles, so the brake command came {X} too late.**” Needs causal evidence: waiting on the log device does not by itself prove the brake command was late. Fix: show the trace timestamp for the brake command versus contact, or drop “too late.”
- “**Both of its versions passed. But the lab also reports … one never wrote a single log line.**” Needs v8 re-run and non-absolute wording. Fix: “both passed the runs made; in one run its log device never opened.”
- “**Its restart manager brings a crashed controller back {57-87} cycles before the robot would have needed it.**” Counterfactual and unclear: “would have needed it” needs a defined margin. Fix: “the restart completed {57-87} cycles before the recorded contact threshold,” with the F8 run ID.
- “**A broken record or a changed byte is caught, never passed.**” Strong absolute; acceptable only if `verify.sh` actually catches every tested corruption. Fix: “in the tested corruption cases, it returns INCONCLUSIVE/FAIL, never PASS.”
- “**Every result here can be re-checked on any Linux computer, no QNX needed.**” Overclaim: only committed evidence and checker verdicts can be re-checked, not full QNX runs. Fix: “Every committed result can be re-checked with `./verify.sh --evidence-only`.”

**Market case**
- “**More of their code is now written or changed with AI coding agents.**” No source in the packet. Fix: cite a source or remove; it is not needed for the market case.
- “**What such simulators rarely test is the operating system’s side of a failure.**” The cited surveys do not establish “rarely.” Fix: “The cited surveys do not measure OS-level fault injection; this lab targets that gap.”
- “**A verdict a reviewer can trust.**” Too strong without external audit. Fix: “a verdict with a re-checkable evidence chain.”
- “**The external trials are the first outside use.**” No trial evidence appears in the packet. Fix: name the trial and artifact, or say “no external trial yet.”
- “**Run the team’s own controller, unchanged, against the faults…**” Same contract caveat: “unchanged if it implements device contract v5.”
- “**Every result re-checkable with one command.**” Same as video: only committed evidence. Fix: “every committed result.”

4. **Up to 5 additions that would most raise grand-prize odds**

| Addition | Rough cost | Criterion raised |
|---|---:|---|
| Freeze checker v8 and replace every README/video brace with a run ID, verdict, and one-line evidence link. | 2–3 days | Technological Implementation, Design |
| Implement minimal `crashlab doctor/init/grade` wrappers before Dec 9, or rewrite the codelab to existing `make` targets and human-test it. | 2–3 days | Design, Technological Implementation |
| Produce one final 2D incident from v8 and use it as the README hero and video 0:00 shot; remove T-18 dependency. | 1–2 days | Design, Innovation & AI Creativity |
| Add a one-page evidence appendix: every README/video claim → run ID → checker result → `verify.sh` line. | 1 day | Technological Implementation, Potential Impact |
| Get one outside developer to run the codelab and publish a short factual trial note (“ran steps 1–8, hit X, got PASS after fix”). | 2 days | Potential Impact, Design |

5. **The 30-second test**

After reading only the README first screen, I think Crash-Test Lab runs a robot controller on QNX inside an emulator, injects faults like a person stepping out, a crash/freeze, a slow disk, or a swamped CPU, and a separate frozen checker returns PASS, FAIL, or INCONCLUSIVE from the robot’s own records. It matters because it catches OS-level failure modes before real-robot testing and lets someone re-check the committed evidence on Linux. What stopped me from fully trusting it as a finished entry is the braces, the missing final name/hero, and the fact that the flagship 2D/AI results still depend on checker v8.

6. **The one change you would make first**

Make the README first screen a finished, self-contained, evidence-linked screen: freeze the checker results you will actually submit, replace every `{…}` with a run ID and verdict, and remove any claim—2D, AI logging, HAM margin, “any controller”—that is not backed by that frozen evidence. If v8 is not ready, rewrite the first screen around v7’s eight published 1D runs rather than shipping placeholders.
