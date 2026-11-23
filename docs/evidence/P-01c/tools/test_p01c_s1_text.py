"""P-01c scope 1 (B1 + A2, R242, R243), the text check: a command word that is not literal (plan 1b, R8), the builtins
of plan 1a, and the forms found while listing them (F6). All `run-block.sh --check-only`: nothing runs.

C1a/C1b: Codex's B1 blocks (a command word computed with printf) must be REFUSED; 1887d2d defers them and passes.
C9: the other forms that must be refused (each passes at 1887d2d), and controls that must still pass.
C10: the S-01 block's 29 deferred forms (plan 1c) keep the results the plan predicted.
"""

import os
import re
import unittest

from p01ckit import EVAL, ROOT, SOURCE, Lab, blockcheck, sha256

COUNT = re.compile(r"run forms: (\d+) checked, (\d+) deferred to run time")


class C1C9Text(unittest.TestCase):
    def setUp(self):
        self.lab = Lab("c1-text")
        self.lab.file("attack/x.sh", "#!/bin/bash\necho P01C_X_RAN\n", 0o755)
        self.lab.payload("P01C_PAYLOAD_RAN")
        self.n = 0

    def check(self, body, uses=(), env=None):
        self.n += 1
        b = self.lab.block(body, name="t%03d.sh" % self.n, uses=uses)
        return self.lab.run("--check-only", b, env=env)

    def refused(self, tag, body, why=None, uses=(), env=None):
        with self.subTest(tag):
            r = self.check(body, uses, env)
            msg = "%s: accepted, must be refused\n-- body:\n%s\n-- output:\n%s" % (tag, body, r.stdout + r.stderr)
            self.assertEqual(r.returncode, 1, msg)
            self.assertIn("blockcheck: REFUSED", r.stdout, msg)
            if why:
                self.assertIn(why, r.stdout.split("blockcheck: REFUSED")[0], msg)

    def accepted(self, tag, body, uses=(), deferred=None, env=None):
        with self.subTest(tag):
            r = self.check(body, uses, env)
            msg = "%s: refused, must pass\n-- body:\n%s\n-- output:\n%s" % (tag, body, r.stdout + r.stderr)
            self.assertEqual(r.returncode, 0, msg)
            if deferred is not None:
                m = COUNT.search(r.stdout)
                self.assertTrue(m and int(m.group(2)) == deferred, msg)

    def test_c1a_c1b_codex_computed_command_words_are_refused(self):
        self.refused("C1a B1 source", "cmd=$(printf '%%s%%s' %s %s)\n\"$cmd\" \"$PWD/attack/payload.sh\""
                     % (SOURCE[:2], SOURCE[2:]), why="block line 5")
        self.refused("C1b B1 eval", "cmd=$(printf '%%s%%s' %s %s)\n\"$cmd\" 'echo P01C_EVAL_RAN'"
                     % (EVAL[:2], EVAL[2:]), why="block line 5")
        self.refused("C1 A2 shell", "cmd=$(printf '%s%s' ba sh)\n\"$cmd\" -c 'echo P01C_INLINE_RAN'", why="block line 5")

    def test_c9_command_words_that_could_be_a_builtin_are_refused(self):
        self.refused("C9 never assigned", '"$v" a b')
        self.refused("C9 a bare name", "c=bash\n\"$c\" attack/x.sh")
        self.refused("C9 a name from read", "c=/usr/bin/true\nread -r c < /dev/null\n\"$c\"")
        self.refused("C9 a name from for", "for c in /usr/bin/true; do \"$c\"; done")
        self.refused("C9 an unknown last part", "c=\"$(printf %s /usr/bin/true)\"\n\"$c\"")
        self.refused("C9 a command substitution", '"$(echo /usr/bin/true)"')
        self.refused("C9 an unquoted word", "c=/usr/bin/true\n$c")
        self.refused("C9 positional", 'f() { "$@"; }\nf /usr/bin/true')
        self.refused("C9 ansi-c", "$'\\x65v\\x61l' 'echo hi'")
        self.refused("C9 brace", "{%s,x}%s true" % (EVAL[:2], EVAL[2:]))
        self.refused("C9 glob", "%s?%s attack/x.sh" % (SOURCE[:2], SOURCE[3:]))
        self.refused("C9 set in the environment", "P01C_ENVCMD=/usr/bin/true\n\"$P01C_ENVCMD\"",
                     env=dict(self.lab.s.env, P01C_ENVCMD="/usr/bin/true"))
        self.refused("C9 an empty array before a source", "a=()\n\"${a[@]}\" %s attack/x.sh" % SOURCE,
                     why="attack/x.sh")
        self.refused("C9 a resolved shell with inline code", "c=/bin/bash\n\"$c\" -c 'echo hi'", why="-c")
        self.refused("C9 a resolved Python module", "c=/usr/bin/python3\n\"$c\" -m json.tool")
        self.refused("C9 a resolved undeclared file", "c=/bin/bash\n\"$c\" attack/x.sh", why="attack/x.sh")

    def test_c9_builtins_and_forms_that_run_text_are_refused(self):
        self.refused("C9 arithmetic", "(( $(%s attack/x.sh; echo 1) ))" % SOURCE, why="attack/x.sh")
        self.refused("C9 arithmetic expansion", "echo $(( $(. attack/x.sh) + 1 ))", why="attack/x.sh")
        self.refused("C9 for arithmetic", "for (( i = $(. attack/x.sh); i < 1; i++ )); do :; done", why="attack/x.sh")
        self.refused("C9 trap action", "trap '. attack/x.sh' EXIT", why="attack/x.sh")
        self.refused("C9 trap variable", "t=x\ntrap \"$t\" EXIT", why="trap")
        self.refused("C9 compgen -C", "compgen -C 'true' x", why="compgen")
        self.refused("C9 complete -C", "complete -C 'true' x", why="complete")
        self.refused("C9 mapfile -C", "mapfile -C true -c 1 v < /dev/null", why="mapfile")
        self.refused("C9 readarray -C", "readarray -C true v < /dev/null", why="readarray")
        self.refused("C9 enable", "enable -n echo", why="enable")
        self.refused("C9 fc", "fc -l", why="fc")
        self.refused("C9 bind -x", "bind -x '\"\\C-x\": true'", why="bind")
        self.refused("C9 rbash -c", "rbash -c 'echo hi'", why="-c")
        self.refused("C9 rbash path -c", "/usr/bin/rbash -c 'echo hi'", why="-c")
        self.refused("C9 python code by variable", "code='print(1)'\npython3 -c \"$code\"", why="-c")

    def test_c9_controls_still_pass(self):
        self.accepted("C9 arithmetic", "(( 1 + 2 ))\necho $(( $(echo 1) + 1 ))", deferred=0)
        self.accepted("C9 trap", "trap 'echo bye' EXIT", deferred=0)
        self.accepted("C9 test", "[ -f . ] && echo dot", deferred=0)
        self.accepted("C9 a system path", "c=/usr/bin/true\n\"$c\"", deferred=0)
        self.accepted("C9 an array", "a=(/usr/bin/true x)\n\"${a[@]}\"", deferred=0)
        self.accepted("C9 a path with an unknown start", "c=\"$PWD/attack/x.sh\"\n\"$c\"", deferred=1)
        self.accepted("C9 a resolved Python", "PY=/usr/bin/python3\n\"$PY\" -I -c 'print(1)'", deferred=0)
        self.accepted("C9 a resolved declared file", "c=/bin/bash\n\"$c\" attack/x.sh", uses=("attack/x.sh",),
                      deferred=0)
        self.accepted("C9 a resolved shell, file by a variable", "c=/bin/bash\np=attack/x.sh\n\"$c\" \"$p\"",
                      deferred=1)
        self.accepted("C9 a function", "f() { echo hi; }\nf", deferred=0)
        self.accepted("C9 not set in the environment", "P01C_ENVCMD=/usr/bin/true\n\"$P01C_ENVCMD\"", deferred=0)


class C10DeferredForms(unittest.TestCase):
    """The 29 deferred forms of the S-01 block (plan 1c): no new refusal but row 23 without its uses line."""

    S01 = "docs/evidence/S-01/part1d/s01-rr-1d.sh"
    BLOCK = "docs/evidence/S-01/part1d/block-1d.sh"
    # plan 1c's "after" column: s01-rr-1d.sh line -> statuses of the forms the reader finds there, in order
    WANT = {118: ["ok"], 171: ["deferred"], 173: ["deferred"], 184: ["deferred"], 203: ["deferred"], 209: ["ok"],
            306: ["deferred"], 311: ["deferred"], 350: ["deferred"], 387: ["ok", "ok"], 391: ["ok"], 404: ["ok"],
            406: ["ok"], 409: ["ok"], 414: ["ok"], 517: ["ok"], 530: ["ok"], 532: ["ok"], 574: ["ok"], 581: ["deferred"],
            583: ["ok"], 592: ["ok"], 611: ["ok"], 616: ["ok"]}

    def runs(self, declared):
        bc = blockcheck()
        with open(os.path.join(ROOT, self.S01), encoding="utf-8") as f:
            r = bc.Runs("uses", {bc.path_key(p) for p in declared})
            r.scan(f.read())
        got = {}
        for status, line, _text in r.out:
            got.setdefault(line, []).append(status)
        return got, r.out

    def test_c10_the_s01_forms_keep_their_results(self):
        got, out = self.runs({self.S01, "host/serial_dump.py"})
        lines = ["%d %s %s" % (l, s, t) for s, l, t in out]
        os.makedirs(os.path.join(ROOT, "build", "p01c"), exist_ok=True)
        with open(os.path.join(ROOT, "build", "p01c", "deferred-s01.txt"), "w") as f:
            f.write("\n".join(lines) + "\n")
        self.assertEqual(got, self.WANT, "C10: s01-rr-1d.sh's forms differ from plan 1c:\n" + "\n".join(lines))
        got, out = self.runs({self.S01})
        self.assertEqual(got.get(616), ["REFUSED"], "C10: host/serial_dump.py undeclared was not refused at 616")
        self.assertEqual([l for l, s in got.items() if "REFUSED" in s], [616], "C10: other refusals: %r" % out)

    def test_c10_the_block_keeps_its_results(self):
        bc = blockcheck()
        with open(os.path.join(ROOT, self.BLOCK), encoding="utf-8") as f:
            r = bc.Runs("block", {bc.path_key(self.S01)})
            r.scan(f.read())
        self.assertEqual([l for s, l, _ in r.out if s == "REFUSED"], [38], "C10 block-1d: %r" % r.out)
        self.assertEqual([l for s, l, _ in r.out if s == "deferred"], [41, 42, 43, 44, 45, 46], "C10 block-1d: %r"
                         % r.out)
        self.assertEqual(sha256(os.path.join(ROOT, self.BLOCK)),
                         "707ec1eaf7feae8de0a3eee7844b1fa623cfe84e7f5b7865eb0003a9221b0f64", "C10: block-1d changed")


if __name__ == "__main__":
    unittest.main()
