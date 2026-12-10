#!/usr/bin/env python3
"""Draw the site's icon: the section sign § from the page's own Libre Caslon Text Bold, in foil gold
on buckram green, traced from the font so it is sharp at any size.

Writes favicon.svg (browsers, search results), favicon.ico (16, 32 and 48 pixels, for browsers that
ask for /favicon.ico) and apple-touch-icon.png (180 pixels, square: phones round the corners
themselves when the link is saved or shared).

Needs: pip install fonttools brotli pillow, and rsvg-convert (librsvg).
Run:   python3 scripts/make_icons.py
"""
import io, os, subprocess, sys
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.boundsPen import BoundsPen
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GREEN, GOLD = "#13241d", "#c49022"   # the palette in CLAUDE.md: buckram green, foil gold

font = TTFont(os.path.join(ROOT, "fonts", "libre-caslon-text-latin-700-normal.woff2"))
glyphs = font.getGlyphSet()
name = font.getBestCmap()[0xA7]
bp = BoundsPen(glyphs); glyphs[name].draw(bp)
x0, y0, x1, y1 = bp.bounds
sp = SVGPathPen(glyphs); glyphs[name].draw(sp)
PATH = sp.getCommands()

def svg(height, radius):
    """A 64-unit square, the glyph `height` units tall and centred, corners rounded by `radius`."""
    s = height / (y1 - y0)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">'
            f'<rect width="64" height="64" rx="{radius}" fill="{GREEN}"/>'
            f'<path fill="{GOLD}" transform="translate(32 32) scale({s:.5f} {-s:.5f}) translate({-(x0 + x1) / 2} {-(y0 + y1) / 2})" d="{PATH}"/>'
            f'</svg>\n')

def png(svg_text, px):
    out = subprocess.run(["rsvg-convert", "-w", str(px), "-h", str(px)], input=svg_text.encode(), capture_output=True, check=True).stdout
    return Image.open(io.BytesIO(out)).convert("RGBA")

tile = svg(52, 13)
open(os.path.join(ROOT, "favicon.svg"), "w").write(tile)
# at 16 pixels the glyph fills more of the tile, so its strokes stay readable
frames = [png(tile, 48), png(tile, 32), png(svg(58, 12), 16)]
frames[0].save(os.path.join(ROOT, "favicon.ico"), sizes=[(48, 48), (32, 32), (16, 16)], append_images=frames[1:])
png(svg(40, 0), 180).convert("RGB").save(os.path.join(ROOT, "apple-touch-icon.png"))

ico = Image.open(os.path.join(ROOT, "favicon.ico"))
print("wrote favicon.svg, favicon.ico", sorted(ico.info.get("sizes", [])), "and apple-touch-icon.png")
