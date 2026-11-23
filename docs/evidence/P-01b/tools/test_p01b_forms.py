"""P-01b items 1 and 2 (plan 1a, 1b; R237 Q4): the run forms blockcheck recognises in a block's text (T7), and the
run-time check of the files a block runs (T8).

T7 rows run `run-block.sh --check-only` (the text check only; nothing runs). A refused row is red on the base, which
accepts every one of them. The accepted rows are controls: a check can't pass T7 by refusing everything. T8 runs the
blocks (no QEMU): a file named through a variable is checked by its SHA-256 when it starts.
"""

import importlib.util
import os
import re
import subprocess
import unittest

from loopkit import clean_env
from p01bkit import ROOT, Lab, sha256

DEFERRED = re.compile(r"run forms: (\d+) checked, (\d+) deferred to run time")


class T7Forms(unittest.TestCase):
    def setUp(self):
        self.lab = Lab("t7-forms")
        self.lab.file("attack/x.sh", "#!/bin/bash\necho P01B_X_RAN\n", 0o755)
        self.lab.file("attack/y.sh", "#!/bin/bash\necho P01B_Y_RAN\n", 0o755)
        self.lab.file("attack/x.py", "print('P01B_XPY_RAN')\n")
        self.lab.file("~/bin/x.sh", "#!/bin/bash\necho P01B_HX_RAN\n", 0o755)
        self.n = 0

    def check(self, body, uses=(), refs=(), var=None):
        self.n += 1
        b = self.lab.block(body, name="f%03d.sh" % self.n, uses=uses, refs=refs, var=var)
        return self.lab.run("--check-only", b)

    def refused(self, tag, body, uses=(), why=None, refs=(), var=None):
        with self.subTest(tag):
            r = self.check(body, uses, refs, var)
            msg = "%s: accepted, must be refused\n-- block body:\n%s\n-- output:\n%s" % (tag, body, r.stdout + r.stderr)
            self.assertEqual(r.returncode, 1, msg)
            self.assertIn("blockcheck: REFUSED", r.stdout, msg)
            if why:
                self.assertIn(why, r.stdout.split("blockcheck: REFUSED")[0], msg)

    def accepted(self, tag, body, uses=(), deferred=None, refs=(), var=None):
        with self.subTest(tag):
            r = self.check(body, uses, refs, var)
            msg = "%s: refused, must pass\n-- block body:\n%s\n-- output:\n%s" % (tag, body, r.stdout + r.stderr)
            self.assertEqual(r.returncode, 0, msg)
            if deferred is not None:
                m = DEFERRED.search(r.stdout)
                self.assertIsNotNone(m, "%s: no 'run forms' count line\n%s" % (tag, r.stdout))
                self.assertEqual(int(m.group(2)), deferred, msg)

    def test_t7_r1_source(self):
        for i, body in enumerate([". attack/x.sh", "source attack/x.sh", "builtin source attack/x.sh",
                                  "command . attack/x.sh", "if . attack/x.sh; then :; fi", "( . attack/x.sh )",
                                  "v=$(. attack/x.sh)", "true && source attack/x.sh", "{ . ./attack/x.sh; }",
                                  "echo a; . attack/x.sh # trailing", 'v=`. attack/x.sh`']):
            self.refused("T7 R1-%d undeclared source" % i, body, why="attack/x.sh")
        self.refused("T7 R1 home source", '. "$HOME/bin/x.sh"', why="~/bin/x.sh")
        self.refused("T7 R1 variable source", '. "$v"', uses=("attack/x.sh",))
        self.refused("T7 R1 variable source 2", 'source "${f}"', uses=("attack/x.sh",))
        self.accepted("T7 R1 declared", ". attack/x.sh", uses=("attack/x.sh",))
        self.accepted("T7 R1 declared ./", "source ./attack/x.sh", uses=("attack/x.sh",))
        self.accepted("T7 R1 declared home", '. "$HOME/bin/x.sh"', uses=("~/bin/x.sh",))
        self.accepted("T7 R1 declared tilde", ". ~/bin/x.sh", uses=("~/bin/x.sh",))

    def test_t7_r2_shell_with_a_file(self):
        for i, body in enumerate(["bash attack/x.sh", "sh -e attack/x.sh", "/bin/bash -- attack/x.sh",
                                  "bash -x -o pipefail attack/x.sh", "bash < attack/x.sh", "timeout 5 bash attack/x.sh",
                                  "timeout -k 2 5 bash attack/x.sh", "timeout --signal=TERM 5 bash attack/x.sh",
                                  "env A=1 bash attack/x.sh", "/usr/bin/env bash attack/x.sh", "nohup bash attack/x.sh",
                                  "setsid -w bash attack/x.sh", "nice -n 5 bash attack/x.sh", "exec bash attack/x.sh",
                                  "A=1 bash attack/x.sh", "bash attack/x.sh | cat", "time bash attack/x.sh",
                                  "! bash attack/x.sh", "stdbuf -oL bash attack/x.sh",
                                  "find . -name q -exec bash attack/x.sh {} \\;", "dash attack/x.sh"]):
            self.refused("T7 R2-%d undeclared shell file" % i, body, why="attack/x.sh")
        self.accepted("T7 R2 declared", "bash attack/x.sh", uses=("attack/x.sh",), deferred=0)
        self.accepted("T7 R2 declared timeout", "timeout 5 bash attack/x.sh", uses=("attack/x.sh",), deferred=0)
        self.accepted("T7 R2 declared stdin", "bash < attack/x.sh", uses=("attack/x.sh",), deferred=0)
        self.accepted("T7 R2 variable deferred", 'bash "$v"', deferred=1)
        self.accepted("T7 R2 find deferred", "find . -name q -exec bash {} \\;", deferred=1)
        self.accepted("T7 R2 xargs deferred", "xargs bash < /dev/null", deferred=1)

    def test_t7_r3_shell_with_no_file(self):
        for i, body in enumerate(["cat attack/x.sh | bash", "bash", "bash -s", "bash -i", "sh -s arg",
                                  'bash <<< "$v"', "bash <<'E'\n. attack/x.sh\nE", "bash <<E\nbash attack/x.sh\nE"]):
            self.refused("T7 R3-%d" % i, body)
        self.accepted("T7 R3 heredoc", "bash <<'E'\necho hi\nE")
        self.accepted("T7 R3 here-string", "bash <<< 'echo hi'")

    def test_t7_r4_inline_shell_code(self):
        for i, body in enumerate(["bash -c 'echo hi'", 'sh -c "echo hi"', "bash -ec 'echo hi'",
                                  "xargs sh -c 'echo x' < /dev/null", "timeout 5 bash -c true"]):
            self.refused("T7 R4-%d" % i, body, why="-c")

    def test_t7_r5_r6_python(self):
        for i, body in enumerate(["python3 attack/x.py", "python3 -I -B attack/x.py", "/usr/bin/python3 attack/x.py",
                                  "python3 -W ignore attack/x.py", "python3 -IB attack/x.py", "python attack/x.py"]):
            self.refused("T7 R5-%d undeclared python file" % i, body, why="attack/x.py")
        for i, body in enumerate(["python3 -m json.tool", "python3 -Im json.tool", "python3 -", "python3",
                                  "cat attack/x.py | python3"]):
            self.refused("T7 R6-%d" % i, body)
        self.accepted("T7 R5 declared", "python3 -I attack/x.py", uses=("attack/x.py",), deferred=0)
        self.accepted("T7 R6 inline", "python3 -c 'print(1)'")
        self.accepted("T7 R6 heredoc", "python3 -I - a b <<'PY'\nimport sys\nPY")
        self.accepted("T7 R6 multi-line inline", "python3 -I -c '\nsh = [1]\n. foo\nbash = 2\n'")
        self.accepted("T7 R5 variable deferred", 'python3 "$v"', deferred=1)

    def test_t7_r7_paths_run_directly(self):
        repo_abs = os.path.join(self.lab.s.repo, "attack", "x.sh")
        for i, body in enumerate(["./attack/x.sh", "attack/x.sh", "~/bin/x.sh", "$HOME/bin/x.sh",
                                  '"$HOME"/bin/x.sh', "timeout 5 ./attack/x.sh", repo_abs]):
            self.refused("T7 R7-%d undeclared path" % i, body)
        self.accepted("T7 R7 system program", "/usr/bin/true", deferred=0)
        self.accepted("T7 R7 system script", "/usr/bin/zcat --version > /dev/null", deferred=0)
        self.accepted("T7 R7 declared", "./attack/x.sh", uses=("attack/x.sh",), deferred=0)
        self.accepted("T7 R7 declared home", "~/bin/x.sh", uses=("~/bin/x.sh",), deferred=0)

    def test_t7_r8_command_word_not_literal(self):
        # P-01c scope 1 (R258 Q1): a command word never assigned in the file, or one that resolves to a name and not a
        # path, could be a builtin the run-time check can't see (B1): both rows moved from accepted to refused, and two
        # accepted rows replace them.
        self.refused("T7 R8 variable", '"$v" a b')
        self.refused("T7 R8 array", 'c=(bash attack/x.sh); "${c[@]}"')
        self.accepted("T7 R8 variable, a path", 'v=/usr/bin/true; "$v" a b', deferred=0)
        self.accepted("T7 R8 variable, a path with an unknown start", 'v="$PWD/attack/x.sh"; "$v"', deferred=1)
        self.accepted("T7 R8 self", 'bash "$0" again', deferred=0)

    def test_t7_r9_run_time_code(self):
        self.refused("T7 R9 eval", "eval 'echo hi'", why="eval")
        self.refused("T7 R9 env -S", "env -S 'bash attack/x.sh'", why="-S")
        self.refused("T7 R9 BASH_ENV prefix", "BASH_ENV=attack/x.sh bash attack/y.sh", uses=("attack/y.sh",),
                     why="BASH_ENV")
        self.refused("T7 R9 BASH_ENV export", "export BASH_ENV=attack/x.sh", why="BASH_ENV")
        self.refused("T7 R9 BASH_ENV declare", "declare -x BASH_ENV=attack/x.sh", why="BASH_ENV")
        self.refused("T7 R9 BASH_ENV env", "env BASH_ENV=attack/x.sh bash attack/y.sh", uses=("attack/y.sh",),
                     why="BASH_ENV")
        self.refused("T7 R9 aliases", "shopt -s expand_aliases", why="expand_aliases")

    def test_t7_not_run_forms_are_accepted(self):
        for i, body in enumerate(['echo ". attack/x.sh"', "# . attack/x.sh", "  # bash attack/x.sh",
                                  "cat <<'E'\n. attack/x.sh\nbash attack/x.sh\nE",
                                  "cat <<-E\n\t. attack/x.sh\n\tE",
                                  "case $k in bash) echo b ;; sh|source) echo s ;; (.) echo d ;; esac",
                                  "[[ -f . ]] && echo dot", "[ -f . ] && echo dot", "find . -name x > /dev/null",
                                  "cd . && pwd", 'for f in a.sh b.sh; do echo "$f"; done', "f() { echo hi; }; f",
                                  'c=(bash attack/x.sh); echo "${c[0]}"', "grep -c . attack/x.sh", "echo $((1 + 2))",
                                  "x=$(echo . attack/x.sh)", "printf '%s\\n' source", "test -x attack/x.sh",
                                  "command -v bash > /dev/null", "type bash > /dev/null", "trap 'echo bye' EXIT",
                                  "while read -r l; do echo \"$l\"; done < attack/x.sh", "echo a \\\n  b",
                                  "if [ -n \"$x\" ]; then echo y; elif true; then echo z; else echo w; fi",
                                  "echo 'it''s'; echo \"a 'b' c\"", "sleep 0", "{ echo a; } > /dev/null"]):
            self.accepted("T7 C-%d not a run form" % i, body, deferred=0)

    def test_t7_unreadable_text_is_refused(self):
        for i, body in enumerate(["echo 'abc", "cat <<'E'\nnever closed", "x=$(echo hi", 'echo "abc']):
            self.refused("T7 U-%d unreadable" % i, body, why="cannot read")

    def test_t7_b02_stricter_text_checks(self):
        ref, var = ("shift=auto",), "shift"
        self.refused("T7 B02 append", 'icount=shift=auto\nicount+=",align=on"', refs=ref, var=var, why="icount+=")
        self.refused("T7 B02 double dash", "qemu-system-x86_64 --icount shift=7,align=on", refs=ref, var=var,
                     why="differs from every icount-ref")
        self.refused("T7 B02 readconfig", "qemu-system-x86_64 -readconfig q.cfg", why="readconfig")
        self.refused("T7 B02 readconfig 2", "qemu-system-x86_64 --readconfig=q.cfg", why="readconfig")
        self.accepted("T7 B02 double dash var only", "qemu-system-x86_64 --icount shift=7 > /dev/null || true",
                      refs=ref, var=var)


class T7RealScripts(unittest.TestCase):
    """Added with item 1 (no red claim): the reader on the repository's own committed shell scripts, read only."""

    @staticmethod
    def blockcheck():
        spec = importlib.util.spec_from_file_location("blockcheck_p01b", os.path.join(ROOT, "tools", "loop",
                                                                                      "blockcheck.py"))
        bc = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(bc)
        return bc

    def test_t7_every_committed_shell_script_is_readable(self):
        bc = self.blockcheck()
        out = subprocess.run(["git", "-C", ROOT, "ls-files", "-z", "--", "*.sh", "tools/loop/post-commit"],
                             env=clean_env(os.environ.get("HOME", "")), capture_output=True, check=True,
                             timeout=60).stdout
        files = [f for f in out.decode().split("\0") if f]
        self.assertGreaterEqual(len(files), 70, "T7 real scripts: only %d files listed" % len(files))
        bad = []
        for f in files:
            with open(os.path.join(ROOT, f), encoding="utf-8", errors="replace") as fh:
                try:
                    bc.ShellText(fh.read()).parse()
                except bc.Unreadable as e:
                    bad.append("%s line %d: %s" % (f, e.line, e.what))
        self.assertEqual(bad, [], "T7 real scripts: the reader can't read committed scripts")

    def test_t7_block_1d_as_committed_matches_plan_1c(self):
        bc = self.blockcheck()
        with open(os.path.join(ROOT, "docs/evidence/S-01/part1d/block-1d.sh"), encoding="utf-8") as f:
            text = f.read()
        r = bc.Runs("block", {bc.path_key("docs/evidence/S-01/part1d/s01-rr-1d.sh")})
        r.scan(text)
        self.assertEqual([l for s, l, _ in r.out if s == "REFUSED"], [38], "T7 block-1d: %r" % r.out)
        self.assertIn("~/qnx800/qnxsdp-env.sh", [t for s, _, t in r.out if s == "REFUSED"][0])
        self.assertEqual([l for s, l, _ in r.out if s == "deferred"], [41, 42, 43, 44, 45, 46], "T7 block-1d: %r" % r.out)


class T8RunTime(unittest.TestCase):
    def setUp(self):
        self.lab = Lab("t8-runtime")
        self.lab.file("attack/x.sh", "#!/bin/bash\necho P01B_X_RAN\n", 0o755)
        self.lab.file("attack/y.sh", "#!/bin/bash\necho P01B_Y_RAN\n", 0o755)
        self.lab.file("attack/x.py", "print('P01B_XPY_RAN')\n")
        self.n = 0

    def run_body(self, body, uses=()):
        self.n += 1
        return self.lab.run(self.lab.block(body, name="r%02d.sh" % self.n, uses=uses))

    def refused_at_run_time(self, tag, body, marker, uses=()):
        r = self.run_body(body, uses)
        out = r.stdout + r.stderr
        self.assertNotIn(marker, out, "%s: the undeclared file ran:\n%s" % (tag, out))
        self.assertIn("blockcheck: PASS", r.stdout, "%s: refused by the text check, not at run time:\n%s" % (tag, out))
        self.assertIn("REFUSED at run time", r.stdout, "%s: no run-time refusal:\n%s" % (tag, out))
        self.assertEqual(r.returncode, 1, "%s: exit %d" % (tag, r.returncode))

    def runs(self, tag, body, marker, uses=()):
        r = self.run_body(body, uses)
        out = r.stdout + r.stderr
        self.assertEqual(r.returncode, 0, "%s: exit %d:\n%s" % (tag, r.returncode, out))
        self.assertIn(marker, r.stdout, "%s: did not run:\n%s" % (tag, out))

    def test_t8_variable_shell_file(self):
        self.refused_at_run_time("T8 undeclared", 'p=attack/x.sh\nbash "$p"', "P01B_X_RAN")
        self.runs("T8 declared", 'p=attack/x.sh\nbash "$p"', "P01B_X_RAN", uses=("attack/x.sh",))

    def test_t8_hash_checked_copy_runs_and_a_changed_copy_is_refused(self):
        sha = sha256(self.lab.path("attack/x.sh"))
        copy = 'c="$HOME/copy.sh"\ncp attack/x.sh "$c"\n[ "$(sha256sum "$c" | cut -d" " -f1)" = %s ] || exit 9\n' % sha
        self.runs("T8 copy", copy + 'bash "$c"', "P01B_X_RAN", uses=("attack/x.sh",))
        self.refused_at_run_time("T8 changed copy", copy + 'echo "echo P01B_CHANGED_COPY_RAN" >> "$c"\nbash "$c"',
                                 "P01B_CHANGED_COPY_RAN", uses=("attack/x.sh",))

    def test_t8_python_and_direct_runs_by_variable(self):
        # P-01c scope 1 (R258 Q1): a command word must resolve to a path, and a resolved literal operand is checked in
        # the text; the bodies changed so the text check still defers and these run-time checks are reached. The
        # assertions are unchanged.
        self.refused_at_run_time("T8 python", 'py=/usr/bin/python3\np=attack/x.py\n"$py" "$p"', "P01B_XPY_RAN")
        self.refused_at_run_time("T8 direct", 's="$PWD/attack/x.sh"\n"$s"', "P01B_X_RAN")
        self.runs("T8 python declared", 'py=/usr/bin/python3\n"$py" attack/x.py', "P01B_XPY_RAN", uses=("attack/x.py",))

    def test_t8_bash_env_at_run_time(self):
        self.refused_at_run_time("T8 BASH_ENV", 'n=BASH\ne="${n}_ENV=attack/x.sh"\nenv "$e" bash attack/y.sh',
                                 "P01B_X_RAN", uses=("attack/y.sh",))

    def test_t8_inline_code_is_not_followed_but_its_children_are(self):
        self.refused_at_run_time("T8 child of inline code",
                                 "python3 -c 'import subprocess; subprocess.run([\"bash\", \"attack/x.sh\"])'",
                                 "P01B_X_RAN")

    def test_t8_system_scripts_run(self):
        self.runs("T8 system script", "/usr/bin/zcat --version > /dev/null && echo P01B_ZCAT_OK", "P01B_ZCAT_OK")
        self.runs("T8 system script by variable", 'z=/usr/bin/zcat\n"$z" --version > /dev/null && echo P01B_ZCAT_OK',
                  "P01B_ZCAT_OK")


if __name__ == "__main__":
    unittest.main()
