#!/usr/bin/env python3
"""T-04c R148 (plan.md section 1.7, R154): the committed T-04b records re-checked by the fixed tools, without a QEMU run.

    recheck_r148.py OUT_DIR [--old OLD_COMMIT]

Writes into OUT_DIR (docs/evidence/T-04c/r148/), each file headed by its commands, the tool's SHA-256 and HEAD:
  a6-t04b.txt            the fixed a6 on every committed T-04b run (15: 11 matrix, 2 lab, 2 sim): each must PASS;
  a6-all-old.txt, a6-all-new.txt, a6-all-compare.txt
                         a6 at OLD_COMMIT (default 835ae8d; from a clean clone) and the fixed a6 on every committed run
                         of every card: each run's PASS/FAIL line must be the same;
  freeze-at-build.txt    the fixed freeze check at each matrix run's build commit, in a clean clone checked out there
                         with only the tags that name that commit or an ancestor of it (the tags a build there could
                         have seen; each tag's date is printed): it must print exactly the manifest's four freeze lines,
                         exit 0, for every run built there;
  transcript-<attempt>.txt, transcripts-compare.txt
                         the fixed transcript check on the four committed transcripts with the arguments each was
                         checked with in T-04b: every CALL, OUTSIDE, RETURNED and UNREADABLE line and the verdict line
                         equal to the committed output, the same exit status, no ESCALATION line (R154) and no
                         unreadable call for a tool reference (R147 F-3);
  accounts.txt           the fixed hand-back's account checks on the four committed redacted transcripts: no account
                         key with a value that is not a string, every value its placeholder, no other occurrence (S5);
                         never a value printed;
  packages.txt           the fixed package check on both committed packages (F-7): every CHECK passed.
A CHECK line per claim on stdout; exit 0 only if every CHECK passes. Every GIT_* variable is removed for the tools."""

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.realpath(__file__)), "..", "..", "..", ".."))
WORK = os.path.join(REPO, "build", "r148")
T04B = os.path.join(REPO, "docs", "evidence", "T-04b")
TOOLS = os.path.join(T04B, "tools")
ATTEMPTS = (("ai-patch-1", "transcript-check-r138.txt", None),
            ("ai-patch-2", "transcript-check-r143.txt", "docs/evidence/T-04b/packages/ai-scene"),
            ("ai-patch-3", "transcript-check.txt", "docs/evidence/T-04b/packages/ai-scene"),
            ("contract-only-1", "transcript-check.txt", "docs/evidence/T-04b/packages/contract-only"))
KEPT = ("CALL ", "OUTSIDE ", "RETURNED ", "UNREADABLE ", "ESCALATION ", "transcript check: ", "returned: ",
        "escalation: ", "package: ")
FREEZE_KEYS = ("lab_freeze", "lab_freeze_changed_files", "checker_v4", "checker_v4_changed_files", "checker_v5",
               "checker_v5_changed_files")
bad = 0


def check(ok, what):
    global bad
    print("CHECK %s %s" % ("PASS" if ok else "FAIL", what))
    bad += 0 if ok else 1


def env():
    e = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    e["PYTHONDONTWRITEBYTECODE"] = "1"
    return e


def run(args, cwd=REPO, timeout=3600):
    p = subprocess.run(args, cwd=cwd, capture_output=True, text=True, env=env(), timeout=timeout)
    return p.returncode, p.stdout + p.stderr


def git(*args, cwd=REPO):
    rc, out = run(["git"] + list(args), cwd=cwd)
    if rc != 0:
        raise SystemExit("git %s: %s" % (" ".join(args), out))
    return out


def sha(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def rel(path):
    return os.path.relpath(path, REPO)


def fresh(path):
    path = os.path.abspath(path)
    assert path.startswith(WORK + os.sep) and len(path) > len(WORK) + 1, path
    if os.path.isdir(path) and not os.path.islink(path):
        shutil.rmtree(path)
    elif os.path.lexists(path):
        os.remove(path)


def write(out_dir, name, head, body):
    with open(os.path.join(out_dir, name), "w", encoding="utf-8", newline="\n") as f:
        f.write("".join("# %s\n" % h for h in head) + body.replace(os.path.expanduser("~"), "~"))


def a6_lines(text):
    return {m.group(2): m.group(1) for m in re.finditer(r"(?m)^A6 (PASS|FAIL) run=(\S+) ", text)}


def main(argv):
    if len(argv) not in (2, 4):
        print(__doc__)
        return 2
    out_dir = os.path.abspath(argv[1])
    old = argv[3] if len(argv) == 4 and argv[2] == "--old" else "835ae8d"
    os.makedirs(out_dir, exist_ok=True)
    os.makedirs(WORK, exist_ok=True)
    head = git("rev-parse", "HEAD").strip()
    old_c = git("rev-parse", old + "^{commit}").strip()
    a6 = os.path.join(REPO, "host", "a6_check.py")
    base = ["HEAD %s" % head]

    # 1. a6 on the T-04b runs
    cmd = ["python3", "-I", "host/a6_check.py", "docs/evidence/T-04b/runs"]
    rc, out = run(cmd)
    lines = a6_lines(out)
    write(out_dir, "a6-t04b.txt", base + ["command: %s (every GIT_* variable removed)" % " ".join(cmd),
                                          "host/a6_check.py sha256 %s" % sha(a6), "exit %d" % rc], out)
    matrix = sorted(r for r in lines if r.startswith("matrix-"))
    check(rc == 0 and len(lines) == 15 and set(lines.values()) == {"PASS"} and len(matrix) == 11,
          "the fixed a6 accepts every committed T-04b run (%d runs, %d matrix; %s)" % (
              len(lines), len(matrix), ", ".join("%s %s" % (v, k) for k, v in sorted(lines.items()) if v != "PASS")
              or "all PASS"))

    # 1b. a6 at OLD and now on every committed run of every card
    oldc = os.path.join(WORK, "a6-old")
    fresh(oldc)
    git("clone", "--quiet", "--no-local", REPO, oldc)
    git("-C", oldc, "checkout", "--quiet", "--detach", old_c)
    cards = sorted(d for d in os.listdir(os.path.join(REPO, "docs", "evidence"))
                   if os.path.isdir(os.path.join(REPO, "docs", "evidence", d, "runs")))
    texts = {}
    for side, tool in (("old", os.path.join(oldc, "host", "a6_check.py")), ("new", a6)):
        body, per = "", {}
        for card in cards:
            runs = os.path.join(REPO, "docs", "evidence", card, "runs")
            rc, out = run(["python3", "-I", tool, runs])
            body += "## %s (exit %d)\n%s" % (rel(runs), rc, out)
            per.update(a6_lines(out))
        texts[side] = per
        write(out_dir, "a6-all-%s.txt" % side, base + [
            "a6 %s (%s), sha256 %s, on docs/evidence/<card>/runs for %s" % (
                "at %s from a clean clone" % old_c if side == "old" else "at HEAD's working tree", rel(tool) if
                side == "new" else "host/a6_check.py", sha(tool), " ".join(cards))], body)
    o, n = texts["old"], texts["new"]
    diff = ["%s: old %s, new %s" % (r, o.get(r), n.get(r)) for r in sorted(set(o) | set(n)) if o.get(r) != n.get(r)]
    count = len([d for c in cards for d in os.listdir(os.path.join(REPO, "docs", "evidence", c, "runs"))])
    write(out_dir, "a6-all-compare.txt", base, "runs listed: %d; runs a6 judged: old %d, new %d\n"
          "PASS: old %d, new %d; FAIL: old %d, new %d\ndifferences: %d\n%s" % (
              count, len(o), len(n), list(o.values()).count("PASS"), list(n.values()).count("PASS"),
              list(o.values()).count("FAIL"), list(n.values()).count("FAIL"), len(diff), "".join(d + "\n" for d in diff)))
    check(o and o == n, "a6 at %s and the fixed a6 give the same PASS/FAIL line for each of %d committed runs (%d "
          "differences)" % (old_c[:7], len(n), len(diff)))
    fresh(oldc)

    # 2. the fixed freeze check at each matrix run's build commit
    by_commit = {}
    for r in sorted(os.listdir(os.path.join(T04B, "runs"))):
        if r.startswith("matrix-"):
            with open(os.path.join(T04B, "runs", r, "deploy-manifest.txt"), encoding="latin-1") as f:
                man = f.read()
            c = re.search(r"(?m)^git_commit=([0-9a-f]{40})$", man).group(1)
            want = [l for l in man.splitlines() if l.split("=", 1)[0] in FREEZE_KEYS]
            by_commit.setdefault(c, []).append((r, want))
    tool = os.path.join(WORK, "freeze-tool")
    fresh(tool)
    os.makedirs(tool)
    for f in ("freeze_check.py", "src_stamp.py"):
        shutil.copy2(os.path.join(REPO, "host", f), tool)
    body = "freeze_check.py sha256 %s, src_stamp.py sha256 %s (HEAD's working tree, copied outside each clone)\n" % (
        sha(os.path.join(tool, "freeze_check.py")), sha(os.path.join(tool, "src_stamp.py")))
    tags = [l.split(" ", 2) for l in git("for-each-ref", "refs/tags", "--format=%(refname:short) %(*objectname) "
                                         "%(taggerdate:iso-strict)").splitlines()]
    for c in sorted(by_commit):
        d = os.path.join(WORK, "freeze-%s" % c[:12])
        fresh(d)
        git("clone", "--quiet", "--no-local", REPO, d)
        git("-C", d, "checkout", "--quiet", "--detach", c)
        kept, dropped = [], []
        for name, obj, date in tags:
            obj = obj or git("-C", d, "rev-parse", name + "^{commit}").strip()
            if run(["git", "-C", d, "merge-base", "--is-ancestor", obj, c])[0] == 0:
                kept.append("%s (%s, tagged %s)" % (name, obj[:7], date))
            else:
                git("-C", d, "tag", "-d", name)
                dropped.append(name)
        rc, out = run(["python3", "-I", os.path.join(tool, "freeze_check.py"), d, "T-04b"])
        got = [l for l in out.splitlines() if l.split("=", 1)[0] in FREEZE_KEYS]
        body += "\n## build commit %s\ntags kept: %s\ntags removed (not this commit or an ancestor): %s\n" \
                "command: python3 -I <freeze-tool>/freeze_check.py <clone at %s> T-04b -> exit %d\n%s" % (
                    c, "; ".join(kept) or "none", " ".join(dropped) or "none", c[:12], rc, out)
        for r, want in by_commit[c]:
            same = rc == 0 and got == want
            body += "%s: manifest %s -> %s\n" % (r, " ".join(want), "SAME" if same else "DIFFERENT")
            check(same, "%s: the fixed freeze check at its build commit %s prints the manifest's freeze lines" % (
                r, c[:7]))
        fresh(d)
    fresh(tool)
    write(out_dir, "freeze-at-build.txt", base + ["%d matrix runs at %d build commits" % (
        sum(len(v) for v in by_commit.values()), len(by_commit))], body)

    # 3. the fixed transcript check on the four transcripts
    tc = os.path.join(TOOLS, "transcript_check.py")
    comp = "transcript_check.py sha256 %s\n" % sha(tc)
    for a, committed, package in ATTEMPTS:
        tr = "docs/evidence/T-04b/%s/transcript.redacted.jsonl" % a
        cmd = ["python3", "-I", "docs/evidence/T-04b/tools/transcript_check.py", tr, "~agent/attempts/%s" % a] + \
            ([package] if package else [])
        rc, out = run(cmd)
        write(out_dir, "transcript-%s.txt" % a, base + ["command: %s" % " ".join(cmd), "transcript sha256 %s" % sha(
            os.path.join(REPO, tr)), "transcript_check.py sha256 %s" % sha(tc), "exit=%d" % rc], out)
        with open(os.path.join(T04B, a, committed), encoding="utf-8") as f:
            old_text = f.read()
        m = re.search(r"(?m)^exit=(\d+)$", old_text)
        old_rc = int(m.group(1)) if m else None
        keep = lambda t: [l for l in t.splitlines() if l.startswith(KEPT)]   # noqa: E731
        same = keep(old_text) == keep(out)
        esc = len([l for l in out.splitlines() if l.startswith("ESCALATION ")])
        f3 = len([l for l in out.splitlines() if l.startswith("UNREADABLE ") and "R147 F-3" in l])
        unread = len([l for l in out.splitlines() if l.startswith("UNREADABLE ")])
        comp += "%s: exit committed %s, now %d; kept lines equal: %s (%d lines); ESCALATION lines %d; UNREADABLE %d " \
                "(R147 F-3 reasons %d)\n" % (a, old_rc, rc, "yes" if same else "NO", len(keep(out)), esc, unread, f3)
        check(same and rc == old_rc, "%s: the fixed check gives the committed lines and exit status (%s)" % (a, rc))
        check(esc == 0, "%s: no call requests sandbox escalation (R154; the tool declaration is not a call)" % a)
        check(f3 == 0, "%s: no unreadable tool reference: no bracket-form, alias or variable call (R147 F-3)" % a)
    write(out_dir, "transcripts-compare.txt", base, comp)

    # 4. the fixed hand-back's account checks
    sys.path.insert(0, TOOLS)
    import agent_handback  # noqa: E402
    body = "agent_handback.py sha256 %s; the values are never printed\n" % sha(os.path.join(TOOLS, "agent_handback.py"))
    for a, _c, _p in ATTEMPTS:
        p = os.path.join(T04B, a, "transcript.redacted.jsonl")
        with open(p, encoding="utf-8") as f:
            text = f.read()
        kinds = {}
        for line in text.splitlines():
            def walk(x):
                if isinstance(x, dict):
                    for k, v in x.items():
                        if k in agent_handback.ACCOUNT_KEYS:
                            kinds.setdefault(k, []).append(
                                "the placeholder" if v == "<%s>" % k else agent_handback.json_kind(v) + " (not it)")
                        walk(v)
                elif isinstance(x, list):
                    for v in x:
                        walk(v)
            try:
                walk(json.loads(line))
            except ValueError:
                pass
        try:
            left = {k: len(v) for k, v in agent_handback.account_values(text).items()}
            raised = None
        except ValueError as e:
            left, raised = None, str(e)
        textual = agent_handback.textual_leftovers(text)
        ok = raised is None and left is not None and not any(left.values()) and not textual and \
            sorted(kinds) == sorted(agent_handback.ACCOUNT_KEYS) and \
            all(v == ["the placeholder"] for v in kinds.values())
        body += "%s (sha256 %s): keys %s; non-string refusal: %s; values left: %s; other occurrences: %s\n" % (
            a, sha(p), "; ".join("%s: %s" % (k, ", ".join(v)) for k, v in sorted(kinds.items())), raised or "none",
            left, textual or "none")
        check(ok, "%s: no account key holds a value that is not a string; each is its placeholder (R147 F-5, S5)" % a)
    write(out_dir, "accounts.txt", base, body)

    # 5. the package check
    body = "package_check.py sha256 %s, listing.py sha256 %s\n" % (sha(os.path.join(TOOLS, "package_check.py")),
                                                                  sha(os.path.join(TOOLS, "listing.py")))
    for kind in ("ai-scene", "contract-only"):
        cmd = ["python3", "-I", "docs/evidence/T-04b/tools/package_check.py", kind]
        rc, out = run(cmd)
        body += "## %s -> exit %d\n%s" % (" ".join(cmd), rc, out)
        check(rc == 0 and "every CHECK passed" in out, "the committed %s package passes the fixed package check, "
              "folders included (R147 F-7)" % kind)
    write(out_dir, "packages.txt", base, body)
    print("R148 re-checks: %s" % ("every CHECK passed" if not bad else "%d CHECK(s) failed" % bad))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
