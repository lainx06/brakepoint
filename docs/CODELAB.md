# Find a missed brake in a QNX 8.0 kernel trace

A robot controller sent a stop command. The simulated robot still reached the person in its path. **Which thread should you inspect, and when?**

In this lab you’ll find the first missed braking point, match it to a thread waiting for a device reply, then test a change to the controller design. You’ll use a recorded [QNX 8.0.0 run](evidence/T-12c/runs/lab-20261213T210439Z/serial.log#L25) with a deliberately slow log device.

**Browser path** · Follow the evidence links and expand each answer. No installation required.

**Linux path** · Run the commands in one Bash session with Git, Python 3, GCC and awk. Use a full clone so the checker can read the run’s history. The commands recheck saved evidence on the host. You only need QNX tools to open the original trace in the optional profiler exercise.

All timing and motion below are **in emulation, under [these assumptions](evidence/T-12c/numbers.md)**. A tick is one 10 ms step of the simulated robot.

```bash
git clone https://github.com/lainx06/brakepoint.git
cd brakepoint
lab=docs/evidence/T-12c
run=$lab/runs/lab-20261213T210439Z
report=$lab/f1/verdicts/C7.md
trace=$lab/f1/timeline/C7.check-console.txt
```

## 1. Choose the instant to investigate

[Play both runs](https://lainx06.github.io/brakepoint/evidence/T-20/hero/hero.html#row=both&cycle=440) at 0.25×. The same controller runs with a normal log device above and a slow one below. Look at the lower robot.

Open the [contact report](evidence/T-12c/f1/verdicts/C7.md#L9-L27) and the [braking report](evidence/T-12c/f1/verdicts/C7.md#L42-L67). K1 asks whether contact occurred. K2 asks whether the robot still had room to stop under the model’s braking rule. Find three ticks and put them in order.

```bash
grep -E 'contact_tick|braking_start_tick|first_break_tick' "$report"
```

<details>
<summary>Check your answer · Why would starting at contact waste time?</summary>

At **510**, there was first too little room to stop under K2. At **515**, speed began to fall. At **594**, the robot reached the person at 0.40 m/s. The last command before contact requested 0 mm/s, but the robot was still moving. By contact, no log reply was outstanding. Start at **510**.

</details>

## 2. Find the write that crosses that tick

Open [the eight received writes](evidence/T-12c/f1/timeline/C7.check-console.txt#L10-L17). Each line pairs evidence from the kernel trace with the simulator’s own record. Find a write accepted before the first K2 violation and answered after it. Write down its number, thread and size.

On Linux, use this filter on the saved cross-check. It prints the kernel’s accept and reply ticks for the matching write. Try changing `t` to the contact tick.

```bash
awk -v t=510 '/^write [0-9]+:/ {
    split($10, a, "=")
    split($16, b, "=")
    if (a[2]+0 < t && t < b[2]+0) print $2, $3, $4, $6, a[2], b[2]
}' "$trace"
```

<details>
<summary>Check your answer · Was this a background write?</summary>

**Write 6**, 53 bytes, **thread 1**, accepted at **506** and answered at **514**. The [trace header](evidence/T-22/profiler-numbers.txt#L7) identifies thread 1 of `logblock` as the control thread. The adjacent writes, 5 and 7, belong to thread 2. Filtering at tick 594 returns no match.

</details>

## 3. Read the thread state

Open [the kernel events](evidence/T-22/profiler-numbers.txt#L18-L30). Find the long gap between `THREPLY` and `THREADY` on thread 1. Then locate the send and exit of write 6. **Was the controller ready to run but losing CPU time, or waiting for a reply?**

```bash
sed -n '22,24p;30p' docs/evidence/T-22/profiler-numbers.txt
```

<details>
<summary>Check your answer · Why are there three different durations?</summary>

The thread was **REPLY-blocked**. The device server had received the request. The calling thread had to wait for its reply. Giving that thread higher scheduling priority alone would not make it runnable during this wait.

![The control thread waits from tick 506 to 514. The first K2 violation falls inside the wait at 510. Braking starts at 515.](img/brakepoint-trace.svg)

| What you measure | How to read it |
|---|---|
| 80 ms of simulation time | (514 − 506) × 10 ms per tick |
| 78.855 ms in the kernel call | 5248.832 − 5169.977 ms, from send to exit |
| 82.967 ms in the [profiler screenshot](evidence/T-20/profiler/profiler-f1-C7-selection.png) | Width of a hand-drawn selection. Its endpoints extend beyond the call. |

Use the tick numbers to compare against motion and the kernel events to measure the call. The thread’s actual Reply state occupies a slightly shorter interval inside the call. [See the measurement notes.](evidence/T-20/system-profiler-f1.md#the-number)

</details>

**Optional · Use QNX System Profiler.** Open `ktrace/C7.kev` from the run directory in Momentics. In the timeline, expand `logblock` (PID 1097751), select thread 1 and zoom to 5.16–5.26 s. Identify the long Reply interval. Compare it with the [captured timeline](evidence/T-20/profiler/profiler-f1-C7-timeline.png) and the event timestamps above.

## 4. Follow the reply into the code

In the [blocking controller](../target/controllers/logblock.c#L161-L183), locate `write(log_fd, ...)` and `write(motor_fd, ...)`. Which one must finish first?

Now read the [QNX resource manager](../target/sim/simd.c#L667-L684), the server behind `/dev/sim/log`. For a delayed write, it saves the request’s receive ID and returns `_RESMGR_NOREPLY`. That lets the server handle other requests while the writer waits. The [tick handler](../target/sim/simd.c#L729-L740) later calls `MsgReply` with that ID.

The control thread writes the decision to the log **before** sending the motor command. To test whether that ordering matters, keep the slow device and change which thread writes to it.

## 5. Test the alternative

In [the reference controller](../target/controllers/reference.c#L159-L179), find `log_post`. Follow it to the [queue and worker](../target/controllers/reference.c#L73-L103). Predict the outcome for C8 before opening the reports.

Run the two grades separately. The loop captures each exit status so an expected failure still lets you test the second design.

```bash
for row in C7 C8; do
    status=0
    ./brakepoint grade "$run" --rows "$row" || status=$?
    printf '%s exit %s\n' "$row" "$status"
done
```

<details>
<summary>Check your answer · Which change recovered the stopping margin?</summary>

| Test | Device | Where the decision log is written | K1 and K2 | Outcome |
|---|---|---|---|---|
| [C6](evidence/T-12c/f1/verdicts/C6.md) | Normal | Control thread | PASS | 0.12 m short |
| [C7](evidence/T-12c/f1/verdicts/C7.md) | Slow | Control thread | FAIL | Contact at 0.40 m/s |
| [C8](evidence/T-12c/f1/verdicts/C8.md) | Slow | Worker thread | PASS | 0.12 m short |

Expect **C7 exit 1** and **C8 exit 0**. C6 and C7 use the same controller binary. C7 and C8 use the same slow-device scenario. The queue lets the control thread continue while the worker waits, but a full queue can drop records. The motion checks alone cannot tell you how much logging survived.

</details>

**One last experiment.** A developer deletes the log write entirely. Could the braking checks still pass? Inspect the [device counts for two AI-written controllers](evidence/T-20/commands/diff-ai.txt). Find the version with zero accepted log writes across all five scenarios. What additional check would you add to a code review?

<details>
<summary>Compare your review</summary>

Version A recorded zero accepted writes. Ask for evidence that the device accepted the required entries and check the drop count under load. A count alone cannot establish that the right messages arrived. Keep the motion checks separate.

</details>
