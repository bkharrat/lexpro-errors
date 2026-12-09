# lexpro-errors

An open-source site that makes sense of the errors in US federal law.

In December 2026, Lexifina encoded all federal law in force (the Constitution, the U.S. Code and the Code of Federal Regulations, about 302,000 sections with 1.2 million cross-references) in the Lean proof assistant. Their checks found thousands of faults, and 2,365 logic errors were confirmed on a second reading. Many of these errors trace back to a later law that changed something it did not mention. Their data is public domain (CC0) at [lexifina/lean-us-law](https://github.com/lexifina/lean-us-law).

This project turns that data into something anyone can explore. It has two views:

- **Where the faults are.** Titles and bodies of law ranked by the faults found in them, filterable by family, shown as a shelf of bound volumes above a table you can open to read each title's faults.
- **The web.** A 3D map you can spin, drag and zoom. Titles are joined where a fault in one names a provision in another. Open a title to see its sections, and click any section to read its faults, with the quoted words, how each was found, and a link to the official text.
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

## Next steps

1. Rank the laws that introduced faults, once that tracing is available under an open licence.
2. Add the full web of working cross-references from the official U.S. Code and CFR XML.
3. Add a way for readers to report a finding they think is wrong.
4. Host it on GitHub Pages.

## Credits

Data: [Lexifina](https://lexifina.com), [lean-us-law](https://github.com/lexifina/lean-us-law) (CC0-1.0).
Code in this repository: MIT License.
