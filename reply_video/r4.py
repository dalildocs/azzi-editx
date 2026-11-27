import cv2, numpy as np, subprocess, sys, json, math
import r3 as R
from PIL import Image, ImageDraw
W, H, FPS = 1080, 1920, 30
D = R.D; F = R.F; SEGS = R.SEGS; TOTAL = R.TOTAL
SY = 380            # square stage top
BANDS = {'me': (1110, 1440), 'box': (1262, 1500)}

CAP = {
 0: [(31.0,34.0,"Engineer sahab ke sath masla ye hai ke unhon ne dawe bohat bade kiye hain",['dawe']),
     (34.0,37.3,"Log jo unki video chala rahe hain, pehle ye chala ke dekho ye bechara khamosh ho gaya",['khamosh']),
     (37.3,39.8,"Aage video aayi ke Arabi mein mujh se bara Arabi-dan duniya mein koi nahi",['Arabi']),
     (39.8,45.0,"Ye bari ghalat baatein hain, dawa utna hi karo jitne aap ho",['ghalat']),
     (45.0,49.2,"Dawe itne bade kiye hain ke log Arabi aap se seekhein",['Arabi']),
     (49.2,51.3,"Phir koi banda Arabi mein sawal pooch raha hai to aap gumsum baithe hue hain",['sawal']),
     (51.3,53.0,"To ye dawe karna hi ghalat hai",['ghalat']),
     (53.0,55.3,"Aur isko Allah ta'ala duniya mein saza dete hain jab insan bari bari baatein karta hai",['saza'])],
 1: [(10.7,13.0,"Abhi to maine aap ki class leni hai Mufti sahab",['class']),
     (13.0,17.5,"Aap ne ek live session ka katwa clip dekh kar jo kaha, us par main inshallah current affair banaunga",['live','clip']),
     (17.5,20.5,"Aaj to main sirf initial response de raha hoon",[]),
     (20.5,24.3,"Maine koshish ki thi ke aap ki ghaltiyan dar-guzar ki jayen, jo aap blunders karte hain",['blunders']),
     (24.3,26.6,"Aur mere upar chadh daurte hain, kabhi kehte hain Imam ko challenge karta tha",['challenge']),
     (26.6,29.1,"Iska jawab do ke wo kya waqia tha, aur tumhein kisi ne ghalat bataya",['jawab']),
     (29.1,31.3,"To phir tum apni awam ko moo dikhane ke qabil nahi hoge",['awam']),
     (31.3,33.7,"Mujhe umeed nahi thi ke aap is qism ki ghatiya harkat karenge",['harkat']),
     (33.7,39.9,"Aur bajaye iske ke aap is cheez ko quote karte, aap ne ek katwa clip dikhaya, live session ka",['katwa','clip']),
     (39.9,43.5,"Wohi Allah ka sher jo hai wo us ko keh raha hai ke nikal, wo gidar sawal kar ke bhaag gaya",['sawal']),
     (43.5,48.0,"Maine usse sab se pehle bula kar poochna tha ke sawal kya tha?",['sawal']),
     (49.3,52.6,"Koi aam banda bhi jisko thori si Arabi aati hai, wo samajhta hai ke is ka sawal kya tha",['Arabi','sawal']),
     (55.3,56.6,"Aur dekhein, is se agle din",[]),
     (56.6,58.0,"Ek Barelviyon ke maulvi se sawal hua",['sawal']),
     (58.0,60.0,"To usne kaha: camera band kar, live session band kar",['camera','band']),
     (60.1,61.8,"Aur kaha ye to koi Abu Jahl ki aulad lagta hai",['Abu','Jahl']),
     (61.8,62.7,"Jo sawal karne aa gaya hai",['sawal']),
     (62.7,64.0,"Kyunke Arabi to Abu Jahl ko bhi aati thi",['Arabi','Abu','Jahl'])],
 2: [(83.0,87.0,"Camera band kar, live session band kar",['Camera','band'])],
 3: [(94.7,96.3,"Aur unhon ne kaha ye to koi Abu Jahl ki aulad lagta hai",['Abu','Jahl']),
     (96.3,98.5,"Jo sawal karne aa gaya hai, kyunke Arabi to Abu Jahl ko bhi aati thi",['Arabi','Abu','Jahl']),
     (99.1,102.5,"Theek hai, ye farq dekha? Sher keh raha hai ke Arabi mein baat kar to bhaag gaya",['Arabi']),
     (103.0,107.0,"Aur tum logon ne wo clip kaat ke ye kiya tha, hamesha yahi hota hai jab bhi clip kaat'te ho",['clip']),
     (107.0,110.2,"...aur ghaibi madad aati hai, ghaibi madad aayi hai in Barelviyon ke maulvi ke zariye",['ghaibi','madad']),
     (111.6,113.0,"Jo aa ke ye harkat karte hain, theek hai?",['harkat']),
     (113.0,116.0,"Wo bhi aap ne dekh liya ke jo bhaagte hain, wo kehte hain: camera band kar, live band kar",['camera','band']),
     (122.7,128.0,"Inshallah Ta'ala, main ne purane saare udhaar utarne hain, aap be-fikar rahein",['udhaar'])],
}
STICK = [('Jahl','ABU JAHL?',(235,64,64),(255,255,255)), ('camera','CAMERA BAND!',(255,214,64),(20,20,20)),
         ('Camera','CAMERA BAND!',(255,214,64),(20,20,20)), ('ghaibi','GHAIB KI MADAD',(96,200,90),(20,20,20)),
         ('dawe','BADE DAWE!',(255,214,64),(20,20,20)), ('Arabi','ARABI SAWAL',(70,150,255),(255,255,255)),
         ('katwa','KATWA CLIP',(235,64,64),(255,255,255)), ('saza','SAZA!',(235,64,64),(255,255,255)),
         ('class','CLASS!',(255,214,64),(20,20,20)), ('udhaar','UDHAAR!',(96,200,90),(20,20,20)),
         ('blunders','BLUNDERS',(235,64,64),(255,255,255))]

# ---- chunks (final timeline) ----
def build_chunks():
    ch = {}
    for i, g in enumerate(SEGS):
        lst = []
        for (s, e, txt, hl) in CAP[i]:
            words = txt.split(' ')
            n = max(1, math.ceil(len(words) / 7))
            per = math.ceil(len(words) / n); parts = [words[k:k+per] for k in range(0, len(words), per)]
            wts = [sum(len(w) + 2 for w in p) for p in parts]; tot = sum(wts); a = s
            for p, wt in zip(parts, wts):
                b = a + (e - s) * wt / tot
                lst.append((g['t0'] + a - g['s'], g['t0'] + b - g['s'], ' '.join(p), hl)); a = b
        ch[i] = lst
    return ch
CH = build_chunks()

def build_stickers():
    out = []; last = -9
    for i in sorted(CH):
        for (a, b, txt, hl) in CH[i]:
            if a - last < 5.0: continue
            for key, lab, bg, fg in STICK:
                if key in txt.split(' ') or key in [w.strip('.,?!:;"\'') for w in txt.split(' ')]:
                    out.append((a + 0.05, lab, bg, fg)); last = a; break
    return out
STK = build_stickers()

# ---- grading ----
def lut_curve(gam, k):
    x = np.arange(256) / 255.0; g = x ** gam; y = 1 / (1 + np.exp(-k * (g - 0.5)))
    y0, y1 = 1 / (1 + np.exp(k * 0.5)), 1 / (1 + np.exp(-k * 0.5)); return np.clip((y - y0) / (y1 - y0) * 255, 0, 255).astype(np.uint8)
LUT = {'me': lut_curve(0.80, 4.6), 'opp': lut_curve(0.92, 3.2), 'ref': lut_curve(0.95, 3.0)}
SAT = {'me': 1.30, 'opp': 1.15, 'ref': 1.08}
def grade(f, kind):
    f = cv2.bilateralFilter(f, 5, 26, 4)
    f = cv2.LUT(f, LUT[kind])
    hsv = cv2.cvtColor(f, cv2.COLOR_BGR2HSV).astype(np.float32); hsv[..., 1] = np.clip(hsv[..., 1] * SAT[kind], 0, 255)
    f = cv2.cvtColor(hsv.astype(np.uint8), cv2.COLOR_HSV2BGR).astype(np.float32)
    if kind == 'me': f[..., 0] *= 0.96; f[..., 2] *= 1.05      # warm
    return np.clip(f, 0, 255).astype(np.uint8)

def sharpen(g, a=0.7):
    bl = cv2.GaussianBlur(g, (0, 0), 1.3); return cv2.addWeighted(g, 1 + a, bl, -a, 0)

def zoom_square(f, z, cx=388.0, cy=220.0):
    cs = 440.0 / z; cx = min(max(cx, cs / 2), 776 - cs / 2); s = 1080.0 / cs
    M = np.float32([[s, 0, -(cx - cs / 2) * s], [0, s, -(cy - cs / 2) * s]])
    return sharpen(cv2.warpAffine(f, M, (1080, 1080), flags=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REFLECT_101))

def bg_from(sq):
    s = cv2.resize(sq, (54, 96), interpolation=cv2.INTER_AREA); s = cv2.GaussianBlur(s, (0, 0), 2.2)
    return (cv2.resize(s, (W, H), interpolation=cv2.INTER_CUBIC).astype(np.float32) * 0.45).astype(np.uint8)

# feather mask for square stage
_m = np.ones((1080, 1), np.float32)
for k in range(70): _m[k] = (k / 70.0) ** 1.5; _m[1079 - k] = (k / 70.0) ** 1.5
MASK = np.repeat(_m, W, axis=1)[..., None]

def ease_out(x): x = min(max(x, 0), 1); return 1 - (1 - x) ** 3
def back(x):
    x = min(max(x, 0), 1); c1 = 1.9; c3 = c1 + 1; return 1 + c3 * (x - 1) ** 3 + c1 * (x - 1) ** 2

def paste(dst, img, x, y):
    h, w = img.shape[:2]; x0, y0 = max(0, x), max(0, y); x1, y1 = min(W, x + w), min(H, y + h)
    if x1 > x0 and y1 > y0: dst[y0:y1, x0:x1] = img[y0 - y:y1 - y, x0 - x:x1 - x]

WM = None
def watermark():
    global WM
    if WM is None: WM = R.glass_pill('Azzi Editx', F(104), 70, 26)
    return WM

def sticker_layer(lab, bg, fg):
    key = ('stk', lab)
    if key in R._cache: return R._cache[key]
    f = F(64); d = ImageDraw.Draw(Image.new('RGB', (4, 4))); tw = int(d.textlength(lab, font=f))
    w, h = tw + 80, 112
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0)); dd = ImageDraw.Draw(im)
    dd.rounded_rectangle((0, 0, w - 1, h - 1), 28, fill=bg + (255,), outline=(255, 255, 255, 255), width=5)
    dd.text((40, 14), lab, font=f, fill=fg + (255,))
    im = im.rotate(4, expand=True, resample=Image.BICUBIC); a = np.array(im); R._cache[key] = a; return a

def blend_scaled(dst, layer, cx, cy, sc, alpha):
    if sc <= 0.02: return
    h, w = layer.shape[:2]; nw, nh = max(2, int(w * sc)), max(2, int(h * sc))
    L = cv2.resize(layer, (nw, nh), interpolation=cv2.INTER_AREA if sc < 1 else cv2.INTER_LINEAR)
    R.blend(dst, L, int(cx - nw / 2), int(cy - nh / 2), alpha)

def seg_of(t):
    for i, g in enumerate(SEGS):
        if t < g['t1'] or i == len(SEGS) - 1: return i, g

def compose(f, frz, t, i, g):
    lt = t - g['t0']; k = g['k']; seglen = g['t1'] - g['t0']
    # caption chunk
    cur = None
    for (a, b, txt, hl) in CH[i]:
        if a <= t < b: cur = (a, b, txt, hl); break
    punch = 0.0
    if cur: punch = 0.035 * math.exp(-(t - cur[0]) * 8)
    if k == 'me':
        z = 1.0 + 0.06 * (lt / seglen) + punch
        sq = zoom_square(grade(f, 'me'), z)
        band = BANDS['me']
    else:
        z = 1.05 + 0.03 * (lt / seglen) + punch * 0.5
        sq = (zoom_square(frz, z, cy=290.0) * 0.62).astype(np.uint8)
        band = BANDS['box']
    canvas = bg_from(sq)
    reg = canvas[SY:SY + 1080].astype(np.float32); canvas[SY:SY + 1080] = (reg * (1 - MASK) + sq.astype(np.float32) * MASK).astype(np.uint8)
    # boxes for opp / ref
    if k != 'me':
        ease = ease_out(lt / 0.45)
        if k == 'opp': box = grade(f, 'opp')
        else: box = grade(f[60:330, 221:701], 'ref')
        bw, bh = 830, 467
        sc = 0.86 + 0.14 * ease
        w2, h2 = int(bw * sc), int(bh * sc)
        im = sharpen(cv2.resize(box, (w2, h2), interpolation=cv2.INTER_LANCZOS4), 0.6)
        cx, cy = 540, 1010 + int((1 - ease) * 60)
        x0, y0 = cx - w2 // 2, cy - h2 // 2
        sh = canvas[max(0, y0 - 6):y0 + h2 + 26, max(0, x0 - 6):x0 + w2 + 6]
        sh[:] = (sh * 0.55).astype(np.uint8)
        cv2.rectangle(canvas, (x0 - 7, y0 - 7), (x0 + w2 + 6, y0 + h2 + 6), (255, 255, 255), -1)
        paste(canvas, im, x0, y0)
        if lt > 0.3:
            nm = 'Mufti Tariq Masood' if k == 'opp' else 'Reference clip'
            R.blend(canvas, R.glass_pill(nm, F(30), 24, 9), x0, y0 - 66, alpha=min(1, (lt - 0.3) / 0.25))
    # caption band (blur + dark)
    y1, y2 = band; ah = y2 - y1
    region = canvas[y1:y2].copy(); bl = cv2.GaussianBlur(region, (0, 0), 16); bl = (bl.astype(np.float32) * 0.5)
    ramp = np.ones((ah, 1, 1), np.float32)
    for r_ in range(36): ramp[r_] = r_ / 36.0; ramp[ah - 1 - r_] = r_ / 36.0
    if cur or k == 'me' or True:
        # band only when a caption is showing
        if cur:
            canvas[y1:y2] = (region.astype(np.float32) * (1 - ramp) + bl * ramp).astype(np.uint8)
    if cur:
        a, b, txt, hl = cur; ca = ease_out((t - a) / 0.14); cb = min(1.0, (b - t) / 0.1)
        lines = R.wrap(txt, F(62), 900)
        layer = R.text_layer(lines, F(62), (255, 255, 255), stroke=7, hl=hl)
        top = int((y1 + y2) / 2 - layer.shape[0] / 2) - int((1 - ca) * 14)
        R.blend(canvas, layer, 0, top, alpha=min(ca, cb + 0.0))
    # stickers
    for (ts, lab, bgc, fgc) in STK:
        d_ = t - ts
        if 0 <= d_ < 1.5:
            L = sticker_layer(lab, bgc, fgc); sc = back(d_ / 0.28) * (1 if d_ < 1.25 else max(0, 1 - (d_ - 1.25) / 0.25))
            blend_scaled(canvas, L, 540 + (90 if int(ts) % 2 else -90), (band[0] - 100) if band == BANDS['me'] else 640, sc, 1.0)
    # hook (opening)
    if t < 3.6:
        al = 1.0 if t < 2.9 else max(0, 1 - (t - 2.9) / 0.7)
        sc = back(t / 0.35); shake = int(10 * math.sin(t * 60) * math.exp(-t * 6))
        hl_ = R.text_layer(['Mufti Tariq Masood', 'ne kya kaha?'], F(80), (255, 255, 255), stroke=9, hl=['kaha?'])
        blend_scaled(canvas, hl_, 540 + shake, 235, sc, al)
    # flash at cuts
    for g2 in SEGS:
        d_ = t - g2['t0']
        if 0 <= d_ < 0.22:
            canvas[:] = np.clip(canvas.astype(np.float32) * (1 - 0.5 * (1 - d_ / 0.22)) + 255 * 0.5 * (1 - d_ / 0.22), 0, 255).astype(np.uint8)
    # centre watermark (low opacity, fixed)
    wm = watermark(); R.blend(canvas, wm, (W - wm.shape[1]) // 2, 920 - wm.shape[0] // 2, alpha=0.2)
    return canvas

def events():
    ev = {'cuts': [g['t0'] for g in SEGS], 'stickers': [s[0] for s in STK], 'total': TOTAL}
    json.dump(ev, open(D + 'events.json', 'w')); print(ev)

def run(out, only=None, audio=None, crf='21'):
    frz = {}
    for i, g in enumerate(SEGS):
        if g['frz'] is not None: frz[i] = grade(cv2.imread(D + 'frz%d.png' % i), 'me')
    if only is not None:
        for tt in only:
            i, g = seg_of(tt); lt = tt - g['t0']; f = R.seg_frame(i, lt) if False else cv2.imread(D + 'frame_tmp.png')
            cap = cv2.VideoCapture(D + f'seg{i}.mkv'); cap.set(cv2.CAP_PROP_POS_FRAMES, int(lt * 30)); ok, f = cap.read(); cap.release()
            cv2.imwrite(D + f'd4_{tt}.png', compose(f, frz.get(i), tt, i, g))
        return
    cmd = ['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-']
    if audio: cmd += ['-i', audio]
    cmd += ['-vf', 'scale=1440:2560:flags=lanczos,unsharp=5:5:0.5:5:5:0.0', '-c:v', 'libx264', '-crf', crf, '-preset', 'fast', '-pix_fmt', 'yuv420p', '-r', str(FPS)]
    if audio: cmd += ['-map', '0:v', '-map', '1:a', '-af', 'volume=0.88', '-c:a', 'aac', '-b:a', '192k', '-shortest']
    cmd += ['-movflags', '+faststart', out]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    n = int(round(TOTAL * FPS)); cur_i = -1; cap = None; last = None
    for n_ in range(n):
        t = n_ / FPS; i, g = seg_of(t)
        if i != cur_i: cur_i = i; cap = cv2.VideoCapture(D + f'seg{i}.mkv')
        ok, fr = cap.read()
        if ok: last = fr
        p.stdin.write(compose(last, frz.get(i), t, i, g).tobytes())
        if n_ % 300 == 0: print(n_, n, flush=True)
    p.stdin.close(); p.wait()

if __name__ == '__main__':
    m = sys.argv[1]
    if m == 'events': events()
    elif m == 'dbg': run(None, [float(x) for x in sys.argv[2:]])
    else: run(sys.argv[2], audio=sys.argv[3])
