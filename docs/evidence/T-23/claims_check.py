#!/usr/bin/env python3
"""T-23 A1 (NEXT 145, R431 item 4): T-22's claims check, unchanged (it runs T-20's first), then T-23's checks of the
root page `docs/index.html` alone.

T-22's `docs/evidence/T-22/claims_check.py` runs first, as it is (imported; its lines printed with "T22 " in front;
T-20's lines inside it keep their own "T20 "). Then T-23's checks, each printed as a line:
- ROOT: docs/index.html is tracked and its bytes are the lead's file (sha256 ROOT_SHA, NEXT 144's 4727ef34...).
- TARGET: the page's targets (the meta refresh's url and each <a href>, HTML entities decoded) are relative links
  (no scheme, no leading "/", no ".."), two different ones (the refresh repeats the first link); the path of each,
  under docs/, is a tracked, non-empty file.
- READER: the replay page holds its fragment reader as committed (READER, the lines of hero.html that read
  location.hash), and its data (the `var DATA=` object) gives the rows and END (rows[0].ticks).
- FRAGMENT: each target's fragment, split as the reader splits it (at "&", then "="), holds only pairs the reader
  takes: row=both (the data has more than one row) or row=<a row of the data>; cycle=<digits> no greater than END;
  view=results. Any other pair FAILs.
- TEXT: each link's words agree with its fragment: "results" in the words needs view=results, "cycle <n>" needs
  cycle=<n>, "both" needs row=both; a link whose words say none of these FAILs.
Usage (repository root): python3 -I -B docs/evidence/T-23/claims_check.py [--root DIR]
Exit 0: A1=PASS; 1: a check failed; 2: bad arguments or an input missing. Reads only; stdlib only.
"""
import argparse
import hashlib
import html
import importlib.util
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.realpath(__file__))


def load(name, path):
    """A module by its file, under a name of its own: T-20's, T-22's and T-23's checks share their file names."""
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


T22 = load("t22_claims_check", os.path.join(HERE, "..", "T-22", "claims_check.py"))
T20 = T22.T20

ROOT = "docs/index.html"
ROOT_SHA = "4727ef34fd0950590a789abd4bd9737d157f27567dbc04b6645c4a367fd4b066"
PAGE = "docs/evidence/T-20/hero/hero.html"
# the page's fragment reader, hero.html lines 547-551, and END on its line 57, as committed (white space collapsed)
READER = [
    'hsh=(window.location.hash||"").replace(/^#/,"").split("&");',
    'for(i=0;i<hsh.length;i++){kv=hsh[i].split("=");',
    'if(kv[0]==="row"&&(kv[1]==="both"?D.rows.length>1:rowOf(kv[1]).row===kv[1])){S.mode=kv[1];S.fresh=false;}',
    'if(kv[0]==="cycle"&&/^[0-9]+$/.test(kv[1])){S.tick=Math.min(parseInt(kv[1],10),END);S.fresh=false;}',
    'if(kv[0]==="view"&&kv[1]==="results"){S.view="results";S.fresh=false;}}',
    'END=D.rows[0].ticks;',
]
REFRESH = re.compile(r'<meta\s+http-equiv="refresh"\s+content="0;\s*url=([^"]*)"\s*/?>', re.I)
ANCHOR = re.compile(r'<a\s+href="([^"]*)"\s*>(.*?)</a>', re.I | re.S)


def page_data(text):
    """(row names, END) from the page's `var DATA=` object, or (None, None)."""
    m = re.search(r"var DATA=", text)
    if not m:
        return None, None
    try:
        d, _ = json.JSONDecoder().raw_decode(text, text.index("{", m.end() - 1))
        rows = [r["row"] for r in d["rows"]]
        return rows, int(d["rows"][0]["ticks"])
    except (ValueError, KeyError, IndexError, TypeError):
        return None, None


def reads(pair, rows, end):
    """Whether the page's reader takes this fragment pair, and why not."""
    kv = pair.split("=")
    k, v = kv[0], (kv[1] if len(kv) > 1 else None)
    if len(kv) != 2:
        return False, "not one key=value"
    if k == "row":
        ok = len(rows) > 1 if v == "both" else v in rows
        return ok, "" if ok else "row %r is not both or a row of the data %s" % (v, rows)
    if k == "cycle":
        ok = re.fullmatch(r"[0-9]+", v) is not None and int(v) <= end
        return ok, "" if ok else "cycle %r is not digits up to END %d" % (v, end)
    if k == "view":
        return v == "results", "" if v == "results" else "view %r is not results" % v
    return False, "key %r is not one the reader reads" % k


def check_root(root, tracked):
    out, bad = [], 0

    def say(ok, line):
        nonlocal bad
        out.append(("PASS " if ok else "FAIL ") + line)
        bad += 0 if ok else 1

    data = open(os.path.join(root, ROOT), "rb").read()
    sha = hashlib.sha256(data).hexdigest()
    say(ROOT in tracked and sha == ROOT_SHA, "ROOT %s tracked: %s, %d bytes, sha256 %s (the lead's: %s)" % (
        ROOT, ROOT in tracked, len(data), sha, "same" if sha == ROOT_SHA else "DIFFERENT"))
    text = data.decode("utf-8")
    refresh = [html.unescape(u) for u in REFRESH.findall(text)]
    anchors = [(html.unescape(h), " ".join(html.unescape(re.sub(r"<[^>]*>", "", w)).split()))
               for h, w in ANCHOR.findall(text)]
    say(len(refresh) == 1, "TARGET %d meta refresh url(s) (1 wanted)" % len(refresh))
    say(len(anchors) == 2, "TARGET %d link(s) (2 wanted)" % len(anchors))
    targets = sorted(set(refresh + [h for h, _ in anchors]))
    say(len(targets) == 2 and (not refresh or not anchors or refresh[0] == anchors[0][0]),
        "TARGET %d different target(s), the refresh %s the first link" % (
            len(targets), "repeats" if refresh and anchors and refresh[0] == anchors[0][0] else "does NOT repeat"))

    ptext = T20.read(root, PAGE) if os.path.isfile(os.path.join(root, PAGE)) else ""
    flat = " ".join(ptext.split())
    missing = [r for r in READER if r not in flat]
    say(not missing, "READER %s holds the fragment reader as committed (%d of %d statements)%s" % (
        PAGE, len(READER) - len(missing), len(READER), (": missing %r" % missing) if missing else ""))
    rows, end = page_data(ptext)
    say(rows is not None, "READER %s's data: rows %s, END %s" % (PAGE, rows, end))

    for t in targets:
        path, _, frag = t.partition("#")
        rel = "docs/" + path
        relative = path and not re.match(r"[A-Za-z][A-Za-z0-9+.-]*:", path) and not path.startswith("/") and \
            ".." not in path.split("/")
        full = os.path.join(root, rel)
        say(bool(relative) and rel in tracked and os.path.isfile(full) and os.path.getsize(full) > 0,
            "TARGET %s -> %s (%s)" % (t, rel, "a tracked, non-empty file" if relative and rel in tracked and
                                     os.path.isfile(full) and os.path.getsize(full) > 0 else
                                     "NOT a relative link to a tracked, non-empty file"))
        if rel != PAGE:
            say(False, "FRAGMENT %s: the target is not the replay page %s" % (t, PAGE))
            continue
        pairs = frag.split("&") if frag else []
        say(bool(pairs), "FRAGMENT %s: %d pair(s)" % (t, len(pairs)))
        for p in pairs:
            ok, why = reads(p, rows or [], end or 0) if rows is not None else (False, "no page data")
            say(ok, "FRAGMENT %s: %r %s" % (t, p, "is read by the page's reader" if ok else "is NOT read: " + why))

    for h, words in anchors:
        kv = dict(p.split("=", 1) for p in h.partition("#")[2].split("&") if "=" in p)
        claims = []
        if "results" in words:
            claims.append(("results", kv.get("view") == "results"))
        m = re.search(r"\bcycle (\d+)", words)
        if m:
            claims.append(("cycle " + m.group(1), kv.get("cycle") == m.group(1)))
        if re.search(r"\bboth\b", words):
            claims.append(("both", kv.get("row") == "both"))
        say(bool(claims) and all(ok for _, ok in claims), "TEXT %r -> %s: %s" % (
            words, h, ", ".join("%s %s" % (c, "agrees" if ok else "DISAGREES") for c, ok in claims) or
            "the words name no view, cycle or row"))
    return out, bad


def check(root, tracked=None, with_t22=True):
    if tracked is None:
        tracked = T22.tracked_files(root)
    out, bad = [], 0
    if with_t22:
        o, b = T22.check(root, tracked)
        out += ["T22 " + l for l in o]
        bad += b
    if not os.path.isfile(os.path.join(root, ROOT)):
        raise T20.Missing("%s is missing" % ROOT)
    o, b = check_root(root, tracked)
    return out + o, bad + b


def main(argv):
    ap = argparse.ArgumentParser(allow_abbrev=False)
    ap.add_argument("--root", default=".")
    a = ap.parse_args(argv)
    try:
        out, bad = check(a.root)
    except T20.Missing as e:
        print("claims_check: %s" % e)
        print("A1=INCONCLUSIVE (an input is missing)")
        return 2
    for l in out:
        print(l)
    print("CHECKS %d, FAILED %d" % (len(out), bad))
    print("A1=%s" % ("PASS" if bad == 0 else "FAIL"))
    return 0 if bad == 0 else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
