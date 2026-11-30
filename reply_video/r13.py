#!/usr/bin/env python3
"""v13 expose reply: question -> molvi answer -> rewind -> friend says same thing.
Pure ffmpeg + numpy (no emoji). Usage: python3 r13.py WORKDIR CLIPDIR stage1|stage2|sfx|mux|dbg t1 t2..
CLIPDIR has c1..c4.mp4 (CFR 30fps cuts).  Output 1440x2560.
"""
import subprocess, sys, os, numpy as np, wave
from scipy.io import wavfile
W = sys.argv[1]; C = sys.argv[2]; cmd = sys.argv[3]
FONT = '/usr/share/fonts/truetype/google-fonts/Poppins-Bold.ttf'
OW, OH = 1440, 2560
D = 1.8   # processing-hang freeze on molvi's first frame
SX, SY, SS = 120, 520, 1200          # stage square
GRADE = "eq=contrast=1.08:saturation=1.22:brightness=0.02,curves=all='0/0 0.25/0.21 0.75/0.8 1/1',hqdn3d=1.5:1.5:4:4,unsharp=5:5:0.8,cas=0.55"

# segments: (name, clip, ss, dur, crop(w,h,x,y), bgcrop) ; out start computed
# c1/c2 are 1488/1536 wide screen recordings -> player area x238..1229,y208..764
PL = (991, 556, 238, 208)
SEGS = [
 ('c1a','c1',0.0,0.9,(556,556,460,208),PL),
 ('c1b','c1',0.9,5.1,(400,400,698,208),PL),
 ('frz','c2',0.0,D,(556,556,400,208),PL),
 ('c2a','c2',0.0,4.83,(556,556,400,208),PL),
 ('c2b','c2',4.83,1.17,(400,400,700,208),PL),
 ('rew','c2',4.5,1.5,(400,400,718,208),PL),     # reversed
 ('c3','c3',0.0,10.0,(576,576,0,0),(576,1024,0,0)),
 ('c4','c4',0.0,11.0,(360,360,285,400),(720,1280,0,0)),
]
TAIL = 1.5   # frozen last frame at end
def run(a):
    r = subprocess.run(a, capture_output=True, text=True)
    if r.returncode: print(r.stderr[-1500:]); sys.exit(1)

def seg_filter(crop, bgc, rev=False):
    w,h,x,y = crop; bw,bh,bx,by = bgc
    pre = 'reverse,' if rev else ''
    extra = ",hue=h=200:s=0.6,noise=alls=22:allf=t,eq=contrast=1.15" if rev else ''
    if bgc==(576,1024,0,0) and w==576: extra += ',eq=brightness=0.1:contrast=1.25'
    return (f"[0:v]{pre}split=2[a][b];"
            f"[a]crop={bw}:{bh}:{bx}:{by},scale={OW}:{OH}:force_original_aspect_ratio=increase,crop={OW}:{OH},boxblur=40:4,eq=brightness=-0.2:saturation=0.8[bg];"
            f"[b]crop={w}:{h}:{x}:{y},scale={SS}:{SS}:flags=lanczos,{GRADE}{extra}[st];"
            f"[bg][st]overlay={SX}:{SY},drawbox=x={SX-6}:y={SY-6}:w={SS+12}:h={SS+12}:color=white:t=6[v]")

def stage1():
    parts = []
    for i,(n,c,ss,d,crop,bgc) in enumerate(SEGS):
        out = f'{W}/s_{n}.mp4'
        rev = n == 'rew'
        fc = seg_filter(crop, bgc, rev)
        if n == 'frz':
            fc += f";[v]tpad=stop_mode=clone:stop_duration={D}[v2]"; mp='[v2]'; d=D
        elif n == 'c4':
            fc += f";[v]tpad=stop_mode=clone:stop_duration={TAIL}[v2]"; mp='[v2]'
        else: mp='[v]'
        run(['ffmpeg','-y','-v','error','-ss',str(ss),'-t',str(0.034 if n=='frz' else d),'-i',f'{C}/{c}.mp4','-filter_complex',fc,'-map',mp,'-t',str(d+(TAIL if n=='c4' else 0)),
             '-r','30','-an','-c:v','libx264','-crf','15','-preset','veryfast','-pix_fmt','yuv420p',out])
        parts.append(out)
    open(f'{W}/list.txt','w').write(''.join(f"file '{p}'\n" for p in parts))
    run(['ffmpeg','-y','-v','error','-f','concat','-safe','0','-i',f'{W}/list.txt','-c','copy',f'{W}/silent_nocap.mp4'])
    print('stage1 ok')

# ---- text layers (out time t0 = clip start) ----
T = {'c1':0.0,'c2':6.0+D,'rew':12.0+D,'c3':13.5+D,'c4':23.5+D}
CAPS = [  # (start,end,text) clip-local -> offset
 ('c1',0.9,2.6,'Jab wo dunya se'),('c1',2.6,3.7,'chale jaate hain'),('c1',3.7,5.2,'to unki taqatein\nbarh jaati hain?'),('c1',5.2,6.0,'Ye kahan se sabit hai?'),
 ('c2',0.1,1.5,'Ye jahalat ki alamat hai'),('c2',2.0,3.0,'Ye jahil aadmi hai'),('c2',3.0,3.9,'jis ne padha hi nahi'),
 ('c2',3.95,5.1,'Hadees shareef padho'),('c2',5.1,6.0,'Bukhari Shareef'),
 ('c3',0.2,2.4,'Farmate hain, wali jab\ntak zinda hai'),('c3',2.4,4.4,'tab bhi madad karta hai'),
 ('c3',4.4,6.3,'qabr mein jaye to Allah\nki ata se tab bhi'),('c3',6.4,8.3,'lekin dunya mein kam'),('c3',8.3,10.0,'qabr mein ja ke\nzyada madad karta hai'),
 ('c4',0.0,2.5,'Allah ka wali zinda ho to'),('c4',2.5,5.0,'zindagi mein zyada\nmadad karta hai ya'),
 ('c4',5.0,7.7,'jab apne mazar\nmein chala jaye?'),('c4',7.7,9.5,'Farmaya, mazar mein jaye'),('c4',9.5,11.0,'to bandon ki zyada\nmadad karta hai'),
]
TOPS = [  # (start,end,text,size)
 (0.0,3.0,'JAHIL kaha jis baat par...\nwohi baat unke apne\ndost ne kahi!',84),
 (12.0+D,13.5+D,'<< REWIND <<',110),
 (13.5+D,16.2+D,'Barelvi firqay ke\nMufti Sammar Attari',88),
 (34.5+D,36.0+D,'Hawale dekh liye?\nShare karein',90),
]
FLASH = [6.0,12.0+D,13.5+D,23.5+D]

def esc(s): return s.replace('\\','\\\\').replace(':','\\:').replace("'","\\'")
def stage2(src=f'', outp=None, ss=None, frames=None):
    layers = []
    n=0
    def tf(txt):
        nonlocal n; n+=1; p=f'{W}/tx{n}.txt'; open(p,'w').write(txt); return p
    for c,a,b,txt in CAPS:
        s=T[c]+a; e=T[c]+b
        layers.append(f"drawtext=fontfile={FONT}:textfile={tf(txt)}:fontsize=84:fontcolor=white:borderw=8:bordercolor=black:line_spacing=10:text_align=center:x=(w-text_w)/2:y=1840:enable='between(t,{s},{e})'")
    for s,e,txt,sz in TOPS:
        col = 'yellow' if 'REWIND' not in txt else 'white'
        layers.append(f"drawtext=fontfile={FONT}:textfile={tf(txt)}:fontsize={sz}:fontcolor={col}:borderw=8:bordercolor=black:line_spacing=14:text_align=center:x=(w-text_w)/2:y=(440-text_h)/2:enable='between(t,{s},{e})'")
    for f in FLASH:
        layers.append(f"drawbox=x=0:y=0:w=iw:h=ih:color=white@0.55:t=fill:enable='between(t,{f},{f+0.12})'")
    # processing / hang effect on molvi's first frame (freeze 6.0 .. 6.0+D)
    a,b = 6.0, 6.0+D
    en = f"enable='between(t,{a+0.05},{b})'"
    layers.append(f"rgbashift=rh=-14:bh=14:gv=4:{en}")
    layers.append(f"drawbox=x=716:y=430:w=8:h=265:color=red@0.95:t=fill:{en}")
    layers.append(f"drawbox=x=700:y=680:w=40:h=40:color=red:t=fill:{en}")
    layers.append(f"drawbox=x=290:y=150:w=860:h=290:color=black@0.88:t=fill:{en}")
    layers.append(f"drawbox=x=290:y=150:w=860:h=290:color=yellow:t=6:{en}")
    layers.append(f"drawtext=fontfile={FONT}:text='PROCESSING...':fontsize=84:fontcolor=white:x=(w-text_w)/2:y=175:{en}")
    layers.append(f"drawbox=x=340:y=300:w=760:h=46:color=gray@0.8:t=fill:{en}")
    for st,wd in ((a+0.1,150),(a+0.35,330),(a+0.6,500),(a+0.85,640),(a+1.1,730)):
        layers.append(f"drawbox=x=344:y=304:w={wd}:h=38:color=lime:t=fill:enable='between(t,{st},{b})'")
    layers.append(f"drawtext=fontfile={FONT}:text='99%':fontsize=44:fontcolor=white:x=1000:y=252:enable='between(t,{a+1.1},{b})'")
    layers.append(f"drawtext=fontfile={FONT}:text='Not responding...':fontsize=54:fontcolor=red:x=(w-text_w)/2:y=360:enable='between(t,{a+1.2},{b})'")
    # logo once, centred in the middle of the frame (anti-theft), low alpha
    layers.append(f"drawtext=fontfile={FONT}:text='Azzi Editx':fontsize=110:fontcolor=white@0.28:borderw=3:bordercolor=white@0.10:x=(w-text_w)/2:y=1722-text_h/2")
    vf = ','.join(layers)
    return vf

def main_vid(out):
    vf = stage2()
    run(['ffmpeg','-y','-v','error','-i',f'{W}/silent_nocap.mp4','-vf',vf,'-c:v','libx264','-crf','13','-preset','veryfast','-pix_fmt','yuv420p','-an',out])

def dbg(ts):
    vf = stage2()
    for t in ts:
        run(['ffmpeg','-y','-v','error','-ss',str(max(0,float(t)-0.04)),'-i',f'{W}/silent_nocap.mp4','-vf',
             vf.replace("between(t,","between(t+%s,"%(max(0,float(t)-0.04))),'-frames:v','1',f'{W}/dbg_{t}.png'])

# ---------------- audio ----------------
SR = 48000
def tone(f, d, wave_='saw', vib=0, amp=0.5):
    t = np.arange(int(SR*d))/SR
    ph = 2*np.pi*(f*t + (vib*np.sin(2*np.pi*5*t)/ (2*np.pi*5) if vib else 0))
    x = (2*((ph/(2*np.pi))%1)-1) if wave_=='saw' else np.sin(ph)
    env = np.minimum(1,t/0.02)*np.minimum(1,(d-t)/0.05)
    return x*env*amp
def sfx():
    rng = np.random.default_rng(3)
    total = 38.0
    y = np.zeros(int(SR*total))
    def put(t, x):
        i=int(t*SR); y[i:i+len(x)] += x[:len(y)-i]
    # record scratch at 11.9 : noise with falling band
    d=0.55; t=np.arange(int(SR*d))/SR
    n=rng.standard_normal(len(t)); f=1800-1500*t/d
    sc=np.sin(2*np.pi*np.cumsum(f)/SR)*0.5 + n*0.25
    put(11.85+D, sc*np.exp(-t*3)*0.9)
    # rewind tape sweep 12.0-13.5 : fast rising chirp with flutter
    d=1.5; t=np.arange(int(SR*d))/SR
    f=300+2200*(t/d)**1.5; ch=np.sin(2*np.pi*np.cumsum(f)/SR)*(0.5+0.5*np.sin(2*np.pi*28*t))
    put(12.0+D, (ch*0.35+rng.standard_normal(len(t))*0.08)*np.minimum(1,(d-t)/0.1))
    # dun dun duuun at 13.45
    put(13.45+D, tone(98,0.22,'saw',amp=.5)); put(13.7+D, tone(98,0.22,'saw',amp=.5)); put(13.95+D, tone(73.4,0.9,'saw',amp=.55))
    # boing (jahil) near 8.5
    d=0.5; t=np.arange(int(SR*d))/SR
    put(8.55+D, np.sin(2*np.pi*np.cumsum(200+250*np.sin(2*np.pi*9*t)*np.exp(-t*4)+80)/SR)*np.exp(-t*5)*0.6)
    # pop at hook 0.05 and CTA
    d=0.12; t=np.arange(int(SR*d))/SR
    pop=np.sin(2*np.pi*np.cumsum(900-6000*t)/SR)*np.exp(-t*30)*0.7
    for tt in (0.05, 23.5+D, 34.55+D): put(tt,pop)
    # sad trombone at end 34.5..36.2 (wah wah wah wahhh)
    notes=[(311,.38),(293,.38),(277,.38),(262,.9)]
    tt=34.5+D
    for f,dd in notes:
        put(tt, tone(f,dd,'saw',vib=6,amp=.28)*np.linspace(1,0.85,int(SR*dd))); tt+=dd
    # computer hang: low buzz + stuck tick + error beeps
    d_=D-0.05; t=np.arange(int(SR*d_))/SR
    put(6.05, (np.sign(np.sin(2*np.pi*95*t))*0.25+tone(190,d_,'saw',amp=.15))*(0.6+0.4*np.sin(2*np.pi*14*t))*np.minimum(1,(d_-t)/0.1))
    for tb in (6.0+1.2, 6.0+1.45):
        put(tb, tone(820,0.14,'sin',amp=.7)*np.sign(np.sin(2*np.pi*820*np.arange(int(SR*0.14))/SR)+0.01))
    # ba-dum-tss
    return np.clip(y,-1,1).astype(np.float32)

def mux(out):
    y = sfx(); wavfile.write(f'{W}/sfx.wav', SR, (y*32767).astype(np.int16))
    # dialogue: each clip loudnorm -15 + light compression, placed at out time
    segs=[('c1',0,0,6.0),('c2',0,6.0+D,4.83),('c2',4.83,10.83+D,1.17),('c3',0,13.5+D,10.0),('c4',0,23.5+D,11.0)]
    inputs=[]; fc=[]; labs=[]
    k=0
    for c,ss,at,d in segs:
        inputs += ['-ss',str(ss),'-t',str(d),'-i',f'{C}/{c}.mp4']
        fc.append(f"[{k}:a]aresample={SR},loudnorm=I=-15:TP=-1.5:LRA=7,acompressor=threshold=-18dB:ratio=2.5:attack=5:release=80,adelay={int(at*1000)}|{int(at*1000)}[d{k}]"); labs.append(f'[d{k}]'); k+=1
    # reversed audio of c2 tail under rewind (low)
    inputs += ['-ss','4.5','-t','1.5','-i',f'{C}/c2.mp4']
    fc.append(f"[{k}:a]aresample={SR},areverse,volume=0.35,adelay={int((12+D)*1000)}|{int((12+D)*1000)}[d{k}]"); labs.append(f'[d{k}]'); k+=1
    inputs += ['-i',f'{W}/sfx.wav']
    fc.append(f"[{k}:a]volume=0.30[sf]"); labs.append('[sf]')
    fc.append(''.join(labs)+f"amix=inputs={len(labs)}:normalize=0:dropout_transition=0,loudnorm=I=-14:TP=-1.5:LRA=11,alimiter=limit=0.95,volume=0.88,atrim=0:38.0[a]")
    run(['ffmpeg','-y','-v','error']+inputs+['-filter_complex',';'.join(fc),'-map','[a]','-c:a','aac','-b:a','192k',f'{W}/mix.m4a'])
    run(['ffmpeg','-y','-v','error','-i',f'{W}/cap.mp4','-i',f'{W}/mix.m4a','-c:v','copy','-c:a','copy','-shortest',out])

if cmd=='stage1': stage1()
elif cmd=='cap': main_vid(f'{W}/cap.mp4')
elif cmd=='dbg': dbg(sys.argv[4:])
elif cmd=='mux': mux(sys.argv[4])
