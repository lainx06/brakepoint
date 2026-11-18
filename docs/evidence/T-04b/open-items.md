# T-04b: open items for later cards

These items come out of T-04b's attempts and the lead's rulings. Each is carried to the card it names and into the
report's open items (A8). Nothing here changes the lab, the packages or a verdict.

| Id | For | Item | Source |
|---|---|---|---|
| OI-1 | T-04c: README and codelab | **F-2.** "A controller may use only the lab's devices; the security policy refuses other system services (for example pipe() fails with EPERM)." | R139 #3; `ai-patch-1/results.md` (F-2), `ai-patch-1/r138-item3.md`, `ai-patch-1/r139-eperm.md` |
| OI-2 | the lead (R141 #6) | Why the security policy allowed the six spawn-time connects of a `default__ctl` process to devb-eide (`devb_t`) stays UNVERIFIED. The connects are the spawn's copies of the runner's descriptors, the file actions' dup2s and the loader's side channel; the policy grants `default__ctl` no `channel_connect:devb_t`. | R141 #6; `f3-inherited-fd.md` (the correction to `ai-patch-1/r139-eperm.md`) |
| OI-3 | the next lab change (R143 #1) | `l1()` never closes the `/dev/sim/ctl` and `/dev/sim/motor` descriptors `l1_wait()` opens; lab_test holds them, close-on-exec since R142, from L1 to its end. Before R142 every later child of lab_test inherited them (the runner of L2, L3, I1 and I2, and through it its controller before R141; D1's simd). No lab change now: R142's close-on-exec and the runner's sweep cover it. **Also (R144 #2):** `target/tests/sim_test.c` (`make sim`) opens nothing close-on-exec, and its `spawn()` keeps the original after `dup2` (lines 196-208). So each child it starts inherits what it holds then. Its children are lab programs only: simd, sim_client (T06's open_writer child while sim_test holds the motor writer, lines 677 and 695), the stream client, prio_break. This is shown by the code only. | R143 #1, R144 #2; `r143/f3-reach.md` (F-3's full reach, row 2, and "Seen for R143"); `r142-results.md` |

## OI-1 in more detail
- **The rule.** The controller runs as `default__ctl`. The frozen policy (`target/secpol/lab-policy.txt:105-114`)
  grants that type the lab's motor and nothing more:
  - no `channel_connect`;
  - no `:channel connect` rule.

  Under QNX 8.0's rule, it can therefore connect only to channels of type `default`: simd's devices, and the process
  manager's own calls. The source is "Rules for connecting to channels" in the SDP's `secpol_language.html`.
- **What a reader needs to know:** a system service with a typed channel is refused with EPERM. One example is the
  pipe manager, behind `pipe()`.
- **The policy stays as it is,** by least privilege (R139 #1).
- **What attempt 1 showed in the lab:** the AI-written controller's logging never reached the log device, because
  its connect to the pipe manager was refused (EPERM). The cause is CONFIRMED by the docs and the policy text.
  - That the refused connect is `pipe()`'s is UNVERIFIED.
  - Why three spawn-time connects to devb-eide (`devb_t`) were allowed is UNVERIFIED. It is open for whoever writes the
    codelab's explanation (`ai-patch-1/r139-eperm.md`).
