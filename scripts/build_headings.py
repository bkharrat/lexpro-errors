"""Official section headings for every section on the Citations map, from the same sources and versions Lexifina's build
read.

    python3 scripts/build_headings.py <xml_uscAll@119-149.zip> <ecfr dir> <PLAW-119-public.zip> <lean-us-law raw dir> \
        <fr_titles.json> <out headings.json>

- U.S. Code: each <section>'s <heading> in release point 119-149, found the way Lexifina's usc_parse.py walks a title
  (notes, quoted provisions and tables left out; footnotes taken out of the heading; whitespace collapsed). An
  identifier with an en dash is read with a hyphen, as the rest of the build does.
- CFR: each SECTION's HEAD in the eCFR full XML at 2026-12-03, less its "§ number"; each APPENDIX's HEAD less the
  appendix's own designation, which the site already shows. Identifiers as in Lexifina's cfr_parse.py.
- Statutes outside the Code, presidential instruments, agency guidance, Supreme Court holdings: the name Lexifina's own
  Lean files give each unit (a doc comment above its definition). Those comments are cut at 120 characters; a name of
  exactly 120 characters is completed from its source only when one full heading for that same unit begins with those
  120 characters: the Code's statutory notes or the 119th Congress's public laws (rebuilt as ext_stat.py keys them), the
  Federal Register API title (fetch_fr_titles.py), or, for executive orders set out in the Code's notes, the note's
  heading. Otherwise the cut name is kept with "…" after it.
- The Constitution's provisions are named by their citations; they get no heading.

Several elements can carry one identifier: a repealed section and a new one, or two sections Congress gave the same
number. The heading of the element in force is used; when two in force differ, both are kept, in document order.
Nothing is guessed: a unit with no heading in its source gets none.
"""
import collections, json, re, sys, unicodedata, zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

ZIP_USC, ECFR, ZIP_PL, RAW, FRT, OUT = sys.argv[1:7]
stats = collections.Counter()


def local(t):
    return t.rsplit("}", 1)[-1]


def ws(s):
    return re.sub(r"\s+", " ", s or "").strip()


def dash(s):
    return s.replace("–", "-")


def esc(h):
    """A heading as Lexifina's gen_ext.py writes it into a doc comment (before cutting it to 120 characters)."""
    return ws(h).replace("-/", "- /").replace("/-", "/ -")


# ---------------------------------------------------------------- U.S. Code sections (as usc_parse.py walks a title)
NS = "{http://xml.house.gov/schemas/uslm/1.0}"
LEVELS = ["section", "subsection", "paragraph", "subparagraph", "clause", "subclause", "item", "subitem", "subsubitem"]
CONTAINERS = ["title", "subtitle", "chapter", "subchapter", "part", "subpart", "division", "subdivision"]
STRUCT = set(LEVELS) | set(CONTAINERS)
SECLEVEL = re.compile(r"^/us/usc/t[^/ ]+/s[^/ ]+/[^ ]+$")
SKIP = {"notes", "note", "sourceCredit", "quotedContent", "toc", "layout", "meta", "table"}


def structural(c):
    n = local(c.tag)
    return n in STRUCT or (n == "level" and bool(SECLEVEL.match(c.get("identifier") or "")))


def heading_text(el):
    """A heading's words without the footnotes inside it; a subscript or superscript ("NO<sub>x</sub>") kept as a tag."""
    parts = [el.text or ""]
    for c in el:
        n = local(c.tag)
        if not (n == "note" or (n == "ref" and (c.get("class") or "") == "footnoteRef")):
            inner = heading_text(c)
            parts.append(f"<{n}>{ws(inner)}</{n}>" if n in ("sub", "sup") and ws(inner) else inner)
        parts.append(c.tail or "")
    return "".join(parts)


usc = collections.defaultdict(list)   # id -> [(heading, in force through its chain)]
zu = zipfile.ZipFile(ZIP_USC)
for name in sorted(n for n in zu.namelist() if re.fullmatch(r"usc\w+\.xml", n)):
    root = ET.parse(zu.open(name)).getroot()

    def walk(el, ok, quoting=False):
        before = []
        for c in el:
            nm = local(c.tag)
            if nm in SKIP:
                continue
            num = c.find(NS + "num")
            if structural(c) and num is not None and "".join(num.itertext()).lstrip().startswith("“") and \
                    (quoting or re.search(r"(:|reading|follows)\s*$", ws("".join("".join(b.itertext()) for b in before)))):
                walk(c, ok, True)   # a provision quoted in the text, not part of the Code's own tree
                before.append(c)
                continue
            before.append(c)
            if structural(c) and c.get("identifier"):
                live = ok and (c.get("status") or "in-force") == "in-force"
                if nm == "section":
                    h = c.find(NS + "heading")
                    for ident in c.get("identifier").split():   # "s1162 s1163": one element for several sections
                        usc[dash(ident)].append((ws(heading_text(h)) if h is not None else "", live))
                walk(c, live)
            else:
                walk(c, ok)
    walk(root, True)
    stats["usc files"] += 1
    del root
print("U.S. Code section identifiers", len(usc), flush=True)

# ---------------------------------------------------------------- CFR sections and appendices (as cfr_parse.py names them)
# GPO type codes in eCFR heads: subscripts and superscripts are kept as <sub>/<sup>, as the eCFR's own structure API shows
# them ("NO<sub>X</sub>", "10<sup>5</sup>"); italic and bold are plain words; <SU> and <FTREF/> mark footnotes and are left
# out, as the U.S. Code's footnotes are; <AC T="8"/> puts a macron on the letter before it ("Papahānaumokuākea").
SUB_T = {"52", "53", "54", "9145", "0732", "0735"}
SUP_T = {"51", "55", "9141", "0731", "0741"}


def head_text(el):
    parts = [el.text or ""]
    for c in el:
        if c.tag in ("SU", "FTREF"):
            pass
        elif c.tag == "AC" and c.get("T") == "8":
            parts = ["".join(parts).rstrip(), "̄", (c.tail or "").lstrip()]
            continue
        elif c.tag == "E" and c.get("T") in SUB_T | SUP_T:
            inner = ws(head_text(c))
            tag = "sub" if c.get("T") in SUB_T else "sup"
            parts.append(f"<{tag}>{inner}</{tag}>" if inner else "")
        else:
            parts.append(head_text(c))
        parts.append(c.tail or "")
    return "".join(parts)


cfr = collections.defaultdict(list)   # id -> [heading]
for f in sorted(Path(ECFR).glob("title-*.xml"), key=lambda p: int(re.search(r"\d+", p.name).group())):
    T = re.search(r"title-(\d+)", f.name).group(1)
    TP = f"/us/cfr/t{T}"
    # cfr_parse.py reaches a DIV only through DIVs (from the root) and never looks inside a section or an appendix for
    # another: every open element carries (TYPE, N, read, read inside)
    stack = []
    for ev, el in ET.iterparse(f, events=("start", "end")):
        if ev == "start":
            if not stack:
                stack.append(("", "", False, True))
                continue
            typ = el.get("TYPE") or ""
            read = stack[-1][3] and el.tag.startswith("DIV")
            stack.append((typ, ws(el.get("N")), read, read and typ not in ("SECTION", "APPENDIX")))
            continue
        typ, n, read, _ = stack.pop()
        if not read:
            if el.tag.startswith("DIV") and typ in ("SECTION", "APPENDIX"):
                stats["cfr section or appendix outside the tree, left out"] += 1
            continue
        if typ in ("SECTION", "APPENDIX"):
            hd = el.find("HEAD")
            head = unicodedata.normalize("NFC", ws(head_text(hd))) if hd is not None else ""
            # a markup leftover at the end of one head (7 CFR 301.81-6: "Compliance agreements. -->") is not its words
            head = re.sub(r"\s*-->$", "", head)
            if typ == "SECTION":
                num = re.sub(r"^§+\s*", "", n)
                # "§ 1.1 Definitions.", "§ 752.1. What is ...", "Sec. 1-1 Applicability ...", "Section 03 Definitions ..."
                # ("§thnsp;8.2 Definitions." in 42 CFR: a thin space spelled out by mistake)
                m = re.match(r"^(?:§+|Secs?\.|Sections?)?(?:\s|thnsp;)*" + re.escape(num) + r"\.?(?=\s|$)\s*", head)
                title = head[m.end():] if m else head
                reserved = bool(re.search(r"\[Reserved\]|\[Removed\]", head, re.I))
                ends = re.split(r"\s+(?:through|to)\s+(?:§\s*)?|\s*–\s*(?:§\s*)?|\s+-\s+(?:§\s*)?|-§\s*", num) if reserved else []
                a = re.fullmatch(r"(.*?)(\d+)", ends[0]) if len(ends) == 2 else None
                b = re.fullmatch(r"(.*?)(\d+)", ends[1]) if len(ends) == 2 else None
                if a and b and a.group(1) == b.group(1) and 0 < int(b.group(2)) - int(a.group(2)) < 500:
                    # '§§ 1777.16 through 1777.29 [Reserved]': each section in the range, reserved
                    for k in range(int(a.group(2)), int(b.group(2)) + 1):
                        cfr[f"{TP}/s{a.group(1)}{k}"].append("[Reserved]")
                else:
                    if not m:
                        stats["cfr section head kept whole (it does not open with the section's number)"] += 1
                    cfr[f"{TP}/s{num}"].append(title)
            else:
                part = next((pn for t, pn, _, _ in reversed(stack) if t == "PART"), None)
                pid = f"{TP}/p{part}/app-{re.sub(r'[^A-Za-z0-9]+', '-', n).strip('-')[:60]}"
                # "Appendix A to Part 58—Quality Assurance ...": the words after the designation, which the site shows already;
                # a head that does not open with the designation ("(Non-mandatory) Appendix A ...") is kept whole
                rest = head[len(n):] if n and head.lower().startswith(n.lower()) else None
                if rest is None:
                    stats["cfr appendix head kept whole (it does not open with its designation)"] += 1
                title = re.sub(r"^\s*[—–:.-]\s*", "", rest).strip() if rest is not None else head
                if not title and len(re.sub(r"[^A-Za-z0-9]+", "-", n).strip("-")) > 60:
                    title = head   # the designation is longer than the 60 characters its identifier keeps: show it whole
                cfr[pid].append(title)
            el.clear()
        elif typ in ("PART", "SUBPART", "SUBJGRP", "SUBCHAP", "CHAPTER", "SUBTITLE") and el.tag.startswith("DIV"):
            el.clear()
    stats["cfr titles"] += 1
print("CFR identifiers", len(cfr), flush=True)

# ---------------------------------------------------------------- the names in Lexifina's Lean files
DOC = re.compile(r'/-- (.*?) -/\s*\nnoncomputable def «[^»]+» : Sec := ⟨"([^"]+)"', re.S)
doc = {}
for corpus in ("Stat", "Pres", "Guid", "Scotus"):
    for f in sorted((Path(RAW) / "UsLaw" / corpus).rglob("*.lean")):
        for m in DOC.finditer(f.read_text(encoding="utf-8")):
            doc[dash(m.group(2))] = m.group(1)
print("Lean doc comments", len(doc), flush=True)

# ---------------------------------------------------------------- full statute headings (as ext_stat.py keys them)
LAW_TOPICS = {"miscellaneous", "effectiveDate", "effectiveDateOfAmendment", "shortTitle", "shortTitleOfAmendment", "definitions",
              "savings", "terminationDate", "repeals", "separability", "construction", "regulations", "transferOfFunctions"}
EXEC_TOPICS = {"executiveOrder", "execDoc", "reorganizationPlan", "executiveMemo", "executiveProclamation"}


def canon_pl(origin):
    m = re.match(r"^/us/pl/(\d+)/(\d+)((?:/[^/]+)*)$", origin)
    if not m:
        return None, None
    c, n, rest = m.group(1), m.group(2), [x for x in m.group(3).split("/") if x]
    div = [x for x in rest if re.match(r"^d[A-Z0-9]", x)]
    k = next((i for i, x in enumerate(rest) if re.match(r"^s(?!t[A-Z0-9]|ch|ubt)\d", x)), None)
    if k is None:
        return f"/us/pl/{c}/{n}" + "".join("/" + x for x in rest), ""
    return f"/us/pl/{c}/{n}" + ("/" + div[0] if div else "") + "/" + rest[k], "/".join(rest[k + 1:])


def num_of(el):
    for c in el:
        if local(c.tag) == "num":
            v = (c.get("value") or "").strip()
            return v or re.sub(r"[^0-9A-Za-z]", "", "".join(c.itertext()))
    return ""


def own_heading(el):
    return ws("".join(x for c in el if local(c.tag) == "heading" for x in c.itertext()))


stat = collections.defaultdict(list)   # sid -> full headings, in the order ext_stat.py meets them
eo_note = collections.defaultdict(list)
for name in sorted(zu.namelist()):
    if not name.endswith(".xml"):
        continue
    with zu.open(name) as fh:
        for ev, el in ET.iterparse(fh, events=("end",)):
            t = local(el.tag)
            if t == "section" and (el.get("identifier") or "").startswith("/us/usc/"):
                el.clear()
                continue
            if t != "note" or (el.get("type") or "") == "footnote":
                continue
            topic = el.get("topic") or ""
            if topic in LAW_TOPICS:
                heading = own_heading(el)
                qs = [q for q in el.iter() if local(q.tag) == "quotedContent" and (q.get("origin") or "").startswith("/us/pl/")]
                inner = {id(x) for q in qs for x in q.iter() if x is not q}
                for q in (q for q in qs if id(q) not in inner):
                    sid, _ = canon_pl(q.get("origin"))
                    if not sid:
                        continue
                    secs = [c for c in q if local(c.tag) == "section"]
                    if secs and not re.search(r"/s\d", sid):
                        base = re.sub(r"/t[^/]+$|/st[^/]+$", "", sid)
                        for s in secs:
                            v = num_of(s)
                            if v:
                                stat[dash(base + "/s" + v)].append(own_heading(s))
                    else:
                        stat[dash(sid)].append(heading)
            elif topic in EXEC_TOPICS:
                heading = own_heading(el)
                m = re.search(r"\bEx(?:ecutive|\.)\s*Ord(?:er|\.)?\s*No\.?\s*(\d{3,5})", heading) or \
                    re.search(r"\bEx(?:ecutive|\.)\s*Ord(?:er|\.)?\s*No\.?\s*(\d{3,5})", ws("".join(el.itertext()))[:300])
                if m and heading:
                    eo_note[m.group(1)].append(heading)
zp = zipfile.ZipFile(ZIP_PL)
pl119 = {}
for name in sorted(zp.namelist(), key=lambda s: int(re.search(r"publ(\d+)", s).group(1)) if re.search(r"publ(\d+)", s) else 0):
    m = re.search(r"PLAW-119publ(\d+)\.xml$", name)
    if not m:
        continue
    law = m.group(1)
    root = ET.parse(zp.open(name)).getroot()
    inside = {id(x) for q in root.iter() if local(q.tag) in ("quotedContent", "quotedText") for x in q.iter()}
    division = {}
    for d in root.iter():
        if local(d.tag) == "division":
            dn = num_of(d).upper()
            for x in d.iter():
                division.setdefault(id(x), re.sub(r"^DIVISION", "", dn))
    for s in root.iter():
        if local(s.tag) != "section" or id(s) in inside:
            continue
        ident = s.get("identifier") or ""
        sid, sub = canon_pl(ident) if ident.startswith("/us/pl/") else (None, None)
        if not sid or sub:
            v = num_of(s)
            if not v:
                continue
            sid = f"/us/pl/119/{law}" + (f"/d{division[id(s)]}" if division.get(id(s)) else "") + f"/s{v}"
        sid = dash(sid)
        if sid not in pl119:
            pl119[sid] = own_heading(s)
print("statute headings: notes", len(stat), "119th Congress", len(pl119), "executive orders in notes", len(eo_note), flush=True)

frt = json.loads(Path(FRT).read_text(encoding="utf-8"))


def complete(sid, cut):
    """The full heading for a doc comment cut at 120 characters, if exactly one source heading of this unit begins with it."""
    if sid.startswith("/us/pl/"):
        first = pl119[sid] if sid in pl119 else next((h for h in stat.get(sid, []) if h), None)
        cands = [first] + ([] if sid in pl119 else stat.get(sid, []))
    elif sid.startswith("/us/pres/eo/") and not frt.get(sid):
        cands = eo_note.get(sid.rsplit("/", 1)[1], [])
    else:
        cands = frt.get(sid, [])
    fits = []
    for h in cands:
        if h and esc(h)[:120] == cut and (len(cut) == 120 or esc(h) == cut) and h not in fits:
            fits.append(h)
    return fits[0] if len(fits) == 1 or (fits and cands and fits[0] == cands[0]) else None


# ---------------------------------------------------------------- one heading per identifier
# (build_web.py picks the ones on the map and counts them there)
names, cut_kept, two = {}, [], []
for u in sorted(set(usc) | set(cfr) | set(doc)):
    corpus = u.split("/")[2]
    if corpus == "usc":
        if "..." in u:
            continue   # a repealed run of sections, one element: its members are not given a heading
        els = usc[u]
        live = [h for h, ok in els if ok] or [h for h, _ in els]
        hs = list(dict.fromkeys(h for h in live if h))
    elif corpus == "cfr":
        hs = list(dict.fromkeys(h for h in cfr[u] if h))
    elif corpus in ("pl", "pres", "fr", "scotus"):
        d = doc[u]
        if len(d) < 120 and "- /" not in d and "/ -" not in d:
            hs = [d]
        else:
            full = complete(u, d)
            if full:
                hs = [full]
                stats[f"{corpus} completed from its source"] += 1
            elif len(d) == 120:
                hs = [d.rstrip() + "\u2026"]
                cut_kept.append(u)
                stats[f"{corpus} kept cut, with an ellipsis"] += 1
            else:
                stats[f"{corpus} name with an escaped comment mark, left out"] += 1
                continue
    else:
        continue
    if not hs:
        stats[f"{corpus} heading empty"] += 1
        continue
    if len(hs) > 1:
        two.append(u)
    names[u] = hs[0] if len(hs) == 1 else hs
    stats[f"{corpus} named"] += 1

out = {"sources": {"usc": "Office of the Law Revision Counsel, U.S. Code release point 119-149 (xml_uscAll@119-149.zip)",
                   "cfr": "eCFR full XML at 2026-12-03 (https://www.ecfr.gov/api/versioner/v1/full/2026-12-03/title-N.xml)",
                   "other": "doc comments in lean-us-law's Lean files; names cut at 120 characters completed from the Code's notes, "
                            "the 119th Congress's public laws or the Federal Register API"},
       "two_headings": two, "cut": cut_kept, "stats": dict(sorted(stats.items())), "names": names}
Path(OUT).write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
print(json.dumps({k: v for k, v in out.items() if k != "names"}, indent=1, ensure_ascii=False)[:4000])
