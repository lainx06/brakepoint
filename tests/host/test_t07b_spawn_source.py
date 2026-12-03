"""T-07b M2 (R328 items 3-5, R333 F1, R346; docs/evidence/T-07b/stop-3-design.md sections (b), (c) and (e)): source
guards over the QNX code M2 adds, which the host cannot run: target/runner/runner.c (F8's order and rc 8, the setter
checks), target/runner/ham_setup.c (HAM's calls and its spawn) and target/include/lab_spawn.h (the read-back). Each
guard is shown failing on a mutant of the real text (TestMutants); a mutant counts only when its search text occurs
once. Each failure message starts with the test's tag.

Runner (section (b)): F8's key and D7.2's refusal are read before the first child starts; on an F8 row HAM's /proc
entry is checked before the first child starts and its absence is rc 8; `ham_setup attach` runs after the
controller's spawn and before the F8 arm, and its failure is rc 8 (2 when the spawn checks refused it); `ham_setup
detach` runs after the run and before the restarted controller's SIGKILL, which comes before the cleanup's group kill
and reap_user; the restarted controller's gone-check comes after reap_user, and user_gone needs it.
Spawns (section (e)): in start_child and start_hog no setter is a bare statement but the lines that mutants and other
source guards pin; each function reads every attribute back with lab_spawn_readback before posix_spawn, says what it
wants for each attribute it set, and returns -3 (no spawn) when a check fails; each caller maps -3 to exit 2; main
decides the policy once and exits 2 when the image enforces one and the type setter is missing, before the first child
starts. lab_spawn.h reads back each attribute with its getter, and calls access() once, on the secpolgenerate path
(target/features/fc_secpol.c's own test), never on a simd device (R56).
ham_setup (section (c)): E3's five calls in E3's order, ham_detach_name for detach, libham by its full path, HAM's
spawn through the checked spawn with the type "ham", a start refused when /proc/ham exists, no plant device and no
signal but to its own child and the existence probe of HAM's pid."""

import os
import re
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
RUNNER = os.path.join(REPO, "target", "runner", "runner.c")
HAM_SETUP = os.path.join(REPO, "target", "runner", "ham_setup.c")
LAB_SPAWN = os.path.join(REPO, "target", "include", "lab_spawn.h")

PINNED = {  # bare setter statements other guards and mutants pin (test_runner_source, test_t07_runner_hog, m23)
    "posix_spawnattr_setpgroup(&at, 0);",
    "posix_spawnattr_setcred(&at, ctl_uid, ctl_gid);",
    "posix_spawnattr_setschedpolicy(&at, SCHED_RR);",
    "posix_spawnattr_setpgroup(&at, (pid_t)0);",
    "posix_spawnattr_setcred(&at, LAB_HOG_UID, LAB_HOG_GID);",
    "p_settypeid(NULL, &at, LAB_HOG_TYPE, 0);",
}
BARE = re.compile(r"(?m)^\s*((?:posix_spawnattr_set\w+|posix_spawn_file_actions_add\w+|p_settypeid)\(.*\);)")
WANT_CHILD = ("want.xflags = flags;", "want.pgroup = 0;", "want.uid = ctl_uid;", "want.gid = ctl_gid;",
              "want.policy = SCHED_RR;", "want.priority = CHILD_PRIO;",
              "want.type_wanted = restricted && type != NULL;",
              "want.enforced = lab_pol.enforced;")
WANT_HOG = ("hw.xflags = flags;", "hw.pgroup = 0;", "hw.uid = LAB_HOG_UID;", "hw.gid = LAB_HOG_GID;",
            "hw.sigmask = &mask;", "hw.policy = SCHED_RR;", "hw.priority = CHILD_PRIO;", "hw.type_wanted = 1;",
            "hw.enforced = lab_pol.enforced;")
GETTERS = ("posix_spawnattr_getxflags(", "posix_spawnattr_getpgroup(", "posix_spawnattr_getcred(",
           "posix_spawnattr_getsigmask(", "posix_spawnattr_getschedpolicy(", "posix_spawnattr_getschedparam(",
           "posix_spawnattr_gettypeid(")
HAM_CALLS = ("eh = f_attach(entity, 0, pid, NULL, 0);", "r = f_connect(0);",
             'ch = f_condition(eh, CONDDEATH, "death", 0);', 'ah = f_restart(ch, "restart", conf.restart_line, 0);',
             "r = f_disconnect(0);")


def read(p):
    """The file's text, or None when it does not exist (its guards then report it missing)."""
    if not os.path.exists(p):
        return None
    with open(p, encoding="utf-8") as f:
        return f.read()


def body(src, head):
    """The text of the function whose definition starts with head, to its closing brace at column 0."""
    a = src.index(head)
    return src[a:src.index("\n}\n", a) + 3]


def pos(text, needle, problems, tag, start=0):
    """The index of needle's one occurrence in text from start; -1 (and a problem) when it is not there once."""
    n = text.count(needle, start)
    if n != 1:
        problems.append("%s: %r occurs %d times" % (tag, needle, n))
        return -1
    return text.index(needle, start)


def before(problems, tag, *ps):
    """Each index in ps is found and comes before the next."""
    if any(p < 0 for p in ps):
        return
    for a, b in zip(ps, ps[1:]):
        if not a < b:
            problems.append("%s: out of order" % tag)
            return


def runner_problems(src):
    p = []
    m = src[src.index("int main(int argc, char **argv)"):]
    first_child = pos(m, "start_child(&simd_pid, simd, sargv, trace_fd, err_fd, 0, 0, NULL)", p, "R-first-child")
    # F8's key and D7.2 before anything starts
    before(p, "R-f8-key", pos(m, "rf_read_f8(scen_text, &f8, f8why, sizeof f8why) != 0", p, "R-f8-key"),
           pos(m, "rf_f8_alone(argc, argv, f8.declared)", p, "R-f8-alone"), first_child)
    if "return usage(d72f8);" not in m:
        p.append("R-f8-alone-usage: D7.2's refusal is not exit 2 through usage()")
    # HAM not running: rc 8 before anything starts
    info = pos(m, "info = open(LAB_HAM_INFO, O_RDONLY | O_CLOEXEC);", p, "R-ham-info")
    if info >= 0:
        blk = m[info:m.index("close(info);", info)]
        if "rc = 8;\n            goto report;" not in blk:
            p.append("R-ham-info-rc8: HAM not running is not rc 8 before anything starts")
    before(p, "R-ham-info-first", info, first_child)
    # the set-up after the controller's spawn, before the arm; rc 8 on failure
    ctl = pos(m, "start_child(&ctl_pid, ctl, cargv, cout_fd, cout_fd, 1, 1, LAB_CTL_TYPE)", p, "R-ctl")
    attach = pos(m, 'attach_rc = run_ham_setup("attach", label, ctl_pid, out);', p, "R-attach")
    rc8 = pos(m, "rc = attach_rc == -3 ? 2 : 8;", p, "R-attach-rc8")
    arm = pos(m, "a8.fault = SIM_FAULT_F8;", p, "R-arm")
    write = pos(m, "arm_result = write(ctl_fd, &a8, sizeof a8)", p, "R-arm-write")
    before(p, "R-attach-order", ctl, attach, rc8, arm, write)
    # after the run: detach, then the restarted controller's kill, then the cleanup's group kill and reap_user
    detach = pos(m, 'detach_rc = run_ham_setup("detach", label, -1, out);', p, "R-detach")
    kill9 = pos(m, "kill(restarted[i], SIGKILL)", p, "R-restarted-kill")
    stop = pos(m, "\nstop:\n", p, "R-stop")
    group_kill = pos(m, "killpg(ctl_pid, SIGKILL)", p, "R-group-kill")
    reap = pos(m, "user_gone = reap_user(ctl_uid);", p, "R-reap")
    gone = pos(m, "if (kill(restarted[i], 0) == -1 && errno == ESRCH) {", p, "R-restarted-gone")
    needs = pos(m, "user_gone = user_gone && restarted_gone;", p, "R-user-gone")
    before(p, "R-after-run-order", stop, detach, kill9, group_kill, reap, gone, needs)
    # every caller maps a refused spawn (-3) to exit 2
    for tag, text in (("R-rc2-simd", "rc = ssc == -3 ? 2 : 4;"), ("R-rc2-hog", "rc = hsc == -3 ? 2 : 1;"),
                      ("R-rc2-ctl", "rc = sc == -3 ? 2 : 1;")):
        pos(m, text, p, tag)
    # the policy decided once, and a missing type setter refused, before anything starts
    decide = pos(m, "lab_policy_decide(&lab_pol);", p, "R-decide")
    missing = pos(m, "if (lab_pol.enforced && p_settypeid == NULL) {\n        return usage(", p, "R-missing-setter")
    before(p, "R-decide-order", decide, missing, first_child)
    # the spawn functions
    for name, head, want, badv in (("start_child", "static int start_child(", WANT_CHILD, "bad"),
                                   ("start_hog", "static int start_hog(", WANT_HOG, "hbad")):
        b = body(src, head)
        for line in BARE.findall(b):
            if line not in PINNED:
                p.append("S-bare %s: %s" % (name, line))
        for w in want:
            if w not in b:
                p.append("S-want %s: no %s" % (name, w))
        rb = pos(b, "lab_spawn_readback(&at, &%s, &%s) != 0" % (want[0].split(".")[0], badv), p, "S-readback " + name)
        refuse = pos(b, "if (%s != NULL) {" % badv, p, "S-refuse " + name)
        ret3 = pos(b, "return -3;", p, "S-readback-order " + name)
        spawn = pos(b, "r = posix_spawn(pid, path, &fa, &at, argv, environ);", p, "S-spawn " + name)
        before(p, "S-readback-order " + name, rb, refuse, ret3, spawn)
        last_setter = max(b.rfind("posix_spawnattr_set"), b.rfind("p_settypeid(NULL"))
        before(p, "S-readback-last " + name, last_setter, rb)
        if "settypeid_missing" not in b or "lab_pol.enforced" not in b:
            p.append("S-enforced-missing %s: no refusal of a missing type setter under an enforced policy" % name)
    return p


def lab_spawn_problems(src):
    p = []
    rb = body(src, "static inline int lab_spawn_readback(")
    for g in GETTERS:
        if g not in rb:
            p.append("L-getter: no %s" % g)
    if len(re.findall(r"\b(access|stat|lstat|fstat)\(", src)) != 1 or \
            "access(LAB_SECPOL_GENERATE, F_OK)" not in src:
        p.append("L-access: access()/stat() other than the one secpolgenerate test")
    if '#define LAB_SECPOL_GENERATE "/dev/secpolgenerate/policy"' not in src:
        p.append("L-generate-path")
    if "p->enforced = p->libsecpol && !p->generate && p->open_ok;" not in src:
        p.append("L-enforced: the decision is not libsecpol, no secpolgenerate and a policy handle")
    return p


def ham_setup_problems(src):
    p = []
    att = body(src, "static int verb_attach(")
    ps = [pos(att, c, p, "H-call") for c in HAM_CALLS]
    before(p, "H-call-order", *ps)
    det = body(src, "static int verb_detach(")
    pos(det, "r = f_detach(0, entity, 0);", p, "H-detach")
    if '#define HAM_DIR "/data/crashlab/ham"' not in src or '#define LIBHAM HAM_DIR "/libham.so.2"' not in src:
        p.append("H-libham-path: libham is not loaded by its full path")
    if src.count("dlopen(LIBHAM, RTLD_NOW)") != 2 or len(re.findall(r"dlopen\(", src)) != 3:
        p.append("H-dlopen: libham by its full path in attach and detach, libsecpol once")
    st = body(src, "static int verb_start(")
    before(p, "H-start-order", pos(st, 'if (access("/proc/ham", F_OK) == 0) {', p, "H-already"),
           pos(st, "lab_policy_decide(&pol);", p, "H-decide"),
           pos(st, "sc = spawn_checked(&starter, HAM_BIN, hargv, environ, fd, HAM_TYPE, &pol, settype);", p,
               "H-ham-spawn"))
    if '#define HAM_TYPE "ham"' not in src:
        p.append("H-type: HAM's type tag is not ham")
    sc = body(src, "static int spawn_checked(")
    before(p, "H-spawn-checks", pos(sc, "lab_spawn_readback(&at, &want, &bad) != 0", p, "H-readback"),
           pos(sc, "return -3;", p, "H-refuse"), pos(sc, "r = posix_spawn(pid, path, &fa, &at, argv, envp);", p,
                                                      "H-spawn"))
    if "/dev/sim" in src or "sim_ctl.h" in src or "sim_motor.h" in src:
        p.append("H-plant: ham_setup names a plant device")
    kills = re.findall(r"\bkill\(([^()]*)\)", src)
    if sorted(kills) != sorted(["pid, SIGKILL", "hp, 0"]) or "killpg(" in src or "sigqueue(" in src:
        p.append("H-signals: %s" % kills)
    return p


def all_problems(runner, ham_setup, lab_spawn):
    p = []
    for tag, text, check in (("R", runner, runner_problems), ("H", ham_setup, ham_setup_problems),
                             ("L", lab_spawn, lab_spawn_problems)):
        p += ["%s-missing: the file does not exist" % tag] if text is None else check(text)
    return p


def swap(text, a, b):
    """text with block a and the block b that follows it exchanged (a mutant of their order)."""
    assert text.count(a + b) == 1, (a, b)
    return text.replace(a + b, b + a)


# (tag the problem must start with, file, mutant: (old, new) replaced once, or a function of the text)
ATTACH_BLK = ('        attach_rc = run_ham_setup("attach", label, ctl_pid, out);\n        if (attach_rc != 0) {\n'
              '            rc = attach_rc == -3 ? 2 : 8;   /* 8: HAM\'s set-up failed, no arm */\n'
              '            goto stop;\n        }\n')
MUTANTS = (
    ("R-f8-alone", "runner", ("rf_f8_alone(argc, argv, f8.declared)", "NULL")),
    ("R-f8-key", "runner", ("rf_read_f8(scen_text, &f8, f8why, sizeof f8why) != 0", "0")),
    ("R-ham-info-rc8", "runner", ("            rc = 8;\n            goto report;", "            rc = 1;\n"
                                  "            goto report;")),
    ("R-attach-rc8", "runner", ("rc = attach_rc == -3 ? 2 : 8;", "rc = attach_rc == -3 ? 2 : 1;")),
    ("R-attach-order", "runner", lambda t: t.replace(ATTACH_BLK, "", 1).replace(
        "        if (arm_result != EOK) {\n            rc = 5;\n            goto stop;\n        }\n"
        "    }\n    if (is_f4) {",
        "        if (arm_result != EOK) {\n            rc = 5;\n            goto stop;\n        }\n" + ATTACH_BLK +
        "    }\n    if (is_f4) {", 1)),
    ("R-after-run-order", "runner", lambda t: swap(
        t, '        detach_rc = run_ham_setup("detach", label, -1, out);\n',
        "        nlaunch1 = launch_list(hc.launch_records, launch1, LAUNCH_MAX);\n").replace(
        "            restarted_killed = kill(restarted[i], SIGKILL) == 0 && restarted_killed;\n        }\n",
        "            restarted_killed = 1;\n        }\n", 1).replace(
        "        restarted_gone = 1;   /* T-07b:", "        for (int i = 0; i < nrestarted; i++) {\n"
        "            restarted_killed = kill(restarted[i], SIGKILL) == 0 && restarted_killed;\n        }\n"
        "        restarted_gone = 1;   /* T-07b:", 1)),
    ("R-user-gone", "runner", ("user_gone = user_gone && restarted_gone;", "user_gone = user_gone;")),
    ("R-rc2-ctl", "runner", ("rc = sc == -3 ? 2 : 1;", "rc = 1;")),
    ("R-rc2-hog", "runner", ("rc = hsc == -3 ? 2 : 1;", "rc = 1;")),
    ("R-rc2-simd", "runner", ("rc = ssc == -3 ? 2 : 4;", "rc = 4;")),
    ("R-missing-setter", "runner", ("if (lab_pol.enforced && p_settypeid == NULL) {",
                                    "if (lab_pol.enforced && p_settypeid == NULL && 0) {")),
    ("S-bare start_child", "runner", ("    if (posix_spawnattr_setschedparam(&at, &sp) != 0 && bad == NULL) {   "
                                      "/* T-07b (R333 F1) */\n        bad = \"schedparam\";\n    }\n",
                                      "    posix_spawnattr_setschedparam(&at, &sp);\n")),
    ("S-bare start_hog", "runner", ('        posix_spawn_file_actions_adddup2(&fa, out_fd, 2) != 0) {\n'
                                    '        hbad = "file_actions";\n    }\n',
                                    '        0) {\n        hbad = "file_actions";\n    }\n'
                                    '    posix_spawn_file_actions_adddup2(&fa, out_fd, 2);\n')),
    ("S-want start_hog", "runner", ("    hw.sigmask = &mask;\n", "")),
    ("S-readback start_child", "runner", ("lab_spawn_readback(&at, &want, &bad) != 0", "0")),
    ("S-readback-order start_hog", "runner", ("        errno = EINVAL;\n        return -3;\n    }\n"
                                              "    r = posix_spawn(",
                                              "        errno = EINVAL;\n    }\n    r = posix_spawn(")),
    ("S-enforced-missing start_child", "runner", ('        bad = "settypeid_missing";', "        bad = NULL;")),
    ("L-getter", "lab_spawn", ("posix_spawnattr_getcred(at, &uid, &gid) != 0 || ", "")),
    ("L-access", "lab_spawn", ("    memset(p, 0, sizeof *p);\n",
                               "    memset(p, 0, sizeof *p);\n    (void)access(\"/dev/sim/ctl\", F_OK);\n")),
    ("L-enforced", "lab_spawn", ("p->enforced = p->libsecpol && !p->generate && p->open_ok;",
                                 "p->enforced = p->libsecpol && p->open_ok;")),
    ("H-call-order", "ham_setup", lambda t: swap(
        t, "    errno = 0;\n    eh = f_attach(entity, 0, pid, NULL, 0);\n    call_line(\"ham_attach\", eh != NULL);\n"
           "    ok = ok && eh != NULL;\n",
        "    errno = 0;\n    r = f_connect(0);\n    call_line(\"ham_connect\", r == 0);\n    ok = ok && r == 0;\n")),
    ("H-call", "ham_setup", ('ah = f_restart(ch, "restart", conf.restart_line, 0);',
                             'ah = f_restart(ch, "restart", conf.restart_line, 1);')),
    ("H-detach", "ham_setup", ("r = f_detach(0, entity, 0);", "r = 0;")),
    ("H-dlopen", "ham_setup", ("    void *lib = dlopen(LIBHAM, RTLD_NOW);\n    detach_name_fn",
                               "    void *lib = dlopen(\"libham.so.2\", RTLD_NOW);\n    detach_name_fn")),
    ("H-already", "ham_setup", ('if (access("/proc/ham", F_OK) == 0) {', 'if (0) {')),
    ("H-start-order", "ham_setup", lambda t: swap(
        t, "    lab_policy_decide(&pol);\n", "    sp_lib = dlopen(\"libsecpol.so.1\", RTLD_NOW);\n").replace(
        "    lab_policy_decide(&pol);\n    if (sp_lib != NULL) {", "    if (sp_lib != NULL) {", 1).replace(
        "            close(fd);\n            if (sc == -3) {",
        "            close(fd);\n            lab_policy_decide(&pol);\n            if (sc == -3) {", 1)),
    ("H-ham-spawn", "ham_setup", ("fd, HAM_TYPE, &pol, settype);", "fd, NULL, &pol, settype);")),
    ("H-refuse", "ham_setup", ("        posix_spawnattr_destroy(&at);\n        return -3;\n",
                               "        posix_spawnattr_destroy(&at);\n")),
    ("H-plant", "ham_setup", ('#include "sim_sha256.h"\n', '#include "sim_sha256.h"\n#include "sim_motor.h"\n')),
    ("H-signals", "ham_setup", ("    printf(\"HAMSTOP rc=%d ham_gone=%d\\n\", crc, gone);\n",
                                "    kill(hp, SIGKILL);\n    printf(\"HAMSTOP rc=%d ham_gone=%d\\n\", crc, gone);\n")),
)


class TestRealSource(unittest.TestCase):
    def test_no_problems(self):
        self.assertEqual(all_problems(read(RUNNER), read(HAM_SETUP), read(LAB_SPAWN)), [], "SG-real")


class TestMutants(unittest.TestCase):
    def test_each_guard_fails_on_its_mutant(self):
        texts = {"runner": read(RUNNER), "ham_setup": read(HAM_SETUP), "lab_spawn": read(LAB_SPAWN)}
        for tag, which, mut in MUTANTS:
            with self.subTest(mutant=tag):
                self.assertIsNotNone(texts[which], "SG-mutant-file %s: %s does not exist" % (tag, which))
                t = dict(texts)
                if callable(mut):
                    t[which] = mut(texts[which])
                else:
                    old, new = mut
                    self.assertEqual(texts[which].count(old), 1, "SG-mutant-anchor %s" % tag)
                    t[which] = texts[which].replace(old, new)
                self.assertNotEqual(t[which], texts[which], "SG-mutant-unchanged %s" % tag)
                probs = all_problems(t["runner"], t["ham_setup"], t["lab_spawn"])
                self.assertTrue(any(p.startswith(tag) for p in probs), "SG-mutant-missed %s: %s" % (tag, probs))

    def test_every_guard_tag_has_a_mutant(self):
        tags = {m[0].split(" ")[0] for m in MUTANTS}
        for need in ("R-f8-alone", "R-f8-key", "R-ham-info-rc8", "R-attach-rc8", "R-attach-order", "R-after-run-order",
                     "R-user-gone", "R-rc2-ctl", "R-rc2-hog", "R-rc2-simd", "R-missing-setter", "S-bare", "S-want",
                     "S-readback", "S-readback-order", "S-enforced-missing", "L-getter", "L-access", "L-enforced",
                     "H-call-order", "H-call", "H-detach", "H-dlopen", "H-already", "H-start-order", "H-ham-spawn",
                     "H-refuse",
                     "H-plant", "H-signals"):
            self.assertIn(need, tags, "SG-mutant-list %s" % need)


if __name__ == "__main__":
    unittest.main()
