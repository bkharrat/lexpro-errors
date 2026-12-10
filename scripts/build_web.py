#!/usr/bin/env python3
"""Build the data for the web view from lean-us-law's Lean layers.

Reads, from a checkout of lexifina/lean-us-law at the pinned commit:
  UsLaw/<Corpus>/**.lean        structure (every section and its status) and
                                cross-references (R modules: proved exact;
                                Coarse modules: checked at the section)
  UsLaw/Rules/<Corpus>/**.lean  the rules each section states (Norm records)

Writes site-data/web/:
  groups.json             per title: sections in force, rules by kind, who bears
                          its duties, references in and out
  glinks.json             references between titles, counted
  g/<group>.json          the title's sections in reading order, with counts,
                          and the references between them
  rules/<group>/<k>.json  per section: rule counts by kind and up to five rules
  pairs/<k>.json          per group (eight to a file; groups.json says which file), per
                          other group it cites or has faults pointing at: citations,
                          sections on each side, the sections named most, and those faults

Each section carries its official heading from data/headings.json (scripts/build_headings.py),
or "" where its source gives none; two headings when two sections in force share a number.

Every total is checked against Lexifina's data/summary.json; the script stops on
any mismatch.
"""
import collections, glob, json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lean_lite as L
from build_data import group_of, unit_of, group_info, ROOT, DATA

LEAN = os.environ.get("LEAN_US_LAW", os.path.join(os.path.dirname(ROOT), "ext", "lean-us-law"))
OUT = os.path.join(ROOT, "site-data", "web")
CORPORA = ["Usc", "Cfr", "Const", "Stat", "Pres", "Guid", "Scotus"]
KINDS = ["duty", "prohibition", "penalty", "right", "permission", "power", "exemption", "definition",
         "establishment", "appropriation", "procedure", "effect", "purpose", "other"]
PRIO = {k: i for i, k in enumerate(KINDS)}
TOP_RULES = 5
CATS = {"obligation": ("duty", "prohibition", "penalty"), "permission": ("permission", "power", "right", "exemption"),
        "definition": ("definition",), "machinery": ("establishment", "appropriation", "procedure", "effect", "purpose", "other")}
CHUNK = 1500

def fail(msg):
    sys.exit("build_web: " + msg)

def roman(n):
    out = ""
    for v, r in ((1000, "M"), (900, "CM"), (500, "D"), (400, "CD"), (100, "C"), (90, "XC"), (50, "L"), (40, "XL"), (10, "X"), (9, "IX"), (5, "V"), (4, "IV"), (1, "I")):
        while n >= v:
            out += r; n -= v
    return out

PRES = {"eo": "Executive Order", "proc": "Proclamation", "memo": "Presidential memorandum",
        "det": "Presidential determination", "notice": "Presidential notice", "reorg": "Reorganization Plan"}

def label_of(unit):
    """A citation for a unit, built from its id alone."""
    s = unit.split("/")
    c = s[2]
    if c in ("usc", "cfr", "pl"):
        return unit_of(unit)[1] or unit_of(unit + "/x")[1]
    if c == "fr":
        return f"FR Doc. {s[4]} ({s[3]})"
    if c == "pres":
        return f"{PRES.get(s[3], s[3])} {s[4]}"
    if c == "scotus":
        return f"Supreme Court No. {s[4]} (October Term {s[3]})"
    if c == "const":
        m = re.fullmatch(r"(amdt|art)(\d+)", s[3])
        if m:
            return f"U.S. Const. {'amend.' if m.group(1) == 'amdt' else 'art.'} {roman(int(m.group(2)))}"
        return "U.S. Const. " + s[3]
    return unit

def natkey(u):
    # the id itself breaks ties such as s3 and s03, so the order never depends on hashing
    return ([int(t) if t.isdigit() else t for t in re.split(r"(\d+)", u)], u)

def norm_who(w):
    w = re.sub(r"\s+", " ", w).strip()
    w = re.sub(r"^(the|The|any|Any|each|Each|a|A|an|An)\s+", "", w)
    return w[:1].upper() + w[1:] if w else w

def corpus_files(corp, rules=False):
    base = os.path.join(LEAN, "UsLaw", "Rules", corp) if rules else os.path.join(LEAN, "UsLaw", corp)
    files = sorted(glob.glob(os.path.join(base, "**", "*.lean"), recursive=True))
    single = base + ".lean"
    if corp == "Const" and os.path.exists(single):
        files.append(single)
    return files

def load_headings():
    path = os.path.join(DATA, "headings.json")
    if not os.path.exists(path):
        fail("no data/headings.json: run scripts/fetch-headings.sh and scripts/build_headings.py first")
    return json.load(open(path, encoding="utf-8"))["names"]

def main():
    summary = json.load(open(os.path.join(DATA, "build_summary.json")))
    heads = load_headings()

    # ---- structure ----------------------------------------------------------
    name2id, status = {}, {}
    for corp in CORPORA:
        files = corpus_files(corp)
        if not files:
            fail(f"no structure files for {corp}; run the layer download first")
        for f in files:
            t = open(f, encoding="utf-8").read()
            ns = L.namespace(t)
            for n, _, v in L.defs(t, {"Sec"}):
                # The structure files spell 5,630 ids with an en dash (12 U.S.C. 1701z–3) where
                # Lexifina's fault list, its citations and the official links use a hyphen
                # (1701z-3). One spelling, the hyphen, so a section and its faults are one thing.
                sid, st = v[0].replace("\u2013", "-"), str(v[1])
                if sid in status:
                    fail(f"two definitions for {sid}")
                if any(ord(ch) > 127 for ch in sid):
                    fail(f"unexpected character in id {sid}")
                name2id[f"{ns}.{n}"] = sid
                status[sid] = st
    print(f"structure: {len(name2id):,} sections and documents")

    def resolve(name):
        sid = name2id.get(name)
        if sid is None:
            fail(f"reference to unknown section {name}")
        return sid

    # ---- references -----------------------------------------------------------
    edge = collections.Counter()           # (src unit, dst unit) -> references
    ref_tot = collections.Counter()        # (corpus, exact|section) -> references
    self_refs = 0                          # one part of a section citing another part of it
    for corp in CORPORA:
        for f in corpus_files(corp):
            t = open(f, encoding="utf-8").read()
            ns = L.namespace(t)
            base = os.path.basename(f)
            kind = "exact" if re.fullmatch(r"R\d+\.lean", base) else "section" if re.fullmatch(r"C\d+\.lean", base) else None
            if kind is None:
                continue
            for _, _, lst in L.defs(t, {"List Ref"}):
                for src, dst in lst:
                    ref_tot[(corp, kind)] += 1
                    su, sd = unit_of(resolve(src[0]))[0], unit_of(resolve(dst[0]))[0]
                    if not su or not sd:
                        fail(f"reference with an end above section level: {src[0]} -> {dst[0]}")
                    if su != sd:
                        edge[(su, sd)] += 1
                    else:
                        self_refs += 1
    codes_exact = sum(v for (c, k), v in ref_tot.items() if k == "exact" and c in ("Usc", "Cfr", "Const"))
    codes_sec = sum(v for (c, k), v in ref_tot.items() if k == "section" and c in ("Usc", "Cfr", "Const"))
    if codes_exact != summary["references"]["exact"] or codes_sec != summary["references"]["section_level"]:
        fail(f"code references {codes_exact}/{codes_sec} differ from summary {summary['references']}")
    beyond = summary["beyond_the_codes"]["references"]
    for corp, key in (("Stat", "stat"), ("Pres", "pres"), ("Guid", "guid"), ("Scotus", "scotus")):
        if ref_tot[(corp, "exact")] != beyond[key]["references proved exact"] or ref_tot[(corp, "section")] != beyond[key]["references proved section"]:
            fail(f"{corp} references {ref_tot[(corp,'exact')]}/{ref_tot[(corp,'section')]} differ from summary")
    total_refs = sum(ref_tot.values())
    print(f"references: {total_refs:,} (codes {codes_exact:,} exact + {codes_sec:,} at section); all match the summary")

    # ---- rules ------------------------------------------------------------------
    urules = {}                             # unit -> dict
    rule_tot = collections.Counter()        # corpus -> norms
    kind_tot = collections.defaultdict(collections.Counter)
    # A section's rules can sit in two files. Where the two are halves (no
    # subdivision in common) both count; where one is an exact copy of the other
    # (33 executive orders in this release) it counts once, which is how
    # Lexifina's own summary counts them.
    seen_cov = set()
    copies = 0
    for corp in CORPORA:
        for f in corpus_files(corp, rules=True):
            t = open(f, encoding="utf-8").read()
            for _, _, cov in L.defs(t, {"Coverage"}):
                key = json.dumps(cov, default=str, sort_keys=True)
                if key in seen_cov:
                    copies += 1
                    continue
                seen_cov.add(key)
                sid = resolve(cov["sec"])
                u = unit_of(sid)[0]
                rec = urules.setdefault(u, {"kinds": collections.Counter(), "rules": [], "unread": 0})
                for it in cov["items"]:
                    if it.get("read", True) is False:
                        rec["unread"] += 1
                    path = it["loc"][1]
                    for r in it["rules"]:
                        k = str(r["kind"])
                        rule_tot[corp] += 1
                        kind_tot[corp][k] += 1
                        rec["kinds"][k] += 1
                        rec["rules"].append((PRIO.get(k, 99), len(rec["rules"]), k, r, path))
    codes_rules = sum(rule_tot[c] for c in ("Usc", "Cfr", "Const"))
    if codes_rules != summary["rules"]["norms kept"]:
        fail(f"code rules {codes_rules} differ from summary {summary['rules']['norms kept']}")
    for k in KINDS:
        got = sum(kind_tot[c][k] for c in ("Usc", "Cfr", "Const"))
        want = summary["rules"].get(f"kind {k}", 0)
        if got != want:
            fail(f"code rules of kind {k}: {got} vs summary {want}")
    for corp, key in (("Stat", "stat"), ("Pres", "pres"), ("Guid", "guid"), ("Scotus", "scotus")):
        want = summary["beyond_the_codes"]["rules"].get(key, {}).get("norms kept")
        if want is not None and rule_tot[corp] != want:
            fail(f"{corp} rules {rule_tot[corp]} differ from summary {want}")
    print(f"rules: {sum(rule_tot.values()):,} (codes {codes_rules:,}); {copies} exact duplicate sections counted once; all match the summary")

    # ---- units per group -------------------------------------------------------------
    unit_status = {}
    for sid, st in status.items():
        u = unit_of(sid)[0]
        if u:
            unit_status[u] = st if u == sid else unit_status.get(u, st)
    faults = json.load(open(os.path.join(ROOT, "site-data", "units.json")))
    fby = {r[0]: r for r in faults["rows"]}
    units = collections.defaultdict(set)
    for sid, st in status.items():
        if st != "inForce":
            continue
        g, u = group_of(sid), unit_of(sid)[0]
        if g and u:
            units[g].add(u)
    in_force = {g: set(us) for g, us in units.items()}
    extra = 0
    for u, r in fby.items():
        # every fault sits on a section the structure files define; the few that are not
        # in force (reserved sections that still carry text) are drawn but not counted
        if u not in unit_status:
            fail(f"fault on a section the structure files do not define: {u}")
        if u not in in_force.get(r[2], ()):
            extra += 1
        units[r[2]].add(u)
    print(f"sections with faults that are not in force (drawn, not counted as sections): {extra}")

    gl = collections.Counter()
    deg_out, deg_in = collections.defaultdict(set), collections.defaultdict(set)
    for (a, b), n in edge.items():
        ga, gb = group_of(a), group_of(b)
        deg_out[a].add(b); deg_in[b].add(a)
        if ga and gb and ga != gb:
            gl[(ga, gb)] += n

    os.makedirs(os.path.join(OUT, "g"), exist_ok=True)
    os.makedirs(os.path.join(OUT, "rules"), exist_ok=True)
    for d in (os.path.join(OUT, "g"), os.path.join(OUT, "rules")):
        for root, dirs, files in os.walk(d, topdown=False):
            for f in files: os.remove(os.path.join(root, f))
            for dd in dirs: os.rmdir(os.path.join(root, dd))

    groups_out = []
    named = collections.Counter()
    for g in sorted(units, key=natkey):
        if g is None:
            continue
        info = group_info(g)
        order = sorted(units[g], key=natkey)
        idx = {u: i for i, u in enumerate(order)}
        rows, chunks = [], []
        gk, who = collections.Counter(), collections.Counter()
        cur = {}
        for i, u in enumerate(order):
            rr = urules.get(u)
            f = fby.get(u)
            nr = sum(rr["kinds"].values()) if rr else 0
            if rr:
                gk.update(rr["kinds"])
                for _, _, k, r, _ in rr["rules"]:
                    if k in ("duty", "prohibition") and r.get("who"):
                        who[norm_who(r["who"])] += 1
                top = sorted(rr["rules"])[:TOP_RULES]
                cur[u] = {"kinds": dict(rr["kinds"].most_common()), "unread": rr["unread"],
                          "top": [[k, r.get("who", ""), r.get("what", ""), r.get("cond", []), r.get("exc", []), r.get("when", ""),
                                   r.get("amt", ""), r.get("scope", ""), p] for _, _, k, r, p in top]}
            cats = [sum(rr["kinds"][k] for k in CATS[c]) if rr else 0 for c in CATS]
            rows.append([u, (f[1] if f else label_of(u)), nr, *cats, f[3] if f else 0, f[4] if f else 0,
                         len(deg_out[u]), len(deg_in[u]), len(chunks), heads.get(u, "")])
            named[u.split("/")[2]] += bool(heads.get(u))
            if len(cur) >= CHUNK or (i == len(order) - 1 and cur):
                chunks.append(cur); cur = {}
        # rows carry the chunk their rules sit in, taken from the chunks as written
        where = {u: ci for ci, ch in enumerate(chunks) for u in ch}
        for r in rows:
            r[-2] = where.get(r[0], -1)
        es = [[idx[a], idx[b], n] for (a, b), n in edge.items() if a in idx and b in idx]
        es.sort()
        gdir = os.path.join(OUT, "rules", g)
        os.makedirs(gdir, exist_ok=True)
        for ci, ch in enumerate(chunks):
            json.dump(ch, open(os.path.join(gdir, f"{ci}.json"), "w"), ensure_ascii=False, separators=(",", ":"))
        json.dump({"fields": ["unit", "label", "rules", *CATS, "faults", "logic", "cites", "cited_by", "chunk", "name"],
                   "rows": rows, "edges": es}, open(os.path.join(OUT, "g", f"{g}.json"), "w"), ensure_ascii=False, separators=(",", ":"))
        info.update({"sections": len(in_force.get(g, ())), "rules": sum(gk.values()), "kinds": dict(gk.most_common()),
                     "cats": {c: sum(gk[k] for k in CATS[c]) for c in CATS},
                     "duty_holders": who.most_common(5), "internal_refs": sum(e[2] for e in es),
                     "refs_out": sum(n for (a, b), n in gl.items() if a == g), "refs_in": sum(n for (a, b), n in gl.items() if b == g)})
        groups_out.append(info)
    on_map = sum(x["rules"] for x in groups_out)
    mapped = {u for g in units for u in units[g]}
    off_map = {u: sum(r["kinds"].values()) for u, r in urules.items() if u not in mapped and sum(r["kinds"].values())}
    if on_map + sum(off_map.values()) != sum(rule_tot.values()):
        fail(f"rules on the map ({on_map}) and off it ({sum(off_map.values())}) do not add up to {sum(rule_tot.values())}")
    print(f"rules on the map: {on_map:,}; on law not in force, left off the map: {sum(off_map.values())} ({', '.join(sorted(off_map))})")
    where = write_pairs(edge, gl, fby, heads)
    for x in groups_out:
        x["pairs"] = where.get(x["id"])
    json.dump(groups_out, open(os.path.join(OUT, "groups.json"), "w"), ensure_ascii=False, separators=(",", ":"))
    json.dump([[a, b, n] for (a, b), n in sorted(gl.items())], open(os.path.join(OUT, "glinks.json"), "w"), separators=(",", ":"))
    between, within = sum(gl.values()), sum(x["internal_refs"] for x in groups_out)
    if between + within + self_refs != total_refs:
        fail(f"references do not add up: {between} between titles + {within} within + {self_refs} inside a section != {total_refs}")
    json.dump({"references": total_refs, "references_between_titles": between, "references_within_titles": within,
               "references_within_a_section": self_refs, "references_codes_exact": codes_exact, "references_codes_section": codes_sec,
               "rules": sum(rule_tot.values()), "rules_codes": codes_rules, "rules_on_map": on_map,
               "rules_by_kind": {k: sum(kind_tot[c][k] for c in CORPORA) for k in KINDS},
               "sections": sum(x["sections"] for x in groups_out),
               "sections_on_map": len(mapped), "sections_with_heading": dict(sorted(named.items())),
               "sections_on_map_by_corpus": dict(sorted(collections.Counter(u.split("/")[2] for u in mapped).items()))},
              open(os.path.join(OUT, "totals.json"), "w"), indent=1)
    print(f"wrote {len(groups_out)} groups, {sum(x['sections'] for x in groups_out):,} sections, {sum(gl.values()):,} references between groups")

PAIR_TOP = 3
PAIR_PACK = 8   # groups per pairs file; the artifact host caps an artifact at 512 files
FAULT_FIELDS = ["citation", "name", "family", "kind", "basis", "severity", "explanation", "words", "target_citation",
                "target_unit", "target_group", "official_url", "source", "in_force", "screen_note"]

def write_pairs(edge, gl, fby, heads):
    """pairs/<k>.json, keyed by title a: for each title b that a cites or has faults
    pointing at, how many citations, from how many of a's sections to how many of b's,
    the sections named most on each side, and the faults in a whose target lies in b.
    Titles are packed PAIR_PACK to a file; returns title -> file number."""
    lab = lambda u: fby[u][1] if u in fby else label_of(u)
    top = lambda c: [[lab(u), n, u, heads.get(u, "")] for u, n in sorted(c.items(), key=lambda x: (-x[1], natkey(x[0])))[:PAIR_TOP]]
    tgt, src = collections.defaultdict(collections.Counter), collections.defaultdict(collections.Counter)
    for (a, b), n in edge.items():
        ga, gb = group_of(a), group_of(b)
        if ga and gb and ga != gb:
            tgt[(ga, gb)][b] += n
            src[(ga, gb)][a] += n
    pf = collections.defaultdict(list)
    for path in sorted(glob.glob(os.path.join(ROOT, "site-data", "faults", "*.json"))):
        ga = os.path.basename(path)[:-5]
        d = json.load(open(path))
        for r in d["rows"]:
            f = dict(zip(d["fields"], r))
            if f["target_group"] and f["target_group"] != ga:
                pf[(ga, f["target_group"])].append(f)
    links = {(a, b): (n, pr) for a, b, n, pr in json.load(open(os.path.join(ROOT, "site-data", "links.json")))}
    if {k: (len(v), sum(f["basis"] == "proved" for f in v)) for k, v in pf.items()} != links:
        fail("faults between titles disagree with site-data/links.json")
    pdir = os.path.join(OUT, "pairs")
    os.makedirs(pdir, exist_ok=True)
    for f in glob.glob(os.path.join(pdir, "*.json")):
        os.remove(f)
    out = collections.defaultdict(dict)
    for ga, gb in sorted(set(gl) | set(pf)):
        rec = {}
        if (ga, gb) in gl:
            t, s = tgt[(ga, gb)], src[(ga, gb)]
            if sum(t.values()) != gl[(ga, gb)] or sum(s.values()) != gl[(ga, gb)]:
                fail(f"pair {ga} {gb} does not add up")
            rec.update(n=gl[(ga, gb)], ns=len(s), nt=len(t), to=top(t), frm=top(s))
        fl = pf.get((ga, gb))
        if fl:
            fl.sort(key=lambda f: (f["family"] != "logic", f["basis"] != "proved", natkey(f["id"])))
            ex = []
            for f in fl[:2]:
                e = {k: f.get(k) for k in FAULT_FIELDS}
                if e["words"] and len(e["words"]) > 260:
                    e["words"] = e["words"][:257] + "…"
                ex.append(e)
            rec.update(fn=len(fl), fk=collections.Counter(f["kind"] for f in fl).most_common(), fx=ex)
        out[ga][gb] = rec
    order = sorted(out, key=natkey)
    where = {ga: i // PAIR_PACK for i, ga in enumerate(order)}
    for k in sorted(set(where.values())):
        pack = {ga: out[ga] for ga in order if where[ga] == k}
        json.dump(pack, open(os.path.join(pdir, f"{k}.json"), "w"), ensure_ascii=False, separators=(",", ":"))
    print(f"pairs: {len(out)} titles in {len(set(where.values()))} files, {sum(len(r) for r in out.values()):,} pairs of titles, "
          f"{sum(len(v) for v in pf.values()):,} faults between titles")
    return where

if __name__ == "__main__":
    main()
