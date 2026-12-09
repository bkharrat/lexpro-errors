"""Spot-check section headings against a different official edition, fetched live from govinfo.

    python3 scripts/spot_check_headings.py [sample size, default 60]

verify_headings.py checks every heading against the sources Lexifina's build read. This draws a fixed random sample of
U.S. Code and CFR sections from site-data/web/g and compares each heading with govinfo's annual editions (the U.S. Code
of 2024 in HTML, the CFR's latest annual edition in XML): products made separately from the release point and the eCFR.
A difference is printed with both texts; one is expected only where a heading was changed after that edition.
"""
import glob, html, json, os, random, re, sys, time, urllib.request

N = int(sys.argv[1]) if len(sys.argv) > 1 else 60
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
rows = []
for f in sorted(glob.glob(os.path.join(ROOT, "site-data", "web", "g", "*.json"))):
    if os.path.basename(f).startswith(("usc-", "cfr-")):
        d = json.load(open(f, encoding="utf-8"))
        iu, ilab, iname = d["fields"].index("unit"), d["fields"].index("label"), d["fields"].index("name")
        rows += [(r[iu], r[ilab], r[iname]) for r in d["rows"] if isinstance(r[iname], str) and r[iname]
                 and re.fullmatch(r"/us/(usc|cfr)/t\d+/s[0-9A-Za-z.\-]+", r[iu]) and r[iname] != "[Reserved]"]
rng = random.Random(20261209)
sample = rng.sample([r for r in rows if "/usc/" in r[0]], N // 2) + rng.sample([r for r in rows if "/cfr/" in r[0]], N - N // 2)
words = lambda s: re.sub(r"[^0-9a-z]", "", html.unescape(re.sub(r"<[^>]+>", "", s or "")).lower())


def get(url):
    for i in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "faultsinthelaw.org check"}), timeout=60) as r:
                return r.read().decode("utf-8", "replace")
        except Exception as e:  # noqa: BLE001
            err = e
            time.sleep(2 * (i + 1))
    return f"ERROR {err}"


same, diff, miss = 0, [], []
for u, label, name in sample:
    t, s = re.match(r"/us/\w+/t(\d+)/s(.+)$", u).groups()
    if "/usc/" in u:
        page = get(f"https://www.govinfo.gov/link/uscode/{t}/{s}?type=usc&year=mostrecent&link-type=html")
        m = re.search(r'<h3 class="section-head">(.*?)</h3>', page, re.S)
        theirs = re.sub(r"^\s*(?:&sect;|§)\s*[^ ]+\.\s*", "", html.unescape(m.group(1).replace("&sect;", "§"))) if m else None
    else:
        part, sec = s.split(".", 1) if "." in s else (s, "")
        page = get(f"https://www.govinfo.gov/link/cfr/{t}/{part}?sectionnum={sec}&year=mostrecent&link-type=xml")
        m = re.search(r"<SUBJECT>(.*?)</SUBJECT>", page, re.S)
        theirs = m.group(1) if m else None
    if theirs is None:
        miss.append((label, name))
    elif words(theirs) == words(name):
        same += 1
    else:
        diff.append((label, name, re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", theirs)).strip()))
    time.sleep(0.3)
print(f"{same} of {len(sample)} headings equal govinfo's annual edition; {len(diff)} differ; {len(miss)} not found there")
for d in diff:
    print("  differ:", d[0], "| site:", d[1], "| govinfo:", d[2])
for m in miss:
    print("  not in govinfo's edition:", m[0], "|", m[1])
