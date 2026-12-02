#!/usr/bin/env python3
"""Match raw shoot clips to scripts (or products) using their transcripts.

Inputs:
  --scripts  a text or markdown file. Each script starts with a heading line
             "## <folder name>" and is followed by the lines the creator says.
             For product mode, give one heading per product and list the words
             that identify it (name, colour, pattern) under it.
  --tx       a folder of transcripts, one .txt per clip, named <clip>.txt
             (for example C0754.txt for C0754.mp4).

Output: a CSV plan with one row per clip:
  clip, folder, subfolder, role, score, runner_up, runner_up_score, words, note

  role is "A-roll" when the clip has enough speech, otherwise "check by eye"
  (product shot or B-roll; you decide from the thumbnail).
  folder is "_unsure" when the best and second-best scores are too close.

Nothing is moved by the matching run. Edit the plan by hand (fill folder and
subfolder for the rows marked "check by eye" or "_unsure"), then run again with
--apply --src --dest. The apply run reads your edited plan and does not
re-match. Files are copied, unless you add --move.

Usage:
  python3 match_clips.py --scripts scripts.md --tx tx/ --out plan.csv
  python3 match_clips.py --scripts scripts.md --tx tx/ --out plan.csv \
      --apply --src raw/ --dest sorted/
"""
import argparse
import csv
import os
import re
import shutil
import sys
from collections import Counter

STOP = set("""a an the and or but if then so to of in on at for with from by is are was were be been
it its this that these those i you he she we they me my your our their his her them us do does did
not no yes just very really like get got have has had will would can could should what which who
how when where why all any some more most one two three about into out up down over than too also
okay ok um uh yeah hai hain ki ka ke ko se mein toh bhi aur ye yeh woh""".split())

VIDEO_EXT = {".mp4", ".mov", ".m4v", ".mxf", ".avi", ".mkv", ".mts"}


def words(text):
    return [w for w in re.findall(r"[a-z0-9']+", text.lower()) if w not in STOP and len(w) > 1]


def grams(ws):
    c = Counter(ws)
    c.update(" ".join(p) for p in zip(ws, ws[1:]))
    return c


def load_scripts(path):
    scripts, name, buf = {}, None, []
    with open(path, encoding="utf-8") as f:
        for line in f:
            m = re.match(r"^#{1,3}\s+(.+?)\s*$", line)
            if m:
                if name:
                    scripts[name] = " ".join(buf)
                name, buf = m.group(1), []
            elif name:
                buf.append(line.strip())
    if name:
        scripts[name] = " ".join(buf)
    return {k: grams(words(v)) for k, v in scripts.items() if v.strip()}


def score(clip_grams, script_grams):
    if not clip_grams:
        return 0.0
    shared = sum(min(n, script_grams.get(g, 0)) * (2 if " " in g else 1) for g, n in clip_grams.items())
    total = sum(n * (2 if " " in g else 1) for g, n in clip_grams.items())
    return shared / total if total else 0.0


def main():
    ap = argparse.ArgumentParser(description="Match raw shoot clips to scripts or products using transcripts.")
    ap.add_argument("--scripts", required=True, help="scripts file with '## <folder name>' headings")
    ap.add_argument("--tx", required=True, help="folder of <clip>.txt transcripts")
    ap.add_argument("--out", default="plan.csv", help="CSV plan to write (default plan.csv)")
    ap.add_argument("--min-words", type=int, default=6, help="spoken words needed to count a clip as A-roll (default 6)")
    ap.add_argument("--margin", type=float, default=0.05, help="best score must beat runner-up by this much, else _unsure (default 0.05)")
    ap.add_argument("--apply", action="store_true", help="copy clips into folders from the plan")
    ap.add_argument("--move", action="store_true", help="with --apply, move instead of copy")
    ap.add_argument("--src", help="folder holding the raw clips (needed with --apply)")
    ap.add_argument("--dest", help="folder to build the sorted tree in (needed with --apply)")
    a = ap.parse_args()

    if a.apply:
        return apply_plan(a)

    scripts = load_scripts(a.scripts)
    if not scripts:
        print("No scripts found. Each script must start with a line like '## 01 Morning routine'.")
        return 1

    rows = []
    for fn in sorted(os.listdir(a.tx)):
        if not fn.endswith(".txt"):
            continue
        clip = fn[:-4]
        with open(os.path.join(a.tx, fn), encoding="utf-8") as f:
            text = f.read()
        ws = words(text)
        spoken = len(re.findall(r"[a-z0-9']+", text.lower()))  # all words, stop words included
        g = grams(ws)
        ranked = sorted(((score(g, s), n) for n, s in scripts.items()), reverse=True)
        best_s, best = ranked[0]
        ru_s, ru = ranked[1] if len(ranked) > 1 else (0.0, "")
        if spoken < a.min_words:
            role, folder, note = "check by eye", "", "little or no speech: product shot or B-roll"
        elif best_s < 0.15:
            role, folder, note = "A-roll", "_unsure", "speech does not match any script well"
        elif best_s - ru_s < a.margin:
            role, folder, note = "A-roll", "_unsure", f"close between '{best}' and '{ru}'"
        else:
            role, folder, note = "A-roll", best, ""
        rows.append([clip, folder, "A-roll" if role == "A-roll" else "", role, f"{best_s:.2f}", ru, f"{ru_s:.2f}", spoken, note])

    with open(a.out, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["clip", "folder", "subfolder", "role", "score", "runner_up", "runner_up_score", "words", "note"])
        w.writerows(rows)

    counts = Counter((r[1] or "(by eye)") for r in rows)
    print(f"{len(rows)} clips -> {a.out}")
    for k, v in sorted(counts.items()):
        print(f"  {k}: {v}")
    print("Next: open the plan, fill folder and subfolder (A-roll, Product shots, B-roll) for every")
    print("'check by eye' and '_unsure' row, then run again with --apply --src --dest.")
    return 0


def apply_plan(a):
    """Copy or move clips using the plan CSV as edited by a person. Does not re-match."""
    if not (a.src and a.dest):
        print("--apply needs --src and --dest")
        return 1
    if not os.path.exists(a.out):
        print(f"No plan at {a.out}. Run without --apply first.")
        return 1
    files = {os.path.splitext(n)[0]: n for n in os.listdir(a.src) if os.path.splitext(n)[1].lower() in VIDEO_EXT}
    with open(a.out, newline="", encoding="utf-8") as f:
        plan = list(csv.DictReader(f))
    done = skipped = 0
    for r in plan:
        if not r["folder"] or r["folder"] == "_unsure" or r["clip"] not in files:
            skipped += 1
            continue
        sub = (r.get("subfolder") or "").strip()
        if not sub:
            skipped += 1
            continue
        target = os.path.join(a.dest, r["folder"], sub)
        os.makedirs(target, exist_ok=True)
        src = os.path.join(a.src, files[r["clip"]])
        (shutil.move if a.move else shutil.copy2)(src, os.path.join(target, files[r["clip"]]))
        done += 1
    print(f"{'Moved' if a.move else 'Copied'} {done} clips; skipped {skipped} (no folder or subfolder, _unsure, or file not found).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
