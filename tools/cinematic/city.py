#!/usr/bin/env python3
"""Background city of the district hero: composes c1 (far) and c2 (nearer), day and night,
from the facades of the nine towers. Needs opencv-python and numpy. Run: python3 tools/cinematic/city.py
Change the seeds, height ranges or haze in the two layer() calls at the bottom for another skyline."""
import cv2, json, pathlib, numpy as np
D=str(pathlib.Path(__file__).resolve().parents[2]/'pages/cinematic/assets/district')+'/'
G=json.load(open(D+'towers.json')); f=np.float32
src=[]
for i,g in enumerate(G):
    d,n=[cv2.imread(D+f't{i}{c}.webp') for c in 'dn']; al=cv2.imread(D+f't{i}a.png',0)
    a=np.full(d.shape[:2],255,np.uint8); a[:al.shape[0]]=al
    R=np.array(g['rows'],f); ys=np.arange(d.shape[0])+g['y0']; L=np.interp(ys,R[:,0],R[:,1]); Q=np.interp(ys,R[:,0],R[:,2])
    # outline columns are in photo pixels
    xs=np.arange(d.shape[1])[None]+g['x0']; inside=(xs>=L[:,None])&(xs<=Q[:,None]); a=np.where(inside,a,0).astype(np.uint8); a[:al.shape[0]]=np.minimum(al,255)
    a=cv2.morphologyEx(a,cv2.MORPH_OPEN,np.ones((23,1),np.uint8))
    src.append(dict(d=d,n=n,a=a,y0=g['y0'],x0=g['x0'],L=L,Q=Q))
bgd,bgn=[cv2.imread(D+f'bg{c}.webp') for c in 'dn']
U=.75; WU=10880; HU=1500; W,H=int(WU*U),int(HU*U)          # supersampled canvas
def facade(rng,w,h):
    """rectangular facade w*h (canvas px) as day,night"""
    i=rng.choice([2,3,4,7,8,2,3,7]); s=src[i]; sc=rng.uniform(.42,.62)*U/.75
    hh=min(int(h/sc),1150); top=rng.integers(330 if i!=4 else 1050, max(331 if i!=4 else 1051,s['d'].shape[0]-60-hh)) if s['d'].shape[0]-60-hh>(330 if i!=4 else 1050) else s['d'].shape[0]-60-hh
    top=max(top,0); r=slice(top,top+hh); xl=int(s['L'][r].max()-s['x0'])+4; xr=int(s['Q'][r].min()-s['x0'])-4
    d,n=s['d'][r,xl:xr],s['n'][r,xl:xr]
    if rng.random()<.5: d,n=d[:,::-1],n[:,::-1]
    m=max(1,round(w/((xr-xl)*sc*.8)))
    if m>1: d,n=[np.hstack([q if k%2==0 else q[:,::-1] for k in range(m)]) for q in (d,n)]
    return [cv2.resize(q,(w,h),interpolation=cv2.INTER_AREA).astype(f) for q in (d,n)]
def building(rng,w,h):
    cap=int(rng.uniform(.03,.09)*h) if rng.random()<.8 else 0; P=60
    cd=np.zeros((h+cap+P,w,3),f); cn=cd.copy(); a=np.zeros((h+cap+P,w),f)
    d,n=facade(rng,w,h); e=int(w*rng.uniform(.58,.75)); dark=rng.uniform(.62,.8)
    if rng.random()<.5: d[:,e:]*=dark; n[:,e:]*=dark
    else: d[:,:w-e]*=dark; n[:,:w-e]*=dark
    d[:3]*=1.18; n[:3]*=1.25; y=P+cap; cd[y:]=d; cn[y:]=n; a[y:]=1
    if cap:                                                  # set-back crown
        x=int(w*rng.uniform(.1,.3)); x2=w-int(w*rng.uniform(.1,.3)); q=facade(rng,x2-x,cap)
        cd[P:y,x:x2]=q[0]*.9; cn[P:y,x:x2]=q[1]*.9; a[P:y,x:x2]=1
        if rng.random()<.35: X=(x+x2)//2; l=int(rng.uniform(20,P)); cd[P-l:P,X:X+2]=70; cn[P-l:P,X:X+2]=60; a[P-l:P,X:X+2]=.8
    return cd,cn,a
def crown(rng,i,h):
    s=src[i]; k=h/s['d'].shape[0]; q=[cv2.resize(z,None,fx=k*rng.uniform(1,1.12),fy=k,interpolation=cv2.INTER_AREA) for z in (s['d'],)]
    sz=(q[0].shape[1],q[0].shape[0]); o=[cv2.resize(s[z],sz,interpolation=cv2.INTER_AREA).astype(f) for z in 'dna']; o[2]/=255
    return [z[:,::-1] for z in o] if rng.random()<.5 else o
def layer(seed,hrange,wrange,gap,haze,blur,special,env):
    rng=np.random.default_rng(seed); cd=np.zeros((H,W,3),f); cn=cd.copy(); A=np.zeros((H,W),f)
    sky=[]
    for b in (bgd,bgn):                                      # sky colour behind every point
        xx=(np.linspace(-WU/2,WU/2,W)+2720); xx=np.abs(xx); xx=5440-np.abs(5440-xx); yy=(2800-HU+np.arange(H)/U)
        soft=cv2.GaussianBlur(cv2.resize(b,(680,355)),(0,0),12).astype(f); soft[330:]=soft[329]
        sky.append(cv2.remap(soft,np.tile((xx/8).astype(f),(H,1)),np.tile((yy/8).clip(0,329).astype(f)[:,None],(1,W)),cv2.INTER_LINEAR))
    items=[];x=-40
    while x<W:
        w=int(rng.uniform(*wrange)*U); c=(x+w/2)/U-WU/2; h=int(rng.uniform(*hrange)**1*env(c,rng)*U); items.append((x,w,h)); x+=int(w*rng.uniform(.72,1.05)+rng.uniform(*gap)*U)
    rng.shuffle(items)
    for j,(x,w,h) in enumerate(items):
        if rng.random()<special: o=crown(rng,int(rng.choice([6,8,3,2,8])),h)
        else: o=building(rng,w,h)
        t=rng.uniform(.82,1.12); tint=1+rng.uniform(-.05,.05,3).astype(f); hz=np.clip(haze+rng.uniform(-.07,.07),0,1)
        bh,bw=o[2].shape; y0=H-bh; x0=max(x,0); x1=min(x+bw,W); sx=slice(x0-x,x1-x)
        if x1<=x0: continue
        a=o[2][:,sx,None]; reg=(slice(y0,H),slice(x0,x1)); g=np.linspace(0,1,bh,dtype=f)[:,None,None]; hv=np.clip(hz+.22*g**2,0,.95)
        for cv,q,sk,lift in ((cd,o[0],sky[0],1.06),(cn,o[1],sky[1],1.15)):
            v=(q[:,sx]*t*tint)*(1-hv)+sk[reg]*lift*hv
            cv[reg]=cv[reg]*(1-a)+v*a
        A[reg]=np.maximum(A[reg],a[...,0])
    # colour bleed under the edges so filtering leaves no dark fringe
    for cv,sk in ((cd,sky[0]),(cn,sky[1])): cv[:]=cv*A[...,None]+sk*(1-A[...,None])
    if blur: cd,cn,A=[cv2.GaussianBlur(z,(0,0),blur) for z in (cd,cn,A)]
    return cd,cn,A
def save(n,L,w):
    k=w/W; cd,cn,A=[cv2.resize(z,(w,round(H*k)),interpolation=cv2.INTER_AREA) for z in L]
    top=max(0,int(np.argmax(A.max(1)>.02))-3); print(n,cd.shape,'top',top,'units',(H*k-top)/k/U)
    a=(A*255).clip(0,255).astype(np.uint8)
    cv2.imwrite(D+n+'d.webp',np.dstack([cd.clip(0,255).astype(np.uint8),a]),[cv2.IMWRITE_WEBP_QUALITY,78]); cv2.imwrite(D+n+'n.webp',np.dstack([cn.clip(0,255).astype(np.uint8),a]),[cv2.IMWRITE_WEBP_QUALITY,78])
far=layer(5,(330,760),(110,260),(-30,30),.7,1.3,.12,lambda c,r:1+.28*np.exp(-((abs(c)-3300)/900)**2)+(.25 if r.random()<.12 else 0))
mid=layer(11,(420,980),(150,320),(10,190),.5,.8,.16,lambda c,r:(.8 if abs(c)<2500 else 1.12)*(1.18 if r.random()<.15 else 1))
save('c1',far,4096); save('c2',mid,4096)
