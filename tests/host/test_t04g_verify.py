#!/usr/bin/env python3
"""T-04g (R266: R1, R3, R4 and R2's limit; R272; plan.md section 2.1): ./verify.sh --evidence-only after Codex round
t04e-r1.

Each case runs verify.sh as T-04e's tests do: a cleared environment (PATH, a test HOME and TMPDIR, the TMPDIR empty
afterwards). A case that changes evidence does it in place in a scratch clone (git clone --shared of this repository
under build/verify-test-t04g/, this tree's verify files copied in), never in the tracked files. A hook is a `git` the
test writes and puts first on PATH: it runs /usr/bin/git and does one named thing before or after it. verify.sh and
its helpers find git on PATH (R268 Q1), so each hook acts at a fixed point of the run, never by a race (the card).
- R1: G1 Codex's (no final newline, the last run's report altered); G2 a command in the loop that reads its input;
  G3 a NUL byte.
- R3: G4 Codex's (a prepared clone placed in the generator folder); G5 a tracked file changed in the clone before its
  use; G6 an untracked file in it; G7 its folder replaced by another of the same name.
- R4: G8 Codex's (newlines in run.folder); G9 the other values the verdict check prints and the replay line verify.sh
  quotes; G10 a CRLF run list; G13 the guards on the helpers' lines (helper copies patched to print a second line or
  a CR).
- G11 R2's limit in --help and the header; G12 the control (the unmodified run list).
Every failure message starts with its tag (the T-04c lesson)."""

import json
import os
import re
import shlex
import shutil
import stat
import subprocess
import unittest

HERE = os.path.dirname(os.path.realpath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
OUT = os.path.join(REPO, "build", "verify-test-t04g")
GEN = "2d1e7d0544f8d21e44c388bc6be3bab9e8e84b4e"   # R263 Q1: the reports' own commit
TAG = "checker-v6"
VERIFY_FILES = ("verify.sh", "host/verify_compare.py", "host/verify_report.py", "docs/verify-runs.txt",
                "host/verify_planted.py", "docs/verify-planted.txt")   # T-12b R410 item 3: the planted rows' files
RUN_LIST = "docs/verify-runs.txt"
T05 = "lab-20261114T043339Z"                      # the fastest listed run (two rows)
REF = "matrix-reference-20261117T223046Z"
LOGBLOCK = "matrix-logblock-20261117T223608Z"
AP3 = "matrix-ai-patch-3-20261118T032550Z"       # the last line of the run list
SUBJ = "docs/evidence/T-04c/subjects.json"
AP3_SUBJECT = "Not counted: invalid, R145 (the attempt listed the names of earlier attempts' folders)."
R4_TEXT = ("\nFAKE: verdicts EQUAL  replay SAME\nverify.sh, evidence-only: 8 committed run(s) were checked again on "
           "this computer, without QNX.")
R2_SENTENCE = ("It checks the files as they are when it reads them, so it is run on a checkout no other process is "
               "writing, and nothing else writes into its temporary folder while it runs.")
CONTROL = re.compile(r"[\x00-\x09\x0b-\x1f\x7f]")   # every control character but the line feed
GIT_ENV = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}


def fresh(name):
    p = os.path.join(OUT, name)
    assert p.startswith(OUT + os.sep)
    if os.path.isdir(p):
        shutil.rmtree(p)
    os.makedirs(p)
    return p


def read(path):
    with open(path, "rb") as f:
        return f.read()


def write(path, data):
    with open(path, "wb") as f:
        f.write(data)


def replace_once(path, old, new):
    b = read(path)
    assert b.count(old) == 1, "%s holds %r %d times, not once" % (path, old, b.count(old))
    write(path, b.replace(old, new))


def dump_like_the_generator(d):
    """run_report.py's own JSON form, so a structural edit changes nothing else."""
    return (json.dumps(d, indent=1, sort_keys=True, ensure_ascii=False) + "\n").encode("utf-8")


def listed_line(root, run_id):
    with open(os.path.join(root, RUN_LIST), encoding="utf-8") as f:
        got = [l.rstrip("\n") for l in f if l.split() and not l.startswith("#")
               and l.split()[0].endswith("/" + run_id)]
    assert len(got) == 1, "the run list names %s %d times" % (run_id, len(got))
    return got[0]


def run_lines(root):
    """The run lines of root's run list, counted as verify.sh's loop counts them (not blank, not starting with #)."""
    with open(os.path.join(root, RUN_LIST), encoding="utf-8") as f:
        return [l for l in f.read().split("\n") if l.strip() and not l.lstrip(" \t").startswith("#")]


def rdir(run_id):
    return "docs/evidence/T-04c/reports/" + run_id


def git(*args, cwd=None):
    return subprocess.run(["git"] + list(args), cwd=cwd, env=GIT_ENV, capture_output=True, text=True, check=True,
                          timeout=600).stdout


# --- the mutations and set-ups (a3.py imports these, so its record is made by the same code) ---------------------

def mutate_r1_codex(root):
    """G1: Codex's R1 as his message gives it. The run list's final newline removed; the last run's (ai-patch-3's)
    report.md `**Not counted: invalid...` line made `**Counted: valid.**`; its report.json status `counted` and first
    opening line `**Counted: valid.**`."""
    p = os.path.join(root, RUN_LIST)
    b = read(p)
    assert b.endswith(b"\n") and run_lines(root)[-1].split()[0].endswith("/" + AP3)
    write(p, b[:-1])
    md = os.path.join(root, rdir(AP3), "report.md")
    lines = read(md).split(b"\n")
    hit = [i for i, l in enumerate(lines) if l.startswith(b"**Not counted: invalid")]
    assert len(hit) == 1, hit
    lines[hit[0]] = b"**Counted: valid.**"
    write(md, b"\n".join(lines))
    rj = os.path.join(root, rdir(AP3), "report.json")
    d = json.loads(read(rj).decode("utf-8"))
    d["run"]["status"] = "counted"
    d["first_lines"][0] = "**Counted: valid.**"
    write(rj, dump_like_the_generator(d))


def mutate_r4_codex(root):
    """G8: Codex's R4: logblock's report.json run.folder with two lines appended (a forged run line and summary)."""
    p = os.path.join(root, rdir(LOGBLOCK), "report.json")
    d = json.loads(read(p).decode("utf-8"))
    d["run"]["folder"] += R4_TEXT
    write(p, dump_like_the_generator(d))


def r3_codex_setup(root, prep):
    """G4, G5: Codex's R3 set-up. In the checkout root, subjects.json gives ai-patch-3 `counted`; a prepared clone
    (prep) at the generator commit, with the same subjects.json, makes ai-patch-3's report again with its own
    run_report.py; the two report files it makes are copied into root. Returns prep's changed subjects.json path."""
    replace_once(os.path.join(root, SUBJ), json.dumps(AP3_SUBJECT).encode(), b'"counted"')
    git("clone", "--quiet", "--shared", "--no-checkout", "--", root, prep)
    git("-C", prep, "-c", "advice.detachedHead=false", "checkout", "--quiet", "--detach", GEN)
    shutil.copy2(os.path.join(root, SUBJ), os.path.join(prep, SUBJ))
    run, rows, vdir, rd, subj, tl, gen = listed_line(root, AP3).split()
    assert gen == GEN and tl == "-" and subj == SUBJ
    p = subprocess.run(["python3", "-I", "-B", "host/run_report.py", "--run", run, "--verdicts", vdir, "--subjects",
                        subj, "--checker-tag", TAG, "--out", rd], cwd=prep, env=GIT_ENV, capture_output=True,
                       text=True, timeout=900, stdin=subprocess.DEVNULL)
    assert p.returncode == 0, "the prepared clone's run_report.py: exit %d\n%s%s" % (p.returncode, p.stdout, p.stderr)
    for f in ("report.md", "report.json"):
        shutil.copy2(os.path.join(prep, rd, f), os.path.join(root, rd, f))
    return os.path.join(prep, SUBJ)


def write_hook(folder, body):
    """A `git` in folder: body (bash), then /usr/bin/git, as body says."""
    p = os.path.join(folder, "git")
    write(p, ("#!/bin/bash\n" + body).encode())
    os.chmod(p, stat.S_IRWXU)
    return folder


EAT_INPUT = 'timeout 10 cat > /dev/null\nexec /usr/bin/git "$@"\n'


def place_hook(folder, prep):
    """G4: on its first call after verify.sh made <TMPDIR>/gen, the prepared clone is moved to
    <TMPDIR>/gen/<generator>/repo (where 8b44c09's verify_report.py looks for a clone to reuse)."""
    mark = os.path.join(folder, "fired")
    return write_hook(folder, (
        'if [ -n "${TMPDIR:-}" ] && [ -d "$TMPDIR/gen" ] && [ ! -e %(m)s ]; then\n'
        '  : > %(m)s\n'
        '  mkdir -p "$TMPDIR/gen/%(g)s" && mv -- %(p)s "$TMPDIR/gen/%(g)s/repo"\n'
        'fi\n'
        'exec /usr/bin/git "$@"\n') % {"m": shlex.quote(mark), "g": GEN, "p": shlex.quote(prep)})


def after_checkout_hook(folder, action):
    """G5-G7: after the first `git -C <dir> ... checkout ...` whose dir is under <TMPDIR>/gen/ (the generator clone's
    checkout), action runs with $dir set to that folder."""
    mark = os.path.join(folder, "fired")
    return write_hook(folder, (
        '/usr/bin/git "$@"\n'
        'rc=$?\n'
        'dir= prev=\n'
        'for a in "$@"; do [ "$prev" = -C ] && dir=$a; prev=$a; done\n'
        'case " $* " in *" checkout "*)\n'
        '  case $dir in "${TMPDIR:-/nonexistent}"/gen/*)\n'
        '    if [ ! -e %(m)s ]; then : > %(m)s; %(a)s; fi ;;\n'
        '  esac ;;\n'
        'esac\n'
        'exit $rc\n') % {"m": shlex.quote(mark), "a": action})


def fired(folder):
    return os.path.exists(os.path.join(folder, "fired"))


class Base(unittest.TestCase):
    longMessage = False   # each message is the test's own, tag first

    def setUp(self):
        self.addCleanup(lambda: shutil.rmtree(OUT) if os.path.isdir(OUT) else None)
        self.home, self.tmp = fresh("home"), fresh("tmp")

    def verify(self, args, root=REPO, hook=None):
        path = (hook + ":" if hook else "") + "/usr/bin:/bin"
        p = subprocess.run(["bash", os.path.join(root, "verify.sh")] + args, cwd=root, capture_output=True,
                           env={"PATH": path, "HOME": self.home, "TMPDIR": self.tmp}, timeout=1800,
                           stdin=subprocess.DEVNULL)
        return p.returncode, (p.stdout + p.stderr).decode("utf-8", "surrogateescape")

    def runs(self, *lines, raw=None):
        p = os.path.join(fresh("list"), "runs.txt")
        write(p, raw if raw is not None else ("# a test run list\n" + "".join(l + "\n" for l in lines)).encode())
        return p

    def scratch(self):
        """A scratch clone of this repository, with this tree's verify files copied in."""
        root = os.path.join(fresh("clone"), "repo")
        git("clone", "--quiet", "--shared", REPO, root)
        for rel in VERIFY_FILES:
            if os.path.isfile(os.path.join(REPO, rel)):
                shutil.copy2(os.path.join(REPO, rel), os.path.join(root, rel))
        return root

    def check_rc(self, tag, rc, want, out):
        self.assertEqual(rc, want, "%s: verify.sh exit %d, not %d\n%s" % (tag, rc, want, out))

    def tmp_empty(self, tag):
        self.assertEqual(os.listdir(self.tmp), [], "%s: verify.sh left files in its TMPDIR" % tag)

    def no_control(self, tag, out):
        m = CONTROL.search(out)
        self.assertIsNone(m, "%s: the output holds a control character other than the line feed (%r at %d)\n%s"
                          % (tag, m.group(0) if m else "", m.start() if m else -1, out))

    def no_line_starts(self, tag, out, prefixes):
        ls = out.split("\n")
        hit = [(p, sum(1 for l in ls if l.startswith(p))) for p in prefixes]
        self.assertEqual([n for _, n in hit], [0] * len(prefixes),
                         "%s: lines beginning with text taken from evidence: %s\n%s" % (tag, hit, out))

    def run_line(self, tag, out, run_id):
        at = [l for l in out.split("\n") if l.startswith(run_id + "  ")]
        self.assertEqual(len(at), 1, "%s: not one line for run %s\n%s" % (tag, run_id, out))
        return at[0]


class R1RunList(Base):
    def test_g1_r1_codex_no_final_newline(self):
        tag = "G1 (R1, Codex: the run list's final newline removed, the last run's report altered)"
        root = self.scratch()
        mutate_r1_codex(root)
        rc, out = self.verify(["--evidence-only"], root)
        self.check_rc(tag, rc, 2, out)
        self.assertIn("verify.sh: bad run list %s: its last byte is not a newline" % RUN_LIST, out,
                      "%s: the refusal does not name the run list and its last byte\n%s" % (tag, out))
        self.assertNotIn("committed run(s) were checked", out, "%s: runs were checked\n%s" % (tag, out))
        self.tmp_empty(tag)

    def test_g2_r1_a_command_that_reads_its_input(self):
        tag = "G2 (R1: a git in the loop that reads its input to the end; every line still checked)"
        hook = write_hook(fresh("hook"), EAT_INPUT)
        rc, out = self.verify(["--evidence-only", "--runs", self.runs(listed_line(REPO, T05), listed_line(REPO, REF))],
                              REPO, hook)
        self.assertIn("verify.sh, evidence-only: 2 committed run(s) were checked again", out,
                      "%s: not both run lines were checked\n%s" % (tag, out))
        for i in (T05, REF):
            self.run_line(tag, out, i)
        self.check_rc(tag, rc, 0, out)
        self.tmp_empty(tag)

    def test_g3_r1_a_nul_byte(self):
        tag = "G3 (R1: a NUL byte inside a run line's rows field)"
        f = listed_line(REPO, T05).encode().split(b" ")
        self.assertEqual(f[1], b"C6,C7", tag)
        f[1] = b"C6,\0C7"
        lst = self.runs(raw=b"# a test run list\n" + b" ".join(f) + b"\n")
        rc, out = self.verify(["--evidence-only", "--runs", lst])
        self.check_rc(tag, rc, 2, out)
        self.assertIn("verify.sh: bad run list %s: it holds a NUL byte" % lst, out,
                      "%s: the refusal does not name the NUL byte\n%s" % (tag, out))
        self.tmp_empty(tag)


class R3GeneratorClone(Base):
    def test_g4_r3_codex_a_placed_clone(self):
        tag = "G4 (R3, Codex: a prepared clone placed in the generator folder, by a hook)"
        root = self.scratch()
        prep = os.path.join(fresh("prep"), "repo")
        r3_codex_setup(root, prep)
        hook = place_hook(fresh("hook"), prep)
        rc, out = self.verify(["--evidence-only", "--runs", self.runs(listed_line(root, AP3))], root, hook)
        self.assertTrue(fired(hook) and not os.path.exists(prep), "%s: the hook did not place the clone\n%s"
                        % (tag, out))
        self.check_rc(tag, rc, 1, out)
        self.assertIn("  report verdicts ", out, "%s: no report check line\n%s" % (tag, out))
        self.assertIn("report text DIFFERENT", out, "%s: the report text is not DIFFERENT\n%s" % (tag, out))
        self.assertIn("was there before this check made it", out, "%s: the placed folder is not named\n%s"
                      % (tag, out))
        self.no_control(tag, out)
        self.tmp_empty(tag)

    def test_g5_r3_a_changed_tracked_file_in_the_clone(self):
        tag = "G5 (R3: a tracked file of the generator clone changed after its checkout, by a hook)"
        root = self.scratch()
        src = r3_codex_setup(root, os.path.join(fresh("prep"), "repo"))
        hook = after_checkout_hook(fresh("hook"), 'cp -- %s "$dir/%s"' % (shlex.quote(src), SUBJ))
        rc, out = self.verify(["--evidence-only", "--runs", self.runs(listed_line(root, AP3))], root, hook)
        self.assertTrue(fired(hook), "%s: the hook did not change the clone\n%s" % (tag, out))
        self.check_rc(tag, rc, 1, out)
        self.assertIn("[generator clone: %s: not %s's]" % (SUBJ, GEN[:7]), out,
                      "%s: the changed file of the clone is not named\n%s" % (tag, out))
        self.tmp_empty(tag)

    def test_g6_r3_an_untracked_file_in_the_clone(self):
        tag = "G6 (R3: an untracked file added to the generator clone after its checkout, by a hook)"
        hook = after_checkout_hook(fresh("hook"), "printf 'an untracked file\\n' > \"$dir/host/planted.txt\"")
        rc, out = self.verify(["--evidence-only", "--runs", self.runs(listed_line(REPO, T05))], REPO, hook)
        self.assertTrue(fired(hook), "%s: the hook did not change the clone\n%s" % (tag, out))
        self.check_rc(tag, rc, 1, out)
        self.assertIn("[generator clone: host/planted.txt: not in %s]" % GEN[:7], out,
                      "%s: the untracked file is not named\n%s" % (tag, out))
        self.tmp_empty(tag)

    def test_g7_r3_the_folder_made(self):
        tag = "G7 (R3: the generator clone's folder replaced by a new one of the same name, by a hook)"
        hook = after_checkout_hook(fresh("hook"), 'mv -- "$dir" "$dir.x" && mkdir -- "$dir" && '
                                                  '(shopt -s dotglob && mv -- "$dir.x"/* "$dir"/) && rmdir -- "$dir.x"')
        rc, out = self.verify(["--evidence-only", "--runs", self.runs(listed_line(REPO, T05))], REPO, hook)
        self.assertTrue(fired(hook), "%s: the hook did not replace the folder\n%s" % (tag, out))
        self.check_rc(tag, rc, 1, out)
        self.assertIn("[generator clone: not the folder this check made]", out,
                      "%s: the replaced folder is not named\n%s" % (tag, out))
        self.tmp_empty(tag)


class R4Output(Base):
    def test_g8_r4_codex_newlines_in_run_folder(self):
        tag = "G8 (R4, Codex: newlines in report.json's run.folder)"
        root = self.scratch()
        mutate_r4_codex(root)
        rc, out = self.verify(["--evidence-only", "--runs", self.runs(listed_line(root, LOGBLOCK))], root)
        self.no_line_starts(tag, out, [l for l in R4_TEXT.split("\n") if l])
        self.no_control(tag, out)
        self.check_rc(tag, rc, 1, out)
        self.assertIn("\\nFAKE: verdicts EQUAL  replay SAME\\nverify.sh, evidence-only: 8 committed", out,
                      "%s: the folder is not shown escaped\n%s" % (tag, out))
        self.tmp_empty(tag)

    def test_g9_r4_the_other_values(self):
        tag = "G9 (R4: the verdict record's run, row, verdict and checker path; the report's replay row)"
        root = self.scratch()
        vm = os.path.join(root, "docs/evidence/T-04c/verdicts", T05, "matrix.json")
        d = json.loads(read(vm).decode("utf-8"))
        self.assertEqual([r["row"] for r in d["rows"]], ["C6", "C7"], tag)
        d["run"] += "\nFAKE-1"
        d["rows"][1]["row"] += "\nFAKE-2"
        d["rows"][0]["rules"]["K1"]["verdict"] += "\nFAKE-3"
        d["checker_sha256"]["checker/rules.py\nFAKE-4"] = d["checker_sha256"].pop("checker/rules.py")
        write(vm, (json.dumps(d, indent=2, sort_keys=True) + "\n").encode())
        rj = os.path.join(root, rdir(T05), "report.json")
        r = json.loads(read(rj).decode("utf-8"))
        r["replay"]["rows"][0]["row"] += "\rFAKE-5"
        write(rj, dump_like_the_generator(r))
        rc, out = self.verify(["--evidence-only", "--runs", self.runs(listed_line(root, T05))], root)
        self.no_line_starts(tag, out, ["FAKE-"])
        self.no_control(tag, out)
        self.check_rc(tag, rc, 1, out)
        for s in ("\\nFAKE-1", "\\nFAKE-2", "\\nFAKE-3", "\\nFAKE-4", "\\rFAKE-5"):
            self.assertIn(s, out, "%s: %s is not shown escaped\n%s" % (tag, s, out))
        self.tmp_empty(tag)

    def test_g10_r4_a_crlf_run_list(self):
        tag = "G10 (R4: a run list with CRLF line ends)"
        lst = self.runs(raw=("# a test run list\r\n" + listed_line(REPO, T05) + "\r\n").encode())
        rc, out = self.verify(["--evidence-only", "--runs", lst])
        self.no_control(tag, out)
        self.check_rc(tag, rc, 2, out)
        self.assertIn("bad line", out, "%s: no 'bad line'\n%s" % (tag, out))
        self.assertIn('\\r"', out, "%s: the line is not shown escaped\n%s" % (tag, out))
        self.tmp_empty(tag)

    def test_g13_r4_the_guards_on_helper_lines(self):
        tag = "G13 (R4: helper copies that print a second line or a CR, caught by verify.sh)"
        root = self.scratch()
        replace_once(os.path.join(root, "host", "verify_compare.py"), b"    return 1 if why else 0\n",
                     b'    print("FAKE-0: verdicts EQUAL  replay SAME")\n    return 1 if why else 0\n')
        replace_once(os.path.join(root, "host", "verify_report.py"),
                     b'"report verdicts %s  report text %s  (made again by run_report.py of %s)%s%s"',
                     b'"report verdicts %s  report text %s  (made again by run_report.py of %s)\\rFAKE-6%s%s"')
        rc, out = self.verify(["--evidence-only", "--runs", self.runs(listed_line(root, T05))], root)
        self.no_line_starts(tag, out, ["FAKE-0"])
        self.no_control(tag, out)
        self.check_rc(tag, rc, 1, out)
        for s in ("verdicts DIFFERENT [the verdict check printed ", "\\nFAKE-0: verdicts EQUAL",
                  "the report check could not run", "\\rFAKE-6"):
            self.assertIn(s, out, "%s: not shown: %s\n%s" % (tag, s, out))
        self.tmp_empty(tag)


class R2AndControl(Base):
    def test_g11_r2_the_limit_in_help_and_header(self):
        tag = "G11 (R2's limit in --help and verify.sh's header comment)"
        rc, out = self.verify(["--help"])
        self.check_rc(tag, rc, 0, out)
        self.assertIn(R2_SENTENCE, " ".join(out.split()), "%s: --help lacks the sentence\n%s" % (tag, out))
        with open(os.path.join(REPO, "verify.sh"), encoding="utf-8") as f:
            head = []
            for l in f.read().split("\n")[1:]:
                if not l.startswith("#"):
                    break
                head.append(l[1:])
        self.assertIn(R2_SENTENCE, " ".join(" ".join(head).split()), "%s: the header lacks the sentence" % tag)

    def test_g12_control_the_unmodified_run_list(self):
        tag = "G12 (the control: the unmodified run list)"
        ids = [l.split()[0].rsplit("/", 1)[1] for l in run_lines(REPO)]
        self.assertEqual(len(ids), 8, "%s: the run list names %d runs" % (tag, len(ids)))
        rc, out = self.verify(["--evidence-only"])
        self.check_rc(tag, rc, 0, out)
        self.assertIn("verify.sh, evidence-only: %d committed run(s) were checked again" % len(ids), out,
                      "%s: the summary's count is not the run list's %d run lines\n%s" % (tag, len(ids), out))
        ls = out.split("\n")
        for i in ids:
            line = self.run_line(tag, out, i)
            self.assertRegex(line, r"^%s  a6 PASS  .*  verdicts EQUAL  replay SAME$" % re.escape(i), tag)
            # T-12b R410 item 1: the line goes on with the count of the report's verdicts on which checker-v8 is
            # stricter, and no difference in brackets
            self.assertRegex(ls[ls.index(line) + 1],
                             r"^  report verdicts EQUAL  report text EQUAL  \(made again by run_report\.py of %s\)  "
                             r"the checker here is stricter on \d+ of the report's \d+ verdicts; \d+ cell\(s\) of "
                             r"rules the report does not state$" % GEN[:7], "%s: run %s" % (tag, i))
        self.no_control(tag, out)
        self.tmp_empty(tag)


if __name__ == "__main__":
    unittest.main()
