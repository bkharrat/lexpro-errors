#!/usr/bin/env python3
"""Turn Lexifina's published fault list into the data files the site loads.

Input (from scripts/fetch-data.sh, pinned to one lean-us-law commit):
  data/faults.csv            every fault, one row each
  data/results_summary.json  Lexifina's own counts, used to check this build
  data/build_summary.json    Lexifina's build totals (references checked)
  data/lean-us-law-README.md the corpus table (provisions in force)
  data/COMMIT                the lean-us-law commit the files come from

Output (committed, served by the site):
  site-data/summary.json     totals, counts by family/kind/basis, source commit
  site-data/groups.json      one entry per title or body of law, with counts
  site-data/links.json       faulty references between groups, counted, with how many were proved
  site-data/units.json       every section (or document) with a fault, for search
  site-data/faults/<g>.json  every fault in group g

Each fault row and each units.json row carries its section's official heading ("name"), from
data/headings.json (scripts/build_headings.py).

Every count the site shows is computed here and checked against Lexifina's own
summary; the script stops on any mismatch.
"""
import csv, json, os, re, sys, collections
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")
OUT = os.path.join(ROOT, "site-data")
REF = os.path.join(ROOT, "scripts", "ref")

def fail(msg):
    sys.exit("build_data: " + msg)

# The page links out only to these hosts (js/app.js keeps the same list), so a bad
# link in a future release of the data stops the build instead of reaching readers.
LINK_HOSTS = {"www.ecfr.gov", "www.govinfo.gov", "www.federalregister.gov", "constitution.congress.gov"}
def link_ok(u):
    if not u:
        return
    from urllib.parse import urlsplit
    p = urlsplit(u)
    if p.scheme != "https" or p.hostname not in LINK_HOSTS or p.username or p.password or p.port:
        fail("official_url is not an https link to a known publisher: " + u)

def load_titles(name):
    out = {}
    with open(os.path.join(REF, name), encoding="utf-8") as f:
        for line in f:
            n, t = line.rstrip("\n").split("\t")
            out[n] = t
    return out

USC = load_titles("usc_titles.tsv")
CFR = load_titles("cfr_titles.tsv")

OTHER = {  # corpora outside the two codes, named as in lean-us-law's README
    "pl": ("Statutes outside the Code", "Statutes", "Public laws and the Code's statutory notes that carry law"),
    "fr": ("Agency guidance", "Guidance", "Interpretive rules and statements of policy in the Federal Register"),
    "pres": ("Presidential instruments", "President", "Executive orders, proclamations, memoranda, determinations and notices"),
    "scotus": ("Supreme Court holdings", "Supreme Court", "United States Reports, volume 552 on, and slip opinions"),
    "const": ("Constitution", "Constitution", "The Constitution of the United States, as amended"),
}

def group_of(pid):
    s = pid.split("/")
    if len(s) < 3 or s[1] != "us":
        return None
    c = s[2]
    if c in ("usc", "cfr"):
        if len(s) < 4 or not re.fullmatch(r"t\d+[a-z]?", s[3]):
            return None
        if s[3][1:] not in (USC if c == "usc" else CFR):
            return None  # a title that does not exist (cited in error)
        return f"{c}-{s[3][1:]}"
    if c in OTHER:
        return c
    return None

def unit_of(pid):
    """The section or document a provision belongs to: (unit id, label)."""
    s = pid.split("/")
    c = s[2]
    if c in ("usc", "cfr"):
        t = s[3][1:]
        code = "U.S.C." if c == "usc" else "CFR"
        if len(s) > 4 and s[4].startswith("s"):
            return "/".join(s[:5]), f"{t} {code} {s[4][1:]}"
        if c == "cfr" and len(s) > 5 and s[4].startswith("p") and s[5].startswith("app-"):
            return "/".join(s[:6]), f"{t} CFR part {s[4][1:]}, {s[5][4:].replace('-', ' ')}"
        if c == "cfr" and len(s) > 4 and s[4].startswith("p"):
            return "/".join(s[:5]), f"{t} CFR part {s[4][1:]}"
        return None, None
    if c == "pl":
        if len(s) < 5:
            return None, None
        base, lab = s[:5], f"Pub. L. {s[3]}-{s[4]}"
        rest = s[5:]
        if rest and re.fullmatch(r"d[A-Z0-9]+", rest[0]):
            base, lab, rest = base + [rest[0]], lab + f", div. {rest[0][1:]}", rest[1:]
        if rest and rest[0].startswith("s"):
            return "/".join(base + [rest[0]]), lab + f", § {rest[0][1:]}"
        return "/".join(base), lab
    if c in ("fr", "pres", "scotus"):
        return ("/".join(s[:5]), None) if len(s) >= 5 else (None, None)
    if c == "const":
        return ("/".join(s[:4]), None) if len(s) >= 4 else (None, None)
    return None, None

def doc_label(citation):
    # Presidential instruments, guidance, holdings and the Constitution are
    # labelled by their citation up to the first ", " (the part that names
    # the document, not the paragraph).
    return citation.split(", ")[0]

def group_info(g):
    if g.startswith("usc-"):
        n = g[4:]
        if n not in USC:
            fail(f"no U.S. Code title name for {g}")
        return {"id": g, "corpus": "usc", "label": f"Title {n}, U.S.C.", "short": f"{n} U.S.C.", "name": USC[n], "num": int(re.match(r"\d+", n).group())}
    if g.startswith("cfr-"):
        n = g[4:]
        if n not in CFR:
            fail(f"no CFR title name for {g}")
        return {"id": g, "corpus": "cfr", "label": f"Title {n}, CFR", "short": f"{n} CFR", "name": CFR[n], "num": int(re.match(r"\d+", n).group())}
    name, short, desc = OTHER[g]
    return {"id": g, "corpus": g, "label": name, "short": short, "name": desc, "num": 0}

FAMILIES = ["reference", "numbering", "wording", "logic", "outdated"]
BASES = ["proved", "mechanical", "reading"]

def load_headings():
    """Official section headings (scripts/build_headings.py); a unit with none gets ""."""
    path = os.path.join(DATA, "headings.json")
    if not os.path.exists(path):
        fail("no data/headings.json: run scripts/fetch-headings.sh and scripts/build_headings.py first")
    return json.load(open(path, encoding="utf-8"))["names"]

def main():
    commit = open(os.path.join(DATA, "COMMIT")).read().strip()
    heads = load_headings()
    rows = list(csv.DictReader(open(os.path.join(DATA, "faults.csv"), encoding="utf-8", newline="")))
    official = json.load(open(os.path.join(DATA, "results_summary.json")))
    build = json.load(open(os.path.join(DATA, "build_summary.json")))
    readme = open(os.path.join(DATA, "lean-us-law-README.md"), encoding="utf-8").read()

    # ---- check the input against Lexifina's own summary -------------------
    if len(rows) != official["faults"]:
        fail(f"{len(rows)} rows, summary says {official['faults']}")
    if len({r["id"] for r in rows}) != len(rows):
        fail("duplicate fault ids")
    fam = collections.Counter(r["family"] for r in rows)
    bas = collections.Counter(r["basis"] for r in rows)
    if dict(fam) != official["by_family"]:
        fail(f"family counts differ: {dict(fam)} vs {official['by_family']}")
    if dict(bas) != official["by_basis"]:
        fail(f"basis counts differ: {dict(bas)} vs {official['by_basis']}")
    trip = collections.Counter((r["family"], r["kind"], r["basis"]) for r in rows)
    want = {(x["family"], x["kind"], x["basis"]): x["faults"] for x in official["rows"]}
    if dict(trip) != want:
        fail("family/kind/basis counts differ from results/summary.json")

    m = re.search(r"\|\s*\*\*All\*\*\s*\|\s*\*\*([\d,]+)\*\*", readme)
    if not m:
        fail("could not read the provisions-in-force total from the README")
    provisions_in_force = int(m.group(1).replace(",", ""))
    references_checked = build["references"]["exact"]

    # ---- group, unit and target for every fault ------------------------------
    unit_label = {}
    per_group = collections.defaultdict(list)
    units = {}
    links = collections.Counter()
    links_proved = collections.Counter()
    for r in rows:
        g = group_of(r["provision_id"])
        u, lab = unit_of(r["provision_id"])
        if g is None or u is None:
            fail(f"cannot place {r['id']} {r['provision_id']}")
        lab = lab or doc_label(r["citation"])
        if unit_label.setdefault(u, lab) != lab:
            fail(f"unit {u} has two labels: {unit_label[u]!r} and {lab!r}")
        tg = tu = None
        if r["target_id"]:
            tg = group_of(r["target_id"])
            tu, tlab = unit_of(r["target_id"]) if tg else (None, None)
            if tu and tu not in unit_label:
                unit_label[tu] = tlab or doc_label(r["target_citation"])
            if tg and tg != g:
                links[(g, tg)] += 1
                if r["basis"] == "proved":
                    links_proved[(g, tg)] += 1
        rec = units.setdefault(u, {"u": u, "label": unit_label[u], "g": g, "n": 0, "fam": collections.Counter(), "bas": collections.Counter()})
        rec["n"] += 1
        rec["fam"][r["family"]] += 1
        rec["bas"][r["basis"]] += 1
        per_group[g].append((r, u, tu, tg))

    # ---- write ---------------------------------------------------------------
    os.makedirs(os.path.join(OUT, "faults"), exist_ok=True)
    for f in os.listdir(os.path.join(OUT, "faults")):
        os.remove(os.path.join(OUT, "faults", f))

    FIELDS = ["id", "unit", "citation", "family", "kind", "basis", "severity", "explanation", "words",
              "target_citation", "target_unit", "target_unit_label", "target_group", "official_url", "source", "where", "cause",
              "shape", "in_force", "screen_note", "lean_decl", "featured", "name"]
    groups = []
    for g, items in per_group.items():
        info = group_info(g)
        fc = collections.Counter(r["family"] for r, *_ in items)
        bc = collections.Counter(r["basis"] for r, *_ in items)
        kc = collections.Counter(r["kind"] for r, *_ in items)
        fbc = collections.Counter((r["family"], r["basis"]) for r, *_ in items)
        info.update({
            "faults": len(items),
            "units": len({u for _, u, _, _ in items}),
            "by_family": {k: fc.get(k, 0) for k in FAMILIES},
            "by_basis": {k: bc.get(k, 0) for k in BASES},
            "by_kind": dict(kc.most_common()),
            # each family's faults by how they were found, so a filtered view can show it too
            "by_family_basis": {f: {b: fbc.get((f, b), 0) for b in BASES} for f in FAMILIES},
        })
        groups.append(info)
        out = []
        for r, u, tu, tg in items:
            link_ok(r["official_url"])
            out.append([r["id"], u, r["citation"], r["family"], r["kind"], r["basis"], r["severity"],
                        r["explanation"], r["words"], r["target_citation"], tu or "", unit_label.get(tu, "") if tu else "", tg or "",
                        r["official_url"], r["source"], r["where"], r["cause"], r["shape"],
                        r["in_force"] == "true", r["screen_note"], r["lean_decl"], r["featured"] == "true", heads.get(u, "")])
        with open(os.path.join(OUT, "faults", f"{g}.json"), "w", encoding="utf-8") as fh:
            json.dump({"fields": FIELDS, "rows": out}, fh, ensure_ascii=False, separators=(",", ":"))

    # Titles named by a fault elsewhere but with no faults of their own still
    # need a node, so every link has both ends.
    have = {x["id"] for x in groups}
    for g in sorted({b for (_, b) in links} - have):
        info = group_info(g)
        info.update({"faults": 0, "units": 0, "by_family": {k: 0 for k in FAMILIES},
                     "by_basis": {k: 0 for k in BASES}, "by_kind": {},
                     "by_family_basis": {f: {b: 0 for b in BASES} for f in FAMILIES}})
        groups.append(info)

    order = {"usc": 0, "cfr": 1, "pl": 2, "pres": 3, "fr": 4, "scotus": 5, "const": 6}
    groups.sort(key=lambda x: (order[x["corpus"]], x["num"], x["id"]))

    # cross-checks of what was written
    if sum(x["faults"] for x in groups) != len(rows):
        fail("group totals do not add up")
    for k in FAMILIES:
        if sum(x["by_family"][k] for x in groups) != official["by_family"][k]:
            fail(f"group totals for {k} do not add up")
    if sum(u["n"] for u in units.values()) != len(rows):
        fail("unit totals do not add up")
    for x in groups:
        fb = x["by_family_basis"]
        if any(sum(fb[f].values()) != x["by_family"][f] for f in FAMILIES) or \
           any(sum(fb[f][b] for f in FAMILIES) != x["by_basis"][b] for b in BASES):
            fail(f"{x['id']}: family-by-basis counts do not add up")
    for f in FAMILIES:
        for b in BASES:
            if sum(x["by_family_basis"][f][b] for x in groups) != sum(t for (ff, _, bb), t in want.items() if ff == f and bb == b):
                fail(f"family-by-basis total for {f}/{b} differs from results/summary.json")
    if any(links_proved[k] > n for k, n in links.items()) or set(links_proved) - set(links):
        fail("proved faults between groups exceed the faults between them")

    kinds = collections.OrderedDict()
    for x in official["rows"]:
        k = kinds.setdefault(x["kind"], {"family": x["family"], "faults": 0, "by_basis": {}})
        k["faults"] += x["faults"]
        k["by_basis"][x["basis"]] = x["faults"]

    commit_date = os.environ.get("LEAN_US_LAW_COMMIT_DATE", "2026-12-08")
    summary = {
        "source": {
            "repo": "https://github.com/lexifina/lean-us-law",
            "commit": commit,
            "commit_date": commit_date,
            "files": "results/faults.csv, results/summary.json, data/summary.json, README.md",
            "licence": "CC0-1.0",
        },
        "built": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
        "faults": len(rows),
        "by_family": {k: fam[k] for k in FAMILIES},
        "by_basis": {k: bas[k] for k in BASES},
        "by_kind": kinds,
        "units_with_faults": len(units),
        "groups_with_faults": sum(1 for x in groups if x["faults"]),
        "provisions_in_force": provisions_in_force,
        "references_checked": references_checked,
        "faulty_references_between_groups": sum(links.values()),
    }
    json.dump(summary, open(os.path.join(OUT, "summary.json"), "w"), indent=1)
    json.dump(groups, open(os.path.join(OUT, "groups.json"), "w"), separators=(",", ":"))
    # [group with the faults, group they point at, faults, of them proved in Lean]
    json.dump([[a, b, n, links_proved[(a, b)]] for (a, b), n in sorted(links.items())], open(os.path.join(OUT, "links.json"), "w"), separators=(",", ":"))
    ulist = sorted(units.values(), key=lambda u: (u["g"], u["u"]))
    json.dump({"fields": ["unit", "label", "group", "faults", "logic", "proved", "name"],
               "rows": [[u["u"], u["label"], u["g"], u["n"], u["fam"]["logic"], u["bas"]["proved"], heads.get(u["u"], "")] for u in ulist]},
              open(os.path.join(OUT, "units.json"), "w"), ensure_ascii=False, separators=(",", ":"))

    print(f"{len(rows):,} faults in {len(units):,} sections across {sum(1 for x in groups if x['faults'])} groups ({len(groups)} on the map); "
          f"{sum(links.values()):,} faulty references between groups. All counts match results/summary.json.")

if __name__ == "__main__":
    main()
