"""Animated (5 s, UI-style) AI news stories for @aishunos_.
usage: python3 make_anim.py news.json OUTDIR [--frames t1,t2,...]   (same news.json as make.py)
Writes news_1.mp4..news_3.mp4 (1080x1920, 30 fps, 5 s, silent AAC track).
--frames only writes PNG stills at the given seconds (for checking), no video.
"""
import json, sys, os, math, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from make import icon as draw_icon, font, wrap, ACC

W, H, FPS, DUR = 1080, 1920, 30, 5.0
N = int(FPS * DUR)

def clamp(x): return max(0.0, min(1.0, x))
def seg(t, a, b): return clamp((t - a) / (b - a))
def ease_out(x): return 1 - (1 - x) ** 3
def ease_inout(x): return 3 * x * x - 2 * x * x * x
def ease_back(x, s=1.7):
    x -= 1; return x * x * ((s + 1) * x + s) + 1

def make_bg(acc):
    y = np.linspace(0, 1, H)[:, None]
    base = np.zeros((H, W, 3), np.float32)
    base[..., 0] = 7 + 9 * y; base[..., 1] = 9 + 6 * y; base[..., 2] = 20 + 16 * (1 - y)
    glow = Image.new('RGB', (W, H)); g = ImageDraw.Draw(glow)
    g.ellipse((W * .1, 180, W * .9, 760), fill=acc)
    g.ellipse((W * .55, 1350, W * 1.2, 1950), fill=tuple(int(c * .5) for c in acc))
    glow = np.asarray(glow.filter(ImageFilter.GaussianBlur(190)), np.float32) * .45
    return base, glow

def grid_layer(off):
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    o = int(off) % 72
    for x in range(-72 + o, W, 72): d.line((x, 0, x, H), fill=(120, 140, 200, 16))
    for yy in range(-72 + o, H, 72): d.line((0, yy, W, yy), fill=(120, 140, 200, 16))
    return im

def pointer(d, x, y, s=1.0):
    pts = [(0, 0), (0, 58), (15, 45), (26, 70), (37, 65), (26, 41), (46, 41)]
    P = [(x + px * s, y + py * s) for px, py in pts]
    d.polygon(P, fill=(255, 255, 255, 255), outline=(10, 12, 20, 255), width=3)

class Story:
    def __init__(self, item, idx, total, date):
        self.it, self.idx, self.total, self.date = item, idx, total, date
        self.acc = ACC[idx % len(ACC)]
        self.base, self.glow = make_bg(self.acc)
        self.f_title, self.f_body = font(76, 700), font(44, 400)
        self.f_small, self.f_lab = font(30, 700), font(32, 500)
        d = ImageDraw.Draw(Image.new('RGB', (10, 10)))
        self.cx0, self.cw = 64, W - 128
        inner = self.cw - 2 * 52
        self.tlines = wrap(d, item['title'], self.f_title, inner)
        self.blines = wrap(d, item['body'], self.f_body, inner)
        th, bh = 90 * len(self.tlines), 60 * len(self.blines)
        self.card_h = 130 + 30 + th + 40 + 40 + bh + 44 + 64 + 52
        self.card_top = max(600, 1640 - 170 - self.card_h)
        self.icon_cy = self.card_top - 205
        self.d = d

    def frame(self, t):
        acc = self.acc
        pulse = .85 + .15 * math.sin(t * 2.4)
        arr = np.clip(self.base + self.glow * pulse * (0.4 + 0.6 * ease_out(seg(t, 0, .8))), 0, 255).astype(np.uint8)
        im = Image.fromarray(arr).convert('RGBA')
        im.alpha_composite(grid_layer(t * 14))
        ov = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(ov)

        # top bar: brand pill + date + story dots
        a = ease_out(seg(t, 0, .5)); ty = 150 - 40 * (1 - a); A = int(255 * a)
        d.rounded_rectangle((64, ty, 340, ty + 64), 32, fill=acc + (int(40 * a),), outline=acc + (A,), width=2)
        blink = 255 if (t * 2) % 1 < .6 else 90
        d.ellipse((88, ty + 24, 104, ty + 40), fill=(255, 70, 90, int(blink * a)))
        d.text((118, ty + 32), 'AI OLAMI', font=self.f_small, fill=(255, 255, 255, A), anchor='lm')
        d.text((W - 64, ty + 32), self.date, font=self.f_lab, fill=(170, 178, 200, A), anchor='rm')
        for i in range(self.total):
            x = W / 2 - (self.total * 46) / 2 + i * 46
            on = i == self.idx
            d.rounded_rectangle((x, ty + 26, x + (34 if on else 12), ty + 38), 6,
                                fill=(acc + (A,)) if on else (255, 255, 255, int(70 * a)))

        # big icon: pop in + float
        p = seg(t, .25, .85)
        if p > 0:
            s = .78 * ease_back(p); fy = math.sin(t * 2.0) * 10
            ic = Image.new('RGBA', (W, 560), (0, 0, 0, 0)); di = ImageDraw.Draw(ic)
            ring = ease_out(seg(t, .3, 1.2))
            r = 140 + 22 * ring
            di.ellipse((W / 2 - r, 280 - r, W / 2 + r, 280 + r), outline=acc + (int(110 * (1 - .6 * ring)),), width=3)
            r2 = 130 + 70 * ((t * .6) % 1)
            di.ellipse((W / 2 - r2, 280 - r2, W / 2 + r2, 280 + r2), outline=acc + (int(70 * (1 - (t * .6) % 1)),), width=2)
            draw_icon(di, self.it['icon'], W / 2, 280, s, acc + (255,))
            ov.alpha_composite(ic, (0, int(self.icon_cy - 280 + fy)))

        # glass card slides up
        p = seg(t, .35, 1.05)
        if p > 0:
            k = ease_back(p, 1.2); dy = (1 - k) * 260; ca = clamp(p * 1.6)
            x0, y0 = self.cx0, self.card_top + dy; x1, y1 = x0 + self.cw, y0 + self.card_h
            card = Image.new('RGBA', (W, H), (0, 0, 0, 0)); dc = ImageDraw.Draw(card)
            dc.rounded_rectangle((x0, y0, x1, y1), 44, fill=(22, 26, 42, int(205 * ca)), outline=(255, 255, 255, int(38 * ca)), width=2)
            dc.rounded_rectangle((x0 + 44, y0 - 3, x1 - 44, y0 + 3), 3, fill=acc + (int(255 * ca),))
            # header
            X = x0 + 52; Y = y0 + 52
            dc.text((X, Y + 18), f"YANGILIK {self.idx + 1}/{self.total}", font=self.f_small, fill=acc + (int(255 * ca),), anchor='lm')
            lw = 150
            dc.rounded_rectangle((x1 - 52 - lw, Y - 4, x1 - 52, Y + 40), 22, fill=(255, 70, 90, int(40 * ca)), outline=(255, 70, 90, int(200 * ca)), width=2)
            dc.ellipse((x1 - 52 - lw + 20, Y + 11, x1 - 52 - lw + 34, Y + 25), fill=(255, 70, 90, int(blink * ca)))
            dc.text((x1 - 52 - lw / 2 + 14, Y + 18), 'YANGI', font=font(26, 700), fill=(255, 255, 255, int(255 * ca)), anchor='mm')
            dc.line((X, y0 + 130, x1 - 52, y0 + 130), fill=(255, 255, 255, int(28 * ca)), width=2)
            # title typing
            Y = y0 + 160
            total = sum(len(l) for l in self.tlines)
            shown = int(total * ease_inout(seg(t, 1.0, 2.2)))
            cur_xy = None
            for i, line in enumerate(self.tlines):
                n = max(0, min(len(line), shown)); shown -= len(line)
                part = line[:n]
                ly = Y + i * 90
                if part: dc.text((X, ly), part, font=self.f_title, fill=(255, 255, 255, 255), anchor='lt')
                if n < len(line) and cur_xy is None or (i == len(self.tlines) - 1 and cur_xy is None):
                    cur_xy = (X + dc.textlength(part, font=self.f_title) + 6, ly)
            if cur_xy and t > .9 and (t < 2.2 or (t * 2.5) % 1 < .55) and t < 3.0:
                dc.rectangle((cur_xy[0], cur_xy[1] + 6, cur_xy[0] + 7, cur_xy[1] + 78), fill=acc + (255,))
            Y += 90 * len(self.tlines) + 40
            # underline grows
            u = ease_out(seg(t, 2.0, 2.5))
            if u > 0: dc.rounded_rectangle((X, Y, X + 140 * u, Y + 8), 4, fill=acc + (255,))
            Y += 40
            # body lines stagger in
            for i, line in enumerate(self.blines):
                q = ease_out(seg(t, 2.25 + i * .12, 2.75 + i * .12))
                if q > 0:
                    dc.text((X + 30 * (1 - q), Y + i * 60), line, font=self.f_body, fill=(205, 212, 230, int(255 * q)), anchor='lt')
            Y += 60 * len(self.blines) + 44
            # source chip
            q = ease_out(seg(t, 3.0, 3.45))
            if q > 0:
                txt = 'Manba: ' + self.it['source']; tw = dc.textlength(txt, font=self.f_lab)
                sx = X - 60 * (1 - q)
                dc.rounded_rectangle((sx, Y, sx + tw + 88, Y + 64), 32, fill=(255, 255, 255, int(18 * q)), outline=(255, 255, 255, int(60 * q)), width=2)
                cxl, cyl = sx + 34, Y + 32
                dc.ellipse((cxl - 11, cyl - 11, cxl + 11, cyl + 11), outline=acc + (int(255 * q),), width=4)
                dc.text((sx + 60, Y + 32), txt, font=self.f_lab, fill=(190, 198, 218, int(255 * q)), anchor='lm')
            ov.alpha_composite(card)

        # CTA button + pointer click
        bw, bh = 620, 112; bx = W / 2 - bw / 2; by = self.card_top + self.card_h + 58
        q = ease_out(seg(t, 3.3, 3.75))
        if q > 0:
            click = 4.15
            pressed = t >= click
            sc = 1 - .05 * math.sin(math.pi * seg(t, click - .08, click + .14))
            w2, h2 = bw * sc, bh * sc; cx, cy = W / 2, by + bh / 2 + 30 * (1 - q)
            box = (cx - w2 / 2, cy - h2 / 2, cx + w2 / 2, cy + h2 / 2)
            if pressed:
                d.rounded_rectangle(box, h2 / 2, fill=acc + (int(255 * q),))
                label, col = 'Kuzatilmoqda', (12, 14, 24, 255)
            else:
                d.rounded_rectangle(box, h2 / 2, fill=(255, 255, 255, int(14 * q)), outline=acc + (int(255 * q),), width=3)
                label, col = '@aishunos_ ni kuzating', (255, 255, 255, int(255 * q))
            d.text((cx, cy), label, font=font(38, 700), fill=col, anchor='mm')
            if pressed:
                tw = d.textlength(label, font=font(38, 700))
                kx = cx + tw / 2 + 22
                d.line([(kx, cy), (kx + 12, cy + 13), (kx + 34, cy - 14)], fill=col, width=6, joint='curve')
                rp = seg(t, click, click + .6)
                if rp < 1:
                    rr = 30 + 170 * ease_out(rp)
                    d.ellipse((cx + 120 - rr, cy - rr, cx + 120 + rr, cy + rr), outline=acc + (int(200 * (1 - rp)),), width=4)
            # pointer travels in then clicks
            m = ease_inout(seg(t, 3.45, click - .05))
            if t > 3.45:
                px = (W - 120) + (cx + 120 - (W - 120)) * m; py = (H - 140) + (cy + 8 - (H - 140)) * m
                if t > click + .5: py += 60 * ease_out(seg(t, click + .5, 5.0)); px += 40 * ease_out(seg(t, click + .5, 5.0))
                pointer(d, px, py, .95 if abs(t - click) < .08 else 1.0)

        im.alpha_composite(ov)
        return im.convert('RGB')

def main():
    data = json.load(open(sys.argv[1])); out = sys.argv[2]; os.makedirs(out, exist_ok=True)
    stills = None
    if len(sys.argv) > 4 and sys.argv[3] == '--frames': stills = [float(x) for x in sys.argv[4].split(',')]
    items = data['items']
    for i, it in enumerate(items):
        st = Story(it, i, len(items), data['date'])
        if stills:
            for s in stills: st.frame(s).save(os.path.join(out, f'still_{i + 1}_{s:.1f}.png'))
            continue
        tmp = os.path.join(out, f'.news_{i + 1}.tmp.mp4'); dst = os.path.join(out, f'news_{i + 1}.mp4')
        p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                              '-f', 'lavfi', '-i', 'anullsrc=r=44100:cl=stereo', '-shortest',
                              '-c:v', 'libx264', '-crf', '18', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', '-movflags', '+faststart',
                              '-c:a', 'aac', '-b:a', '64k', tmp], stdin=subprocess.PIPE)
        for f in range(N): p.stdin.write(st.frame(f / FPS).tobytes())
        p.stdin.close()
        if p.wait() == 0: os.replace(tmp, dst)
        else: sys.exit('ffmpeg failed')
    print('ok', len(items))

if __name__ == '__main__':
    main()
