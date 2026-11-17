#!/usr/bin/env python3
"""T-04b scope 4 (R135 Q5, R136): the pre-attempt read check. Run by the owner before every attempt; each test runs
as the agent's own Linux user (through `sudo -n -u <user>`; the owner runs `sudo -v` first, so no password is asked).

    agent_preflight.py --user AGENT --scratch FOLDER --repo REPO --mirror MIRROR [--owner-home DIR] [--tmp DIR]
                       [--runas ""]

Every check must hold, or the attempt does not start:
  1. control: the agent user can read its own package (FOLDER/README.txt), so a refusal below is the permissions'
     answer, not a broken sudo;
  2. the repository: REPO/README.md cannot be read and REPO cannot be listed;
  3. the owner's home (default: this user's $HOME, chmod 700 by R136): it cannot be entered;
  4. the mirror: MIRROR/MIRROR_COMMIT.txt cannot be read and MIRROR cannot be listed;
  5. /tmp (or DIR): no clone the agent user can read: `find DIR -maxdepth 4 \\( -name CLAUDE.md -o -name
     MIRROR_COMMIT.txt -o -name .git \\) -readable` run as that user prints nothing.
A CHECK line per claim; exit 0 only if every CHECK passes; 2 for bad arguments. `--runas ""` runs the tests as the
calling user (the host tests use it on folders they make). Paths are printed as given; the home folder as ~.
"""

import argparse
import os
import subprocess
import sys

bad = 0


def check(ok, what):
    global bad
    print("CHECK %s %s" % ("PASS" if ok else "FAIL", what))
    if not ok:
        bad = 1


def shown(path):
    home = os.path.expanduser("~")
    return path.replace(home, "~", 1) if path.startswith(home) else path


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
    ap.add_argument("--runas", default=None, help='the command prefix that runs as the agent user ("" = as myself)')
    a = ap.parse_args(argv[1:])
    runas = ["sudo", "-n", "-u", a.user] if a.runas is None else a.runas.split()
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
    rc, out = as_agent(runas, "find", a.tmp, "-maxdepth", "4", "(", "-name", "CLAUDE.md", "-o", "-name",
                       "MIRROR_COMMIT.txt", "-o", "-name", ".git", ")", "-readable", "-print")
    found = [l for l in out.splitlines() if l.strip()]
    for l in found:
        print("  readable: %s" % shown(l))
    check(not found, "no clone under %s that the agent user can read (%d found)" % (a.tmp, len(found)))
    print("pre-attempt read check: %s" % ("every CHECK passed" if not bad else "a CHECK failed: do not start"))
    return bad


if __name__ == "__main__":
    sys.exit(main(sys.argv))
