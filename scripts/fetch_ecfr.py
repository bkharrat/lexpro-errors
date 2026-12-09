"""The eCFR as Lexifina's build read it: full XML of titles 1-50 at 2026-12-03 (lean-us-law REPRODUCE.md).

    python3 scripts/fetch_ecfr.py <out dir> [title fetched part by part from the start ...]

Writes <out>/title-N.xml. eCFR answers some large titles (40 CFR) with a gateway timeout; such a title is fetched part by
part at the same date, the parts listed by the eCFR structure API, and the parts joined in order under one <ECFR> root.
A part's XML is the same DIV5 element the whole title holds, so the sections, appendices and headings read from it are
the same. Title 35 is reserved and has no XML. Writes <out>/manifest.json: how each title was fetched and its size.
"""
import gzip, json, sys, time, urllib.error, urllib.request
from pathlib import Path

DATE = "2026-12-03"
API = "https://www.ecfr.gov/api/versioner/v1"
OUT = Path(sys.argv[1])
PARTWISE = set(sys.argv[2:])
OUT.mkdir(parents=True, exist_ok=True)


def get(url, tries=4, timeout=900):
    for i in range(tries):
        try:
            # the eCFR answers 406 to a request that does not accept gzip
            req = urllib.request.Request(url, headers={"User-Agent": "faultsinthelaw.org build", "Accept": "*/*", "Accept-Encoding": "gzip"})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                body = r.read()
                return gzip.decompress(body) if r.headers.get("Content-Encoding") == "gzip" else body
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            print("retry", i + 1, e.code, url, flush=True)
        except Exception as e:  # noqa: BLE001
            print("retry", i + 1, e, url, flush=True)
        time.sleep(5 * (i + 1))
    raise RuntimeError(url)


manifest = json.loads((OUT / "manifest.json").read_text()) if (OUT / "manifest.json").exists() else {}
for t in range(1, 51):
    f = OUT / f"title-{t}.xml"
    if f.exists() and str(t) in manifest:
        continue
    try:
        if str(t) in PARTWISE:
            raise RuntimeError("part by part")
        body = get(f"{API}/full/{DATE}/title-{t}.xml", tries=2, timeout=1500)
        if body is None:
            manifest[str(t)] = {"how": "none (reserved title)"}
            continue
        f.write_bytes(body)
        manifest[str(t)] = {"how": "whole title", "bytes": len(body)}
    except RuntimeError:
        struct = json.loads(get(f"{API}/structure/{DATE}/title-{t}.json"))
        parts = []

        def walk(n):
            if n.get("type") == "part":
                if not n.get("reserved"):
                    parts.append(n["identifier"])
                return
            for c in n.get("children") or []:
                walk(c)
        walk(struct)
        chunks, missing = [], []
        for p in parts:
            body = get(f"{API}/full/{DATE}/title-{t}.xml?part={p}", tries=8, timeout=240)
            if body is None:
                missing.append(p)
                continue
            text = body.decode("utf-8")
            chunks.append(text.split("?>", 1)[1] if text.startswith("<?xml") else text)
            time.sleep(0.3)
        f.write_text("<?xml version=\"1.0\"?>\n<ECFR>\n" + "\n".join(chunks) + "\n</ECFR>\n", encoding="utf-8")
        manifest[str(t)] = {"how": "part by part", "parts": len(parts), "missing": missing, "bytes": f.stat().st_size}
    print(t, manifest[str(t)], flush=True)
    (OUT / "manifest.json").write_text(json.dumps(manifest, indent=1))
print("done")
