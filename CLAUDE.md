# lexpro-errors: context for Claude Code

This file carries over the planning done before the repo existed. Read it before changing anything.

## What this project is

An open-source, purely informational website that helps people make sense of Lexifina's formalization of US federal law in Lean. The owner is Bilal Kharrat (GitHub: bkharrat).

Background: in December 2026 Lexifina encoded all federal law in force (the Constitution, the U.S. Code and the Code of Federal Regulations, 302,443 sections, about 1.2 million cross-references, about 2.2 million typed rules) as Lean 4 code. Lean proved structural faults (references to provisions that don't exist or aren't in force, duplicate numbering). Other faults were found by scripts or by reading the text, then confirmed on a second reading. Their blog headline (5 December): 4,626 logic errors flagged, 2,365 held on a second reading. Their REPORT.md (7 December) later regrouped the kinds and withdrew duplicates, which cut the logic family to 1,516. The site's headline still says 2,365 and must be updated to match the current release. About one in five errors traces to a named amendment that introduced it. Example: a 2014 move of national park law from title 16 to title 54 (Pub. L. 113-287) left 286 references pointing at old numbers.

Sources:
- Blog post: https://lexifina.com/blog/logical-errors-in-us-law
- Data and code (CC0-1.0, public domain): https://github.com/lexifina/lean-us-law
- Lean proofs show only where structure breaks. They do not show what the law means. Reading-based findings depend on a second reading agreeing, and some are judgment calls. The site must always say how each error was found.

## The site: two tabs

1. Laws that broke laws (`#leaderboard`). A leaderboard of the laws that left the most errors behind. Drawn as a shelf of bound law volumes, each spine's height set by its error count, above a ruled table you can search, filter by decade and sort. Clicking a law expands its errors and offers "See what it broke in the web".
2. The web (`#web`). A 3D graph of federal law using 3d-force-graph (pinned at 1.79.1 from jsDelivr), orbit controls. Two levels: titles (about 100 nodes, edges weighted by references between titles) and sections (each section a point, pulled into a cluster per title by a custom force). Users can spin it (auto-rotate stops on first interaction), drag points, zoom with buttons or the scroll wheel, toggle "Errors only", search by citation, and click any node to fly the camera to it and open an inspector panel (cites, cited by, errors with cause and evidence). Title labels are HTML overlays projected each frame.

The whole site is currently one static file, `index.html`, with **sample data generated in the page**. Only the 2,365 figure is real.

## Design decisions (keep these)

The owner rejected a first version as generic. The current identity comes from law books and was built with the frontend-design and dataviz skills:
- Palette: buckram green `#13241d` (graph field and shelf), spine `#24463a`, foil gold `#c49022` for U.S. Code nodes, register blue `#4e9ff0` for regulations, red `#ff5a5f` (dark) / `#d7263d` (light) for errors. Light-mode text variants: gold `#9a6f0e`, blue `#1d6fd0`. This three-color set passed the dataviz palette validator (lightness band, chroma, CVD separation, contrast) on the green surface. Re-run the validator if you change it.
- Type: Libre Caslon Text for headlines, citations and big numbers. Public Sans (the federal government's typeface) for everything else.
- Avoid: KPI tile grids, middle-dot meta strings, all-caps labels, monospace data labels, card grids, gradients used as decoration.
- Every view must label sample data until real data replaces it.
- Respect prefers-reduced-motion, keyboard focus, and phone widths (the table hides two columns under 640px; the inspector becomes a bottom sheet under 700px).

## Data

Lexifina's results live in `results/` of their repo. Use `scripts/fetch-data.sh` to download them into `data/` (git-ignored because `faults.csv` is 29 MB, over GitHub's web upload limit).

- `results/faults.csv`: all 65,288 faults. Columns: id, family, kind, basis, citation, provision_id, official_url, words, target_citation, target_id, explanation, severity, source, where, cause, shape, in_force, lean_decl, lean_file, screen_note, featured.
  - family counts: reference 33,991; wording 21,777; outdated 7,693; logic 1,516; numbering 311.
  - basis counts: reading 31,512; proved 26,199; mechanical 7,577.
- `results/logical.csv`: the 1,516 logic faults only.
- `results/SCHEMA.md`: column definitions. Read it before writing the pipeline.
- Also available: faults.parquet, faults.sqlite, faults.jsonl, per-family CSVs, and `results/states/<state>/` for state law.
- Building their Lean project needs about 30 GB of RAM. Don't build it. The published results are enough.

## Next steps

1. Write a data pipeline (Python is fine) that reads `data/faults.csv` and emits compact JSON for the site: errors per title and per section, each with family, kind, basis and explanation. Note: the `cause` column is NOT the amending law; it says why a reference fails (`level word`, `reserved`, `undefined term`, `self-reference`, `no antecedent`). The public fault list has no column naming the law that introduced each fault.
2. Replace the sample data in `index.html` with that JSON, fetched at load. Split the page into `index.html`, `css/`, `js/` and `data/site/` when it grows.
3. Get the real section-to-section reference graph, either exported from their Lean encoding (`UsLaw/` references layer) or parsed from the official U.S. Code (uscode.house.gov USLM XML) and eCFR XML. Precompute a 3D layout offline so 300,000 points render smoothly; draw sections with a GPU-friendly renderer if 3d-force-graph struggles.
4. Build the leaderboard of laws that broke laws. Since faults.csv doesn't name the introducing law, first search the lean-us-law repo (`data/summary.json`, `data/verify/`, `visualisations/17-cause.png`) for the amendment tracing their blog describes. If it isn't released, derive it: for reference faults, find when the cited section was moved or repealed using the U.S. Code's release points or Lexifina's "Git for the US Code" project (https://lexifina.com/blog/git-for-the-us-code), or ask Lexifina for the data. Show each error's evidence level (proved in Lean, found by script, found by reading).
5. Add a way for readers to report a finding they think is wrong.
6. Host it on GitHub Pages.

## Working with Bilal

- Write plainly: short responses, plain prose, no catchy headings or bolded labels, no "not X but Y" phrasing.
- Be proactive: fill gaps with stated assumptions and hand over working results.
- If something fails, try two or three other routes before reporting it can't be done.
- Keep this project separate from his other projects unless he asks.
