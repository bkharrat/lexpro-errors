# lexpro-errors

Live at https://faultsinthelaw.org

Made by Bilal Kharrat ([X](https://x.com/bilal_kharrat), [LinkedIn](https://www.linkedin.com/in/bilal-kharrat-536602205/)). The findings are Lexifina's; this site is independent of Lexifina.

An open-source site that makes sense of the errors in US federal law.

In December 2026, Lexifina encoded all federal law in force (the Constitution, the U.S. Code and the Code of Federal Regulations, about 302,000 sections with 1.2 million cross-references) in the Lean proof assistant. Their checks found thousands of faults, and 2,365 logic errors were confirmed on a second reading. Many of these errors trace back to a later law that changed something it did not mention. Their data is public domain (CC0) at [lexifina/lean-us-law](https://github.com/lexifina/lean-us-law).

This project turns that data into something anyone can explore. It has two views:

- **Where the faults are.** Titles and bodies of law ranked by the faults found in them, filterable by family, shown as a shelf of bound volumes above the citation map, where the faults that point from one part to another hang below the line as red arcs.
- **Citations.** All of federal law laid along one line in reading order, with every citation between its parts drawn as an arc and the faults hanging below, after Chris Harrison and Christoph Römhild's arc diagram of the Bible's cross-references. Click an arc to see it alone: which way the citations run, the sections named most, and the faults between the two parts. Open a title to see its sections the same way, and click a section to read what it requires, forbids, allows or defines (Lexifina's reading of its rules), its faults, and what it cites.
- **About the data.** The source, what each kind of evidence means, and what is missing.

## Status

All figures come from Lexifina's published results at lean-us-law commit 715f0c4 (8 December 2026): 65,288 faults, 1,516 of them logic faults. The build script checks every count against Lexifina's own summary. The ranking of laws that introduced faults is not here yet, because that tracing isn't in Lexifina's public-domain release.

## Run it

The page loads its data from `site-data/`, so serve the folder:

```
python3 -m http.server
```

Then visit http://localhost:8000. The page has no dependencies and loads nothing from other hosts; its two typefaces (Libre Caslon Text and Public Sans, both under the SIL Open Font License) are in `fonts/`. See SECURITY.md for how the site is locked down and how to test it.

## Rebuild the data

```
bash scripts/fetch-data.sh      # downloads Lexifina's results, pinned to one commit
python3 scripts/build_data.py   # writes site-data/, checking every count
```

To check the Citations chart against Lexifina's files, independently of the build (it recounts every title, section and pair):

```
LEAN_US_LAW=../ext/raw python3 scripts/verify_citations.py
```

To rebuild the web data (structure, citations, rules), which reads lean-us-law's Lean files:

```
bash scripts/fetch-layers.sh    # ~1.1 GB, every file checked against its git hash
LEAN_US_LAW=../ext/raw python3 scripts/build_web.py
```

Sections carry their official headings, read from the versions Lexifina's build read (U.S. Code release point 119-149, the eCFR at 3 December 2026) and from the names in Lexifina's own files. Both build scripts need `data/headings.json`:

```
bash scripts/fetch-headings.sh  # ~1.4 GB of sources in ../ext/headings, then builds data/headings.json
python3 scripts/build_data.py
LEAN_US_LAW=../ext/raw python3 scripts/build_web.py
python3 scripts/verify_headings.py ../ext/headings/xml_uscAll@119-149.zip ../ext/headings/ecfr/struct ../ext/headings/PLAW-119-public.zip ../ext/raw
python3 scripts/spot_check_headings.py 80   # a sample against govinfo's annual editions
```

## Next steps

1. Rank the laws that introduced faults, once that tracing is available under an open licence.
2. Add CFR part names to the citation map.
3. Add a way for readers to report a finding they think is wrong.

## Credits

Data: [Lexifina](https://lexifina.com), [lean-us-law](https://github.com/lexifina/lean-us-law) (CC0-1.0).
Code in this repository: MIT License.
