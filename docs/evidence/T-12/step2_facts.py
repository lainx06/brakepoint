"""step2_facts.py: throwaway (T-12 step 2, NEXT 108 item 2): the counts and lists docs/evidence/T-12/step2.md cites,
made for it. Run by docs/evidence/T-12/step2_record.sh (python3 -I -B docs/evidence/T-12/step2_facts.py), from the
repository root; prints:
  - the committed serial.log files, their simd sections, and their TEST lines' section hashes (the inputs of
    test_t12_readers' committed-form tests), and how many of the sections each reader refuses;
  - the committed lab and matrix rows (runner and simd section pairs) and how many of them each row gate refuses;
  - the committed excerpt files' simd sections by the form checker8 reads, and the number it refuses;
  - every refusal text of checker8/evidence_in.py that checker/evidence_in.py does not have (format strings, from the
    source's syntax tree), each with its line number: the reader's checks new in checker-v8-pre.
Reads files only; writes nothing."""

import ast
import importlib.util
import os
import re
import subprocess
import sys

REPO = os.getcwd()
sys.path.insert(0, os.path.join(REPO, "host"))
PREFIX = re.compile(r"^ *[0-9]+(?:: | \| |\t)")


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, os.path.join(REPO, path))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def git_files(*patterns):
    return subprocess.run(["git", "ls-files", "--"] + list(patterns), capture_output=True, text=True,
                          check=True).stdout.split()


def read(path):
    with open(path, encoding="latin-1") as f:
        return f.read()


def refusal_texts(path):
    """(line, text) of the first string argument of every Refused(...) call in path."""
    out = []
    for node in ast.walk(ast.parse(read(path))):
        if isinstance(node, ast.Call) and getattr(node.func, "id", None) == "Refused" and node.args:
            a = node.args[0]
            while isinstance(a, ast.BinOp):
                a = a.left
            if isinstance(a, ast.Constant) and isinstance(a.value, str):
                out.append((node.lineno, a.value))
            elif isinstance(a, ast.JoinedStr):
                out.append((node.lineno, "<f-string>"))
    return out


def try_call(mod, f, *args):
    try:
        f(*args)
        return "ok"
    except mod.Refused as e:
        return "refused: " + str(e)[:60]


def main():
    v7, v8 = load("f_v7", "checker/evidence_in.py"), load("f_v8", "checker8/evidence_in.py")
    e = load("f_evidence", "host/evidence.py")
    logs = git_files("docs/evidence/*serial.log")
    sections = hashes = ref7 = ref8 = 0
    for path in logs:
        text = read(path)
        hashes += sum(len(re.findall(r" (?:trace_sha256|runner_section_sha256)=[0-9a-f]{64}(?= |$)", line))
                      for line in text.replace("\r", "").split("\n") if line.startswith("TEST "))
        for name, sec in e.parse(text).sections.items():
            if e.is_simd_section(name):
                sections += 1
                ref7 += try_call(v7, v7.parse_section, name, sec["lines"]) != "ok"
                ref8 += try_call(v8, v8.parse_section, name, sec["lines"]) != "ok"
    print("committed serial.log files: %d (git ls-files 'docs/evidence/*serial.log')" % len(logs))
    print("their simd sections: %d; refused by checker-v7's parse_section: %d, by checker8's: %d" % (
        sections, ref7, ref8))
    print("their TEST lines' trace_sha256 and runner_section_sha256 fields: %d" % hashes)
    rows = rr7 = rr8 = 0
    folders = git_files("docs/evidence/*/runs/lab-*/serial.log", "docs/evidence/*/runs/matrix-*/serial.log")
    for path in folders:
        folder = os.path.join(REPO, os.path.dirname(path))
        log7, man, _, _ = v7.read_run(folder)
        log8, _, _, _ = v8.read_run(folder)
        t7, t8 = v7.load_thresholds(), v8.load_thresholds()
        for name in log7.sections:
            if name.startswith("simd.") and "runner." + name[5:] in log7.sections:
                rows += 1
                rr7 += try_call(v7, v7.read_row, log7, man, name[5:], t7) != "ok"
                rr8 += try_call(v8, v8.read_row, log8, man, name[5:], t8) != "ok"
    print("committed lab and matrix run folders: %d; rows: %d; refused by checker-v7's row gate: %d, by checker8's: "
          "%d" % (len(folders), rows, rr7, rr8))
    ex = git_files("docs/evidence/T-07/readout/records/*/serial-excerpt.txt", "docs/evidence/T-07b/*excerpt*.txt",
                   "docs/evidence/T-07b/*/*excerpt*.txt", "docs/evidence/T-07b/*/*/*excerpt*.txt",
                   "docs/evidence/T-11/runs/*/serial-excerpt.txt", "docs/evidence/T-11b/runs/*/serial-excerpt.txt")
    forms, refused, v7_ok = {}, 0, 0
    for path in ex:
        text = "".join(l[m.end():] + "\n" for l in read(path).split("\n") for m in [PREFIX.match(l)] if m)
        for name, sec in e.parse(text).sections.items():
            if not e.is_simd_section(name) or not sec["lines"]:
                continue
            try:
                forms[v8.parse_section(name, sec["lines"])["form"]] = forms.get(
                    v8.parse_section(name, sec["lines"])["form"], 0) + 1
            except v8.Refused:
                refused += 1
            v7_ok += try_call(v7, v7.parse_section, name, sec["lines"]) == "ok"
    print("committed excerpt files: %d; their simd sections by checker8's form: %s; refused by checker8: %d; read by "
          "checker-v7: %d" % (len(ex), " ".join("%s=%d" % kv for kv in sorted(forms.items())), refused, v7_ok))
    old = {t for _, t in refusal_texts("checker/evidence_in.py")}
    new = [(n, t) for n, t in refusal_texts("checker8/evidence_in.py") if t not in old]
    print("refusal texts in checker8/evidence_in.py not in checker/evidence_in.py: %d" % len(new))
    for n, t in new:
        print("  checker8/evidence_in.py:%d %s" % (n, t))


if __name__ == "__main__":
    main()
