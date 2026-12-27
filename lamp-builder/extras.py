""""""
import json, os, sys
import numpy as np
import lampcore, aero as a
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, 'extras.json'); SRC = os.path.join(lampcore.DEV, 'out', 'dopzones.json')
EN = {'fog': 'Fog lamp', 'low': 'Lower lamp', 'marker': 'Side marker', 'side': 'Rear side marker', 'wing': 'Fender repeater', 'grille': 'Grille lamp', 'slit': 'Bumper slit', 'turn': 'Turn signal', 'day': 'Upper lamp', 'plate': 'Plate lamp', 'trunk': 'Trunk lamp'}
SMALL = {'form': 'real', 'deep': .5, 'steps': .15, 'skirt': 'smooth', 'tex': 'smooth', 'mats': ['piano', 'satin', 'black', 'black'], 'turn': 'auto'}


def inset(L, m):
    """"""
    R = lampcore.edge_ring(*L._k, m); return [list(map(float, p)) for p in R]


def cutx(V, x0, x1):
    def half(P, x, s):
        o = []
        for i, p in enumerate(P):
            q = P[(i + 1) % len(P)]; u, v = s * (p[0] - x), s * (q[0] - x)
            if u >= 0: o.append(p)
            if u * v < 0: t = u / (u - v); o.append([p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t])
        return o
    return half(half(V, x0, 1), x1, -1)


def lens(x, y, r, **k): return {'type': 'lens', 'x': float(x), 'y': float(y), 'r': float(r), 'role': 'low', 'bowl': 'round', 'open': 1.12, 'lid': .6, 'ang': 0, 'dz': -3, 'halo': 'none', 'hold': 'smooth', 'ears': False, 'collar': 'fins', 'collarw': .36, 'carc': 'on', 'carcw': .2, 'carca': 0, 'carcs': 360, 'carcr': 'drl', **k}
def bar(V, a0, a1, r):
    """"""
    lo, hi = min(q[0] for q in V), max(q[0] for q in V); X = np.linspace(lo + (hi - lo) * a0, lo + (hi - lo) * a1, 9); M = []
    for x in X: c = cutx(V, x - .4, x + .4); M.append(np.mean([min(q[1] for q in c), max(q[1] for q in c)]) if c else np.nan)
    k = np.polyfit(X[np.isfinite(M)], np.array(M)[np.isfinite(M)], 2); f = lambda x: float(np.polyval(k, x)); e = min(r, (X[-1] - X[0]) / 3); t = np.radians([90, 60, 30, 0, -30, -60, -90]); x0, x1 = X[0] + e, X[-1] - e; mid = np.linspace(x0, x1, 7)
    return [[float(x), f(x) + r] for x in mid] + [[float(x1 + e * np.cos(q)), f(x1) + r * float(np.sin(q))] for q in t[1:-1]] + [[float(x), f(x) - r] for x in mid[::-1]] + [[float(x0 - e * np.cos(q)), f(x0) + r * float(np.sin(q))] for q in -t[1:-1]]
def glow(V, look, role, **k): return {'type': 'glow', 'pts': V, 'look': look, 'role': role, 'level': 1, 'dz': 0, 'thick': 2, 'ga': 270, 'gk': .5, **k}
def slats(V, n, **k): return {'type': 'slats', 'pts': V, 'n': n, 'w': .42, 'ang': 0, 'flow': 'even', 'edge': 'chrome', 'level': 2, 'dz': 0, **k}


def design(L, kind):
    D, X = np.asarray(L.D), np.asarray(L.G); i = int(np.argmax(D)); R = float(D[i]); c = X[D > R * .93]; w, h = float(L.n), float(L.h)
    if kind in ('amber', 'red'):
        m = min(3.2, R * .30); V = inset(L, m); look, role = ('amber', 'amber') if kind == 'amber' else ('ruby', 'drl')
        if R < 9 or w < 40: return [glow(inset(L, max(1.3, R * .17)), look, role, dz=-3.2)]
        return [glow(bar(V, .07, .93, max(1.9, R * .26)), 'body', role, gk=.35), slats(V, max(4, int(np.ptp(np.array(V)[:, 1]) / 3.2)), edge='black')]
    if kind == 'rearfog': r = R * .56; p = X[i] if len(c) < 3 else c.mean(0); return [glow([[p[0] + r * np.cos(t), p[1] + r * np.sin(t)] for t in np.linspace(0, 2 * np.pi, 40, endpoint=False)], 'ruby', 'drl'), {'type': 'tube', 'circle': [float(p[0]), float(p[1]), R * .76], 'w0': R * .045, 'w1': R * .045, 'role': 'drl', 'look': 'neon', 'level': 1, 'dz': 1, 's0': 0, 's1': 1, 'channel': 'through'}]
    if max(w, h) < R * 2.75:
        p = c.mean(0); return [lens(*p, R * .50)]
    tall = h > w * 1.25; ax = 1 if tall else 0; c = X[D > R * (.80 if tall else .93)]; p = c[np.argmax(c[:, ax] * (-1 if tall else 1))]; r = float(D[np.argmin(np.linalg.norm(X - p, axis=1))]) * .46; out = [lens(*p, r, collar='smooth', collarw=.18)]
    m = max(3.4, R * .34); V = inset(L, m)
    if tall: V = [[q[1], q[0]] for q in V]
    lo = min(q[0] for q in V); hi = max(q[0] for q in V); e = p[ax]; F = r * 1.75 + 2; A = cutx(V, lo, e - F) if e - lo > hi - e else cutx(V, e + F, hi); far = [q for q in A]
    if tall: A = [[q[1], q[0]] for q in A]
    if len(A) >= 3 and np.ptp([q[ax] for q in far] if not tall else [q[0] for q in far]) > 24:
        B = np.array(A); y0, y1 = B[:, 1 - ax].min(), B[:, 1 - ax].max(); mid = lambda s0, s1: [q for q in _band(A, 1 - ax, y0 + (y1 - y0) * s0, y0 + (y1 - y0) * s1)]
        B = np.array(mid(.45, 1.)); B = B[:, ::-1] if tall else B; q = bar(B.tolist(), .03, .97, max(1.7, min(3.4, R * .17))); q = [[v, u] for u, v in q] if tall else q
        out += [glow(q, 'flat', 'drl', ga=0 if tall else 270, gk=0), slats(mid(0, .50), 3, ang=90 if tall else 0)]
    elif len(A) >= 3: out.append(slats(A, max(3, int(np.ptp(np.array(A)[:, 1 - ax]) / 4)), ang=90 if tall else 0))
    return out


def _band(V, ax, y0, y1): W = [[q[1 - ax], q[ax]] if ax == 0 else [q[1], q[0]] for q in V]; W = [[q[ax], q[1 - ax]] for q in V]; R = cutx(W, y0, y1); return [[q[0], q[1]] if ax == 0 else [q[1], q[0]] for q in R]


def one(kz):
    k, z = kz; a.FL[z['end']][k] = z['shell']; L = lampcore.base(z['end'], k); P = json.loads(json.dumps(design(L, z['kind']), default=float))
    for i, p in enumerate(P): p['id'] = 'd%d' % i
    E, warn = lampcore.build(z['end'], k, P, SMALL); E = json.loads(json.dumps(E, default=float))
    return dict(title=z['title'], name=EN[k.split('.')[1]], end=z['end'], kind=z['kind'], shell=z['shell'], lip=z.get('lip'), parts=P, opts=SMALL, Z=E), ' '.join(map(str, (k, z['kind'], 'n %.0f h %.0f R %.1f' % (L.n, L.h, np.max(L.D)), [p['type'] for p in P], 're' in E, len(json.dumps(E)), [q['text'] for q in warn])))


def main():
    S = json.load(open(SRC)); out = {}
    for k, z in S.items(): a.FL[z['end']][k] = z['shell']
    from concurrent.futures import ProcessPoolExecutor
    with ProcessPoolExecutor(5) as e:
        for k, r in zip(S, e.map(one, S.items(), chunksize=3)): out[k], t = r; print(t)
    t = OUT + '.tmp'; json.dump(out, open(t, 'w', encoding='utf8'), separators=(',', ':'), ensure_ascii=False); os.replace(t, OUT); print(len(out), os.path.getsize(OUT))


if __name__ == '__main__': main()
