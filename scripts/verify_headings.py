"""Check every section heading the site shows against its source, without the code that built them.

    python3 scripts/verify_headings.py <xml_uscAll@119-149.zip> <eCFR structure dir> <PLAW-119-public.zip> <lean-us-law raw dir>

Shares no code with build_headings.py and does not read data/headings.json: it reads the headings as shipped in
site-data/web/g/*.json and site-data/web/pairs/*.json and compares each one, in full, with
- the U.S. Code: every <section> of release point 119-149, found with XPath (not inside a note, a quotation, a table of
  contents or a quoted provision), its <heading> with footnotes taken out; the in-force one where several carry a number;
- the CFR: the eCFR *structure* API at 2026-12-03 (a different eCFR product from the full XML the build read): each
  section's label_description; each appendix's label less its designation;
- statutes, presidential instruments, guidance and Supreme Court holdings: the doc comment in Lexifina's Lean files, which
  a name must equal or, where the comment is cut at 120 characters, begin with; a completed name must also be a heading
  found word for word in the Code's notes or the 119th Congress's laws, or the title the Federal Register API gives now
  for that document (asked afresh here).
Then: every section named in a pair panel carries the same heading as its row, and totals.json counts them right.
Exits 1 on any difference it cannot account for, and prints each one.
"""
import collections, glob, html, json, os, re, sys, time, unicodedata, urllib.parse, urllib.request, zipfile
from lxml import etree

ZIP_USC, STRUCT, ZIP_PL, RAW = sys.argv[1:5]
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WEB = os.path.join(ROOT, "site-data", "web")
bad = []


def check(ok, what, detail=None):
    print(("ok    " if ok else "FAIL  ") + what)
    if not ok:
        bad.append(what)
        for d in (detail or [])[:12]:
            print("        ", d)


def ws(s):
    return " ".join((s or "").split())


def words(s):
    """A heading's words: tags taken out (the site keeps <sub> and <sup>, the eCFR also marks italics), entities read."""
    return ws(html.unescape(re.sub(r"</?[A-Za-z][^>]*>", "", s or "")))


# ---- what the site ships
rows, pairs_seen = {}, []
for f in sorted(glob.glob(os.path.join(WEB, "g", "*.json"))):
    d = json.load(open(f, encoding="utf-8"))
    iu, iname = d["fields"].index("unit"), d["fields"].index("name")
    for r in d["rows"]:
        rows[r[iu]] = r[iname]
for f in sorted(glob.glob(os.path.join(WEB, "pairs", "*.json"))):
    for a, recs in json.load(open(f, encoding="utf-8")).items():
        for b, rec in recs.items():
            for side in ("to", "frm"):
                pairs_seen += [(x[2], x[3]) for x in rec.get(side, [])]
as_list = lambda n: n if isinstance(n, list) else ([n] if n else [])
by_corpus = collections.defaultdict(list)
for u in rows:
    by_corpus[u.split("/")[2]].append(u)
print({c: len(v) for c, v in sorted(by_corpus.items())}, "sections on the map")

# ---- U.S. Code, by XPath
U = "http://xml.house.gov/schemas/uslm/1.0"
X = {"u": U}
SECS = etree.XPath("//u:section[@identifier][not(ancestor::u:note or ancestor::u:notes or ancestor::u:quotedContent or "
                   "ancestor::u:toc or ancestor::u:layout or ancestor::u:table or ancestor::u:sourceCredit or ancestor::u:meta)]",
                   namespaces=X)
HEADTEXT = etree.XPath("u:heading//text()[not(ancestor::u:note) and not(ancestor::u:ref[@class='footnoteRef'])]", namespaces=X)
usc = collections.defaultdict(list)
z = zipfile.ZipFile(ZIP_USC)
for name in sorted(n for n in z.namelist() if n.endswith(".xml")):
    tree = etree.parse(z.open(name), etree.XMLParser(huge_tree=True))
    for s in SECS(tree):
        # a provision quoted in the words of the Code ("... to read as follows: “§ 12. ..."), not one of its sections
        num = s.find(f"{{{U}}}num")
        if num is not None and "".join(num.itertext()).lstrip().startswith("“"):
            continue
        anc = [s] + list(s.iterancestors())
        live = all((a.get("status") or "in-force") == "in-force" for a in anc)
        h = ws("".join(HEADTEXT(s)))
        for ident in s.get("identifier").split():
            usc[ident.replace("–", "-")].append((h, live))
diff = []
for u in by_corpus["usc"]:
    els = usc.get(u, [])
    live = [h for h, ok in els if ok] or [h for h, _ in els]
    want = list(dict.fromkeys(h for h in live if h))
    if want != [words(x) for x in as_list(rows[u])]:
        diff.append((u, rows[u], want))
check(not diff, f"U.S. Code: all {len(by_corpus['usc']):,} section headings equal release point 119-149's", diff)

# ---- CFR, from the eCFR structure API
def cfrnorm(s):
    """The structure API's description as words, sub- and superscripts kept: footnote marks (<sup>) at the end dropped,
    as the API itself drops most; a combining macron set on its letter."""
    s = re.sub(r"\s*\u0304", "\u0304", s or "")
    s = html.unescape(re.sub(r"</?(?:em|strong|i|b|span)[^>]*>", "", s))
    return unicodedata.normalize("NFC", ws(s))


def sansup(s):
    return words(re.sub(r"<sup>[^<]*</sup>", "", s))


struct = {}
for f in sorted(glob.glob(os.path.join(STRUCT, "title-*.json"))):
    t = re.search(r"title-(\d+)", f).group(1)

    def walk(n, part):
        typ = n.get("type")
        if typ == "part":
            part = n.get("identifier")
        if typ == "section":
            struct[f"/us/cfr/t{t}/s{n.get('identifier')}"] = cfrnorm(n.get("label_description"))
        elif typ == "appendix":
            ident = ws(n.get("identifier"))
            key = f"/us/cfr/t{t}/p{part}/app-{re.sub(r'[^A-Za-z0-9]+', '-', ident).strip('-')[:60]}"
            desc = cfrnorm(n.get("label_description"))
            if desc.lower().startswith(ident.lower()):
                desc = re.sub(r"^\s*[—–:.-]\s*", "", desc[len(ident):]).strip()
            struct[key] = desc
        for c in n.get("children") or []:
            walk(c, part)
    walk(json.load(open(f, encoding="utf-8")), None)
same, differ, absent, unnamed_ok, unnamed_differ = 0, [], 0, 0, []
for u in by_corpus["cfr"]:
    got = rows[u]
    if u not in struct:
        absent += 1
        continue
    s = struct[u]
    if got:
        g = as_list(got)
        # subscripts must match as marked; superscripts are compared as words, because the site leaves out the
        # footnote marks the API keeps in mid-heading ("Quantities<sup>1</sup> of ...") and the two cannot be told apart
        if [re.sub(r"<sup>[^<]*</sup>", "", x).replace(" </sub>", "</sub>") for x in g] == [re.sub(r"<sup>[^<]*</sup>", "", s)] \
                or [sansup(x) for x in g] == [sansup(s)]:
            same += 1
        else:
            differ.append((u, got, s))
    else:
        if not sansup(s):
            unnamed_ok += 1
        else:
            unnamed_differ.append((u, s))
print(f"      CFR: {same:,} headings equal the structure API's; {unnamed_ok} unnamed where it has none; "
      f"{absent:,} not listed there by that identifier (ranges, reserved and renumbered)")
alnum = lambda x: re.sub(r"[^0-9a-z]", "", words(x).lower())


def explained(u, got, s):
    """Why the site's heading may differ from the structure API's, each case looked at by hand:
    - the same words but for dashes, spaces or a fraction slash ("13/16" and "13⁄16");
    - the API keeps the number ("§ 42.1 [Reserved]", "(Rule 1) Authority ...", "27 Authority ..." where the identifier
      has a space) or the site keeps a head whole that does not open with its designation: one ends the other;
    - the API drops the first word when the head has no space after "§" ("§15.2   Establishment of standards." read
      as "of standards."): again one ends the other;
    - two markup slips in the source, which the site cleans and the API does not: "§thnsp;8.2" (42 CFR 8.2, the API
      gives nothing) and a stray "-->" after 7 CFR 301.81-6's head;
    - an appendix whose head is only its designation, longer than the 60 characters its identifier keeps: the site
      shows the designation whole, the API counts it as no description."""
    a, b = alnum(" ".join(as_list(got))), alnum(s)
    long_designation = not b and len(re.sub(r"[^A-Za-z0-9]+", "-", words(got)).strip("-")) > 60 \
        and alnum(u.rsplit("/app-", 1)[-1]) == a[:len(alnum(u.rsplit("/app-", 1)[-1]))]
    return a == b or (b and (a.endswith(b) or b.endswith(a))) or long_designation \
        or (u, b) in {("/us/cfr/t42/s8.2", ""), ("/us/cfr/t7/s301.81-6", "complianceagreements")}


odd = [d for d in differ if not explained(*d)]
for u, got, s in differ:
    print("      explained", u, "|", got, "|", s)
check(not odd, f"CFR: every heading equals the eCFR structure API's, or differs for a reason listed in explained() ({len(differ)} do)", odd)
# a section the site leaves unnamed: the API gives nothing either, or only its designation again ("1 to Part 126")
slug = lambda u: alnum(u.rsplit("/", 1)[1].replace("-", " "))
unnamed_odd = [(u, x) for u, x in unnamed_differ if not (alnum(x) and alnum(x) in slug(u))]
check(not unnamed_odd, "CFR: no section left unnamed that the structure API names", unnamed_odd)

# ---- names from Lexifina's Lean files
DOC = re.compile(r'/-- (.*?) -/\s*\nnoncomputable def «[^»]+» : Sec := ⟨"([^"]+)"', re.S)
doc = {}
for corpus in ("Stat", "Pres", "Guid", "Scotus"):
    for f in sorted(glob.glob(os.path.join(RAW, "UsLaw", corpus, "**", "*.lean"), recursive=True)):
        for m in DOC.finditer(open(f, encoding="utf-8").read()):
            doc[m.group(2).replace("–", "-")] = m.group(1)
esc = lambda h: ws(h).replace("-/", "- /").replace("/-", "/ -")
heads = set()
for name in z.namelist():
    if name.endswith(".xml"):
        for ev, el in etree.iterparse(z.open(name), tag=f"{{{U}}}heading", huge_tree=True):
            heads.add(ws("".join(el.itertext())))
            el.clear()
zp = zipfile.ZipFile(ZIP_PL)
for name in zp.namelist():
    if name.endswith(".xml"):
        for el in etree.parse(zp.open(name)).iter("{*}heading"):
            heads.add(ws("".join(el.itertext())))
wrong, completed = [], collections.defaultdict(list)
for c in ("pl", "pres", "fr", "scotus"):
    for u in by_corpus[c]:
        n, d = rows[u], doc.get(u)
        if not n:
            if d:
                wrong.append((u, "unnamed, but Lexifina's file names it", d))
            continue
        if not d:
            wrong.append((u, "named, but Lexifina's file does not", n))
        elif len(d) < 120:
            if esc(n) != d:
                wrong.append((u, n, d))
        elif esc(n)[:120] != d:
            wrong.append((u, n, d))
        elif n != d:
            completed[c].append(u)
check(not wrong, "statutes, presidential instruments, guidance, Supreme Court: every name equals Lexifina's own, or completes it", wrong)
nf = [u for u in completed["pl"] if rows[u] not in heads]
check(not nf, f"statutes: each of {len(completed['pl'])} completed names is a heading, word for word, in the Code's notes or the 119th Congress's laws", nf)

API = "https://www.federalregister.gov/api/v1/documents"


def get(url):
    for i in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "faultsinthelaw.org check"}), timeout=120) as r:
                return json.loads(r.read().decode("utf-8"))
        except Exception as e:  # noqa: BLE001
            print("      retry", e)
            time.sleep(3 * (i + 1))
    sys.exit("Federal Register API unreachable")


fr_title = {}
done = completed["pres"] + completed["fr"]
docs = {u.rsplit("/", 1)[1]: u for u in done if u.startswith("/us/fr/") or u.split("/")[3] in ("memo", "det", "notice")}
ks = sorted(docs)
for k in range(0, len(ks), 20):
    q = urllib.parse.urlencode([("fields[]", "document_number"), ("fields[]", "title")])
    d = get(f"{API}/{','.join(urllib.parse.quote(x) for x in ks[k:k + 20])}.json?{q}")
    for r in d.get("results", []):
        fr_title.setdefault(docs.get(r["document_number"]), set()).add(ws(r.get("title")))
for kind, field, ptype in (("eo", "executive_order_number", "executive_order"), ("proc", "proclamation_number", "proclamation")):
    want = {u.rsplit("/", 1)[1]: u for u in done if f"/us/pres/{kind}/" in u}
    url = f"{API}.json?" + urllib.parse.urlencode([("per_page", "1000"), ("fields[]", "title"), ("fields[]", field),
                                                   ("conditions[type][]", "PRESDOCU"), ("conditions[presidential_document_type][]", ptype)])
    while url and want:
        d = get(url)
        for r in d.get("results", []):
            if str(r.get(field)) in want:
                fr_title.setdefault(want[str(r.get(field))], set()).add(ws(r.get("title")))
        url = d.get("next_page_url")
nf = [(u, rows[u]) for u in done if rows[u] not in fr_title.get(u, set()) and rows[u] not in heads]
check(not nf, f"presidential instruments and guidance: each of {len(done)} completed names is the Federal Register's title "
              "for that document (or, for an order set out in the Code's notes, the note's heading)", nf)

# ---- pair panels and totals
pd = [(u, n, rows.get(u)) for u, n in pairs_seen if rows.get(u) != n]
check(not pd, f"pair panels: all {len(pairs_seen):,} sections named most carry their row's heading", pd)
tot = json.load(open(os.path.join(WEB, "totals.json")))
cnt = collections.Counter(u.split("/")[2] for u, n in rows.items() if n)
check({k: v for k, v in tot.get("sections_with_heading", {}).items() if v} == dict(sorted(cnt.items())) and tot.get("sections_on_map") == len(rows),
      f"totals.json: {sum(cnt.values()):,} of {len(rows):,} sections on the map carry a heading", [tot.get("sections_with_heading"), dict(cnt)])
two = [u for u, n in rows.items() if isinstance(n, list)]
print("      sections with two headings (two sections in force share the number):", two)
sys.exit(1 if bad else 0)
