import numpy as np
from scipy.io import wavfile
sr=48000; T=141.0; x=np.zeros((int(T*sr)+sr,2),np.float32)
rng=np.random.default_rng(3)
def add(t,s,g=1.0):
    i=int(t*sr); n=len(s); x[i:i+n,0]+=s*g; x[i:i+n,1]+=s*g
def whoosh(d=0.55):
    n=int(d*sr); t=np.arange(n)/sr; nz=rng.standard_normal(n)
    # sweep via moving band: cumulative filter by modulating amplitude of low/high mix
    lp=np.convolve(nz,np.ones(40)/40,'same'); hp=nz-np.convolve(nz,np.ones(8)/8,'same')
    env=np.sin(np.pi*t/d)**2
    s=(lp*(1-t/d)+hp*0.35*(t/d))*env
    return (s/np.abs(s).max()*0.55).astype(np.float32)
def ding(f=1320,d=0.5):
    n=int(d*sr); t=np.arange(n)/sr; s=(np.sin(2*np.pi*f*t)+0.4*np.sin(2*np.pi*f*2.01*t))*np.exp(-t*9)
    return (s*0.35).astype(np.float32)
def pop(d=0.12):
    n=int(d*sr); t=np.arange(n)/sr; return (np.sin(2*np.pi*(260-1200*t)*t)*np.exp(-t*40)*0.6).astype(np.float32)
for tt in [0.0,24.3,77.6,107.6]:
    add(max(0,tt-0.08),whoosh()); add(tt+0.25,ding(1568 if tt else 1320))
# pause-click when frozen bg appears, caption pops at highlighted keyword captions (light)
for tt in [0.35,77.95]: add(tt,pop(),0.7)
# keyword highlight ticks (final-time of captions with highlighted words): small soft pop at caption start
caps=[31.0+0,34.0,37.3,39.8,45.0,49.2,53.0]
for c in [0.0]: pass
# outro chime
add(T-1.6,ding(1046,1.4),0.8)
x=np.clip(x,-1,1); wavfile.write('sfx3.wav',sr,(x*32767).astype(np.int16)); print('ok')
