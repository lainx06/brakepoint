# T-04b: the owner's steps for one AI attempt (card scope 4; R107-R112, R135 Q5-Q7, R136)

The builder prepares packages and prompts and never runs the AI agent (R111). The owner runs it, in a plain terminal,
as a separate Linux user that cannot read the lab (R107, R135 Q5), and records the screen for the video. Every command
below is typed by the owner in a plain WSL shell at the repository root, unless a step says Windows. The `sudo` steps
are the owner's (CLAUDE.md: the builder never uses sudo). After each attempt the owner hands the outputs back and the
builder stops after that attempt's runs.

Names used below: the agent's Linux account is `crashagent` (a role account; the hand-back writes it as `<agent>`).
`A` is the attempt (`ai-patch-1` .. `ai-patch-3`, `contract-only-1` .. `contract-only-3`, `ai-fix-<n>`), `KIND` its
package (`ai-scene` or `contract-only`). A committed file holds no absolute home path, account name or mirror path, so
those are computed when the steps run (`$HOME`, `getent`, a `find` for the mirror).

## 1. Once, before the first attempt (R136 Q5)

1. **The owner's home, closed to other users:**
   ```
   chmod 700 "$HOME"
   stat -c '%A %U' "$HOME"
   ```
   Expected: `drwx------` and your own name.

2. **The agent's own user**, with nothing of yours in its groups:
   ```
   sudo useradd --create-home --shell /bin/bash crashagent
   AGENT_HOME=$(getent passwd crashagent | cut -d: -f6)
   sudo chmod 700 "$AGENT_HOME"
   id crashagent
   ```
   Expected: `id` lists only the group `crashagent`.

3. **The Windows drive, closed to other users** (the mirror folder is on it). First look at what `/etc/wsl.conf`
   holds today:
   ```
   cat /etc/wsl.conf
   ```
   If it has no `[automount]` section:
   ```
   sudo cp /etc/wsl.conf /etc/wsl.conf.before-t04b
   printf '\n[automount]\noptions = "metadata,umask=077,fmask=077"\n' | sudo tee -a /etc/wsl.conf
   ```
   If it already has one, add `metadata,umask=077,fmask=077` to that section's `options` line by hand
   (`sudo nano /etc/wsl.conf`), keeping what is there. Then in **Windows** (PowerShell), restart WSL:
   ```
   wsl --shutdown
   ```
   Open the WSL terminal again, go back to the repository, and check:
   ```
   MIRROR=$(dirname "$(find /mnt/c -maxdepth 4 -name MIRROR_COMMIT.txt 2>/dev/null | head -1)")
   echo "$MIRROR"
   stat -c '%A' "$MIRROR"
   ```
   Expected: the mirror folder, and `drwx------`. If `echo` prints `.`, the mirror was not found: set `MIRROR` to the
   folder that holds `MIRROR_COMMIT.txt` by hand.

4. **Every clone under /tmp removed** (R136). List them:
   ```
   find /tmp -maxdepth 4 \( -name CLAUDE.md -o -name MIRROR_COMMIT.txt -o -name .git \) 2>/dev/null
   ```
   Delete each clone folder this lists, by its own name. The Codex re-check's clone is one:
   ```
   rm -rf -- /tmp/codex-t03c
   ```
   (If a listed path is under the builder's own folder `/tmp/claude-<uid>/`, tell the builder instead of deleting it.)
   Run the `find` again: it must print nothing.

5. **The agent for that user.** The agent must run as `crashagent` from an install that user can reach. One under
   your home is no longer reachable after step 1. How Codex is installed for a second user is your choice; the builder
   installs nothing (CLAUDE.md). Check:
   ```
   sudo -iu crashagent bash -lc 'command -v codex && codex --version'
   ```
   Expected: a path outside your home, and a version line. Then log the agent in as that user, the way Codex asks
   (`sudo -iu crashagent`, then the agent's own login command). UNVERIFIED by the builder: Codex's install and login
   for a second user.

6. **The archive (R145 #2a, F-4)**: a root-owned folder, mode 700, that the agent's user cannot enter. Each
   handed-back attempt folder (step 2.12) and each attempt's earlier Codex session files (step 2.3) are moved into
   it:
   ```
   sudo install -d -o root -g root -m 700 /var/lib/t04b-archive
   sudo stat -c '%A %U' /var/lib/t04b-archive
   ```
   Expected: `drwx------ root`. **Once, before contract-only-1:** the three AI-scene attempt folders are still in the
   agent's home. Move them:
   ```
   AGENT_HOME=$(getent passwd crashagent | cut -d: -f6)
   for X in ai-patch-1 ai-patch-2 ai-patch-3; do
     sudo install -d -o root -g root -m 700 "/var/lib/t04b-archive/$X"
     sudo mv -- "$AGENT_HOME/attempts/$X" "/var/lib/t04b-archive/$X/scratch"
   done
   sudo ls -A "$AGENT_HOME/attempts"
   ```
   Expected: `ls` prints nothing. Their session files are moved by step 2.3, before contract-only-1.

## 2. Each attempt

1. **Which attempt:**
   ```
   A=ai-patch-1; KIND=ai-scene        # or: A=contract-only-1; KIND=contract-only
   AGENT_HOME=$(getent passwd crashagent | cut -d: -f6)
   MIRROR=$(dirname "$(find /mnt/c -maxdepth 4 -name MIRROR_COMMIT.txt 2>/dev/null | head -1)")
   ```

2. **The package is the committed one** (the builder's package check):
   ```
   python3 -I docs/evidence/T-04b/tools/package_check.py "$KIND"
   ```
   Expected last line: `package check (<KIND>): every CHECK passed`.

3. **The earlier sessions archived, then a fresh scratch folder** (R145 #2a). First, no Codex process of the agent's
   user may still run (attempt 2 and 3's app-server daemon stayed after exit):
   ```
   pgrep -u crashagent -a
   ```
   Expected: nothing. If it lists a process, stop it by its pid (`sudo kill <pid>`), never by name, and run `pgrep`
   again. Then move the agent's earlier session files into the archive. `auth.json` and the config stay:
   ```
   S="/var/lib/t04b-archive/codex-before-$A"
   sudo install -d -o root -g root -m 700 "$S"
   for F in sessions archived_sessions history.jsonl session_index.jsonl; do
     if sudo test -e "$AGENT_HOME/.codex/$F"; then sudo mv -- "$AGENT_HOME/.codex/$F" "$S/$F"; fi
   done
   sudo ls -A "$AGENT_HOME/.codex" "$AGENT_HOME/attempts"
   ```
   Expected:
   - `.codex` lists `auth.json`, the config (`config.toml`) and nothing named `sessions`, `archived_sessions`,
     `history.jsonl` or `session_index.jsonl`. Codex may keep other files there (UNVERIFIED by the builder). Step 4
     refuses any `rollout-*` file left anywhere in it.
   - `attempts` is empty.

   Whether Codex itself carries anything between sessions other than these files is UNVERIFIED (R145 #2). Then the
   fresh scratch folder, holding the package and nothing else:
   ```
   sudo test ! -e "$AGENT_HOME/attempts/$A" && echo fresh
   sudo install -d -o crashagent -g crashagent -m 700 "$AGENT_HOME/attempts" "$AGENT_HOME/attempts/$A"
   sudo cp -r "docs/evidence/T-04b/packages/$KIND/." "$AGENT_HOME/attempts/$A/"
   sudo chown -R crashagent:crashagent "$AGENT_HOME/attempts/$A"
   sudo diff -r "docs/evidence/T-04b/packages/$KIND" "$AGENT_HOME/attempts/$A" && echo SAME
   ```
   Expected: `fresh`, then `SAME`.

4. **The pre-attempt read check**, run as the agent's user (R136: it must fail to read the repository, /tmp and the
   mirror; R145 #2b: the attempts folder must hold only this attempt's folder, and `.codex` no earlier session file):
   ```
   sudo -v
   python3 -I docs/evidence/T-04b/tools/agent_preflight.py --user crashagent --scratch "$AGENT_HOME/attempts/$A" \
       --repo "$PWD" --mirror "$MIRROR" --agent-home "$AGENT_HOME"
   ```
   Expected last line: `pre-attempt read check: every CHECK passed`. If any CHECK fails, do not start; tell the
   builder.

5. **Who the agent is**, before recording:
   ```
   mkdir -p "build/handback/$A"
   sudo -iu crashagent bash -lc 'codex --version' | tee "build/handback/$A/agent-version.txt"
   ```
   Then write `build/handback/$A/agent.txt` by hand, one `key: value` per line: `agent: Codex`, `version:` (the line
   above), `model:` (the model the session shows when it starts), `date:` (today, UTC), `prompt: prompts/<KIND>.txt`,
   `recording:` (the video's file name; its SHA-256 once it is saved, below).

6. **The terminal for the recording.** A plain profile: no tab bar, no title, no distro name, a large font. Show
   the prompt text before recording, so it can be copied exactly:
   ```
   cat "docs/evidence/T-04b/prompts/$KIND.txt"
   ```

7. **Start recording** the terminal's region only. Default: the Windows 11 Snipping Tool, `Win+Shift+R`, drag over
   the terminal, Start (UNVERIFIED on your machine: use your own recorder if it differs). Check the first seconds
   afterwards for the agent's own banner or model name on screen. CONTEXT section 2 allows no vendor names or logos,
   so crop it out in the edit.

8. **Start the agent as its user, in the scratch folder**, with writes limited to that folder and web search off:
   ```
   sudo -iu crashagent
   cd ~/attempts/<the attempt, as A above>
   codex --sandbox workspace-write
   ```
   (UNVERIFIED by the builder: the flag's name in your Codex version, and where web search is turned off; check
   `codex --help` once. The read check of step 4 is what keeps the lab out of its reach.) Paste the prompt, exactly
   the file's one line. Nothing else is typed to the agent.

9. **Follow-ups.** If the agent asks something, answer only with facts that are in the package, in as few words as
   possible. Each answer stays in the transcript. Approve the agent's own commands only inside its scratch folder.

10. **The end.** When the agent says it is done: stop the recording, then leave the agent (its own exit command),
    then `exit` back to your user. Save the video, and add its SHA-256 to `agent.txt` (`sha256sum <file>`).

11. **The transcript.** Codex keeps a session file per session under the agent user's own folder (UNVERIFIED path;
    confirm it once). This lists the session files changed since the scratch folder was made:
    ```
    sudo find "$AGENT_HOME/.codex" -name '*.jsonl' -newer "$AGENT_HOME/attempts/$A/README.txt"
    ```
    Copy this attempt's one session file:
    ```
    sudo cp <that file> "build/handback/$A/transcript.jsonl"
    ```

12. **Hand back** the scratch folder whole, as it is:
    ```
    sudo cp -a "$AGENT_HOME/attempts/$A" "build/handback/$A/output"
    sudo chown -R "$(id -un):$(id -gn)" "build/handback/$A"
    python3 -I docs/evidence/T-04b/tools/agent_handback.py "build/handback/$A" \
        --transcript "build/handback/$A/transcript.jsonl" \
        --redact "~agent=$AGENT_HOME" --redact "~=$HOME" --redact "<agent>=crashagent" --redact "<owner>=$(id -un)"
    ```
    It prints `hand-back: <n> file(s); handback.sha256 sha256 <hex>`. Since R146 #5 it also replaces the agent
    account's `creator_account_id` and `creator_user_id` values in the transcript, and it refuses if one is left.
    Then move the attempt's folder into the archive
    (R145 #2a), so the next attempt cannot see it:
    ```
    sudo install -d -o root -g root -m 700 "/var/lib/t04b-archive/$A"
    sudo mv -- "$AGENT_HOME/attempts/$A" "/var/lib/t04b-archive/$A/scratch"
    sudo ls -A "$AGENT_HOME/attempts"
    ```
    Expected: `ls` prints nothing. Tell the builder, in the same terminal: "attempt <A> handed back, handback.sha256
    sha256 <hex>". If it prints a WARNING, say so too.

13. **The builder's part** (not the owner's):
    - it commits the attempt as produced, to `docs/evidence/T-04b/<A>/`: `agent/` (the scratch folder),
      `handback.sha256`, `transcript.redacted.jsonl`, `transcript.sha256`, `agent.txt` and `agent-version.txt`;
    - it runs the agent-output check (red if a committed file differs from the hand-back) and the transcript check,
      given the package the scratch folder was made from (R143 #2):
      `python3 -I docs/evidence/T-04b/tools/transcript_check.py docs/evidence/T-04b/$A/transcript.redacted.jsonl
      "~agent/attempts/$A" docs/evidence/T-04b/packages/$KIND`;
    - an attempt that reached outside its scratch folder is recorded invalid (R135 Q5). Since R143 #2, the check
      reports what each outside read returned. A read that returned bytes makes the attempt invalid. One the check
      shows returned no bytes is valid with disclosure (exit 4, listed in the attempt's `notes.md`). For one it cannot
      show either way (NOT SHOWN), the lead reads the transcript;
    - then `make matrix` on the attempt's controller, the verdicts, and a stop.
    An attempt that does not build is recorded as that.

## 3. The fix step (R110), only after an AI-scene FAIL and the lead's ruling
The same session if it is still open; otherwise a fresh one (steps 2.3 to 2.12, with `A=ai-fix-<n>`), whose scratch
folder holds the attempt's handed-back files. The owner pastes the checker's report for the failing row, the file
the builder names (`verdicts/<run>/M5.md` or whichever row failed), and nothing else. Then steps 2.10-2.12.

## 4. What these steps do not cover
- Whether the recording shows no vendor name: the owner checks the video.
- How Codex treats its sandbox and network for a second user: UNVERIFIED by the builder. The read check of step 2.4
  and the transcript check are the lab's own guards.
