"""AI news story cards v2 for @aishunos_ - three different layouts per day.
usage: python3 make_v2.py news.json OUTDIR
news.json items: {"title", "body", "source", "icon", optional "hero" (big number, e.g. "$78B"), optional "tag" (e.g. "INVESTITSIYA")}
Layouts rotate per card and the palette set rotates per date, so consecutive days look different.
"""
import json, sys, os, math, random, hashlib
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
W, H = 1080, 1920
HERE = os.path.dirname(os.path.abspath(__file__))
MONT = os.path.join(HERE, 'Montserrat[wght].ttf')
sys.path.insert(0, HERE)
from make import icon as draw_icon  # reuse icon set

def font(size, w=500):
    f = ImageFont.truetype(MONT, size)
    try: f.set_variation_by_axes([w])
    except Exception: pass
    return f

def wrap(d, text, f, maxw):
    lines, cur = [], ''
    for w in text.split():
        t = (cur + ' ' + w).strip()
        if d.textlength(t, font=f) <= maxw: cur = t
        else: lines.append(cur); cur = w
    if cur: lines.append(cur)
    return lines

def fit(d, text, maxw, maxlines, sizes, weight):
    for s in sizes:
        f = font(s, weight); ls = wrap(d, text, f, maxw)
        if len(ls) <= maxlines: return f, ls, s
    return f, ls, s

def mesh(cols, seed, base):
    """soft gradient-mesh background from a few coloured blobs"""
    r = random.Random(seed)
    a = np.zeros((H // 4, W // 4, 3), np.float32); a[:] = base
    yy, xx = np.mgrid[0:H // 4, 0:W // 4].astype(np.float32)
    for c in cols:
        cx, cy, rad = r.uniform(0, W / 4), r.uniform(0, H / 4), r.uniform(120, 260)
        m = np.exp(-(((xx - cx) ** 2 + (yy - cy) ** 2) / (2 * rad ** 2)))[..., None]
        a = a * (1 - m * .85) + np.array(c, np.float32) * m * .85
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).resize((W, H), Image.BICUBIC)
    n = np.random.default_rng(seed).normal(0, 6, (H, W, 1))  # film grain
    return Image.fromarray(np.clip(np.asarray(im, np.float32) + n, 0, 255).astype(np.uint8))

def ghost_icon(im, kind, cx, cy, s, col, alpha):
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    draw_icon(d, kind, cx, cy, s, col + (alpha,))
    im.alpha_composite(lay)

def pill(d, x, y, text, f, bgc, fg, padx=26, pady=14):
    tw = d.textlength(text, font=f); asc, desc = f.getmetrics()
    d.rounded_rectangle((x, y, x + tw + 2 * padx, y + asc + desc + 2 * pady), 999, fill=bgc)
    d.text((x + padx, y + pady), text, font=f, fill=fg)
    return x + tw + 2 * padx

def footer(d, src, fg, dim):
    d.text((80, 1600), 'Manba: ' + src, font=font(32, 500), fill=dim)
    d.text((W - 80, 1600), '@aishunos_', font=font(32, 700), fill=fg, anchor='ra')

def progress(d, i, n, on, off, y=250):
    seg = (W - 160 - (n - 1) * 12) / n
    for k in range(n):
        x = 80 + k * (seg + 12); d.rounded_rectangle((x, y, x + seg, y + 8), 4, fill=on if k <= i else off)

# ---------- layout A: big-number poster ----------
def layout_poster(it, i, n, date, P):
    im = mesh(P['blobs'], P['seed'] + i, P['dark']).convert('RGBA'); d = ImageDraw.Draw(im)
    ghost_icon(im, it.get('icon', 'robot'), W - 170, 560, 2.3, P['acc'], 40)
    progress(d, i, n, P['acc'], (255, 255, 255, 60))
    x = pill(d, 80, 300, it.get('tag', 'AI OLAMI'), font(30, 700), P['acc'], P['dark'])
    d.text((x + 20, 314), date, font=font(30, 500), fill=(230, 230, 240))
    hero = it.get('hero')
    f, ls, s = fit(d, it['title'], W - 160, 4, range(96, 56, -4), 800)
    fb = font(44, 450); bl = wrap(d, it['body'], fb, W - 220)
    hs = fit(d, hero, W - 160, 1, range(330, 120, -10), 800)[2] if hero else 0
    block = int(hs * 1.05) + len(ls) * int(s * 1.12) + 40 + len(bl) * 62
    y = max(440, 420 + (1540 - 420 - block) // 2)
    if hero:
        d.text((72, y), hero, font=font(hs, 800), fill=P['acc']); y += int(hs * 1.05)
    for ln in ls: d.text((80, y), ln, font=f, fill=(255, 255, 255)); y += int(s * 1.12)
    y += 40
    d.rectangle((80, y + 6, 92, y + len(bl) * 62 - 6), fill=P['acc'])
    for ln in bl: d.text((124, y), ln, font=fb, fill=(225, 228, 238)); y += 62
    footer(d, it['source'], (255, 255, 255), (190, 194, 210))
    return im

# ---------- layout B: breaking-news / tabloid on bright colour ----------
def layout_breaking(it, i, n, date, P):
    im = Image.new('RGBA', (W, H), P['bright'] + (255,)); d = ImageDraw.Draw(im)
    # diagonal stripes
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); g = ImageDraw.Draw(lay)
    for k in range(-H, W + H, 90): g.line([(k, 0), (k + H, H)], fill=(0, 0, 0, 14), width=30)
    im.alpha_composite(lay)
    ghost_icon(im, it.get('icon', 'robot'), W / 2 + 260, 1250, 3.0, (0, 0, 0), 18)
    progress(d, i, n, (20, 20, 24), (20, 20, 24, 60))
    # tilted ticker band
    band = Image.new('RGBA', (W + 400, 120), (15, 15, 20, 255)); bd = ImageDraw.Draw(band)
    txt = ('  AI OLAMI  •  ' + date + '  •  YANGILIK  •') * 4
    bd.text((0, 60), txt, font=font(44, 800), fill=P['bright'], anchor='lm')
    band = band.rotate(-4, expand=True, resample=Image.BICUBIC)
    im.alpha_composite(band, (-200, 300))
    y = 560
    hero = it.get('hero')
    if hero:
        f, _, s = fit(d, hero, W - 160, 1, range(220, 100, -10), 800)
        tw = d.textlength(hero, font=f)
        d.rectangle((70, y + 10, 90 + tw, y + int(s * 1.0)), fill=(15, 15, 20))
        d.text((80, y), hero, font=f, fill=P['bright']); y += int(s * 1.15)
    f, ls, s = fit(d, it['title'].upper(), W - 160, 5, range(100, 56, -4), 800)
    for ln in ls: d.text((80, y), ln, font=f, fill=(15, 15, 20)); y += int(s * 1.08)
    y += 36
    fb = font(44, 500)
    bl = wrap(d, it['body'], fb, W - 220)
    d.rounded_rectangle((60, y - 20, W - 60, y + len(bl) * 62 + 24), 28, fill=(255, 255, 255, 235))
    for ln in bl: d.text((100, y), ln, font=fb, fill=(25, 25, 30)); y += 62
    footer(d, it['source'], (15, 15, 20), (40, 40, 48))
    return im

# ---------- layout C: glass card over light mesh ----------
def layout_glass(it, i, n, date, P):
    base = mesh(P['blobs_light'], P['seed'] + 7 * i, (240, 238, 248)).convert('RGBA')
    ghost_icon(base, it.get('icon', 'robot'), W / 2, 620, 1.45, P['acc2'], 255)
    blurred = base.filter(ImageFilter.GaussianBlur(28))
    im = base.copy(); d = ImageDraw.Draw(im)
    progress(d, i, n, (30, 30, 50), (30, 30, 50, 50))
    d.text((80, 300), 'AI OLAMI', font=font(40, 800), fill=(30, 30, 50))
    d.text((W - 80, 300), date, font=font(34, 500), fill=(70, 70, 95), anchor='ra')
    # glass panel
    f, ls, s = fit(d, it['title'], W - 200, 3, range(76, 50, -4), 800)
    fb = font(40, 500); bl = wrap(d, it['body'], fb, W - 200)
    bot = 1550; top = bot - (60 + 100 + len(ls) * int(s * 1.15) + 24 + len(bl) * 56 + 50)
    mask = Image.new('L', (W, H), 0); ImageDraw.Draw(mask).rounded_rectangle((50, top, W - 50, bot), 48, fill=255)
    im.paste(blurred, (0, 0), mask)
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); g = ImageDraw.Draw(lay)
    g.rounded_rectangle((50, top, W - 50, bot), 48, fill=(255, 255, 255, 120), outline=(255, 255, 255, 200), width=3)
    im.alpha_composite(lay); d = ImageDraw.Draw(im)
    y = top + 60
    x = pill(d, 100, y, it.get('tag', 'YANGILIK'), font(28, 700), P['acc2'], (255, 255, 255))
    if it.get('hero'): d.text((W - 100, y - 14), it['hero'], font=font(64, 800), fill=P['acc2'], anchor='ra')
    y += 100
    for ln in ls: d.text((100, y), ln, font=f, fill=(20, 20, 35)); y += int(s * 1.15)
    y += 24
    for ln in bl: d.text((100, y), ln, font=fb, fill=(55, 55, 75)); y += 56
    footer(d, it['source'], (30, 30, 50), (80, 80, 100))
    return im

PALETTES = [
    dict(acc=(255, 120, 60), acc2=(120, 70, 255), bright=(212, 255, 60), dark=(14, 10, 24),
         blobs=[(255, 90, 60), (120, 40, 160), (30, 20, 80)], blobs_light=[(255, 190, 150), (190, 170, 255), (150, 230, 255)]),
    dict(acc=(80, 220, 255), acc2=(255, 60, 120), bright=(255, 214, 0), dark=(6, 14, 28),
         blobs=[(20, 120, 200), (10, 40, 90), (120, 40, 200)], blobs_light=[(255, 180, 210), (170, 230, 255), (255, 235, 160)]),
    dict(acc=(170, 255, 120), acc2=(0, 150, 120), bright=(255, 110, 180), dark=(8, 18, 14),
         blobs=[(20, 140, 90), (10, 50, 60), (60, 160, 40)], blobs_light=[(170, 255, 210), (255, 220, 170), (200, 210, 255)]),
]
LAYOUTS = [layout_poster, layout_breaking, layout_glass]

if __name__ == '__main__':
    data = json.load(open(sys.argv[1])); outdir = sys.argv[2]; os.makedirs(outdir, exist_ok=True)
    h = int(hashlib.md5(data['date'].encode()).hexdigest(), 16)
    P = dict(PALETTES[h % len(PALETTES)]); P['seed'] = h % 10000
    off = (h // 7) % 3
    n = len(data['items'])
    for i, it in enumerate(data['items']):
        im = LAYOUTS[(i + off) % 3](it, i, n, data['date'], P)
        im.convert('RGB').save(os.path.join(outdir, f'news_{i + 1}.jpg'), quality=94)
    print('ok', n)
