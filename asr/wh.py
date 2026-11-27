import numpy as np, onnxruntime as ort, base64, json, sys, time
from scipy.io import wavfile
M='sherpa-onnx-whisper-small/small-'
so=ort.SessionOptions(); so.intra_op_num_threads=2
enc=ort.InferenceSession(M+'encoder.int8.onnx',so,providers=['CPUExecutionProvider'])
dec=ort.InferenceSession(M+'decoder.int8.onnx',so,providers=['CPUExecutionProvider'])
meta=enc.get_modelmeta().custom_metadata_map
NONSPEECH=[int(x) for x in meta['non_speech_tokens'].split(',')]
EOT=50257; TSB=50364; SOT=50258; UR=50290; TR=50359
toks={}
for line in open(M+'tokens.txt'):
    a,b=line.split(); toks[int(b)]=base64.b64decode(a)
def detok(ids): return b''.join(toks.get(i,b'') for i in ids if i<EOT).decode('utf-8','ignore')
sr,x=wavfile.read('../v2/vo16.wav'); x=x.astype(np.float32)/ (32768.0 if x.dtype==np.int16 else 1)
print('audio',len(x)/sr)
# mel
def hz2mel(f):
    f=np.asarray(f,float); m=f/(200/3); lg=np.log(6.4)/27; 
    return np.where(f>=1000, 15+np.log(np.maximum(f,1e-9)/1000)/lg, m)
def mel2hz(m):
    m=np.asarray(m,float); lg=np.log(6.4)/27
    return np.where(m>=15, 1000*np.exp(lg*(m-15)), m*(200/3))
def mel_filters(n_mels=80,n_fft=400,sr=16000):
    fft_f=np.linspace(0,sr/2,n_fft//2+1)
    pts=mel2hz(np.linspace(hz2mel(0),hz2mel(sr/2),n_mels+2))
    fdiff=np.diff(pts); ramps=pts[:,None]-fft_f[None,:]
    w=np.zeros((n_mels,len(fft_f)))
    for i in range(n_mels):
        lo=-ramps[i]/fdiff[i]; hi=ramps[i+2]/fdiff[i+1]
        w[i]=np.maximum(0,np.minimum(lo,hi))
    enorm=2.0/(pts[2:n_mels+2]-pts[:n_mels]); return w*enorm[:,None]
FB=mel_filters()
def logmel(a):
    a=np.pad(a,(0,480000))   # pad 30s like whisper
    n=200  # reflect pad
    a=np.pad(a,(200,200),mode='reflect')
    win=np.hanning(401)[:-1]
    nfr=(len(a)-400)//160+1
    idx=np.arange(400)[None,:]+160*np.arange(nfr)[:,None]
    st=np.abs(np.fft.rfft(a[idx]*win,axis=1))**2
    mel=FB@st.T[:, :-1] if False else FB@st[:-1].T
    lm=np.log10(np.maximum(mel,1e-10)); lm=np.maximum(lm,lm.max()-8.0); return ((lm+4)/4).astype(np.float32)
def decode_window(a30):
    m=logmel(a30)[:, :3000][None]
    ck,cv=enc.run(None,{'mel':m})
    toks_=[SOT,UR,TR]
    kc=np.zeros((12,1,448,768),np.float32); vc=np.zeros_like(kc)
    out=[]; offset=0; cur=np.array([toks_],np.int64)
    for step in range(220):
        lg,kc,vc=dec.run(None,{'tokens':cur,'in_n_layer_self_k_cache':kc,'in_n_layer_self_v_cache':vc,'n_layer_cross_k':ck,'n_layer_cross_v':cv,'offset':np.array([offset],np.int64)})
        offset+=cur.shape[1]
        l=lg[0,-1].astype(np.float64).copy()
        l[NONSPEECH]=-1e9; l[EOT+1:TSB]=-1e9; l[SOT]=-1e9
        last_ts=out[-1]>=TSB if out else False; pen_ts=(len(out)<2) or out[-2]>=TSB
        if last_ts:
            if pen_ts: l[TSB:]=-1e9
            else: l[:EOT]=-1e9
        tss=[t for t in out if t>=TSB]
        if tss:
            lo=tss[-1] if (last_ts and not pen_ts) else tss[-1]+1
            l[TSB:lo]=-1e9
        if not out:
            l[:TSB]=-1e9; l[TSB+50:]=-1e9
        # timestamp vs text mass
        lp=l-np.logaddexp.reduce(l)
        if np.logaddexp.reduce(lp[TSB:])>lp[:TSB].max(): l[:TSB]=-1e9
        t=int(np.argmax(l))
        if t==EOT: break
        out.append(t); cur=np.array([[t]],np.int64)
    return out
segs=[]; seek=0.0; D=len(x)/sr
while seek<D-0.5:
    t0=time.time()
    a=x[int(seek*sr):int((seek+30)*sr)]
    out=decode_window(a)
    # parse
    cur=None; txt=[]; wsegs=[]; last_end=None
    for t in out:
        if t>=TSB:
            ts=(t-TSB)*0.02
            if cur is None: cur=ts
            else:
                wsegs.append((cur,ts,detok(txt))); txt=[]; cur=None; last_end=ts
        else: txt.append(t)
    if cur is not None and txt: wsegs.append((cur,min(len(a)/sr,cur+2),detok(txt)))
    for s,e,t in wsegs: segs.append((round(seek+s,2),round(seek+e,2),t))
    print(f'window {seek:.1f} -> {len(wsegs)} segs, {time.time()-t0:.0f}s; last_end {last_end}',flush=True)
    seek += (last_end if last_end and last_end>1 else 30.0)
json.dump(segs,open('whisper_segs.json','w'),ensure_ascii=False,indent=1)
for s in segs: print(s)
