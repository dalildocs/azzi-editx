import cv2, numpy as np, subprocess, sys, math
from PIL import Image, ImageDraw, ImageFont, ImageFilter
W, H, FPS = 1080, 1920, 30
import os
D = os.path.dirname(os.path.abspath(__file__)) + '/'
FB = '/usr/share/fonts/truetype/google-fonts/Poppins-Bold.ttf'
def F(s): return ImageFont.truetype(FB, s)

# ---- segments: (kind, src, src_start, src_end) ----
SEGS = [
 dict(k='opp', src='opp.mp4', s=31.0, e=55.3, label='MUFTI TARIQ MASOOD KA CLIP', hook=['Mufti Tariq Masood', 'ne kya kaha?'], frz=1),
 dict(k='me',  src='my.mp4',  s=10.7, e=64.0, label='ENGINEER KA JAWAB', hook=['Engineer ka', 'jawab'], frz=None),
 dict(k='ref', src='my.mp4',  s=64.6, e=94.6, label='REFERENCE CLIP', hook=['Reference clip', '(Muslim Today)'], frz=1),
 dict(k='me',  src='my.mp4',  s=94.6, e=128.0, label='ENGINEER KA JAWAB', hook=['Jawab jari', ''], frz=None),
]
t = 0.0
for g in SEGS:
    g['t0'] = t; t += g['e'] - g['s']; g['t1'] = t
TOTAL = t

# ---- captions in SOURCE time of each segment's file: (start,end,text,[highlight words]) ----
CAP = {
 0: [(31.0,34.0,"Engineer sahab ke sath masla ye hai ke unhon ne dawe bohat bade kiye hain",['dawe']),
     (34.0,37.3,"Log jo unki video chala rahe hain, pehle ye chala ke dekho ye bechara khamosh ho gaya",['khamosh']),
     (37.3,39.8,"Aage video aayi ke Arabi mein mujh se bara Arabi-dan duniya mein koi nahi",['Arabi']),
     (39.8,45.0,"Ye bari ghalat baatein hain, dawa utna hi karo jitne aap ho",['ghalat']),
     (45.0,49.2,"Dawa itna bara ke log Arabi aap se seekhein",['Arabi']),
     (49.2,51.3,"Phir koi Arabi mein sawal pooch le to aap ghabra jate hain",['sawal']),
     (51.3,53.0,"To ye dawe karna hi ghalat hai",['ghalat']),
     (53.0,55.3,"Aur isko Allah ta'ala duniya mein saza dete hain jab insan bari bari baatein karta hai",['saza'])],
 1: [(10.7,13.0,"Abhi to maine aap ki class leni hai Mufti sahab",['class']),
     (13.0,17.5,"Aap ne ek live session ka katwa clip dekh kar jo kaha, us par main inshallah current affair banaunga",['live','clip']),
     (17.5,24.3,"Maine koshish ki thi ke aap ki ghaltiyan nazar-andaz kar dun, jo aap kisi maulvi ka clip dekh kar karte hain",['clip']),
     (24.3,26.6,"Aur mere peechhe daurte hain, kabhi kehte hain Imam-e-Kaaba ko challenge karta tha",['Imam-e-Kaaba']),
     (26.6,29.1,"Iska jawab do ke wo kya waqia tha, aur tumhein kisi ne ghalat bataya",['jawab']),
     (29.1,31.3,"To phir tum apni awam ko moo dikhane ke qabil nahi hoge",['awam']),
     (31.3,33.7,"Mujhe umeed nahi thi ke aap is qism ki ghatiya harkat karenge",['harkat']),
     (33.7,39.9,"Aur bajaye iske ke aap is cheez ko quote karte, aap ne ek katwa clip dikhaya, live session ka",['katwa','clip']),
     (39.9,43.5,"Bhai, Allah ka sher jo hai wo keh raha hai ke wo sawal kar ke bhaag gaya hai",['sawal']),
     (49.3,52.6,"Koi aam banda bhi jisko thori si Arabi aati hai, wo samajhta hai ke is ka sawal kya tha",['Arabi','sawal']),
     (55.3,56.6,"Aur dekhein, is se agle din",[]),
     (56.6,58.0,"Ek Barelviyon ke maulvi se sawal hua",['sawal']),
     (58.0,60.0,"To unhon ne kaha: camera band karo, live band karo",['camera','band']),
     (60.1,61.8,"Aur kaha ye to koi Abu Jahl ki aulad lagta hai",['Abu','Jahl']),
     (61.8,62.7,"Jo sawal karne aa gaya hai",['sawal']),
     (62.7,64.0,"Kya Arabi to Abu Jahl ko bhi aati thi?",['Arabi','Abu','Jahl'])],
 2: [],
 3: [(94.7,96.3,"Aur unhon ne kaha ye to koi Abu Jahl ki aulad lagta hai",['Abu','Jahl']),
     (96.3,98.5,"Jo sawal karne aa gaya hai, kya Arabi to Abu Jahl ko bhi aati thi?",['Arabi','Abu','Jahl']),
     (99.1,102.5,"Theek hai, ye farq dekha? Sher keh raha hai ke Arabi mein baat kar to bhaag gaya",['Arabi']),
     (107.0,110.2,"...aur ghaibi madad aati hai, ghaibi madad aayi hai in Barelviyon ke maulvi ke zariye",['ghaibi','madad']),
     (112.9,116.0,"Wo bhi aap ne dekh liya ke jo bhaagte hain, wo kehte hain: camera band kar, live band kar",['camera','band']),
     (125.8,128.0,"Inshallah Ta'ala",[])],
}
YEL = (255, 214, 64)

# ---------- helpers ----------
_cache = {}
def text_layer(lines, font, fill, stroke=6, sc=(0,0,0), w=W, pad=14, lh=1.18, hl=None, align='c'):
    key = ('t', tuple(lines), font.size, fill, stroke, w, tuple(hl or ()))
    if key in _cache: return _cache[key]
    lhpx = int(font.size * lh)
    im = Image.new('RGBA', (w, lhpx * len(lines) + pad * 2), (0,0,0,0)); d = ImageDraw.Draw(im)
    for i, ln in enumerate(lines):
        words = ln.split(' '); sp = d.textlength(' ', font=font)
        tw = sum(d.textlength(x, font=font) for x in words) + sp * (len(words)-1)
        x = (w - tw) / 2 if align == 'c' else pad; y = pad + i * lhpx
        for wd in words:
            clean = wd.strip('.,?!:;"\'()…')
            col = YEL if (hl and clean in hl) else fill
            d.text((x, y), wd, font=font, fill=col, stroke_width=stroke, stroke_fill=sc)
            x += d.textlength(wd, font=font) + sp
    arr = np.array(im); _cache[key] = arr; return arr

def wrap(text, font, maxw):
    d = ImageDraw.Draw(Image.new('RGB', (4, 4))); out = []; cur = ''
    for wd in text.split(' '):
        tst = (cur + ' ' + wd).strip()
        if d.textlength(tst, font=font) <= maxw: cur = tst
        else: out.append(cur); cur = wd
    out.append(cur); return out

def blend(dst, layer, x, y, alpha=1.0):
    h, w = layer.shape[:2]
    x0, y0 = max(0, x), max(0, y); x1, y1 = min(W, x+w), min(H, y+h)
    if x1 <= x0 or y1 <= y0: return
    L = layer[y0-y:y1-y, x0-x:x1-x]; a = (L[..., 3:4].astype(np.float32) / 255.0) * alpha
    reg = dst[y0:y1, x0:x1].astype(np.float32)
    dst[y0:y1, x0:x1] = (reg * (1 - a) + L[..., 2::-1].astype(np.float32) * a)[..., ::-1].astype(np.uint8) if False else (reg * (1 - a) + L[..., [2,1,0]].astype(np.float32) * a).astype(np.uint8)

def rrect_layer(w, h, r, fill, outline=None, ow=0):
    im = Image.new('RGBA', (w, h), (0,0,0,0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, w-1, h-1), r, fill=fill, outline=outline, width=ow); return np.array(im)

def glass_pill(text, font, padx=34, pady=16):
    key = ('g', text, font.size)
    if key in _cache: return _cache[key]
    d = ImageDraw.Draw(Image.new('RGB', (4, 4))); tw = int(d.textlength(text, font=font))
    w, h = tw + padx*2, font.size + pady*2 + 6
    im = Image.new('RGBA', (w, h), (0,0,0,0)); dd = ImageDraw.Draw(im)
    dd.rounded_rectangle((0, 0, w-1, h-1), h//2, fill=(255,255,255,70), outline=(255,255,255,170), width=2)
    dd.rounded_rectangle((6, 4, w-7, h//2), h//4, fill=(255,255,255,40))
    dd.text((padx, pady-2), text, font=font, fill=(255,255,255,255))
    a = np.array(im); _cache[key] = a; return a

def enhance(f):
    hsv = cv2.cvtColor(f, cv2.COLOR_BGR2HSV).astype(np.float32); hsv[..., 1] = np.clip(hsv[..., 1] * 1.12, 0, 255)
    f = cv2.cvtColor(hsv.astype(np.uint8), cv2.COLOR_HSV2BGR)
    f = cv2.convertScaleAbs(f, alpha=1.09, beta=5); return f

def up(f, w, h):
    g = cv2.resize(f, (w, h), interpolation=cv2.INTER_LANCZOS4)
    bl = cv2.GaussianBlur(g, (0, 0), 1.4); return cv2.addWeighted(g, 1.55, bl, -0.55, 0)

def bgfrom(f):
    c = f[:, 164:164+248]  # 9:16 centre crop of 776x440 -> 248x440
    s = cv2.resize(c, (54, 96), interpolation=cv2.INTER_AREA); s = cv2.GaussianBlur(s, (0, 0), 2)
    return (cv2.resize(s, (W, H), interpolation=cv2.INTER_CUBIC).astype(np.float32) * 0.42).astype(np.uint8)

def sq(f): return up(f[:, 168:168+440], 1080, 1080)   # 1:1 centre crop

# ---------- static decor ----------
def vignette():
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); d = np.sqrt(((xx - W/2) / (W/2))**2 + ((yy - H/2) / (H/2))**2)
    return np.clip(1 - 0.35 * d**2, 0.55, 1)[..., None]
VIG = vignette()
SHADOW = None

def get_reader(i):
    return cv2.VideoCapture(D + f'seg{i}.mkv')

def frame_at(src, tt):
    return enhance(cv2.imread(D + src))

def seg_frame(i, lt):
    cap = cv2.VideoCapture(D + f'seg{i}.mkv'); cap.set(cv2.CAP_PROP_POS_FRAMES, int(lt * 30)); ok, f = cap.read(); cap.release(); return enhance(f)

def seg_at(t):
    for i, g in enumerate(SEGS):
        if t < g['t1'] or i == len(SEGS) - 1: return i, g

def compose(f_main, frozen_bg, frozen_sq, t, i, g):
    lt = t - g['t0']; k = g['k']
    if k == 'me':
        canvas = bgfrom(f_main).copy()
    else:
        canvas = frozen_bg.copy()
    canvas = (canvas.astype(np.float32) * VIG).astype(np.uint8)
    ease = min(1.0, lt / 0.35); ease = 1 - (1 - ease)**3
    # stage
    if k == 'me':
        S = sq(f_main); y = 400
        canvas[y:y+1080, 0:W] = S
        cv2.rectangle(canvas, (0, y-2), (W-1, y+1081), (255,255,255), 2)
        # pulsing live dot
    else:
        canvas[400:400+1080] = (frozen_sq.astype(np.float32) * 0.62).astype(np.uint8)
        # pause icon
        cx, cy = 150, 500
        ov = canvas.copy(); cv2.circle(ov, (cx, cy), 46, (0,0,0), -1); canvas = cv2.addWeighted(ov, 0.55, canvas, 0.45, 0)
        cv2.rectangle(canvas, (cx-17, cy-20), (cx-7, cy+20), (255,255,255), -1); cv2.rectangle(canvas, (cx+7, cy-20), (cx+17, cy+20), (255,255,255), -1)
        bw, bh = 980, 556; bx, by = 50, 1060 + int((1 - ease) * 80)
        col = (64, 190, 255) if k == 'opp' else (96, 200, 90)  # BGR gold / green
        box = up(f_main, bw, bh)
        sh = np.zeros((bh + 60, bw + 60, 3), np.uint8)
        a = int(ease * 255)
        if by + bh + 4 < H:
            canvas[by-6:by+bh+6, bx-6:bx+bw+6] = col
            canvas[by:by+bh, bx:bx+bw] = box
        # LIVE tag on box
        tag = glass_pill('PLAYING', F(30), 26, 10)
        blend(canvas, tag, bx, by - 62)
    # top zone: glass brand (fixed), segment chip, hook headline
    blend(canvas, glass_pill('Azzi Editx', F(40)), 40, 60)
    ch = text_layer([g['label']], F(34), (255,255,255), stroke=0, w=W)
    a = min(1.0, lt / 0.3)
    chip_col = (255, 214, 64, 255) if k == 'opp' else ((96, 200, 90, 255) if k == 'ref' else (255, 80, 80, 255))
    pill = rrect_layer(700 if k != 'me' else 520, 62, 31, chip_col)
    d = Image.fromarray(pill); dd = ImageDraw.Draw(d); fnt = F(32)
    tw = dd.textlength(g['label'], font=fnt); dd.text(((d.width - tw) / 2, 10), g['label'], font=fnt, fill=(20,20,20,255))
    pill = np.array(d)
    blend(canvas, pill, (W - pill.shape[1]) // 2, 175 - int((1 - ease) * 30), alpha=a)
    hk = [x for x in g['hook'] if x]
    if lt < 3.2 or True:
        hl = text_layer(hk, F(68), (255,255,255), stroke=7, hl=None)
        blend(canvas, hl, 0, 252 if len(hk) == 2 else 290, alpha=1.0)
    # caption
    cur = None
    for (s, e, txt, hlw) in CAP[i]:
        st = g['s'] + lt
        if s <= st < e: cur = (s, e, txt, hlw); break
    if cur:
        s, e, txt, hlw = cur; st = g['s'] + lt
        ca = min(1.0, (st - s) / 0.15)
        lines = wrap(txt, F(60), 960)
        layer = text_layer(lines, F(60), (255,255,255), stroke=7, hl=hlw)
        top = (1650 if k != 'me' else 1510) + (0 if len(lines) >= 3 else 30)
        ov = rrect_layer(1000, layer.shape[0] + 10, 28, (0, 0, 0, 120))
        blend(canvas, ov, 40, top + 4, alpha=ca)
        blend(canvas, layer, 0, top - int((1 - ca) * 12), alpha=ca)
    # progress bar
    pw = int(W * t / TOTAL); canvas[H-26:H-14, :] = (canvas[H-26:H-14, :] * 0.4).astype(np.uint8); canvas[H-26:H-14, :pw] = (96, 200, 255)
    return canvas

def run(out, only=None):
    n = int(round(TOTAL * FPS))
    frz = {}
    for i, g in enumerate(SEGS):
        if g['frz'] is not None:
            f = frame_at('frz%d.png' % i, 0); frz[i] = (bgfrom(f), sq(f))
    if only is not None:
        for tt in only:
            i, g = seg_at(tt); lt = tt - g['t0']; ss = g['s'] + lt
            f = seg_frame(i, lt); fb = frz.get(i, (None, None))
            cv2.imwrite(D + f'd3_{tt}.png', compose(f, fb[0], fb[1], tt, i, g))
        return
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                          '-c:v', 'libx264', '-crf', '17', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', '-r', str(FPS), out], stdin=subprocess.PIPE)
    cur_i = -1; cap = None; last = None
    for n_ in range(n):
        t = n_ / FPS; i, g = seg_at(t)
        if i != cur_i:
            cur_i = i; cap = get_reader(i)
        ok, fr = cap.read()
        if ok: last = fr
        f = enhance(last); fb = frz.get(i, (None, None))
        p.stdin.write(compose(f, fb[0], fb[1], t, i, g).tobytes())
        if n_ % 300 == 0: print(n_, n, flush=True)
    p.stdin.close(); p.wait()

if __name__ == '__main__':
    print('TOTAL', TOTAL, [(g['t0'], g['t1']) for g in SEGS])
    if sys.argv[1] == 'dbg': run(None, [float(x) for x in sys.argv[2:]])
    else: run(sys.argv[2])
