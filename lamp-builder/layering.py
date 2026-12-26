""""""
import sys, os, json
import numpy as np
import lampcore, baselayout
from baselayout import seg, zone, un
a = lampcore.a
PACKS = {'sign': 'Signature', 'xray': 'X-Ray', 'claw': 'Claw', 'trident': 'Trident', 'bracket': 'Bracket', 'hexa': 'Hexa', 'apex': 'Apex', 'slash': 'Slash'}

FRONT = {
    'xray':    dict(top='brow',  hook='m4',  n=2, lid=.50, halo='none', turn='tray',   tex='smooth', skirt='step',  hold='smooth', deep='carbon'),
    'hexa':    dict(top='brow',  hook='hex', n=2, lid=None, halo='full', turn='drl',    tex='smooth', skirt='knurl', hold='bolts',  deep='comb'),
    'apex':    dict(top='edge',  hook='',    n=2, lid=.45, halo='full', turn='tray',   tex='smooth', skirt='flute', hold='lugs',   deep='satin'),
    'trident': dict(top='split', hook='',    n=3, lid=None, halo='none', turn='drl',    tex='rib',    skirt='step',  hold='bolts',  deep='rib'),
    'claw':    dict(top='',      hook='',    n=1, lid=None, halo='full', turn='blades', tex='smooth', skirt='knurl', hold='lugs',   deep='carbon'),
    'bracket': dict(top='',      hook='cee', n=2, lid=None, halo='none', turn='out',    tex='smooth', skirt='flute', hold='smooth', deep='black'),
    'slash':   dict(top='bolt',  hook='',    n=2, lid=.24, halo='open', turn='tray',   tex='rings',  skirt='step',  hold='lugs',   deep='rib'),
}
LOW = dict(top='low', hook='', n=2, lid=.42, halo='open', turn='tray', tex='smooth', skirt='flute', hold='lugs', deep='carbon')
SIGN = {
    '3000GT': dict(LOW, top='split', lid=.30, turn='tray', halo='full', deep='comb'), '350Z': dict(LOW, top='edge', lid=.35, deep='carbon'), 'A3': dict(FRONT['bracket'], top='low', turn='drl', deep='rib'),
    'CELICA': dict(LOW, lid=.38, halo='full'), 'CIVIC': dict(FRONT['hexa'], top='low', deep='carbon', halo='none'), 'ECLIPSE': dict(LOW, top='bolt', lid=.40, deep='rib'),
    'ESCALADE': dict(FRONT['bracket'], top='split', turn='drl', deep='comb'), 'FOCUS': dict(LOW, top='edge', lid=.30, halo='none', tex='rib'), 'G35': dict(FRONT['xray'], top='low', deep='comb'),
    'GOLF': dict(LOW, lid=None, halo='full', deep='satin'), 'GTO': dict(LOW, top='split', lid=.45, deep='comb'), 'IMPREZAWRX': dict(LOW, top='edge', lid=.55, halo='full', deep='carbon'),
    'IS300': dict(FRONT['trident'], top='low', n=2, halo='full'), 'LANCEREVO8': dict(LOW, top='bolt', lid=.28, halo='full'), 'MIATA': dict(LOW, top='edge', lid=.40, deep='rib'),
    'MUSTANGGT': dict(LOW, top='split', lid=.34, tex='rib', deep='comb'), 'NAVIGATOR': dict(FRONT['bracket'], top='edge', turn='drl', deep='rib'), 'PEUGOT': dict(LOW, lid=.25, deep='rib'),
    'RSX': dict(FRONT['xray'], top='edge', lid=.40), 'RX7': dict(LOW, top='edge', lid=.30, deep='carbon'), 'RX8': dict(LOW, top='brow', lid=.32, halo='full', deep='carbon'),
    'SKYLINE': dict(LOW, lid=.45, halo='full', deep='carbon'), 'SUPRA': dict(FRONT['trident'], top='low', halo='full', deep='comb', tex='rings'), 'TIBURON': dict(FRONT['hexa'], top='edge', halo='none', lid=.55),
    'TT': dict(LOW, top='split', lid=.50, halo='full', deep='satin')}
ROT = lambda t: np.array([[np.cos(t), np.sin(t)], [-np.sin(t), np.cos(t)]])
fine = lambda V, m=1.6: np.array(a.dp(np.array(V, float), m))
TOP, SHROUD, MASK, FLOOR = 10., 23., 28., 37.
dz_tube = lambda lv, z: round(z - 1.6 - lampcore.assembly.TUBE[lv] * 1.7, 1)
dz_plate = lambda lv, z: round(z - (4.6, 11., 19.)[lv - 1] * 1.7, 1)


def opening(L, side, car, P, o):
    """"""
    E, _ = lampcore.build(side, car, tidy([p for p in P if p['type'] != 'plate']), o)
    return a.sd(np.array(E['re']['o'], float).reshape(-1, 2) / 10, L.G) if 're' in E and not isinstance(E['re'].get('o'), type(None)) else None


arcs = lambda V: np.r_[0, np.cumsum(np.linalg.norm(np.diff(V, axis=0), axis=1))]


def tube(id, name, V, w0, w1, lv, role='turn', dz=0., s=(0, 1), cut=None, **k):
    return {'type': 'tube', 'id': id, 'name': name, 'pts': np.array(V), 'w0': w0, 'w1': w1, 'role': role, 'look': 'neon', 'level': lv, 'dz': dz, 's0': s[0], 's1': s[1], 'channel': 'through', **({'cut': [round(float(x), 2) for x in cut]} if cut is not None else {}), **k}


def plate(id, name, V, lv, dz=0., mat=None, skirt=None): return {'type': 'plate', 'id': id, 'name': name, 'pts': V, 'level': lv, 'dz': dz, **({'mat': mat} if mat else {}), **({'skirt': skirt} if skirt else {})}


def daylight(L, kind, w, c, up):
    """"""
    m = w + 4.6 * c
    if kind in ('brow', 'split'): V = a.cutline(a.browof(L, m), .03, .97)
    elif kind == 'edge':
        R = L.inner(m, tol=1.0); p = R[np.argmin(R @ L.ax)]; q = R[np.argmax(R[:, 0] - R[:, 1] * .9)]; V = a.cutline(a.cutring(R, q, p)[::-1], .05, .93)
    elif kind == 'low':
        R = L.inner(m, tol=.6); i = int(np.argmin(R @ L.ax)); R = np.roll(R, -i, 0); k = int(np.argmax(R @ L.ax + .75 * (R @ up))); V = R[:max(3, k + 1)]
        if len(V) > 2 and np.linalg.norm(V[1] - V[0]) < 6 * c: V = V[1:]
    elif kind == 'bolt':
        p, q = a.cutline(L.top(m, .04, .97, low=True), 0, .42), a.cutline(L.top(m + L.T * .17, .06, .96, low=True), .50, 1.); V = np.r_[fine(p, 1.5 * c), fine(q, 1.5 * c)]
    else: return None
    return fine(V, 1.5 * c)


def lenses(L, F, S, th, c):
    N = S['n'] if L.T >= 34 or S['n'] < 3 else 2; out = []
    if S['hook']:
        q, C, sx = a.fill(L, F, N); C = min(C, L.T * .46); r = C * (.56 if S['halo'] != 'none' else .60)
        for i, z in enumerate(q): out.append((z, r, (lambda A, z=z: np.array(A, float) * [C * sx, C] @ ROT(th) + z)))
        return out
    q, C = L.circles(F, N, row=.11); C = min(C, L.T * .47); hal = S['halo'] != 'none'; r = min(C / (1.34 if hal else 1.20), 17.5 * c * (1.25 if N == 1 else 1)); k = {1: (1,), 2: (.90, 1.), 3: (.86, .93, 1.)}[len(q)]
    return [(z, r * k[i], None) for i, z in enumerate(q)]


def room4(L, F, ax, c, seed=4, amax=.17):
    """"""
    rng = np.random.default_rng(seed); ok = L.G[F > 2.2 * c]
    if not len(ok): return None
    N = 9000; z = ok[rng.integers(len(ok), size=N)]; t = rng.uniform(-.55, .55, N) + np.arctan2(ax[1], ax[0]); k = rng.uniform(-.5, .5, N); A = rng.uniform(5 * c, amax * L.n, N); B = rng.uniform(2.6 * c, 7.5 * c, N)
    e = np.c_[np.cos(t), np.sin(t)] * A[:, None]; f = np.c_[-np.sin(t + k), np.cos(t + k)] * B[:, None]; m = np.full(N, 9.)
    for u, v in [(x, y) for x in (-1, -.5, 0, .5, 1) for y in (-1, 0, 1)]: m = np.minimum(m, L.at(F, z + u * e + v * f))
    j = int(np.argmax(np.where(m > .3, A * B, 0)))
    return (np.array([z[j] - e[j] - f[j], z[j] + e[j] - f[j], z[j] + e[j] + f[j], z[j] - e[j] + f[j]]), A[j], B[j]) if m[j] > .3 else None


def carrier(L, B, E, S, ax, up):
    """"""
    G = L.G; out = []
    if not E:
        Z = zone(L, B, .3); return [plate('mask', 'Main mask', Z, 2, dz_plate(2, MASK), None, S['skirt'])] if Z is not None else []
    z0, r0 = E[0][:2]
    if len(E) > 1: d = un(E[1][0] - z0); d = un(d - .35 * np.array([-d[1], d[0]])); mid = (z0 * E[1][1] + E[1][0] * r0) / (r0 + E[1][1])
    else: d = un(ax - .55 * up); mid = z0 - d * r0 * .2
    cut = (G - mid) @ d
    for id, nm, f, lv, z, sk, mat in (('mask', 'Main mask', -cut, 2, MASK, S['skirt'], None), ('deep', 'Floor under the lens', cut - .8, 3, FLOOR, 'step', S['deep'])):
        Z = zone(L, np.minimum(B, f), .3)
        if Z is not None: out.append(plate(id, nm, Z, lv, dz_plate(lv, z), mat, sk))
    return out


def seat(L, V, F):
    """"""
    V = np.array(V, float); C = V.mean(0); C = L.G[int(np.argmin(np.where(F > 1.5, np.linalg.norm(L.G - C, axis=1), 1e9)))]; t = np.full(len(V), .05)
    def ok(t): Q = C + (V - C) * t[:, None]; return L.at(F, np.concatenate([Q[i] + (Q[(i + 1) % len(Q)] - Q[i]) * np.linspace(0, 1, 24)[:, None] for i in range(len(Q))])).min() > 0
    for st in (.05, .01):
        go = True
        while go:
            go = False
            for i in range(len(V)):
                u = t.copy(); u[i] += st
                if u[i] <= 1 and ok(u): t = u; go = True
    return C + (V - C) * t[:, None]


def give(L, T, lens, c):
    """"""
    for e in lens:
        R = e['r'] * (1.30 if e.get('halo', 'none') != 'none' else 1.14) + 1.2; q = L.tuck(np.array([[e['x'], e['y']]], float), R + 5. * c)[0]
        for t in T:
            if t.get('circle') or t.get('arc') or t.get('closed'): continue
            V = np.array(t['pts'], float); V0 = V.copy()
            for _ in range(12):
                m9, j9, v9 = 0, 0, None
                for j in range(len(V) - 1):
                    W = V[j] + (V[j + 1] - V[j]) * np.linspace(0, 1, 30)[:, None]; d = np.linalg.norm(W - q, axis=1); i = int(d.argmin()); m = R + max(t['w0'], t['w1']) + 1.4 - d[i]
                    if m > m9: m9, j9, v9 = m, j, un(W[i] - q)
                if m9 < .3: break
                V[j9:j9 + 2] += v9 * m9 * .6; s = V - V0; n = np.linalg.norm(s, axis=1); V = V0 + s * np.minimum(1, 6.5 * c / np.maximum(n, 1e-6))[:, None]
            t['pts'] = V


def rework(car, parts, opts, S):
    """"""
    L = lampcore.base('F', car); G, D = L.G, L.D; c = float(np.clip(L.T / 62, .62, 1.3)); X = G[D > 0]; ax = np.linalg.svd(X - X.mean(0), full_matrices=False)[2][0]; ax = ax if ax[0] > 0 else -ax; up = np.array([-ax[1], ax[0]]); L.ax = ax; P = json.loads(json.dumps(parts)); lens = sorted([p for p in P if p['type'] == 'lens'], key=lambda p: np.array([p['x'], p['y']]) @ ax); T = [p for p in P if p['type'] == 'tube']; rest = [p for p in P if p['type'] in ('tray', 'wall')]; inner = []
    for p in list(T):
        V = lampcore.points(p); e = next((e for e in lens if np.linalg.norm(V - [e['x'], e['y']], axis=1).max() < 1.12 * e['r']), None)
        if p.get('level') == 0 or e: T.remove(p); inner.append((p, e or min(lens, key=lambda e: np.linalg.norm(V.mean(0) - [e['x'], e['y']]), default=None), np.array([(e or {}).get('x', 0), (e or {}).get('y', 0)], float), (e or {}).get('r', 1)))
    was = {id(e): (e['x'], e['y'], e['r']) for e in lens}
    give(L, T, lens, c); badge = [p for p in P if p['type'] == 'badge']
    for i, p in enumerate(T):
        V = L.tuck(lampcore.points(p) if p.get('arc') or p.get('circle') else np.array(p['pts'], float), max(p['w0'], p['w1']) + 4.2 * c)
        if p.get('circle'): V = lampcore.points(p)
        else: p['pts'] = V; [p.pop(k, None) for k in ('arc', 'ps')] if p.get('arc') else None
        l9 = np.concatenate([V[j] + (V[j + 1] - V[j]) * np.linspace(0, 1, 30)[:, None] for j in range(len(V) - 1)]); near = float(np.percentile(L.at(D, l9), 80)); role = p['role']; p.pop('pz', None)
        lv = 1 if role == 'drl' or (role == 'turn' and p['w0'] > 1.6 and not any(q['role'] == 'drl' and q['w0'] > 1.6 for q in T)) else 2; z = TOP if lv == 1 and near < 11 * c else MASK - 2.; p.update(level=lv, dz=dz_tube(lv, z), channel='through', name={'drl': 'Running light', 'turn': 'Running light + turn signal' if lv == 1 else 'Turn signal', 'accent': 'Accent light', 'amber': 'Turn signal'}[role] + (' %d' % (i + 1) if len(T) > 1 else ''))
    for i, p in enumerate(lens):
        c0 = np.array([p['x'], p['y']], float); hal = p.get('halo', 'none') != 'none'; kR = 1.30 if hal else 1.14; best = None
        for k9 in np.arange(1., .6, -.03):
            r = p['r'] * k9; R = r * kR + 1.2; q = L.tuck(c0[None], R + 5. * c)[0]
            for _ in range(30):
                g = np.zeros(2)
                for t in T:
                    V = lampcore.points(t); W = np.concatenate([V[j] + (V[j + 1] - V[j]) * np.linspace(0, 1, 40)[:, None] for j in range(len(V) - 1)]); d = np.linalg.norm(W - q, axis=1); j = int(d.argmin()); m = R + max(t['w0'], t['w1']) + 1.4 - d[j]
                    if m > 0: g += (q - W[j]) / max(d[j], 1e-6) * m
                for e in lens:
                    if e is not p: v = q - [e['x'], e['y']]; m = R + e['r'] * kR + 2. - np.linalg.norm(v); g += un(v) * max(0, m) * .6
                if np.linalg.norm(g) < .15: break
                q = q + g * .5
            free = min(L.at(D, q)[0] - R - 4.6 * c, 0) - np.linalg.norm(g)
            if free > -.8 and np.linalg.norm(q - c0) < .9 * p['r']: best = (q, r); break
            if best is None or free > best[2]: best = (q, r, free)
        for t in rest:
            V = np.array(t['pts'], float)
            if t['type'] == 'wall' and len(V) > 3 and np.linalg.norm(V - c0, axis=1).max() < 2.4 * p['r']: t['pts'] = best[0] + (V - c0) * max(best[1] / p['r'], (best[1] * kR + 3.6) / max(1e-6, np.linalg.norm(V - c0, axis=1).min())); t['pts'] = L.tuck(t['pts'], 5. * c); t['brow'] = 1
        p.update(x=float(best[0][0]), y=float(best[0][1]), r=float(best[1]), dz=2.5 * (len(lens) - 1 - i), name='Lens: ' + ('high beam' if i == 0 and len(lens) > 1 else 'low beam'), role='high' if i == 0 and len(lens) > 1 else 'low', hold=S.get('hold', 'lugs')); p.pop('rad', None)
        if p.get('bowl') == 'free': p['bowl'] = 'round'
        if p['bowl'] == 'lid': p['lid'] = round(float(np.clip(p.get('lid', .5) * (.75 if p.get('lid', .5) > .5 else 1), .2, .6)), 2)
        p['open'] = 1.12
    for p, e, _, _ in inner:
        if not e: continue
        x, y, r = was[id(e)]; k = e['r'] / r; f = lambda V: (np.array([e['x'], e['y']]) + (np.array(V, float) - [x, y]) * k)
        if p.get('circle'): z = f(p['circle'][:2]); p['circle'] = [round(float(z[0]), 1), round(float(z[1]), 1), round(p['circle'][2] * k, 1)]
        elif p.get('arc'): p['arc'] = [round(float(v), 1) for v in np.r_[f(p['arc'][:2]), p['arc'][2] * k]] + list(p['arc'][3:])
        else: p['pts'] = f(p['pts'])
    for p in rest: p.update(name={'amber': 'Turn signal', 'turn': 'Light block + turn signal', 'drl': 'Light block'}[p.get('role') or 'amber'] if p['type'] == 'tray' else 'Divider', level=2, dz=dz_tube(2, MASK - 1. if p['type'] == 'tray' else 17. if p.get('brow') else SHROUD)); p.pop('pz', None); p.update(name='Brow over the lens') if p.pop('brow', 0) else None
    o = {**{k: v for k, v in opts.items() if k in ('turn', 'shine')}, 'steps': .3, 'form': 'real', 'skirt': S['skirt'], 'tex': S.get('tex', 'smooth')}; body = T + rest + lens; op = opening(L, 'F', car, body, o)
    if op is None: op = D - 7 * c
    F = np.minimum(op - 2.2, D - 4 * c)
    for p in lens: F = np.minimum(F, np.linalg.norm(G - [p['x'], p['y']], axis=1) - p['r'] * (1.36 if p.get('halo', 'none') != 'none' else 1.2) - 3.)
    for p in T: F = np.minimum(F, seg(G, lampcore.points(p)) - max(p['w0'], p['w1']) - 1.8)
    for p in rest:
        if p['type'] == 'tray': p['pts'] = seat(L, p['pts'], F - 2.)
    for p in rest: V = np.array(p['pts'], float); F = np.minimum(F, -a.sd(V if a.x2(V[1] - V[0], V[2] - V[1]) > 0 else V[::-1], G) - 1.4) if p['type'] == 'tray' else np.minimum(F, seg(G, V) - 2.6)
    for p in badge:
        for W in np.arange(p['w'], 4.4, -.5):
            m = np.min([L.at(F, G + [u * W, v * W * .255]) for u in (-1, -.5, 0, .5, 1) for v in (-1, 1)], axis=0)
            if m.max() > .4: j = int(np.argmin(np.where(m > .4, np.linalg.norm(G - [p['x'], p['y']], axis=1), 1e9))); body.append({**p, 'name': 'Mach1 badge', 'x': G[j][0], 'y': G[j][1], 'w': W, 'rot': p.get('rot', 0), 'level': 2, 'dz': dz_tube(2, MASK - 1.2)}); break
    q = opening(L, 'F', car, body, o); E = [(np.array([p['x'], p['y']]), p['r']) for p in lens]
    return carrier(L, (op if q is None else q) - 1., E, S, ax, up) + body + [p for p, *_ in inner], o


def front(car, pack):
    S = dict(SIGN[car] if pack == 'sign' else FRONT[pack]); L = lampcore.base('F', car); G, D = L.G, L.D; c = float(np.clip(L.T / 62, .62, 1.3))
    X = G[D > 0]; ax = np.linalg.svd(X - X.mean(0), full_matrices=False)[2][0]; ax = ax if ax[0] > 0 else -ax; up = np.array([-ax[1], ax[0]]); L.ax = ax; th = float(np.arctan2(ax[1], ax[0])); L.th = th; s = G @ ax; lo, hi = s[D > 0].min(), s[D > 0].max(); P = []
    tilt = round(float(np.clip(th * .7, .16, .6)), 2); w = round(2.0 * c, 1); F = D - 4.4 * c

    V = daylight(L, S['top'], w, c, up)
    if V is not None:
        role = 'drl' if S['turn'] in ('tray', 'out') else 'turn'
        if S['top'] == 'split':
            for i in range(3): P.append(tube('drl%d' % i, 'Running light %d' % (i + 1), fine(a.cutline(V, (i + .05) / 3, (i + .93) / 3)), w, w, 1, role, dz_tube(1, TOP), (round(i / 3, 2), round((i + 1) / 3, 2)), cut=un(ax + .9 * up)))
        else: P.append(tube('drl', 'Running light' + (' + turn signal' if role == 'turn' else ''), V, w * (.55 if S['top'] == 'bolt' else 1), w * (1.15 if S['top'] == 'bolt' else 1), 1, role, dz_tube(1, MASK - 2. if S['top'] == 'bolt' else TOP)))
        F = np.minimum(F, seg(G, V) - w - 2.4 * c)

    FL = F
    if S['turn'] == 'blades': FL = np.minimum(np.where(s > lo + .46 * (hi - lo), F, F - 99), s - (lo + .42 * (hi - lo)))
    elif S['turn'] == 'out': FL = np.minimum(F, lo + .84 * (hi - lo) - s)
    elif S['turn'] == 'tray' and not S['hook']: FL = np.where(s > lo + .27 * (hi - lo), F, F - 99)

    E = lenses(L, FL, S, th, c); n = len(E); busy = np.full(len(G), 99.); names = {1: ['Lens: low + high beam'], 2: ['Lens: high beam', 'Lens: low beam'], 3: ['Lens: high beam', 'Lens: low beam 1', 'Lens: low beam 2']}[n]
    lens = []; shroud = []; shrink = 1.
    if E[0][2] and n > 1:
        dense = lambda V: np.concatenate([V[j] + (V[j + 1] - V[j]) * np.linspace(0, 1, 16)[:, None] for j in range(len(V) - 1)])
        while shrink > .6:
            A9 = [dense(L.tuck(z + (put(np.array(a.HOOK[S['hook']]) * .90) - z) * shrink, w + 4.4 * c)) for z, _, put in E]
            if min(np.linalg.norm(x[:, None] - y[None], axis=2).min() for i, x in enumerate(A9) for y in A9[i + 1:]) > 1.64 * w + 3.4 * c: break
            shrink -= .04
    for i, (z, r, put) in enumerate(E):
        lid = S['lid']; r = r * max(shrink, .8) if put else r; lens.append({'type': 'lens', 'id': 'l%d' % i, 'name': names[i], 'x': z[0], 'y': z[1], 'r': r, 'role': 'bi' if n == 1 else 'high' if i == 0 else 'low', 'bowl': 'lid' if lid else 'round', 'open': 1.12, 'lid': lid or .6, 'ang': tilt if lid else 0, 'dz': 2.5 * (n - 1 - i), 'halo': S['halo'], 'halow': 1.6 if n < 3 else 1.3, 'halor': 'drl', 'haloa': round(90 + np.degrees(tilt)) if lid else 90, 'hold': S['hold'], **({'ears': False} if S['hook'] else {})})
        R = r * (1.36 if S['halo'] != 'none' else 1.13) + 1.; busy = np.minimum(busy, np.linalg.norm(G - z, axis=1) - R)
        if put:
            hk = np.array(a.HOOK[S['hook']]) * .90
            if S['hook'] == 'hex': hk = np.array([(-.10, .92), (-.80, .46), (-.80, -.46), (0, -.92), (.80, -.46), (.80, .46)])
            Hk = L.tuck(z + (put(hk) - z) * shrink, w + 4.4 * c); ww = round(w * .82, 2); own = tube('h%d' % i, 'Shroud light %d' % (i + 1), Hk, ww, ww, 2, 'drl' if S['turn'] == 'tray' else 'turn', dz_tube(2, SHROUD + 1. + 2.5 * (n - 1 - i)), (round(i / n, 2), round((i + 1) / n, 2))); P.append(own)
            C = a.hull(np.r_[Hk, z + (R + 1.) * np.c_[np.cos(np.arange(16) * np.pi / 8), np.sin(np.arange(16) * np.pi / 8)]]); f = np.minimum(np.minimum(a.sd(np.array(C), G) + ww + 1.9 * c, D - 3.6 * c), F + 1.2 * c); shroud.append((i, f)); busy = np.minimum(busy, -f)
    F2 = np.minimum(F, busy - 1.2 * c)
    # turn signal
    if S['turn'] == 'tray':
        op = opening(L, 'F', car, P + lens, {'steps': S.get('steps', .7), 'form': 'real'}); q = room4(L, F2 if op is None else np.minimum(F2, op - 1.5), ax, c)
        if q and q[1] * q[2] > 26 * c * c: P.append({'type': 'tray', 'id': 'amber', 'name': 'Turn signal', 'pts': q[0], 'rows': 2 if q[2] > 4 * c else 1, 'cols': int(np.clip(round(q[1] / 3.4), 3, 7)), 'role': 'amber', 'look': 'led', 'level': 2, 'dz': dz_tube(2, MASK - 1.)}); K = q[0]; K = K if a.x2(K[1] - K[0], K[2] - K[1]) > 0 else K[::-1]; F2 = np.minimum(F2, -a.sd(K, G) - 1.)
        elif V is not None:
            for p in P:
                if p['id'].startswith('drl'): p['role'] = 'turn'; p['name'] = p['name'].replace('Running light', 'Running light + turn signal')
    if S['turn'] == 'blades':
        dr = un(up + .55 * ax); nn = np.array([dr[1], -dr[0]]); t = np.arange(-200, 260, .5); bw = L.T * .07; z0, r0 = E[0][:2]; hi9 = float(z0 @ nn) - r0 * 1.45; fr = np.minimum(np.minimum(F, busy - 1.2 * c), D - 6.5 * c)
        def run(o):
            p = nn * o + t[:, None] * dr; k = np.nonzero(L.at(fr, p) * ((p > 0).all(1) & (p[:, 0] < L.n) & (p[:, 1] < L.h)) > .5)[0]
            if not len(k): return 0, None
            k = max(np.split(k, np.nonzero(np.diff(k) > 1)[0] + 1), key=len); return len(k) * .5, p[[k[0], k[-1]]]
        O = [o for o in np.arange((L.P @ nn).min(), hi9, 1.) if run(o)[0] > 10 * c]
        if O:
            bw = min(bw, (hi9 - bw - O[0]) / 7.2); first = max(O[0] + bw, hi9 - bw * 1.6 - 8.8 * bw)
            for i, o in enumerate(np.linspace(first, hi9 - bw * 1.6, 3)):
                l, V3 = run(o)
                if l > 8 * c: P.append(tube('b%d' % i, 'Blade %d: running + turn' % (i + 1), V3, round(bw, 1), round(bw * .8, 1), 1, 'turn', dz_tube(1, 20. + 3. * i), (round(i / 3, 2), round((i + 1) / 3, 2)), cut=ax)); F2 = np.minimum(F2, seg(G, V3) - bw - 1.5 * c)
    if S['turn'] == 'out':
        m = w + 4.6 * c; e = max(float((np.array(p['pts']) @ ax).max()) for p in P if p['id'].startswith('h')); R = L.G[(np.abs(D - m) < .4) & (s > e + 2.6 * w)]
        if len(R) > 6 and np.ptp(R @ up) > .25 * L.T:
            t = R[np.argmax(R @ up - .5 * (R @ ax))]; b = R[np.argmin(R @ up + .5 * (R @ ax))]; K = L.tuck(fine(a.cutring(L.inner(m), b, t), 1.5 * c), m - .6); P.append(tube('out', 'Bracket: running + turn', K, w, w, 1, 'turn', dz_tube(1, TOP))); F2 = np.minimum(F2, seg(G, K) - w - 1.5 * c)
    if n == 3 and pack in ('trident', 'sign'):
        for i in range(2):
            (z0, r0, _), (z1, r1, _) = E[i], E[i + 1]; d = un(z1 - z0); m = z0 + d * (np.linalg.norm(z1 - z0) + r0 - r1) / 2; v = un(np.array([-d[1], d[0]]) + .25 * d); t = np.arange(-60, 60, .5); g = L.at(np.minimum(F, D - 5 * c), m + t[:, None] * v) > 0; k = t[g & (np.abs(t) < min(r0, r1) * 1.05)]
            if len(k) > 12: P.append({'type': 'wall', 'id': 'w%d' % i, 'name': 'Divider %d' % (i + 1), 'pts': np.array([m + k[0] * v, m + k[-1] * v]), 'w': 1.1, 'level': 2, 'dz': dz_tube(2, SHROUD), 'edge': 'chrome'})

    o = {'steps': S.get('steps', .7), 'turn': 'own' if S['top'] == 'split' or S['turn'] == 'blades' else 'auto', 'form': 'real', 'skirt': S['skirt'], 'tex': S['tex']}
    op = opening(L, 'F', car, P + lens, o); F2 = np.minimum(F2, op - 2.4) if op is not None else F2; op = D - 7 * c if op is None else op

    for W in np.arange(9.5, 3.9, -.5) * min(1, c + .15):
        m = np.min([L.at(F2 if W > 4.4 else np.minimum(np.minimum(F, busy), op - 1.5), G + [u * W, v * W * .255]) for u in (-1, -.5, 0, .5, 1) for v in (-1, 1)], axis=0); j = int(np.argmax(m))
        if m[j] > .4: P.append({'type': 'badge', 'id': 'mach', 'name': 'Mach1 badge', 'x': G[j][0], 'y': G[j][1], 'w': W, 'level': 2, 'dz': dz_tube(2, MASK - 1.2)}); break
    q = opening(L, 'F', car, P + lens, o); op = op if q is None else q; B = op - 1.; Z9 = []
    if shroud:
        for i, f in shroud:
            for j, g in shroud:
                if j > i: f = np.minimum(f, -g - 1.2)
            Z = zone(L, np.minimum(f, B), .3)
            if Z is not None: Z9.append(plate('sh%d' % i, 'Lens shroud %d' % (i + 1), Z, 2, dz_plate(2, SHROUD + 2.5 * (n - 1 - i)), None, S['skirt']))
        o['mats'] = ['piano', 'satin', 'black', S['deep']]
    else:
        Z9 += carrier(L, B, E, S, ax, up)
    return Z9 + P + lens, o


_old = None


def rear(car, pack):
    """"""
    global _old
    if _old is None: _old = json.load(open(os.path.join(lampcore.DEV, 'aero.json')))
    if car not in _old[pack]['R']: return None
    P = lampcore.parts_of(_old[pack]['R'][car]); L = lampcore.base('R', car); D = L.D; c = float(np.clip(L.T / 62, .62, 1.3)); T = [p for p in P if p['type'] == 'tube']; R = [p for p in P if p['type'] == 'ring']; o = {'steps': .25, 'turn': 'auto', 'form': 'real', 'skirt': 'step', 'tex': 'smooth'}
    ds = lampcore.discs('R', car); big = max([p['w1'] for p in T], default=1); k = 0
    for i, p in enumerate(R): p.update(id='r%d' % i, name='Tunnel %d' % (i + 1))
    if ds:
        for i, p in enumerate(T): p.update(id='t%d' % i, name='Light ring %d' % (i + 1), level=1, dz=0.)
        return R + T, {'steps': 1, 'turn': 'auto', 'form': 'real'}
    for p in R:
        c0 = np.array([p['x'], p['y']]); r = p['r']
        for k9 in (1., .96, .92, .88, .84):
            q = L.tuck(c0[None], r * k9 * 1.04 + 7.5)[0]; ok = L.at(D, q)[0] > r * k9 * 1.04 + 7. and np.linalg.norm(q - c0) < .3 * r and all(np.linalg.norm(q - [e['x'], e['y']]) > (r * k9 + e['r']) * 1.05 + 1.5 for e in R if e is not p)
            if ok: break
        if not ok: q = c0
        p.update(x=float(q[0]), y=float(q[1]), r=r * k9)
    if pack in ('apex', 'bracket') and not T:
        for i, p in enumerate(R):
            z, r = np.array([p['x'], p['y']]), p['r']; g = (i / len(R), (i + 1) / len(R)); w = float(min(a.bw_of(L) * 1.1, r * .10))
            if r < 8: continue
            if pack == 'apex': t = np.radians(np.linspace(-232, 52, 25)); K = [z + r * .97 * np.c_[np.cos(t), np.sin(t)]]; p['r'] = r * .74
            else: K = [z + r * 1.16 * np.array([(q * .22, -.84), (q * .62, -.62), (q * .84, 0), (q * .62, .62), (q * .22, .84)]) for q in (1, -1)]; p['r'] = r * .68
            for V in K: T.append(dict(type='tube', pts=L.tuck(V, w + 5.), closed=False, w0=round(w, 2), w1=round(w, 2), role='turn', look='neon', s0=round(g[0], 2), s1=round(g[1], 2), level=1, dz=0., channel='through'))
    for i, p in enumerate(T):
        d = p['dz'] + (0, 1.5, 6.1, 11.1)[p['level']]; lv = 1 if d < 1.9 else 2 if d < 3.9 else 3; k = max(k, lv)
        p.update(id='t%d' % i, name={1: 'Tail light + turn signal', 2: 'Inner line', 3: 'Deep line'}[lv], level=lv, channel='through', dz=dz_tube(lv, (0, 20., 26., 31.)[lv]))
        if p.get('cut') is None: p.pop('cut', None)
    op = opening(L, 'R', car, R + T, o); F = np.full(len(L.G), 99.); X = []
    for p in R: F = np.minimum(F, np.linalg.norm(L.G - [p['x'], p['y']], axis=1) - p['r'] * 1.06 - 2.5)
    for p in T: F = np.minimum(F, seg(L.G, lampcore.points(p)) - max(p['w0'], p['w1']) - 1.8)
    def seat(W, ratio, F, best):
        for w in W:
            m = np.min([L.at(F, L.G + [u * w, v * w * ratio]) for u in (-1, -.5, 0, .5, 1) for v in (-1, 1)], axis=0); z = np.where(m > .4, best, -1e9); j = int(np.argmax(z))
            if m[j] > .4: return L.G[j], w
    if op is not None:
        F = np.minimum(F, op - 1.8); q = seat(np.array([14, 12, 10, 8.5, 7, 5.5]) * min(1.1, c + .1), .34, F, -L.G[:, 1])
        if q: X.append({'type': 'rev', 'id': 'rev', 'name': 'Reverse light', 'x': q[0][0], 'y': q[0][1], 'w': q[1], 'h': q[1] * .34, 'level': 2, 'dz': dz_tube(2, MASK + .5)}); F = np.minimum(F, np.maximum(np.abs(L.G[:, 0] - q[0][0]) - q[1], np.abs(L.G[:, 1] - q[0][1]) - q[1] * .34) - 1.6)
        q = seat(np.array([10, 9, 8, 7, 6, 5]) * min(1.05, c + .1), .255, F, np.minimum(F, 6.))
        if q: X.append({'type': 'badge', 'id': 'mach', 'name': 'Mach1 badge', 'x': q[0][0], 'y': q[0][1], 'w': q[1], 'level': 2, 'dz': dz_tube(2, MASK - 1.2)})
        q = opening(L, 'R', car, R + T + X, o); Z = zone(L, (op if q is None else q) - 1., .3)
        if Z is not None: return [plate('mask', 'Main mask', Z, 2, dz_plate(2, MASK), None, 'step')] + R + T + X, o
    return R + T + X, o


def tidy(P): return [{k: (np.round(np.array(v, float), 1).tolist() if k == 'pts' else round(float(v), 2 if k in ('open', 'lid', 'halow', 'ang', 's0', 's1', 'w0', 'w1') else 1) if isinstance(v, (float, np.floating)) else v) for k, v in p.items()} for p in P]


def make(side, car, pack): return settle(side, car, *(front(car, pack) if side == 'F' else rear(car, pack)))


def settle(side, car, P, o):
    P = tidy(P)
    for _ in range(12):
        E, W = lampcore.build(side, car, P, o); bad = {x['id'] for x in W}
        if not bad: break
        for p in list(P):
            if p['id'] not in bad: continue
            if p['type'] in ('lens', 'ring') and p['r'] > 4: p['r'] = round(p['r'] * .94, 1)
            elif p['type'] != 'tube': P.remove(p)
    return {'parts': P, 'opts': o}, [x['text'] for x in W], len(json.dumps(E))


def rework_rear(car, parts, opts, S):
    """"""
    L = lampcore.base('R', car); D = L.D; c = float(np.clip(L.T / 62, .62, 1.3)); P = json.loads(json.dumps(parts)); T = [p for p in P if p['type'] == 'tube']; R = [p for p in P if p['type'] == 'ring']; rest = [p for p in P if p['type'] in ('tray', 'wall')]
    o = {**{k: v for k, v in opts.items() if k in ('turn', 'shine')}, 'steps': .25, 'form': 'real', 'skirt': S['skirt'], 'tex': S['tex']}
    for i, p in enumerate(R):
        c0 = np.array([p['x'], p['y']], float); q = c0
        for k9 in (1., .96, .92, .88, .84):
            z = L.tuck(c0[None], p['r'] * k9 * 1.04 + 7.5)[0]
            if L.at(D, z)[0] > p['r'] * k9 * 1.04 + 7. and np.linalg.norm(z - c0) < .3 * p['r']: q = z; p['r'] *= k9; break
        p.update(x=float(q[0]), y=float(q[1]), name='Tunnel %d' % (i + 1))
    for p in T:
        lv = int(np.clip(p.get('level', 1), 1, 3)); V = lampcore.points(p) if p.get('arc') or p.get('circle') else np.array(p['pts'], float); p.pop('pz', None)
        if not p.get('circle'): p['pts'] = L.tuck(V, max(p['w0'], p['w1']) + 4.2 * c); [p.pop(k, None) for k in ('arc', 'ps')] if p.get('arc') else None
        p.update(level=lv, dz=dz_tube(lv, (0, 20., 26., 31.)[lv]), channel='through', name={1: 'Tail light', 2: 'Inner line', 3: 'Deep line'}[lv] + (' + turn signal' if p['role'] == 'turn' and lv == 1 else ''))
    body = R + T + rest; op = opening(L, 'R', car, body, o); op = D - 7 * c if op is None else op; F = np.minimum(op - 1.8, D - 4 * c)
    for p in R: F = np.minimum(F, np.linalg.norm(L.G - [p['x'], p['y']], axis=1) - p['r'] * 1.06 - 2.5)
    for p in T: F = np.minimum(F, seg(L.G, lampcore.points(p)) - max(p['w0'], p['w1']) - 1.8)
    for p in rest:
        p.pop('pz', None); p.update(level=2, dz=dz_tube(2, MASK - 1. if p['type'] == 'tray' else SHROUD), name='Light block' if p['type'] == 'tray' else 'Divider')
        if p['type'] == 'tray': p['pts'] = seat(L, p['pts'], F - 1.5)
        V = np.array(p['pts'], float); F = np.minimum(F, -a.sd(V if a.x2(V[1] - V[0], V[2] - V[1]) > 0 else V[::-1], L.G) - 1.4) if p['type'] == 'tray' else np.minimum(F, seg(L.G, V) - 2.6)
    for p in [p for p in P if p['type'] == 'rev'] + [p for p in P if p['type'] == 'badge']:
        w0 = p['w']; k = p['h'] / p['w'] if p.get('h') else .34 if p['type'] == 'rev' else .255
        for W in np.arange(w0, 3.9, -.5):
            m = np.min([L.at(F, L.G + [u * W, v * W * k]) for u in (-1, -.5, 0, .5, 1) for v in (-1, 1)], axis=0)
            if m.max() > .4: break
        else: continue
        j = int(np.argmin(np.where(m > .4, np.linalg.norm(L.G - [p['x'], p['y']], axis=1), 1e9))); h = W * k; p.update(x=L.G[j][0], y=L.G[j][1], w=W, level=2, name='Reverse light' if p['type'] == 'rev' else 'Mach1 badge', dz=dz_tube(2, MASK + (.5 if p['type'] == 'rev' else -1.2)))
        if p.get('h'): p['h'] = h
        F = np.minimum(F, np.maximum(np.abs(L.G[:, 0] - p['x']) - W, np.abs(L.G[:, 1] - p['y']) - h) - 1.6); body.append(p)
    return base_mask(L, 'R', car, body, o, S), o


def base_mask(L, side, car, body, o, S):
    q = opening(L, side, car, body, o); B = (L.D - 7 * float(np.clip(L.T / 62, .62, 1.3)) if q is None else q) - 1.
    if side == 'R': return carrier(L, B, [], S, None, None) + body
    X = L.G[L.D > 0]; ax = np.linalg.svd(X - X.mean(0), full_matrices=False)[2][0]; ax = ax if ax[0] > 0 else -ax; up = np.array([-ax[1], ax[0]])
    E = [(np.array([p['x'], p['y']]), p['r']) for p in sorted([p for p in body if p['type'] == 'lens'], key=lambda p: np.array([p['x'], p['y']]) @ ax)]
    return carrier(L, B, E, S, ax, up) + body


def layers(side, car, parts, opts):
    """"""
    o = dict(opts or {}); mats = o.get('mats') or []; P = [p for p in parts if not p.get('hidden')]; hid = [p for p in parts if p.get('hidden')]
    if side == 'R' and lampcore.discs(side, car): raise ValueError('Only the rings change here: this lamp has no housing and no layers')
    if not any(p['type'] in ('tube', 'lens', 'ring', 'tray') for p in P): raise ValueError('Draw some lenses or lines first')
    deep = next((p.get('mat') for p in P if p.get('id') == 'deep'), None) or (mats[3] if len(mats) > 3 else None) or 'carbon'; S = dict(skirt=o.get('skirt') or 'step', tex=o.get('tex') or 'smooth', deep=deep)
    keep = {k: v for k, v in o.items() if k != 'deep'}; L = lampcore.base(side, car)
    if not any(p.get('id') == 'mask' for p in P) and any(str(p.get('name', '')).startswith('Shroud') for p in P): Q, o2, again = json.loads(json.dumps(P)), o, True
    elif any(p.get('id') == 'mask' for p in P):
        body = json.loads(json.dumps([p for p in P if p.get('id') not in ('mask', 'deep')])); Q, o2 = base_mask(L, side, car, body, o, S), o; again = True
    else: Q, o2 = (rework if side == 'F' else rework_rear)(car, P, o, S); again = False
    r, w, _ = settle(side, car, Q, {**keep, **o2}); N = {p['id']: p for p in r['parts']}; nm = {'lens': 'lens', 'ring': 'tunnel', 'badge': 'badge', 'tray': 'light block', 'wall': 'wall', 'rev': 'reverse light', 'plate': 'plate', 'inlay': 'cover', 'tube': 'line'}
    gone = [nm[p['type']] for p in P if p['id'] not in N and p.get('id') not in ('mask', 'deep')]; small = ['%s %d%%' % (nm[p['type']], round(100 * N[p['id']]['r'] / p['r'])) for p in P if p['type'] in ('lens', 'ring') and p['id'] in N and N[p['id']]['r'] < .93 * p['r']]
    return {'parts': r['parts'] + hid, 'opts': r['opts'], 'gone': gone, 'small': small, 'again': again, 'warn': w}
