"""Check the examples quoted on the home page against Lexifina's data and the official text.

    python3 scripts/check_examples.py <xml_uscAll@119-149.zip> <eCFR full XML dir>

For each example in index.html (<ul class="exl">): the fault it names is in data/faults.csv and sits on the section it
links to (or, for a law held unconstitutional, on that law: PASPA is 28 U.S.C. 3701-3704); the words it quotes, with the
proofreader's marks taken out, appear word for word in that section of the official text the build read (the U.S. Code
at release point 119-149, the eCFR at 2026-12-03); its links go only to the official publishers; and the family, kind
and basis it is labelled with (data-fam, data-kind, data-basis) are the ones faults.csv gives. Exits 1 on any
failure. Run it after changing an example.
"""
import csv, html, os, re, sys, zipfile
import xml.etree.ElementTree as ET
from html.parser import HTMLParser

ZIP_USC, ECFR = sys.argv[1:3]
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HOSTS = {"www.ecfr.gov", "www.govinfo.gov", "www.federalregister.gov", "constitution.congress.gov"}
SAME_LAW = {("/us/usc/t28/s3701", "/us/usc/t28/s3702")}   # the fault is filed on PASPA's first section, where the map link (data-map) goes
ws = lambda s: re.sub(r"\s+", " ", s or "").strip()


class Ex(HTMLParser):
    """Collects each example: its data attributes, quote (minus .ins and .vh, the marks) and links."""
    def __init__(self):
        super().__init__()
        self.items, self.cur, self.inq, self.skip, self.depth = [], None, False, 0, 0

    def handle_starttag(self, tag, a):
        a = dict(a)
        if tag == "li" and "data-fault" in a:
            self.cur = {"fault": a["data-fault"], "unit": a["data-unit"], "g": a["data-g"], "q": "", "links": [],
                        "cls": (a.get("data-fam"), a.get("data-kind"), a.get("data-basis"))}
            self.items.append(self.cur)
        if self.cur is None:
            return
        if tag == "p" and a.get("class") == "q":
            self.inq = True
        if self.inq and tag == "span" and (self.skip or a.get("class") in ("ins", "vh")):
            self.skip += 1
        if tag == "a":
            self.cur["links"].append(a.get("href", ""))

    def handle_endtag(self, tag):
        if tag == "span" and self.skip:
            self.skip -= 1
        if tag == "p":
            self.inq = False
        if tag == "li":
            self.cur = None

    def handle_data(self, d):
        if self.inq and not self.skip:
            self.cur["q"] += d


p = Ex()
p.feed(open(os.path.join(ROOT, "index.html"), encoding="utf-8").read())
faults = {r["id"]: r for r in csv.DictReader(open(os.path.join(ROOT, "data", "faults.csv"), encoding="utf-8"))}


def section_text(unit):
    m = re.match(r"/us/(usc|cfr)/t(\w+)/s(.+)$", unit)
    corpus, t, s = m.groups()
    if corpus == "cfr":
        for ev, el in ET.iterparse(os.path.join(ECFR, f"title-{t}.xml")):
            if el.tag.startswith("DIV") and el.get("TYPE") == "SECTION":
                if re.sub(r"^§+\s*", "", ws(el.get("N"))) == s:
                    return ws("".join(el.itertext()))
                el.clear()
    else:
        z = zipfile.ZipFile(ZIP_USC)
        U = "{http://xml.house.gov/schemas/uslm/1.0}"
        for ev, el in ET.iterparse(z.open(f"usc{int(t):02d}.xml")):
            if el.tag == U + "section" and el.get("identifier") == unit:
                for n in el.findall(".//" + U + "notes"):
                    for c in list(n):
                        n.remove(c)
                return ws("".join(el.itertext()))
    return ""


bad = 0
for e in p.items:
    f = faults.get(e["fault"])
    fu = f and re.match(r"/us/(?:usc|cfr)/t\w+/s[^/]+", f["provision_id"]).group(0)
    q = ws(html.unescape(e["q"])).strip("“”\"")
    text = section_text(e["unit"])
    ok_fault = bool(f) and (fu == e["unit"] or (fu, e["unit"]) in SAME_LAW)
    ok_quote = bool(q) and q in text
    ok_links = all(re.match(r"https://([^/?#]+)", u) and re.match(r"https://([^/?#]+)", u).group(1) in HOSTS for u in e["links"])
    # the label the page puts above it: family, kind and how it was found, as faults.csv has them
    ok_cls = bool(f) and e["cls"] == (f["family"], f["kind"], f["basis"])
    good = ok_fault and ok_quote and ok_links and ok_cls
    bad += not good
    print(("ok    " if good else "FAIL  ") + f"{e['unit']}: fault {e['fault']} {'on it' if ok_fault else 'NOT on it'}; "
          f"quote {'in' if ok_quote else 'NOT in'} the official text; links {'official' if ok_links else 'NOT official'}; "
          f"labelled {'/'.join(map(str, e['cls']))}{'' if ok_cls else ' but faults.csv says ' + ('/'.join((f['family'], f['kind'], f['basis'])) if f else 'nothing')}")
    if not ok_quote:
        print("        quote:", q)
print(f"{len(p.items)} examples checked")
sys.exit(1 if bad or not p.items else 0)
