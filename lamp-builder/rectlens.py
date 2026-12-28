""""""
import numpy as np
from housings import NAK, AN, cast, inset, ring, loft, ccw
SHAPES = ('hex', 'par', 'cut', 'slim')


def isrect(p): return p.get('type') == 'lens' and p.get('glass') == 'rect'
def frame(p): a = float(np.radians(p.get('ga', 0))); return np.array([[np.cos(a), np.sin(a)], [-np.sin(a), np.cos(a)]])


def glass(p, d=0., n=5):
    """"""
    r = float(p['r']); W, H = r * float(p.get('gw', 1.6)) + d, r * float(p.get('gh', .8)) + d; c = min(W, H) * .22 + max(d, 0) * .5; o = []
    for sx, sy, t0 in ((1, 1, 0.), (-1, 1, 90.), (-1, -1, 180.), (1, -1, 270.)):
        for t in np.radians(t0 + np.linspace(0, 90, n)): o.append((sx * (W - c) + c * np.cos(t), sy * (H - c) + c * np.sin(t)))
    o = np.array(o); o[:, 0] += o[:, 1] * float(p.get('gs', 0)); return o


def body(p):
    """"""
    r = float(p['r']); w, h = r * float(p.get('gw', 1.6)), r * float(p.get('gh', .8)); sh = p.get('cshape', 'cut'); m = (.18 if sh == 'slim' else .27) * h + .9; X, Y = w + m, h + m * .85; s = float(p.get('gs', 0))
    if sh == 'hex': V = [(-X - .42 * Y, 0), (-X + .12 * Y, -Y), (X - .12 * Y, -Y), (X + .42 * Y, 0), (X - .12 * Y, Y), (-X + .12 * Y, Y)]
    elif sh == 'cut': d = min(.55 * Y, 1.5 * m); V = [(-X, -Y), (X - d, -Y), (X, d - Y), (X, Y), (-X + d, Y), (-X, Y - d)]
    else: V = [(-X, -Y), (X, -Y), (X, Y), (-X, Y)]
    V = np.array(V, float); V[:, 0] += V[:, 1] * s; return V


def shift(p, side, car):
    """"""
    s = np.array(NAK[side].get(car, (-.7, -.8) if side == 'F' else (-.6, -.5)), float) * 3.6; r = float(p['r']) * float(p.get('gh', .8)); return s * min(1., .34 * r / max(1e-6, float(np.linalg.norm(s))))


def build(p, side, car, Z=1.7):
    """"""
    p = {**p, 'bowl': 'round', 'open': 1.0, 'halo': 'none', 'ears': False, 'hold': 'smooth', 'collar': 'none', 'carc': 'none'}; o = np.array([p['x'], p['y']], float); R = frame(p); ref = p['id']; n = 'k_' + ref; c = o + shift(p, side, car)
    V = ccw(body(p) @ R + o); hh = float(p['r']) * float(p.get('gh', .8)); e = min(1., hh / 6.); H = lambda x: cast(inset(V, x), o)[0]; G = lambda d, q=0.: cast(ccw(glass(p, d) @ R + c - (c - o) * q), c - (c - o) * q)[0]; m = .42 * hh
    out = [loft(n, [ring(H(0), 40), ring(H(0), 8.4), ring(H(.5 * e), 7.2), ring(H(1.3 * e), 7.2), ring(H(1.6 * e), 7.9), ring(G(.7, .1), 2.8, ref), ring(G(.5), 1.7, ref), ring(G(.40), 1.5, ref), ring(G(.06), 1.4, ref), ring(G(.0), -1.5, ref)],
                ['black', 'graf', 'graf', 'titan', 'graf', 'black', 'graf', 'titan', 'black'], [.12, .75, 1, 1, .95, .7, .75, .9, 1, .4])]
    out[0].update(cup=ref, slim=1); out.append(dict(type='plate', id=n + 'v', level=4, dz=0, pts=np.round(inset(V, .5), 2).tolist(), mat='black', skirt='smooth'))
    if p.get('roof'):
        B = body(p); X, Y = float(np.abs(B[:, 0]).max()), float(B[:, 1].max()); s = float(p.get('gs', 0)); q = float(p['roof']) * hh; T = lambda x, y: (np.array([x + y * s, y]) @ R + o); x0, x1 = -X * .72, X * .72
        out.append(dict(type='plate', id=n + 'r', level=1, dz=round(9.8 - 4.6 * Z, 2), pts=np.round(ccw([T(x0, Y - .8), T(x1, Y - .8), T(x1 - q * .5, Y + q), T(x0 + q * .5, Y + q)]), 2).tolist(), mat='graf', skirt='smooth', em='graf', over=1))
        k = int(np.clip((x1 - x0 - q) / 2.6, 3, 12))
        if q > 2.6:
            for x in np.linspace(x0 + q * .7, x1 - q * .7, k): out.append(dict(type='wall', id=f'{n}s{len(out)}', level=1, dz=round(9.4 - 3.8 * Z, 2), pts=np.round([T(x, Y + q * .22), T(x + q * .10, Y + q * .78)], 2).tolist(), w=.42, edge='black', mat='black'))
    p.update(x=round(float(c[0]), 2), y=round(float(c[1]), 2), dz=float(p.get('dz', 0)) - 5.); p.pop('case'); return [*out, p]


def record(p):
    """"""
    return [round(float(p['r']) * float(p.get('gw', 1.6)), 2), round(float(p['r']) * float(p.get('gh', .8)), 2), round(float(np.radians(p.get('ga', 0))), 3), round(float(p.get('gs', 0)), 3)] if isrect(p) else 0


PART = '''      if (rect9) { // a truly rectangular lens: a thick pillow of glass with straight sides; the box with the diodes behind it lives in the shader
        const [W9, H9, a9, s9] = rect9.map((v, k) => k < 2 ? v * kE : v), kk = 1 + Math.floor(W9 / H9 * 20) + Math.min(.98, Math.max(.02, .5 + a9 / 1.6)), cs = Math.cos(a9), sn = Math.sin(a9), hu = H9 * u, rc = .22, ar = W9 / H9, line = [];
        for (const [sx, sy, t0] of [[1, 1, 0], [-1, 1, 1], [-1, -1, 2], [1, -1, 3]]) { for (let k = 0; k <= 6; k++) { const t = (t0 + k / 6) * Math.PI / 2; line.push([sx * (ar - rc) + rc * Math.cos(t), sy * (1 - rc) + rc * Math.sin(t)]); } const e = t0 % 2 ? 6 : Math.max(6, Math.round(ar * 7)), a = line[line.length - 1], b = [[-ar + rc, 1], [-ar, -1 + rc], [ar - rc, -1], [ar, 1 - rc]][t0]; for (let k = 1; k < e; k++) line.push([a[0] + (b[0] - a[0]) * k / e, a[1] + (b[1] - a[1]) * k / e]); }
        const n9 = line.length, zz = (x, y) => .34 * (1 - y * y) + .10 * (1 - (x / ar) ** 2), put = (x, y, z, nx, ny, nz) => { const X = (x + y * s9) * hu, Y = y * hu; return g.add(along(along(along(c, A, X * cs - Y * sn), B, X * sn + Y * cs), F, z * hu), unitVector(along(along(A.map((v) => v * (nx * cs - ny * sn)), B, nx * sn + ny * cs), F, nz)), x, y, M.lRect + 200 * (i % 6 + 1), kk); };
        const S = [1, .985, .95, .88, .76, .60, .42, .22], ids = S.map((q, j) => line.map(([x, y]) => { const e = j === 0 ? .06 : j === 1 ? .025 : 0, b = j === 0 ? 1.2 : j === 1 ? .6 : 0, l = Math.hypot(x / ar, y); return put(x * q, y * q, zz(x * q, y * q) - e, .20 * x * q / (ar * ar) + b * x / ar / l, .68 * y * q + b * y / l, 1); })), wall = [0, 1].map((e) => line.map(([x, y]) => { const m = Math.max(Math.abs(x) - ar + 1, Math.abs(y)); return put(x, y, e ? -.55 : zz(x, y) - .06, Math.abs(Math.abs(x) - ar) < .1 ? Math.sign(x) : 0, m === Math.abs(y) ? Math.sign(y) : 0, .02); }));
        for (const [a, b] of [...ids.slice(1).map((r, j) => [ids[j], r]), [wall[1], wall[0]]]) for (let k = 0; k < n9; k++) g.quad(a[k], a[(k + 1) % n9], b[(k + 1) % n9], b[k]);
        const mid = put(0, 0, zz(0, 0), 0, 0, 1), last9 = ids[ids.length - 1]; for (let k = 0; k < n9; k++) g.i.push(mid, last9[k], last9[(k + 1) % n9]);
      } else '''

GLSL = ''' if(m==20&&li>=0){ // ---- rectangular lens: pillow glass, behind it a box with a row of diodes, each in its own mirror cell; lengths in half heights
  vec4 L=uLens[li];float kindL=L.w,on=min(kindL<.5?max(uLow,uHigh):kindL<1.5?uLow:kindL<2.5?uHigh:max(uLow,uHigh),2.);bool cutOn=kindL>.5&&kindL<1.5||kindL>2.5&&uHigh<.01;
  vec3 tone=kindL>1.5&&uHigh>2.?mix(uFlash,vec3(1),.35):vec3(.93,.97,1.);float dem=0.;if(uGlow[li].w>.5){tone=uGlow[li].rgb;if(uGlow[li].w>1.5)dem=step(.01,uEyes);}on=max(on,dem*.55);
  float kc=vC-1.,ar=floor(kc)/20.,th=(fract(kc)-.5)*1.6,cs=cos(th),sn=sin(th),f=max(dot(n,v),0.),fr=.045+.955*pow(1.-f,5.),ff=max(dot(n,uAx[2]),0.);vec2 p=vUv;vec3 metal=vec3(.30,.315,.35),rf=reflect(-v,n);
  vec3 d0=refract(-v,n,1./1.55)*uAx;d0.xy=vec2(cs*d0.x+sn*d0.y,cs*d0.y-sn*d0.x);vec3 d=normalize(d0*vec3(1.35,1.75,1.));d.z=min(d.z,-.22);
  vec2 wl=vec2(ar-.05,.95),sg=vec2(d.x<0.?-1.:1.,d.y<0.?-1.:1.),tw=max((sg*wl-p)/(d.xy+sg*1e-4),0.);float tb=1.55/-d.z,t=min(tb,min(tw.x,tw.y));vec3 h=vec3(p,0.)+d*t;bool back=t>=tb;
  float N=max(1.,floor(ar*1.05+.5)),cw=2.*wl.x/N,cx=(fract((h.x+wl.x)/cw)-.5)*cw,wx=fwidth(p.x)+.01;vec3 nb=back?normalize(vec3(-cx*1.1,-h.y*1.0,1.)):tw.x<tw.y?vec3(-sg.x,0.,.12):normalize(vec3(0.,-sg.y,.12+.25*sin(h.z*22.)*keep(wx*3.)));
  vec3 rl=reflect(d,nb),rb=uAx*vec3(cs*rl.x-sn*rl.y,sn*rl.x+cs*rl.y,rl.z);float dp=clamp(-h.z/1.55,0.,1.);
  vec3 deep=vec3(.003)+(env(rb,.22)*.9+strips(rb,.16)*.6)*metal*(back?.75:.55*(1.-.55*dp));
  float chip=back?(1.-smoothstep(.20,.20+wx*2.,abs(cx)))*(1.-smoothstep(.15,.15+wx*2.,abs(h.y))):0.,rim9=back?soft(max(abs(cx)-.27,abs(h.y)-.22),0.,.03+wx):0.,sep=back&&N>1.5?smoothstep(cw*.5-.10-wx,cw*.5-.05,abs(cx)):0.;
  deep=mix(deep,vec3(.004),sep*.8);deep=mix(deep,vec3(.085,.066,.016)*(1.+2.*uDay),chip*.9)+metal*.22*rim9;
  float o1=1.-exp(-on*.9),e=max(abs(p.x)-ar+1.,abs(p.y)),cut=-p.y+.12+d0.y*.55+.10*smoothstep(-.05,.12,p.x-ar*.1),cz=fwidth(cut)+.03,up=cutOn?smoothstep(-cz,cz,cut):1.;
  vec3 cool=mix(tone,tone*vec3(.62,.80,1.08),smoothstep(.2,.95,e));
  vec3 lamp=cool*o1*(up*((.20+.75*exp(-h.y*h.y*3.2))*(.42+.58*exp(-cx*cx*7./max(cw*cw,.4)))*(1.-.45*sep)+.22*pow(max(e,0.),8.))+(1.-up)*(.030+.10*chip))+tone*o1*.55*soft(e,.965,.022);
  if(cutOn)lamp+=vec3(.12,.30,1.)*o1*.40*exp(-cut*cut/(cz*cz*2.+.0008));
  vec3 coat=mix(vec3(.36,.22,1.),vec3(.14,.45,1.),smoothstep(.35,.95,f));
  vec3 clear=env(rf,.04)*(fr+coat*.07)+strips(rf,.02)*(.20+fr)+coat*.010*soft(e,.74,.14)*(1.+3.*uDay)+metal*.10*soft(e,.90,.02+wx);
  col=mix(vec3(.006,.007,.009)+env(rf,.1)*.10,deep*.80+lamp,smoothstep(.25,.60,ff))+clear;o=vec4(col,1.);return;}
'''


def apply(s, swap):
    s = swap(s, 'aGraf: 69 }', 'aGraf: 69, lRect: 20 }')
    s = swap(s, 'const held = RE && RE.lk && RE.lk[i];', 'const rect9 = RE && RE.rl && RE.rl[i], held = rect9 || RE && RE.lk && RE.lk[i];')
    s = swap(s, '      { // the projector, from the depth to the glass', PART + '{ // the projector, from the depth to the glass')
    s = swap(s, ' if(m>=58&&m<=64){ // ---- projector in five', GLSL + ' if(m>=58&&m<=64){ // ---- projector in five')
    return swap(s, "      for (const l of lens) { const c = at(l.c, l.t), R = l.R * u,", "      for (const l of lens) { if (RE.rl && RE.rl[lens.indexOf(l)]) continue; const c = at(l.c, l.t), R = l.R * u,")
