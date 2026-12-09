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

1. Where the faults are (`#titles`). Titles and bodies of law ranked by faults found, filterable by family. Drawn as a shelf of bound volumes (top 18), above a ruled table of all of them. Opening a row shows its kinds and sample faults, and offers "Open this title in the web". (The original plan was "laws that broke laws"; see the data notes below for why it waits.)
2. The web (`#web`). A 3D graph using 3d-force-graph (pinned at 1.79.1 from jsDelivr), orbit controls. Two levels: titles (107 nodes; a line is a fault in one title that names a provision in another) and the sections of one title (its sections with faults, plus grey nodes for provisions elsewhere that its faults name). Red marks a section with a logic fault. Users can spin it (auto-rotate stops on first interaction), drag points, zoom with buttons or the scroll wheel, toggle "Errors only", search by citation, and click any node to fly the camera to it and open an inspector panel (cites, cited by, errors with cause and evidence). Title labels are HTML overlays projected each frame.

3. About the data (`#about`): source commit, how each fault is known, the five families, what the lines mean, what is missing.

The site is `index.html` plus the JSON in `site-data/`, all built from Lexifina's real data. No sample data remains. Serve the folder (`python3 -m http.server`); opening the file directly can't fetch the JSON.

## Design decisions (keep these)

The owner rejected a first version as generic. The current identity comes from law books and was built with the frontend-design and dataviz skills:
- Palette: buckram green `#13241d` (graph field and shelf), spine `#24463a`, foil gold `#c49022` for U.S. Code nodes, register blue `#4e9ff0` for regulations, red `#ff5a5f` (dark) / `#d7263d` (light) for errors. Light-mode text variants: gold `#9a6f0e`, blue `#1d6fd0`. This three-color set passed the dataviz palette validator (lightness band, chroma, CVD separation, contrast) on the green surface. Re-run the validator if you change it.
- Type: Libre Caslon Text for headlines, citations and big numbers. Public Sans (the federal government's typeface) for everything else.
- Avoid: KPI tile grids, middle-dot meta strings, all-caps labels, monospace data labels, card grids, gradients used as decoration.
- Accuracy is the top priority. Every figure must come from `site-data/`, which `scripts/build_data.py` builds and checks against Lexifina's own `results/summary.json`. Never hand-type a count into the page.
- Respect prefers-reduced-motion, keyboard focus, and phone widths (the table hides two columns under 640px; the inspector becomes a bottom sheet under 700px).

## Data

Lexifina's results live in `results/` of their repo. `scripts/fetch-data.sh` downloads them into `data/` (git-ignored), pinned to lean-us-law commit 715f0c4 (8 Dec 2026). `scripts/build_data.py` turns them into `site-data/` (committed) and stops if any count disagrees with Lexifina's summary. To update: change COMMIT in the fetch script, rerun both, check the output.

Build notes: provisions are grouped by corpus and title (`usc-26`, `cfr-40`, and `pl`, `fr`, `pres`, `scotus`, `const` for statutes outside the Code, agency guidance, presidential instruments, Supreme Court holdings, the Constitution). A "unit" is the section or document a provision belongs to. Official title names are in `scripts/ref/` (U.S. Code from uscode.house.gov, CFR from the eCFR API). Three faults cite titles that don't exist (e.g. 75 U.S.C.); they stay listed but make no map node. Titles 1 and 9 of the U.S. Code have no faults but appear on the map because faults elsewhere name them.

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
2. Split the page into `index.html`, `css/` and `js/` if it grows further.
3. Get the real section-to-section reference graph, either exported from their Lean encoding (`UsLaw/` references layer) or parsed from the official U.S. Code (uscode.house.gov USLM XML) and eCFR XML. Precompute a 3D layout offline so 300,000 points render smoothly; draw sections with a GPU-friendly renderer if 3d-force-graph struggles.
4. Laws that broke laws: get Lexifina's permission to reuse their introducing-law tracing (or ask them to add it to the CC0 repo), or derive it ourselves from the U.S. Code's amendment notes and the CFR's source notes. Then add the leaderboard back.
5. Add a way for readers to report a finding they think is wrong.
6. Host it on GitHub Pages.

## Working with Bilal

- Write plainly: short responses, plain prose, no catchy headings or bolded labels, no "not X but Y" phrasing.
- Be proactive: fill gaps with stated assumptions and hand over working results.
- If something fails, try two or three other routes before reporting it can't be done.
- Keep this project separate from his other projects unless he asks.
