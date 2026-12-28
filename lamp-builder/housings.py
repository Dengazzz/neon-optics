""""""
import numpy as np
N = 144; AN = np.arange(N) * 2 * np.pi / N

NAK = {'F': {"SUPRA": [-0.532, -1.208], "RX8": [-0.722, -1.294], "MIATA": [-0.463, -0.814], "RX7": [-0.958, -2.209], "3000GT": [-0.511, -1.434], "350Z": [-1.3, -1.217], "CELICA": [-1.3, -1.063], "ECLIPSE": [-0.416, -0.742], "G35": [-1.253, -0.777], "TIBURON": [-0.629, -0.863], "CIVIC": [-0.808, -0.953], "GOLF": [-0.242, -0.401], "TT": [-0.91, -0.747], "PEUGOT": [-0.592, -0.764], "FOCUS": [-0.83, -0.958], "SKYLINE": [-0.604, -0.614], "LANCEREVO8": [-0.954, -0.657], "IS300": [-0.678, -0.554], "A3": [-0.837, -0.663], "MUSTANGGT": [-0.428, -0.481], "GTO": [-0.54, -0.733], "IMPREZAWRX": [-0.722, -0.721], "RSX": [-0.918, -0.968], "ESCALADE": [-0.575, -0.116], "NAVIGATOR": [-0.611, -0.295]},
       'R': {"SUPRA": [-0.071, -0.369], "RX8": [-0.553, -0.403], "MIATA": [-0.522, -0.418], "RX7": [-0.183, -0.713], "3000GT": [-0.355, -0.305], "350Z": [-1.888, -0.977], "CELICA": [-0.86, -0.061], "ECLIPSE": [-0.393, -0.424], "G35": [-0.489, -0.553], "TIBURON": [-0.584, -0.402], "CIVIC": [-0.373, -0.333], "GOLF": [-0.449, -0.842], "TT": [-0.918, -0.85], "PEUGOT": [-1.368, -0.572], "FOCUS": [-2.093, -0.653], "LANCEREVO8": [-0.403, -0.35], "IS300": [-0.306, -0.65], "A3": [-1.068, -0.462], "MUSTANGGT": [-0.18, -0.229], "GTO": [-0.86, -0.352], "IMPREZAWRX": [-0.677, -0.158], "RSX": [-0.367, -0.41], "ESCALADE": [0.032, -0.953], "NAVIGATOR": [-0.479, -1.522]}}


def cast(V,c):
    """"""
    V=np.array(V,float)-c; m=len(V); an=AN.copy(); va=np.arctan2(V[:,1],V[:,0])%(2*np.pi)
    for q in va: k=int(np.argmin(np.abs((an-q+np.pi)%(2*np.pi)-np.pi))); an[k]=q
    d=np.c_[np.cos(an),np.sin(an)]; o=np.full(N,1e9)
    for a,b in zip(V,np.roll(V,-1,0)):
        e=b-a; den=d[:,0]*e[1]-d[:,1]*e[0]; den=np.where(abs(den)<1e-9,1e-9,den); t=(a[0]*e[1]-a[1]*e[0])/den; u=(a[0]*d[:,1]-a[1]*d[:,0])/den
        o=np.where((t>0)&(u>-1e-6)&(u<1+1e-6),np.minimum(o,t),o)
    return d*o[:,None]+c, an
def inset(V,e):
    V=np.array(V,float); n=len(V); A=(V[:,0]*np.roll(V[:,1],-1)-np.roll(V[:,0],-1)*V[:,1]).sum(); V=V if A>0 else V[::-1]; o=[]
    for i in range(n):
        p,q,r=V[i-1],V[i],V[(i+1)%n]; a=(q-p)/np.linalg.norm(q-p); b=(r-q)/np.linalg.norm(r-q); na=np.array([-a[1],a[0]]); nb=np.array([-b[1],b[0]]); m=na+nb; o.append(q+m*e*2/max(.5,m@m))
    return np.array(o)
def circ(c,r,an): return np.c_[c[0]+r*np.cos(an),c[1]+r*np.sin(an)]
def ring(p,z,ref=None): return dict(pts=np.asarray(p).tolist(),z=z,**({'ref':ref} if ref else {}))
def loft(id,rings,mats,ao,cap=None): return dict(type='loft',id=id,rings=rings,mats=mats,ao=ao,cap=cap)

def ccw(V): V=np.array(V,float); return V if (V[:,0]*np.roll(V[:,1],-1)-np.roll(V[:,0],-1)*V[:,1]).sum()>0 else V[::-1]


def gun(id,d,q,ref,L=22):
    pf=[(1.66,-L,.1),(1.66,-9,.35),(1.52,-8.4,.5),(1.52,-6.6,.3),(1.66,-6,.5),(1.66,-4,.6),(1.52,-3.4,.6),(1.52,-1.8,.35),(1.66,-1.2,.7),(1.66,.4,.9),(1.58,1.2,1),(1.40,1.2,1),(1.34,-1.2,.6),(1.22,-3.,.4),(1.20,2.2,.8),(1.165,2.7,1),(1.09,2.7,1),(1.05,1.2,.7)]
    m=['black','titan','black','titan','titan','titan','black','titan','titan','alu','titan','black','black','black','anod','anod','black']
    return loft(id,[ring(circ(d,q*a,AN),z,ref) for a,z,_ in pf],m,[x[2] for x in pf])


def bowl(id, c, r, ref):
    q = 1.42; A = [(q, 40), (q, 13.), (q - .03, 12.2), (q - .07, 12.4)]
    return loft(id, [ring(circ(c, r * x, AN), z) for x, z in A] + [ring(circ(c, r * 1.20, AN), 6., ref), ring(circ(c, r * 1.15, AN), 2.2, ref), ring(circ(c, r * 1.10, AN), 2.4, ref), ring(circ(c, r * 1.05, AN), .6, ref)], ['black', 'titan', 'titan', 'piano', 'black', 'alu', 'black'], [.1, .8, 1, 1, .75, .8, 1, .7])


def mod(id, o, c, r, ref, t=0.):
    """"""
    hx = np.array([(-1., .02), (-.66, .66), (.74, .66), (1., .12), (.70, -.66), (-.72, -.66)]) * r * 1.95 * [1, .80]; rot = np.array([[np.cos(t), np.sin(t)], [-np.sin(t), np.cos(t)]]); o = np.array(o, float); hx = ccw(hx @ rot + o)
    H = lambda e: cast(inset(hx, e), o)[0]; q = np.c_[np.sign(np.cos(AN)) * np.abs(np.cos(AN)) ** .45, np.sign(np.sin(AN)) * np.abs(np.sin(AN)) ** .55 * .60]; ap = lambda m: (q * r * m) @ rot + c; e = r / 12.
    return loft(id, [ring(H(0), 40), ring(H(0), 9.), ring(H(.7 * e), 8.), ring(H(2.0 * e), 8.), ring(H(2.6 * e), 9.2), ring(H(4.2 * e), 10.6), ring(H(4.7 * e), 10.8), ring(ap(1.10), 2.6, ref), ring(ap(1.05), 2.9, ref), ring(ap(1.0), 2.2, ref), ring(ap(.99), .7, ref)], ['black', 'titan', 'flute', 'black', 'titan', 'titan', 'piano', 'titan', 'black', 'black'], [.12, .6, .9, .9, .5, .7, .7, .6, .9, .6, .4])


def expand(parts, side, car):
    """"""
    out = []
    for i, p in enumerate(parts):
        k = p.get('case') if p.get('type') == 'lens' else None
        if k == 'block' and p.get('glass') == 'rect': import rectlens; out += rectlens.build({**p, 'id': p.get('id') or 'case%d' % i}, side, car); continue
        if k not in ('mod', 'bowl', 'barrel'): out.append(p); continue
        p = {**p, 'id': p.get('id') or 'case%d' % i, 'bowl': 'round', 'open': 1.0, 'halo': 'none', 'ears': False, 'hold': 'smooth', 'collar': 'none', 'carc': 'none'}; c = np.array([p['x'], p['y']], float); r = float(p['r']); ref = p['id']; n = 'k_' + ref
        if k == 'mod':
            s = np.array(NAK[side].get(car, (-.7, -.8) if side == 'F' else (-.6, -.5))) * 6.; s = s * min(1., .75 * r / max(1e-6, float(np.linalg.norm(s)))); q = c + s
            out.append(mod(n, c, q, r, ref, float(np.radians(p.get('casea', 0))))); p.update(x=round(float(q[0]), 2), y=round(float(q[1]), 2), dz=float(p.get('dz', 0)) - 10.)
        else: out.append(bowl(n, c, r, ref) if k == 'bowl' else gun(n, c, r, ref))
        out.append(p)
    return out
