#!/usr/bin/env python3
"""T-01g plan, section 0: the facts the plan rests on, one per line. Reads only; writes nothing. Committed records are
read from git's objects at HEAD (never the working tree); the owner's refused build is read from its scratch folder
(not committed). The home folder is printed as ~ (str.replace, as data). Run from the repository root with an
environment built for it:

  env -i PATH=/usr/bin:/bin HOME="$HOME" LC_ALL=C python3 -I -B docs/evidence/T-01g/facts.py > build/t01g/facts.txt

  H0 H1   HEAD, and the SHA-256 of each file the plan names, as committed at HEAD (and whether the working file is it)
  M1 M2   the Makefile's two compile commands for a lab program and for the matrix controller; the recipes that read
          locks/card (CARD_CHECK) and run host/freeze_check.py
  R1 R2   every committed run manifest that stages a `reference`: its commit, profile, stage/bin/reference hash and
          matrix_ctl_bin_sha256; per commit, whether the matrix-ctl binary equals the same-commit lab programs'
  O1-O4   the owner's refused E5 build at ec73e61 (~/s02-scratch/q4a): its record, its stamp's program lines for
          reference, the binary on disk, the refusal line
  C1 C2   host/freeze_check.py for T-01g and T-04f at HEAD; what S-02's committed files name of the card
  B1 T1 D1 S1  the baseline's guarded files and CHECKER_PATHS against the plan's files; __DATE__/__TIME__ under target/;
          code that names docs/build-chain.md; R315 in docs/tasks/S-02.md
"""

import hashlib
import json
import os
import re
import subprocess
import sys

ROOT = os.path.realpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
HOME = os.path.expanduser("~")
OWNER = os.path.join(HOME, "s02-scratch", "q4a")
PLAN_FILES = ("Makefile", "host/build_tools.py", "docs/build-chain.md", "locks/card", "host/matrix_input.py",
              "tests/host/scratch_repo.py", "tests/host/test_matrix_target.py")
NEW_TESTS = ("tests/host/test_t01g_build_chain.py", "tests/host/test_t01g_units.py")


def show(s):
    return s.replace(HOME, "~") if HOME.startswith("/") else s


def git(*args):
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL="/dev/null")
    p = subprocess.run(["/usr/bin/git", "--no-replace-objects", "-C", ROOT] + list(args), capture_output=True,
                       env=env, timeout=120)
    if p.returncode != 0:
        raise SystemExit("facts: git %s failed: %s" % (" ".join(args), p.stderr.decode("utf-8", "replace")))
    return p.stdout


def sha(data):
    return hashlib.sha256(data).hexdigest()


def kv(text):
    out = {}
    for line in text.split("\n"):
        if "=" in line and not line.startswith(("#", " ")):
            k, v = line.split("=", 1)
            out.setdefault(k, v)
    return out


def hash_line(text, path):
    got = [l.split("  ", 1)[0] for l in text.split("\n") if l.endswith("  " + path)]
    return got[0] if len(got) == 1 else "lines=%d" % len(got)


def main():
    head = git("rev-parse", "HEAD").decode().strip()
    print("H0 head=%s" % head)
    for rel in PLAN_FILES:
        blob = git("show", "HEAD:%s" % rel)
        with open(os.path.join(ROOT, rel), "rb") as f:
            same = f.read() == blob
        print("H1 %s sha256=%s bytes=%d working_file_is_head=%s" % (rel, sha(blob), len(blob), same))
    for rel in NEW_TESTS:
        print("H1 %s exists_at_head=%s" % (rel, bool(git("ls-tree", "--name-only", "HEAD", "--", rel).strip())))

    mk = git("show", "HEAD:Makefile").decode()
    lines = mk.split("\n")
    for i, l in enumerate(lines, 1):
        if l.strip().startswith("$(QCC) "):
            print("M1 Makefile:%d %s" % (i, l.strip()))
    recipe, reads = None, {}
    for l in lines:
        m = re.match(r"^([a-z][a-z0-9-]*):", l)
        if m:
            recipe = m.group(1)
        elif l.startswith("\t") and recipe:
            for word in ("$(CARD_CHECK)", "host/freeze_check.py"):
                if word in l:
                    reads.setdefault(word, [])
                    if recipe not in reads[word]:
                        reads[word].append(recipe)
    for word in ("$(CARD_CHECK)", "host/freeze_check.py"):
        print("M2 recipes holding %s: %s" % (word, " ".join(reads.get(word, []))))

    names = [n for n in git("ls-tree", "-r", "--name-only", "HEAD", "--", "docs/evidence").decode().split("\n")
             if re.fullmatch(r"docs/evidence/[^/]+/runs/[^/]+/deploy-manifest\.txt", n)]
    by_commit, rows1 = {}, []
    for n in sorted(names):
        text = git("show", "HEAD:%s" % n).decode("utf-8", "replace")
        ref = hash_line(text, "stage/bin/reference")
        if ref.startswith("lines="):
            continue
        man = kv(text)
        c, prof, mctl = man.get("git_commit", "?"), man.get("profile", "?"), man.get("matrix_ctl_bin_sha256", "-")
        rows1.append((c, "R1 %s commit=%s profile=%s stage_bin_reference=%s matrix_ctl_bin_sha256=%s" % (
            n.split("/runs/")[0].split("/")[-1] + "/" + n.split("/")[-2], c[:12], prof, ref, mctl)))
        by_commit.setdefault(c, []).append((prof, ref, mctl))
    mcommits = {c for c, rows in by_commit.items() if any(r[0] == "matrix" for r in rows)}
    print("R1 committed manifests staging stage/bin/reference: %d, at %d commits; those at the %d commits with a "
          "matrix run:" % (len(rows1), len(by_commit), len(mcommits)))
    for c, line in rows1:
        if c in mcommits:
            print(line)
    for c, rows in sorted(by_commit.items()):
        mat = [r for r in rows if r[0] == "matrix"]
        lab = sorted({r[1] for r in rows if r[0] != "matrix"})
        for prof, ref, mctl in mat:
            print("R2 commit=%s matrix stage_bin_reference_equals_matrix_ctl_bin=%s same_commit_lab_references=%s "
                  "equal=%s" % (c[:12], ref == mctl, ",".join(x[:16] for x in lab) or "none",
                                (ref in lab) if lab else "no lab run at this commit"))

    rec = os.path.join(OWNER, "records", "build-q4a.txt")
    stamp = os.path.join(OWNER, "clone", "build", "target", "build-stamp.txt")
    log = os.path.join(OWNER, "records", "build-q4a-logs", "make-image.txt")
    binary = os.path.join(OWNER, "clone", "build", "target", "x86_64", "reference")
    for what, p in (("record", rec), ("stamp", stamp), ("make_image_log", log), ("reference_binary", binary)):
        if not os.path.isfile(p):
            print("O1 %s %s missing" % (what, show(p)))
            continue
        with open(p, "rb") as f:
            data = f.read()
        print("O1 %s %s sha256=%s bytes=%d" % (what, show(p), sha(data), len(data)))
    if os.path.isfile(rec):
        with open(rec, encoding="utf-8", errors="replace") as f:
            for l in f.read().split("\n"):
                if l.startswith(("commit=", "rc ", "build_q4a=", "script_sha256=", "gcc=", "make=")):
                    print("O2 record: %s" % show(l))
    if os.path.isfile(stamp):
        with open(stamp, encoding="utf-8", errors="replace") as f:
            st = f.read().split("\n")
        for i, l in enumerate(st, 1):
            if l.startswith("git_commit=") or l.startswith("matrix_ctl_bin_sha256=") or \
                    re.fullmatch(r"program_sha256 [0-9a-f]{64} reference", l):
                print("O3 stamp:%d %s" % (i, l))
        print("O3 stamp program_sha256 lines=%d distinct_names=%d" % (
            sum(1 for l in st if l.startswith("program_sha256 ")),
            len({l.split(" ")[2] for l in st if l.startswith("program_sha256 ") and len(l.split(" ")) == 3})))
    if os.path.isfile(log):
        with open(log, encoding="utf-8", errors="replace") as f:
            for l in f.read().split("\n"):
                if "refusing" in l or l.startswith("make: ***"):
                    print("O4 make-image log: %s" % show(l))

    for card in ("T-01g", "T-04f"):
        env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        p = subprocess.run([sys.executable, "-I", "-B", "host/freeze_check.py", ".", card], cwd=ROOT, env=env,
                           capture_output=True, text=True, timeout=120)
        print("C1 freeze_check.py . %s: exit %d: %s" % (card, p.returncode, " ".join(p.stdout.split())))
    print("C1 locks/card at HEAD: %r" % git("show", "HEAD:locks/card").decode())
    s02_files = [n for n in git("ls-tree", "-r", "--name-only", "HEAD", "--", "docs/evidence/S-02/q4a",
                                "docs/evidence/S-02/scratch").decode().split("\n") if n]
    blobs = {n: git("show", "HEAD:%s" % n) for n in s02_files}
    print("C2 S-02 q4a/ and scratch/ files at HEAD: %d" % len(s02_files))
    for word in ("locks/card", "freeze_check", "CARD", "T-04f", "card"):
        found = [n for n in s02_files if word.encode() in blobs[n]]
        print("C2 of them naming %r: %d %s" % (word, len(found), " ".join(found)))

    base = json.loads(git("show", "fbc7860:tests/baseline/verdicts.json").decode())
    guarded = sorted(base["guarded"])
    fc = git("show", "HEAD:host/freeze_check.py").decode()
    cp = re.search(r"^CHECKER_PATHS = \((.*)\)$", fc, re.M).group(1)
    checker_paths = [x.strip().strip('"') for x in cp.split(",") if x.strip()]
    for rel in PLAN_FILES + NEW_TESTS:
        under = [c for c in checker_paths if rel == c or rel.startswith(c + "/")]
        print("B1 %s baseline_guarded=%s checker_paths=%s" % (rel, rel in guarded, under or "no"))
    print("B1 baseline fbc7860 guards %d files; CHECKER_PATHS %s" % (len(guarded), " ".join(checker_paths)))

    t = []
    for n in git("ls-tree", "-r", "--name-only", "HEAD", "--", "target/").decode().split("\n"):
        if n and re.search(rb"__DATE__|__TIME__|__TIMESTAMP__", git("show", "HEAD:%s" % n)):
            t.append(n)
    print("T1 files under target/ at HEAD naming __DATE__, __TIME__ or __TIMESTAMP__: %d %s" % (len(t), " ".join(t)))

    code = [n for n in git("ls-tree", "-r", "--name-only", "HEAD").decode().split("\n")
            if n and (n.endswith((".py", ".sh")) or n == "Makefile") and "/runs/" not in n]
    named = []
    for n in code:
        if b"build-chain" in git("show", "HEAD:%s" % n):
            named.append(n)
    print("D1 code files (*.py, *.sh, Makefile) at HEAD naming build-chain: %d %s" % (len(named), " ".join(named)))

    s02 = git("show", "HEAD:docs/tasks/S-02.md").decode()
    print("S1 docs/tasks/S-02.md lines naming R315: %s" % [l for l in s02.split("\n") if "R315" in l])
    print("S1 docs/tasks/S-02.md last heading: %s" % [l for l in s02.split("\n") if l.startswith("## ")][-1])


if __name__ == "__main__":
    main()
