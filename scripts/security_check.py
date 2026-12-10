#!/usr/bin/env python3
"""Checks that hostile text in the data cannot run code or plant links in the page.

Copies the site to a temp folder, appends script-injection payloads to every string in
every JSON file (ids used as file names and lookups are left alone, section ids are
poisoned consistently), swaps each official link for a javascript: or foreign one, then
drives the page in a headless browser with its content security policy removed, so the
page's own escaping is what is being tested. Fails if any payload runs, if any element
gains an event-handler attribute, or if any link leaves the allowed hosts.
Then loads the untouched site with the policy on and fails on any policy violation.

Needs: pip install playwright && playwright install chromium
Run:   python3 scripts/security_check.py
"""
import asyncio, functools, http.server, json, os, shutil, sys, tempfile, threading

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAY = '''"'><img src=x onerror="window.__pwned=1"><svg onload="window.__pwned=1"></script><script>window.__pwned=1</script>'''
# headings keep <sub> and <sup>: these try to ride in on them
PAY += '''<sub><img src=x onerror="window.__pwned=1"></sub><sup onmouseover="window.__pwned=1">x</sup></sub></sup>'''
KEEP = {"id", "corpus", "family", "kind", "basis", "target_group", "commit", "g"}   # lookups and file names
ALLOWED = {"www.ecfr.gov", "www.govinfo.gov", "www.federalregister.gov", "constitution.congress.gov", "github.com", "x.com", "www.linkedin.com"}
state = {"n": 0}

def poison(v, key=None, fields=None):
    if isinstance(v, dict):
        return {(k + PAY if k.startswith("/us/") else k): poison(x, k) for k, x in v.items()}
    if isinstance(v, list):
        if fields and len(v) == len(fields):
            return [poison(x, f) for x, f in zip(v, fields)]
        return [poison(x, key) for x in v]
    if isinstance(v, str):
        if key == "official_url":
            state["n"] += 1
            return ["javascript:window.__pwned=1", "https://evil.example/x", "data:text/html,<script>parent.__pwned=1</script>"][state["n"] % 3]
        if key in KEEP and not v.startswith("/us/"):
            return v
        return v + PAY
    return v

def poison_file(path):
    d = json.load(open(path, encoding="utf-8"))
    if isinstance(d, dict) and "fields" in d and "rows" in d:
        f = d["fields"]
        d = {**{k: poison(x, k) for k, x in d.items() if k not in ("fields", "rows", "edges")},
             "fields": f, "rows": [poison(r, None, f) for r in d["rows"]], **({"edges": d["edges"]} if "edges" in d else {})}
    elif path.endswith(os.path.join("web", "glinks.json")) or path.endswith("links.json"):
        return
    else:
        d = poison(d)
    json.dump(d, open(path, "w", encoding="utf-8"), ensure_ascii=False)

def serve(folder):
    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    s = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=folder))
    threading.Thread(target=s.serve_forever, daemon=True).start()
    return s

# The page keeps its state out of the global scope, so the poisoned copy gets a test hook.
HOOK = "window.__t={get V(){return V},selectNode,selectArc,selectFArc,openTitle,search};"
DRIVE = """async()=>{
 const wait=ms=>new Promise(r=>setTimeout(r,ms));const {selectNode,selectArc,selectFArc,openTitle,search}=window.__t;const V=new Proxy({},{get:(_,k)=>window.__t.V[k]});
 document.querySelectorAll('.chip,[data-fam]').forEach(b=>b.click());await wait(200);
 location.hash='index';await wait(400);
 for(const r of [...document.querySelectorAll('.cell:not(.z)')].slice(0,12)){r.click();await wait(250)}
 const lq=document.getElementById('lq');for(const t of ['tax','<img src=x onerror=window.__pwned=1>','42']){lq.value=t;lq.dispatchEvent(new Event('input'));await wait(150)}
 location.hash='web';await wait(1500);
 for(const b of [...document.querySelectorAll('#shelf .book')].slice(0,4)){b.click();await wait(500)}
 document.querySelector('#insp-body [data-faults]')?.click();await wait(500);location.hash='web';await wait(800);
 for(let i=0;i<V.nodes.length;i+=9){selectNode(i);await wait(40)}
 for(let k=V.arcs.length-1;k>V.arcs.length-25&&k>=0;k--){selectArc(k);await wait(250)}
 for(let k=V.fa.length-1;k>V.fa.length-25&&k>=0;k--){selectFArc(k);await wait(250);document.querySelector('#insp-body [data-pick]')?.click();await wait(200)}
 for(let i=0;i<V.nodes.length;i+=13){selectNode(i);await wait(60);document.querySelector('#insp-body [data-pickf]')?.click();await wait(200)}
 const q=document.getElementById('wq');for(const t of ['26 usc 61','tax','<img src=x onerror=window.__pwned=1>','"><script>window.__pwned=1</script>']){q.value=t;await search();await wait(150)}
 for(const g of ['usc-26','cfr-37','pl','const','scotus']){await openTitle(g);await wait(300);
  for(let i=0;i<V.nodes.length;i+=Math.ceil(V.nodes.length/25)){selectNode(i);await wait(120)}
  for(let k=V.arcs.length-1;k>V.arcs.length-8&&k>=0;k--){selectArc(k);await wait(150)}
  document.querySelectorAll('[data-more]').forEach(b=>b.click())}
 location.hash='about';await wait(400);
 const hosts=[...document.querySelectorAll('a[href]')].map(a=>a.getAttribute('href')).filter(h=>!h.startsWith('#')).map(h=>{try{const u=new URL(h);return u.protocol==='https:'?u.hostname:'BAD '+h}catch(e){return 'BAD '+h}});
 const on=[...document.querySelectorAll('*')].filter(e=>[...e.attributes].some(a=>/^on/i.test(a.name))).length;
 return {pwned:window.__pwned||0,hosts:[...new Set(hosts)],on,planted:document.querySelectorAll('img[src="x"],svg[onload],iframe,object,embed,script:not([src="js/app.js"])').length};
}"""

async def main():
    from playwright.async_api import async_playwright
    tmp = tempfile.mkdtemp(prefix="lexpro-sec-")
    for d in ("site-data", "js", "fonts"):
        shutil.copytree(os.path.join(ROOT, d), os.path.join(tmp, d))
    html = open(os.path.join(ROOT, "index.html"), encoding="utf-8").read()
    a = html.index('<meta http-equiv="Content-Security-Policy"'); b = html.index(">", a) + 1
    open(os.path.join(tmp, "index.html"), "w", encoding="utf-8").write(html[:a] + html[b:])
    js = open(os.path.join(tmp, "js", "app.js"), encoding="utf-8").read().rstrip()
    assert js.endswith("}"), "js/app.js no longer ends with its closing brace"
    open(os.path.join(tmp, "js", "app.js"), "w", encoding="utf-8").write(js[:-1] + HOOK + "}")
    n = 0
    for base, _, files in os.walk(os.path.join(tmp, "site-data")):
        for f in files:
            if f.endswith(".json"):
                poison_file(os.path.join(base, f)); n += 1
    bad = []
    async with async_playwright() as p:
        br = await p.chromium.launch()
        s = serve(tmp); pg = await br.new_page(viewport={"width": 1300, "height": 850})
        errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.on("dialog", lambda d: (bad.append("a dialog opened"), asyncio.ensure_future(d.dismiss())))
        await pg.goto(f"http://127.0.0.1:{s.server_address[1]}/index.html#<img src=x onerror=window.__pwned=1>"); await pg.wait_for_timeout(1500)
        r = await pg.evaluate(DRIVE)
        print(f"poisoned {n} data files; result: {r}; page errors: {len(errs)}")
        if errs: print("  first page error:", errs[0][:200])
        if r["pwned"]: bad.append("a payload ran")
        if r["on"] or r["planted"]: bad.append("a payload reached the page as markup")
        if any(h.startswith("BAD") or h not in ALLOWED for h in r["hosts"]): bad.append(f"a link leaves the allowed hosts: {r['hosts']}")
        if errs: bad.append("the page threw while being driven, so the run is incomplete")
        s.shutdown()
        # the real site with the policy on
        s = serve(ROOT); pg = await br.new_page(viewport={"width": 1300, "height": 850})
        viol = []; pg.on("console", lambda m: viol.append(m.text) if "Content Security Policy" in m.text or "Content-Security-Policy" in m.text else None)
        errs2 = []; pg.on("pageerror", lambda e: errs2.append(str(e)))
        ext = []; pg.on("request", lambda q: ext.append(q.url) if not q.url.startswith("http://127.0.0.1") else None)
        await pg.goto(f"http://127.0.0.1:{s.server_address[1]}/index.html"); await pg.wait_for_timeout(1200)
        await pg.evaluate("async()=>{const w=ms=>new Promise(r=>setTimeout(r,ms));document.querySelector('.cell.h4').click();await w(600);document.querySelector('#detail .go').click();await w(1800);document.querySelector('#insp-body [data-pick]').click();await w(700);document.querySelector('#insp-body [data-open]').click();await w(1500);const q=document.getElementById('wq');q.value='17 U.S.C. 115';q.dispatchEvent(new Event('input'));await w(600);document.querySelector('#wres button').click();await w(1500);location.hash='about';await w(300)}")
        fonts = await pg.evaluate("document.fonts.check('16px \"Libre Caslon Text\"')&&document.fonts.check('16px \"Public Sans\"')")
        print(f"policy on: violations {len(viol)}, page errors {len(errs2)}, requests to other hosts {len(ext)}, fonts loaded {fonts}")
        if viol: bad.append("policy violation: " + viol[0][:200])
        if errs2: bad.append("page error with policy on: " + errs2[0][:200])
        if ext: bad.append("the page contacted another host: " + ext[0])
        if not fonts: bad.append("fonts did not load")
        s.shutdown(); await br.close()
    shutil.rmtree(tmp, ignore_errors=True)
    if bad:
        sys.exit("security_check FAILED: " + "; ".join(bad))
    print("security_check passed")

asyncio.run(main())
