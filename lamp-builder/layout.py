# rigid layouts for every lamp and pack -> out/layouts.json, out/layouts_*.png
import json,sys,os; os.environ['OPENBLAS_NUM_THREADS']='1'; import numpy as np
from math import comb
O=os.path.join(os.path.dirname(os.path.abspath(__file__)),'data',''); FL=json.load(open(O+'fleet.json')); un=lambda v:v/np.linalg.norm(v); TILT=np.arctan2(490,1013)
def frame(P):
    c=P.mean(0); n=un(sum(np.cross(P[i]-c,P[(i+1)%len(P)]-c) for i in range(len(P)))); n=n if n@np.array([1,.5,.4])>0 else -n; far=0
    for a in P:
        for b in P:
            q=np.linalg.norm(a-b)
            if q>far and a[0]-a[1]>b[0]-b[1]: far,A,B=q,a,b
    e=un((B-A)-n*((B-A)@n)); g=np.cross(n,e); C,S=np.cos(TILT),np.sin(TILT); return c,e*C-g*S,e*S+g*C,n
def frontpoly(x):
    c,u,v,n=frame(np.array(x['edge'])); R=np.array(x['rim'])/1000; d=x['dome']; mon=[(i,j) for i in range(d['n']+1) for j in range(d['n']+1-i)]; z=sum(w/1000*(R[:,0]/.33)**i*(R[:,1]/.33)**j for w,(i,j) in zip(d['w'],mon)); L=np.c_[R,z]
    ax=lambda i:np.array([u[i],v[i],n[i]]); F=ax(0)
    for _ in range(40):
        if F[2]>=(.985 if x.get('flat') else .42): break
        F=un(F+np.array([0,0,.05]))
    B=un(ax(2)-F*(ax(2)@F)); a=ax(1); a=a-F*(a@F); A=un(a-B*(a@B)) if not x.get('flat') else np.cross(B,F)*np.sign(np.linalg.det(np.c_[u,v,n])); q=np.c_[L@A,L@B]; lo,hi=q.min(0),q.max(0); w=hi[0]-lo[0]; return (q-lo)/w*min(160,w/.0022),w
def sd(P,q):
    a=P; b=np.roll(a,-1,0); d=b-a; t=np.clip(((q[:,None]-a)*d).sum(2)/((d*d).sum(1)+1e-12),0,1); m=np.linalg.norm(q[:,None]-a-d*t[...,None],axis=2).min(1); ins=np.zeros(len(q),bool)
    for i in range(len(a)):
        x,y=a[i],b[i]; k=(x[1]>q[:,1])!=(y[1]>q[:,1]); ins^=k&(q[:,0]<(y[0]-x[0])*(q[:,1]-x[1])/(y[1]-x[1]+1e-12)+x[0])
    return np.where(ins,m,-m)
def dline(V,q):
    V=np.array(V); a,d=V[:-1],np.diff(V,axis=0); t=np.clip(((q[:,None]-a)*d).sum(2)/((d*d).sum(1)+1e-12),0,1); return np.linalg.norm(q[:,None]-a-d*t[...,None],axis=2).min(1)
x2=lambda a,b:a[0]*b[1]-a[1]*b[0]
def simplify(P,k):
    P=P.copy()
    while len(P)>k: # drop the corner that changes the area least, sliding neighbours outwards is not needed at this scale
        n=len(P); ar=[abs(x2(P[i]-P[i-1],P[(i+1)%n]-P[i-1])) for i in range(n)]; P=np.delete(P,int(np.argmin(ar)),0)
    return P
def inset(P,o):
    n=len(P); A=.5*sum(x2(P[i],P[(i+1)%n]) for i in range(n)); P=P if A>0 else P[::-1]; E=[]
    for i in range(n):
        d=un(P[(i+1)%n]-P[i]); m=np.array([-d[1],d[0]]); E.append((P[i]+m*o,d))
    out=[]
    for i in range(n):
        (p,d),(q,e)=E[i-1],E[i]; k=x2(d,e)
        if abs(k)<.05: out.append(q); continue
        out.append(p+d*x2(q-p,e)/k)
    return np.array(out)
def sub(V,s0,s1): # part of a closed line between two run lengths
    C=np.r_[V,V[:1]]; l=np.r_[0,np.cumsum(np.linalg.norm(np.diff(C,axis=0),axis=1))]; per=l[-1]; pt=lambda s:np.array([np.interp(s%per,l,C[:,k]) for k in (0,1)]); o=[pt(s0)]
    for k in range(3):
        for i in range(len(V)):
            s=l[i]+k*per
            if s0+3<s<s1-3: o.append(V[i])
    return np.array(o+[pt(s1)])
def turns(V):
    d=[un(b-a) for a,b in zip(V,V[1:])]; return [np.degrees(np.arccos(np.clip(a@b,-1,1))) for a,b in zip(d,d[1:])]
def row(o,th,n,w,h,sk,gap=1.2):
    c,s=np.cos(th),np.sin(th); R=np.array([[c,s],[-s,c]]); return [np.array([[i*(w+gap),0],[i*(w+gap)+w,0],[i*(w+gap)+w+sk,h],[i*(w+gap)+sk,h]])@R+o for i in range(n)]
def rowhull(o,th,n,w,h,sk,m,gap=1.2):
    c,s=np.cos(th),np.sin(th); R=np.array([[c,s],[-s,c]]); W=n*(w+gap)-gap; return np.array([[-m,-m],[W+m,-m],[W+sk+m,h+m],[sk-m,h+m]])@R+o
STEP=2.
def bands(P):
    # rear lamp of level bands: stepped light bars, slanted brake modules, a sequential line, the reversing block
    E=lambda q:sd(P,q)-4.6; W=P[:,0].max(); H=P[:,1].max(); X=np.arange(0,W,1.); 
    def span(y0,y1):
        g=np.array([E(np.c_[X,np.full(len(X),y)]) for y in np.linspace(y0,y1,6)]).min(0)>0; best=(0,0); st=None
        for i,v in enumerate(np.r_[g,False]):
            if v and st is None: st=i
            if not v and st is not None:
                if i-1-st>best[1]-best[0]: best=(st,i-1)
                st=None
        return float(best[0]),float(best[1])
    ys=[y for y in np.arange(0,H,1.) if span(y,y)[1]-span(y,y)[0]>W*.36]; y0,y1=ys[0],ys[-1]; h=y1-y0; g=3.6; bl=[]; L={'lens':[]}
    def bars(a,b,n,bw): # n parallel bars with one 45 degree step
        pit=(b-a)/n; j=pit*.5; X0=span(a,b); xm=(X0[0]+X0[1])/2; first=None
        for i in range(n):
            y=b-pit*i-bw-.3
            if h<34: x=span(y-bw,y+bw); bl.append([[[x[0]+bw,y],[x[1]-bw,y]],bw]); continue
            hi=span(y-bw,y+bw); lo=span(y-j-bw,y-j+bw); l,r=lo[0]+bw,hi[1]-bw; k=i*(r-l)*.05
            if first is None: first=l+(r-l)*.46
            m=min(max(first,l+4+k),r-j-4); bl.append([[[l+k,y-j],[m,y-j],[m+j,y],[r,y]],bw])
    def mod(a,b,x,wish,sk):
        hh=b-a; s2=hh*sk; w=x[1]-x[0]-s2; n=max(3,int(round(w/wish))); return [x[0],a,0.,n,(w-1.2*(n-1))/n,hh,s2,1]
    if h>=64:
        f=lambda a,b:(y1-h*b+g/2,y1-h*a-g/2); a,b=f(0,.36); bars(a-0,b+g/2,3,min(3.4,(b-a)*.09)); a,b=f(.36,.66); x=span(a,b); L['red']=mod(a,b,x,1e9 if 0 else (x[1]-x[0])/4.6,.32); L['red'][3]=4; w=x[1]-x[0]-L['red'][6]; L['red'][4]=(w-3.6)/4
        a,b=f(.66,.80); L['amber']=mod(a,b,span(a,b),7.5,.5); a,b=f(.80,1); b0=a; x=span(a,b); wd=x[1]-x[0]; hy=(b-a)/2; r=wd*.23; L['rev']=[x[1]-r,a+hy,r-.5,hy-.4]; bw=min(10,wd*.21); L['badge']=[x[0]+bw+1.5,a+hy,bw,bw*.26]
        mid=(x[0]+2*bw+4,x[1]-2*r-2.5); 
        if mid[1]-mid[0]>7: L['refl']=[(mid[0]+mid[1])/2,a+hy,(mid[1]-mid[0])/2,min(hy-.4,3)]
    else:
        k=.42 if h>=34 else .30; n=2 if h>=34 else 1; bars(y1-h*k+g/2,y1,n,min(2.8,h*.05)); a,b=y0,y1-h*k-g/2; x=span(a,b); wd=x[1]-x[0]-2*g
        c1=x[0]+wd*.38; c2=c1+g+wd*.36; L['red']=mod(a,b,(x[0],c1),wd*.095,.4); L['amber']=mod(a,b,(c1+g-(b-a)*.4+1,c2),7.5,.4); hy=(b-a)/2; r=(x[1]-c2-g)/2; cx=x[1]-r
        if h>=34: q=hy*.52; L['rev']=[cx,b-q,r,q]; w=min(10,r); L['badge']=[cx,a+(hy*2-2*q-2)/2,w,min(2.6,w*.26)]
        else: q=r*.42; L['rev']=[cx-r+q,a+hy,q,hy]; w=r-q-1.5; L['badge']=[cx+r-w,a+hy,w,w*.26]
    L['blades']=[[np.round(v,1).tolist(),round(float(w),2)] for v,w in bl]; L['red']=[round(float(v),2) for v in L['red']]; L['amber']=[round(float(v),2) for v in L['amber']]
    for k in ('rev','badge','refl'):
        if k in L: L[k]=np.round(L[k],1).tolist()
    L['n']=round(float(W),1); return L
def solve(a):
    side,car,pack=a; x=FL[side][car]; P,W=frontpoly(x)
    if side=='R' and pack=='dual' and car not in ('350Z','G35'): return a,bands(P)
    PW=P[:,0].max(); H=P[:,1].max(); gx,gy=np.meshgrid(np.arange(0,PW+1,STEP),np.arange(0,H+1,STEP)); G=np.c_[gx.ravel(),gy.ravel()]; D=sd(P,G); NX,NY=gx.shape[1],gx.shape[0]; T=2*D.max(); rear=side=='R'
    rng=np.random.default_rng(3); bw=float(np.clip(T*.05,1.7,3.1)); best=None
    def fits(E,q,o): # smallest free distance of a shape (points q) placed at every origin o
        z=o[:,None]+q[None]; i=np.rint(z/STEP).astype(int); bad=(i[...,0]<0)|(i[...,0]>=NX)|(i[...,1]<0)|(i[...,1]>=NY); k=np.clip(i[...,1],0,NY-1)*NX+np.clip(i[...,0],0,NX-1); v=E[k]; v[bad]=-9; return v.min(1)
    ring=lambda hu,m=5:np.concatenate([p+(r-p)*np.linspace(0,1,m)[:-1,None] for p,r in zip(hu,np.roll(hu,-1,0))])
    # equal-pitch rows: angle follows the horizon or an edge of the lamp
    S=simplify(P,6); ed=[np.arctan2(*(S[(i+1)%6]-S[i])[::-1]) for i in range(6) if np.linalg.norm(S[(i+1)%6]-S[i])>30]; ang=[0.]+[((t+np.pi/2)%np.pi)-np.pi/2 for t in ed]; ang=[t for t in ang if abs(t)<1.0]
    # light blades: straight lines parallel to the lamp's own edges
    cand=[]
    if pack!='tri':
        for k in (4,5,6):
            V=inset(simplify(P,k),bw+3.8); 
            if len(V)<3 or sd(P,V).min()<bw+2: V=inset(simplify(P,k),bw+5.5)
            C=np.r_[V,V[:1]]; per=np.linalg.norm(np.diff(C,axis=0),axis=1).sum()
            for s0 in np.arange(0,per,per/28):
                for L in PW/160*np.array((90,115,140,165) if pack=='dual' else (80,105,130)):
                    if L>per*.62: continue
                    B=sub(V,s0,s0+L); t=turns(B); seg=np.linalg.norm(np.diff(B,axis=0),axis=1)
                    if not 1<=len(t)<=3 or max(t)>125 or min(t)<9 or seg.min()<9: continue
                    q=np.concatenate([p+(r-p)*np.linspace(0,1,12)[:,None] for p,r in zip(B,B[1:])])
                    if sd(P,q).min()<bw+2.4: continue
                    sharp=max(t); low=(H-q[:,1].mean())/H; bs=.10*L*160/PW-.012*max(0,sharp-95)*10+5*low+(3 if sharp>45 else 0)
                    BB=[[B,bw]]; dd=dline(B,G)-bw-1.3
                    if pack=='super': # second, thin line at an equal distance inside
                        off=bw+3.8+bw+1.3+1.6+1.6; V2=inset(simplify(P,k),off); 
                        i2=[]; 
                        for p in B: # same corners on the inner line
                            i2.append(p)
                        nrm=lambda d:np.array([-d[1],d[0]]); ds=[un(r-p) for p,r in zip(B,B[1:])]; o2=2*bw+4.6-bw+.6; N=[]
                        for i,p in enumerate(B):
                            if i==0: N.append(p+nrm(ds[0])*o2)
                            elif i==len(B)-1: N.append(p+nrm(ds[-1])*o2)
                            else: m=nrm(ds[i-1])+nrm(ds[i]); N.append(p+m/(m@nrm(ds[i]))*o2)
                        N=np.array(N); 
                        if any((N[i+1]-N[i])@ds[i]<4 for i in range(len(ds))): continue
                        q=np.concatenate([p+(r-p)*np.linspace(0,1,12)[:,None] for p,r in zip(N,N[1:])])
                        if sd(P,q).min()<4.5: continue
                        BB.append([N,1.1]); dd=np.minimum(dd,dline(N,G)-1.1-1.1)
                    cand.append((bs,BB,dd))
        cand.sort(key=lambda c:-c[0])
        idx=np.unique(np.r_[np.arange(min(14,len(cand))),rng.choice(len(cand),min(26,len(cand)),replace=False)]) if cand else []; cand=[cand[i] for i in idx]
    else: cand=[(0,[],np.full(len(G),99.))]
    m0=float(np.clip(T*(.13 if rear else .10),4,12 if rear else 8.2)); nl={'dual':(2,0),'tri':(3,3),'super':(1,1)}[pack][rear]
    for bs,BB,db in cand:
        E=np.minimum(D-4.2,db-1.5) # free distance
        rows=[]
        for th in ang:
            for w,h,n,lines in ((.78,1,5,2),(.78,1,6,1),(.78,1,5,1),(.78,1,4,1),(.78,.8,4,1),(.7,.7,4,1),(.7,.6,4,1)):
                w,h=m0*w,m0*h; sk=h*.6; tall=h*lines+1.2*(lines-1)
                hu=rowhull(np.zeros(2),th,n,w,tall,sk*lines,1.5); pick=G[E>2.5]
                if not len(pick): continue
                v=fits(E,ring(hu),pick); g2=np.where(v>.4)[0]
                if len(g2)>12: g2=g2[rng.choice(len(g2),12,replace=False)]
                for j in g2: rows.append((n*lines*w*h/60,pick[j],th,n,w,h,sk,lines,hu+pick[j]))
        rows.sort(key=lambda r:-r[0]); rows=rows[:3]+[rows[i] for i in rng.choice(len(rows),min(13,len(rows)),replace=False)] if rows else []
        for r in rows:
            E2=np.minimum(E,-sd(r[8],G)-1.5); les=[]; sc=bs+min(r[0],8)*1.0
            E3=E2.copy()
            if nl:
                U=bw*.75; extra=(1.6 if pack!='tri' else 1.6+2*(U+1.0)+.5)
                if pack=='tri' :
                    # equal lenses: largest radius for which three fit
                    ok=None
                    for R in np.arange(26,5,-1.):
                        E4=E2.copy(); c=[]; sp=2*(R+extra)+.4; oo=G[E2>=R+extra-1.5]
                        if len(oo):
                            z=max(((fits(E2,np.array([[0,0],[np.cos(t),np.sin(t)],[2*np.cos(t),2*np.sin(t)]])*pp,oo),t,pp) for t in np.radians(np.arange(-90,91,7.5)) for pp in (sp,sp*1.12)),key=lambda z:z[0].max()); j=int(z[0].argmax())
                            if z[0][j]>=R+extra-1.5: c=[oo[j]+np.array([np.cos(z[1]),np.sin(z[1])])*z[2]*i for i in range(3)]
                            for p2 in c: E4=np.minimum(E4,np.linalg.norm(G-p2,axis=1)-R-extra-.8)
                        if len(c)==nl: ok=(R,c,E4); break
                    if not ok: continue
                    R,c,E3=ok; les=[[*p,R] for p in c]; sc+=R*nl*1.1; 
                else:
                    top=27 if nl==2 else 30
                    for k in range(nl):
                        i=E3.argmax(); R=min(E3[i]-1.6+1.0,top*(1 if not k else .9)); 
                        if R<7: break
                        # keep it near the roomiest spot, against the edge side
                        les.append([*G[i],R]); E3=np.minimum(E3,np.linalg.norm(G-G[i],axis=1)-R-1.6-2)
                    if len(les)<nl: continue
                    rr=[l[2] for l in les]; sc+=1.0*sum(rr)+(-.7*abs(rr[0]-rr[-1]))
            # small rectangles: badge, then the rear lamp's red modules, reversing block, reflector
            rec={}; 
            wants=[('badge',10,2.6)]
            if rear: wants=[('rev',m0*1.1,m0*.55)]+wants+[('refl',7,2.4)]
            if rear and pack in('dual',): 
                got=None
                for th in ang:
                    for kf in (2.2,1.8,1.5,1.2,1.0):
                        w,h=m0*.8,m0*kf; sk=h*.5; pick=G[E3>2.2]
                        hu=rowhull(np.zeros(2),th,4,w,h,sk,1.5)
                        if not len(pick): continue
                        v=fits(E3,ring(hu),pick); j=int(v.argmax())
                        if v[j]>.4 and (got is None or w*h>got[0]): got=(w*h,pick[j],th,4,w,h,sk,1,hu+pick[j])
                    if got and got[0]>m0*m0*1.7: break
                if not got: continue
                sc+=min(4*got[0]/60,14)*1.2; E3=np.minimum(E3,-sd(got[8],G)-1.5)
            else: got=None
            bad=0
            for nm,w,h in wants:
                f=None
                for k in (1,.85,.7,.58):
                    w1,h1=w*k,h*k; q=np.array([[sx*w1,sy*h1] for sx in (-1,-.5,0,.5,1) for sy in (-1,0,1)]); ok=np.where(E3>h1+.8)[0]; bs2=None
                    if not len(ok): continue
                    v=fits(E3,q,G[ok]); j=int(v.argmax())
                    if v[j]>1.2: bs2=(v[j],G[ok[j]])
                    if bs2: f=[*bs2[1],w1,h1]; break
                if f: rec[nm]=f; sc+=2.5*k; c=np.array(f[:2]); E3=np.minimum(E3,np.maximum(np.abs(G[:,0]-c[0])-f[2],np.abs(G[:,1]-c[1])-f[3])-2.6)
                elif nm!='refl': bad+=6
            sc-=bad
            if best is None or sc>best[0]: best=(sc,BB,r,les,rec,got)
    if best is None: return a,None
    sc,BB,r,les,rec,got=best; bl=[[np.round(b,1).tolist(),round(float(w),2)] for b,w in BB]
    if pack=='tri':
        U=bw*.75
        for i,(cx,cy,R) in enumerate(les): a1=R+1.6+U+1.2; k=.414*a1; bl.append([np.round(np.array([[-a1,k*1.5],[-a1,-k],[-k,-a1],[k,-a1],[a1,-k],[a1,k*1.5]])+[cx,cy],1).tolist(),round(U,2)])
    f1=lambda r:[*np.round(r[1],1).tolist(),round(float(r[2]),4),r[3],round(r[4],2),round(r[5],2),round(r[6],2),r[7]]
    return a,dict(lens=np.round(les,1).tolist(),blades=bl,amber=f1(r),red=f1(got) if got else None,**{k:np.round(v,1).tolist() for k,v in rec.items()},n=round(float(PW),1),s=round(float(sc),1))
def draw(im,D,x,y,s,side,car,L):
    P,W=frontpoly(FL[side][car]); s=min(s,235/P[:,1].max()); f=lambda p:(x+p[0]*s,y-p[1]*s); D.polygon([f(p) for p in P],fill=(28,30,36),outline=(150,160,175)); rc=(255,60,60) if side=='R' else (225,240,255)
    if not L: D.text((x,y),car+' NONE',fill='red'); return
    for i,(V,w) in enumerate(L['blades']): D.line([f(p) for p in V],fill=(90,150,255) if i and len(V)<6 and side=='F' else rc,width=max(2,int(2*w*s)))
    for cx,cy,R in L['lens']: a,b=f((cx,cy)); R*=s; D.ellipse((a-R,b-R,a+R,b+R),outline=rc,width=2); D.ellipse((a-R*.6,b-R*.6,a+R*.6,b+R*.6),fill=(70,90,130) if side=='F' else (120,20,25))
    def rows(r,col):
        X,Y,th,n,w,h,sk,li=r; n=int(n); li=int(li); c,q=np.cos(th),np.sin(th)
        for l in range(li):
            for p in row(np.array([X,Y])+np.array([-q,c])*(h+1.2)*l+np.array([c,q])*sk*l,th,n,w,h,sk): D.polygon([f(v) for v in p],fill=col)
    rows(L['amber'],(255,160,30))
    if L.get('red'): rows(L['red'],(255,40,40))
    for k,c in (('badge',(120,220,255)),('rev',(240,240,240)),('refl',(150,20,30))):
        if k in L: X,Y,w,h=L[k]; D.polygon([f(p) for p in ((X-w,Y-h),(X+w,Y-h),(X+w,Y+h),(X-w,Y+h))],fill=c)
    D.text((x,y+4),'%s %s %.0fmm'%(car,L.get('s',''),W*1000),fill='white')
if __name__=='__main__':
    from multiprocessing import Pool; from PIL import Image,ImageDraw
    jobs=[(s,c,p) for p in (sys.argv[1:] or ['dual','tri','super']) for s in 'FR' for c in FL[s]]
    with Pool(8) as p: res=p.map(solve,jobs,chunksize=1)
    try: A=json.load(open(O+'layouts.json'))
    except Exception: A={}
    for (s,c,p),L in res: A.setdefault(p,{}).setdefault(s,{})[c]=L
    json.dump(A,open(O+'layouts.json','w'))
    for p in A:
        im=Image.new('RGB',(2000,2000),(12,13,16)); D=ImageDraw.Draw(im); k=0
        for s in 'FR':
            for c in FL[s]: draw(im,D,k%8*248+8,k//8*330+280,1.45,s,c,A[p][s][c]); k+=1
        im.save(O+'layouts_%s.png'%p)
    # compact plan for the widget
    if all(k in A for k in ('dual','tri','super')):
        rd=lambda v:round(v,2) if isinstance(v,float) else [rd(x) for x in v] if isinstance(v,list) else v
        PL={p:{s:{c:{k:(rd(v) if k not in('amber','red') else [rd(v)] if v else None) for k,v in L.items() if k!='s' and v} for c,L in A[p][s].items()} for s in 'FR'} for p in A}
        json.dump(PL,open(O+'plan.json','w'),separators=(',',':'))
        FC={s:{c:dict(edge=x['edge'],rim=x['rim'],dome=x['dome']) for c,x in FL[s].items()} for s in 'FR'}; json.dump(FC,open(O+'fleetc.json','w'),separators=(',',':'))
        print(os.path.getsize(O+'plan.json'),os.path.getsize(O+'fleetc.json'))
    print({(s,c,p) for (s,c,p),L in res if not L})
