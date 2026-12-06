#!/usr/bin/env python3
"""T-11b record maker (CLAUDE.md: every claim with the command that produced it and its output). Throwaway evidence
code, stdlib only.

    env -i PATH=/usr/bin:/bin HOME="$HOME" python3 -I -B docs/evidence/T-11b/record.py OUT [--in FILE]... -- CMD [ARG]...

Runs CMD once, from the repository root, with stdin from /dev/null and an environment of PATH=/usr/bin:/bin and
HOME (from this program's own environment) only, under a 3600-second timeout, and writes OUT (a path inside the
repository; refused if it exists) with: a title line (OUT's name and the UTC time), HEAD and the branch, `git status
--porcelain` of the inputs, the sha256 of this script and of each input (a missing input says so), the versions of
gcc and Python, the command, its output (stdout and stderr together, as it came), and `exit=<n>`. In the output the
repository's absolute path is written <repo>, then HOME's value $HOME and TMPDIR's value $TMPDIR (each replaced as
data, never as program text: CLAUDE.md, T-01e). Exit 0 when the record was written (the command's own exit is in the
record), 2 on a usage fault."""

import hashlib
import os
import subprocess
import sys
import time

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.realpath(__file__)), "..", "..", ".."))


def sha(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def scrub(text):
    text = text.replace(REPO, "<repo>")
    for name in ("HOME", "TMPDIR"):
        v = os.environ.get(name, "")
        if len(v) > 1:
            text = text.replace(v, "$" + name)
    return text


def version(cmd):
    try:
        r = subprocess.run(cmd, capture_output=True, timeout=30, stdin=subprocess.DEVNULL)
        return (r.stdout + r.stderr).decode("utf-8", "replace").split("\n")[0]
    except OSError as e:
        return "not run (%s)" % e.strerror


def main(argv):
    if "--" not in argv or argv.index("--") < 1 or argv.index("--") == len(argv) - 1:
        print(__doc__, file=sys.stderr)
        return 2
    i = argv.index("--")
    out, opts, cmd = argv[0], argv[1:i], argv[i + 1:]
    ins = []
    while opts:
        if len(opts) < 2 or opts[0] != "--in":
            print(__doc__, file=sys.stderr)
            return 2
        ins.append(opts[1])
        opts = opts[2:]
    outp = os.path.abspath(os.path.join(REPO, out))
    if not outp.startswith(REPO + os.sep) or os.path.exists(outp):
        print("record: OUT must be a new path inside the repository: %s" % out, file=sys.stderr)
        return 2
    os.makedirs(os.path.dirname(outp), exist_ok=True)
    head = subprocess.run(["git", "-C", REPO, "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    br = subprocess.run(["git", "-C", REPO, "branch", "--show-current"], capture_output=True, text=True).stdout.strip()
    lines = ["T-11b record %s, %s" % (os.path.relpath(outp, REPO), time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())),
             "HEAD %s branch %s" % (head, br)]
    if ins:
        st = subprocess.run(["git", "-C", REPO, "status", "--porcelain", "--"] + ins, capture_output=True, text=True)
        lines.append("$ git status --porcelain -- (the inputs)")
        lines += [ln for ln in st.stdout.split("\n") if ln]
    lines.append("$ sha256sum (this script and each input)")
    lines.append("%s  docs/evidence/T-11b/record.py" % sha(os.path.realpath(__file__)))
    for f in ins:
        p = os.path.join(REPO, f)
        lines.append(("%s  %s" % (sha(p), f)) if os.path.isfile(p) else "missing %s" % f)
    lines.append("gcc: %s" % version(["gcc", "--version"]))
    lines.append("python3: %s" % version(["python3", "--version"]))
    env = {"PATH": "/usr/bin:/bin", "HOME": os.environ.get("HOME", "/nonexistent")}
    lines.append("$ %s" % " ".join(cmd))
    try:
        r = subprocess.run(cmd, cwd=REPO, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                           stderr=subprocess.STDOUT, timeout=3600)
        body, rc = r.stdout.decode("utf-8", "replace"), r.returncode
    except subprocess.TimeoutExpired as e:
        body, rc = (e.stdout or b"").decode("utf-8", "replace") + "\nrecord: timeout after 3600 s\n", "timeout"
    text = "\n".join(lines) + "\n" + body + ("" if body.endswith("\n") or not body else "\n") + "exit=%s\n" % rc
    with open(outp, "w", encoding="utf-8") as f:
        f.write(scrub(text))
    print("record: wrote %s (exit=%s)" % (os.path.relpath(outp, REPO), rc))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
