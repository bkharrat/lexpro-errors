#!/usr/bin/env python3
"""Draw og.jpg, the picture link previews show (1200 by 630): the citation map as the site draws it
from the data, with its heading and without the search box, key or controls.

Serves this folder, opens the map in a headless browser at 800 by 470 CSS pixels and 1.5 device
pixels each (so lines and labels come out half again as thick as on screen), hides the controls,
then keeps the top 630 rows of the map below its border.

Needs: pip install playwright pillow && playwright install chromium
Run:   python3 scripts/make_og.py
"""
import asyncio, functools, http.server, io, os, threading
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HIDE = """.stage{height:470px!important;min-height:0!important}
.find,.key,.where small,.dock,.help,.busy,.insp,.tip{display:none!important}
.shead{grid-template-columns:1fr!important}.where{grid-column:1!important;text-align:center!important}"""

def serve():
    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    s = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=ROOT))
    threading.Thread(target=s.serve_forever, daemon=True).start()
    return s

async def main():
    from playwright.async_api import async_playwright
    s = serve()
    async with async_playwright() as p:
        br = await p.chromium.launch()
        pg = await br.new_page(viewport={"width": 800, "height": 470}, device_scale_factor=1.5)
        errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
        await pg.goto(f"http://127.0.0.1:{s.server_address[1]}/index.html#web")
        await pg.wait_for_function("document.fonts.status==='loaded'")
        await pg.add_style_tag(content=HIDE)
        await pg.wait_for_timeout(2500)
        shot = await pg.locator("#stage").screenshot(type="png")
        await br.close()
    s.shutdown()
    if errs:
        raise SystemExit("page error: " + errs[0])
    im = Image.open(io.BytesIO(shot)).convert("RGB")
    # the map's 1-pixel top border is 2 device pixels here: start below it
    assert im.size[0] == 1200 and im.size[1] >= 632, im.size
    im.crop((0, 2, 1200, 632)).save(os.path.join(ROOT, "og.jpg"), quality=86, progressive=True, optimize=True)
    print("wrote og.jpg", os.path.getsize(os.path.join(ROOT, "og.jpg")) // 1024, "KB")

asyncio.run(main())
