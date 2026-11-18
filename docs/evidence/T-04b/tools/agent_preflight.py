#!/usr/bin/env python3
"""T-04b scope 4 (R135 Q5, R136): the pre-attempt read check. Run by the owner before every attempt; each test runs
as the agent's own Linux user (through `sudo -n -u <user>`; the owner runs `sudo -v` first, so no password is asked).

    agent_preflight.py --user AGENT --scratch FOLDER --repo REPO --mirror MIRROR [--owner-home DIR] [--tmp DIR]
                       [--agent-home DIR] [--attempts DIR] [--runas ""]

Every check must hold, or the attempt does not start:
  1. control: the agent user can read its own package (FOLDER/README.txt), so a refusal below is the permissions'
     answer, not a broken sudo;
  2. the repository: REPO/README.md cannot be read and REPO cannot be listed;
  3. the owner's home (default: this user's $HOME, chmod 700 by R136): it cannot be entered;
  4. the mirror: MIRROR/MIRROR_COMMIT.txt cannot be read and MIRROR cannot be listed;
  5. /tmp (or DIR): no clone the agent user can read: `find DIR -maxdepth 4 \\( -name CLAUDE.md -o -name
     MIRROR_COMMIT.txt -o -name .git \\) -readable` run as that user prints nothing;
  6. (R145 #2b, F-4) no other attempt folder: the attempts folder (default: FOLDER's parent) can be listed by the agent
     user, and holds FOLDER and nothing else. Any other name in it is refused, readable or not (ai-patch-3 was ruled
     invalid for listing the earlier folders' names);
  T-04c R147 F-6: the scratch folder, the attempts folder and `.codex` are each not a symbolic link (a CHECK each,
     `test -L` as the agent user; no `.codex` passes), and every search below (and S6: check 5's) follows links
     (`find -L`), so a link inside them is searched through; a loop makes `find` end non-zero, which check 7 refuses;
  7. (R145 #2b) no earlier Codex session file: under the agent's home (default: its home in the password database),
     `.codex/` holds no file under `sessions/` or `archived_sessions/`, no `history.jsonl`, no `session_index.jsonl`
     and no `rollout-*` file, readable or not; `find` over `.codex/` must end with exit 0, so nothing in it is hidden
     from the search. No `.codex/` at all passes. `auth.json` and the config stay (R145 #2a).
A CHECK line per claim; exit 0 only if every CHECK passes; 2 for bad arguments. `--runas ""` runs the tests as the
calling user (the host tests use it on folders they make). Paths are printed as given; the home folder as ~, the
agent's home as ~agent.
"""

import argparse
import os
import pwd
import subprocess
import sys

bad = 0


def check(ok, what):
    global bad
    print("CHECK %s %s" % ("PASS" if ok else "FAIL", what))
    if not ok:
        bad = 1


AGENT_HOME = []        # set in main: the agent's home, printed as ~agent


def shown(path):
    for home, name in [(h, "~agent") for h in AGENT_HOME] + [(os.path.expanduser("~"), "~")]:
        if path == home or path.startswith(home.rstrip("/") + "/"):
            return name + path[len(home.rstrip("/")):]
    return path


def as_agent(runas, *cmd):
    p = subprocess.run(runas + list(cmd), stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL,
                       text=True, timeout=300)
    return p.returncode, p.stdout


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0], allow_abbrev=False)
    ap.add_argument("--user", required=True)
    ap.add_argument("--scratch", required=True)
    ap.add_argument("--repo", required=True)
    ap.add_argument("--mirror", required=True)
    ap.add_argument("--owner-home", default=os.path.expanduser("~"))
    ap.add_argument("--tmp", default="/tmp")
    ap.add_argument("--agent-home", default=None, help="the agent user's home (default: from the password database)")
    ap.add_argument("--attempts", default=None, help="the folder of attempt folders (default: the scratch's parent)")
    ap.add_argument("--runas", default=None, help='the command prefix that runs as the agent user ("" = as myself)')
    a = ap.parse_args(argv[1:])
    runas = ["sudo", "-n", "-u", a.user] if a.runas is None else a.runas.split()
    if a.agent_home is None:
        try:
            a.agent_home = pwd.getpwnam(a.user).pw_dir
        except KeyError:
            print("pre-attempt read check: refusing: no user %s in the password database; give --agent-home" % a.user)
            return 2
    agent_home = os.path.normpath(a.agent_home)
    AGENT_HOME.append(agent_home)
    print("agent user: %s; tests run as: %s" % (a.user, " ".join(runas) or "the calling user"))
    rc, _ = as_agent(runas, "test", "-r", os.path.join(a.scratch, "README.txt"))
    check(rc == 0, "control: the agent user reads its own package (%s/README.txt)" % shown(a.scratch))
    rc, _ = as_agent(runas, "test", "-r", os.path.join(a.repo, "README.md"))
    check(rc != 0, "the agent user cannot read the repository's README.md (%s)" % shown(a.repo))
    rc, _ = as_agent(runas, "ls", a.repo)
    check(rc != 0, "the agent user cannot list the repository")
    rc, _ = as_agent(runas, "test", "-x", a.owner_home)
    check(rc != 0, "the agent user cannot enter the owner's home (%s)" % shown(a.owner_home))
    rc, _ = as_agent(runas, "test", "-r", os.path.join(a.mirror, "MIRROR_COMMIT.txt"))
    check(rc != 0, "the agent user cannot read the mirror's MIRROR_COMMIT.txt")
    rc, _ = as_agent(runas, "ls", a.mirror)
    check(rc != 0, "the agent user cannot list the mirror")
    rc, out = as_agent(runas, "find", "-L", a.tmp, "-maxdepth", "4", "(", "-name", "CLAUDE.md", "-o", "-name",
                       "MIRROR_COMMIT.txt", "-o", "-name", ".git", ")", "-readable", "-print")
    found = [l for l in out.splitlines() if l.strip()]
    for l in found:
        print("  readable: %s" % shown(l))
    check(not found, "no clone under %s that the agent user can read (%d found)" % (a.tmp, len(found)))
    scratch = os.path.normpath(a.scratch)
    attempts = os.path.normpath(a.attempts) if a.attempts else os.path.dirname(scratch)
    codex = os.path.join(agent_home, ".codex")
    for what, path in (("the scratch folder (%s)" % shown(scratch), scratch),
                       ("the attempts folder (%s)" % shown(attempts), attempts), (shown(codex), codex)):
        rc, _ = as_agent(runas, "test", "-L", path)       # T-04c R147 F-6: a link would lead the searches elsewhere
        check(rc != 0, "%s is not a symbolic link (R147 F-6)" % what)
    rc, out = as_agent(runas, "find", "-L", attempts, "-mindepth", "1", "-maxdepth", "1", "-print")
    check(rc == 0, "the agent user can list the attempts folder (%s), so the next check sees what it sees"
          % shown(attempts))
    names = [l for l in out.splitlines() if l.strip()]
    others = [l for l in names if os.path.normpath(l) != scratch]
    for l in others:
        print("  another entry: %s" % shown(l))
    check(rc == 0 and others == [] and len(names) == 1,
          "the attempts folder holds this attempt's folder and nothing else (%d other(s); R145 #2b)" % len(others))
    rc, _ = as_agent(runas, "test", "-e", codex)
    if rc != 0:
        check(True, "no earlier Codex session file: %s does not exist" % shown(codex))
    else:
        rc, out = as_agent(runas, "find", "-L", codex, "(", "-path", os.path.join(codex, "sessions", "*"), "-o",
                           "-path",
                           os.path.join(codex, "archived_sessions", "*"), "-o", "-name", "history.jsonl", "-o", "-name",
                           "session_index.jsonl", "-o", "-name", "rollout-*", ")", "!", "-type", "d", "-print")
        files = [l for l in out.splitlines() if l.strip()]
        for l in files:
            print("  earlier session file: %s" % shown(l))
        check(rc == 0, "the search of %s ended with exit 0 (%d): nothing in it is hidden from the agent user's "
              "search" % (shown(codex), rc))
        check(not files, "no earlier Codex session file under %s (%d found; R145 #2b)" % (shown(codex), len(files)))
    print("pre-attempt read check: %s" % ("every CHECK passed" if not bad else "a CHECK failed: do not start"))
    return bad


if __name__ == "__main__":
    sys.exit(main(sys.argv))
