import json, math, subprocess, sys, os, re, glob
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops
from content import SENT, IMG_SHRINE, IMG_FAT, IMG_MUS, IMG_TAZ

W, H, FPS = 1080, 1920, 30
T = json.load(open('timing6.json'))
D = T['D']
TOTAL = D + 0.5
GOLD = (232, 194, 98)
WHITE = (255, 255, 255)
FONT = glob.glob('/usr/share/fonts/truetype/google-fonts/ofl/montserrat/Montserrat[[]wght[]].ttf')[0]
_fc = {}

def font(size, w=800):
    k = (size, w)
    if k not in _fc:
        f = ImageFont.truetype(FONT, size)
        try:
            f.set_variation_by_axes([w])
        except Exception:
            pass
        _fc[k] = f
    return _fc[k]

def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))

def smooth(x):
    x = clamp(x)
    return x * x * (3 - 2 * x)

def vow(w):
    return max(1.0, len(re.findall(r'[aeiou]+', w.lower())) + 0.5 * len(re.findall(r'[0-9]', w)))

# ---------------------------------------------------------------- timing -> sentences
sent_units = {}
for u in T['units']:
    sent_units.setdefault(u['si'], []).append(u)
SENTS = []
for si, (txt, sc, lt, chip) in enumerate(SENT):
    us = sent_units[si]
    ints = [(u['start'], u['end']) for u in us if u['end'] - u['start'] > 0.02]
    if not ints:
        ints = [(us[0]['start'], us[-1]['end'] + 0.2)]
    wt = [(w[0], w[1], w[2]) for u in us for w in u['words'] if re.search(r'[A-Za-z0-9]', w[0])]
    ints = ints
    SENTS.append(dict(si=si, start=ints[0][0], end=ints[-1][1], words=wt, scene=sc, lt=lt, chip=chip))

# ---------------------------------------------------------------- scenes
order = []
for s in SENTS:
    if not order or order[-1]['key'] != s['scene']:
        order.append(dict(key=s['scene'], first=s['si'], last=s['si']))
    order[-1]['last'] = s['si']
SCENES = []
for i, o in enumerate(order):
    if i == 0:
        st = 0.0
    else:
        st = (SENTS[o['first'] - 1]['end'] + SENTS[o['first']]['start']) / 2
    SCENES.append(dict(key=o['key'], start=st, end=0.0, first=o['first'], last=o['last']))
for i, s in enumerate(SCENES):
    s['end'] = SCENES[i + 1]['start'] if i + 1 < len(SCENES) else TOTAL

# ---------------------------------------------------------------- captions
def make_groups(words, maxc=22):
    def ll(l):
        return sum(len(w[0]) for w in l) + max(0, len(l) - 1)
    groups = []
    lines = [[]]
    for w in words:
        if lines[-1] and ll(lines[-1]) + 1 + len(w[0]) > maxc:
            if len(lines) == 2:
                groups.append(lines)
                lines = [[w]]
                continue
            lines.append([w])
            continue
        lines[-1].append(w)
    groups.append(lines)
    return groups

GROUPS = []
for s in SENTS:
    gs = make_groups(s['words'])
    for gi, lines in enumerate(gs):
        flat = [w for l in lines for w in l]
        GROUPS.append(dict(lines=lines, flat=flat, gs=flat[0][1] - 0.05, last_end=flat[-1][2], si=s['si']))
for i, g in enumerate(GROUPS):
    nxt = GROUPS[i + 1] if i + 1 < len(GROUPS) else None
    if nxt and nxt['gs'] - g['last_end'] < 0.8:
        g['ge'] = nxt['gs']
    else:
        g['ge'] = g['last_end'] + 0.4
    g['ge'] = max(g['ge'], g['gs'] + 0.5)

_d0 = ImageDraw.Draw(Image.new('RGBA', (10, 10)))
_cap_cache = {}

def cap_img(gid, active):
    key = (gid, active)
    if key in _cap_cache:
        return _cap_cache[key]
    lines = GROUPS[gid]['lines']
    fs = 60
    while True:
        f = font(fs, 800)
        sp = _d0.textlength(' ', font=f)
        widths = [sum(_d0.textlength(w[0], font=f) for w in l) + sp * (len(l) - 1) for l in lines]
        if max(widths) <= 900 or fs <= 40:
            break
        fs -= 2
    img = Image.new('RGBA', (W, 230), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    idx = 0
    for li, l in enumerate(lines):
        x = (W - widths[li]) / 2
        y = 14 + li * 88
        for w in l:
            col = GOLD if idx == active else WHITE
            d.text((x, y), w[0], font=f, fill=col + (255,), stroke_width=6, stroke_fill=(5, 10, 14, 255))
            x += _d0.textlength(w[0], font=f) + sp
            idx += 1
    _cap_cache[key] = img
    return img

# ---------------------------------------------------------------- labels (lower-third + chip)
def glass_pill(text, size, weight, text_col, accent=True, padx=26, pady=14, fill_a=44):
    f = font(size, weight)
    tw = int(_d0.textlength(text, font=f))
    w = tw + 2 * padx + (18 if accent else 0)
    h = size + 2 * pady + 6
    img = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((0, 0, w - 1, h - 1), radius=h // 2, fill=(255, 255, 255, fill_a), outline=(255, 255, 255, 95), width=2)
    x = padx
    if accent:
        d.rounded_rectangle((padx - 4, pady + 4, padx, h - pady - 4), radius=2, fill=GOLD + (255,))
        x = padx + 14
    d.text((x, h // 2 - 1), text, font=f, fill=text_col + (255,), anchor='lm')
    return img

_lt_cache = {}

def lt_img(label):
    if label not in _lt_cache:
        _lt_cache[label] = glass_pill(label, 30, 700, WHITE)
    return _lt_cache[label]

_chip_cache = {}

def chip_img(label):
    if label not in _chip_cache:
        _chip_cache[label] = glass_pill(label, 26, 800, GOLD, accent=False, padx=28, pady=12, fill_a=30)
    return _chip_cache[label]

LT_SEGS = []
for s in SENTS:
    if s['lt']:
        if LT_SEGS and LT_SEGS[-1]['label'] == s['lt'] and LT_SEGS[-1]['last'] == s['si'] - 1:
            LT_SEGS[-1]['end'] = s['end'] + 0.3
            LT_SEGS[-1]['last'] = s['si']
        else:
            LT_SEGS.append(dict(label=s['lt'], start=s['start'] - 0.1, end=s['end'] + 0.3, last=s['si']))
for i, g in enumerate(LT_SEGS):
    if i + 1 < len(LT_SEGS):
        g['end'] = min(g['end'], LT_SEGS[i + 1]['start'] + 0.05)
CHIP_SEGS = [dict(label=s['chip'], start=s['start'] - 0.05, end=s['end'] + 0.25) for s in SENTS if s['chip']]

# ---------------------------------------------------------------- background
def star8(d, cx, cy, r, col, width=2):
    for rot in (0, math.pi / 4):
        pts = [(cx + r * math.cos(rot + math.pi / 4 + k * math.pi / 2), cy + r * math.sin(rot + math.pi / 4 + k * math.pi / 2)) for k in range(4)]
        d.line(pts + [pts[0]], fill=col, width=width)

def make_bg():
    yy = np.linspace(0, 1, H)[:, None, None]
    top = np.array((10, 40, 52))
    bot = np.array((3, 13, 21))
    g = (top * (1 - yy) + bot * yy) * np.ones((H, W, 3))
    xx = np.linspace(-1, 1, W)[None, :, None]
    yv = np.linspace(-1, 1, H)[:, None, None]
    r = np.sqrt(xx ** 2 * 0.8 + yv ** 2 * 0.6)
    g = g * (1 - 0.40 * np.clip(r - 0.25, 0, 1))
    img = Image.fromarray(g.astype('uint8'), 'RGB').convert('RGBA')
    pat = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(pat)
    s = 160
    for gy in range(-1, H // s + 2):
        for gx in range(-1, W // s + 2):
            cx = gx * s + (s // 2 if gy % 2 else 0)
            cy = gy * s
            star8(d, cx, cy, 54, GOLD + (20,), 2)
    img = Image.alpha_composite(img, pat)
    # glass channel name, one fixed place (a little above the very bottom)
    f = font(28, 700)
    txt = 'Azzi Editx'
    tw = int(_d0.textlength(txt, font=f))
    pw, ph = tw + 64, 58
    pill = Image.new('RGBA', (pw, ph), (0, 0, 0, 0))
    pd = ImageDraw.Draw(pill)
    pd.rounded_rectangle((0, 0, pw - 1, ph - 1), radius=ph // 2, fill=(255, 255, 255, 22), outline=(255, 255, 255, 60), width=2)
    pd.text((pw // 2, ph // 2 - 1), txt, font=f, fill=(255, 255, 255, 150), anchor='mm')
    img.alpha_composite(pill, ((W - pw) // 2, 1548))
    return img.convert('RGB')

BG_IMG = make_bg()
BG = np.array(BG_IMG)

# ---------------------------------------------------------------- images (HD-ish upscale)
def prep(path, crop, scale, blur=0.0):
    im = Image.open(path).convert('RGB')
    if crop:
        im = im.crop(crop)
    im = im.resize((int(im.width * scale), int(im.height * scale)), Image.LANCZOS)
    if blur:
        im = im.filter(ImageFilter.GaussianBlur(blur))
    im = im.filter(ImageFilter.UnsharpMask(radius=2.0, percent=110, threshold=2))
    return im

SRC = {
    'B': (prep(IMG_MUS, None, 2.0), 2.0),
    'C': (prep(IMG_TAZ, (0, 0, 560, 273), 2.4), 2.4),
    'D': (prep(IMG_SHRINE, None, 8.0, blur=1.1), 8.0),
    'E': (prep(IMG_FAT, (0, 0, 466, 378), 2.7), 2.7),
}

def kb(key, base, end, vw, vh, z0, z1):
    src, sc = SRC[key]

    def f(lt, dur):
        p = smooth((lt / dur - z0) / (z1 - z0))
        r = [(1 - p) * a + p * b for a, b in zip(base, end)]
        box = (clamp(r[0] * sc, 0, src.width), clamp(r[1] * sc, 0, src.height),
               clamp(r[2] * sc, 0, src.width), clamp(r[3] * sc, 0, src.height))
        return src.resize((vw, vh), Image.BICUBIC, box=box)
    return f

# ---------------------------------------------------------------- text cards
CARD_BG = (15, 37, 49)

def content_A(lt, dur):
    im = Image.new('RGB', (960, 520), CARD_BG)
    d = ImageDraw.Draw(im, 'RGBA')
    star8(d, 480, 120, 46, GOLD + (255,), 3)
    star8(d, 480, 120, 26, GOLD + (170,), 2)
    f = font(92, 800)
    d.text((480, 245), 'Ek Aur Aqeeda', font=f, fill=GOLD + (255,), anchor='mm')
    d.text((480, 340), 'Kitaab ka hawala dekhiye', font=font(40, 500), fill=(222, 232, 238, 255), anchor='mm')
    ll = int(440 * smooth((lt - 0.3) / 1.1))
    d.line((480 - ll // 2, 405, 480 + ll // 2, 405), fill=GOLD + (255,), width=3)
    return im

def content_F(lt, dur):
    im = Image.new('RGB', (960, 520), CARD_BG)
    d = ImageDraw.Draw(im, 'RGBA')
    d.text((70, 150), '“', font=font(300, 800), fill=GOLD + (110,), anchor='lm')
    d.text((480, 250), 'Mufti Hanif', font=font(84, 800), fill=WHITE + (255,), anchor='mm')
    d.text((480, 345), 'ka difa', font=font(48, 500), fill=GOLD + (255,), anchor='mm')
    return im

_covers = None

def covers():
    global _covers
    if _covers is None:
        a = Image.open(IMG_MUS).convert('RGB')
        b = Image.open(IMG_TAZ).convert('RGB').crop((562, 0, 720, 273))
        c = Image.open(IMG_FAT).convert('RGB').crop((480, 0, 720, 378))
        out = []
        for im, lab in ((a, 'Sahih Muslim'), (b, 'Tazkiratul Auliya'), (c, 'Fatawa Razviya')):
            h = 380
            w = int(im.width * h / im.height)
            im2 = im.resize((w, h), Image.LANCZOS).filter(ImageFilter.UnsharpMask(radius=1.6, percent=90, threshold=2))
            out.append((im2, lab))
        _covers = out
    return _covers

def content_G(lt, dur):
    im = Image.new('RGB', (960, 600), CARD_BG)
    d = ImageDraw.Draw(im, 'RGBA')
    d.text((480, 56), 'Hawale', font=font(52, 800), fill=GOLD + (255,), anchor='mm')
    cv = covers()
    total = sum(c[0].width for c in cv) + 60 * (len(cv) - 1)
    x = (960 - total) // 2
    for i, (c, lab) in enumerate(cv):
        a = smooth((lt - 0.2 - 0.25 * i) / 0.45)
        base = im.crop((x, 120, x + c.width, 120 + c.height))
        blended = Image.blend(base, c, a)
        m = Image.new('L', c.size, 0)
        ImageDraw.Draw(m).rounded_rectangle((0, 0, c.width - 1, c.height - 1), radius=16, fill=255)
        im.paste(blended, (x, 120), m)
        d.rounded_rectangle((x, 120, x + c.width, 120 + c.height), radius=16, outline=GOLD + (int(220 * a),), width=3)
        d.text((x + c.width // 2, 540), lab, font=font(26, 700), fill=(235, 240, 244, int(255 * a)), anchor='mm')
        x += c.width + 60
    return im

SC = {}

def add_scene(key, vw, vh, fn):
    mask = Image.new('L', (vw, vh), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, vw - 1, vh - 1), radius=34, fill=255)
    ring = Image.new('RGBA', (vw + 8, vh + 8), (0, 0, 0, 0))
    ImageDraw.Draw(ring).rounded_rectangle((2, 2, vw + 5, vh + 5), radius=36, outline=GOLD + (230,), width=4)
    x, y = (W - vw) // 2, 460 - vh // 2
    glow = Image.new('RGBA', (W, 920), (0, 0, 0, 0))
    g1 = Image.new('RGBA', (W, 920), (0, 0, 0, 0))
    ImageDraw.Draw(g1).rounded_rectangle((x - 6, y - 6, x + vw + 6, y + vh + 6), radius=40, fill=GOLD + (60,))
    g1 = g1.filter(ImageFilter.GaussianBlur(30))
    g2 = Image.new('RGBA', (W, 920), (0, 0, 0, 0))
    ImageDraw.Draw(g2).rounded_rectangle((x, y + 18, x + vw, y + vh + 18), radius=36, fill=(0, 0, 0, 170))
    g2 = g2.filter(ImageFilter.GaussianBlur(24))
    glow = Image.alpha_composite(g1, g2)
    SC[key] = dict(vw=vw, vh=vh, fn=fn, mask=mask, ring=ring, glow=glow, x=x, y=y)

add_scene('A', 960, 520, content_A)
add_scene('B', 620, 845, kb('B', (0, 0, 474, 646), (23.7, 32.3, 450.3, 613.7), 620, 845, 0.0, 1.0))
add_scene('C', 960, 468, kb('C', (0, 0, 560, 273), (0, 45, 420, 249.8), 960, 468, 0.12, 1.0))
add_scene('D', 560, 500, kb('D', (0, 0, 92, 82), (4.6, 4.1, 87.4, 77.9), 560, 500, 0.0, 1.0))
add_scene('E', 860, 692, kb('E', (0, 0, 466, 378), (80, 45.3, 410, 310.7), 860, 692, 0.22, 0.85))
add_scene('F', 960, 520, content_F)
add_scene('G', 960, 600, content_G)

def scene_layer(key, lt, dur, dy=0):
    sp = SC[key]
    content = sp['fn'](lt, dur)
    layer = sp['glow'].copy()
    layer.paste(content, (sp['x'], sp['y']), sp['mask'])
    layer.alpha_composite(sp['ring'], (sp['x'] - 4, sp['y'] - 4))
    return layer

def put(base, layer, pos, f=1.0):
    a = layer.getchannel('A')
    if f < 0.999:
        a = a.point(lambda v: int(v * f))
    base.paste(layer.convert('RGB'), pos, a)

STAGE_Y = 300
XF = 0.45
BG_PIL = BG_IMG

def frame(t):
    base = BG_PIL.copy()
    si = 0
    for i, s in enumerate(SCENES):
        if s['start'] <= t < s['end'] or i == len(SCENES) - 1:
            si = i
            if s['start'] <= t:
                break
    sc = SCENES[si]
    lt = t - sc['start']
    dur = sc['end'] - sc['start']
    lay = scene_layer(sc['key'], lt, dur)
    if si > 0 and lt < XF:
        pv = SCENES[si - 1]
        pdur = pv['end'] - pv['start']
        put(base, scene_layer(pv['key'], pdur, pdur), (0, STAGE_Y), 1.0)
        e = smooth(lt / XF)
        put(base, lay, (0, STAGE_Y + int((1 - e) * 18)), e)
    else:
        put(base, lay, (0, STAGE_Y), 1.0)
    # lower-third
    for sg in LT_SEGS:
        if sg['start'] <= t <= sg['end']:
            a_in = smooth((t - sg['start']) / 0.35)
            a_out = 1 - smooth((t - (sg['end'] - 0.25)) / 0.25)
            a = min(a_in, a_out)
            if a > 0.01:
                im = lt_img(sg['label'])
                put(base, im, (70 - int((1 - a_in) * 34), 1228), a)
            break
    for sg in CHIP_SEGS:
        if sg['start'] <= t <= sg['end']:
            a = min(smooth((t - sg['start']) / 0.3), 1 - smooth((t - (sg['end'] - 0.2)) / 0.2))
            if a > 0.01:
                im = chip_img(sg['label'])
                put(base, im, ((W - im.width) // 2, 250 + int((1 - a) * 10)), a)
            break
    # captions
    for gid, g in enumerate(GROUPS):
        if g['gs'] <= t < g['ge']:
            active = -1
            for k, w in enumerate(g['flat']):
                if w[1] - 0.02 <= t:
                    active = k
            a = min(smooth((t - g['gs']) / 0.14), 1 - smooth((t - (g['ge'] - 0.1)) / 0.1))
            if a > 0.01:
                im = cap_img(gid, active)
                put(base, im, (0, 1332 + int((1 - smooth((t - g['gs']) / 0.14)) * 14)), a)
            break
    if t > TOTAL - 0.5:
        e = smooth((t - (TOTAL - 0.5)) / 0.5)
        base = Image.blend(base, BG_PIL, e)
    return base

if __name__ == '__main__':
    mode = sys.argv[1]
    if mode == 'dbg':
        for ts in sys.argv[2:]:
            t = float(ts)
            im = frame(t).resize((540, 960), Image.LANCZOS)
            im.save(f'dbg_{ts}.png')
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
            os.rename(out + '.part.mp4', out)
            print('done', out)
        else:
            print('ffmpeg failed', rc)
