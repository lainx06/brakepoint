"""T-13a R418 item 2: `brakepoint export` (a reproducible archive of the run and the checker's outputs)."""
import contextlib
import hashlib
import io
import os
import sys
import tarfile
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
import t13a_common as C  # noqa: E402


def quiet(fn, *a, **k):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        r = fn(*a, **k)
    return r, out.getvalue(), err.getvalue()


def sha(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def manifest_problems(path):
    """The manifest's lines whose hash is not its file's, the archive's files it does not list, and its order."""
    with tarfile.open(path) as t:
        names = t.getnames()
        man = [n for n in names if n.endswith("/MANIFEST.sha256")]
        if len(man) != 1:
            return ["%d manifests" % len(man)]
        lines = [l for l in t.extractfile(man[0]).read().decode().split("\n") if l]
        listed = [l.split("  ", 1)[1] for l in lines]
        bad = [l for l in lines if hashlib.sha256(t.extractfile(l.split("  ", 1)[1]).read()).hexdigest() !=
               l.split("  ", 1)[0]]
        missing = sorted(set(names) - set(listed) - set(man))
        return bad + ["not listed: %s" % m for m in missing] + ([] if listed == sorted(listed) else ["not sorted"])


class StandIn(unittest.TestCase):
    longMessage = False

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d = self.tmp.name
        self.run = C.run_folder(self.d, rows=("R1",))
        os.makedirs(os.path.join(self.run, "ktrace"))
        with open(os.path.join(self.run, "ktrace", "R1.kev"), "wb") as f:
            f.write(b"\x00\x01kev")
        self.chk = C.stand_in(self.d, C.matrix({"R1": {k: "PASS" for k in C.RULES}}),
                              extra={"R1.json": "{}", "R1.md": "# R1\n"})

    def tearDown(self):
        self.tmp.cleanup()

    def export(self, name, chk=None, run=None):
        return quiet(C.module().export, run or self.run, os.path.join(self.d, name), None, chk or self.chk, 60)

    def test_two_exports_equal_and_manifest(self):
        code1, out, _ = self.export("a.tar")
        os.utime(os.path.join(self.run, "serial.log"), (1, 1))
        code2, _, _ = self.export("b.tar")
        self.assertEqual((code1, code2), (0, 0), "X1: exits %r" % ((code1, code2),))
        self.assertEqual(sha(os.path.join(self.d, "a.tar")), sha(os.path.join(self.d, "b.tar")),
                         "X1: two exports of the same run differ")
        self.assertIn(sha(os.path.join(self.d, "a.tar")), out, "X1: the printed sha256 is not the archive's")
        self.assertEqual(manifest_problems(os.path.join(self.d, "a.tar")), [], "X2: the manifest")
        with tarfile.open(os.path.join(self.d, "a.tar")) as t:
            members = t.getmembers()
        name = os.path.basename(self.run)
        self.assertEqual([m.name for m in members], sorted(m.name for m in members), "X4: names not sorted")
        self.assertEqual({(m.mtime, m.uid, m.gid, m.uname, m.gname, m.mode, m.type) for m in members},
                         {(0, 0, 0, "", "", 0o644, tarfile.REGTYPE)}, "X4: times, owners or modes vary")
        self.assertIn("%s/run/ktrace/R1.kev" % name, [m.name for m in members], "X4: a run file is missing")
        self.assertIn("%s/checker/R1.md" % name, [m.name for m in members], "X4: a checker file is missing")

    def test_changed_byte_changes_the_archive(self):
        self.export("a.tar")
        with open(os.path.join(self.run, "ktrace", "R1.kev"), "r+b") as f:
            f.write(b"\x01")
        code, _, _ = self.export("b.tar")
        self.assertEqual(code, 0, "X3: exit %r" % code)
        self.assertNotEqual(sha(os.path.join(self.d, "a.tar")), sha(os.path.join(self.d, "b.tar")),
                            "X3: a changed byte gives the same archive")

    def test_gzip_reproducible(self):
        self.export("a.tar.gz")
        self.export("b.tgz")
        self.assertEqual(sha(os.path.join(self.d, "a.tar.gz")), sha(os.path.join(self.d, "b.tgz")),
                         "X6: two gzip exports differ")
        self.assertEqual(manifest_problems(os.path.join(self.d, "a.tar.gz")), [], "X6: the manifest")

    def test_exit3(self):
        bp = C.module()
        open(os.path.join(self.d, "taken.tar"), "w").close()
        cases = {"FILE exists": (["export", self.run, "--out", os.path.join(self.d, "taken.tar")], "exists already"),
                 "FILE inside the run": (["export", self.run, "--out", os.path.join(self.run, "x.tar")],
                                         "inside the run folder"),
                 "another suffix": (["export", self.run, "--out", os.path.join(self.d, "x.zip")], "must end with"),
                 "no --out": (["export", self.run], "--out"),
                 "no such run": (["export", os.path.join(self.d, "none"), "--out", os.path.join(self.d, "n.tar")],
                                 "no such run folder")}
        for why, (argv, said) in cases.items():
            with self.subTest(why=why):
                code, _, err = quiet(bp.main, argv)
                self.assertEqual(code, 3, "X5: %s gives exit %r, not 3" % (why, code))
                self.assertIn(said, err, "X5: %s: the message %r" % (why, err))
        os.symlink(os.path.join(self.run, "serial.log"), os.path.join(self.run, "link.log"))
        with self.assertRaises(bp.CannotRun, msg="X5: a link in the run is not refused"):
            self.export("l.tar")
        os.remove(os.path.join(self.run, "link.log"))
        with self.assertRaises(bp.CannotRun, msg="X5: no matrix.json is not refused"):
            self.export("n.tar", chk=C.stand_in(self.d, None))
        self.assertFalse(os.path.exists(os.path.join(self.d, "l.tar")) or os.path.exists(os.path.join(self.d, "n.tar")),
                         "X5: a refused export wrote its file")


class RealChecker(unittest.TestCase):
    longMessage = False

    def test_l1_twice(self):
        with tempfile.TemporaryDirectory() as d:
            codes = [quiet(C.module().export, C.L1, os.path.join(d, "%d.tar" % i))[0] for i in (1, 2)]
            self.assertEqual(codes, [0, 0], "XA: exits %r" % codes)
            self.assertEqual(sha(os.path.join(d, "1.tar")), sha(os.path.join(d, "2.tar")), "XA: two exports differ")
            self.assertEqual(manifest_problems(os.path.join(d, "1.tar")), [], "XA: the manifest")


if __name__ == "__main__":
    unittest.main()
