#!/usr/bin/env python3
"""TAG-DUP-TYPE family watchdog counter (read-only).

Counts how many files carry the redundant "type value also in tags" frontmatter
(TAG-DUP-TYPE) — the noise family that dilutes the 235-row WARN report. Mirrors
schema_check.py's detection exactly so the number is the same one the gate sees.

Usage:
  python3 tagdup_check.py <vault根> [--json]
Prints:  tagdup_family=<N>  headroom_to_500=<500-N>  threshold=500
Exit code: 0 always (read-only); the SCHEDULED caller decides on >=threshold.
"""
import re, glob, os, sys, json

THRESHOLD = 500

def main():
    argv = [a for a in sys.argv[1:] if a != "--json"]
    root = argv[0] if argv else "."
    as_json = "--json" in sys.argv
    n = 0
    files_with_tt = 0
    for f in glob.glob(os.path.join(root, "**", "*.md"), recursive=True):
        rel = os.path.relpath(f, root)
        if rel.startswith("99-附件") or ".bak" in f:
            continue
        try:
            txt = open(f, encoding="utf-8").read()
        except Exception:
            continue
        m = re.search(r"^---\n(.*?)\n---", txt, re.S)
        if not m:
            continue
        fm = m.group(1)
        ty = re.search(r"^type:\s*(\S+)", fm, re.M)
        tg = re.search(r"^tags:\s*\[([^\]]*)\]", fm, re.M)
        if not ty or not tg:
            continue
        files_with_tt += 1
        tags = [x.strip().strip("\"'") for x in tg.group(1).split(",") if x.strip()]
        if ty.group(1) in tags:
            n += 1
    headroom = THRESHOLD - n
    trig = n >= THRESHOLD
    if as_json:
        print(json.dumps({"family": "TAG-DUP-TYPE", "count": n,
                          "files_with_type_tags": files_with_tt,
                          "threshold": THRESHOLD, "headroom": headroom,
                          "trigger": trig}))
    else:
        print(f"TAG-DUP-TYPE family={n}  (files w/ type+tags={files_with_tt})  "
              f"threshold={THRESHOLD}  headroom={headroom}  "
              f"{'TRIGGERED -> run tagdup_sweep.py --apply' if trig else 'not triggered, keep deferring'}")

if __name__ == "__main__":
    main()
