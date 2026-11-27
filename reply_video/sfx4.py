import numpy as np, json
from scipy.io import wavfile
ev=json.load(open('events.json')); sr=48000; T=ev['total']; x=np.zeros((int(T*sr)+sr,2),np.float32); rng=np.random.default_rng(5)
def add(t,s,g=1.0):
    i=int(t*sr); n=min(len(s),len(x)-i); x[i:i+n,0]+=s[:n]*g; x[i:i+n,1]+=s[:n]*g
def whoosh(d=0.5):
    n=int(d*sr); t=np.arange(n)/sr; nz=rng.standard_normal(n)
    lp=np.convolve(nz,np.ones(40)/40,'same'); hp=nz-np.convolve(nz,np.ones(8)/8,'same'); env=np.sin(np.pi*t/d)**2
    s=(lp*(1-t/d)+hp*0.35*(t/d))*env; return (s/np.abs(s).max()*0.55).astype(np.float32)
def ding(f=1320,d=0.5):
    n=int(d*sr); t=np.arange(n)/sr; return ((np.sin(2*np.pi*f*t)+0.4*np.sin(2*np.pi*f*2.01*t))*np.exp(-t*9)*0.35).astype(np.float32)
def thud(d=0.5):
    n=int(d*sr); t=np.arange(n)/sr; return (np.sin(2*np.pi*(90-60*t)*t)*np.exp(-t*7)*0.9).astype(np.float32)
def pop(d=0.14):
    n=int(d*sr); t=np.arange(n)/sr; return (np.sin(2*np.pi*(300-1300*t)*t)*np.exp(-t*38)*0.7).astype(np.float32)
add(0.0,thud()); add(0.05,whoosh(0.45),0.8)
for tt in ev['cuts'][1:]: add(max(0,tt-0.1),whoosh()); add(tt+0.2,ding(1568),0.8)
for tt in ev['stickers']: add(tt,pop()); add(tt+0.02,ding(1760,0.3),0.35)
add(T-1.6,ding(1046,1.4),0.7)
x=np.clip(x[:int(T*sr)],-1,1); wavfile.write('sfx4.wav',sr,(x*32767).astype(np.int16)); print('ok')
