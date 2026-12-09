# lexpro-errors

An open-source site that makes sense of the errors in US federal law.

In December 2026, Lexifina encoded all federal law in force (the Constitution, the U.S. Code and the Code of Federal Regulations, about 302,000 sections with 1.2 million cross-references) in the Lean proof assistant. Their checks found thousands of faults, and 2,365 logic errors were confirmed on a second reading. Many of these errors trace back to a later law that changed something it did not mention. Their data is public domain (CC0) at [lexifina/lean-us-law](https://github.com/lexifina/lean-us-law).

This project turns that data into something anyone can explore. It has two views:

- **Where the faults are.** Titles and bodies of law ranked by the faults found in them, filterable by family, shown as a shelf of bound volumes above a table you can open to read each title's faults.
- **The web.** A 3D map you can spin, drag and zoom. Titles are joined by the citations between them. Open a title to see all its sections on a sphere in reading order, with citations drawn between them, colored by faults or by what each section mainly does. Click a section to read what it requires, forbids, allows or defines (Lexifina's reading of its rules), its faults, and what it cites.
- **About the data.** The source, what each kind of evidence means, and what is missing.

## Status

All figures come from Lexifina's published results at lean-us-law commit 715f0c4 (8 December 2026): 65,288 faults, 1,516 of them logic faults. The build script checks every count against Lexifina's own summary. The ranking of laws that introduced faults is not here yet, because that tracing isn't in Lexifina's public-domain release.

## Run it

The page loads its data from `site-data/`, so serve the folder:

```
python3 -m http.server
```

Then visit http://localhost:8000. The 3D view uses [3d-force-graph](https://github.com/vasturiano/3d-force-graph), loaded from jsDelivr.

## Rebuild the data

```
bash scripts/fetch-data.sh      # downloads Lexifina's results, pinned to one commit
python3 scripts/build_data.py   # writes site-data/, checking every count
```

To rebuild the web data (structure, citations, rules), which reads lean-us-law's Lean files:

```
bash scripts/fetch-layers.sh    # ~1.1 GB, every file checked against its git hash
LEAN_US_LAW=../ext/raw python3 scripts/build_web.py
```

## Next steps

1. Rank the laws that introduced faults, once that tracing is available under an open licence.
2. Add section headings and CFR part names to the web.
3. Add a way for readers to report a finding they think is wrong.
4. Host it on GitHub Pages.

## Credits

Data: [Lexifina](https://lexifina.com), [lean-us-law](https://github.com/lexifina/lean-us-law) (CC0-1.0).
Code in this repository: MIT License.
