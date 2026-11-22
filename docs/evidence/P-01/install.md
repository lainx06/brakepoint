# P-01 owner install lines (S2): one command each, run by the owner in the Ubuntu terminal app

The builder installs none of these and edits no settings file. Each one installs a **copy**, so a later commit can't
change what runs until the owner installs again. Run from the repository root (`cd ~/dev/crashlab`).

## 0. The mirror path (needed by every loop script)
The path is not written here: A5 item 4 refuses its form in a tracked file. Put the mirror folder's path, as the card
names it, in place of `<the mirror folder>`:
```
printf 'mirror=%s\n' '<the mirror folder>' > ~/.crashlab-loop.conf && tools/loop/lead-sync.sh
```
Expect: `lead-sync: mirrored <HEAD hash> <subject>`. `_lead/` is kept (lead-sync.sh never touches it).

## 1. The post-commit hook (item 2)
```
install -m 755 tools/loop/post-commit .git/hooks/post-commit && ls -l .git/hooks/post-commit
```
Check after the next commit: `tail -n 3 ~/.crashlab-loop.log` shows `lead-sync.sh started` then `exit=0` (it runs in
the background, about a minute for a 515 MB archive).

## 2. The time guard and the compaction stop (items 7 and 8)
One command: it copies both hooks to `~/.crashlab-loop/hooks/` and adds two entries to `.claude/settings.local.json`
(the git-ignored local settings file, which today holds only the sandbox lines), keeping everything else in it.
```
install -D -m 755 tools/loop/hooks/time-guard.sh ~/.crashlab-loop/hooks/time-guard.sh && install -D -m 755 tools/loop/hooks/compact-stop.sh ~/.crashlab-loop/hooks/compact-stop.sh && python3 -I -c 'import json,sys; p=sys.argv[1]; d=json.load(open(p)); h=d.setdefault("hooks",{}); h.setdefault("PreToolUse",[]).append({"matcher":"*","hooks":[{"type":"command","command":"bash \"$HOME/.crashlab-loop/hooks/time-guard.sh\""}]}); h.setdefault("PreCompact",[]).append({"hooks":[{"type":"command","command":"bash \"$HOME/.crashlab-loop/hooks/compact-stop.sh\""}]}); json.dump(d,open(p,"w"),indent=2); print(open(p).read())' .claude/settings.local.json
```
- UNVERIFIED: that `"matcher": "*"` matches every tool in Claude Code 2.1.330, and that hooks from
  settings.local.json load in a running session (start a new session after installing).
- **Check (a throwaway session, then exit it):** start `CRASHLAB_LOOP_TEST=1 CRASHLAB_LOOP_NOW=$(TZ=America/New_York
  date -d 'today 23:45' +%s) claude` in the repository and ask it to run `ls`. Expect the call to be blocked with
  "Hard stop 23:40 ET (owner rule)". The hook reads the clock override only with CRASHLAB_LOOP_TEST=1, so a normal
  session uses the real clock.
- Clearing the stop marker after a compaction stop: `rm -f ~/.crashlab-loop-stop`.

## 3. The escalation agent (item 9, a draft)
```
install -D -m 644 tools/loop/agents/xhigh-fixer.md ~/.claude/agents/xhigh-fixer.md
```
Installed at the user level, not in the repository's `.claude/`, so `git status` stays clean. UNVERIFIED: that
`effort: xhigh` is accepted (the installed schema lists `low`, `medium`, `high`, `max` or an integer). Check with
`/agents` in a new session.

## 4. Gemini CLI (item 4)
Not installed (`command -v gemini` prints nothing). Installing and logging in is the owner's decision; P-01 names no
package. After that, the builder quotes its flags from `gemini --help` and adds its command line to review.sh.

## 5. QEMU blocks in the builder's sandbox (item 5; a settings change, the owner decides)
Neither change below is needed for the owner to run blocks. Both would be needed for the builder to run a QEMU block
inside its sandbox. The setting names and descriptions are from the installed binary: `sandbox.network.allowAllUnixSockets`,
"If true, allow all Unix sockets (disables blocking on both platforms). On Linux this also unblocks VM sockets
(AF_VSOCK)", and `sandbox.filesystem.allowWrite`, "Additional paths to allow writing within the sandbox".
```
"sandbox": { "enabled": true, "autoAllowBashIfSandboxed": false,
             "network": { "allowAllUnixSockets": true },
             "filesystem": { "allowWrite": ["~/s01-scratch"] } }
```
- **Even with both, `decode` (traceprinter) and therefore `G` can't run in the sandbox:** the SDP's host tools fail
  their license check there, because `~/.qnx` is read-denied (T-05 planning). The builder does not propose lifting
  that deny. So the carry-over block stays an owner block, or one unsandboxed command through the permission prompt.
- UNVERIFIED: the `~` form in allowWrite, and whether anything else in the block needs another path.
