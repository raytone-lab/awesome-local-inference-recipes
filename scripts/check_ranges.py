#!/usr/bin/env python3
"""Warning-only: list rows whose headline speed may be only a range (range-only headlines are B).
Prints suspects for a human to check against the source; never fails and never edits data."""
import json, os, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PHRASE = re.compile(r"取(?:[\u4e00-\u9fff0-9A-Za-z ]{0,12})?(?:下限|低值|下端)|低值\s*[\d.]*\s*作主值")
DATE = re.compile(r"\d{4}-\d{1,2}(?:-\d{1,2})?|\d{1,2}月\d{1,2}日|\d{1,2}/\d{1,2}(?:/\d{2,4})?|\d{1,2}:\d{2}(?::\d{2})?")
RANGE = re.compile(r"(?<![\d.])(\d[\d,]*(?:\.\d+)?)\s*(?:[–\-~～〜]|to)\s*(\d[\d,]*(?:\.\d+)?)(?![\d.])")
# Rows a human checked against the source: the headline is a single value for the recorded workload.
REVIEWED = {
    "x-121": "55–57 is ordinary mixed requests; the headline has its own evidence",
    "comm-130": "reviewed in the 2026-12 range audit",
    "comm-417": "reviewed in the 2026-12 range audit",
    "comm-320": "79.5 is the short-prompt median of 3 repeats; 69.9–84.3 is the spread",
    "comm-1283": "the range is a date span",
    "text-019": "the source gives a lifetime mean of 42.39 tok/s for the same run",
    "comm-399": "229.7/237.6 are two single runs, not a range",
}

def suspects(rows):
    out = []
    for r in rows:
        if r["id"] in REVIEWED or r.get("tok_s") is None: continue
        hits = [m.group(0) for m in PHRASE.finditer(r.get("metric") or "")]
        for field in ("metric", "source_note"):
            text = DATE.sub(" ", r.get(field) or "")
            hits += [m.group(0) for m in RANGE.finditer(text) if float(m.group(1).replace(",", "")) == float(r["tok_s"])]
        if hits: out.append((r["id"], r["tok_s"], hits))
    return out

def main():
    rows = json.load(open(os.path.join(ROOT, "data/recipes.json"), encoding="utf-8"))
    found = suspects(rows)
    for rid, tok, hits in found: print(f"warning: {rid} tok_s={tok:g} may be a range end: {' | '.join(dict.fromkeys(hits))}")
    print(f"check_ranges: {len(found)} row(s) to check by hand (warning only)")

if __name__ == "__main__": main()
