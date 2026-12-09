"""Full Federal Register titles for presidential documents and agency guidance whose names Lexifina's Lean files cut at
120 characters.

    python3 scripts/fetch_fr_titles.py <lean-us-law raw dir> <out.json>

Lexifina names each presidential instrument and guidance document in a doc comment taken from the Federal Register
API's `title` (whitespace collapsed, cut to 120 characters). For every unit whose doc comment is exactly 120 characters,
this asks the same API for the title: by document number (memoranda, determinations, notices, guidance) or, for
executive orders and proclamations, which Lexifina keys by their number, from the full lists of each. It writes every
title found for each unit; build_headings.py accepts one only when its first 120 characters equal the doc comment.
"""
import json, re, sys, time, urllib.parse, urllib.request
from pathlib import Path

API = "https://www.federalregister.gov/api/v1/documents"
RAW, OUT = Path(sys.argv[1]), Path(sys.argv[2])
DOC = re.compile(r'/-- (.*?) -/\s*\nnoncomputable def «[^»]+» : Sec := ⟨"([^"]+)"', re.S)


def get(url):
    for i in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "faultsinthelaw.org build"}), timeout=120) as r:
                return json.loads(r.read().decode("utf-8"))
        except Exception as e:  # noqa: BLE001 (retried, then reported)
            print("retry", i + 1, url[:160], e, flush=True)
            time.sleep(3 * (i + 1))
    sys.exit(f"failed: {url}")


def norm(s):
    return re.sub(r"\s+", " ", s or "").strip()


cut = {}
for corpus in ("Pres", "Guid"):
    for f in sorted((RAW / "UsLaw" / corpus).rglob("*.lean")):
        for m in DOC.finditer(f.read_text(encoding="utf-8")):
            if len(m.group(1)) == 120:
                cut[m.group(2)] = m.group(1)
print(len(cut), "names cut at 120 characters", flush=True)

found = {sid: [] for sid in cut}
by_doc = {}
for sid in cut:
    kind, key = sid.split("/")[-2], sid.split("/")[-1]
    if sid.startswith("/us/fr/") or kind in ("memo", "det", "notice"):
        by_doc[key] = sid
keys = sorted(by_doc)
for k in range(0, len(keys), 20):
    batch = keys[k:k + 20]
    q = urllib.parse.urlencode([("fields[]", "document_number"), ("fields[]", "title")])
    d = get(f"{API}/{','.join(urllib.parse.quote(x) for x in batch)}.json?{q}")
    for r in d.get("results", [d] if "document_number" in d else []):
        if r.get("document_number") in by_doc:
            found[by_doc[r["document_number"]]].append(norm(r.get("title")))
    time.sleep(0.4)

for kind, field, ptype in (("eo", "executive_order_number", "executive_order"), ("proc", "proclamation_number", "proclamation")):
    want = {sid.rsplit("/", 1)[1]: sid for sid in cut if f"/us/pres/{kind}/" in sid}
    if not want:
        continue
    q = urllib.parse.urlencode([("per_page", "1000"), ("order", "oldest"), ("fields[]", "document_number"), ("fields[]", "title"),
                                ("fields[]", field), ("conditions[type][]", "PRESDOCU"), ("conditions[presidential_document_type][]", ptype)])
    url = f"{API}.json?{q}"
    while url:
        d = get(url)
        for r in d.get("results", []):
            n = str(r.get(field) or "")
            if n in want:
                found[want[n]].append(norm(r.get("title")))
        url = d.get("next_page_url")
        time.sleep(0.6)

OUT.write_text(json.dumps(found, indent=0, ensure_ascii=False), encoding="utf-8")
print(sum(1 for v in found.values() if v), "of", len(found), "have a title from the Federal Register")
