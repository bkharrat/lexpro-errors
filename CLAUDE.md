# lexpro-errors: context for Claude Code

This file carries over the planning done before the repo existed. Read it before changing anything.

## What this project is

An open-source, purely informational website that helps people make sense of Lexifina's formalization of US federal law in Lean. The owner is Bilal Kharrat (GitHub: bkharrat).

Background: in December 2026 Lexifina encoded all federal law in force (the Constitution, the U.S. Code and the Code of Federal Regulations, 302,443 sections, about 1.2 million cross-references, about 2.2 million typed rules) as Lean 4 code. Lean proved structural faults (references to provisions that don't exist or aren't in force, duplicate numbering). Other faults were found by scripts or by reading the text, then confirmed on a second reading. Their blog headline (5 December): 4,626 logic errors flagged, 2,365 held on a second reading. Their REPORT.md (7 December) later regrouped the kinds and withdrew duplicates, which cut the logic family to 1,516. The site now uses the current release's figures. About one in five errors traces to a named amendment that introduced it. Example: a 2014 move of national park law from title 16 to title 54 (Pub. L. 113-287) left 286 references pointing at old numbers.

Sources:
- Blog post: https://lexifina.com/blog/logical-errors-in-us-law
- Data and code (CC0-1.0, public domain): https://github.com/lexifina/lean-us-law
- Lean proofs show only where structure breaks. They do not show what the law means. Reading-based findings depend on a second reading agreeing, and some are judgment calls. The site must always say how each error was found.

## The site: three tabs

1. Where the faults are (`#titles`). Titles and bodies of law ranked by faults found, filterable by family. Drawn as a shelf of bound volumes (top 18, the ranking), above an index of every title (the owner asked to replace the long ranked table): three sections, U.S. Code, Code of Federal Regulations, Other federal law, each a grid of tiles in title-number order, shaded in five steps of red by fault count (bins are quantiles of the current counts rounded to 1-2-5 numbers, with a legend; text contrast checked at 4.5:1 or more in both modes). A search box dims tiles that don't match. Clicking a tile opens its details on the row below it. Each book shows the title's name large and its citation ("Title 26, CFR") small, with a band at the left of the spine for its body of law (gold U.S. Code, blue regulations, pale other). Opening a row shows its kinds and sample faults, and offers "Show its citations". (The original plan was "laws that broke laws"; see the data notes below for why it waits.)
2. Citations (`#web`, the hash is kept for old links). An arc diagram after Chris Harrison and Christoph Römhild's Bible cross-references (2007). The owner preferred it to the earlier 3D web and sphere, which are gone. All 107 parts of federal law sit on one baseline in reading order (Constitution, U.S. Code 1-54, statutes outside the Code, presidential instruments, CFR 1-50, agency guidance, Supreme Court); each arc joins two parts that cite each other (both directions merged), colored gold among statutes and other law, blue among regulations and guidance, sage between the two; red bars below count faults. Plain canvas, no libraries: one canvas for the arcs, one on top for the axis, labels and highlights. Clicking an arc is the key interaction the owner asked for: everything else fades to 8%, the arc is drawn from the citing side to the cited side, both ends are labeled, and the panel says only: the two parts, the total, how many run each way, how many sections on each side, the share of the citing part's outside citations, the three sections named most, and the faults in one part that point at the other (with one example). Clicking a title shows its arcs and its closest ties; "Open its sections" lays a title's sections on the same line (scroll to zoom, drag to pan; arcs that leave the view fade, arcs that pass over it are dropped). Clicking a section shows up to five of its rules, its faults and its citations; clicking an arc between sections shows the first rule of each and any fault on that citation. The line is laid out in the space the panel leaves free. The owner wants this view mostly visual, with only text that is valuable; keep the panel short.

3. About the data and site (`#about`): source commit, how each fault is known, the five families, what the lines mean, what is missing, and a centered colophon at the end: one line at body size, a gold § then "Compiled by: Bilal Kharrat" (the owner asked for it small and on one line), links to https://x.com/bilal_kharrat and https://www.linkedin.com/in/bilal-kharrat-536602205/ (rel="me", no logos), a line that the findings are Lexifina's and the site is independent of Lexifina, and the typefaces. The main tab ends with one quiet credit line linking the same two profiles.

The site is `index.html` (markup and styles), `js/app.js` (all script), `fonts/` (the two typefaces, self-hosted, OFL) plus the JSON in `site-data/` (faults) and `site-data/web/` (structure, citations, rules, pairs of titles), all built from Lexifina's real data. No sample data remains. Serve the folder (`python3 -m http.server`); opening the file directly can't fetch the JSON.

## Design decisions (keep these)

The owner rejected a first version as generic. The current identity comes from law books and was built with the frontend-design and dataviz skills:
- Rule categories (kept for any future "what it does" coloring; not drawn at the moment): obligations `#c49022` (duty, prohibition, penalty), permissions `#4e9ff0` (permission, power, right, exemption), definitions `#e0699a`, machinery neutral `#8fa396` (procedure, effect, establishment, appropriation, purpose, other). Validated on the green surface.
- Palette: buckram green `#13241d` (graph field and shelf), spine `#24463a`, foil gold `#c49022` for U.S. Code nodes, register blue `#4e9ff0` for regulations, red `#ff5a5f` (dark) / `#d7263d` (light) for errors. Light-mode text variants: gold `#9a6f0e`, blue `#1d6fd0`. This three-color set passed the dataviz palette validator (lightness band, chroma, CVD separation, contrast) on the green surface. Re-run the validator if you change it.
- Type: Libre Caslon Text for headlines, citations and big numbers. Public Sans (the federal government's typeface) for everything else. Both are served from `fonts/` (latin subset; Caslon 400 and 700, Public Sans variable), not from Google.
- Avoid: KPI tile grids, middle-dot meta strings, all-caps labels, monospace data labels, card grids, gradients used as decoration.
- Accuracy is the top priority. Every figure must come from `site-data/`, which `scripts/build_data.py` builds and checks against Lexifina's own `results/summary.json`. Never hand-type a count into the page.
- Respect prefers-reduced-motion, keyboard focus, and phone widths (the table hides two columns under 640px; the inspector becomes a bottom sheet under 700px).

## Security (keep these)

The owner plans to publish the site and asked for it to be as secure as possible. See SECURITY.md.
- `index.html` carries a content security policy in a meta tag: `default-src 'none'`, scripts, fonts and fetches from 'self' only. So: no inline `<script>`, no `onclick=` attributes, no CDN scripts or fonts, no third-party requests, with one exception the owner asked for: Cloudflare Web Analytics, allowed in script-src as `https://static.cloudflareinsights.com/beacon.min.js/` in both the meta tag and `_headers` (Cloudflare injects it on the custom domain; it reports to /cdn-cgi/rum on the same origin). Inline `style` is allowed (the page uses style attributes for bar widths).
- All script lives in `js/app.js` inside one block, with no globals. Every value from the data goes through `esc()` before `innerHTML`; links from the data go through `safeUrl()`, which allows only https links to the four official publishers (`LINK_HOSTS`, mirrored in `build_data.py`, which fails the build on any other link).
- Run `python3 scripts/security_check.py` after any change to the page or script. It poisons every data file with injection payloads, drives the page with the policy off, and fails if anything runs or any link leaves the allowed hosts; then it loads the real site with the policy on and fails on any violation or third-party request.
- The claude.ai artifact holds at most 512 files; it is at 509.

## Checking accuracy (the owner cares about this most)

`LEAN_US_LAW=../ext/raw python3 scripts/verify_citations.py` recounts everything the Citations chart shows from the raw Lean files and faults.csv, with its own regex reader and its own idea of sections and titles (it shares no code with build_web.py), and compares in full, nothing sampled: reference totals by corpus against Lexifina's summary (including its counts into the U.S. Code and CFR), all 3,456 title-to-title counts, every title's sections and every section-to-section count, each section's cites and cited-by, every pair panel, and every fault bar. Run it after any change to build_web.py or the pinned commit. Of the 1,277,958 references, 218,004 run between titles (first view), 534,528 between sections of one title (inside a title), and 525,426 inside one section (not drawn); the About tab states this from totals.json.

## Data

Lexifina's results live in `results/` of their repo. `scripts/fetch-data.sh` downloads them into `data/` (git-ignored), pinned to lean-us-law commit 715f0c4 (8 Dec 2026). `scripts/build_data.py` turns them into `site-data/` (committed) and stops if any count disagrees with Lexifina's summary. To update: change COMMIT in the fetch script, rerun both, check the output.

Build notes: provisions are grouped by corpus and title (`usc-26`, `cfr-40`, and `pl`, `fr`, `pres`, `scotus`, `const` for statutes outside the Code, agency guidance, presidential instruments, Supreme Court holdings, the Constitution). A "unit" is the section or document a provision belongs to. Official title names are in `scripts/ref/` (U.S. Code from uscode.house.gov, CFR from the eCFR API). Three faults cite titles that don't exist (e.g. 75 U.S.C.); they stay listed but make no map node. Titles 1 and 9 of the U.S. Code have no faults but appear on the map because faults elsewhere name them.

The web layer: `scripts/fetch-layers.sh` downloads lean-us-law's Lean files (structure `UsLaw/<Corpus>`, references in `R*.lean` exact / `C*.lean` section-level, rules in `UsLaw/Rules/<Corpus>`; about 1.1 GB, hash-checked) to `../ext/raw`. `scripts/build_web.py` (with `scripts/lean_lite.py`, a reader for the Lean subset these files use) writes `site-data/web/` and checks every total against `data/summary.json`: 1,277,958 references (codes 1,215,935 exact + 15,234 section-level), 2,361,201 rules (codes 2,175,330, by kind too). Quirks found: the structure files spell 5,630 ids with an en dash (12 U.S.C. 1701z–3) where faults.csv, citations and official links use a hyphen; the build reads them as hyphens, otherwise 1,060 sections appear twice, once with their faults and once with their citations and rules (this was a real bug, found by verify_citations.py); 12 reserved CFR sections carry faults, so they are drawn but not counted as sections in force (314,802); 11 section names contain a space (e.g. 12 CFR 1222. 27); 33 executive orders have their rules copied word for word into two files (counted once, as Lexifina does), while some sections in other corpora have rules split across two files (both halves count); 5 rules sit on law not in force (the Eighteenth Amendment, one Supreme Court holding) and are left off the map. Rule quotes are not shipped (the page links to the official text instead). `site-data/web/pairs/<k>.json` (eight parts to a file, because the claude.ai artifact host caps an artifact at 512 files; `groups.json` gives each part's file as `pairs`) holds, for each part g and each part it cites or has faults pointing at: citations, citing and cited section counts, the three sections named most on each side, and the faults in g whose target lies in the other part (counts by kind and two examples); the build checks every pair against glinks.json and the fault pairs against links.json. Section order breaks ties such as 14 CFR 3 and 14 CFR 03 by the id itself, so builds are identical whatever Python's hash seed.

Introducing law: Lexifina's explorer (lexifina.com/watch/us-law-errors) traces faults to the law, rule or document that introduced them (it loads `lexifina.com/us-law-errors/<commit>/laws.json`). That data is NOT in the CC0 repo, and Lexifina's terms of service restrict redistributing site content, so don't copy it into this repo without their permission.

- `results/faults.csv`: all 65,288 faults. Columns: id, family, kind, basis, citation, provision_id, official_url, words, target_citation, target_id, explanation, severity, source, where, cause, shape, in_force, lean_decl, lean_file, screen_note, featured.
  - family counts: reference 33,991; wording 21,777; outdated 7,693; logic 1,516; numbering 311.
  - basis counts: reading 31,512; proved 26,199; mechanical 7,577.
- `results/logical.csv`: the 1,516 logic faults only.
- `results/SCHEMA.md`: column definitions. Read it before writing the pipeline.
- Also available: faults.parquet, faults.sqlite, faults.jsonl, per-family CSVs, and `results/states/<state>/` for state law.
- Building their Lean project needs about 30 GB of RAM. Don't build it. The published results are enough.

## Next steps

1. Done: data pipeline and real data in the page. Note: the `cause` column is NOT the amending law; it says why a reference fails.
2. Done in part: script is in `js/app.js`. Styles stay in `index.html`.
3. Done: real citations and rules, drawn as arcs. Next: section headings (eCFR API structure JSON, U.S. Code XML) so sections have names, and CFR part names. A possible addition: draw the faulty citations between titles (links.json) as their own red arcs.
4. Laws that broke laws: get Lexifina's permission to reuse their introducing-law tracing (or ask them to add it to the CC0 repo), or derive it ourselves from the U.S. Code's amendment notes and the CFR's source notes. Then add the leaderboard back.
5. Add a way for readers to report a finding they think is wrong.
6. Hosting: live at https://faultsinthelaw.org (also www. and https://lexpro-errors.pages.dev; domain registered through Cloudflare Registrar, renews yearly at cost) (Cloudflare Pages project lexpro-errors, account Bkharrat4400@gmail.com), built from this repo's main branch. The Cloudflare GitHub app is installed on this one repository only. `404.html` gives unknown addresses a real 404 (otherwise Pages serves the home page for everything). Build command `bash scripts/cf-build.sh`, output directory `dist`, no framework. `_headers` sets the security headers (keep it in step with the meta CSP in index.html). Each push to main redeploys.

## Working with Bilal

- Write plainly: short responses, plain prose, no catchy headings or bolded labels, no "not X but Y" phrasing.
- Be proactive: fill gaps with stated assumptions and hand over working results.
- If something fails, try two or three other routes before reporting it can't be done.
- Keep this project separate from his other projects unless he asks.
