#!/usr/bin/env python3
"""T-04e (R226, R263; plan.md sections 1.5 and 2.1): verify.sh's check of one run's committed report, the
report.json and report.md that judges read. T-04g (R266 R3, R4; R272; plan.md 1.2, 1.3): a new generator clone for
each run, checked right before its use.

    verify_report.py RUN_DIR ROWS NEW_MATRIX_JSON VERDICT_DIR REPORT_DIR SUBJECTS TIMELINE|- GENERATOR TAG WORK_DIR

RUN_DIR, VERDICT_DIR, REPORT_DIR, SUBJECTS and TIMELINE are the run list's repository paths; NEW_MATRIX_JSON is the
checker's matrix.json made here (verify.sh step 2); GENERATOR is the full commit whose host/run_report.py made the
report (the run list's column 7); TAG the checker tag the report names (the tag of the record in VERDICT_DIR, which
the report was made from); WORK_DIR a folder of verify.sh's own temporary folder.

From the swap to checker-v8 (T-12b R410 item 1, R411 item 4) the committed reports still state the verdicts of the
checker they were made from, so the verdict check compares each report with that record (VERDICT_DIR, whose checker
files must be TAG's own blobs), and the cells made here are only counted against it: for each verdict the report
states, whether the checker here gives the same word, a stricter one (PASS to INCONCLUSIVE or FAIL, INCONCLUSIVE to
FAIL: counted and printed, never taken as equal), or anything else (a word nearer to PASS, or "does not apply" on one
side only: a difference, which fails the check); and how many cells the checker here has for rules the report does
not state.

- The text check (card scope item 3): a `git clone --shared` of this checkout, checked out at GENERATOR, runs that
  commit's host/run_report.py with the run's inputs and --out REPORT_DIR (a report names its own folder, so it is
  made again only there; plan.md F3), after the clone's copy of report.md and report.json is deleted. This checkout's
  two files must be byte for byte the ones it makes. The records it reads must be this checkout's: the run folder, the
  verdict folder, the subjects file, the timeline folder and the report's earlier committed record are compared, file
  by file, with GENERATOR's tree (R263 Q4; T-04g: with the commit's tree, not with the clone).
- The clone (T-04g R3): made for this run only, in WORK_DIR/<GENERATOR>, a folder this program makes (os.mkdir refuses
  one that is there, which makes the report check DIFFERENT, naming it). Right before run_report.py runs, the folder
  must still be the one made (same device and inode number), every path of GENERATOR's tree (`git ls-tree`, read with
  this checkout's git) must be in it with the same type and git blob id, and nothing else may be in it outside its top
  .git, files git ignores included (python3 -B still reads a stale __pycache__ file). Any difference is DIFFERENT and
  run_report.py is not run. The folder is removed after the run. Not covered (another process writing into verify.sh's
  temporary folder during the run, R2's class): the clone's .git, a change after the check, a reused inode number.
- The verdict check (card scope item 2): every verdict the committed report.json states, for every listed row and
  rule, must equal the cell of the record it was made from (VERDICT_DIR/matrix.json; before T-12b: the cell made
  here), "does not apply" decided as the checker decides it (verify_compare.word());
  its rows must be the listed rows; each row's run_scope and the report's opening lines (first_lines, R263 Q3) must
  equal the ones made again.

It prints one line, `report verdicts EQUAL|DIFFERENT  report text EQUAL|DIFFERENT  (made again by run_report.py of
<commit>)  the checker here is stricter on N of the report's M verdicts; K cell(s) of rules the report does not
state`, then each difference in brackets; the two words come first, at fixed places, and every text taken from a
report or another file is printed JSON-escaped (verify_compare.name()), so a report can't print a line of its own.
Exit 0 when both are EQUAL, 1 when anything differs, 2 for bad arguments. It writes only under WORK_DIR; its git calls
have no replacement objects and no system or global config, and every GIT_* variable refuses (R42/R43)."""

import json
import os
import re
import shutil
import stat
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
import src_stamp  # noqa: E402
from verify_compare import RULES, name, shown, tag_blob_sha, word  # noqa: E402  (one definition each)

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.realpath(__file__)), ".."))
COMMIT_RE = re.compile(r"^[0-9a-f]{40}$")
MAX_NAMED = 12          # differences named on the line; the rest are counted
NOT_REGULAR = "<not a regular file>"
NOT_MADE = "generator clone: not the folder this check made"
RANK = {"FAIL": 0, "INCONCLUSIVE": 1, "PASS": 2}    # host/baseline_gate.py's order: a lower word is stricter


class Bad(Exception):
    pass


class Placed(Exception):
    """The generator folder was there before this check made it."""


def sentence(s, cut=120):
    s = s if isinstance(s, str) else json.dumps(s, ensure_ascii=True, sort_keys=True)
    s = s if len(s) <= cut else s[:cut] + "..."
    return json.dumps(s, ensure_ascii=True)


def repo_path(p):
    """A run-list path: relative, normalized, inside the repository."""
    if not p or os.path.isabs(p) or os.path.normpath(p) != p or p == ".." or p.startswith("../"):
        raise Bad("not a repository path: %s" % name(p))
    return p


def blob_id(path):
    """The git blob id of a regular file, or of a symbolic link's target text; NOT_REGULAR for anything else."""
    if os.path.islink(path):
        return src_stamp.blob_sha1(os.fsencode(os.readlink(path)))
    if not os.path.isfile(path):
        return NOT_REGULAR
    with open(path, "rb") as f:
        return src_stamp.blob_sha1(f.read())


def commit_tree(gen):
    """{path: (mode, type, blob id)} of every entry of GENERATOR's tree, read with this checkout's git (R268 Q1)."""
    out = {}
    for ent in src_stamp.path_git(REPO, "ls-tree", "-r", "-z", "--full-tree", gen).split(b"\0"):
        if ent:
            meta, path = ent.split(b"\t", 1)
            mode, kind, oid = meta.decode("ascii").split()
            out[path.decode("utf-8", "surrogateescape")] = (mode, kind, oid)
    if not out:
        raise src_stamp.Refused("the tree of %s is empty" % gen[:7])
    return out


def tree_dirs(tree):
    dirs = set()
    for p in tree:
        d = os.path.dirname(p)
        while d and d not in dirs:
            dirs.add(d)
            d = os.path.dirname(d)
    return dirs


def expected(entry):
    """What a tree entry must be on disk: its blob id (a file or a link), or NOT_REGULAR for anything git can't check
    out as one (a submodule), which no disk entry matches, so it fails closed."""
    mode, kind, oid = entry
    return oid if kind == "blob" and mode in ("100644", "100755", "120000") else None


def on_disk(path, mode):
    """A disk entry's blob id as its tree mode reads it: a link only where the tree has a link, a regular file only
    where it has a file."""
    is_link = os.path.islink(path)
    if (mode == "120000") != is_link:
        return NOT_REGULAR
    return blob_id(path)


def record_diffs(tree, gen, paths):
    """R263 Q4: each record this checkout holds must be the generator commit's, file by file (T-04g: against the
    commit's tree, so the clone is not read again after run_report.py's use)."""
    why = []
    for p in paths:
        here = os.path.join(REPO, p)
        there = {n[len(p) + 1:] if n != p else ".": e for n, e in tree.items() if n == p or n.startswith(p + "/")}
        if not os.path.lexists(here) or not there:
            why.append("input %s: %s" % (name(p), "not here" if not os.path.lexists(here) else "not in %s" % gen[:7]))
            continue
        if os.path.isdir(here) and not os.path.islink(here):
            mine = {}
            for d, dirs, fs in os.walk(here):
                for n in dirs:
                    if os.path.islink(os.path.join(d, n)):
                        mine[os.path.relpath(os.path.join(d, n), here)] = os.path.join(d, n)
                for n in fs:
                    mine[os.path.relpath(os.path.join(d, n), here)] = os.path.join(d, n)
        else:
            mine = {".": here}
        for n in sorted(set(mine) | set(there)):
            what = p if n == "." else "%s/%s" % (p, n)
            if n not in there:
                why.append("input %s: only here, not in %s" % (name(what), gen[:7]))
            elif n not in mine:
                why.append("input %s: only in %s, not here" % (name(what), gen[:7]))
            else:
                got = on_disk(mine[n], there[n][0])
                if got == NOT_REGULAR or expected(there[n]) is None:
                    why.append("input %s: not a regular file" % name(what))
                elif got != expected(there[n]):
                    why.append("input %s: not %s's" % (name(what), gen[:7]))
    return why


def make_clone(work, gen):
    """T-04g R3: a new clone for this run only, in WORK_DIR/<GENERATOR>, a folder this call makes (os.mkdir refuses one
    that is there: Placed). Returns (the folder, its (device, inode number)). On a failure after the folder is made, it
    is removed again."""
    top = os.path.join(work, gen)
    try:
        os.mkdir(top, 0o700)
    except FileExistsError:
        raise Placed(top)
    try:
        st = os.lstat(top)
        ident = (st.st_dev, st.st_ino)
        src_stamp.path_git(REPO, "clone", "--quiet", "--shared", "--no-checkout", "--", REPO, top)
        src_stamp.path_git(top, "-c", "advice.detachedHead=false", "checkout", "--quiet", "--detach", gen)
        head = src_stamp.path_git(top, "rev-parse", "--verify", "HEAD^{commit}").decode("utf-8", "replace").strip()
        if head != gen:
            raise src_stamp.Refused("the clone checked out %s, not %s" % (name(head), gen))
    except BaseException:
        shutil.rmtree(top, ignore_errors=True)
        raise
    return top, ident


def same_folder(top, ident):
    try:
        st = os.lstat(top)
    except OSError:
        return False
    return stat.S_ISDIR(st.st_mode) and (st.st_dev, st.st_ino) == ident


def clone_diffs(top, ident, gen, tree):
    """T-04g R3 (plan.md 1.2 item 2), right before run_report.py's use: (a) top is still the folder make_clone made;
    (b) every path of the generator's tree is in it with the same type and git blob id; (c) nothing else is in it
    outside its top .git, files git ignores included (F7). Each difference named."""
    if not same_folder(top, ident):
        return [NOT_MADE]
    dirs, seen, why = tree_dirs(tree), set(), []
    for d, ds, fs in os.walk(top):
        at = os.path.relpath(d, top)
        if at == ".":
            ds[:] = [x for x in ds if x != ".git"]
            fs = [x for x in fs if x != ".git"]
        for n in sorted(ds) + sorted(fs):
            rel = os.path.normpath(os.path.join(at, n))
            full = os.path.join(top, rel)
            if rel in dirs and os.path.isdir(full) and not os.path.islink(full):
                continue
            if rel not in tree:
                why.append("generator clone: %s: not in %s" % (name(rel), gen[:7]))
                continue
            seen.add(rel)
            want = expected(tree[rel])
            if want is None or on_disk(full, tree[rel][0]) != want:
                why.append("generator clone: %s: not %s's" % (name(rel), gen[:7]))
    why += ["generator clone: %s: missing" % name(p) for p in sorted(set(tree) - seen)]
    return why


def key_paths(a, b, at=""):
    """The key paths whose values differ between two parsed JSON values (a committed, b made again)."""
    if isinstance(a, dict) and isinstance(b, dict):
        for k in sorted(set(a) | set(b), key=str):
            p = "%s.%s" % (at, name(k)) if at else name(k)
            if k not in a:
                yield p + " (only made again)"
            elif k not in b:
                yield p + " (only in report.json)"
            else:
                yield from key_paths(a[k], b[k], p)
    elif isinstance(a, list) and isinstance(b, list) and len(a) == len(b):
        for i, (x, y) in enumerate(zip(a, b)):
            yield from key_paths(x, y, "%s[%d]" % (at, i))
    elif a != b or type(a) is not type(b):
        yield (at or "the whole file") + (" (%d items, made again %d)" % (len(a), len(b))
                                          if isinstance(a, list) and isinstance(b, list) else "")


def json_diff(here, made):
    try:
        a = json.loads(here.decode("utf-8"))
    except (UnicodeDecodeError, ValueError) as e:
        return "report.json: not JSON (%s)" % sentence(str(e), 80)
    d = list(key_paths(a, json.loads(made.decode("utf-8"))))
    if not d:
        i = next((k for k in range(min(len(here), len(made))) if here[k] != made[k]), min(len(here), len(made)))
        return "report.json: the same values in other bytes, from byte %d" % i
    return "report.json: %s%s" % (", ".join(d[:5]), ", and %d more key paths" % (len(d) - 5) if len(d) > 5 else "")


def md_diff(here, made):
    a, b = here.split(b"\n"), made.split(b"\n")
    i = next((k for k in range(min(len(a), len(b))) if a[k] != b[k]), min(len(a), len(b)))
    head = next((a[k] for k in range(min(i, len(a) - 1), -1, -1) if a[k].startswith(b"### ")), None)
    return "report.md: line %d, %s" % (i + 1, "under %s" % name(head.decode("utf-8", "replace")[4:])
                                       if head is not None else "before the first row")


def regenerate(clone, gen, run, vdir, rdir, subj, timeline, tag):
    """The generator commit's run_report.py, in its clone, --out the report's own folder: (report.json bytes,
    report.md bytes, None) or (None, None, why)."""
    for f in ("report.md", "report.json"):
        p = os.path.join(clone, rdir, f)
        if os.path.lexists(p):
            os.remove(p)
    cmd = [sys.executable, "-I", "-B", os.path.join(clone, "host", "run_report.py"), "--run", run, "--verdicts", vdir,
           "--subjects", subj, "--checker-tag", tag, "--out", rdir] + (["--timeline", timeline] if timeline != "-"
                                                                       else [])
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    try:
        p = subprocess.run(cmd, cwd=clone, env=env, stdin=subprocess.DEVNULL, capture_output=True, timeout=900)
    except subprocess.TimeoutExpired:
        return None, None, "run_report.py of %s did not end within 900 s" % gen[:7]
    out = (p.stdout + p.stderr).decode("utf-8", "replace").strip().splitlines()
    if p.returncode != 0:
        return None, None, "run_report.py of %s refused (exit %d): %s" % (gen[:7], p.returncode,
                                                                          sentence(out[-1] if out else "", 160))
    got = []
    for f in ("report.json", "report.md"):
        try:
            with open(os.path.join(clone, rdir, f), "rb") as fh:
                got.append(fh.read())
        except OSError:
            return None, None, "run_report.py of %s wrote no %s" % (gen[:7], f)
    return got[0], got[1], None


def cells(matrix):
    out = {}
    for r in matrix["rows"]:
        for k, v in r["rules"].items():
            out[(r["row"], k)] = word((v["applies"], v["verdict"]))
    return out


def verdict_diffs(rep, rows, here, made):
    """Card scope item 2 on the committed report.json (rep) against the cells made here (here: {(row, rule): word})
    and the report made again (made, or None)."""
    why = []
    try:
        vs = rep["verdicts"]
        got = [v["row"] for v in vs]
        if got != rows:
            why.append("report rows %s, not the listed %s" % (",".join(name(r) for r in got),
                                                              ",".join(name(r) for r in rows)))
        by_row = {}
        for v in vs:
            by_row.setdefault(v["row"], v)
        for r in rows:
            said = {x["rule"]: x["verdict"] for x in by_row[r]["rules"]} if r in by_row else {}
            mine = {k: w for (rr, k), w in here.items() if rr == r}
            for k in [k for k in RULES if k in said or k in mine] + sorted(
                    (k for k in set(said) | set(mine) if k not in RULES), key=str):
                a = said[k] if k in said else None
                b = mine[k] if k in mine else None
                if a != b or k not in said or k not in mine:
                    why.append("%s %s: report.json says %s, here %s" % (
                        name(r), name(k), "none" if k not in said else name(a), "none" if k not in mine else shown(b)))
        if made is None:
            why.append("the scope sentences were not compared: the report was not made again")
            return why
        mrow = {v["row"]: v for v in made["verdicts"]}
        for r in rows:
            if r in by_row and r in mrow and by_row[r].get("run_scope") != mrow[r]["run_scope"]:
                why.append("%s run scope: report.json says %s, made again %s" % (
                    name(r), sentence(by_row[r].get("run_scope")), sentence(mrow[r]["run_scope"])))
        a, b = rep["first_lines"], made["first_lines"]
        if not isinstance(a, list):
            why.append("report.json's opening lines are not a list")
        else:
            for i in range(min(len(a), len(b))):
                if a[i] != b[i]:
                    why.append("opening line %d differs" % (i + 1))
            if len(a) != len(b):
                why.append("the report has %d opening lines, made again %d" % (len(a), len(b)))
    except (KeyError, TypeError, AttributeError, IndexError) as e:
        why.append("report.json is not of the generator's form (%s)" % sentence(repr(e), 80))
    return why


def against_here(rep, rows, here):
    """T-12b R410 item 1: the report's verdicts beside the cells made here. Returns (stricter, stated, unstated, why):
    the number of stated verdicts on which the checker here is stricter, the number stated, the number of cells here
    for rules the report does not state, and a difference for every stated verdict that differs in any other way."""
    stricter, stated, unstated, why = 0, 0, 0, []
    try:
        by_row = {}
        for v in rep["verdicts"]:
            by_row.setdefault(v["row"], v)
        for r in rows:
            said = {x["rule"]: x["verdict"] for x in by_row[r]["rules"]} if r in by_row else {}
            mine = {k: w for (rr, k), w in here.items() if rr == r}
            unstated += sum(1 for k in mine if k not in said)
            for k in sorted(said, key=str):
                stated += 1
                a, b = said[k], mine.get(k)
                if a == b:
                    continue
                if a in RANK and b in RANK and RANK[b] < RANK[a]:
                    stricter += 1
                else:
                    why.append("%s %s: report.json says %s, the checker here %s, which is not a stricter verdict" % (
                        name(r), name(k), name(a), "none" if b is None else shown(b)))
    except (KeyError, TypeError, AttributeError) as e:
        why.append("report.json is not of the generator's form (%s)" % sentence(repr(e), 80))
    return stricter, stated, unstated, why


def main(argv):
    if len(argv) != 11:
        print(__doc__)
        return 2
    run, rows, new_path, vdir, rdir, subj, timeline, gen, tag, work = argv[1:]
    try:
        for p in (run, vdir, rdir, subj) + (() if timeline == "-" else (timeline,)):
            repo_path(p)
        if not COMMIT_RE.match(gen):
            raise Bad("the generator is not a full commit: %s" % name(gen))
        if src_stamp.git_env_names(os.environ):
            raise Bad("GIT_* variables are set (R43)")
    except Bad as e:
        print("report check: bad arguments: %s" % e)
        return 2
    rows = rows.split(",")
    vwhy, twhy = [], []
    try:
        with open(os.path.join(REPO, rdir, "report.json"), "rb") as f:
            rep_bytes = f.read()
        rep = json.loads(rep_bytes.decode("utf-8"))
    except (OSError, UnicodeDecodeError, ValueError) as e:
        rep_bytes, rep = None, None
        vwhy.append("report.json cannot be read as JSON (%s)" % sentence(str(e), 80))
    try:
        with open(os.path.join(REPO, rdir, "report.md"), "rb") as f:
            md_bytes = f.read()
    except OSError:
        md_bytes = None
        twhy.append("report.md: not here")
    try:
        with open(new_path, encoding="utf-8") as f:
            here = cells(json.load(f))
    except (OSError, ValueError, KeyError, TypeError) as e:
        here = None
        vwhy.append("no verdicts were made here to compare with (%s)" % sentence(str(e), 80))
    made, tree, top, ident = None, None, None, None
    mj, mm, refused = None, None, None
    try:
        tree = commit_tree(gen)
        top, ident = make_clone(work, gen)
        cwhy = clone_diffs(top, ident, gen, tree)
        if cwhy:
            refused = cwhy
        else:
            mj, mm, refused = regenerate(top, gen, run, vdir, rdir, subj, timeline, tag)
    except Placed as e:
        refused = "generator clone: the folder %s was there before this check made it (verify.sh makes each " \
                  "generator clone itself)" % name(e.args[0])
    except (src_stamp.Refused, OSError, ValueError) as e:
        refused = "the generator commit's clone could not be made (%s)" % sentence(str(e), 120)
    finally:
        if top is not None and same_folder(top, ident):     # only the folder this check made (plan.md 1.2 item 4)
            try:
                shutil.rmtree(top)
            except OSError as e:
                twhy.append("generator clone: not removed (%s)" % sentence(str(e), 80))
    if refused:
        twhy += refused if isinstance(refused, list) else [refused]
    else:
        made = json.loads(mj.decode("utf-8"))
        if rep_bytes is not None and rep_bytes != mj:
            twhy.append(json_diff(rep_bytes, mj))
        elif rep_bytes is None:
            twhy.append("report.json: not readable here")
        if md_bytes is not None and md_bytes != mm:
            twhy.append(md_diff(md_bytes, mm))
    if tree is not None:
        records = [run, vdir, subj] + ([] if timeline == "-" else [timeline])
        comp = (made or {}).get("comparison", {})
        if comp.get("kind") == "earlier" and isinstance(comp.get("path"), str):
            records.append(comp["path"])
        twhy += record_diffs(tree, gen, records)
    record = None
    try:
        with open(os.path.join(REPO, vdir, "matrix.json"), encoding="utf-8") as f:
            rec = json.load(f)
        record = cells(rec)
        # as verify_compare.py asked of the committed record before step 2 moved to the freeze's record (R411 item 3)
        if rec.get("run") != os.path.basename(os.path.normpath(run)):
            vwhy.append("the record the report was made from is for run %s" % name(rec.get("run")))
        if [r["row"] for r in rec["rows"]] != rows:
            vwhy.append("the record the report was made from has rows %s, not the listed %s" % (
                ",".join(name(r["row"]) for r in rec["rows"]), ",".join(name(r) for r in rows)))
        files = rec.get("checker_sha256")
        not_tag = [p for p, h in sorted(files.items()) if tag_blob_sha(tag, p) != h] if isinstance(files, dict) else []
        if not files or not_tag:
            vwhy.append("the record the report was made from does not name %s's checker files (%s)" % (
                name(tag), ", ".join(name(p) for p in not_tag) or "none named"))
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as e:
        vwhy.append("the record the report was made from cannot be read (%s)" % sentence(str(e), 80))
    counted = ""
    if rep is not None and record is not None:
        vwhy += verdict_diffs(rep, rows, record, made)
    if rep is not None and here is not None:
        stricter, stated, unstated, hwhy = against_here(rep, rows, here)
        vwhy += hwhy
        counted = "  the checker here is stricter on %d of the report's %d verdicts; %d cell(s) of rules the report " \
                  "does not state" % (stricter, stated, unstated)
    named = vwhy + twhy
    shown_why = named[:MAX_NAMED] + (["and %d more" % (len(named) - MAX_NAMED)] if len(named) > MAX_NAMED else [])
    print("report verdicts %s  report text %s  (made again by run_report.py of %s)%s%s" % (
        "DIFFERENT" if vwhy else "EQUAL", "DIFFERENT" if twhy else "EQUAL", gen[:7], counted,
        "".join(" [%s]" % w for w in shown_why)))
    return 1 if named else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
