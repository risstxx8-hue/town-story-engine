# Build a 1080x1920 Shorts thumbnail from a high-res still: punch-in crop, colour grade, vignette, big CAPS title.
#   1) render one frame big:  SEG=<i> python bounce/run.py bounce/clips/<clip>/story.py --res 1620x2880 --samples 32 --quality final --sheet-only --out <dir> --frames <f>-<f>
#   2) python bounce/tools/thumb_title.py <dir>/frames/<f>.png bounce/clips/<clip>/miniatura.jpg --cx 0.5 --cy 0.6 --zoom 1.3 --l1 "IF YOU LIE" --l2 "YOU SINK!" [--pos top|bottom]
import argparse
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont, ImageChops

import os
FONT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "assets", "fonts", "Montserrat-900.ttf")
W, H = 1080, 1920

ap = argparse.ArgumentParser()
ap.add_argument("src"); ap.add_argument("out")
ap.add_argument("--cx", type=float, default=0.5); ap.add_argument("--cy", type=float, default=0.5)
ap.add_argument("--zoom", type=float, default=1.0)
ap.add_argument("--l1", default=""); ap.add_argument("--l2", default="")
ap.add_argument("--pos", default="top")
ap.add_argument("--tilt", type=float, default=-3.0)
a = ap.parse_args()

im = Image.open(a.src).convert("RGB")
sw, sh = im.size
cw, ch = sw / a.zoom, sh / a.zoom
x0 = min(max(a.cx * sw - cw / 2, 0), sw - cw)
y0 = min(max(a.cy * sh - ch / 2, 0), sh - ch)
im = im.crop((round(x0), round(y0), round(x0 + cw), round(y0 + ch))).resize((W, H), Image.LANCZOS)

# grade: a bit more contrast and colour, crisp edges, soft vignette
im = ImageEnhance.Contrast(im).enhance(1.10)
im = ImageEnhance.Color(im).enhance(1.18)
im = im.filter(ImageFilter.UnsharpMask(radius=2.2, percent=70, threshold=2))
vg = Image.new("L", (W, H), 0)
d = ImageDraw.Draw(vg)
d.ellipse((-W * 0.35, -H * 0.22, W * 1.35, H * 1.22), fill=255)
vg = vg.filter(ImageFilter.GaussianBlur(160))
dark = ImageEnhance.Brightness(im).enhance(0.55)
im = Image.composite(im, dark, vg)


def fit(text, maxw, size):
    while size > 40:
        f = ImageFont.truetype(FONT, size)
        if f.getbbox(text, stroke_width=size // 9)[2] <= maxw:
            return f
        size -= 4
    return ImageFont.truetype(FONT, size)


def line(text, size, fill):
    f = fit(text, W - 90, size)
    sw_ = max(8, f.size // 9)
    l, t, r, b = f.getbbox(text, stroke_width=sw_)
    lay = Image.new("RGBA", (r - l + 40, b - t + 40), (0, 0, 0, 0))
    dd = ImageDraw.Draw(lay)
    dd.text((20 - l, 20 - t), text, font=f, fill=fill, stroke_width=sw_, stroke_fill=(0, 0, 0))
    return lay


parts = []
if a.l1:
    parts.append(line(a.l1, 130, (255, 255, 255)))
if a.l2:
    parts.append(line(a.l2, 200, (255, 214, 0)))
if parts:
    bw = max(p.width for p in parts); bh = sum(p.height for p in parts) - 30 * (len(parts) - 1)
    block = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
    y = 0
    for p in parts:
        block.alpha_composite(p, ((bw - p.width) // 2, y)); y += p.height - 30
    block = block.rotate(a.tilt, resample=Image.BICUBIC, expand=True)
    shadow = Image.new("RGBA", block.size, (0, 0, 0, 0))
    shadow.putalpha(block.getchannel("A").point(lambda v: v * 0.55))
    shadow = shadow.filter(ImageFilter.GaussianBlur(10))
    bx = (W - block.width) // 2
    by = 150 if a.pos == "top" else H - block.height - 230
    base = im.convert("RGBA")
    base.alpha_composite(shadow, (bx + 10, by + 14))
    base.alpha_composite(block, (bx, by))
    im = base.convert("RGB")

im.save(a.out, quality=93)
print("saved", a.out, im.size)
