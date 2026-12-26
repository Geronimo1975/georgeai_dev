"""Widened the three greeting films from 540 to 748 px: the 9:16 renders cut off the shoulders and
sleeves of the guide. Kept for reference; new films should be rendered 16:9 from the start."""
import cv2,numpy as np,subprocess,sys
E=104; W=540; H=960; NW=W+2*E
def outline(top):   # outer edge of the sleeve, in px beyond the old frame, per row
    y=np.arange(H,dtype=np.float32); t=np.clip((y-top)/(H-top),0,1)
    u=np.clip((y-top)/150,0,1); r=np.where(y<top,0,E*(.80*np.sqrt(np.clip(1-(1-u)**2.2,0,1))+.16*t)); return r
def side(c,a,flip,st):
    if flip: c=c[:,::-1]; a=a[:,::-1]
    # where the shoulder meets the old frame edge
    col=a[:,2:8].mean(1); ys=np.where(col>128)[0]; top=float(ys[0]) if len(ys) else H-1; st['t']=top if st.get('t') is None else st['t']*.85+top*.15; top=st['t']
    ex=outline(top+1); xs=np.arange(E)[::-1].astype(np.float32)   # distance from old edge, for new columns left to right
    # cloth: the strip next to the edge, mirrored and stretched, high frequencies calmed towards the outside
    mx=(np.tile((5+4*np.sin(xs/11))[None],(H,1))).astype(np.float32)
    # the sleeve hangs: sample a little lower at the shoulder so its slope continues downwards
    drop=np.clip(1-(np.arange(H)-top)/150,0,1)[:,None]*xs[None]*.30
    my=(np.arange(H)[:,None]+0*xs[None]-0*drop).astype(np.float32); my=np.maximum(my,top+10+xs[None]*.25).astype(np.float32); my=np.minimum(my,H-1)
    s=cv2.remap(c,mx,my,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE).astype(np.float32)
    soft=cv2.GaussianBlur(s,(0,0),9); k=np.clip(xs/60,0,1)[None,:,None]; base=cv2.GaussianBlur(np.repeat(c[:,4:9].mean(1,keepdims=True),3,1).astype(np.float32),(0,0),14,borderType=cv2.BORDER_REPLICATE); lo=int(min(top+45,H-2)); base[:lo]=base[lo]*np.linspace(1.10,1.,lo)[:,None,None]; lum=base.mean(2,keepdims=True); q=np.median(c[int(min(top+230,H-80)):H-10,3:10].reshape(-1,3).astype(np.float32),0); st['q']=q if 'q' not in st else st['q']*.94+q*.06; ql=st['q'].mean(); g=np.interp(np.arange(H),[top,top+160,H],[1.16,1.02,.90])[:,None,None]; lum2=ql*g*.75+np.clip(lum,ql*.8,ql*1.25)*.25; base=(st['q'][None,None]/ql*lum2)[:,1:2]; st['b']=base if 'b' not in st else st['b']*.85+base*.15; base=st['b'].astype(np.float32); jk=np.clip(xs/24,0,1)[None,:,None]; s=s*(1-jk)+base*jk
    d=ex[:,None]-xs[None]                     # >0 inside the sleeve
    al=np.clip(d/2.4+.5,0,1); al[:int(max(0,top))]=0
    rel=np.clip(xs[None]/np.maximum(ex[:,None],1),0,1); shade=1-.34*rel**2.4   # the arm turns away from the light
    seam=np.clip(xs/34,0,1)[None]*np.clip((np.arange(H)-top-120)/160,0,1)[:,None]; fold=1-.16*np.exp(-((xs[None]-20-.02*(np.arange(H)[:,None]-top))/7)**2)*np.clip((np.arange(H)-top-150)/120,0,1)[:,None]
    yy=np.arange(H)[:,None]-top; cr=1-.10*np.exp(-((xs[None]-46-.05*yy+6*np.sin(yy/70))/9)**2)*np.clip((yy-60)/120,0,1)+.05*np.exp(-((xs[None]-62-.05*yy+6*np.sin(yy/70))/10)**2)*np.clip((yy-60)/120,0,1); s=s*shade[...,None]*fold[...,None]*cr[...,None]
    r=np.clip(s,0,255).astype(np.uint8); m=(al*255).astype(np.uint8)
    # soften the joint: the old frame edge had a hard alpha
    return (r[:,::-1],m[:,::-1]) if flip else (r,m)
def run(l,only=None):
    src=f'pages/cinematic/assets/district/agent-{l}.mp4'; cap=cv2.VideoCapture(src); fps=cap.get(5); st=[{},{}]; n=0
    p=None if only else subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s',f'{NW*2}x{H}','-r',str(fps),'-i','-','-i',src,'-map','0:v','-map','1:a','-c:v','libx264','-preset','veryfast','-crf','24','-pix_fmt','yuv420p','-c:a','copy','-movflags','+faststart',f'out-{l}.mp4'],stdin=subprocess.PIPE)
    while 1:
        ok,f=cap.read()
        if not ok: break
        n+=1
        if only and n!=only: continue
        c=f[:,:W]; a=f[:,W:,1].copy()
        if (a[-60:,2]>128).all(): pass
        L,Lm=side(c,a,False,st[0]); R,Rm=side(c,a,True,st[1])
        C=np.hstack([L,c,R]); A=np.hstack([Lm,a,Rm])
        # old border columns carry a dark fringe: replace 3 px on each side with their neighbours
        for x0,x1,s in ((E,E+4,E+5),(E+W-4,E+W,E+W-6)): C[:,x0:x1]=C[:,s:s+1]; A[:,x0:x1]=np.maximum(A[:,x0:x1],A[:,s:s+1])
        o=np.hstack([C,cv2.cvtColor(A,cv2.COLOR_GRAY2BGR)])
        if only:
            m=(A/255.)[...,None]; bg=np.full_like(C,(60,40,30)); return (C*m+bg*(1-m)).astype(np.uint8)
        p.stdin.write(o.tobytes())
    p.stdin.close(); p.wait(); print(l,n)
if __name__=='__main__':
    if len(sys.argv)>1: cv2.imwrite('arm.png',np.hstack([run(l,k) for l,k in (('en',30),('de',150),('ro',220))]))
    else: [run(l) for l in ('en','de','ro')]
