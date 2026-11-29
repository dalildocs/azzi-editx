"""Hand-drawn animated icon scenes (no emoji font needed). Each scene_*(lt, dur) returns a 1080x1080 BGR stage."""
import math, sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE + '/../reply_video')
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
import r3 as R
import r4 as R4

SS = 2
FB = R.FB
def font(s): return ImageFont.truetype(FB, int(s * SS))
def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def ease_out(x): return R4.ease_out(x)
def back(x): return R4.back(x)
def smooth(x): x = clamp(x); return x * x * (3 - 2 * x)
def pop(lt, delay, d=0.35): return R4.back((lt - delay) / d) if lt >= delay else 0.0

# ---------- low level ----------
def mk(w, h): im = Image.new('RGBA', (int(w * SS), int(h * SS)), (0, 0, 0, 0)); return im, ImageDraw.Draw(im)
def fin(im): return np.array(im.resize((im.size[0] // SS, im.size[1] // SS), Image.LANCZOS))
def S(v): return [int(x * SS) for x in v]
def E(d, box, **k):
    if 'width' in k: k['width'] = int(k['width'] * SS)
    d.ellipse(S(box), **k)
def RR(d, box, r, **k):
    if 'width' in k: k['width'] = int(k['width'] * SS)
    d.rounded_rectangle(S(box), int(r * SS), **k)
def PG(d, pts, **k): d.polygon(S([c for p in pts for c in p]), **k)
def LN(d, pts, w, fill, joint='curve'): d.line(S([c for p in pts for c in p]), fill=fill, width=int(w * SS), joint=joint)
def TX(d, xy, s, size, fill, anchor='mm', stroke=0, sc=(0, 0, 0, 255)):
    d.text((xy[0] * SS, xy[1] * SS), s, font=font(size), fill=fill, anchor=anchor, stroke_width=int(stroke * SS), stroke_fill=sc)

def over(dst, rgba, x, y, alpha=1.0):
    h, w = rgba.shape[:2]; H_, W_ = dst.shape[:2]
    x0, y0 = max(0, x), max(0, y); x1, y1 = min(W_, x + w), min(H_, y + h)
    if x1 <= x0 or y1 <= y0: return
    L = rgba[y0 - y:y1 - y, x0 - x:x1 - x]; a = (L[..., 3:4].astype(np.float32) / 255.0) * alpha
    reg = dst[y0:y1, x0:x1].astype(np.float32)
    dst[y0:y1, x0:x1] = (reg * (1 - a) + L[..., [2, 1, 0]].astype(np.float32) * a).astype(np.uint8)

def place(dst, rgba, cx, cy, sc=1.0, rot=0.0, alpha=1.0, shadow=0.0):
    if sc <= 0.02 or alpha <= 0.01: return
    h, w = rgba.shape[:2]
    M = cv2.getRotationMatrix2D((w / 2, h / 2), rot, sc)
    ow, oh = int(w * sc * 1.45) + 8, int(h * sc * 1.45) + 8
    M[0, 2] += ow / 2 - w / 2; M[1, 2] += oh / 2 - h / 2
    L = cv2.warpAffine(rgba, M, (ow, oh), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0))
    if shadow > 0:
        sh = np.zeros_like(L); sh[..., 3] = cv2.GaussianBlur(L[..., 3], (0, 0), 14) * shadow
        over(dst, sh, int(cx - ow / 2) + 8, int(cy - oh / 2) + 16, alpha)
    over(dst, L, int(cx - ow / 2), int(cy - oh / 2), alpha)

_icache = {}
def cached(name, fn, *a):
    k = (name,) + a
    if k not in _icache: _icache[k] = fn(*a)
    return _icache[k]

# ---------- backgrounds ----------
def _grad(c1, c2):
    t = np.linspace(0, 1, 1080, dtype=np.float32)[:, None, None]
    g = np.array(c1, np.float32) * (1 - t) + np.array(c2, np.float32) * t
    yy, xx = np.mgrid[0:1080, 0:1080].astype(np.float32)
    glow = np.exp(-(((xx - 540) ** 2 + (yy - 500) ** 2) / (2 * 380.0 ** 2)))[..., None]
    g = np.repeat(g, 1080, axis=1) + glow * 26
    return g
def _boke(seed):
    rng = np.random.RandomState(seed); L = np.zeros((1080, 1080), np.float32)
    for _ in range(16):
        cv2.circle(L, (int(rng.randint(0, 1080)), int(rng.randint(0, 1080))), int(rng.randint(30, 90)), float(rng.uniform(0.35, 1.0)), -1)
    L = cv2.GaussianBlur(L, (0, 0), 22) * 38
    return L[..., None]
def bg(c1, c2, t, seed=1):
    g = cached('grad', _grad, c1, c2); b = cached('boke', _boke, seed)
    b = np.roll(np.roll(b, int(t * 26), axis=1), int(-t * 18), axis=0)
    return np.clip(g + b, 0, 255).astype(np.uint8)

def label(stage, lines, y, t0, lt, size=84, fill=(255, 255, 255), hl=None):
    p = pop(lt, t0)
    if p <= 0: return
    lay = R.text_layer(lines, R.F(size), fill, stroke=10, hl=hl)
    h, w = lay.shape[:2]; nh, nw = max(2, int(h * p)), max(2, int(w * p))
    L = cv2.resize(lay, (nw, nh), interpolation=cv2.INTER_AREA if p < 1 else cv2.INTER_LINEAR)
    over(stage, L, int(540 - nw / 2), int(y - nh / 2), clamp(p * 1.5))

# ---------- icons ----------
def i_coin(sz=150, txt='Rs'):
    im, d = mk(sz, sz); E(d, (4, 4, sz - 4, sz - 4), fill=(206, 140, 18, 255)); E(d, (11, 11, sz - 11, sz - 11), fill=(255, 205, 60, 255))
    E(d, (26, 26, sz - 26, sz - 26), outline=(214, 150, 20, 255), width=5)
    TX(d, (sz / 2, sz / 2 + 2), txt, sz * 0.34, (176, 112, 6, 255)); d.arc(S((18, 18, sz - 18, sz - 18)), 200, 260, fill=(255, 245, 190, 255), width=int(6 * SS))
    return fin(im)
def i_note(w=330, h=165, txt='Rs 500'):
    im, d = mk(w, h); RR(d, (2, 2, w - 2, h - 2), 16, fill=(66, 168, 96, 255), outline=(30, 110, 60, 255), width=6)
    RR(d, (14, 14, w - 14, h - 14), 10, outline=(190, 240, 200, 255), width=3)
    E(d, (w / 2 - 44, h / 2 - 44, w / 2 + 44, h / 2 + 44), fill=(110, 200, 130, 255), outline=(190, 240, 200, 255), width=3)
    TX(d, (w / 2, h / 2 + 2), 'Rs', 40, (24, 90, 50, 255)); TX(d, (46, 36), '500', 26, (230, 255, 235, 255)); TX(d, (w - 46, h - 34), '500', 26, (230, 255, 235, 255))
    return fin(im)
def i_bag(sz=300):
    im, d = mk(sz, sz); E(d, (30, 100, sz - 30, sz - 12), fill=(196, 140, 74, 255), outline=(120, 76, 30, 255), width=7)
    PG(d, [(sz * 0.36, 108), (sz * 0.64, 108), (sz * 0.72, 56), (sz * 0.28, 56)], fill=(196, 140, 74, 255), outline=(120, 76, 30, 255))
    RR(d, (sz * 0.27, 40, sz * 0.73, 70), 14, fill=(150, 100, 44, 255)); RR(d, (sz * 0.30, 96, sz * 0.70, 118), 10, fill=(214, 60, 60, 255))
    TX(d, (sz / 2, sz * 0.66), 'Rs', sz * 0.26, (96, 56, 16, 255)); d.arc(S((52, 128, 120, 230)), 150, 230, fill=(236, 190, 130, 255), width=int(8 * SS))
    return fin(im)
def i_box(w=300, h=380):
    im, d = mk(w, h); RR(d, (20, 90, w - 20, h - 10), 26, fill=(214, 52, 52, 255), outline=(255, 255, 255, 255), width=8)
    RR(d, (14, 60, w - 14, 120), 18, fill=(240, 90, 90, 255), outline=(255, 255, 255, 255), width=6)
    RR(d, (w / 2 - 70, 82, w / 2 + 70, 98), 8, fill=(40, 10, 10, 255))
    RR(d, (46, 170, w - 46, 270), 14, fill=(255, 255, 255, 235)); TX(d, (w / 2, 220), 'CHANDA', 46, (190, 30, 30, 255))
    TX(d, (w / 2, 320), 'Rs', 44, (255, 220, 220, 255))
    return fin(im)
def i_doc(w=380, h=480, tone=(255, 255, 255)):
    im, d = mk(w, h); RR(d, (4, 4, w - 4, h - 4), 22, fill=tone + (255,), outline=(190, 195, 205, 255), width=5)
    PG(d, [(w - 90, 4), (w - 4, 90), (w - 90, 90)], fill=(215, 220, 230, 255))
    for i, ln in enumerate([0.62, 0.8, 0.7, 0.8, 0.5, 0.78, 0.66, 0.8]):
        RR(d, (36, 120 + i * 40, 36 + (w - 72) * ln, 134 + i * 40), 7, fill=(170, 178, 196, 255))
    RR(d, (36, 40, 36 + (w - 72) * 0.45, 62), 9, fill=(90, 100, 130, 255))
    return fin(im)
def i_stamp(txt, col, w=560, h=190, size=96):
    im, d = mk(w, h); RR(d, (6, 6, w - 6, h - 6), 24, outline=col + (255,), width=13); RR(d, (24, 24, w - 24, h - 24), 14, outline=col + (200,), width=4)
    TX(d, (w / 2, h / 2 + 4), txt, size, col + (255,)); return fin(im)
def i_magnifier(sz=360):
    im, d = mk(sz, sz); LN(d, [(214, 214), (326, 326)], 44, (96, 60, 30, 255)); LN(d, [(214, 214), (326, 326)], 26, (150, 100, 56, 255))
    E(d, (30, 30, 240, 240), fill=(150, 215, 255, 70), outline=(236, 240, 248, 255), width=24); E(d, (30, 30, 240, 240), outline=(120, 130, 150, 255), width=4)
    d.arc(S((62, 62, 208, 208)), 200, 260, fill=(255, 255, 255, 230), width=int(10 * SS)); return fin(im)
def i_link(w=240, h=140, col=(200, 206, 218)):
    im, d = mk(w, h); RR(d, (10, 10, w - 10, h - 10), 60, outline=col + (255,), width=30); RR(d, (10, 10, w - 10, h - 10), 60, outline=(255, 255, 255, 90), width=6); return fin(im)
def i_tri(sz=420):
    im, d = mk(sz, sz); PG(d, [(sz / 2, 24), (sz - 20, sz - 50), (20, sz - 50)], fill=(255, 196, 0, 255), outline=(220, 40, 40, 255))
    LN(d, [(sz / 2, 24), (sz - 20, sz - 50), (20, sz - 50), (sz / 2, 24)], 22, (220, 40, 40, 255))
    TX(d, (sz / 2, sz * 0.60), '!', sz * 0.5, (30, 30, 30, 255)); return fin(im)
def i_play(w=460, h=320):
    im, d = mk(w, h); RR(d, (6, 6, w - 6, h - 6), 80, fill=(236, 30, 30, 255), outline=(255, 255, 255, 255), width=8)
    PG(d, [(w * 0.40, h * 0.28), (w * 0.40, h * 0.72), (w * 0.70, h * 0.5)], fill=(255, 255, 255, 255)); return fin(im)
def i_live(w=230, h=84):
    im, d = mk(w, h); RR(d, (3, 3, w - 3, h - 3), 24, fill=(236, 30, 30, 255), outline=(255, 255, 255, 255), width=5); TX(d, (w * 0.60, h / 2 + 2), 'LIVE', 46, (255, 255, 255, 255)); return fin(im)
def i_circarrows(sz=380, col=(255, 200, 60)):
    im, d = mk(sz, sz); bb = (50, 50, sz - 50, sz - 50)
    d.arc(S(bb), 200, 340, fill=col + (255,), width=int(34 * SS)); d.arc(S(bb), 20, 160, fill=col + (255,), width=int(34 * SS))
    for ang in (340, 160):
        a = math.radians(ang); r = sz / 2 - 50; cx = sz / 2 + r * math.cos(a); cy = sz / 2 + r * math.sin(a)
        tx, ty = -math.sin(a), math.cos(a); nx, ny = math.cos(a), math.sin(a)
        PG(d, [(cx + tx * 46, cy + ty * 46), (cx - tx * 6 + nx * 44, cy - ty * 6 + ny * 44), (cx - tx * 6 - nx * 44, cy - ty * 6 - ny * 44)], fill=col + (255,))
    return fin(im)
def i_share(sz=330):
    im, d = mk(sz, sz); E(d, (6, 6, sz - 6, sz - 6), fill=(255, 214, 64, 255), outline=(255, 255, 255, 255), width=8)
    p = [(sz * 0.72, sz * 0.26), (sz * 0.28, sz * 0.5), (sz * 0.72, sz * 0.74)]; LN(d, [p[0], p[1], p[2]], 14, (20, 20, 20, 255))
    for (x, y) in p: E(d, (x - 36, y - 36, x + 36, y + 36), fill=(20, 20, 20, 255))
    return fin(im)
def i_cross(sz=200, col=(236, 50, 50)):
    im, d = mk(sz, sz); LN(d, [(28, 28), (sz - 28, sz - 28)], 40, (255, 255, 255, 255)); LN(d, [(sz - 28, 28), (28, sz - 28)], 40, (255, 255, 255, 255))
    LN(d, [(28, 28), (sz - 28, sz - 28)], 28, col + (255,)); LN(d, [(sz - 28, 28), (28, sz - 28)], 28, col + (255,)); return fin(im)
def i_bubble(w=560, h=330):
    im, d = mk(w, h); RR(d, (6, 6, w - 6, h - 70), 60, fill=(245, 247, 252, 255), outline=(255, 255, 255, 255), width=4)
    PG(d, [(w * 0.18, h - 74), (w * 0.12, h - 6), (w * 0.34, h - 74)], fill=(245, 247, 252, 255)); return fin(im)

# ---------- scenes ----------
def shake(lt, t0, amp=14, dec=7):
    d = lt - t0
    return (0, 0) if d < 0 else (int(amp * math.sin(d * 70) * math.exp(-d * dec)), int(amp * 0.6 * math.cos(d * 61) * math.exp(-d * dec)))

def stamp_slam(stage, rgba, cx, cy, lt, t0, rot=-10):
    d = lt - t0
    if d < 0: return
    k = clamp(d / 0.22); sc = 2.6 - 1.6 * (k * k * (3 - 2 * k)) if k < 1 else 1 + 0.04 * math.exp(-(d - 0.22) * 9) * math.sin((d - 0.22) * 30)
    place(stage, rgba, cx, cy, sc, rot, alpha=clamp(d / 0.1), shadow=0.5)

def scene_zaeef(lt, dur):
    st = bg((40, 12, 14), (14, 6, 8), lt, 2); sx, sy = shake(lt, 0.95)
    p = ease_out(lt / 0.5)
    place(st, cached('doc', i_doc), 540 + sx, 560 + int((1 - p) * 500) + sy, 1.35, -4 + 4 * p, shadow=0.6)
    stamp_slam(st, cached('stz', i_stamp, 'ZAEEF', (235, 54, 54), 540, 190, 110), 540 + sx, 600 + sy, lt, 0.95)
    if lt > 1.0: label(st, ['ZAEEF RIWAYAT'], 930, 1.15, lt, 84, hl=['RIWAYAT'])
    return st

def scene_nojawab(lt, dur):
    st = bg((14, 22, 52), (8, 10, 26), lt, 3)
    place(st, cached('bub', i_bubble), 540, 470, 1.15 * back(lt / 0.4), 0, shadow=0.5)
    for k in range(3):
        a = 0.5 + 0.5 * math.sin(lt * 6 - k * 1.1); r = 20 + 6 * a
        cv2.circle(st, (int(430 + k * 110), 450), int(r), (90, 70, 40), -1, cv2.LINE_AA)
    for k, (x, y, s) in enumerate([(220, 250, 1.0), (860, 330, 1.3), (780, 120, 0.8)]):
        lay = cached('q', lambda: _qmark()); p = pop(lt, 0.4 + k * 0.35)
        place(st, lay, x, y + int(10 * math.sin(lt * 3 + k)), s * p, 12 * math.sin(lt * 2 + k))
    label(st, ['Jawab nahi hota', 'to baat badal dete hain'], 880, 0.5, lt, 66, hl=['Jawab', 'baat'])
    return st
def _qmark():
    im, d = mk(200, 240); TX(d, (100, 120), '?', 210, (255, 214, 64, 255), stroke=10, sc=(120, 70, 0, 255)); return fin(im)

def scene_hasan(lt, dur):
    st = bg((10, 40, 24), (6, 16, 12), lt, 4); sx, sy = shake(lt, 0.8, 10)
    place(st, cached('doc', i_doc), 540, 540, 1.3, 3, shadow=0.6)
    stamp_slam(st, cached('sth', i_stamp, 'HASAN', (50, 170, 80), 540, 190, 110), 540 + sx, 580 + sy, lt, 0.8, 8)
    # animated tick
    d = lt - 1.5
    if d > 0:
        k = clamp(d / 0.5); a, b, c = (360, 800), (460, 900), (700, 700)
        pts = [a, b] if k < 0.4 else [a, b, (b[0] + (c[0] - b[0]) * (k - 0.4) / 0.6, b[1] + (c[1] - b[1]) * (k - 0.4) / 0.6)]
        if k < 0.4: pts = [a, (a[0] + (b[0] - a[0]) * k / 0.4, a[1] + (b[1] - a[1]) * k / 0.4)]
        cv2.polylines(st, [np.array(pts, np.int32)], False, (255, 255, 255), 40, cv2.LINE_AA); cv2.polylines(st, [np.array(pts, np.int32)], False, (90, 200, 100), 26, cv2.LINE_AA)
    label(st, ['TIRMIZI: HASAN'], 190, 0.9, lt, 80, hl=['HASAN'])
    return st

def scene_chanda(lt, dur):
    st = bg((52, 38, 6), (20, 14, 4), lt, 5)
    place(st, cached('box', i_box), 540, 690, 1.25 * back(lt / 0.45), 0, shadow=0.55)
    place(st, cached('bag', i_bag), 190, 770, 1.0 * pop(lt, 0.3), -8 + 3 * math.sin(lt * 4), shadow=0.5)
    place(st, cached('bag', i_bag), 890, 800, 0.85 * pop(lt, 0.5), 10 + 3 * math.sin(lt * 4 + 1), shadow=0.5)
    rng = np.random.RandomState(7)
    for k in range(16):
        x0 = rng.randint(80, 1000); t0 = 0.15 + k * 0.18; sp = rng.uniform(430, 560); d = lt - t0
        if d < 0: continue
        y = -80 + sp * d
        if y > 560 and abs(x0 - 540) > 130: y = y  # misses slot, keeps falling
        if abs(x0 - 540) < 110 and y > 540: continue
        if y > 1150: continue
        flip = abs(math.cos(d * 7 + k)); x = x0 + 30 * math.sin(d * 2 + k)
        if k % 3 == 0:
            place(st, cached('note', i_note), x, y, 0.62, 18 * math.sin(d * 3 + k), shadow=0.3)
        else:
            c = cached('coin', i_coin); h, w = c.shape[:2]
            cw = cv2.resize(c, (max(6, int(w * (0.25 + 0.75 * flip))), h), interpolation=cv2.INTER_AREA); place(st, cw, x, y, 0.9)
    label(st, ['CHANDA!'], 200, 0.2, lt, 120, fill=(255, 230, 120))
    return st

def scene_research(lt, dur):
    st = bg((12, 30, 58), (6, 12, 26), lt, 6)
    place(st, cached('doc', i_doc), 540, 560, 1.3 * back(lt / 0.4), -2, shadow=0.6)
    mx = 540 + 190 * math.sin(lt * 3.4); my = 540 + 90 * math.sin(lt * 2.2 + 1) - 20
    place(st, cached('mag', i_magnifier), mx, my, 1.0 * pop(lt, 0.2), 0, shadow=0.5)
    if lt > 1.1:
        p = back((lt - 1.1) / 0.3); place(st, cached('x', i_cross, 360, (236, 50, 50)), 540, 560, 1.7 * p, 0)
    label(st, ['RESEARCH?'], 190, 0.3, lt, 110, hl=['RESEARCH'])
    return st

def scene_narm(lt, dur):
    st = bg((22, 18, 40), (8, 8, 18), lt, 8)
    x0, x1, y = 120, 960, 560
    for i in range(x1 - x0):
        k = i / (x1 - x0); col = (int(235 * (1 - k) + 96 * k), int(64 * (1 - k) + 200 * k), int(64 * (1 - k) + 90 * k))
        cv2.line(st, (x0 + i, y - 36), (x0 + i, y + 36), (col[2], col[1], col[0]), 1)
    cv2.rectangle(st, (x0 - 6, y - 42), (x1 + 6, y + 42), (255, 255, 255), 6, cv2.LINE_AA)
    k = 0.0 if lt < 0.8 else 1 - math.exp(-(lt - 0.8) * 5) * math.cos((lt - 0.8) * 10)
    nx = int(x0 + (x1 - x0) * clamp(k, 0, 1.05))
    PG_ = np.array([[nx, y - 50], [nx - 36, y - 140], [nx + 36, y - 140]], np.int32); cv2.fillPoly(st, [PG_], (255, 255, 255), cv2.LINE_AA)
    cv2.circle(st, (nx, y), 16, (255, 255, 255), -1, cv2.LINE_AA)
    for txt, cx_, col, d0 in (('SAKHT', 250, (255, 140, 140), 0.2), ('NARM', 830, (150, 235, 160), 0.4)):
        pk = pop(lt, d0)
        if pk > 0.05:
            lay = R.text_layer([txt], R.F(60), col, stroke=10, w=400); h_, w_ = lay.shape[:2]
            L = cv2.resize(lay, (int(w_ * pk), int(h_ * pk)), interpolation=cv2.INTER_AREA if pk < 1 else cv2.INTER_LINEAR)
            over(st, L, int(cx_ - L.shape[1] / 2), int(y + 130 - L.shape[0] / 2), clamp(pk))
    label(st, ['TASAHUL = NARMI'], 250, 1.0, lt, 92, hl=['NARMI'])
    return st

def scene_chain(lt, dur):
    st = bg((30, 22, 30), (10, 8, 12), lt, 9)
    ln = cached('link', i_link); sp = smooth((lt - 0.7) / 0.5) * 60; sx, sy = shake(lt, 0.7, 10)
    place(st, ln, 380 - sp + sx, 520 + sy, 1.35 * back(lt / 0.4), -6 - sp * 0.1)
    place(st, ln, 640 + sp + sx, 520 + sy, 1.35 * back(lt / 0.4), 6 + sp * 0.1)
    if lt > 0.7:
        pts = np.array([(500, 440), (545, 500), (505, 530), (560, 600)], np.int32); cv2.polylines(st, [pts], False, (60, 60, 255), 12, cv2.LINE_AA)
    stamp_slam(st, cached('stm', i_stamp, 'MAUZU', (235, 54, 54), 480, 170, 100), 540, 830, lt, 1.2, -9)
    label(st, ['KAMZOR SANAD'], 220, 0.3, lt, 92, hl=['KAMZOR'])
    return st

def scene_teen(lt, dur):
    st = bg((44, 12, 16), (14, 6, 8), lt, 10)
    p = back(lt / 0.4); lay = R.text_layer(['3'], R.F(330), (255, 214, 64), stroke=14, w=500)
    h_, w_ = lay.shape[:2]; L = cv2.resize(lay, (int(w_ * p), int(h_ * p)), interpolation=cv2.INTER_LINEAR) if p > 0.05 else None
    if L is not None: over(st, L, int(540 - L.shape[1] / 2), int(360 - L.shape[0] / 2))
    for k in range(3):
        pk = pop(lt, 0.5 + k * 0.45); x = 230 + k * 310
        place(st, cached('x', i_cross, 200, (236, 50, 50)), x, 760, 1.0 * pk, 0, shadow=0.4)
        lay2 = R.text_layer(['KAMZORI %d' % (k + 1)], R.F(44), (255, 255, 255), stroke=8, w=420)
        if pk > 0.05: over(st, lay2, int(x - 210), 880, clamp(pk))
    label(st, ['TEEN KAMZORIYAN'], 120, 0.2, lt, 74, hl=['KAMZORIYAN'])
    return st

def scene_dhoka(lt, dur):
    st = bg((52, 30, 4), (18, 10, 4), lt, 11)
    sc = 1.15 * back(lt / 0.4) * (1 + 0.05 * math.sin(lt * 9))
    place(st, cached('tri', i_tri), 540, 470, sc, 3 * math.sin(lt * 7), shadow=0.55)
    label(st, ['DHOKA NA KHAYEIN'], 860, 0.3, lt, 86, hl=['DHOKA'])
    return st

def scene_live(lt, dur):
    st = bg((40, 6, 8), (14, 4, 6), lt, 12)
    for k in range(3):
        ph = (lt * 0.8 + k / 3.0) % 1.0; r = int(180 + ph * 380)
        ov = st.copy(); cv2.circle(ov, (540, 500), r, (60, 60, 255), 8, cv2.LINE_AA); st = cv2.addWeighted(ov, 0.5 * (1 - ph), st, 1 - 0.5 * (1 - ph), 0)
    place(st, cached('play', i_play), 540, 500, 1.1 * back(lt / 0.45), 0, shadow=0.5)
    pl = cached('live', i_live); pp = pop(lt, 0.5)
    place(st, pl, 800, 260, 1.0 * pp, 0)
    if pp > 0.9 and int(lt * 2) % 2 == 0: cv2.circle(st, (734, 260), 11, (255, 255, 255), -1, cv2.LINE_AA)
    label(st, ['LIVE YOUTUBE'], 850, 0.4, lt, 100, hl=['LIVE'])
    return st

def scene_ghumana(lt, dur):
    st = bg((20, 14, 44), (8, 6, 20), lt, 13)
    place(st, cached('circ', i_circarrows), 540, 500, 1.25 * back(lt / 0.4), -lt * 220, shadow=0.4)
    label(st, ['BAATEIN GHUMANA'], 860, 0.3, lt, 84, hl=['GHUMANA'])
    return st

def scene_share(lt, dur):
    st = bg((40, 30, 6), (14, 10, 4), lt, 14)
    b = 1 + 0.06 * abs(math.sin(lt * 4))
    place(st, cached('share', i_share), 540, 480, 1.3 * back(lt / 0.45) * b, 0, shadow=0.5)
    label(st, ['SHARE KAREIN'], 860, 0.35, lt, 100, fill=(255, 230, 120))
    return st

def scene_hawale(lt, dur, covers):
    st = bg((14, 28, 20), (6, 12, 10), lt, 15)
    n = len(covers)
    for k, c in enumerate(covers):
        p = back((lt - k * 0.25) / 0.4) if lt >= k * 0.25 else 0
        ang = (k - (n - 1) / 2) * 11; x = 540 + (k - (n - 1) / 2) * 150; y = 520 + abs(k - (n - 1) / 2) * 20
        h, w = c.shape[:2]; sc = 470.0 / h
        rz = cv2.cvtColor(cv2.resize(c, (max(2, int(w * sc)), 470), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2RGB)
        rgba = np.dstack([rz, np.full(rz.shape[:2], 255, np.uint8)])
        rgba = cv2.copyMakeBorder(rgba, 6, 6, 6, 6, cv2.BORDER_CONSTANT, value=(255, 255, 255, 255))
        place(st, rgba, x, y + (1 - min(p, 1)) * 300, 1.0 * min(p, 1.0), ang, shadow=0.6)
    label(st, ['AUR BHI HAWALE'], 900, 0.3, lt, 86, hl=['HAWALE'])
    return st
