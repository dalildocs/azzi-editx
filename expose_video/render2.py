import json, math, subprocess, sys, os, re
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops
import render as R
from render import (W, H, FPS, TOTAL, GOLD, WHITE, font, clamp, smooth, star8, SENTS, GROUPS, cap_img,
                    glass_pill, BG_IMG, _d0, lt_img, chip_img, CHIP_SEGS)
from content import IMG_SHRINE, IMG_FAT, IMG_MUS, IMG_TAZ

STG_Y, STG_H = 240, 1000
CY = STG_H // 2

def eo(x):
    x = clamp(x); return 1 - (1 - x) ** 3

def back(x, s=1.6):
    x = clamp(x); return 1 + (s + 1) * (x - 1) ** 3 + s * (x - 1) ** 2

def lerp(a, b, t):
    return a + (b - a) * t

def wt(si, key, off=0.0):
    for (w, a, b) in SENTS[si]['words']:
        if key.lower() in w.lower():
            return a + off
    return SENTS[si]['start'] + off

def blit(layer, img, x, y, a=1.0):
    x = int(round(x)); y = int(round(y))
    if a <= 0.003:
        return
    if a < 0.997:
        img = img.copy(); img.putalpha(img.getchannel('A').point(lambda v: int(v * a)))
    lw, lh = layer.size; iw, ih = img.size
    sx = max(0, -x); sy = max(0, -y); ex = min(iw, lw - x); ey = min(ih, lh - y)
    if ex <= sx or ey <= sy:
        return
    layer.alpha_composite(img.crop((sx, sy, ex, ey)), (x + sx, y + sy))

# ------------------------------------------------------------------ caches
_gl = {}
def glow_rect(w, h, r=40, blur=30, a=80, col=GOLD):
    k = (w, h, r, blur, a, col)
    if k not in _gl:
        m = blur * 2
        im = Image.new('RGBA', (w + 2 * m, h + 2 * m), (0, 0, 0, 0))
        ImageDraw.Draw(im).rounded_rectangle((m, m, m + w, m + h), radius=r, fill=col + (a,))
        _gl[k] = (im.filter(ImageFilter.GaussianBlur(blur)), m)
    return _gl[k]

_panel = {}
def panel(w, h, r=36, fill=(12, 32, 44, 238), border=GOLD, bw=4):
    k = (w, h, r, fill, border, bw)
    if k not in _panel:
        im = Image.new('RGBA', (w, h), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.rounded_rectangle((0, 0, w - 1, h - 1), radius=r, fill=fill)
        d.rounded_rectangle((0, 0, w - 1, h - 1), radius=r, outline=border + (235,), width=bw)
        d.rounded_rectangle((14, 14, w - 15, h - 15), radius=max(4, r - 12), outline=border + (90,), width=2)
        _panel[k] = im
    return _panel[k]

_glyph = {}
def glyph(ch, size, weight, col, stroke=0):
    k = (ch, size, weight, col, stroke)
    if k not in _glyph:
        f = font(size, weight)
        pad = size // 3 + stroke
        im = Image.new('RGBA', (int(f.getlength(ch)) + 2 * pad, int(size * 1.5) + 2 * pad), (0, 0, 0, 0))
        ImageDraw.Draw(im).text((pad, pad), ch, font=f, fill=col + (255,), stroke_width=stroke, stroke_fill=(5, 10, 14, 255))
        _glyph[k] = (im, pad)
    return _glyph[k]

_tl = {}
def text_img(text, size, weight, col, stroke=0):
    k = (text, size, weight, col, stroke)
    if k not in _tl:
        f = font(size, weight)
        pad = size // 4 + stroke
        w = int(f.getlength(text)) + 2 * pad
        im = Image.new('RGBA', (w, int(size * 1.45) + 2 * pad), (0, 0, 0, 0))
        ImageDraw.Draw(im).text((pad, pad), text, font=f, fill=col + (255,), stroke_width=stroke, stroke_fill=(5, 10, 14, 255))
        _tl[k] = im
    return _tl[k]

def fit_size(text, size, weight, maxw):
    while size > 30 and font(size, weight).getlength(text) > maxw:
        size -= 4
    return size

def reveal_text(layer, text, cx, y, size, weight, col, lt, t0, step=0.035, rise=24, stroke=0):
    """per-character reveal, centred on cx"""
    f = font(size, weight)
    total = f.getlength(text)
    x0 = cx - total / 2
    for i, ch in enumerate(text):
        if ch == ' ':
            continue
        a = eo((lt - t0 - i * step) / 0.28)
        if a <= 0:
            continue
        g, pad = glyph(ch, size, weight, col, stroke)
        gx = x0 + f.getlength(text[:i]) - pad
        blit(layer, g, gx, y - pad + (1 - a) * rise, a)

def fade_text(layer, text, cx, y, size, weight, col, a, stroke=0, rise=0):
    if a <= 0.01:
        return
    im = text_img(text, size, weight, col, stroke)
    blit(layer, im, cx - im.width / 2, y + (1 - a) * rise, a)

# ------------------------------------------------------------------ assets
def build_assets():
    A = {}
    mus = Image.open(IMG_MUS).convert('RGB')
    A['cov_mus'] = mus
    taz = Image.open(IMG_TAZ).convert('RGB')
    A['cov_taz'] = taz.crop((504, 0, 720, 273))
    fat = Image.open(IMG_FAT).convert('RGB')
    A['cov_fat'] = fat.crop((440, 0, 720, 378))
    A['page_taz'] = R.prep(IMG_TAZ, (0, 0, 502, 273), 2.8)
    A['page_fat'] = R.prep(IMG_FAT, (0, 0, 436, 378), 4.0)
    A['shrine'] = R.prep('new_shrine.jpg', None, 3.0, blur=0.4)
    return A
AS = build_assets()

_cov = {}
def cover_img(key, h):
    k = (key, h)
    if k not in _cov:
        im = AS[key]
        w = int(im.width * h / im.height)
        im2 = im.resize((w, h), Image.LANCZOS).filter(ImageFilter.UnsharpMask(radius=2.0, percent=110, threshold=2))
        rgba = im2.convert('RGBA')
        m = Image.new('L', (w, h), 0)
        ImageDraw.Draw(m).rounded_rectangle((0, 0, w - 1, h - 1), radius=18, fill=255)
        rgba.putalpha(m)
        ring = ImageDraw.Draw(rgba)
        ring.rounded_rectangle((0, 0, w - 1, h - 1), radius=18, outline=GOLD + (255,), width=4)
        _cov[k] = rgba
    return _cov[k]

def shine(img, t, period=2.6, delay=0.5):
    """soft diagonal light sweep across an RGBA image"""
    p = ((t - delay) % period) / period
    if t < delay or p > 0.55:
        return img
    x = lerp(-0.3, 1.3, p / 0.55) * img.width
    w, h = img.size
    band = Image.new('L', (w, h), 0)
    bd = ImageDraw.Draw(band)
    bw = max(20, w // 7)
    for i in range(bw):
        v = int(90 * (1 - abs(i - bw / 2) / (bw / 2)))
        bd.line((x + i - h * 0.25, h, x + i + h * 0.25, 0), fill=v, width=2)
    band = ImageChops.multiply(band, img.getchannel('A'))
    out = img.copy()
    white = Image.new('RGBA', img.size, (255, 255, 255, 255))
    out.paste(white, (0, 0), band)
    return out

# ------------------------------------------------------------------ beats
def ornaments(layer, x, y, w, h, a):
    d = ImageDraw.Draw(layer)
    for cx, cy in ((x + 46, y + 46), (x + w - 46, y + 46), (x + 46, y + h - 46), (x + w - 46, y + h - 46)):
        star8(d, cx, cy, 16, GOLD + (int(210 * a),), 2)

def beat_title(layer, lt, dur, P):
    d = ImageDraw.Draw(layer)
    rot = lt * 0.35
    for rr, al in ((250, 70), (190, 120), (120, 190)):
        pts = []
        for k in range(8):
            ang = rot + k * math.pi / 4
            pts.append((W / 2 + rr * math.cos(ang), 330 + rr * math.sin(ang)))
        pts2 = [pts[i] for i in (0, 3, 6, 1, 4, 7, 2, 5)]
        a = eo(lt / 0.8)
        d.line(pts2 + [pts2[0]], fill=GOLD + (int(al * a),), width=3)
    reveal_text(layer, 'Ek Aur', W // 2, 560, 120, 800, GOLD, lt, 0.2, 0.05, 40)
    reveal_text(layer, 'Aqeeda', W // 2, 700, 150, 800, WHITE, lt, 0.55, 0.05, 40)
    ll = int(560 * eo((lt - 1.0) / 0.9))
    d.line((W / 2 - ll // 2, 890, W / 2 + ll // 2, 890), fill=GOLD + (255,), width=4)
    fade_text(layer, 'Kitaab ka hawala dekhiye', W // 2, 920, 42, 500, (222, 232, 238), eo((lt - 1.3) / 0.6), rise=18)

_thumb = None
def thumb_card(w):
    global _thumb
    if _thumb is None:
        _thumb = Image.open('lastvid.png').convert('RGB').crop((6, 28, 316, 220))
    h = int(_thumb.height * w / _thumb.width)
    im = _thumb.resize((w, h), Image.LANCZOS).filter(ImageFilter.UnsharpMask(radius=2.5, percent=120, threshold=2)).convert('RGBA')
    m = Image.new('L', (w, h), 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, w - 1, h - 1), radius=26, fill=255)
    im.putalpha(m)
    ImageDraw.Draw(im).rounded_rectangle((0, 0, w - 1, h - 1), radius=26, outline=GOLD + (255,), width=4)
    return im

_rafzi = None
def rafzi_card(sz):
    global _rafzi
    if _rafzi is None:
        _rafzi = Image.open('rafzi.jpg').convert('RGB')
    im = _rafzi.resize((sz, sz), Image.LANCZOS).filter(ImageFilter.UnsharpMask(radius=2, percent=80, threshold=2)).convert('RGBA')
    m = Image.new('L', (sz * 4, sz * 4), 0)
    ImageDraw.Draw(m).ellipse((0, 0, sz * 4 - 1, sz * 4 - 1), fill=255)
    im.putalpha(m.resize((sz, sz), Image.LANCZOS))
    ring = Image.new('RGBA', (sz + 40, sz + 40), (0, 0, 0, 0))
    gl = Image.new('RGBA', ring.size, (0, 0, 0, 0))
    ImageDraw.Draw(gl).ellipse((8, 8, sz + 31, sz + 31), outline=GOLD + (200,), width=14)
    ring.alpha_composite(gl.filter(ImageFilter.GaussianBlur(10)))
    ImageDraw.Draw(ring).ellipse((18, 18, sz + 21, sz + 21), outline=GOLD + (255,), width=6)
    ring.alpha_composite(im, (20, 20))
    return ring

def beat_play(layer, lt, dur, P):
    t_rz = P['t_rz']; t_rz2 = P['t_rz2']; t2 = P['t2']
    pop = back(lt / 0.55)
    # phase A / C : last-video thumbnail ; phase B : Rafzion portrait
    aA = clamp(pop) * (1 - eo((lt - t_rz) / 0.3))
    aC = eo((lt - t_rz2) / 0.4)
    aT = max(aA, aC)
    if aT > 0.01:
        tw = int(900 * (0.9 + 0.1 * clamp(pop)))
        im = shine(thumb_card(tw), lt)
        g, m = glow_rect(im.width, im.height, r=26, a=100)
        x, y = W // 2 - im.width // 2, 80
        blit(layer, g, x - m, y - m, aT)
        blit(layer, im, x, y, aT)
        d = ImageDraw.Draw(layer)
        cx, cy = W // 2, y + im.height // 2
        rr = 52
        d.ellipse((cx - rr, cy - rr, cx + rr, cy + rr), fill=(0, 0, 0, int(150 * aT)))
        d.polygon([(cx - 18, cy - 28), (cx - 18, cy + 28), (cx + 32, cy)], fill=(255, 255, 255, int(255 * aT)))
    fade_text(layer, 'Pichli Video', W // 2, 720, 100, 800, WHITE, eo((lt - 0.3) / 0.5) * (1 - eo((lt - t_rz) / 0.3)), rise=24)
    # Rafzion portrait
    aB = eo((lt - t_rz) / 0.4) * (1 - eo((lt - t_rz2) / 0.3))
    if aB > 0.01:
        rc = rafzi_card(int(470 * (0.9 + 0.1 * aB)))
        blit(layer, rc, W // 2 - rc.width // 2, 80, aB)
        fade_text(layer, 'Rafzion', W // 2, 650, 110, 800, GOLD, aB, rise=24)
        fade_text(layer, 'wala aqeeda', W // 2, 790, 70, 700, WHITE, aB, rise=20)
    a2 = eo((lt - t2 - 0.2) / 0.5)
    fade_text(layer, 'Wo video bhi dekh lein', W // 2, 740, 76, 800, WHITE, a2, rise=24)
    if a2 > 0:
        bob = math.sin(lt * 6) * 10
        d = ImageDraw.Draw(layer)
        ax, ay = W // 2, 900 + bob
        d.polygon([(ax - 36, ay - 22), (ax + 36, ay - 22), (ax, ay + 26)], fill=GOLD + (int(255 * a2),))

def beat_kin(layer, lt, dur, P):
    d = ImageDraw.Draw(layer)
    star8(d, W // 2, 300, 70 + 8 * math.sin(lt * 3), GOLD + (255,), 4)
    star8(d, W // 2, 300, 40, GOLD + (150,), 3)
    for i, (txt, col, sz) in enumerate((('Naya', WHITE, 170), ('Aqeeda', GOLD, 170))):
        s = back((lt - 0.15 - 0.3 * i) / 0.5)
        if s <= 0.01:
            continue
        im = text_img(txt, sz, 800, col, stroke=0)
        w2, h2 = int(im.width * s), int(im.height * s)
        im2 = im.resize((max(1, w2), max(1, h2)), Image.LANCZOS)
        blit(layer, im2, W // 2 - w2 // 2, 460 + i * 230 + (h2 - im.height) // 2, clamp(s))
    ll = int(600 * eo((lt - 0.9) / 0.6))
    d.line((W / 2 - ll // 2, 960, W / 2 + ll // 2, 960), fill=GOLD + (255,), width=4)

def beat_name(layer, lt, dur, P):
    fw, fh = 920, 520
    x, y = (W - fw) // 2, (STG_H - fh) // 2
    p = eo(lt / 0.55)
    pulse = 0.85 + 0.15 * math.sin(lt * 2.6)
    g, m = glow_rect(fw, fh, a=70)
    blit(layer, g, x - m, y - m, 0.8 * p * pulse)
    blit(layer, panel(fw, fh), x, y + (1 - p) * 40, p)
    ornaments(layer, x, y, fw, fh, p)
    d = ImageDraw.Draw(layer)
    star8(d, W // 2, y + 82, 30, GOLD + (int(255 * p),), 3)
    lines = P['lines']
    sizes = [fit_size(t, P.get('size', 96) if len(lines) == 1 else 74, 800, fw - 120) for t in lines]
    tot = sum(sizes) * 1.25
    yy = y + 135 + max(0, (220 - tot) / 2)
    for i, (t, s) in enumerate(zip(lines, sizes)):
        reveal_text(layer, t, W // 2, yy, s, 800, GOLD if i == len(lines) - 1 else WHITE, lt, 0.3 + 0.25 * i, 0.04, 30)
        yy += s * 1.25
    ll = int(fw * 0.55 * eo((lt - 0.8) / 0.6))
    d.line((W / 2 - ll // 2, y + fh - 150, W / 2 + ll // 2, y + fh - 150), fill=GOLD + (230,), width=3)
    if P.get('sub'):
        fade_text(layer, P['sub'], W // 2, y + fh - 125, 44, 600, (222, 232, 238), eo((lt - P.get('sub_at', 0.9)) / 0.5), rise=16)
    if P.get('tag'):
        a = eo((lt - P['tag_at']) / 0.45)
        im = glass_pill(P['tag'], 34, 800, GOLD, accent=False, padx=34, pady=14, fill_a=36)
        blit(layer, im, W // 2 - im.width // 2, y + fh + 30, a)

def beat_counter(layer, lt, dur, P):
    p = eo(lt / 1.4)
    big = 760
    im = Image.new('RGBA', (big, big), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.ellipse((60, 60, big - 60, big - 60), outline=(255, 255, 255, 40), width=34)
    d.arc((60, 60, big - 60, big - 60), -90, -90 + 360 * p * 0.9, fill=GOLD + (255,), width=34)
    im = im.resize((380, 380), Image.LANCZOS)
    pop = back(lt / 0.5)
    blit(layer, im, W // 2 - 190, 230, clamp(pop))
    n = int(206 * p)
    fade_text(layer, str(n), W // 2, 295, 150, 800, WHITE, 1.0 if lt > 0.1 else 0)
    fade_text(layer, 'Hijri', W // 2, 478, 54, 700, GOLD, eo((lt - 0.4) / 0.4))
    fade_text(layer, 'Paidaish', W // 2, 690, 90, 800, WHITE, eo((lt - 0.2) / 0.5), rise=20)
    fade_text(layer, 'Imam Muslim (rh)', W // 2, 810, 48, 600, (222, 232, 238), eo((lt - 0.7) / 0.5), rise=14)

def beat_scroll(layer, lt, dur, P):
    cx = W // 2
    p = eo(lt / 0.5)
    d = ImageDraw.Draw(layer)
    star8(d, cx, 70, 22, GOLD + (int(255 * p),), 3)
    fade_text(layer, "Shafa'at ki Ahadees", cx, 105, 78, 800, WHITE, eo((lt - 0.1) / 0.4), rise=20)
    cw, ch = 880, 560
    x0, y0 = cx - cw // 2, 250
    g, m = glow_rect(cw, ch, r=30, a=70)
    pc = eo((lt - 0.2) / 0.5)
    blit(layer, g, x0 - m, y0 - m, pc)
    card = Image.new('RGBA', (cw, ch), (0, 0, 0, 0))
    cd = ImageDraw.Draw(card)
    cd.rounded_rectangle((0, 0, cw - 1, ch - 1), radius=30, fill=(248, 244, 232, 255))
    cd.rounded_rectangle((0, 0, cw - 1, 110), radius=30, fill=(20, 52, 66, 255))
    cd.rectangle((0, 70, cw - 1, 110), fill=(20, 52, 66, 255))
    cd.rectangle((0, 108, cw - 1, 113), fill=GOLD + (255,))
    ht = text_img('SAHIH MUSLIM', 52, 800, GOLD)
    card.alpha_composite(ht, (cw // 2 - ht.width // 2, 28))
    rows = ['Hadees No 193a', 'Hadees No 193b', 'Hadees No 193e']
    for k, tx in enumerate(rows):
        t = eo((lt - 0.55 - k * 0.38) / 0.35)
        if t <= 0.01:
            continue
        ry = 150 + k * 128
        row = Image.new('RGBA', (cw, 110), (0, 0, 0, 0))
        rd = ImageDraw.Draw(row)
        rd.rounded_rectangle((30, 4, cw - 30, 100), radius=24, fill=(255, 255, 255, 255), outline=(222, 205, 160, 255), width=3)
        rd.ellipse((60, 22, 120, 82), fill=GOLD + (255,), outline=(190, 150, 60, 255), width=3)
        rd.line([(75, 54), (87, 66), (106, 40)], fill=(20, 52, 66, 255), width=8, joint='curve')
        tim = text_img(tx, 56, 700, (24, 44, 56))
        row.alpha_composite(tim, (150, 52 - tim.height // 2))
        card.alpha_composite(row.crop((0, 0, cw, 110)), (0, ry)) if t >= 0.99 else card.alpha_composite(Image.eval(row, lambda v: v).point(lambda v: int(v * t)) if False else _fade(row, t), (0, ry + int((1 - t) * 30)))
    blit(layer, card, x0, y0 + (1 - pc) * 30, pc)

def _fade(im, t):
    r, g, b, a = im.split()
    return Image.merge('RGBA', (r, g, b, a.point(lambda v: int(v * t))))

def beat_cover(layer, lt, dur, P):
    key = P['key']; h = P.get('h', 700)
    pop = back(lt / 0.6)
    im = cover_img(key, h)
    s = 0.88 + 0.12 * clamp(pop)
    big = shine(im, lt)
    w2, h2 = int(im.width * s), int(im.height * s)
    big = big.resize((w2, h2), Image.LANCZOS) if s < 0.999 else big
    x, y = W // 2 - w2 // 2, 40 + (h - h2) // 2
    g, m = glow_rect(w2, h2, r=20, a=110)
    blit(layer, g, x - m, y - m, clamp(pop))
    blit(layer, big, x, y, clamp(pop * 1.2))
    if P.get('title'):
        pill = glass_pill(P['title'], 40, 800, WHITE, accent=True, padx=34, pady=16, fill_a=50)
        blit(layer, pill, W // 2 - pill.width // 2, y + h2 + 34, eo((lt - 0.5) / 0.5))

_flag_base = None
def flag_img(t):
    global _flag_base
    if _flag_base is None:
        fl = Image.new('RGBA', (260, 170), (0, 0, 0, 0))
        d = ImageDraw.Draw(fl)
        for yy in range(170):
            c = (int(18 + 10 * yy / 170), int(130 - 30 * yy / 170), int(86 - 10 * yy / 170), 255)
            d.line((0, yy, 260, yy), fill=c)
        d.rectangle((0, 0, 259, 169), outline=GOLD + (255,), width=6)
        star8(d, 130, 85, 38, GOLD + (255,), 5)
        star8(d, 130, 85, 20, GOLD + (255,), 3)
        _flag_base = fl
    fl = _flag_base
    out = Image.new('RGBA', (300, 250), (0, 0, 0, 0))
    for x in range(0, 260, 4):
        dy = int(math.sin(x / 26.0 - t * 7.0) * (4 + x / 18.0))
        out.alpha_composite(fl.crop((x, 0, x + 4, 170)), (24 + x, 30 + dy))
    d = ImageDraw.Draw(out)
    d.rounded_rectangle((12, 10, 24, 240), radius=6, fill=(210, 170, 80, 255))
    d.ellipse((6, 2, 30, 26), fill=GOLD + (255,))
    return out

def draw_pip_flag(layer, lt, t0, t1):
    if not (t0 - 0.05 <= lt <= t1 + 0.35):
        return
    a_in = back((lt - t0) / 0.45)
    a_out = 1 - eo((lt - t1) / 0.3)
    a = clamp(a_in) * a_out
    if a <= 0.01:
        return
    im = flag_img(lt)
    s = 0.75 + 0.25 * clamp(a_in)
    im = im.resize((int(im.width * s * 0.58), int(im.height * s * 0.58)), Image.LANCZOS)
    pill = glass_pill('Jhanda', 30, 800, GOLD, accent=False, padx=26, pady=10, fill_a=48)
    blit(layer, im, 40, 0, a)
    blit(layer, pill, 40 + (im.width - pill.width) // 2, im.height - 6, a)

def smooth_pairs(keys, t):
    """keys: [(time, rect)] -> rect (eased)"""
    if t <= keys[0][0]:
        return keys[0][1]
    for (t0, r0), (t1, r1) in zip(keys, keys[1:]):
        if t <= t1:
            p = smooth((t - t0) / max(1e-6, t1 - t0))
            return [lerp(a, b, p) for a, b in zip(r0, r1)]
    return keys[-1][1]

def beat_book(layer, lt, dur, P):
    cover_end = P['cover_end']; flip_dur = 0.55
    key_page = P['page']; vw, vh = P['vw'], P['vh']
    src = AS[key_page]; sc = P['sc']
    page_t = lt - (cover_end + flip_dur)
    cx = W // 2
    if lt < cover_end + flip_dur * 0.5:
        # cover (with flip-out to the right)
        cover_h = P.get('cover_h', 700)
        pop = back(lt / 0.6)
        im = shine(cover_img(P['cover'], cover_h), lt)
        s = 0.88 + 0.12 * clamp(pop)
        fo = clamp((lt - cover_end) / (flip_dur * 0.5))
        sx = max(0.02, 1 - smooth(fo)) * s
        w2, h2 = max(2, int(im.width * sx)), int(im.height * s)
        im2 = im.resize((w2, h2), Image.LANCZOS)
        y = CY - h2 // 2 - 40
        g, m = glow_rect(w2, h2, r=20, a=110)
        blit(layer, g, cx - w2 // 2 - m, y - m, clamp(pop) * (1 - fo))
        blit(layer, im2, cx - w2 // 2, y, clamp(pop * 1.2))
        if P.get('title') and lt < cover_end:
            pill = glass_pill(P['title'], 40, 800, WHITE, accent=True, padx=34, pady=16, fill_a=50)
            blit(layer, pill, cx - pill.width // 2, y + h2 + 30, eo((lt - 0.5) / 0.5) * (1 - eo((lt - cover_end + 0.2) / 0.2)))
        return
    # page view
    appear = smooth((lt - (cover_end + flip_dur * 0.5)) / (flip_dur * 0.5))
    rect = smooth_pairs(P['cam'], page_t)
    box = (clamp(rect[0] * sc, 0, src.width), clamp(rect[1] * sc, 0, src.height),
           clamp(rect[2] * sc, 0, src.width), clamp(rect[3] * sc, 0, src.height))
    view = src.resize((vw, vh), Image.BICUBIC, box=box).convert('RGBA')
    # spotlight
    for (f0, f1, fb) in P.get('focus', []):
        if f0 - 0.1 <= page_t <= f1 + 0.5:
            a = eo((page_t - f0) / 0.5) * (1 - eo((page_t - f1) / 0.4))
            if a > 0.01:
                kx = vw / (rect[2] - rect[0]); ky = vh / (rect[3] - rect[1])
                bx0, by0 = (fb[0] - rect[0]) * kx, (fb[1] - rect[1]) * ky
                bx1, by1 = (fb[2] - rect[0]) * kx, (fb[3] - rect[1]) * ky
                dim = Image.new('RGBA', (vw, vh), (3, 10, 16, int(150 * a)))
                dd = ImageDraw.Draw(dim)
                dd.rounded_rectangle((bx0 - 8, by0 - 8, bx1 + 8, by1 + 8), radius=14, fill=(0, 0, 0, 0))
                view.alpha_composite(dim)
                vd = ImageDraw.Draw(view)
                pr = eo((page_t - f0) / 0.7)
                pts = [(bx0 - 8, by0 - 8), (bx1 + 8, by0 - 8), (bx1 + 8, by1 + 8), (bx0 - 8, by1 + 8), (bx0 - 8, by0 - 8)]
                perim = sum(math.dist(pts[i], pts[i + 1]) for i in range(4))
                drawn = perim * pr
                for i in range(4):
                    seg = math.dist(pts[i], pts[i + 1])
                    if drawn <= 0:
                        break
                    fr = min(1.0, drawn / seg)
                    p0 = pts[i]; p1 = (lerp(pts[i][0], pts[i + 1][0], fr), lerp(pts[i][1], pts[i + 1][1], fr))
                    vd.line((p0, p1), fill=GOLD + (int(255 * a),), width=6)
                    drawn -= seg
    m = Image.new('L', (vw, vh), 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, vw - 1, vh - 1), radius=30, fill=255)
    view.putalpha(ImageChops.multiply(view.getchannel('A'), m))
    ImageDraw.Draw(view).rounded_rectangle((0, 0, vw - 1, vh - 1), radius=30, outline=GOLD + (255,), width=4)
    sx = appear
    w2 = max(2, int(vw * (0.04 + 0.96 * sx)))
    if w2 != vw:
        view = view.resize((w2, vh), Image.BILINEAR)
    x = W // 2 - w2 // 2; y = CY - vh // 2
    g, mm = glow_rect(w2, vh, r=34, a=90)
    blit(layer, g, x - mm, y - mm, appear)
    blit(layer, view, x, y, appear)
    if P.get('pip'):
        t0, t1 = P['pip']
        draw_pip_flag(layer, lt, t0, t1)

def beat_photo(layer, lt, dur, P):
    vw, vh = 600, 536
    pop = back(lt / 0.6)
    src = AS['shrine']
    z = 1.0 + 0.10 * clamp(lt / dur)
    cw, ch = src.width / z, src.height / z
    box = ((src.width - cw) / 2, (src.height - ch) / 2, (src.width + cw) / 2, (src.height + ch) / 2)
    im = src.resize((vw, vh), Image.BICUBIC, box=box).convert('RGBA')
    m = Image.new('L', (vw, vh), 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, vw - 1, vh - 1), radius=30, fill=255)
    im.putalpha(m)
    ImageDraw.Draw(im).rounded_rectangle((0, 0, vw - 1, vh - 1), radius=30, outline=GOLD + (255,), width=4)
    im = shine(im, lt)
    s = 0.9 + 0.1 * clamp(pop)
    w2, h2 = int(vw * s), int(vh * s)
    im = im.resize((w2, h2), Image.LANCZOS)
    x, y = W // 2 - w2 // 2, 90
    g, mm = glow_rect(w2, h2, r=30, a=100)
    blit(layer, g, x - mm, y - mm, clamp(pop))
    blit(layer, im, x, y, clamp(pop * 1.2))
    reveal_text(layer, 'Ahmad Raza Khan', W // 2, 690, 76, 800, WHITE, lt, 0.5, 0.04, 26)
    reveal_text(layer, 'Barelvi', W // 2, 780, 96, 800, GOLD, lt, 0.9, 0.05, 26)
    pill = glass_pill('Aala Hazrat', 34, 700, WHITE, accent=True, padx=30, pady=12, fill_a=44)
    blit(layer, pill, W // 2 - pill.width // 2, 910, eo((lt - 1.3) / 0.5))

_hanif = None
def portrait(sz):
    global _hanif
    if _hanif is None:
        _hanif = Image.open('hanif.png').convert('RGB').crop((135, 0, 565, 430))
    im = _hanif.resize((sz, sz), Image.LANCZOS).filter(ImageFilter.UnsharpMask(radius=2, percent=90, threshold=2)).convert('RGBA')
    m = Image.new('L', (sz * 4, sz * 4), 0)
    ImageDraw.Draw(m).ellipse((0, 0, sz * 4 - 1, sz * 4 - 1), fill=255)
    im.putalpha(m.resize((sz, sz), Image.LANCZOS))
    ring = Image.new('RGBA', (sz + 40, sz + 40), (0, 0, 0, 0))
    gl = Image.new('RGBA', ring.size, (0, 0, 0, 0))
    ImageDraw.Draw(gl).ellipse((8, 8, sz + 31, sz + 31), outline=GOLD + (200,), width=14)
    gl = gl.filter(ImageFilter.GaussianBlur(10))
    ring.alpha_composite(gl)
    ImageDraw.Draw(ring).ellipse((18, 18, sz + 21, sz + 21), outline=GOLD + (255,), width=6)
    ring.alpha_composite(im, (20, 20))
    return ring

def beat_person(layer, lt, dur, P):
    pop = back(lt / 0.7)
    sz = int(470 * (0.85 + 0.15 * clamp(pop)) * (1 + 0.04 * clamp(lt / dur)))
    ring = portrait(sz)
    blit(layer, ring, W // 2 - ring.width // 2, 105, clamp(pop * 1.2))
    reveal_text(layer, 'Mufti', W // 2, 660, 84, 800, WHITE, lt, 0.5, 0.04, 26)
    reveal_text(layer, 'Hanif', W // 2, 755, 110, 800, GOLD, lt, 0.8, 0.05, 26)
    pill = glass_pill('Difa ka dawa', 36, 700, WHITE, accent=True, padx=30, pady=12, fill_a=44)
    blit(layer, pill, W // 2 - pill.width // 2, 905, eo((lt - 1.2) / 0.5))

def beat_quote(layer, lt, dur, P):
    fw, fh = 920, 560
    x, y = (W - fw) // 2, (STG_H - fh) // 2
    p = eo(lt / 0.5)
    g, m = glow_rect(fw, fh, a=70)
    blit(layer, g, x - m, y - m, 0.8 * p)
    blit(layer, panel(fw, fh), x, y + (1 - p) * 30, p)
    fade_text(layer, '“', x + 110, y + 20, 220, 800, GOLD, 0.55 * p)
    lines = P['lines']
    n = sum(len(l) for l in lines)
    shown = int(n * clamp((lt - 0.5) / (dur - 1.4)))
    yy = y + 190
    for l in lines:
        part = l[:max(0, shown)]
        shown -= len(l)
        if part:
            f = font(66, 800)
            wtot = f.getlength(l)
            im = text_img(part, 66, 800, WHITE)
            blit(layer, im, W // 2 - wtot / 2 - 66 // 4, yy)
        yy += 96
        if shown < 0:
            shown = 0
    fade_text(layer, 'Mufti Hanif', W // 2, y + fh - 130, 50, 700, GOLD, eo((lt - 0.3) / 0.5))

def beat_close(layer, lt, dur, P):
    items = (('cov_taz', 'Tazkiratul Auliya'), ('cov_fat', 'Fatawa Razviya'))
    h = 520
    ims = [cover_img(k, h) for k, _ in items]
    gap = 70
    tot = sum(i.width for i in ims) + gap
    x = (W - tot) // 2
    for i, ((k, lab), im) in enumerate(zip(items, ims)):
        a = eo((lt - 0.15 - 0.3 * i) / 0.5)
        g, m = glow_rect(im.width, im.height, r=18, a=100)
        blit(layer, g, x - m, 120 - m, a)
        blit(layer, shine(im, lt, delay=0.8 + 0.3 * i), x, 120 + (1 - a) * 30, a)
        fade_text(layer, lab, x + im.width // 2, 120 + h + 26, 34, 700, WHITE, a)
        x += im.width + gap
    fade_text(layer, 'Unke apne hawale', W // 2, 780, 70, 800, GOLD, eo((lt - 0.9) / 0.6), rise=20)

def beat_ameen(layer, lt, dur, P):
    d = ImageDraw.Draw(layer)
    p = eo(lt / 1.0)
    rot = lt * 0.25
    for rr, al in ((230, 90), (160, 150), (95, 230)):
        pts = [(W / 2 + rr * math.cos(rot + k * math.pi / 4), 360 + rr * math.sin(rot + k * math.pi / 4)) for k in range(8)]
        pts2 = [pts[i] for i in (0, 3, 6, 1, 4, 7, 2, 5)]
        d.line(pts2 + [pts2[0]], fill=GOLD + (int(al * p),), width=3)
    reveal_text(layer, 'Ameen', W // 2, 640, 150, 800, GOLD, lt, 0.5, 0.08, 30)

BEATS = []
def add(start, end, fn, **P):
    BEATS.append(dict(start=start, end=end, fn=fn, P=P))

# --- timeline (all times come from the aligned word timings) ---
t_play = wt(2, 'jaise', -0.15)
t_kin = wt(4, 'To', -0.15)
t_imam = wt(5, 'Imam', -0.12)
t_206 = wt(5, 'paidaish', -0.2)
t_kun = wt(5, 'aur', -0.1)
t_scr = wt(6, 'unhon', -0.12)
t_cov = wt(6, 'apni', -0.2)
t_yaz = wt(7, 'Abu', -0.15)
t_att = wt(8, 'Phir', -0.1)
t_taz = wt(9, 'wo', -0.1)
t_ahm = wt(15, 'Ab', -0.15)
t_fat = wt(17, 'Fatawa', -0.1)
t_han = wt(19, 'Ab', -0.12)
t_hq = wt(20, 'Ji', -0.1)
t_cls = wt(21, 'Ye', -0.12)
t_amn = wt(22, 'Allah', -0.12)

add(0.0, t_play, beat_title)
add(t_play, t_kin, beat_play, t2=wt(3, 'Agar') - t_play - 0.1, t_rz=wt(2, 'Rafzion', -0.15) - t_play, t_rz2=wt(2, 'aqeeda', 0.55) - t_play)
add(t_kin, t_imam, beat_kin)
add(t_imam, t_206, beat_name, lines=['Imam Muslim', '(rh)'], size=104, sub='Ahle Sunnat ke Imam', sub_at=max(0.9, wt(5, 'Ahle') - t_imam))
add(t_206, t_kun, beat_counter)
add(t_kun, t_scr, beat_name, lines=['Kuniyat'], size=96, sub='Abul Hussain', sub_at=wt(5, 'Abul') - t_kun - 0.1)
add(t_scr, t_cov, beat_scroll)
t_cov_end = SENTS[6]['end'] + 0.12
add(t_cov, t_cov_end, beat_cover, key='cov_mus', h=700, title='Sahih Muslim')
add(t_cov_end, t_yaz, beat_name, lines=['Ek aur', 'Sufi Buzurg'], size=100, sub='Usi zamane mein', sub_at=0.8)
add(t_yaz, t_att, beat_name, lines=['Abu Yazid', 'Bastami'], size=104, sub='Sufi buzurg', sub_at=0.9, tag='Kuniyat: Abu Yazid', tag_at=max(2.0, wt(7, 'jin') - t_yaz))
add(t_att, t_taz, beat_name, lines=['Sheikh', 'Fariduddin Attar'], size=100, sub='Sufi buzurg', sub_at=1.0)

# Tazkiratul Auliya: cover -> page flip -> zoom on the underlined lines
rel = lambda t: t - t_taz
TZ_FULL = [0, 0, 502, 273]
TZ_T1 = [60, 5, 480, 210]
TZ_T2 = [0, 97, 360, 273]
tz_flip = rel(wt(10, 'Kya', -0.5))
TZ_BASE = tz_flip + 0.55
BS = (0, 76, 502, 106); BJ = (0, 106, 502, 137); BD = (0, 200, 502, 270)
def zr(b):
    cy = (b[1] + b[3]) / 2
    y0 = min(max(cy - 101, 0), 273 - 202)
    return [65, y0, 437, y0 + 202]
RS, RJ, RD = zr(BS), zr(BJ), zr(BD)
pS = rel(wt(10, 'Kya', -0.1)) - TZ_BASE
pJ = rel(wt(12, 'Tamam', -0.1)) - TZ_BASE
pD = rel(wt(14, 'Ye', -0.1)) - TZ_BASE
pO = rel(t_ahm) - 0.9 - TZ_BASE
add(t_taz, t_ahm, beat_book, cover='cov_taz', cover_end=max(1.8, tz_flip), page='page_taz', sc=2.8, vw=1020, vh=555,
    cover_h=720, title='Tazkiratul Auliya',
    cam=[(0, TZ_FULL), (pS - 0.3, TZ_FULL), (pS + 0.5, RS), (pJ - 0.1, RS), (pJ + 0.6, RJ), (pD - 0.1, RJ), (pD + 0.7, RD), (pO, RD), (pO + 0.9, TZ_FULL)],
    focus=[(pS + 0.3, pJ - 0.2, BS), (pJ + 0.5, pD - 0.2, BJ), (pD + 0.6, pO, BD)],
    pip=(rel(wt(10, 'jhande', -0.2)), rel(wt(11, 'To', 0.3))))
add(t_ahm, t_fat, beat_photo)

FT_FULL = [0, 0, 436, 378]
FT_R1 = [206, 85, 436, 285]
FT_R2 = [10, 85, 240, 285]
FT_BOX = (30, 129, 417, 237)
rel2 = lambda t: t - t_fat
ft_flip = 2.4
ft_z1 = 0.9
ft_z2 = rel2(wt(18, 'ye')) - ft_flip - 0.55 + 0.6
ft_out = rel2(t_han) - ft_flip - 0.55 - 1.0
add(t_fat, t_han, beat_book, cover='cov_fat', cover_end=ft_flip, page='page_fat', sc=4.0, vw=860, vh=746,
    cover_h=740, title='Fatawa Razviya',
    cam=[(0, FT_FULL), (ft_z1, FT_FULL), (ft_z1 + 0.9, FT_R1), (ft_z2, FT_R1), (ft_z2 + 1.0, FT_R2), (ft_out, FT_R2), (ft_out + 0.9, FT_FULL)],
    focus=[(ft_z1 + 0.5, ft_out + 0.1, FT_BOX)])
add(t_han, t_hq, beat_person)
add(t_hq, t_cls, beat_quote, lines=['Allah hi bol raha tha', 'un ke munh se'])
add(t_cls, t_amn, beat_close)
add(t_amn, TOTAL + 0.5, beat_ameen)

# ------------------------------------------------------------------ background life
rng = np.random.default_rng(7)
PART = [(rng.uniform(0, W), rng.uniform(0, H), rng.uniform(14, 40), rng.uniform(1.6, 4.6), rng.uniform(0, 6.28), rng.uniform(60, 150)) for _ in range(60)]
BOKEH = [(rng.uniform(0, W), rng.uniform(0, H), rng.uniform(18, 40), rng.uniform(8, 20), rng.uniform(0, 6.28)) for _ in range(9)]

def draw_bg(base, t):
    d = ImageDraw.Draw(base, 'RGBA')
    rot = t * 0.05
    for rr, al in ((560, 16), (430, 13)):
        pts = [(W / 2 + rr * math.cos(rot + k * math.pi / 4), 760 + rr * math.sin(rot + k * math.pi / 4)) for k in range(8)]
        pts2 = [pts[i] for i in (0, 3, 6, 1, 4, 7, 2, 5)]
        d.line(pts2 + [pts2[0]], fill=GOLD + (al,), width=2)
    for (x0, y0, sp, r, ph, al) in PART:
        y = (y0 - sp * t) % (H + 40) - 20
        x = x0 + 16 * math.sin(t * 0.6 + ph)
        a = int(al * (0.6 + 0.4 * math.sin(t * 1.7 + ph)))
        d.ellipse((x - r / 2, y - r / 2, x + r / 2, y + r / 2), fill=GOLD + (a,))
    for (x0, y0, sp, r, ph) in BOKEH:
        y = (y0 - sp * t) % (H + 80) - 40
        x = x0 + 30 * math.sin(t * 0.3 + ph)
        d.ellipse((x - r, y - r, x + r, y + r), fill=(255, 235, 190, 14))

# ------------------------------------------------------------------ frame
def put(base, layer, pos, f=1.0):
    a = layer.getchannel('A')
    if f < 0.999:
        a = a.point(lambda v: int(v * f))
    base.paste(layer.convert('RGB'), pos, a)

XF = 0.5
LT_CUSTOM = []
def _lt(label, a, b):
    LT_CUSTOM.append(dict(label=label, start=a, end=b))
_lt('Tazkiratul Auliya  |  Fariduddin Attar', wt(9, 'Tazkiratul', 0.2) + 2.5, t_ahm - 0.3)
_lt('Fatawa Razviya  |  Ahmad Raza Khan', t_fat + 2.9, t_han - 0.3)

def frame(t):
    base = BG_IMG.copy()
    draw_bg(base, t)
    bi = 0
    for i, b in enumerate(BEATS):
        if b['start'] <= t:
            bi = i
    b = BEATS[bi]
    lt = t - b['start']; dur = b['end'] - b['start']
    lay = Image.new('RGBA', (W, STG_H), (0, 0, 0, 0))
    b['fn'](lay, lt, dur, b['P'])
    if bi > 0 and lt < XF:
        pb = BEATS[bi - 1]
        pl = Image.new('RGBA', (W, STG_H), (0, 0, 0, 0))
        pdur = pb['end'] - pb['start']
        pb['fn'](pl, pdur + lt, pdur + lt, pb['P'])
        e = smooth(lt / XF)
        put(base, pl, (-int(70 * e), STG_Y), 1 - e)
        put(base, lay, (int((1 - e) * 80), STG_Y), e)
    else:
        put(base, lay, (0, STG_Y), 1.0)
    for sg in LT_CUSTOM:
        if sg['start'] <= t <= sg['end']:
            a = min(smooth((t - sg['start']) / 0.35), 1 - smooth((t - (sg['end'] - 0.25)) / 0.25))
            if a > 0.01:
                put(base, lt_img(sg['label']), (70 - int((1 - a) * 34), 1228), a)
            break
    for sg in CHIP_SEGS:
        if sg['start'] <= t <= sg['end']:
            a = min(smooth((t - sg['start']) / 0.3), 1 - smooth((t - (sg['end'] - 0.2)) / 0.2))
            if a > 0.01:
                im = chip_img(sg['label'])
                put(base, im, ((W - im.width) // 2, 250 + int((1 - a) * 10)), a)
            break
    for gid, g in enumerate(GROUPS):
        if g['gs'] <= t < g['ge']:
            active = -1
            for k, w in enumerate(g['flat']):
                if w[1] - 0.02 <= t:
                    active = k
            a = min(smooth((t - g['gs']) / 0.14), 1 - smooth((t - (g['ge'] - 0.1)) / 0.1))
            if a > 0.01:
                put(base, cap_img(gid, active), (0, 1332 + int((1 - smooth((t - g['gs']) / 0.14)) * 14)), a)
            break
    if t > TOTAL - 0.5:
        base = Image.blend(base, BG_IMG, smooth((t - (TOTAL - 0.5)) / 0.5))
    return base

if __name__ == '__main__':
    mode = sys.argv[1]
    if mode == 'beats':
        for b in BEATS:
            print(f"{b['start']:6.2f} - {b['end']:6.2f}  {b['fn'].__name__}")
    elif mode == 'dbg':
        for ts in sys.argv[2:]:
            frame(float(ts)).resize((540, 960), Image.LANCZOS).save(f'd2_{ts}.png')
        print('ok')
    else:
        out = sys.argv[2]
        N = int(TOTAL * FPS)
        cmd = ['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS),
               '-i', '-', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p', out + '.part.mp4']
        p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
        for i in range(N):
            p.stdin.write(frame(i / FPS).tobytes())
            if i % 300 == 0:
                print('frame', i, '/', N, flush=True)
        p.stdin.close()
        rc = p.wait()
        if rc == 0:
            os.rename(out + '.part.mp4', out); print('done', out)
        else:
            print('ffmpeg failed', rc)
