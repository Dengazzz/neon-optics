# aggressive packs: every lamp is drawn from the shape of its own opening -> out/aero.json, out/aero_<pack>.png
import sys,os; os.environ['OPENBLAS_NUM_THREADS']='1'
from layout import *; import contourpy
ST=.5; rot=lambda a:np.array([[np.cos(a),np.sin(a)],[-np.sin(a),np.cos(a)]]) # row vectors
# original round tail lamps, read off the stock lamps: centre and radius in parts of the box, outer end first, top first
ROUND=dict(GTO=((92,108,53),(178,56,31),(197,125,31),271,178),RSX=((91,38,32),(172,38,32),270,76),LANCEREVO8=((71,48,32),(147,48,34),(198,89,28),269,128),IS300=((149,82,62),(114,182,14),(208,182,14),268,206),SKYLINE=((95,75,55),(204,88,42),269,155),SUPRA=((47,33,25),(105,33,27),(165,33,27),(225,33,27),270,62),TIBURON=((115,63,42),(175,136,29),268,183),SENTRA=((140,128,66),(205,176,26),269,227),RX8=((188,58,45),(109,57,20),(60,57,20),271,106),IMPREZAWRX=((205,122,40),(166,58,26),(98,58,26),269,170),RX7=((214,52,40),(132,52,40),(58,54,31),270,104))
def simp(R,t): # Douglas-Peucker for a closed ring
    R=R[:-1] if np.allclose(R[0],R[-1]) else R
    if len(R)<4: return R
    i=int(np.argmax(np.linalg.norm(R-R.mean(0),axis=1))); R=np.roll(R,-i,0); j=int(np.argmax(np.linalg.norm(R-R[0],axis=1)))
    return np.r_[dp(R[:j+1],t)[:-1],dp(np.r_[R[j:],R[:1]],t)[:-1]]
def dp(P,t):
    if len(P)<3: return P
    a,b=P[0],P[-1]; d=b-a; l=np.linalg.norm(d); e=np.abs(x2(d,(P-a).T))/l if l>1e-6 else np.linalg.norm(P-a,axis=1); k=int(np.argmax(e))
    return np.array([a,b]) if e[k]<=t else np.r_[dp(P[:k+1],t)[:-1],dp(P[k:],t)]
class Lamp:
    def __init__(s,P):
        s.P=P; s.n=P[:,0].max(); s.h=P[:,1].max(); s.x=np.arange(-2,s.n+2.01,ST); s.y=np.arange(-2,s.h+2.01,ST); gx,gy=np.meshgrid(s.x,s.y); s.sh=gx.shape; s.G=np.c_[gx.ravel(),gy.ravel()]; s.D=sd(P,s.G); s.H=np.full(len(s.G),-99.); s.g=[]; s.eye=[]; s.inf=[]; s.mk=[]; s.rec={}
        s.T=2*s.D.max()
    def at(s,F,q): # bilinear
        q=np.atleast_2d(q); F=F.reshape(s.sh); a=np.clip((q[:,0]+2)/ST,0,s.sh[1]-1.001); b=np.clip((q[:,1]+2)/ST,0,s.sh[0]-1.001); i,j=a.astype(int),b.astype(int); u,v=a-i,b-j
        return (F[j,i]*(1-u)+F[j,i+1]*u)*(1-v)+(F[j+1,i]*(1-u)+F[j+1,i+1]*u)*v
    def tuck(s,q,m):
        q=np.array(q,float)
        for _ in range(60):
            d=s.at(s.D,q); bad=d<m
            if not bad.any(): break
            e=.6; g=np.c_[s.at(s.D,q+[e,0])-s.at(s.D,q-[e,0]),s.at(s.D,q+[0,e])-s.at(s.D,q-[0,e])]; g/=np.linalg.norm(g,axis=1)[:,None]+1e-9; q[bad]+=(g*(m-d)[:,None]*.7)[bad]
        return q
    def guide(s,V,w0,w1,kind,u0=0,u1=1,d=1.5,cut=None,ch=1.1,hole=True): # kind D drl, T drl and turn signal, A accent
        V=np.array(V,float); s.g.append([V,w0,w1,kind,u0,u1,d,cut])
        if hole: # channel around it, following the taper
            C0=fil(V,max(w0,w1)); a,dv=C0[:-1],np.diff(C0,axis=0); L=np.r_[0,np.cumsum(np.linalg.norm(dv,axis=1))]; best=np.full(len(s.G),-99.)
            for i in range(len(a)):
                t=np.clip(((s.G-a[i])@dv[i])/(dv[i]@dv[i]),0,1); r=(L[i]+t*np.linalg.norm(dv[i]))/L[-1]; best=np.maximum(best,w0+(w1-w0)*r+ch-np.linalg.norm(s.G-a[i]-t[:,None]*dv[i],axis=1))
            s.H=np.maximum(s.H,best)
        return V
    def poly(s,Q,off=0): s.H=np.maximum(s.H,sd(np.array(Q),s.G)+off)
    def circles(s,F,N,seed=1,row=0.): # N equal circles, as large as possible, inside the field F; row: how strongly they line up with the lamp
        rng=np.random.default_rng(seed); ok=s.G[F>.35*F.max()]; q=ok[rng.integers(len(ok),size=(160,N))]; ax=s.ax
        def val(q):
            f=s.at(F,q.reshape(-1,2)).reshape(-1,N); m=f.min(1); f0=np.minimum(f,1e9).mean(1)
            for i in range(N):
                for j in range(i): m=np.minimum(m,np.linalg.norm(q[:,i]-q[:,j],axis=1)/2.04)
            if N>1 and row: z=q@np.array([-ax[1],ax[0]]); m=m-row*z.std(1)
            return m+.03*f0
        v=val(q)
        for k in range(320):
            t=q+rng.normal(size=q.shape)*(s.n*.09*(1-k/330)**2+.15)*(rng.random((len(q),N,1))<.7); w=val(t); b=w>v; q[b]=t[b]; v[b]=w[b]
        q=q[np.argmax(v)]; f=s.at(F,q); r=f.min()
        for i in range(N):
            for j in range(i): r=min(r,np.linalg.norm(q[i]-q[j])/2.04)
        return q[np.argsort(q@ax)],float(r)
    def top(s,m,x0,x1,tol=1.3,low=False): # the upper (or lower) edge, `m` inside, as few straight pieces as possible
        F=s.D.reshape(s.sh); o=[]
        for i,x in enumerate(s.x):
            k=np.nonzero(F[:,i]>=m)[0]
            if len(k): o.append((x,s.y[k[0] if low else k[-1]]))
        o=np.array(o); a,b=o[0,0],o[-1,0]; o=o[(o[:,0]>=a+(b-a)*x0)&(o[:,0]<=a+(b-a)*x1)]; return dp(o,tol)
    def inner(s,m,tol=1.2): # closed contour `m` inside
        R=max(contourpy.contour_generator(s.x,s.y,s.D.reshape(s.sh)).lines(m),key=len); R=simp(np.array(R),tol); return R if sum(x2(a,b) for a,b in zip(R,np.roll(R,-1,0)))>0 else R[::-1]
def cutring(R,p0,p1): # part of a closed ring from the place nearest p0 to p1, counter-clockwise
    C=np.r_[R,R[:1]]; l=np.r_[0,np.cumsum(np.linalg.norm(np.diff(C,axis=0),axis=1))]; t=np.linspace(0,l[-1],1500); D=np.c_[np.interp(t,l,C[:,0]),np.interp(t,l,C[:,1])]; a,b=[t[np.argmin(np.linalg.norm(D-np.array(p),axis=1))] for p in(p0,p1)]; b=b if b>a else b+l[-1]
    pt=lambda s:np.array([np.interp(s%l[-1],l,C[:,k]) for k in(0,1)]); return np.array([pt(a)]+[C[i%len(R)] for k in range(2) for i in range(len(R)) if a+2.5<l[i]+k*l[-1]<b-2.5]+[pt(b)])
def cutline(V,a,b):
    V=np.array(V); l=np.r_[0,np.cumsum(np.linalg.norm(np.diff(V,axis=0),axis=1))]; pt=lambda s:np.array([np.interp(s,l,V[:,k]) for k in(0,1)]); a,b=a*l[-1],b*l[-1]; return np.array([pt(a)]+[V[i] for i in range(len(V)) if a+1.5<l[i]<b-1.5]+[pt(b)])
HOOK=dict( # paths around an eye, unit circle, x towards the outer end of the lamp
 m4=[(-1.0,.02),(-.52,-.72),(.50,-.72),(1.0,.0),(.70,.80)], m4in=[(-1.75,.02),(-1.0,.02),(-.50,-.72),(.50,-.72),(1.0,.0),(.70,.80)],
 hex=[(-.92,-.22),(-.50,-.84),(.50,-.84),(1.0,.0),(.62,.80)],
 oct=[(-.60,.80),(-.98,.40),(-.98,-.40),(-.55,-.80),(.55,-.80),(.98,-.40),(.98,.40),(.60,.80)],
 tri=[(1.0,.74),(.60,-.72),(-.98,-.72)], cee=[(-1.05,.80),(.42,.80),(.95,.34),(.95,-.34),(.42,-.80),(-1.05,-.80)])
SIGN=dict( # one lamp nobody else has: brow, hook, eyes, accent, extra
 F={'3000GT':('split','oct',2,'fang','claws'),'350Z':('full','tri',2,'x','dash'),'A3':('full','cee',2,'','dash'),'CELICA':('edge','m4',2,'fang','dash'),'CIVIC':('split','hex',2,'x','low'),'ECLIPSE':('full','tri',3,'',''),'ESCALADE':('split','cee',2,'x','low'),'FOCUS':('edge','hex',2,'x',''),'G35':('full','m4',2,'fang','claws'),'GOLF':('split','oct',2,'x','low'),'GTO':('edge','cee',2,'',''),'IMPREZAWRX':('edge','cee',2,'fang','low'),'IS300':('split','tri',2,'fang','dash'),'LANCEREVO8':('evo','',2,'fang',''),'MIATA':('edge','oct',2,'x',''),'MUSTANGGT':('split','oct',2,'','claws'),'NAVIGATOR':('full','cee',2,'x','dash'),'PEUGOT':('edge','m4',2,'x','claws'),'RSX':('split','m4',2,'fang','low'),'RX7':('split','hex',2,'fang','claws'),'RX8':('edge','tri',2,'x','claws'),'SKYLINE':('full','cee',2,'','dash'),'SUPRA':('split','oct',3,'fang','low'),'TIBURON':('full','hex',2,'fang','dash'),'TT':('split','cee',3,'x','')},
 R={'MUSTANGGT':'tri','ECLIPSE':'arrow','RX7':'inf','240SX':'claw','3000GT':'evo','350Z':'arrow','A3':'hex','CELICA':'evo','CIVIC':'claw','ESCALADE':'tri','FOCUS':'arrow','G35':'evo','GOLF':'inf','GTO':'inf','IMPREZAWRX':'inf','IS300':'inf','LANCEREVO8':'inf','MIATA':'inf','NAVIGATOR':'claw','PEUGOT':'arrow','RSX':'inf','RX8':'inf','SENTRA':'inf','SKYLINE':'inf','SUPRA':'inf','TIBURON':'inf','TT':'hex'})
PACK=dict(xray=('full','m4',2,'x',''),hexa=('full','hex',2,'dbl',''),apex=('edge','oct',2,'','low'),trident=('split','tri',3,'','mark'),claw=('','ring',1,'','claws'),bracket=('','cee',2,'','out'),slash=('evo','',2,'',''))
REARP=dict(xray='evo',hexa='hex',apex='inf',trident='tri',claw='claw',bracket='inf',slash='arrow')
def bw_of(L): return float(np.clip(L.T*.042,1.35,2.7))
def browof(L,m):
    V=L.top(m,.0,.97,tol=max(1.6,L.T*.075)); k=lambda a,b:np.degrees(np.arctan2(b[1]-a[1],b[0]-a[0]))
    while len(V)>2 and k(V[0],V[1])>48 and (V[1]-V[0])[0]<.3*L.n: # a short steep start: only its last bit stays, as a claw towards the grille
        d=np.linalg.norm(V[1]-V[0]); V=V[1:] if d<6 else np.r_[[V[1]+(V[0]-V[1])*min(1,5./d)],V[1:]]; 
        if d>=6: break
    while len(V)>2 and k(V[-2],V[-1])<-42 and (V[-1]-V[-2])[0]<.3*L.n: V=V[:-1]
    return np.array(V)
def fill(L,F,N): # equal cells that fill the free room; in a long lamp they are stretched along it
    q,C=L.circles(F,N,row=.12); best=(C*C,q,C,1.)
    R=max(contourpy.contour_generator(L.x,L.y,F.reshape(L.sh)).lines(0.),key=len); R=simp(np.array(R),.3)
    for sx in(1.2,1.42):
        P2=R/[sx,1]; M=Lamp.__new__(Lamp); M.n=L.n/sx; M.h=L.h; M.x=np.arange(-2,M.n+2.01,1.); M.y=np.arange(-2,M.h+2.01,1.); gx,gy=np.meshgrid(M.x,M.y); M.sh=gx.shape; M.G=np.c_[gx.ravel(),gy.ravel()]; M.ax=un(L.ax/[sx,1]); M.at=lambda F2,p:bil(M,F2,p); q,C=Lamp.circles(M,sd(P2,M.G),N,row=.12)
        if C*C*sx*.93>best[0]: best=(C*C*sx*.93,q*[sx,1],C,sx)
    return best[1:]
def bil(M,F,q):
    F=F.reshape(M.sh); i=np.clip(np.rint(q[:,0]+2).astype(int),0,M.sh[1]-1); j=np.clip(np.rint(q[:,1]+2).astype(int),0,M.sh[0]-1); return F[j,i]
def front(L,car,pack):
    brow,hook,N,acc,extra=SIGN['F'][car] if pack=='sign' else PACK[pack]; w=bw_of(L); m=w+3.4; V=None; F=L.D-4.2
    V=browof(L,m) if brow!='evo' else None
    if brow in('full','edge','split'):
        if brow=='edge': # runs over the outer corner and down its side
            R=L.inner(m); a=R[np.argmin(R@L.ax)]; b=R[np.argmax(R[:,0]*1.0-R[:,1]*.9)]; V=cutring(R,b,V[0])[::-1]; V=cutline(V,.03,.86)
        V=np.array(V)
        F=np.minimum(F,dline(V,L.G)-w-3.2)
        if L.T<34 and N>2: N=2
        if brow=='split':
            k=3 if N!=2 or L.n>120 else 2
            for i in range(k): L.guide(cutline(V,(i+.06)/k,(i+.90)/k),w*1.25,w*1.0,'T',i/k,(i+1)/k,cut=(.55,1.))
        else: L.guide(V,w*1.0,w*.72,'T')
    if brow=='evo':
        R=L.inner(m); c=R.mean(0); tip=R[np.argmin(R@L.ax)]; bot=L.top(m,.0,1.,low=True); p=cutline(bot,.60,.98)[0]; q=V if V is not None else L.top(m,.03,.5)[0]
        A=cutring(R,p,q); L.guide(A,w*.8,w*1.15,'T',1,0); lo=cutline(bot,.06,.44); e=lo[-1]; lo=np.r_[lo,[e+np.array([.115*L.n*.55,L.T*.17])]]; L.guide(L.tuck(lo,m),w*1.0,w*.6,'D')
        F=np.minimum(np.minimum(F,dline(A,L.G)-w-2.5),dline(lo,L.G)-w-1.5)
    claws=extra in('claws',); full=F.copy()
    if claws: # lens outside, slanted bars inside
        s=L.G@L.ax; lo,hi=(L.P@L.ax).min(),(L.P@L.ax).max(); F=np.where(s>lo+(hi-lo)*(.50 if N==1 else .36),F,F-99)
        F=np.minimum(F,s-(lo+(hi-lo)*(.44 if N==1 else .30)))
    if extra in('out','dash','mark'): # keep the outer corner for a bracket or dashes
        s=L.G@L.ax; lo,hi=(L.P@L.ax).min(),(L.P@L.ax).max(); lim=lo+(hi-lo)*(.80 if extra=='out' else .87); F=np.minimum(F,lim-s)
    q,C,sx=(*L.circles(F,N,row=.12),1.) if hook=='ring' else fill(L,F,N); C=min(C,L.T*.46); th=L.th
    inner_first=q
    for i,c in enumerate(q):
        Rm=rot(th); put=lambda a:np.array(a,float)*[C*sx,C]@Rm+c; r=C*(.74 if hook in('m4','hex','cee','oct') else .70 if hook=='ring' else .66 if hook else .92); own=np.full(len(L.G),-99.); H0=L.H; L.H=own
        if hook=='ring': t=np.linspace(0,2*np.pi,41); L.guide(np.c_[np.cos(t),np.sin(t)]*C*.86+c,w*.8,w*.8,'D',d=2.5)
        elif hook:
            pts=HOOK['m4in' if hook=='m4' and i==0 and L.at(L.D,put([(-1.75,.02)]))[0]>w+3 else hook]; pts=np.array(pts)*(.90 if hook!='tri' else .95)
            X=L.tuck(put(pts),w+2.8); ww=w*(.62 if acc=='dbl' else .95); L.guide(X,ww*.8 if hook in('m4','tri') else ww,ww*1.12,'D',d=2.5)
            if acc=='dbl': X2=c+(X-c)*.83; L.guide(X2,ww*.8,ww*.9,'D',d=3.5)
        Hg=L.H
        # the opening: everything between the hook and the lens, cut by a slanted lid
        L.H=np.maximum(L.H,r+1.5-np.linalg.norm(L.G-c,axis=1)); 
        if hook and hook!='ring': hp=L.g[-1][0]; hu=np.r_[hp,[c]]; L.H=np.maximum(L.H,sd(hull(np.r_[hp,c+[(r+1)*np.array([np.cos(t),np.sin(t)]) for t in np.linspace(0,6.28,17)]]),L.G)+.2)
        if hook!='ring' or pack!='claw':
            sl=th+(.34 if pack!='apex' else .16); up=np.array([-np.sin(sl),np.cos(sl)]); lid=(.42 if pack=='slash' else .50 if pack in('xray','sign') else .74 if pack!='apex' else .86)*r; L.H=np.minimum(L.H,lid-(L.G-c)@up)
        L.H=np.maximum(L.H,Hg); L.H=np.minimum(L.H,L.D-2.6); own=L.H; L.H=np.maximum(H0,own)
        rad=[]
        for a in np.arange(40)*np.pi/20:
            t=np.arange(r,C*sx*1.32,.5); z=L.at(own,c+t[:,None]*[np.cos(a),np.sin(a)]); k=np.nonzero(z<0)[0]; rad.append(float(t[k[0]] if len(k) else t[-1]))
        L.eye.append([*c,r,*rad])
        if acc=='x':
            for sg in(1,-1): L.guide(put(np.array([(-.56,.32),(-.29,.09),(.29,.09),(.56,.32)])*[1/sx,sg]*.92),C*.040,C*.040,'A',d=-1.5,hole=False)
        if acc=='fang': L.guide(put([(-.62,-.02),(-.12,-.15),(.50,.16)]),C*.05,C*.018,'A',d=-1.0,hole=False)
    free=lambda:np.minimum(L.D-3.2,-L.H-1.5)
    if claws:
        bars(L,free(),un(np.array([.62,1.])),float(min(c0@un(np.array([1.,-.62])) for c0 in q)),L.T*(.085 if N==1 else .05),'T')
    if extra=='low':
        B=L.top(w*.6+3.2,.10,.86,low=True); f=dline(B,L.G); z=L.at(free(),B)
        if z.min()>-1.5: L.guide(B,w*.35,w*.5,'A',d=1.5)
        else:
            t=cutline(B,.0,.40)
            if L.at(free(),t).min()>-.6: L.guide(t,w*.35,w*.5,'A',d=1.5)
    if extra in('out','dash','mark'):
        R=L.inner(w+3.2); s=(L.P@L.ax); f=free(); e=max(float(c0@L.ax)+C for c0 in q); hi=s.max()
        if extra=='out':
            far=R[np.argmax(R@L.ax)]; up=np.array([-L.ax[1],L.ax[0]]); dense=np.array([p for p in L.G[(np.abs(L.D-(w+3.2))<.4)&(L.G@L.ax>e+w+1.5)]])
            if len(dense)>6:
                t=dense[np.argmax(dense@up-.5*(dense@L.ax))]; b=dense[np.argmin(dense@up+.5*(dense@L.ax))]; L.guide(cutring(R,b,t),w*.9,w*.9,'T',d=1.5); f=free()
        # three short dashes in what is left
        band=(L.G@L.ax>e+1.2); z=np.where(band,f,-9); k=int(np.argmax(z)); 
        if z[k]>2.2:
            c0=L.G[k]; r=z[k]; lw=min(w*.55,r*.20); 
            for j,sz in zip((-1,0,1),(.55,.8,.55)):
                o=c0+np.array([-L.ax[1],L.ax[0]])*j*r*.62; L.guide(np.array([o-L.ax*r*sz,o+L.ax*r*sz]),lw,lw,'T' if extra!='mark' else 'M',d=1.5,cut=(.4,1.))
    finish(L,False)
def fil(V,w): # corners become arcs: a kink gets a small radius, a gentle bend one long curve. The same code runs in the widget
    n=len(V)
    if n<3 or n>20: return V
    o=[V[0]]
    for i in range(1,n-1):
        a,b,c=V[i-1],V[i],V[i+1]; l1,l2=np.linalg.norm(b-a),np.linalg.norm(c-b); d1,d2=(b-a)/l1,(c-b)/l2; g=float(np.arccos(np.clip(d1@d2,-1,1)))
        if g<.03: o.append(b); continue
        t=.47*min(l1,l2) if g<.38 else min(.30*min(l1,l2),w*.95+.5); k=int(np.ceil(g/.07))+1; p,q=b-d1*t,b+d2*t
        for j in range(k+1): u=j/k; o.append(p*(1-u)**2+b*2*u*(1-u)+q*u*u)
    o.append(V[-1]); return np.array(o)
def bars(L,f,dr,lim,ww,kind,k=3,d=1.0): # three parallel slanted blades in the free room, as long as the room lets them
    nn=np.array([dr[1],-dr[0]]); pr=L.P@nn; off=np.arange(pr.min(),min(pr.max(),lim),1.); t=np.arange(-250,320,.5); S=[]
    for o in off:
        p=nn*o+t[:,None]*dr; inb=(p[:,0]>0)&(p[:,1]>0)&(p[:,0]<L.n)&(p[:,1]<L.h); z=np.nonzero(inb)[0]; z=z[L.at(f,p[z])>ww+.7]
        if not len(z): S.append((0,None,None)); continue
        z=max(np.split(z,np.nonzero(np.diff(z)>1)[0]+1),key=len); S.append((len(z)*.5,p[z[0]],p[z[-1]]))
    l=np.array([x[0] for x in S]); best=None
    for n in range(k,0,-1):
        for g in np.arange(ww*2.9,ww*4.4,1.):
            for i in range(len(off)):
                j=[int(round(i+q*g)) for q in range(n)]
                if j[-1]>=len(off): break
                m=l[j]
                if m.min()<max(ww*3.0,m.max()*.38): continue
                v=m.sum()*(1+.25*n)+g
                if best is None or v>best[0]: best=(v,j)
        if best: break
    if best is None: return 0
    for i,j in enumerate(best[1]): L.guide(np.array([S[j][1],S[j][2]]),ww,ww*.8,kind,i/len(best[1]),(i+1)/len(best[1]),d=d,cut=(1.,.0) if 0 else tuple(L.ax))
    return len(best[1])
def shift(V,o): # parallel line, to the left of the run
    d=[un(b-a) for a,b in zip(V,V[1:])]; out=[]
    for i in range(len(V)):
        a=d[max(0,i-1)]; b=d[min(len(d)-1,i)]; m=np.array([-(a[1]+b[1]),a[0]+b[0]]); out.append(V[i]+m*o/max(.35,(m@np.array([-a[1],a[0]]))))
    return np.array(out)
def hull(P):
    P=sorted(map(tuple,P)); 
    def half(P):
        o=[]
        for p in P:
            while len(o)>1 and (o[-1][0]-o[-2][0])*(p[1]-o[-2][1])-(o[-1][1]-o[-2][1])*(p[0]-o[-2][0])<=0: o.pop()
            o.append(p)
        return o
    a,b=half(P),half(P[::-1]); return np.array(a[:-1]+b[:-1])
def rear(L,car,pack):
    k=SIGN['R'][car] if pack=='sign' else REARP[pack]; w=bw_of(L)*1.1; th=L.th; up=np.array([-L.ax[1],L.ax[0]])
    def rings(F,N):
        if car in ROUND:
            *cs,bx,by=ROUND[car]; s=L.n/bx; q=np.array([[(bx-a)*s,L.h*(1-b/by)] for a,b,_ in cs]); r=np.array([c*s for *_,c in cs]); q=L.tuck(q,3.2+r.min()*.8); r0=r.copy()
            for _ in range(200): # push apart and inwards until the original arrangement fits
                r=np.minimum(r0,L.at(L.D,q)-3.0)
                for i in range(len(q)):
                    for j in range(i):
                        d=q[i]-q[j]; l=np.linalg.norm(d); g=r[i]+r[j]+1.6-l
                        if g>0: q[i]+=d/l*g*.25; q[j]-=d/l*g*.25; r[i]-=g*.1; r[j]-=g*.1; r0[i]=max(r0[i]-g*.06,r[i]); r0[j]=max(r0[j]-g*.06,r[j])
            r=np.minimum(r,L.at(L.D,q)-3.0); return [(c,float(x)) for c,x in zip(q,r) if x>4]
        q,r=L.circles(F,N,row=.05); return [(c,r) for c in q]
    if k=='inf':
        long=np.ptp(L.P@L.ax)/L.T
        for c,r in rings(L.D-3.0,3 if long>3 else 2): L.inf.append([*c,r-1.0]); L.H=np.maximum(L.H,r-np.linalg.norm(L.G-c,axis=1))
    if car in ROUND and k!='inf': # as many circles as the original lamp, the blades of the pack live around them
        SH=dict(evo=(.60,(-.13,.05),[[(-.62,-.78),(.38,-.88),(.93,-.02),(.46,.84)],[(-.40,-.52),(.24,-.60),(.68,.0),(.36,.56)]]),arrow=(.62,(-.20,.10),[[(-.80,-.62),(.32,-.90),(.92,.05),(.52,.80)]]),hex=(.62,(0,0),[[(.0,.95),(-.80,.50),(-.82,-.46),(-.02,-.93),(.80,-.47)]]),tri=(.60,(-.12,.14),[[(-.80,-.56),(.40,-.90),(.84,.48)]]),claw=(.66,(-.28,0),[[(.20,-.93),(.80,.58)]]))[k]
        cs=rings(L.D-3.0,2); big=max(x for _,x in cs); q2=0
        for i,(c,R) in enumerate(cs):
            sm=R<.62*big or R<11; ro=.93 if sm else SH[0]; c2=c+(0 if sm else np.array(SH[1])*R@rot(th)); L.inf.append([*c2,R*ro]); L.H=np.maximum(L.H,R*ro+1-np.linalg.norm(L.G-c2,axis=1))
            if sm: continue
            for j,h in enumerate(SH[2]):
                if j and R<20: continue
                X=np.array(h,float)*R@rot(th)+c; ww=min(w*(1.0 if j==0 else .6),R*(.115 if j==0 else .06)); 
                if j: X=c+(np.array(SH[2][0],float)*R@rot(th))*.80; 
                if k=='arrow': L.guide(X,ww*.45,ww*1.55,'T',i/len(cs),(i+1)/len(cs),d=1.5)
                else: L.guide(X,ww*(.7 if k!='claw' else 1.),ww*(1. if k!='claw' else 1.25),'T',i/len(cs),(i+1)/len(cs),d=1.5+j*1.5,cut=None if k!='claw' else tuple(L.ax))
        fr=np.minimum(L.D-3.4,-L.H-1.6)
        if k=='claw' and fr.max()>4: bars(L,fr,un(np.array([.62,1.])),1e9,min(L.T*.07,3.4),'T')
        k=''
    if k in('evo','arrow'): # boomerangs: a long blade below, a kink, a hook back inwards at the top
        ax=L.ax; t0=L.P@ax; v0=L.P@up; wd,ht=np.ptp(t0),np.ptp(v0); nx=1 if wd<(2.3 if k=='arrow' else 1.9)*ht else 2; ny=max(1,int(round(ht/wd*1.25))) if nx==1 else 1; m=w*1.2+3; N=nx*ny; e=0
        for iy in range(ny):
            for i in range(nx):
                a,b=t0.min()+wd*i/nx,t0.min()+wd*(i+1)/nx; g0,g1=v0.min()+ht*iy/ny,v0.min()+ht*(iy+1)/ny; ss=L.G@ax; t=L.G@up; ok=(L.D>m)&(ss>a+(w*1.6 if i else 0))&(ss<b-(w*1.2 if i<nx-1 else 0))&(t>g0+(w*1.4 if iy else 0))&(t<g1-(w*1.4 if iy<ny-1 else 0)); Q=L.G[ok]; t=t[ok]; ss=ss[ok]
                if len(Q)<60: continue
                xs=np.linspace(ss.min()+1,ss.max()-1,30); z=[]
                for x in xs:
                    j=np.abs(ss-x)<1.
                    if j.sum()>2: z.append((Q[j][np.argmin(t[j])],Q[j][np.argmax(t[j])]))
                tl=np.array([np.linalg.norm(p[1]-p[0]) for p in z]); z=[p for p,h in zip(z,tl) if h>.10*tl.max()]; mid=lambda g,f:(lambda c:c[0]+(c[1]-c[0])*f)(z[int(round(g*(len(z)-1)))])
                base=np.array([mid(0,.06),mid(.36,.03),mid(.72,.06),mid(1.,.50),mid(.80,.97)]); u0,u1=e/N,(e+1)/N; e+=1
                if k=='arrow': ww=min(w*2.6,ht/ny*.10); L.guide(base+0,ww*.45,ww,'T',u0,u1,cut=tuple(ax)); o=ww*2.4+3; w2=ww*.35
                else: ww=min(w*1.3,ht/ny*.075); L.guide(base,ww*.55,ww,'T',u0,u1,cut=tuple(ax)); o=ww*2.0+4; w2=ww*.8
                nst=cutline(shift(base,o),.14,.90); z2=L.at(L.D,nst)
                if z2.min()>w2+2: L.guide(nst,w2*.6,w2,'T' if k!='arrow' else 'D',u0,u1,d=3,cut=tuple(ax))
                if k=='evo' and ht/ny>45:
                    n3=cutline(shift(base,o*1.9),.24,.80)
                    if L.at(L.D,n3).min()>w2+2: L.guide(n3,w2*.5,w2*.8,'T',u0,u1,d=4.5,cut=tuple(ax))
    if k in('hex','tri'):
        lo,hi=(L.P@L.ax).min(),(L.P@L.ax).max(); N=3 if (hi-lo)>2.6*L.T else 2; V=None
        F=L.D-3.0
        if k=='tri' and L.T>34:
            V=L.top(w+3.2,.05,.95); F=np.minimum(F,dline(V,L.G)-w-3)
            for i in range(N): L.guide(cutline(V,(i+.06)/N,(i+.9)/N),w*1.2,w,'T',i/N,(i+1)/N,cut=(.55,1.))
        q,C=L.circles(F,N,row=.08); C=min(C,L.T*.44)
        for i,c in enumerate(q):
            put=lambda a:np.array(a,float)*C*.92@rot(th)+c; X=L.tuck(put(HOOK[k]),w+2.4); L.guide(X,w*.75,w*1.05,'T',i/N,(i+1)/N,d=2)
            if k=='hex': L.guide(c+(X-c)*.80,w*.35,w*.5,'D',d=3)
            r=C*(.52 if k=='hex' else .46); c2=c+(np.array([-.12,.10])*C@rot(th) if k=='tri' else 0); L.inf.append([*c2,r]); L.H=np.maximum(L.H,r+1-np.linalg.norm(L.G-c2,axis=1))
    if k=='claw':
        lo,hi=(L.P@L.ax).min(),(L.P@L.ax).max(); s=L.G@L.ax; q,C=L.circles(np.minimum(L.D-3.0,s-(lo+(hi-lo)*.50)) if (hi-lo)>1.5*L.T else np.minimum(L.D-3.,(L.h*.42-L.G[:,1])),1); c=q[0]; C=min(C,L.T*.42); L.inf.append([*c,C-1.2]); L.H=np.maximum(L.H,C-np.linalg.norm(L.G-c,axis=1))
        bars(L,np.minimum(L.D-3.2,-L.H-1.5),un(np.array([.62,1.])),1e9 if (hi-lo)<=1.5*L.T else float(c@un(np.array([1.,-.62]))),L.T*.085,'T')
    finish(L,True)
def finish(L,rr):
    F=np.minimum(L.D-3.6,-L.H-1.4)
    for e in L.eye: # never over a reflector
        d=L.G-np.array(e[:2]); rad=np.array(e[3:],float); k=(np.arctan2(d[:,1],d[:,0])/(2*np.pi)*len(rad)).round().astype(int)%len(rad); F=np.minimum(F,np.linalg.norm(d,axis=1)-np.maximum(np.maximum(rad[k],rad[(k+1)%len(rad)]),rad[k-1])-1.4)
    def rect(ws,ratio,score): # the largest upright plate that still fits
        nonlocal F
        for a in ws:
            b=a*ratio; e=np.array([[x*a,y*b] for x in(-1,-.5,0,.5,1) for y in(-1,1)]); C0=L.G[(F>b)][::7]
            if not len(C0): continue
            z=np.min([L.at(F,C0+q) for q in e],0); k=np.nonzero(z>.7)[0]
            if len(k): c=C0[k[np.argmax(score(C0[k]))]]; F=np.minimum(F,np.maximum(np.abs(L.G[:,0]-c[0])-a,np.abs(L.G[:,1]-c[1])-b)-1.2); return [*c,a,b]
        return None
    if rr:
        v=rect([15,12,10,8,6.5,5],.34,lambda c:-c[:,1]-.2*c[:,0])
        if v: L.rec['rev']=v
    b=rect([11,9.5,8,7],.25,lambda c:-c[:,1])
    if b: L.rec['badge']=b
    for x in L.rec.values(): L.H=np.maximum(L.H,np.minimum(x[2]+.8-np.abs(L.G[:,0]-x[0]),x[3]+.8-np.abs(L.G[:,1]-x[1])))
# cars whose rear lamp is part of the body: round lamps in the painted panel. Centre, axis and radius of the stock lamps, metres, x backwards
OPEN=dict(SKYLINE=(((2.166,.657,.650),(.96,.26,.13),.0950),((2.204,.461,.627),(.985,.15,.07),.0730)))
def project(x,pts):
    c,u,v,n=frame(np.array(x['edge'])); R=np.array(x['rim'])/1000; d=x['dome']; mon=[(i,j) for i in range(d['n']+1) for j in range(d['n']+1-i)]; z=sum(w/1000*(R[:,0]/.33)**i*(R[:,1]/.33)**j for w,(i,j) in zip(d['w'],mon)); Lc=np.c_[R,z]; ax=lambda i:np.array([u[i],v[i],n[i]]); F=ax(0)
    for _ in range(40):
        if F[2]>=.42: break
        F=un(F+np.array([0,0,.05]))
    B=un(ax(2)-F*(ax(2)@F)); a=ax(1); a=a-F*(a@F); A=un(a-B*(a@B)); q=np.c_[Lc@A,Lc@B]; lo,hi=q.min(0),q.max(0); w=hi[0]-lo[0]; k=min(160,w/.0022)/w; loc=lambda p:np.array([(p-c)@u,(p-c)@v,(p-c)@n]); dirn=lambda p:np.array([p@u,p@v,p@n])
    return [(((lambda g:(np.array([g@A,g@B])-lo)*k)(loc(np.array(p)))),R*k,[*loc(np.array(p)),*un(dirn(np.array(m))),R]) for p,m,R in pts]
def rings_only(L,car,pack): # nothing but the rings changes; every pack fills the same stock circles its own way
    L.open=[]; cs=project(FL['R'][car],OPEN[car]); N=len(cs); circ=lambda c,r:np.array([c+r*np.array([np.cos(t),np.sin(t)]) for t in np.linspace(0,2*np.pi,41)])
    for i,(c,R,o) in enumerate(cs):
        L.open.append([round(float(v),4) for v in o]); w=R*.075; u=(i/N,(i+1)/N); G=lambda q,a,b,k='T',d=.5,cut=None:L.guide(c+np.array(q,float)*R,a,b,k,*u,d=d,cut=cut,hole=False); r=.60
        if pack=='sign': r=.95
        elif pack=='apex': L.guide(circ(c,R*.86),w*.8,w*.8,'T',*u,d=.5,hole=False); r=.70
        elif pack=='bracket':
            for s in(1,-1): G([(s*.20,-.82),(s*.62,-.60),(s*.82,0),(s*.62,.60),(s*.20,.82)],w,w)
            r=.62
        elif pack=='xray':
            for s in(1,-1): G([(s*.30,.80),(s*.76,.40),(s*.60,0),(s*.76,-.40),(s*.30,-.80)],w*.9,w*.9)
            r=.50
        elif pack=='hexa': h=[(.84*np.cos(t),.84*np.sin(t)) for t in np.radians([-240,-180,-120,-60,0,60])]; G(h,w*.8,w*1.1); r=.58
        elif pack=='trident':
            for k in range(3): a=np.radians(90+120*k); G([(.82*np.cos(a+t),.82*np.sin(a+t)) for t in(-.78,-.26,.26,.78)],w*1.1,w*1.1)
            r=.62
        elif pack=='claw':
            e=un(np.array([.34,.94]))
            for x0 in(-.72,-.51,-.30): b0=np.array([x0,0]); m=b0@e; h=np.sqrt(m*m-(b0@b0-.84**2)); G([b0+e*(-m-h),b0+e*(-m+h)],w*.8,w*1.05,cut=(1.,0))
            r=.47
        elif pack=='slash': G([(-.78,-.30),(-.10,-.82),(.82,.05),(.40,.72)],w*.5,w*1.5); r=.58
        c3=c+(np.array([.34,-.06])*R if pack=='claw' else np.array([-.08,.06])*R if pack=='slash' else 0); L.inf.append([*c3,R*r])
def field(L,H): # true distance to the line H=0, positive where H is
    S=[dp(np.array(l),.03) if len(l)<3 or not np.allclose(l[0],l[-1]) else (lambda R:np.r_[R,R[:1]])(simp(np.array(l),.03)) for l in contourpy.contour_generator(L.x,L.y,H.reshape(L.sh)).lines(0.)]
    if not S: return np.full(len(L.G),-99.)
    a=np.concatenate([l[:-1] for l in S]); d=np.concatenate([np.diff(l,axis=0) for l in S]); k=(d*d).sum(1)>1e-9; a,d=a[k],d[k]; m=np.full(len(L.G),1e9); dd=(d*d).sum(1)
    for i in range(0,len(a),64):
        q=L.G[:,None]-a[i:i+64]; t=np.clip((q*d[i:i+64]).sum(2)/dd[i:i+64],0,1); m=np.minimum(m,((q-d[i:i+64]*t[...,None])**2).sum(2).min(1))
    return np.where(H>0,1,-1)*np.sqrt(m)
def closing(L,A,o,r): return field(L,A+o+r)-r # the opening grown by o, small bays and teeth filled, so the steps stay calm and straight
def crossing(rs): # do any two edges of these rings cross
    a=np.concatenate(rs); b=np.concatenate([np.roll(r,-1,0) for r in rs]); d=b-a; X=lambda u,v:u[...,0]*v[...,1]-u[...,1]*v[...,0]
    o1=X(d[:,None],a[None]-a[:,None]); o2=X(d[:,None],b[None]-a[:,None]); return bool(((o1*o2<-1e-6)&((o1*o2).T<-1e-6)).any())
def regions(L,Z,tol=.08,small=6):
    g=contourpy.contour_generator(L.x,L.y,Z.reshape(L.sh),fill_type='OuterOffset'); pts,offs=g.filled(0,1e9); o=[]
    for p,f in zip(pts,offs):
        
        for t in(tol,tol*.6,tol*.35,tol*.18,.08,.03):
            rs=[q for q in(np.round(simp(p[a:b],t),1) for a,b in zip(f,f[1:])) if len(q)>2]
            if not rs or not crossing(rs): break
        if not rs: continue
        area=lambda r:abs(sum(x2(a,b) for a,b in zip(r,np.roll(r,-1,0))))/2
        if len(rs[0])>2 and area(rs[0])>small: o.append([np.round(r*10).astype(int).ravel().tolist() for k,r in enumerate(rs) if len(r)>2 and (k==0 or area(r)>.6)])
    return o
def one(a):
    side,car,pack=a; P,W=frontpoly(FL[side][car]); L=Lamp(P); g=np.array(P); V=L.top(5,.12,.88,tol=99); d=un(V[-1]-V[0]); long=L.n/L.h
    L.th=float(np.clip(np.arctan2(d[1],d[0])*.8,-.30,.42)); C=np.cov(L.G[L.D>0].T); e=np.linalg.eigh(C)[1][:,1]; e=e if e[0]>0 else -e; L.ax=un(e) if long>1.25 else np.array([np.cos(L.th),np.sin(L.th)])
    if abs(np.arctan2(L.ax[1],L.ax[0]))>.75: L.ax=un(np.array([1.,.75*np.sign(L.ax[1])]))
    try: (rings_only if side=='R' and car in OPEN else rear if side=='R' else front)(L,car,pack)
    except Exception as x:
        import traceback; return a,None,traceback.format_exc()[-500:]
    r=lambda v:[round(float(x),1) for x in v]; op=getattr(L,'open',None)
    if op: C=None
    else:
        A=field(L,np.minimum(L.H,L.D-2.0)); C=[np.minimum(closing(L,A,5.4,4.5),L.D-2.0),np.minimum(closing(L,A,2.7,2.6),L.D-2.2),np.minimum(closing(L,A,0.,2.),L.D-2.4)]; C[1]=np.minimum(C[1],C[0]-.4); C[2]=np.minimum(C[2],C[1]-.4)
        inl=np.minimum(L.D-5.0,-C[0]-2.4); inl=np.where(inl>-9,inl,-9)
    out=dict(n=round(float(L.n),1),p=[[],[],[]] if op else [regions(L,np.minimum(-C[k],L.D-1.0) if k else np.minimum(np.minimum(-C[0],L.D-1.0),-inl),tol=(1.15,.75,.1)[k],small=(40,20,10)[k]) for k in range(3)],v=[] if op else regions(L,inl,small=45,tol=1.2),**({'open':op} if op else {}),
        g=[[np.round(V*10).astype(int).ravel().tolist(),round(w0,2),round(w1,2),kd,round(u0,2),round(u1,2),d,[round(float(c),2) for c in cut] if cut is not None else 0] for V,w0,w1,kd,u0,u1,d,cut in L.g],eye=[r(e) for e in L.eye],inf=[r(e) for e in L.inf],**{k:r(v) for k,v in L.rec.items()})
    return a,out,None
def draw(D,x,y,s,side,car,L):
    P,W=frontpoly(FL[side][car]); s=min(s,215/P[:,1].max()); f=lambda p:(x+p[0]*s,y-p[1]*s); pr=lambda r:[f((r[i]/10,r[i+1]/10)) for i in range(0,len(r),2)]; D.polygon([f(p) for p in P],fill=(14,15,18),outline=(150,160,175))
    if not L: D.text((x,y),car+' NONE',fill='red'); return
    for k,c in((2,(24,26,30)),(1,(40,43,49)),(0,(60,64,73))):
        for reg in L['p'][k]:
            D.polygon(pr(reg[0]),fill=c)
            for h in reg[1:]: D.polygon(pr(h),fill=[(40,43,49),(24,26,30),(10,10,12)][k])
    for reg in L['v']: D.polygon(pr(reg[0]),fill=(34,34,30))
    for e in L['eye']: R=e[2]; D.polygon([f((e[0]+q*np.cos(i*np.pi/20),e[1]+q*np.sin(i*np.pi/20))) for i,q in enumerate(e[3:])],outline=(70,74,84)); a,b=f(e); D.ellipse((a-R*s,b-R*s,a+R*s,b+R*s),outline=(120,130,150)); R*=.8; D.ellipse((a-R*s,b-R*s,a+R*s,b+R*s),fill=(50,62,96))
    for e in L['inf']:
        for q in(1,.82,.67,.54,.43): R=e[2]*q; a,b=f(e); D.ellipse((a-R*s,b-R*s,a+R*s,b+R*s),outline=(int(255*q),40,40),width=2)
    for V,w0,w1,kd,*_ in L['g']:
        V=np.array(V).reshape(-1,2)/10; l=np.r_[0,np.cumsum(np.linalg.norm(np.diff(V,axis=0),axis=1))]; c={'D':(225,240,255),'T':(255,225,150),'A':(40,235,200),'M':(255,150,30)}[kd]; c=c if side=='F' else {'D':(255,90,90),'T':(255,50,50)}.get(kd,c)
        for i in range(len(V)-1):
            n=un(V[i+1]-V[i])[::-1]*[-1,1]; a,b=[w0+(w1-w0)*l[j]/l[-1] for j in(i,i+1)]; D.polygon([f(p) for p in(V[i]+n*a,V[i+1]+n*b,V[i+1]-n*b,V[i]-n*a)],fill=c)
    for k,c in(('badge',(120,220,255)),('rev',(235,235,235))):
        if k in L: X,Y,a,b=L[k]; D.polygon([f(p) for p in((X-a,Y-b),(X+a,Y-b),(X+a,Y+b),(X-a,Y+b))],fill=c)
    D.text((x,y+4),car,fill='white')
if __name__=='__main__':
    from multiprocessing import Pool; from PIL import Image,ImageDraw
    packs=sys.argv[1:] or [*PACK,'sign']; jobs=[(s,c,p) for p in packs for s in 'FR' for c in FL[s]]
    try: A=json.load(open(O+'aero.json'))
    except Exception: A={}
    with Pool(5) as p:
        for (s,c,k),L,err in p.imap_unordered(one,jobs,chunksize=2):
            if err: print(s,c,k,err)
            A.setdefault(k,{}).setdefault(s,{})[c]=L
    json.dump(A,open(O+'aero.json','w'),separators=(',',':')); print(os.path.getsize(O+'aero.json'))
    for p in packs:
        im=Image.new('RGB',(2000,1560),(6,7,9)); D=ImageDraw.Draw(im); k=0
        for s in 'FR':
            for c in FL[s]: draw(D,k%8*248+8,k//8*258+225,1.45,s,c,A[p][s][c]); k+=1
        im.save(O+'aero_%s.png'%p)
