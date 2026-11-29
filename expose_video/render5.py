"""v5 renderer: hook -> opponent clip (own sound) -> voiceover with picture/page-zoom beats.
Usage:  python3 render5.py dbg T1 T2 ...      -> d5_<t>.png debug stills
        python3 render5.py events             -> events.json (for sfx)
        python3 render5.py full silent.mp4    -> full video (no audio) 1440x2560
Work dir (V) must contain: oppAB.mp4 (cropped+cut clip, CFR30) and pics/*.jpeg
"""
import sys, os, math, json, subprocess
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE + '/../reply_video')
import cv2, numpy as np
import r3 as R
import r4 as R4
import icons5 as IC
from PIL import Image, ImageDraw

W, H, FPS = 1080, 1920, 30
V = os.environ.get('V5', os.getcwd()) + '/'
F = R.F
SY = 330                      # stage (1:1) top
BAND = (1450, 1720)           # caption band, below the stage (below faces)
INS, CL = 3.2, 18.0           # clip inserted at T=3.2 for 18 s
SH = CL
VO_DUR = 93.66
TOTAL = VO_DUR + SH
def T(v): return v if v < INS else v + SH

# ---------------- captions ----------------
VOCAP = [
 (0.0, 2.8, "Pehle to Barelvi firqe ke is molvi ki video dekhein", ['video']),
 (3.5, 6.54, "Aap ne dekha hoga, aksar ye ek zaeef riwayat pesh karte hain", ['zaeef']),
 (6.54, 9.8, "Aur jab inke paas koi jawab nahi hota to ek baat kehna shuru kar dete hain", ['jawab']),
 (10.16, 13.86, "Dekhein, is Ibn Masood wali riwayat ko Imam Tirmizi ne khud hasan kaha hai", ['hasan']),
 (14.34, 18.46, "To jab Imam Tirmizi keh rahe hain hadees hasan hai, to kisi ko aitraz ka haq nahi", ['hasan', 'aitraz']),
 (19.34, 22.5, "Ab in maulana sahab ne to apna ghar chalana hai, chande wagaira ikatthe karne", ['chande']),
 (22.5, 24.6, "Research karna inka kaam nahi hai", ['Research']),
 (24.6, 32.3, "To sab se pehle inke firqe ke bani Ahmed Raza Barelvi ne kai jagah apni kitab Fatawa Razviya mein Imam Tirmizi ke hasan ke bare mein likha", ['Fatawa', 'Razviya']),
 (32.3, 40.06, "Lekin ek hawala inka rakhte hain aap ke samne, phir ek Hanafi ulama ka hawala, aur phir ek bonus hawala bhi dete hain", ['hawala', 'bonus']),
 (40.06, 48.06, "Fatawa Razviya jild 27, safa number 41, likhte hain: Imam Tirmizi tasheeh aur tahseen mein mutasahil hain", ['41', 'mutasahil']),
 (48.06, 51.06, "Yaani wo sahih ya hasan kehne mein narmi karte the", ['narmi']),
 (51.06, 59.06, "Ek aur hawala, ek bohat bare Hanafi aalim Imam Zaili apni kitab Nasbur Raya, jild 2, safa number 218 par likhte hain", ['218']),
 (59.06, 65.06, "Imam Tirmizi ne apni kitab mein kitni hi mauzu hadeeson aur kamzor sanadon ko bhi hasan qarar diya hai", ['mauzu', 'kamzor']),
 (65.06, 70.06, "Aur Imam Zahabi apni kitab Mizan-ul-Itidal, safa number 416 par likhte hain", ['416']),
 (70.06, 73.06, "Imam Tirmizi ne is riwayat ko hasan qarar diya hai", ['hasan']),
 (73.06, 78.86, "Jis riwayat mein teen kamzoriyan thin, is liye Imam Tirmizi ke hasan se dhoka na khayen", ['teen', 'dhoka']),
 (78.86, 84.1, "Aur bhi kafi hawale hain, wo inshallah jis din maulana sahab hamare sath", ['hawale']),
 (84.1, 88.98, "Live YouTube par baat karenge, umeed karte hain ab ye molvi sahab", ['Live', 'YouTube']),
 (88.98, 93.46, "Jhoot bolna aur baatein ghumana chhod denge. Allah hidayat de aur humein bhi", ['Jhoot']),
]
# clip captions (clip time = T-3.2); only spans where both ASR runs agreed. Middle spans stay uncaptioned.
CLIPCAP = [
 (0.0, 3.7, "Imam Tirmizi kya keh rahe hain? Hadees-e-Ibn Masood, hadeesun hasan", ['hasan']),
 (14.0, 18.0, "Hadees-e-Ibn Masood, hadeesun hasan", ['hasan']),
]
def build_chunks():
    items = [(T(a), T(b), t, h) for a, b, t, h in VOCAP] + [(INS + a, INS + b, t, h) for a, b, t, h in CLIPCAP]
    out = []
    for s, e, txt, hl in items:
        words = txt.split(' '); n = max(1, math.ceil(len(words) / 6)); per = math.ceil(len(words) / n)
        parts = [words[k:k + per] for k in range(0, len(words), per)]
        wts = [sum(len(w) + 2 for w in p) for p in parts]; tot = sum(wts); a = s
        for p, wt in zip(parts, wts):
            b = a + (e - s) * wt / tot; out.append((a, b, ' '.join(p), hl)); a = b
    return sorted(out)
CH = build_chunks()

# stickers: (vo time, label, bg, fg); vo time <3.2 stays, clip ones given in T directly via 'T' flag
Y, G, RD, BL = (255, 214, 64), (96, 200, 90), (235, 64, 64), (70, 150, 255)
DK, WH = (20, 20, 20), (255, 255, 255)
STK_VO = [(0.5, 'VIDEO DEKHEIN', RD, WH), (10.6, 'JAMI TIRMIZI 257', G, DK),
          (29.0, 'FATAWA RAZVIYA', G, DK), (33.0, 'HAWALA 1', Y, DK), (35.6, 'HAWALA 2 (HANAFI)', BL, WH),
          (38.0, 'BONUS HAWALA', G, DK), (41.2, 'JILD 27 - SAFA 41', Y, DK), (55.0, 'NASBUR RAYA - SAFA 218', BL, WH),
          (71.0, 'MIZAN - SAFA 416', Y, DK)]
STK = [(T(a) + 0.05, l, b, f) for a, l, b, f in STK_VO]

# ---------------- scenes (vo time) ----------------
SCENES = [('portrait', 3.2, 4.5), ('zaeef', 4.5, 6.54), ('nojawab', 6.54, 9.9), ('hadith', 9.9, 14.3), ('hasan', 14.3, 19.0),
          ('chanda', 19.0, 22.5), ('research', 22.5, 24.6), ('shrine', 24.6, 28.0),
          ('cover:fatawa', 28.0, 35.3), ('cover:nasb', 35.3, 37.8), ('cover:mizan', 37.8, 40.06),
          ('page41', 40.06, 48.06), ('narm', 48.06, 51.06), ('cover:nasb', 51.06, 54.0), ('page218', 54.0, 62.4), ('chain', 62.4, 65.06),
          ('cover:mizan', 65.06, 70.06), ('page416', 70.06, 73.3), ('teen', 73.3, 76.1), ('dhoka', 76.1, 78.86),
          ('hawale', 78.86, 81.8), ('portrait', 81.8, 84.1), ('live', 84.1, 88.98), ('ghumana', 88.98, 91.6), ('share', 91.6, VO_DUR + 0.5)]
SC = [('hook', 0.0, INS), ('clip', INS, INS + CL)] + [(k, T(a), T(b)) for k, a, b in SCENES]
SC[-1] = (SC[-1][0], SC[-1][1], TOTAL + 1)
CUTS = [s[1] for s in SC[1:]] + [INS + 11.0]

PICS = {'portrait': 'mufti hassan raza yaldram oppnet person.jpeg', 'shrine': 'barelvi founder ahmed raza.jpeg',
        'cover:fatawa': 'fatawa rizvya.jpeg', 'cover:nasb': 'Nasb ur raiya.jpeg', 'cover:mizan': 'meezan ut tidal.jpeg',
        'page41': 'fatawa rizvya pg 41.jpeg', 'hadith': 'hadees ibn masood tirmzi 257.jpeg', 'page218': 'Nasb ur raiya pg 218.jpeg', 'page416': 'mezaan ut tidal pg 416.jpeg'}
HANDS = {'page41': [(624, 304, 64, 65)], 'page218': [(8, 282, 64, 47), (526, 622, 62, 46)], 'page416': [(504, 704, 76, 57)], 'hadith': [(706, 435, 0, 50, 50)]}

def ease_out(x): return R4.ease_out(x)
def smooth(x): x = min(max(x, 0.0), 1.0); return x * x * (3 - 2 * x)

# ---------------- image prep ----------------
_img = {}
def pic(key):
    if key in _img: return _img[key]
    im = cv2.imread(V + 'pics/' + PICS[key])
    if key == 'portrait':
        rows = np.where(im.mean(axis=(1, 2)) > 28)[0]; im = im[:rows.max() + 1]
    im = cv2.resize(im, None, fx=2, fy=2, interpolation=cv2.INTER_LANCZOS4)
    im = R4.sharpen(im, 0.6)
    im = R4.grade(im, 'ref' if key.startswith(('cover',)) else 'me') if not key.startswith('page') and key != 'hadith' else im
    h, w = im.shape[:2]
    # blurred cover background (stage size)
    s = max(1080 / w, 1080 / h); b = cv2.resize(im, (int(w * s) + 1, int(h * s) + 1), interpolation=cv2.INTER_AREA)
    y0 = (b.shape[0] - 1080) // 2; x0 = (b.shape[1] - 1080) // 2
    b = cv2.GaussianBlur(b[y0:y0 + 1080, x0:x0 + 1080], (0, 0), 30)
    bg = (b.astype(np.float32) * 0.5).astype(np.uint8)
    _img[key] = (im, bg); return _img[key]

def warp_pic(key, cx, cy, ws, bar=None):
    """camera window (cx,cy,ws) in 2x image coords; bar = (hand_index, progress) highlight."""
    im, bg = pic(key); h, w = im.shape[:2]
    if bar is not None:
        hi, p = bar
        hd = HANDS[key][hi]; hx, hy, hw, hh = [v * 2 for v in hd[:4]]
        ly = hy + hh // 2; bh = hd[4] * 2 if len(hd) > 4 else 34
        right = hx > w / 2
        if right: x1 = hx - 6; x0 = int(x1 - (x1 - int(0.05 * w)) * p)
        else: x0 = hx + hw + 6; x1 = int(x0 + (int(0.95 * w) - x0) * p)
        if x1 > x0:
            im = im.copy(); r = im[ly - bh // 2:ly + bh // 2, x0:x1].astype(np.float32)
            r = r * 0.55 + np.array([0, 215, 255], np.float32) * 0.45
            im[ly - bh // 2:ly + bh // 2, x0:x1] = r.astype(np.uint8)
    s = 1080.0 / ws
    M = np.float32([[s, 0, 540 - cx * s], [0, s, 540 - cy * s]])
    out = cv2.warpAffine(im, M, (1080, 1080), flags=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0))
    mask = cv2.warpAffine(np.full((h, w), 255, np.uint8), M, (1080, 1080), flags=cv2.INTER_LINEAR, borderValue=0)
    m3 = (mask.astype(np.float32) / 255.0)[..., None]
    canvas = (bg.astype(np.float32) * (1 - m3) + out.astype(np.float32) * m3)
    # white border + soft shadow around the picture
    k = np.ones((13, 13), np.uint8); dil = cv2.dilate(mask, k); edge = ((dil > 0) & (mask < 255)).astype(np.float32)[..., None]
    canvas = canvas * (1 - edge) + 255 * edge
    sh = cv2.GaussianBlur(dil, (0, 0), 18).astype(np.float32)[..., None] / 255.0
    canvas = np.where(m3 + edge > 0.5, canvas, canvas * (1 - 0.35 * sh))
    return R4.sharpen(np.clip(canvas, 0, 255).astype(np.uint8), 0.35)

def keyframes(kfs, lt):
    """kfs: [(t, cx, cy, ws)] smooth interpolation"""
    if lt <= kfs[0][0]: return kfs[0][1:]
    for a, b in zip(kfs, kfs[1:]):
        if lt <= b[0]:
            p = smooth((lt - a[0]) / (b[0] - a[0])); return tuple(a[i] + (b[i] - a[i]) * p for i in (1, 2, 3))
    return kfs[-1][1:]

def pic_stage(kind, lt, dur):
    im, _ = pic(kind); h, w = im.shape[:2]
    fit = max(h, w) * 1.07
    if kind.startswith('page') or kind == 'hadith':
        hs = HANDS[kind]; zt0, zt1, bt = {'page41': (0.8, 1.9, 2.4), 'page416': (0.3, 1.1, 1.5), 'hadith': (0.5, 1.4, 1.8)}.get(kind, (0.8, 1.9, 2.4))
        if kind == 'page218':
            c1y, c2y = (hs[0][1] + hs[0][3] / 2) * 2, (hs[1][1] + hs[1][3] / 2) * 2; ws = 0.90 * w; x1, x2 = 0.46 * w, 0.54 * w
            sw = 59.6 - 54.0  # phase1 length (vo)
            kf = [(0, w / 2, h / 2, fit), (0.9, w / 2, h / 2, fit * 0.97), (1.9, x1, c1y, ws), (sw, x1, c1y, ws * 0.97),
                  (sw + 1.0, x2, c2y, ws * 0.97), (dur, x2, c2y, ws * 0.93)]
            bars = [(2.3, 0, lt - 2.3), (sw + 1.4, 1, lt - sw - 1.4)]
        else:
            cy = (hs[0][1] + hs[0][3] / 2) * 2; ws = 0.90 * w; xx = 0.54 * w
            if kind == 'hadith': ws = 1.0 * w; xx = 0.5 * w
            kf = [(0, w / 2, h / 2, fit), (zt0, w / 2, h / 2, fit * 0.97), (zt1, xx, cy, ws), (dur, xx, cy, ws * 0.95)]
            bars = [(bt, 0, lt - bt)]
        bar = None
        for st, hi, el in bars:
            if el >= 0: bar = (hi, smooth(el / 0.9))
        cx, cy2, ws2 = keyframes(kf, lt)
        return warp_pic(kind, cx, cy2, ws2, bar)
    # covers / portraits / shrine: pop in then slow push
    pop = ease_out(lt / 0.4); ws = fit * (1.35 - 0.25 * pop) * (1 - 0.06 * min(1, lt / dur))
    if kind in ('portrait',): ws = fit * (1.30 - 0.22 * pop) * (1 - 0.08 * min(1, lt / dur))
    return warp_pic(kind, w / 2, h / 2, ws)

# ---------------- clip ----------------
def clip_stage(frame, z, cx=783.0, cy=359.0):
    f = R4.grade(frame, 'opp'); cs = 718.0 / z; s = 1080.0 / cs
    cx = min(max(cx, 424 + cs / 2 - 0), 1216 - cs / 2) if False else cx
    M = np.float32([[s, 0, 540 - cx * s], [0, s, 540 - cy * s]])
    out = cv2.warpAffine(f, M, (1080, 1080), flags=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REFLECT_101)
    return R4.sharpen(out, 0.7)

class Clip:
    def __init__(self):
        c = cv2.VideoCapture(V + 'oppAB.mp4'); self.f = []
        while True:
            ok, fr = c.read()
            if not ok: break
            self.f.append(fr)
        c.release(); print('clip frames', len(self.f))
    def at(self, lt): return self.f[min(len(self.f) - 1, max(0, int(lt * FPS)))]
CLIP = None

# ---------------- compose ----------------
ICONS = {'zaeef': IC.scene_zaeef, 'nojawab': IC.scene_nojawab, 'hasan': IC.scene_hasan, 'chanda': IC.scene_chanda,
         'research': IC.scene_research, 'narm': IC.scene_narm, 'chain': IC.scene_chain, 'teen': IC.scene_teen,
         'dhoka': IC.scene_dhoka, 'live': IC.scene_live, 'ghumana': IC.scene_ghumana, 'share': IC.scene_share}
_cov = []
def hawale_covers():
    if not _cov:
        for k in ('cover:fatawa', 'cover:nasb', 'cover:mizan'):
            _cov.append(cv2.imread(V + 'pics/' + PICS[k]))
        _cov.append(cv2.imread(V + 'pics/' + PICS['hadith']))
    return _cov

def scene_of(t):
    for s in SC:
        if t < s[2]: return s
    return SC[-1]

def compose(t):
    global CLIP
    kind, t0, t1 = scene_of(t); lt = t - t0; dur = t1 - t0
    cur = None
    for (a, b, txt, hl) in CH:
        if a <= t < b: cur = (a, b, txt, hl); break
    punch = 0.03 * math.exp(-(t - cur[0]) * 8) if cur else 0.0
    if kind == 'hook':
        sq = (clip_stage(CLIP.at(0), 1.0 + 0.04 * lt / dur) * 0.82).astype(np.uint8)
    elif kind == 'clip':
        sq = clip_stage(CLIP.at(lt), 1.0 + 0.07 * lt / dur + punch)
    elif kind == 'clipface':
        sq = (clip_stage(CLIP.at(CL - 0.4), 1.02 + 0.06 * lt / dur + punch) * 0.8).astype(np.uint8)
    elif kind in ICONS:
        sq = ICONS[kind](lt, dur)
    elif kind == 'hawale':
        sq = IC.scene_hawale(lt, dur, hawale_covers())
    else:
        sq = pic_stage(kind, lt, dur)
    canvas = R4.bg_from(sq)
    mk = R4.MASK
    reg = canvas[SY:SY + 1080].astype(np.float32); canvas[SY:SY + 1080] = (reg * (1 - mk) + sq.astype(np.float32) * mk).astype(np.uint8)
    # caption band
    y1, y2 = BAND; ah = y2 - y1
    if cur:
        region = canvas[y1:y2].copy(); bl = cv2.GaussianBlur(region, (0, 0), 16).astype(np.float32) * 0.5
        ramp = np.ones((ah, 1, 1), np.float32)
        for r_ in range(36): ramp[r_] = r_ / 36.0; ramp[ah - 1 - r_] = r_ / 36.0
        canvas[y1:y2] = (region.astype(np.float32) * (1 - ramp) + bl * ramp).astype(np.uint8)
        a, b, txt, hl = cur; ca = ease_out((t - a) / 0.14); cb = min(1.0, (b - t) / 0.1)
        lines = R.wrap(txt, F(62), 980); layer = R.text_layer(lines, F(62), (255, 255, 255), stroke=7, hl=hl)
        top = int((y1 + y2) / 2 - layer.shape[0] / 2) - int((1 - ca) * 14)
        R.blend(canvas, layer, 0, top, alpha=min(ca, cb))
    # stickers (bottom of stage, off faces)
    for (ts, lab, bgc, fgc) in STK:
        d_ = t - ts
        if 0 <= d_ < 1.6:
            L = R4.sticker_layer(lab, bgc, fgc); sc = R4.back(d_ / 0.28) * (1 if d_ < 1.35 else max(0, 1 - (d_ - 1.35) / 0.25))
            R4.blend_scaled(canvas, L, 540, SY + 1080 - 105, sc, 1.0)
    # hook headline
    if t < INS:
        al = 1.0 if t < INS - 0.45 else max(0, (INS - t) / 0.45); sc = R4.back(t / 0.35)
        shake = int(10 * math.sin(t * 60) * math.exp(-t * 6))
        hk = R.text_layer(["Tirmizi ne 'hasan' kaha", "to bas? Hawale dekhein"], F(76), (255, 255, 255), stroke=9, hl=['hasan', 'bas'])
        R4.blend_scaled(canvas, hk, 540 + shake, 175, sc, al)
    # CTA at the end
    ct = T(85.5)
    if ct <= t < T(91.6):
        d_ = t - ct; sc = R4.back(d_ / 0.35) * (1 + 0.04 * math.sin(d_ * 6))
        L = R4.sticker_layer('SHARE KAREIN', Y, DK); R4.blend_scaled(canvas, L, 540, 175, sc, 1.0)
    # flash at cuts
    for c in CUTS:
        d_ = t - c
        if 0 <= d_ < 0.2:
            k = 1 - d_ / 0.2; canvas = np.clip(canvas.astype(np.float32) * (1 - 0.45 * k) + 255 * 0.45 * k, 0, 255).astype(np.uint8)
    wm = R4.watermark(); R.blend(canvas, wm, (W - wm.shape[1]) // 2, 920 - wm.shape[0] // 2, alpha=0.2)
    return canvas

def events():
    ev = {'cuts': CUTS, 'stickers': [s[0] for s in STK], 'total': TOTAL, 'clip': [INS, INS + CL]}
    json.dump(ev, open(V + 'events.json', 'w')); print(ev)

def full(out):
    n = int(round(TOTAL * FPS))
    cmd = ['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
           '-vf', 'scale=1440:2560:flags=lanczos,unsharp=5:5:0.5:5:5:0.0', '-c:v', 'libx264', '-crf', '16', '-preset', 'fast',
           '-pix_fmt', 'yuv420p', '-r', str(FPS), out]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for i in range(n):
        p.stdin.write(compose(i / FPS).tobytes())
        if i % 300 == 0: print(i, n, flush=True)
    p.stdin.close(); p.wait()

if __name__ == '__main__':
    m = sys.argv[1]
    if m == 'events': events()
    else:
        CLIP = Clip()
        if m == 'dbg':
            for tt in sys.argv[2:]: cv2.imwrite(V + f'd5_{tt}.png', compose(float(tt)))
        else: full(sys.argv[2])
