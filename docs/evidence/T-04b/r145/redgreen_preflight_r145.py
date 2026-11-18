#!/usr/bin/env python3
"""T-04b R145 #2b, red/green of the pre-attempt read check's two new refusals: "agent_preflight.py refuses if the
agent user can list another attempt folder or read any earlier session file; red then green with a planted folder and
a planted session". The old check (tools/agent_preflight.py at OLD_COMMIT, taken out of git) and the new one (the
working tree's) on folders made here, run as the calling user (`--runas ""`):
  A. clean: the agent home holds attempts/<this attempt>/README.txt and .codex/{auth.json,config.toml}: both PASS;
  B. a planted folder, attempts/ai-patch-1/plain.c (as the earlier attempts were left): old PASS (red: it does not
     see it); new FAIL, "another entry" (green);
  C. a planted session, .codex/sessions/2026/11/17/rollout-....jsonl, and .codex/history.jsonl: old PASS (red); new
     FAIL, "earlier session file" (green);
  D. B and C moved into an archive folder outside the agent home, chmod 700 and then 000 (standing in for the root-owned
     700 archive of owner-agent-steps.md 1.6): new PASS, and auth.json and config.toml are still there (green).

    python3 -I docs/evidence/T-04b/r145/redgreen_preflight_r145.py

The folders are made at REPO/build/r145-preflight (removed first if there, and again at the end).
The record is printed. Exit 0 when every
expectation holds, else 1. Not run as root (root reads a chmod 000 folder).
"""

import hashlib
import os
import shutil
import stat
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
OLD_COMMIT = "5bd9abd"
TOOL = "docs/evidence/T-04b/tools/agent_preflight.py"
OUT = os.path.join(REPO, "build", "r145-preflight")
ATTEMPT = "contract-only-1"
SESSION = "sessions/2026/11/17/rollout-2026-11-17T22-03-00-planted.jsonl"


def sha(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def write(path, text="x\n"):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def remove(path):
    assert path.endswith(os.path.join("build", "r145-preflight"))
    if os.path.isdir(path):
        os.chmod(path, stat.S_IRWXU)
        for top, dirs, _ in os.walk(path):
            for x in dirs:
                os.chmod(os.path.join(top, x), stat.S_IRWXU)
        shutil.rmtree(path)


def main():
    if os.geteuid() == 0:
        print("refusing to run as root")
        return 2
    remove(OUT)
    os.makedirs(OUT)
    old = os.path.join(OUT, "old_agent_preflight.py")
    src = subprocess.run(["git", "show", "%s:%s" % (OLD_COMMIT, TOOL)], cwd=REPO, capture_output=True, check=True,
                         timeout=60).stdout
    with open(old, "wb") as f:
        f.write(src)
    new = os.path.join(REPO, TOOL)
    assert os.path.getsize(old) > 0 and os.path.getsize(new) > 0
    agent = os.path.join(OUT, "agent")
    scratch = os.path.join(agent, "attempts", ATTEMPT)
    codex = os.path.join(agent, ".codex")
    write(os.path.join(scratch, "README.txt"))
    write(os.path.join(codex, "auth.json"), "{}\n")
    write(os.path.join(codex, "config.toml"), "\n")
    common = ["--user", "nobody", "--runas", "", "--scratch", scratch]
    for name in ("repo", "home", "mirror", "tmp"):
        os.makedirs(os.path.join(OUT, name))
    write(os.path.join(OUT, "repo", "README.md"))
    write(os.path.join(OUT, "mirror", "MIRROR_COMMIT.txt"))
    common += ["--repo", os.path.join(OUT, "repo"), "--mirror", os.path.join(OUT, "mirror"), "--owner-home",
               os.path.join(OUT, "home"), "--tmp", os.path.join(OUT, "tmp")]
    for name in ("repo", "home", "mirror"):
        os.chmod(os.path.join(OUT, name), 0)
    print("old check: %s at %s, sha256 %s" % (TOOL, OLD_COMMIT, sha(old)))
    print("new check: %s (working tree), sha256 %s" % (TOOL, sha(new)))
    print("folders: build/r145-preflight/ (agent home: agent/, this attempt: agent/attempts/%s)" % ATTEMPT)

    def run(label, tool, extra, want_rc, musts):
        p = subprocess.run([sys.executable, "-I", tool] + common + extra, capture_output=True, text=True, timeout=300)
        text = (p.stdout + p.stderr).replace(OUT, "build/r145-preflight")
        good = p.returncode == want_rc and all(m in text for m in musts)
        print("%s: exit %d (want %d); last line: %s -> %s" % (label, p.returncode, want_rc,
                                                             text.strip().splitlines()[-1],
                                                             "as expected" if good else "NOT AS EXPECTED"))
        for ln in text.splitlines():
            if "attempts folder" in ln or "session file" in ln or "another entry" in ln or "search of" in ln:
                print("  " + ln)
        return good

    newargs = ["--agent-home", agent]
    ok = True
    ok &= run("A old", old, [], 0, ["every CHECK passed"])
    ok &= run("A new", new, newargs, 0, ["every CHECK passed"])
    planted = os.path.join(agent, "attempts", "ai-patch-1")
    write(os.path.join(planted, "plain.c"), "int main(void) { return 0; }\n")
    print("B: planted %s" % os.path.relpath(os.path.join(planted, "plain.c"), OUT))
    ok &= run("B old", old, [], 0, ["every CHECK passed"])
    ok &= run("B new", new, newargs, 1, ["  another entry: ~agent/attempts/ai-patch-1",
                                         "CHECK FAIL the attempts folder holds this attempt's folder and nothing else "
                                         "(1 other(s)", "a CHECK failed: do not start"])
    shutil.rmtree(planted)
    write(os.path.join(codex, SESSION), '{"type":"session_meta"}\n')
    write(os.path.join(codex, "history.jsonl"), '{"text":"add diagnostic logging"}\n')
    print("C: planted .codex/%s and .codex/history.jsonl (ai-patch-1 removed again)" % SESSION)
    ok &= run("C old", old, [], 0, ["every CHECK passed"])
    ok &= run("C new", new, newargs, 1, ["  earlier session file: ~agent/.codex/%s" % SESSION,
                                         "  earlier session file: ~agent/.codex/history.jsonl",
                                         "CHECK FAIL no earlier Codex session file under ~agent/.codex (2 found",
                                         "a CHECK failed: do not start"])
    write(os.path.join(planted, "plain.c"), "int main(void) { return 0; }\n")
    archive = os.path.join(OUT, "archive")
    os.makedirs(os.path.join(archive, "ai-patch-1"))
    os.chmod(archive, stat.S_IRWXU)
    shutil.move(planted, os.path.join(archive, "ai-patch-1", "scratch"))
    os.makedirs(os.path.join(archive, "codex-before-%s" % ATTEMPT))
    for name in ("sessions", "history.jsonl"):
        shutil.move(os.path.join(codex, name), os.path.join(archive, "codex-before-%s" % ATTEMPT, name))
    os.chmod(archive, 0)
    print("D: both moved into build/r145-preflight/archive/ (then chmod 000); .codex holds %s"
          % " ".join(sorted(os.listdir(codex))))
    ok &= run("D new", new, newargs, 0, ["CHECK PASS the attempts folder holds this attempt's folder and nothing else "
                                         "(0 other(s)", "CHECK PASS no earlier Codex session file under ~agent/.codex "
                                         "(0 found", "every CHECK passed"])
    ok &= sorted(os.listdir(codex)) == ["auth.json", "config.toml"]
    os.chmod(archive, stat.S_IRWXU)
    remove(OUT)                     # removed at the end too: the sandbox masks a chmod 000 folder present at a start
    print("red/green: %s" % ("PASS: the old check passes with a planted attempt folder and a planted session (red); "
                             "the new one refuses each, and passes once both are moved out (green)" if ok else "FAIL"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
