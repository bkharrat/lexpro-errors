# Security

This is a static site: one HTML page, one script, three font files and JSON data. It has no server code, no accounts, no forms, no cookies and no storage, and the only thing it loads from another host is Cloudflare's analytics script (see below).

What protects readers:

- A content security policy in `index.html` allows scripts, fonts and data only from the site itself. Inline scripts and event handlers cannot run.
- Every piece of text from the data is escaped before it reaches the page. Section headings keep their subscripts and superscripts: after escaping, only the four bare tags `<sub>`, `</sub>`, `<sup>`, `</sup>` are turned back into markup, so nothing with an attribute or any other tag can get through.
- Links out go only to `www.ecfr.gov`, `www.govinfo.gov`, `www.federalregister.gov`, `constitution.congress.gov` and GitHub. The page drops any other link, and `scripts/build_data.py` stops the build if the data contains one.
- The data is built from a pinned commit of lean-us-law, and the downloaded Lean files are checked against that commit's hashes.

`python3 scripts/security_check.py` tests this. It fills every data file with script-injection payloads (including ones that try to ride in on `<sub>` and `<sup>`) and bad links, drives the page in a headless browser with the policy turned off, and fails if anything runs or any link escapes. Run it after any change to `index.html` or `js/app.js`.

The site is hosted on Cloudflare Pages, which sends the headers in `_headers`: the same policy plus `frame-ancestors 'none'` (no other site can frame this one), `X-Content-Type-Options`, `Referrer-Policy`, `Permissions-Policy`, cross-origin isolation and HSTS. `scripts/cf-build.sh` copies only the served files into `dist/`, so build scripts and notes are not on the website. The security of the published site otherwise rests on the GitHub and Cloudflare accounts that own it: both should use two-factor sign-in.

To report a problem, use "Report a vulnerability" under the repository's Security tab, or open an issue if it is not sensitive.

Visitor counts come from Cloudflare Web Analytics, which Cloudflare adds to pages on faultsinthelaw.org. It sets no cookies and does not track individual visitors. The content security policy allows that one script, and only from `https://static.cloudflareinsights.com/beacon.min.js/`; it reports back to the site's own address, which `connect-src 'self'` already allows. No other outside script can run.
