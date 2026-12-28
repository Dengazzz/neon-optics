""""""
import numpy as np
LOOKS = ('blade', 'etch', 'fade')

CODE = {('blade', 'drl'): 99, ('blade', 'turn'): 199, ('blade', 'accent'): 197, ('blade', 'amber'): 198, ('etch', 'drl'): 196, ('etch', 'turn'): 195, ('etch', 'accent'): 196, ('etch', 'amber'): 198, ('fade', 'drl'): 194, ('fade', 'turn'): 193, ('fade', 'accent'): 194, ('fade', 'amber'): 198}


def is_blade(p): return p.get('type') == 'tube' and p.get('look') in LOOKS


def width(p, t):
    """"""
    w0 = float(p.get('w0', 2.4)); w1 = float(p.get('w1', w0)); e = lambda x: x * x * (3 - 2 * x)
    if p.get('wm') is None: return w0 + (w1 - w0) * t
    s = float(np.clip(p.get('sm', .4), .05, .95)); wm = float(p['wm']); return np.where(t < s, w0 + (wm - w0) * e(np.clip(t / s, 0, 1)), w1 + (wm - w1) * e(np.clip((1 - t) / (1 - s), 0, 1)))


def ribbon(V, w, k0=0., k1=0.):
    """"""
    V = np.asarray(V, float); n = len(V); d = np.diff(V, axis=0); d /= np.maximum(np.linalg.norm(d, axis=1), 1e-9)[:, None]; nn = np.c_[-d[:, 1], d[:, 0]]; A, B = [], []
    for i in range(n):
        a, b = nn[max(i - 1, 0)], nn[min(i, n - 2)]; m = a + b; m = m * 2 / max(.62, m @ m); A.append(V[i] + m * w[i]); B.append(V[i] - m * w[i])
    A, B = np.array(A), np.array(B); A[0] -= d[0] * w[0] * k0; B[0] += d[0] * w[0] * k0; A[-1] += d[-1] * w[-1] * k1; B[-1] -= d[-1] * w[-1] * k1
    def tidy(Q):
        o = [Q[0]]
        for i in range(1, n):
            if (Q[i] - o[-1]) @ d[min(i - 1, n - 2)] > .02: o.append(Q[i])
        return o
    return np.array(tidy(A) + tidy(B)[::-1])


def outline(p, points):
    V = points(p); V = V[np.r_[True, np.linalg.norm(np.diff(V, axis=0), axis=1) > 1e-6]]; l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(V, axis=0), axis=1))]
    if l[-1] < 1.: return None
    d = np.diff(V, axis=0) / np.diff(l)[:, None]; co = np.clip((d[1:] * d[:-1]).sum(1), -1, 1); K = [(l[i + 1], V[i + 1], float(np.tan(np.arccos(c) / 2))) for i, c in enumerate(co) if c < .88]
    def sharp(s, V):
        for l0, v, t in K:
            r = 1.15 * min(t, 2.5) * float(np.max(width(p, np.array([l0 / l[-1]])))) + .3; k = (np.abs(s - l0) > r) | (s <= 0) | (s >= l[-1]); i = int(np.searchsorted(s[k], l0)); s, V = np.insert(s[k], i, l0), np.insert(V[k], i, v, axis=0)
        return s, V
    if p.get('curve') or p.get('circle') or p.get('arc') or len(V) > 12:
        s = np.linspace(0, l[-1], int(np.clip(l[-1] / 1.1, 12, 110))); V = np.c_[np.interp(s, l, V[:, 0]), np.interp(s, l, V[:, 1])]; s, V = sharp(s, V); l = s
    elif p.get('wm') is not None:
        s = np.unique(np.r_[l, np.linspace(0, l[-1], 24)]); s = s[np.r_[True, np.diff(s) > .3]]; V = np.c_[np.interp(s, l, V[:, 0]), np.interp(s, l, V[:, 1])]; s, V = sharp(s, V); l = s
    return ribbon(V, width(p, l / l[-1]), float(p.get('k0', 0)), float(p.get('k1', 0))), V


def turn_into(parts, points):
    out = []
    for p in parts:
        r = outline(p, points) if is_blade(p) else None
        if r is None: out.append(p); continue
        P, V = r; g = V[0] - V[-1]; out.append(dict(type='glow', id=p.get('id'), pts=np.round(P, 2).tolist(), role=p.get('role', 'drl'), look=p['look'], level=max(1, min(3, int(p.get('level', 1)))), dz=round(float(p.get('dz', 0)) - 1.6, 2), thick=float(p.get('thick', 3.5)), ga=round(float(np.degrees(np.arctan2(g[1], g[0]))), 1), gk=1, ring=1))
    return out


GLSL = '''  if(m==99||li==0&&m>=93&&m<=98){ // milk diffusers: a wide frosted light guide, evenly lit over the whole face
   int kd9=m>=97?0:m>=95?1:2;bool sw=m==99&&li==0||m==95||m==93;float mask=1.,d=max(vUv.y,0.),g0=clamp(vC-1.,0.,1.),ww=fwidth(d)+.01,f=max(dot(n,v),0.),fr=.045+.955*pow(1.-f,5.),face=smoothstep(.10,.60,abs(dot(n,uAx[2]))),on=min(uDrl,1.25);
   vec3 tn=mix(uColor,vec3(1.),.45);bool rr9=uPure>.5&&uColor.r>uColor.b*1.6;if(rr9){tn=vec3(1.,.006,.012);on=min(uDrl,1.3)*.62+uStop*.45;}if(li==0&&m==98){tn=AMB;on=max(uAmber*1.05,min(uDrl,1.)*.30);vec2 ab=abs(fract(p/1.7)-.5);mask=mix(1.,.45+.75*smoothstep(.46,.26,max(ab.x,ab.y)),keep(fwidth(p.x)/1.7+fwidth(p.y)/1.7));}if(li==0&&m==97){tn=uAcc;on=uEyes*.9;}
   if(sw&&uAmber>0.){float k=step(vUv.x,uFill+.001);tn=mix(tn,AMB,k);on=mix(on*.10,uAmber*1.05,k);}
   float warm=step(tn.b,.3),edge=smoothstep(.10,.55+ww,d),deep=smoothstep(.3,3.4,d);
   vec2 t=fract(p/.70)-.5;float kq=keep(fwidth(p.x/.70)),bead=mix(1.,.93+.14*smoothstep(.40,.12,length(t)),kq*(1.-.75*smoothstep(1.2,2.6,d)));
   vec3 idle=vec3(.060,.063,.068)*(1.+3.6*uDay)*mix(.55,1.,edge)*(.70+.30*max(dot(n,uAx[1]),0.)+.15*deep);if(rr9)idle=idle*vec3(.75,.05,.07);if(li==0&&m==98)idle*=vec3(1.35,.50,.13);
   float lip=smoothstep(.22,.22+.16+ww,d),body9=smoothstep(.30,1.7,d),E=mix(.20,mix(.60,1.02,body9),lip),hot=mix(.12,.78,body9)*(1.-.80*warm); // clear outer wall, then an even milk body with a hotter middle
   E*=mix(.72,1.,smoothstep(0.,.10,min(vUv.x,1.-vUv.x)));
   if(kd9==1){float s=p.x+p.y*.32,per=1.55,x=abs(fract(s/per)-.5),kw=keep(fwidth(s)/per*1.3);mask=mix(.62,mix(.10,1.12,smoothstep(.30,.22,x)),kw);idle*=mix(.7,mix(.35,1.1,smoothstep(.30,.22,x)),kw);}
   if(kd9==2){vec2 q=vec2(p.x+p.y*.25,p.y)/3.1,c=abs(fract(q)-.5);float h=mix(.10,.46,smoothstep(0.,.9,g0)),a=fwidth(q.x)+.01,b=smoothstep(h+a,h-a,max(c.x,c.y));mask=b;idle=mix(vec3(.004),idle,b);edge=1.;}
   col=idle*(1.-.9*min(on,1.))+mix(tn,vec3(1.),hot)*on*E*bead*mask*mix(.30,1.,face)*.98+env(reflect(-v,n),.05)*fr*1.15;o=vec4(col,1);return;}
'''


def apply(s, swap):
    s = swap(s, '  if(m>=87&&m<=90){ // flat light plates', GLSL + '  if(m>=87&&m<=90){ // flat light plates')
    s = swap(s, 'const role = code === 87 || code >= 93 ? 0 :', 'const role = code === 199 || code === 195 || code === 193 ? 1 : code === 198 ? 3 : code === 197 ? 2 : code === 87 || code >= 93 ? 0 :')
    return s
