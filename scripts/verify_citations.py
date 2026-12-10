#!/usr/bin/env python3
"""Recounts everything the Citations chart shows, straight from Lexifina's Lean files,
and compares it with site-data/web/ in full.

This shares no code with build_web.py: it reads the Lean files with two regular
expressions of its own and works out sections and titles from the ids itself, so a
mistake in the build's reader or its bookkeeping shows up here as a difference.

Checks, each over every title, section and pair (nothing is sampled):
  1. the raw reference count against Lexifina's own data/summary.json, by corpus,
     including its published counts of references from each outside corpus into
     the U.S. Code and the CFR
  2. every title-to-title count (glinks.json), in each direction
  3. every title's list of sections in force, and every section-to-section count
     (g/<title>.json), plus each section's "cites" and "cited by"
  4. every pair panel (pairs/*.json): total, sections on each side, sections named most
  5. every fault count the chart draws (bars under titles and sections, faults
     between titles) against Lexifina's faults.csv
  6. where every one of the references goes: drawn between titles, drawn inside a
     title, or not drawn and why

Run: LEAN_US_LAW=../ext/raw python3 scripts/verify_citations.py
"""
import collections, csv, glob, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LEAN = os.environ.get("LEAN_US_LAW", os.path.join(os.path.dirname(ROOT), "ext", "raw"))
WEB = os.path.join(ROOT, "site-data", "web")
CORPORA = ["Usc", "Cfr", "Const", "Stat", "Pres", "Guid", "Scotus"]
bad = []
def check(ok, msg):
    print(("ok    " if ok else "WRONG ") + msg)
    if not ok:
        bad.append(msg)

NAME = r"((?:«[^»]*»|[A-Za-z0-9_]+)(?:\.(?:«[^»]*»|[A-Za-z0-9_]+))*)"
SEC = re.compile(r"^(?:noncomputable\s+)?def\s+(«[^»]*»|\S+)\s*:\s*Sec\s*:=\s*⟨\"([^\"]*)\",\s*\.(\w+)", re.M)
REF = re.compile(r"⟨⟨" + NAME + r",\s*\"[^\"]*\",\s*(?:none|some \d+)⟩,\s*⟨" + NAME + r",\s*\"[^\"]*\",\s*(?:none|some \d+)⟩⟩")
NS = re.compile(r"^namespace\s+(\S+)", re.M)

def files(corp):
    base = os.path.join(LEAN, "UsLaw", corp)
    out = sorted(glob.glob(os.path.join(base, "**", "*.lean"), recursive=True))
    if os.path.exists(base + ".lean"):
        out.append(base + ".lean")
    return out

# ---- an independent idea of "section" and "title", from the id's shape alone ----
def unit(sid):
    p = sid.split("/")
    c = p[2]
    if c in ("usc", "cfr"):
        if len(p) >= 5 and p[4][:1] == "s":
            return "/".join(p[:5])
        if c == "cfr" and len(p) >= 6 and p[4][:1] == "p" and p[5].startswith("app-"):
            return "/".join(p[:6])
        if c == "cfr" and len(p) >= 5 and p[4][:1] == "p":
            return "/".join(p[:5])
        return None
    if c == "pl":
        if len(p) < 5:
            return None
        k = 5
        if len(p) > k and re.fullmatch(r"d[A-Z0-9]+", p[k]):
            k += 1
        if len(p) > k and p[k][:1] == "s":
            k += 1
        return "/".join(p[:k])
    if c in ("fr", "pres", "scotus"):
        return "/".join(p[:5]) if len(p) >= 5 else None
    if c == "const":
        return "/".join(p[:4]) if len(p) >= 4 else None
    return None

TITLES = {"usc": set(), "cfr": set()}
for c in TITLES:
    for line in open(os.path.join(ROOT, "scripts", "ref", f"{c}_titles.tsv"), encoding="utf-8"):
        if line.strip():
            TITLES[c].add(line.split("\t")[0].strip())
def title(u):
    p = u.split("/")
    if p[2] in ("usc", "cfr"):
        return f"{p[2]}-{p[3][1:]}" if p[3][1:] in TITLES[p[2]] else None
    return p[2] if p[2] in ("pl", "fr", "pres", "scotus", "const") else None

# ---- read the Lean files ----
name2id, status = {}, {}
dashes = 0
for corp in CORPORA:
    for f in files(corp):
        t = open(f, encoding="utf-8").read()
        m = NS.search(t)
        for d in SEC.finditer(t):
            # the structure files write some ids with an en dash where faults.csv has a hyphen
            sid = d.group(2).replace("\u2013", "-")
            dashes += sid != d.group(2)
            name2id[m.group(1) + "." + d.group(1)] = sid
            status[sid] = d.group(3)
print(f"read {len(name2id):,} section and document definitions ({dashes:,} spelled with an en dash, read as a hyphen)")
check(len(status) == len(name2id), "no two definitions share an id")

# the faults, and the sections they sit on
csv.field_size_limit(10**9)
FAULTS = list(csv.DictReader(open(os.path.join(ROOT, "data", "faults.csv"), encoding="utf-8")))
ustatus = {}
for sid, st in status.items():
    u = unit(sid)
    if u and (u == sid or u not in ustatus):
        ustatus[u] = st
faulted = collections.defaultdict(set); fst = collections.Counter()
for r in FAULTS:
    u = unit(r["provision_id"])
    fst[ustatus.get(u, "not defined")] += 1
    if u and title(u):
        faulted[title(u)].add(u)
check(fst["not defined"] == 0, "every fault sits on a section that Lexifina's structure files define: " + ", ".join(f"{v:,} {k}" for k, v in fst.most_common()))

raw = collections.Counter()          # (corpus, exact|section) -> references, counted by the opening bracket alone
edge = collections.Counter()         # (citing section, cited section) -> references
fate = collections.Counter()
into = collections.Counter()         # (corpus, exact|section, usc|cfr) -> references
for corp in CORPORA:
    for f in files(corp):
        b = os.path.basename(f)
        kind = "exact" if re.fullmatch(r"R\d+\.lean", b) else "section" if re.fullmatch(r"C\d+\.lean", b) else None
        if not kind:
            continue
        t = open(f, encoding="utf-8").read()
        n_open = t.count("⟨⟨")
        found = REF.findall(t)
        if n_open != len(found):
            bad.append(f"{f}: {n_open} references by bracket count, {len(found)} read")
        raw[(corp, kind)] += n_open
        for a, b2 in found:
            sa, sb = name2id.get(a), name2id.get(b2)
            if sa is None or sb is None:
                fate["names a definition that is not in the structure files"] += 1
                continue
            into[(corp, kind, sb.split("/")[2])] += 1
            ua, ub = unit(sa), unit(sb)
            if not ua or not ub:
                fate["one end is above the level of a section"] += 1
            elif ua == ub:
                fate["inside one section or document (not drawn)"] += 1
            else:
                edge[(ua, ub)] += 1

summary = json.load(open(os.path.join(ROOT, "data", "build_summary.json")))
total = sum(raw.values())
codes = lambda k: sum(raw[(c, k)] for c in ("Usc", "Cfr", "Const"))
check(codes("exact") == summary["references"]["exact"] and codes("section") == summary["references"]["section_level"],
      f"references in the codes: {codes('exact'):,} exact and {codes('section'):,} at section level, as in Lexifina's summary")
for corp, key in (("Stat", "stat"), ("Pres", "pres"), ("Guid", "guid"), ("Scotus", "scotus")):
    s = summary["beyond_the_codes"]["references"][key]
    ok = raw[(corp, "exact")] == s["references proved exact"] and raw[(corp, "section")] == s["references proved section"]
    for kind, word in (("exact", "exact"), ("section", "section")):
        for code in ("usc", "cfr"):
            want = s.get(f"references proved {word} into {code}")
            if want is not None:
                ok = ok and into[(corp, kind, code)] == want
    check(ok, f"references from {corp}: {raw[(corp,'exact')]:,} exact and {raw[(corp,'section')]:,} at section level, and how many of each land in the U.S. Code and the CFR, as in Lexifina's summary")
totals = json.load(open(os.path.join(WEB, "totals.json")))
check(total == totals["references"], f"all references: {total:,}, the figure the site states")

# ---- titles ----
inforce = collections.defaultdict(set)
for sid, st in status.items():
    u = unit(sid)
    if st == "inForce" and u and title(u):
        inforce[title(u)].add(u)
gl = collections.Counter(); inside = collections.Counter()
cites, cited = collections.defaultdict(set), collections.defaultdict(set)
tgt, src = collections.defaultdict(collections.Counter), collections.defaultdict(collections.Counter)
drawn_in = collections.Counter()
for (a, b), n in edge.items():
    cites[a].add(b); cited[b].add(a)
    ga, gb = title(a), title(b)
    if not ga or not gb:
        fate["one end is in a title that does not exist"] += n
    elif ga != gb:
        gl[(ga, gb)] += n; tgt[(ga, gb)][b] += n; src[(ga, gb)][a] += n
        fate["between two titles (the arcs on the first view)"] += n
    elif a in inforce[ga] | faulted[ga] and b in inforce[ga] | faulted[ga]:
        drawn_in[ga] += n
        fate["between two sections of one title (the arcs inside a title)"] += n
    else:
        fate["inside one title, with an end that is not in force (not drawn)"] += n
check(sum(fate.values()) == total, "every reference is accounted for:")
for k, v in sorted(fate.items(), key=lambda x: -x[1]):
    print(f"        {v:>9,}  {k}")

site_gl = {(a, b): n for a, b, n in json.load(open(os.path.join(WEB, "glinks.json")))}
check(site_gl == dict(gl), f"title-to-title counts: all {len(gl):,} directed pairs match ({sum(gl.values()):,} references)")

groups = {g["id"]: g for g in json.load(open(os.path.join(WEB, "groups.json")))}
check(set(groups) >= set(inforce) and all(groups[g]["sections"] == len(inforce[g]) for g in inforce)
      and all(groups[g]["sections"] == 0 for g in set(groups) - set(inforce)),
      f"sections in force per title: all {len(inforce)} titles match ({sum(map(len, inforce.values())):,} sections)")
check(all(groups[g]["refs_out"] == sum(n for (a, _), n in gl.items() if a == g) for g in groups),
      "each title's count of citations to the rest of federal law (the base of the share shown in a pair panel)")

# ---- sections ----
n_edges = n_rows = 0; sec_ok = True; deg_ok = True; why = ""
for g in sorted(inforce):
    d = json.load(open(os.path.join(WEB, "g", f"{g}.json")))
    F = d["fields"]; iu, ic, ib = F.index("unit"), F.index("cites"), F.index("cited_by")
    us = [r[iu] for r in d["rows"]]
    if set(us) != inforce[g] | faulted[g] or len(us) != len(set(us)):
        sec_ok = False; why = why or f"{g}: section list differs"
        continue
    got = collections.Counter()
    for i, j, n in d["edges"]:
        got[(us[i], us[j])] += n
    shown = inforce[g] | faulted[g]
    want = {(a, b): n for (a, b), n in edge.items() if a in shown and b in shown}
    if dict(got) != want:
        sec_ok = False; why = why or f"{g}: section-to-section counts differ"
    if groups[g]["internal_refs"] != drawn_in[g]:
        sec_ok = False; why = why or f"{g}: internal total differs"
    for r in d["rows"]:
        if r[ic] != len(cites[r[iu]]) or r[ib] != len(cited[r[iu]]):
            deg_ok = False; why = why or f"{r[iu]}: cites/cited by differ"
    n_edges += len(want); n_rows += len(us)
check(sec_ok, f"sections drawn (those in force, plus {n_rows - sum(map(len, inforce.values()))} not in force that carry faults) and the citations among them: all {n_rows:,} sections and {n_edges:,} section-to-section counts match" + (f" [{why}]" if not sec_ok else ""))
check(deg_ok, "each section's \"cites\" and \"cited by\" counts across all of federal law")

# ---- pair panels ----
P = {}
for f in glob.glob(os.path.join(WEB, "pairs", "*.json")):
    for a, recs in json.load(open(f)).items():
        for b, rec in recs.items():
            P[(a, b)] = rec
pair_ok = set(k for k, v in P.items() if "n" in v) == set(gl); top_ok = True
for k, n in gl.items():
    r = P.get(k, {})
    if r.get("n") != n or r.get("ns") != len(src[k]) or r.get("nt") != len(tgt[k]):
        pair_ok = False
    for side, cnt in (("to", tgt[k]), ("frm", src[k])):
        shown = r.get(side, [])
        best = sorted(cnt.values(), reverse=True)[:len(shown)]
        if len(shown) != min(3, len(cnt)) or [x[1] for x in shown] != best or any(cnt.get(x[2]) != x[1] for x in shown):
            top_ok = False
check(pair_ok, f"pair panels: total, citing sections and cited sections for all {len(gl):,} pairs")
check(top_ok, "pair panels: the sections named most, and their counts, on both sides of every pair")

# ---- faults drawn on the chart ----
ft, fu, fp, fpp = collections.Counter(), collections.Counter(), collections.Counter(), collections.Counter()
rows = 0
for r in FAULTS:
    rows += 1
    u = unit(r["provision_id"]); g = title(r["provision_id"])
    if g:
        ft[g] += 1
        if u:
            fu[u] += 1
    if r["target_id"]:
        tg = title(r["target_id"])
        if g and tg and tg != g and tg in groups:
            fp[(g, tg)] += 1
            if r["basis"] == "proved":
                fpp[(g, tg)] += 1
site_ft = {g["id"]: g["faults"] for g in json.load(open(os.path.join(ROOT, "site-data", "groups.json")))}
check(all(site_ft.get(g, 0) == ft.get(g, 0) for g in set(site_ft) | set(ft)), f"fault bars under titles: all match faults.csv ({sum(ft.values()):,} of its {rows:,} faults sit in a title on the chart)")
fb_ok = True; nfb = 0
for g in sorted(inforce):
    d = json.load(open(os.path.join(WEB, "g", f"{g}.json")))
    iu, jf = d["fields"].index("unit"), d["fields"].index("faults")
    for r in d["rows"]:
        nfb += 1 if r[jf] else 0
        if r[jf] != fu.get(r[iu], 0):
            fb_ok = False
check(fb_ok, f"fault bars under sections: all match faults.csv ({nfb:,} sections with faults)")
check({k: v["fn"] for k, v in P.items() if v.get("fn")} == dict(fp), f"faults between titles in the pair panels: all {len(fp):,} match faults.csv ({sum(fp.values()):,} faults)")
# the red arcs below the line and their panels: links.json, with how many of each pair's faults were proved
site_links = {(a, b): (n, pr) for a, b, n, pr in json.load(open(os.path.join(ROOT, "site-data", "links.json")))}
check(site_links == {k: (n, fpp.get(k, 0)) for k, n in fp.items()}, f"red arcs between titles (links.json): all {len(fp):,} pairs, their faults and how many were proved ({sum(fpp.values()):,}), match faults.csv")

check(totals.get("references_between_titles") == fate["between two titles (the arcs on the first view)"]
      and totals.get("references_within_titles") == fate["between two sections of one title (the arcs inside a title)"]
      and totals.get("references_within_a_section") == fate["inside one section or document (not drawn)"],
      "the breakdown of references stated on the About tab")
if bad:
    sys.exit(f"\nverify_citations: {len(bad)} check(s) FAILED")
print("\nverify_citations: everything on the chart matches Lexifina's published data")
