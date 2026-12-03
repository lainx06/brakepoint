"""T-07b M3 (R332 Q-L1 (a), R334, R346; docs/evidence/T-07b/stop-3-design.md section (c)): source guards over
target/runner/ham_launch.c, HAM's -s program (QNX code the host cannot run). Each guard is shown failing on a mutant
of the real text (a mutant counts only when its search text occurs once). Each failure message starts with the test's
tag.
- Order: the configuration read and parsed, the arguments checked, the record opened, the policy handle opened, the
  type it started with read, then setgid, setuid, the transition to "ctl", the type read back, the ids read back, the
  record's line, and execv last.
- Refusals: a configuration that does not parse, arguments other than exactly the restart line, a record that cannot be
  opened, a failed setgid, setuid or transition, a type other than default__ctl, ids other than ctl_user's or a uid of
  0: each ends the program with exit 2 before execv.
- The record: O_CREAT | O_EXCL | O_CLOEXEC; its line starts "HAMLAUNCH pid=" and holds its keys in the design's order.
- Nothing else: no kill, no plant device, no fork or spawn; it execs only conf.restart_line."""

import os
import re
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
LAUNCH = os.path.join(REPO, "target", "runner", "ham_launch.c")
ORDER = (
    ("L-conf", "if (ham_conf_parse(text, n, &conf, why_conf, sizeof why_conf) != 0) {\n        return 2;\n    }"),
    ("L-args", "if (argc != 2 || strcmp(argv[1], conf.restart_line) != 0) {\n        why = \"args\";"),
    ("L-record", "fd = open(path, O_WRONLY | O_CREAT | O_EXCL | O_CLOEXEC, 0644);\n    if (fd < 0) {\n        return 2;"),
    ("L-handle", "h = p_open(NULL, SECPOL_USE_AS_DEFAULT);\n    if (h == NULL) {\n        why = \"secpol_open\";"),
    ("L-type0", "name = p_name(h, p_id());\n    if (name != NULL) {\n        type0 = name;"),
    ("L-setgid", "g_rc = setgid(want_gid);"),
    ("L-setgid-refuse", "if (g_rc != 0) {\n        why = \"setgid\";\n        goto done;"),
    ("L-setuid", "u_rc = setuid(want_uid);"),
    ("L-setuid-refuse", "if (u_rc != 0) {\n        why = \"setuid\";\n        goto done;"),
    ("L-transition", "t_rc = p_tr(NULL, LAUNCH_TAG, 0);"),
    ("L-transition-refuse", "if (t_rc != 0) {\n        why = \"transition\";\n        goto done;"),
    ("L-type", "if (strcmp(type, LAUNCH_TYPE) != 0) {\n        why = \"type\";\n        goto done;"),
    ("L-ids", "if (getuid() != want_uid || geteuid() != want_uid || getgid() != want_gid || getegid() != want_gid ||\n"
              "        getuid() == 0 || geteuid() == 0) {\n        why = \"ids\";\n        goto done;"),
    ("L-line", "put(\"HAMLAUNCH pid=%d ppid=%d mono_ns=%llu type0=%s\""),
    ("L-refused-exit", "if (why != NULL) {\n        return 2;\n    }"),
    ("L-exec", "execv(conf.restart_line, nargv);"),
)
KEYS = ("pid=", "ppid=", "mono_ns=", "type0=", '"setgid"', '"setuid"', '"transition"', " type=", " uid=", " euid=",
        " gid=", " egid=", " pgid=", " sid=", " result=")


def read():
    if not os.path.exists(LAUNCH):
        return None
    with open(LAUNCH, encoding="utf-8") as f:
        return f.read()


def code(src):
    """src without its comments (/* */ and //), so the counts below see code only."""
    return re.sub(r"//[^\n]*", "", re.sub(r"(?s)/\*.*?\*/", "", src))


def problems(src):
    if src is None:
        return ["L-missing: target/runner/ham_launch.c does not exist"]
    p, at = [], []
    c = code(src)
    for tag, text in ORDER:
        n = src.count(text)
        if n != 1:
            p.append("%s: %r occurs %d times" % (tag, text[:50], n))
            at.append(None)
        else:
            at.append(src.index(text))
    found = [(t, a) for (t, _), a in zip(ORDER, at) if a is not None]
    for (t1, a1), (t2, a2) in zip(found, found[1:]):
        if not a1 < a2:
            p.append("L-order: %s comes after %s" % (t1, t2))
    done = src.find("\ndone:\n")
    line = src[done:src.find("(void)!write(fd, rec, strlen(rec));", done)] if done >= 0 else ""
    ks = [line.find(k) for k in KEYS]
    if -1 in ks or ks != sorted(ks):
        p.append("L-keys: the record's keys are not all there in the design's order")
    if re.search(r"\b(kill|killpg|fork|vfork|posix_spawn\w*|spawn\w*|system|popen)\(", c):
        p.append("L-nothing-else: a signal, fork or spawn")
    if "/dev/sim" in c or "sim_" in c:
        p.append("L-plant: a plant device")
    if len(re.findall(r"\bexec\w*\(", c)) != 1:
        p.append("L-exec-once: more than one exec")
    if len(re.findall(r"(?<![\w])open\(", c)) != 1:
        p.append("L-open-once: the record is the one open")
    return p


MUTANTS = (
    ("L-order", lambda t: t.replace("    g_reached = 1;\n    errno = 0;\n    g_rc = setgid(want_gid);\n",
                                    "    g_reached = 1;\n    errno = 0;\n", 1).replace(
        "    t_reached = 1;\n", "    t_reached = 1;\n    g_rc = setgid(want_gid);\n", 1)),
    ("L-record", ("O_WRONLY | O_CREAT | O_EXCL | O_CLOEXEC", "O_WRONLY | O_CREAT | O_EXCL")),
    ("L-args", ("argc != 2 || strcmp(argv[1], conf.restart_line) != 0", "argc < 2")),
    ("L-setuid-refuse", ("        why = \"setuid\";\n        goto done;", "        why = NULL;\n        goto done;")),
    ("L-transition-refuse", ("        why = \"transition\";\n        goto done;", "        why = NULL;\n        goto done;")),
    ("L-type", ("if (strcmp(type, LAUNCH_TYPE) != 0) {", "if (0) {")),
    ("L-ids", ("        getuid() == 0 || geteuid() == 0) {", "        0) {")),
    ("L-refused-exit", ("    if (why != NULL) {\n        return 2;\n    }\n\n    /* 8.", "\n    /* 8.")),
    ("L-keys", (" type=%s uid=%d euid=%d gid=%d egid=%d", " uid=%d euid=%d gid=%d egid=%d type=%s")),
    ("L-nothing-else", ("    /* 8. the restart line, in this pid */\n",
                        "    /* 8. the restart line, in this pid */\n    (void)kill(getppid(), 0);\n")),
    ("L-exec-once", ("        execv(conf.restart_line, nargv);\n",
                     "        execv(conf.restart_line, nargv);\n        execvp(conf.restart_line, nargv);\n")),
    ("L-conf", ("if (ham_conf_parse(text, n, &conf, why_conf, sizeof why_conf) != 0) {\n        return 2;\n    }",
                "(void)ham_conf_parse(text, n, &conf, why_conf, sizeof why_conf);")),
)


class TestLaunchSource(unittest.TestCase):
    def test_real_source(self):
        self.assertEqual(problems(read()), [], "LS-real")

    def test_each_guard_fails_on_its_mutant(self):
        src = read()
        self.assertIsNotNone(src, "LS-file")
        for tag, mut in MUTANTS:
            with self.subTest(mutant=tag):
                if callable(mut):
                    t = mut(src)
                else:
                    self.assertEqual(src.count(mut[0]), 1, "LS-mutant-anchor %s" % tag)
                    t = src.replace(mut[0], mut[1])
                self.assertNotEqual(t, src, "LS-mutant-unchanged %s" % tag)
                probs = problems(t)
                self.assertTrue(any(p.startswith(tag) for p in probs), "LS-mutant-missed %s: %s" % (tag, probs))


if __name__ == "__main__":
    unittest.main()
