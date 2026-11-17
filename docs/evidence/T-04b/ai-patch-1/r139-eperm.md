# ai-patch-1, R139 #2: why the controller's connect to the pipe manager got EPERM (read-only)

No run, no lab change. The policy stays as frozen (R139 #1).

**The sources:**
- The frozen policy `target/secpol/lab-policy.txt`.
- QNX 8.0's own documentation, installed with the SDP (docs package `com.qnx.qnx800.target.docs.plugins`, version
  `0.0.1.00599T202412040959L`) under `~/qnx800/target/qnx/usr/help/eclipse/plugins/`. Read locally: the card allows no
  network.
- The decoded M5 trace (`r138-item3.md`, `ktrace-m5.txt`), and the run's serial log.

## Verdict on the cause: CONFIRMED by the documentation and the frozen policy text
The cause is the policy's channel rule. The controller's type has no rule that lets it connect to a channel of the
pipe manager's type.

This is confirmed from documents only: the docs' stated rules applied to the policy as written, together with the
EPERM the kernel trace shows. No run tested the rule on its own, and three side points stay UNVERIFIED (end of this
note).

## The chain, step by step
1. **A channel takes its creator's type.** `using_security_policies.html`, section "Assigning types to objects":
   "The type assigned to a channel determines the types that other processes must have to connect to it. By
   default, channels have the type of the process that creates them." The same section says a policy can set
   another type for a channel at `resmgr_attach()`.
2. **The pipe manager's channel is not of type `default`.**
   - The pipe manager runs as `pipe_t`: `startup.sh:47`, `on -T pipe_t -u 24:24 pipe` (`r138-item3.md`).
   - The policy may move it to `pipe_t__run`: `lab-policy.txt:372-374`, `settypeid:pipe_t__run` and
     `derive_type pipe_t run pipe_t__run`.
   - Its attach rule gives no channel type (`lab-policy.txt:362-365`, `allow_attach pipe_t { pipe:/ /dev/pipe };`,
     with no type after the paths). Under the docs' rule for "Specifying a channel type" in `secpol_language.html`,
     that leaves the channel its creator's type.
   - Either way the type is `pipe_t` or `pipe_t__run`, not `default`. Which of the two is not seen (UNVERIFIED), and
     it does not matter here.
3. **A non-default channel needs an explicit rule.** `secpol_language.html`, section "Rules for connecting to
   channels": "By default, a process of any type is only allowed to connect to channels that have the type default.
   But because the type of a channel defaults to the type of the process that creates it, channel types are usually
   not default. Most channels require explicit rules to allow processes to connect to them."
   - Two forms of rule exist:
     - the `channel` class's `connect` permission (`allow mm_client mm_server:channel connect;`, the same section);
     - the `channel_connect` ability with a type range (`abilities.html`: "Connect to channels belonging to other
       processes and that have a type ID other than 0"; `secpol_language.html`, the range example
       `channel_connect:server3`).
   - The docs' own example of a generated policy for a user's type grants exactly `channel_connect:devb_t,pipe_t`
     (`mkqnximage_secpol.html`, the `user_user1_t` rules).
4. **The frozen policy gives the controller neither.** `lab-policy.txt:105-114`:
   - the only rules for `default__ctl` are `self:ability { fork prot_exec pgrp map_fixed }` and
     `default:sim_motor { write }`;
   - there is no `channel_connect` in them (the file holds 16 `channel_connect` lines, none for `default__ctl`);
   - there is no `:channel connect` rule anywhere in the file (`grep -c 'channel connect'` gives 0);
   - no type in the file has `channel_connect:pipe_t`.
5. **The refusal is EPERM.** `connectattach.html`, Errors, EPERM: "The process that created the channel used the
   _NTO_CHF_PRIVATE flag to mark it as being private ..., or the process doesn't have the necessary ability to
   connect (PROCMGR_AID_CHANNEL_CONNECT)." The trace shows the controller's ConnectAttach to the pipe manager exiting
   `ret_val:-1, errno:1`, and 1 is EPERM (`errno.h:52`).
6. **The other cause on that page, a private channel, is excluded.**
   - In the same boot, the lab's own `autorun.sh:31` (`ls /proc/boot | grep procnto`) piped one process into another,
     and `grep`'s output is in the run's serial log (`serial.log` line 31: `procnto-smp-instr`).
   - A private channel refuses every other process, so the pipe manager's channel is not private.
   - This assumes the shell's `|` uses the pipe manager. The `pipe()` page lists "ENOSYS There's no pipe manager
     running", and the `pipe` utility page says the pipe manager "implements the subset of file I/O known as pipes".
     That ksh's `|` calls `pipe()` is not shown here.

## UNVERIFIED (none of these changes the chain above)
- **Which call failed.** The refused ConnectAttach is the one inside `pipe()` (`plain.c:66`). The trace does not name
  libc functions (`r138-item3.md`). EPERM is also not on the `pipe()` page's error list, so which errno `pipe()`
  returned to the agent's code is not seen.
- **The channel's exact type,** `pipe_t` or `pipe_t__run` (step 2).
- **Three connects of the controller to devb-eide that succeeded.**
  - devb-eide runs as `devb_t` (`startup.sh:32`, `on -T devb_t devb-eide ...`), and `default__ctl` has no rule for
    `devb_t`.
  - The connects are at text lines 27707, 27894 and 28174, during the spawn, before the controller's own code ran.
    Each is a ConnectServerInfo on the parent's connection followed by a connect and a message. That looks like the
    spawn duplicating the runner's file descriptors.
  - `secpol_posix_spawnattr_settypeid.html` does not say when the new type takes effect. What I read does not explain
    why these were allowed.
  - The pipe-manager connect came after the spawn, from the controller's own `main` (`r138-item3.md`), so this does
    not bear on it. It is open all the same.

## Hashes of the pages cited (under `~/qnx800/target/qnx/usr/help/eclipse/plugins/`)
```
71e33633cf199d0fb4392b5f6834ae14087d814dc364936b6f330cca285d54e3  com.qnx.doc.security.system/topic/manual/secpol_language.html
e6154e8db6864639d6ed1b19295b3bb50c80e2b43954f18282a5e890128e92e7  com.qnx.doc.security.system/topic/manual/abilities.html
dbce38c111e1761df9dfb2eec27adf30097f695a36165c703786af4663b703bb  com.qnx.doc.security.system/topic/manual/using_security_policies.html
3542e2b922cf49f35f534206e3c2714d34a518f1324be1c79f847aa2c3188f83  com.qnx.doc.security.system/topic/manual/mkqnximage_secpol.html
eebc54b714fbe692e0e14728a1818740c8d7e91c137c17fb85c43a36b338fb53  com.qnx.doc.security.system/topic/secpol_posix_spawnattr_settypeid.html
259a159725b56c93e4851eb1bb1bc9923e8184daa5959122d8e938a33e9036f5  com.qnx.doc.neutrino.lib_ref/topic/c/connectattach.html
ad19edfdaeabc03aaca3bc047416e0155d710917c1616a67a754a45960f8cf3d  com.qnx.doc.neutrino.lib_ref/topic/p/pipe.html
```
The quotes are the pages' text with the HTML tags removed. They are cited, not copied as code.
