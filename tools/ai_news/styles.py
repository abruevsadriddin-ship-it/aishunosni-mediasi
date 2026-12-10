"""Daily-rotating story designs for @aishunos_ AI news cards.

Seven distinct designs; the one used is picked from the card date (day number % 7),
so two consecutive days never share a design and the whole set cycles once a week.
The colour palette is also picked from the date, so even the same design looks
different the next time it comes round.
Text is never bold (max weight ~500), per the account owner's preference.
"""
import os, random, hashlib, datetime
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H = 1080, 1920
HERE = os.path.dirname(os.path.abspath(__file__))
FD = os.path.join(HERE, 'fonts')
FILES = {
    'dm': 'DMSans[opsz,wght].ttf', 'bitter': 'Bitter[wght].ttf', 'lora': 'Lora-Variable.ttf',
    'mono': 'AnonymousPro-Regular.ttf',
    'fira-l': 'FiraSans-Light.ttf', 'fira': 'FiraSans-Regular.ttf', 'fira-m': 'FiraSans-Medium.ttf',
    'pop-l': 'Poppins-Light.ttf', 'pop': 'Poppins-Regular.ttf', 'pop-m': 'Poppins-Medium.ttf',
}
_cache = {}

def F(name, size, wght=None):
    k = (name, size, wght)
    if k in _cache: return _cache[k]
    f = ImageFont.truetype(os.path.join(FD, FILES[name]), size)
    if wght is not None:
        try:
            axes = f.get_variation_axes()
            f.set_variation_by_axes([min(max(size * .4, a['minimum']), a['maximum']) if a['name'] == b'Optical size' else wght for a in axes])
        except Exception: pass
    _cache[k] = f
    return f

def wrap(d, text, f, maxw):
    lines, cur = [], ''
    for w in text.split():
        t = (cur + ' ' + w).strip()
        if d.textlength(t, font=f) <= maxw: cur = t
        else:
            if cur: lines.append(cur)
            cur = w
    if cur: lines.append(cur)
    return lines

def fit(d, text, name, maxw, maxlines, sizes, wght=None):
    for s in sizes:
        f = F(name, s, wght); ls = wrap(d, text, f, maxw)
        if len(ls) <= maxlines and all(d.textlength(l, font=f) <= maxw for l in ls): return f, ls, s
    return f, ls, s

def para(d, x, y, lines, f, fill, lh, anchor='la'):
    for ln in lines: d.text((x, y), ln, font=f, fill=fill, anchor=anchor); y += lh
    return y

def rgba(c, a=255): return tuple(c[:3]) + (a,)
def mix(a, b, t): return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))

def lin_grad(c1, c2, angle_deg=35):
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    a = np.deg2rad(angle_deg); t = (xx * np.cos(a) + yy * np.sin(a)); t = (t - t.min()) / (t.max() - t.min())
    arr = np.array(c1, np.float32) * (1 - t[..., None]) + np.array(c2, np.float32) * t[..., None]
    return Image.fromarray(arr.astype(np.uint8)).convert('RGBA')

def grain(im, amt=5, seed=0):
    n = np.random.default_rng(seed).normal(0, amt, (H, W, 1))
    a = np.asarray(im.convert('RGB'), np.float32) + n
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).convert('RGBA')

def blobs(base, cols, seed, strength=.8):
    r = random.Random(seed)
    a = np.zeros((H // 4, W // 4, 3), np.float32); a[:] = base
    yy, xx = np.mgrid[0:H // 4, 0:W // 4].astype(np.float32)
    for c in cols:
        cx, cy, rad = r.uniform(0, W / 4), r.uniform(0, H / 4), r.uniform(110, 240)
        m = np.exp(-(((xx - cx) ** 2 + (yy - cy) ** 2) / (2 * rad ** 2)))[..., None] * strength
        a = a * (1 - m) + np.array(c, np.float32) * m
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).resize((W, H), Image.BICUBIC).convert('RGBA')

def layer_icon(im, icon_fn, kind, cx, cy, s, col, alpha=255, blur=0):
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); icon_fn(ImageDraw.Draw(lay), kind, cx, cy, s, rgba(col, alpha))
    if blur: lay = lay.filter(ImageFilter.GaussianBlur(blur))
    im.alpha_composite(lay)

def shadow_box(im, box, radius, blur=40, alpha=70, off=(0, 24)):
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); g = ImageDraw.Draw(lay)
    x0, y0, x1, y1 = box; g.rounded_rectangle((x0 + off[0], y0 + off[1], x1 + off[0], y1 + off[1]), radius, fill=(0, 0, 0, alpha))
    im.alpha_composite(lay.filter(ImageFilter.GaussianBlur(blur)))

# ----------------------------------------------------------------- palettes
PALETTES = [  # (accent, second, dark, light)
    ((255, 92, 57), (255, 196, 61), (22, 18, 30), (250, 244, 234)),
    ((46, 125, 255), (0, 214, 201), (10, 16, 34), (240, 245, 252)),
    ((139, 92, 246), (236, 72, 153), (18, 12, 32), (247, 243, 255)),
    ((16, 185, 129), (190, 242, 100), (8, 22, 20), (240, 250, 244)),
    ((245, 158, 11), (239, 68, 68), (26, 16, 10), (253, 247, 237)),
    ((14, 165, 233), (99, 102, 241), (8, 18, 30), (238, 247, 253)),
    ((225, 29, 72), (251, 146, 60), (28, 10, 16), (253, 242, 244)),
]

# ----------------------------------------------------------------- styles
# every style: fn(item, i, n, date, P, icon_fn) -> RGBA image.  Safe zones: keep text in y 230..1680.

def s_paper(it, i, n, date, P, icon):
    """newspaper: cream paper, serif headline, column rules"""
    acc, _, dark, light = P
    im = grain(Image.new('RGBA', (W, H), rgba(light)), 4, i); d = ImageDraw.Draw(im)
    ink = (28, 26, 24)
    d.line((70, 250, W - 70, 250), fill=ink, width=2)
    d.text((W / 2, 300), 'AI OLAMI', font=F('lora', 92, 500), fill=ink, anchor='mt')
    d.line((70, 420, W - 70, 420), fill=ink, width=2); d.line((70, 428, W - 70, 428), fill=ink, width=1)
    d.text((70, 446), date, font=F('lora', 32, 400), fill=(90, 86, 80))
    d.text((W - 70, 446), f'{i + 1}-son / {n}', font=F('lora', 32, 400), fill=(90, 86, 80), anchor='ra')
    d.line((70, 500, W - 70, 500), fill=ink, width=1)
    # icon box
    d.rectangle((70, 560, W - 70, 980), fill=rgba(mix(light, acc, .14)))
    layer_icon(im, icon, it['icon'], W / 2, 770, 1.0, acc)
    d.text((86, 950), 'RASM: AI OLAMI', font=F('mono', 22), fill=(120, 110, 100), anchor='ls')
    f, ls, s = fit(d, it['title'], 'lora', W - 140, 3, range(92, 54, -4), 500)
    y = para(d, 70, 1030, ls, f, ink, int(s * 1.14))
    y += 24; d.line((70, y, 250, y), fill=acc, width=5); y += 36
    fb = F('lora', 46, 400); bl = wrap(d, it['body'], fb, W - 140)
    para(d, 70, y, bl, fb, (60, 56, 52), 64)
    d.line((70, 1600, W - 70, 1600), fill=ink, width=1)
    d.text((70, 1620), 'Manba: ' + it['source'], font=F('lora', 32, 400), fill=(90, 86, 80))
    d.text((W - 70, 1620), '@aishunos_', font=F('lora', 32, 500), fill=acc, anchor='ra')
    return im

def s_split(it, i, n, date, P, icon):
    """top half solid colour with big white icon, bottom clean white"""
    acc, sec, dark, light = P
    im = Image.new('RGBA', (W, H), (255, 255, 255, 255)); d = ImageDraw.Draw(im)
    top = 860
    im.alpha_composite(lin_grad(acc, sec, 60).crop((0, 0, W, top)), (0, 0))
    # soft circles
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); g = ImageDraw.Draw(lay)
    g.ellipse((W - 420, -160, W + 200, 460), fill=(255, 255, 255, 34)); g.ellipse((-200, 520, 260, 980), fill=(255, 255, 255, 26))
    im.alpha_composite(lay); d = ImageDraw.Draw(im)
    d.text((80, 260), 'AI OLAMI', font=F('dm', 40, 500), fill=(255, 255, 255))
    d.text((W - 80, 260), f'0{i + 1}', font=F('dm', 40, 400), fill=(255, 255, 255), anchor='ra')
    layer_icon(im, icon, it['icon'], W / 2, 560, 1.25, (255, 255, 255))
    # wave edge
    pts = [(x, top + 30 * np.sin(x / 140 + i)) for x in range(0, W + 20, 20)] + [(W, H), (0, H)]
    d.polygon(pts, fill=(255, 255, 255))
    d.text((80, top + 90), date, font=F('dm', 32, 400), fill=acc)
    f, ls, s = fit(d, it['title'], 'dm', W - 160, 3, range(84, 52, -4), 500)
    y = para(d, 80, top + 150, ls, f, (20, 22, 30), int(s * 1.15))
    fb = F('dm', 46, 400); bl = wrap(d, it['body'], fb, W - 160)
    para(d, 80, y + 34, bl, fb, (80, 84, 100), 64)
    d.rounded_rectangle((80, 1590, 80 + d.textlength(it['source'], font=F('dm', 30, 500)) + 56, 1650), 30, fill=rgba(mix((255, 255, 255), acc, .12)))
    d.text((108, 1620), it['source'], font=F('dm', 30, 500), fill=acc, anchor='lm')
    d.text((W - 80, 1620), '@aishunos_', font=F('dm', 30, 400), fill=(120, 124, 140), anchor='rm')
    return im

def s_terminal(it, i, n, date, P, icon):
    """dark terminal window, monospace"""
    acc, sec, dark, light = P
    green = mix(sec, (255, 255, 255), .15)
    im = Image.new('RGBA', (W, H), (6, 8, 10, 255)); d = ImageDraw.Draw(im)
    for y in range(0, H, 4): d.line((0, y, W, y), fill=(255, 255, 255, 6) if y % 8 else (0, 0, 0, 0))
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); g = ImageDraw.Draw(lay); g.ellipse((100, 400, 980, 1400), fill=rgba(green, 26))
    im.alpha_composite(lay.filter(ImageFilter.GaussianBlur(160))); d = ImageDraw.Draw(im)
    box = (60, 240, W - 60, 1690)
    d.rounded_rectangle(box, 26, fill=(14, 17, 20), outline=(48, 54, 60), width=2)
    d.rounded_rectangle((60, 240, W - 60, 320), 26, fill=(28, 32, 36)); d.rectangle((60, 296, W - 60, 320), fill=(28, 32, 36))
    for k, c in enumerate([(255, 95, 86), (255, 189, 46), (39, 201, 63)]): d.ellipse((100 + k * 44, 266, 126 + k * 44, 292), fill=c)
    d.text((W / 2, 280), f'ai_olami — {i + 1}/{n}', font=F('mono', 28), fill=(150, 156, 164), anchor='mm')
    m = F('mono', 34); y = 380
    d.text((110, y), f'$ ai_olami --sana {date}', font=m, fill=(150, 156, 164)); y += 60
    d.text((110, y), '> yangilik yuklanmoqda... [OK]', font=m, fill=green); y += 90
    layer_icon(im, icon, it['icon'], W / 2, y + 190, .9, green); d = ImageDraw.Draw(im); y += 430
    f, ls, s = fit(d, it['title'], 'mono', W - 240, 4, range(66, 40, -2))
    d.text((110, y), '#', font=f, fill=acc)
    y = para(d, 110 + d.textlength('# ', font=f), y, ls, f, (240, 242, 245), int(s * 1.2))
    y += 30
    fb = F('mono', 36); bl = wrap(d, it['body'], fb, W - 240)
    y = para(d, 110, y, ['// ' + bl[0]] + ['   ' + l for l in bl[1:]] if bl else [], fb, (170, 176, 184), 52)
    y += 30
    d.text((110, y), '> manba: ' + it['source'], font=F('mono', 32), fill=green)
    cy = 1610
    d.text((110, cy), '$ @aishunos_', font=F('mono', 32), fill=(150, 156, 164))
    cx = 110 + d.textlength('$ @aishunos_ ', font=F('mono', 32)); d.rectangle((cx, cy + 2, cx + 18, cy + 36), fill=green)
    return im

def s_poster(it, i, n, date, P, icon):
    """vivid gradient poster, huge ghost icon, big index number"""
    acc, sec, dark, light = P
    im = grain(lin_grad(acc, sec, 115), 7, i); d = ImageDraw.Draw(im)
    layer_icon(im, icon, it['icon'], W - 60, 1380, 3.0, (255, 255, 255), 30)
    d = ImageDraw.Draw(im)
    d.text((70, 230), f'{i + 1:02d}', font=F('pop-l', 300), fill=(255, 255, 255, 230))
    d.text((80, 600), 'AI OLAMI  ·  ' + date, font=F('pop', 34), fill=(255, 255, 255))
    d.line((80, 660, 340, 660), fill=(255, 255, 255), width=3)
    f, ls, s = fit(d, it['title'].upper(), 'pop-m', W - 160, 4, range(88, 52, -4))
    y = para(d, 80, 740, ls, f, (255, 255, 255), int(s * 1.12))
    fb = F('pop-l', 46); bl = wrap(d, it['body'], fb, W - 160)
    para(d, 80, y + 40, bl, fb, (255, 255, 255, 235), 66)
    d.rounded_rectangle((80, 1590, W - 80, 1660), 35, outline=(255, 255, 255), width=2)
    d.text((112, 1625), 'Manba: ' + it['source'], font=F('pop', 30), fill=(255, 255, 255), anchor='lm')
    d.text((W - 112, 1625), '@aishunos_', font=F('pop-m', 30), fill=(255, 255, 255), anchor='rm')
    return im

def s_glass(it, i, n, date, P, icon):
    """pastel mesh background with a floating white card"""
    acc, sec, dark, light = P
    im = blobs(mix(light, (255, 255, 255), .3), [mix(acc, (255, 255, 255), .45), mix(sec, (255, 255, 255), .4), mix(acc, sec, .5)], 11 + i, .75)
    im = grain(im, 3, i); d = ImageDraw.Draw(im)
    # story progress bars
    seg = (W - 160 - (n - 1) * 14) / n
    for k in range(n): d.rounded_rectangle((80 + k * (seg + 14), 240, 80 + k * (seg + 14) + seg, 248), 4, fill=(30, 30, 40, 200) if k <= i else (30, 30, 40, 50))
    f, ls, s = fit(d, it['title'], 'fira-m', W - 260, 4, range(84, 54, -4))
    fb = F('fira-l', 48); bl = wrap(d, it['body'], fb, W - 260)
    ch = 370 + len(ls) * int(s * 1.16) + 40 + len(bl) * 66 + 120
    top = max(320, (330 + 1560 - ch) // 2); off = top - 330
    box = (70, top, W - 70, top + ch)
    shadow_box(im, box, 56, 50, 60); d = ImageDraw.Draw(im)
    d.rounded_rectangle(box, 56, fill=(255, 255, 255, 240))
    d.ellipse((130, 400 + off, 310, 580 + off), fill=rgba(mix(acc, (255, 255, 255), .82)))
    layer_icon(im, icon, it['icon'], 220, 490 + off, .36, acc); d = ImageDraw.Draw(im)
    d.text((350, 440 + off), 'AI OLAMI', font=F('fira-m', 38), fill=(30, 32, 44))
    d.text((350, 494 + off), date, font=F('fira', 32), fill=(130, 134, 150))
    d.line((130, 640 + off, W - 130, 640 + off), fill=(232, 234, 240), width=2)
    y = para(d, 130, 690 + off, ls, f, (22, 24, 34), int(s * 1.16))
    y = para(d, 130, y + 40, bl, fb, (80, 84, 100), 66)
    d.text((130, y + 40), 'Manba: ' + it['source'], font=F('fira', 34), fill=acc)
    d.text((W / 2, 1640), '@aishunos_', font=F('fira-m', 34), fill=(30, 32, 44), anchor='mm')
    return im

def s_swiss(it, i, n, date, P, icon):
    """Swiss/grid: white, huge number, black rules, colour block"""
    acc, sec, dark, light = P
    im = Image.new('RGBA', (W, H), (246, 246, 244, 255)); d = ImageDraw.Draw(im)
    for x in range(80, W, 230): d.line((x, 230, x, 1690), fill=(226, 226, 222), width=1)
    d.rectangle((W - 380, 230, W - 80, 700), fill=acc)
    layer_icon(im, icon, it['icon'], W - 230, 465, .62, (255, 255, 255)); d = ImageDraw.Draw(im)
    d.text((70, 190), str(i + 1), font=F('dm', 420, 300), fill=(18, 18, 18))
    d.text((80, 640), 'AI OLAMI', font=F('dm', 34, 500), fill=(18, 18, 18))
    d.text((80, 684), date, font=F('dm', 30, 400), fill=(110, 110, 110))
    d.line((80, 760, W - 80, 760), fill=(18, 18, 18), width=4)
    f, ls, s = fit(d, it['title'], 'dm', W - 160, 4, range(104, 60, -4), 500)
    y = para(d, 80, 810, ls, f, (18, 18, 18), int(s * 1.1))
    y += 40; d.line((80, y, W - 80, y), fill=(18, 18, 18), width=1); y += 44
    fb = F('dm', 48, 400)
    d.text((80, y + 2), '→', font=fb, fill=acc)
    para(d, 160, y, wrap(d, it['body'], fb, W - 240), fb, (55, 55, 55), 66)
    d.line((80, 1590, W - 80, 1590), fill=(18, 18, 18), width=4)
    d.text((80, 1612), it['source'].upper(), font=F('dm', 28, 500), fill=(18, 18, 18))
    d.text((W - 80, 1612), '@AISHUNOS_', font=F('dm', 28, 500), fill=acc, anchor='ra')
    return im

def s_night(it, i, n, date, P, icon):
    """deep night magazine: slab serif, glowing ring icon, star dust"""
    acc, sec, dark, light = P
    im = lin_grad(mix(dark, (0, 0, 0), .2), mix(dark, acc, .25), 100); d = ImageDraw.Draw(im)
    r = random.Random(i + 7)
    for _ in range(140):
        x, y, s = r.uniform(0, W), r.uniform(0, H), r.choice([1, 1, 2, 3])
        d.ellipse((x, y, x + s, y + s), fill=(255, 255, 255, r.randint(40, 160)))
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); g = ImageDraw.Draw(lay)
    g.ellipse((W / 2 - 300, 340, W / 2 + 300, 940), fill=rgba(acc, 120))
    im.alpha_composite(lay.filter(ImageFilter.GaussianBlur(120))); d = ImageDraw.Draw(im)
    d.ellipse((W / 2 - 230, 410, W / 2 + 230, 870), outline=rgba(sec), width=3)
    d.ellipse((W / 2 - 200, 440, W / 2 + 200, 840), fill=rgba(mix(dark, (0, 0, 0), .3), 230))
    layer_icon(im, icon, it['icon'], W / 2, 640, .85, sec); d = ImageDraw.Draw(im)
    d.text((W / 2, 260), f'AI OLAMI  ·  {i + 1}/{n}', font=F('bitter', 34, 400), fill=rgba(sec), anchor='mt')
    d.text((W / 2, 312), date, font=F('bitter', 28, 300), fill=(190, 192, 210), anchor='mt')
    f, ls, s = fit(d, it['title'], 'bitter', W - 160, 3, range(84, 50, -4), 500)
    y = 960
    for ln in ls: d.text((W / 2, y), ln, font=f, fill=(250, 248, 255), anchor='mt'); y += int(s * 1.18)
    y += 20; d.line((W / 2 - 60, y, W / 2 + 60, y), fill=rgba(sec), width=3); y += 40
    fb = F('bitter', 44, 300); bl = wrap(d, it['body'], fb, W - 200)
    for ln in bl: d.text((W / 2, y), ln, font=fb, fill=(215, 218, 232), anchor='mt'); y += 62
    d.text((W / 2, 1590), 'Manba: ' + it['source'], font=F('bitter', 30, 300), fill=(170, 174, 195), anchor='mt')
    d.text((W / 2, 1640), '@aishunos_', font=F('bitter', 32, 500), fill=rgba(sec), anchor='mt')
    return im

STYLES = [('paper', s_paper), ('split', s_split), ('terminal', s_terminal), ('poster', s_poster),
          ('glass', s_glass), ('swiss', s_swiss), ('night', s_night)]

def pick(date_str):
    """date 'DD.MM.YYYY' -> (style_name, fn, palette). Consecutive days always differ."""
    dd, mm, yy = map(int, date_str.split('.'))
    day = datetime.date(yy, mm, dd).toordinal()
    name, fn = STYLES[day % len(STYLES)]
    pal = PALETTES[(day * 3 + day // len(STYLES)) % len(PALETTES)]
    return name, fn, pal
