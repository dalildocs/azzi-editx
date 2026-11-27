import json, re, subprocess
T = json.load(open('timing3.json'))
U = T['units']; D = T['D']
# (start, end, k_from, k_to_inclusive)  -- from Whisper-small timestamps
IV = [(0.0,1.08,0,0),(1.44,4.56,1,1),(4.8,8.36,2,2),(8.68,11.84,3,3),(12.2,14.44,4,4),(14.88,19.6,5,7),(19.84,21.56,8,8),
      (21.88,27.0,9,9),(27.0,33.04,10,12),(33.04,38.4,13,15),(38.4,42.92,16,16),(42.92,46.48,17,17),(46.48,52.84,18,22),
      (52.84,58.56,23,24),(58.56,61.76,25,25),(61.76,62.92,26,26),(62.92,64.8,27,28),(64.8,73.12,29,31),(73.12,74.88,32,32),
      (74.88,82.68,33,37),(82.68,85.88,38,38),(85.88,88.88,39,39),(88.88,89.9,40,40)]
def silences(noise=-30, d=0.09):
    out = subprocess.run(['ffmpeg','-hide_banner','-i','vo16.wav','-af',f'silencedetect=noise={noise}dB:d={d}','-f','null','-'],capture_output=True,text=True).stderr
    st=[max(0.0,float(x)) for x in re.findall(r'silence_start: (-?[\d.]+)',out)]
    en=[float(x) for x in re.findall(r'silence_end: (-?[\d.]+)',out)]
    if len(st)>len(en): en.append(D)
    if len(en)>len(st): st.insert(0,0.0)
    return list(zip(st,en))
SIL = silences()
def wsyl(w):
    w0=w.lower()
    if w0.startswith('(rh)'): return 7.0
    if w0.startswith('(saw)'): return 9.0
    if re.fullmatch(r'[0-9]+[.,]?', w0): return 3.0
    return max(1.0, float(len(re.findall(r'[aeiouy]+', re.sub(r'[^a-z]','',w0)))))
def syl(t): return sum(wsyl(x) for x in t.split())
def to_abs(ts, chunks, ci, cj):
    acc = ts
    for idx in range(ci, cj):
        L = chunks[idx][1]-chunks[idx][0]
        if acc <= L or idx == cj-1: return chunks[idx][0]+min(acc,L)
        acc -= L
    return chunks[cj-1][1]
out = []
for (a, b, k0, k1) in IV:
    units = U[k0:k1+1]
    # speech chunks inside [a,b]
    inner = [(max(s,a), min(e,b)) for (s,e) in SIL if e > a and s < b]
    chunks=[]; prev=a
    for (s,e) in inner:
        if s - prev > 0.02: chunks.append((prev, s))
        prev = max(prev, e)
    if b - prev > 0.02: chunks.append((prev, b))
    n=len(units); m=len(chunks)
    cum=[0.0]
    for (s,e) in chunks: cum.append(cum[-1]+e-s)
    w=[syl(u['text']) for u in units]; tot=sum(w); S=cum[-1]
    est=[x/tot*S for x in w]
    INF=1e18
    if m >= n and n > 1:
        dp=[[INF]*(m+1) for _ in range(n+1)]; bk=[[-1]*(m+1) for _ in range(n+1)]; dp[0][0]=0
        for k in range(1,n+1):
            for j in range(k,m+1):
                for i in range(k-1,j):
                    if dp[k-1][i]>=INF: continue
                    dur=cum[j]-cum[i]; e=est[k-1]
                    if dur < 0.45*e: continue
                    c=3.0*(dur-e)**2/max(e,0.6)
                    if i>0:
                        sl=chunks[i][0]-chunks[i-1][1]; c-=0.25*min(sl,0.8)
                    v=dp[k-1][i]+c
                    if v<dp[k][j]: dp[k][j]=v; bk[k][j]=i
        if k==n and dp[n][m]<INF:
            asg=[]; j=m
            for k in range(n,0,-1):
                i=bk[k][j]; asg.append((i,j)); j=i
            asg.reverse()
        else: asg=None
    elif n == 1:
        asg=[(0,m)] if m>0 else None
    else: asg=None
    if asg is None:   # proportional over whole span
        cur=a; asg=None
        bounds=[a]
        acc=0
        for x in w: acc+=x; bounds.append(a+(b-a)*acc/tot)
        for ui,u in enumerate(units):
            t0,t1=bounds[ui],bounds[ui+1]
            words=u['text'].split(); wl=[wsyl(x) for x in words]; tw=sum(wl); ac=0; wt=[]
            for x,l in zip(words,wl):
                wt.append([x,round(t0+(t1-t0)*ac/tw,3),round(t0+(t1-t0)*(ac+l)/tw,3)]); ac+=l
            out.append(dict(u,start=round(t0,3),end=round(t1,3),words=wt))
        print('fallback proportional',a,b,k0,k1); continue
    for ui,(ci,cj) in enumerate(asg):
        u=units[ui]; t0=chunks[ci][0]; t1=chunks[cj-1][1]; span=cum[cj]-cum[ci]
        words=u['text'].split(); wl=[wsyl(x) for x in words]; tw=sum(wl); ac=0; wt=[]
        for x,l in zip(words,wl):
            s_=to_abs(ac/tw*span,chunks,ci,cj); ac+=l; e_=to_abs(ac/tw*span,chunks,ci,cj)
            wt.append([x,round(s_,3),round(e_,3)])
        out.append(dict(u,start=round(t0,3),end=round(t1,3),words=wt))
T2=dict(T); T2['units']=out
json.dump(T2,open('timing6.json','w'),ensure_ascii=False,indent=1)
for u,o in zip(U,out): print(f"{u['k']:2d} {o['start']:6.2f} {o['end']:6.2f} (was {u['start']:6.2f} {u['end']:6.2f}) {o['text'][:40]}")
