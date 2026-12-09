# Security

This is a static site: one HTML page, one script, three font files and JSON data. It has no server code, no accounts, no forms, no cookies and no storage, and it loads nothing from any other host.

What protects readers:

- A content security policy in `index.html` allows scripts, fonts and data only from the site itself. Inline scripts and event handlers cannot run.
- Every piece of text from the data is escaped before it reaches the page.
- Links out go only to `www.ecfr.gov`, `www.govinfo.gov`, `www.federalregister.gov`, `constitution.congress.gov` and GitHub. The page drops any other link, and `scripts/build_data.py` stops the build if the data contains one.
- The data is built from a pinned commit of lean-us-law, and the downloaded Lean files are checked against that commit's hashes.

`python3 scripts/security_check.py` tests this. It fills every data file with script-injection payloads and bad links, drives the page in a headless browser with the policy turned off, and fails if anything runs or any link escapes. Run it after any change to `index.html` or `js/app.js`.

What the site cannot do for itself: GitHub Pages does not let a site set HTTP headers, so the policy is delivered in a meta tag, which cannot forbid other sites from framing this one. The page has nothing to click that changes anything, so framing gains an attacker nothing. The security of the published site otherwise rests on the GitHub account that owns the repository.

To report a problem, use "Report a vulnerability" under the repository's Security tab, or open an issue if it is not sensitive.
