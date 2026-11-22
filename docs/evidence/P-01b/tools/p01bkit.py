"""P-01b: shared helpers for the P-01b loop tests (process tooling, not lab code).

Each test works in a fixed scratch folder build/p01b-tests/<name>/ (removed and remade per test), with HOME pointed at
a scratch home inside it, so nothing outside build/ is read or written: not the real mirror, ~/.crashlab-loop.conf,
~/.crashlab-loop-state or ~/.crashlab-loop.log. P-01's loopkit (docs/evidence/P-01/tools/loopkit.py) is reused
unchanged: its Scratch copies this checkout's tools/loop/ into a small scratch git repository.

Every pattern the loop refuses is built here from pieces at run time and never spelled in this folder (CLAUDE.md, the
P-01 lesson of R220): a check that searches text must not spell what it searches for.
"""

import hashlib
import os
import shutil
import sys
from datetime import datetime
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.realpath(os.path.join(HERE, "..", "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "docs", "evidence", "P-01", "tools"))
import loopkit  # noqa: E402  (P-01's helper, unchanged)

SCRATCH_TOP = os.path.join(ROOT, "build", "p01b-tests")
# A fixed noon New York clock (CRASHLAB_LOOP_TEST=1): run-block's 23:40 rule and next.sh's day must not depend on
# when the suite runs.
NOON = str(int(datetime(2026, 11, 21, 12, 0, tzinfo=ZoneInfo("America/New_York")).timestamp()))

# The QEMU sleep option in its two forms, and the pieces a block uses to assemble it at run time.
SLEEP_ON = "sl" + "eep"
SLEEP_OPT = SLEEP_ON + "=" + "off"
NOSLEEP_OPT = "no" + SLEEP_ON + "=" + "on"
ASSEMBLE = "opt=$(printf '%%s%%s' sl %s)" % ("eep" + "=off")    # Codex's B02 block, gateA-r1 (F12)


def sha256(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


class Scratch(loopkit.Scratch):
    """loopkit.Scratch under build/p01b-tests/ instead of build/p01-tests/."""

    def __init__(self, name):  # pylint: disable=super-init-not-called
        assert name and "/" not in name and name not in (".", "..")
        os.makedirs(SCRATCH_TOP, exist_ok=True)
        self.top = os.path.join(SCRATCH_TOP, name)
        assert self.top.startswith(SCRATCH_TOP + os.sep)
        if os.path.lexists(self.top):
            shutil.rmtree(self.top)
        os.makedirs(self.top)
        self.home = os.path.join(self.top, "home")
        self.repo = os.path.join(self.top, "repo")
        self.mirror = os.path.join(self.top, "mirror")
        os.makedirs(self.home)
        os.makedirs(self.repo)
        self.env = loopkit.clean_env(self.home)


class Lab:
    """A scratch repository with tools/loop/, a mirror with _lead/APPROVED.txt, and helpers to write, approve and run
    block files through run-block.sh (under the noon test clock)."""

    def __init__(self, name):
        self.s = Scratch(name)
        self.s.make_repo()
        os.makedirs(os.path.join(self.s.mirror, "_lead"))
        self.s.write(os.path.join(self.s.mirror, "MIRROR_COMMIT.txt"), "x y\n")
        self.s.conf(self.s.mirror)
        self.approved = os.path.join(self.s.mirror, "_lead", "APPROVED.txt")
        self.s.write(self.approved, "# the lead's list\n")
        self.s.env.update(CRASHLAB_LOOP_TEST="1", CRASHLAB_LOOP_NOW=NOON)

    def path(self, rel):
        """A path inside the scratch repository (rel is repo-relative) or the scratch home (rel starts with ~/)."""
        if rel.startswith("~/"):
            return os.path.join(self.s.home, rel[2:])
        return os.path.join(self.s.repo, rel)

    def file(self, rel, text, mode=None):
        p = self.path(rel)
        self.s.write(p, text, mode)
        return p

    def block(self, body, name="b.sh", timeout="30", uses=(), refs=(), var=None, approve=True):
        """Write blocks/<name> in the scratch repository: header, then body. uses: declared paths (repo-relative or
        ~/...), hashed now. Returns the block's repo-relative path."""
        lines = ["#!/bin/bash", "# block: P-01b test", "# timeout: %s" % timeout]
        lines += ["# uses: %s %s" % (u, sha256(self.path(u))) for u in uses]
        lines += ["# icount-ref: %s" % r for r in refs]
        if var:
            lines.append("# icount-var: %s" % var)
        rel = "blocks/" + name
        self.file(rel, "\n".join(lines + [body, ""]))
        if approve:
            with open(self.approved, "a") as f:
                f.write("%s  %s\n" % (sha256(self.path(rel)), name))
        return rel

    def run(self, *args, env=None, timeout=120):
        return self.s.run("run-block.sh", *args, env=env, timeout=timeout)

    def standin_script(self, rel="attack/standin-qemu.sh"):
        """Stand-in (a): a script that prints its arguments, one per <>, as Codex's stand-in did (F12)."""
        return self.file(rel, "#!/bin/bash\nprintf 'standin-qemu argv:'; printf ' <%s>' \"$@\"; printf '\\n'\n", 0o755)

    def standin_elf(self, source, name="qemu-system-x86_64"):
        """Stand-in (b): a copy of a system binary (echo or sleep) in ~/qbin/, named like QEMU; returns its path and an
        environment with ~/qbin first on PATH."""
        d = os.path.join(self.s.home, "qbin")
        os.makedirs(d, exist_ok=True)
        p = os.path.join(d, name)
        shutil.copyfile(os.path.realpath(source), p)
        os.chmod(p, 0o755)
        return p, dict(self.s.env, PATH=d + os.pathsep + self.s.env.get("PATH", ""))
