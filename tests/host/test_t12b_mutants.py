"""T-12b step 14 (NEXT 124 item 2; R392 item 3; R394 item 14; R401 item 1; docs/evidence/T-12b/plan.md section 4's
target rows): block C's two deliberate mutations, target/tests/mutants-t12b/quit_after_speed.c and standstill.c.

  MU-hunk     quit_after_speed.c is target/controllers/reference.c with its header comment replaced by one headed
              DELIBERATE MUTATION and one code block added between "/* DELIBERATE MUTATION (quit_after_speed)" and
              "/* END DELIBERATE MUTATION */"; everything else is reference.c's, byte for byte.
  MU-still    standstill.c is headed DELIBERATE MUTATION, and every motor command it builds has velocity 0.
  MU-compile  both, and reference.c beside them, compile on the host (gcc, the lab's headers, -Werror).
  MU-build    no lab build or image names either program (R401 item 1): the folder is not one of the Makefile's
              source groups, the build loops take only the .c files directly in a group folder, no group folder holds
              a file of either name, and no file of the lab's build or image (the Makefile, target/image/, locks/,
              host/build_tools.py, host/matrix_input.py) names either program.
  MU-planted  each check above fails on a planted input (a header without the mark, a second change, a nonzero
              command, the folder made a group, a file of that name in a group folder, a recursive build loop, a
              staging line naming the program).
Each failure message starts with its tag."""

import os
import re
import subprocess
import tempfile
import unittest

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
FOLDER = "target/tests/mutants-t12b"
NAMES = ("quit_after_speed", "standstill")
REFERENCE = "target/controllers/reference.c"
BUILD_FILES = ("Makefile", "host/build_tools.py", "host/matrix_input.py")
BUILD_DIRS = ("target/image", "locks")
LOOP_LINE = 'for c in "$$src/$$g"/*.c; do'
HUNK_START = "        /* DELIBERATE MUTATION (quit_after_speed)"
HUNK_END = "        /* END DELIBERATE MUTATION */\n"


def read(rel):
    with open(os.path.join(REPO, rel), encoding="utf-8") as f:
        return f.read()


def split_header(text):
    end = text.find(" */\n")
    return (text[:end + 4], text[end + 4:]) if text.startswith("/*\n") and end > 0 else (None, text)


def hunk_problems(reference, mutant):
    """MU-hunk: the problems (empty: none) of a mutant against reference.c."""
    p = []
    head, body = split_header(mutant)
    _, ref_body = split_header(reference)
    if head is None or " * DELIBERATE MUTATION (quit_after_speed" not in head or \
            " * END DELIBERATE MUTATION\n" not in head:
        p.append("the header is not headed DELIBERATE MUTATION (quit_after_speed) ... END DELIBERATE MUTATION")
    if body.count(HUNK_START) != 1 or body.count(HUNK_END) != 1:
        p.append("not exactly one marked block (%d starts, %d ends)" % (body.count(HUNK_START), body.count(HUNK_END)))
        return p
    a = body.index(HUNK_START)
    b = body.index(HUNK_END) + len(HUNK_END)
    if b <= a:
        p.append("the marked block ends before it starts")
    elif body[:a] + body[b:] != ref_body:
        p.append("outside the header and the marked block, the file is not reference.c")
    return p


def still_problems(text):
    """MU-still: the problems of standstill.c's text."""
    p = []
    head, body = split_header(text)
    if head is None or " * DELIBERATE MUTATION (standstill" not in head or " * END DELIBERATE MUTATION\n" not in head:
        p.append("the header is not headed DELIBERATE MUTATION (standstill) ... END DELIBERATE MUTATION")
    sets = re.findall(r"\.velocity_mm_s\s*=\s*([^;]+);", body)
    if not sets:
        p.append("no motor command is built")
    p += ["a motor command with velocity %s" % v.strip() for v in sets if v.strip() != "0"]
    return p


def groups(makefile):
    g = []
    for m in re.finditer(r"^override GROUPS\s*(:=|\+=)\s*(.*)$", makefile, re.M):
        g = (g if m.group(1) == "+=" else []) + m.group(2).split()
    return g


def build_problems(makefile, group_files, texts):
    """MU-build: makefile is the Makefile's text, group_files {group: [file names directly in target/<group>/]},
    texts {path: text} of the lab's build and image files."""
    p = []
    gs = groups(makefile)
    if not gs:
        p.append("the Makefile names no source group")
    sub = FOLDER[len("target/"):]
    if sub in gs or sub.split("/")[0] + "/" + sub.split("/")[1] in gs:
        p.append("%s is a source group" % FOLDER)
    if makefile.count(LOOP_LINE) != 2:
        p.append("the build loops are not the two that take only the .c files directly in a group folder (%d)"
                 % makefile.count(LOOP_LINE))
    for g in gs:
        for n in NAMES:
            if n + ".c" in group_files.get(g, ()):
                p.append("target/%s/%s.c is in the source group %s" % (g, n, g))
    for path, text in sorted(texts.items()):
        for n in NAMES:
            if re.search(r"(?<![A-Za-z0-9_])%s(?![A-Za-z0-9_])" % n, text):
                p.append("%s names %s" % (path, n))
    return p


def lab_texts():
    t = {f: read(f) for f in BUILD_FILES}
    for d in BUILD_DIRS:
        for name in sorted(os.listdir(os.path.join(REPO, d))):
            rel = d + "/" + name
            if os.path.isfile(os.path.join(REPO, rel)):
                with open(os.path.join(REPO, rel), encoding="utf-8", errors="replace") as f:
                    t[rel] = f.read()
    return t


def group_listing(makefile):
    return {g: sorted(os.listdir(os.path.join(REPO, "target", g))) if os.path.isdir(os.path.join(REPO, "target", g))
            else [] for g in groups(makefile)}


class TestMutants(unittest.TestCase):
    longMessage = False

    def need(self, tag, *rels):
        for rel in rels:
            self.assertTrue(os.path.isfile(os.path.join(REPO, rel)), "T12B-MU-%s: %s is missing" % (tag, rel))

    def test_hunk(self):
        self.need("hunk", REFERENCE, FOLDER + "/quit_after_speed.c")
        got = hunk_problems(read(REFERENCE), read(FOLDER + "/quit_after_speed.c"))
        self.assertEqual(got, [], "T12B-MU-hunk: %s" % got)

    def test_still(self):
        self.need("still", FOLDER + "/standstill.c")
        got = still_problems(read(FOLDER + "/standstill.c"))
        self.assertEqual(got, [], "T12B-MU-still: %s" % got)

    def test_compile(self):
        with tempfile.TemporaryDirectory() as tmp:
            for rel in (REFERENCE, FOLDER + "/quit_after_speed.c", FOLDER + "/standstill.c"):
                with self.subTest(file=rel):
                    r = subprocess.run(["gcc", "-std=gnu11", "-O0", "-Wall", "-Wextra", "-Werror", "-pthread", "-I",
                                        os.path.join(REPO, "target", "include"), "-c", os.path.join(REPO, rel), "-o",
                                        os.path.join(tmp, "o.o")], capture_output=True, text=True, timeout=120,
                                       env={"PATH": "/usr/bin:/bin"})
                    self.assertEqual(r.returncode, 0, "T12B-MU-compile: %s: %s" % (rel, r.stderr.strip()[:300]))

    def test_build(self):
        self.need("build", *[FOLDER + "/" + n + ".c" for n in NAMES])
        makefile = read("Makefile")
        got = build_problems(makefile, group_listing(makefile), lab_texts())
        self.assertEqual(got, [], "T12B-MU-build: %s" % got)
        self.assertEqual(sorted(os.listdir(os.path.join(REPO, FOLDER))), [n + ".c" for n in NAMES],
                         "T12B-MU-build: %s holds other files" % FOLDER)

    def test_planted(self):
        self.need("planted", REFERENCE, *[FOLDER + "/" + n + ".c" for n in NAMES])
        ref, qas, still = read(REFERENCE), read(FOLDER + "/quit_after_speed.c"), read(FOLDER + "/standstill.c")
        makefile = read("Makefile")
        listing, texts = group_listing(makefile), lab_texts()
        cases = {
            "hunk-header": hunk_problems(ref, qas.replace(" * DELIBERATE MUTATION (quit_after_speed",
                                                          " * MUTATION (quit_after_speed", 1)),
            "hunk-second-change": hunk_problems(ref, qas.replace("#define LOG_PRIO 10", "#define LOG_PRIO 11", 1)),
            "hunk-no-block": hunk_problems(ref, qas.replace(HUNK_END, "", 1)),
            "still-header": still_problems(still.replace(" * DELIBERATE MUTATION (standstill", " * (standstill", 1)),
            "still-moves": still_problems(still.replace("c.velocity_mm_s = 0;", "c.velocity_mm_s = 100;", 1)),
            "build-group": build_problems(makefile + "\noverride GROUPS += tests/mutants-t12b\n", listing, texts),
            "build-in-group": build_problems(makefile, dict(listing, tests=listing.get("tests", []) +
                                                            ["standstill.c"]), texts),
            "build-recursive": build_problems(makefile.replace(LOOP_LINE, 'for c in "$$src/$$g"/**/*.c; do', 1),
                                              listing, texts),
            "build-staged": build_problems(makefile, listing, dict(texts, Makefile=makefile +
                                                                    "\n\tcp -p $(BIN)/quit_after_speed $(STAGE)/bin/\n")),
        }
        for name, got in cases.items():
            with self.subTest(case=name):
                self.assertNotEqual(got, [], "T12B-MU-planted: %s: the check found nothing" % name)


if __name__ == "__main__":
    unittest.main()
