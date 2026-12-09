# lexpro-errors

An open-source site that makes sense of the errors in US federal law.

In December 2026, Lexifina encoded all federal law in force (the Constitution, the U.S. Code and the Code of Federal Regulations, about 302,000 sections with 1.2 million cross-references) in the Lean proof assistant. Their checks found thousands of faults, and 2,365 logic errors were confirmed on a second reading. Many of these errors trace back to a later law that changed something it did not mention. Their data is public domain (CC0) at [lexifina/lean-us-law](https://github.com/lexifina/lean-us-law).

This project turns that data into something anyone can explore. It has two views:

- **Laws that broke laws.** A leaderboard of the laws that left the most errors behind, shown as a shelf of bound volumes, with a searchable table that lists each law's errors.
- **The web.** A 3D map of federal law you can spin, drag and zoom. You can switch between titles and individual sections, show only the errors, and click any point to see what it cites, what cites it, and what is wrong with it.

## Status

This is a design prototype. **All law names, counts and links in the page are sample data**, except the headline figure of 2,365 confirmed errors, which comes from Lexifina's published results.

## Run it

It is a single static page with no build step. Open `index.html` in a browser, or serve the folder:

```
python3 -m http.server
```

Then visit http://localhost:8000. The 3D view uses [3d-force-graph](https://github.com/vasturiano/3d-force-graph), loaded from jsDelivr.

## Next steps

1. Load Lexifina's fault list (`results/` in their repo) in place of the sample errors.
2. Export the section-to-section reference graph from their Lean encoding, or from the official U.S. Code and CFR XML, and precompute a layout so all 300,000 sections can be drawn smoothly.
3. Build the leaderboard from each error's traced amendment, and label every error by how it was confirmed: proved in Lean, found by script, or found by reading.
4. Add a way for readers to report a finding they think is wrong.

## Credits

Data: [Lexifina](https://lexifina.com), [lean-us-law](https://github.com/lexifina/lean-us-law) (CC0-1.0).
Code in this repository: MIT License.
