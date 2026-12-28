"""A lamp of separate parts, like a real one: outer mask, inner mask in the depth, free-standing lens barrels, light guides on holders.

The heights are worked out by the widget (widget.py, assembly.js); here are only the outlines in plan. Depths in lamp units (2.2 mm) from the front plane:
  at depth 1 (factor re.z = 1.7): light guides 8 / 19 / 29, edge of the lens barrel 25, inner edge of the outer mask 27, inner mask 37-43, floor 78.
  opts.deep changes the depth of the whole lamp together with the tubes.
"""
import numpy as np
import blades
import aero as a
soften = lampa_region = None  # given by lampcore.py
import frames, finishes

TUBE = (0, 3.8, 10.3, 16.2)  # tube levels 1..3 at factor 1 (the widget adds 1.6)
LENS = 15.
LOCK = {'none': 0, 'smooth': 1, 'lugs': 2, 'bolts': 3}
FRONT = -6.5  # the part does not fit closer to the glass
SKIRT = ('smooth', 'flute', 'step', 'knurl')
MATS = ('piano', 'satin', 'black', 'carbon', 'chrome', 'comb', 'rib', 'amber', 'ruby', 'frost', 'silver', 'titan', 'alu', 'grain', 'anod', 'flute', 'graf')
GLOW = {'body': 0, 'flat': 1, 'edge': 2}
GEM = {'amber': 65, 'ruby': 66, 'frost': 67, 'tail': 87, 'stop': 88, 'back': 89, 'blink': 90, 'mla': 91, 'cell': 92, 'crys': 93, 'line': 94, 'edger': 95, 'crysr': 96, 'cellr': 97, 'laser': 98}
ROLES = ('drl', 'turn', 'accent', 'amber')
WAYS = {'back': 1, 'out': 2, 'in': 3, 'all': 4}


def scale(o): return round(1.7 * float(np.clip(float(o.get('deep', 1)), .5, 1.6)), 3)


def collar(p):
    """"""
    k = p.get('collar', 'none'); r = float(p['r'])
    if k == 'none' and p.get('carc', 'none') == 'none': return None
    return (float(np.clip(float(p.get('collarw', .34)), .12, .9)) * r if k != 'none' else 1.2, float(np.clip(float(p.get('carcw', .26)), .1, .6)) * r if p.get('carc', 'none') != 'none' else 0.)


def collar_entry(p, R):
    """"""
    c = collar(p)
    if not c: return 0
    have = max(1.5, R - float(p['r']) * 1.03 - .9 - (2 * float(p.get('halow', 1.3)) + 1.6 if p.get('halo', 'none') != 'none' else 0)); k = min(1., have / max(.1, c[0] + c[1])); w2 = c[1] * k
    a, h = np.radians(float(p.get('carca', 0))), np.radians(float(np.clip(float(p.get('carcs', 130)), 30, 360))) / 2; role = p.get('carcr', 'none')
    return [round(c[0] * k, 2), round(w2, 2), int(p.get('collar', 'none') == 'fins'), round(float(a - h), 3), round(float(a + h), 3), (ROLES.index(role) if role in ROLES else -1)]


def lamels(p, L):
    """"""
    V = tray_outline({**p, 'grid': 'even'}); n = int(np.clip(int(p.get('n', 6)), 1, 24)); w = float(p.get('w', .8)); S = strip(p, V) if p.get('flow') == 'shape' else None; out = []
    if S:
        f = S[0]
        for i in range(n):
            q = f(np.linspace(.01, .99, 28), (i + .5) / n)
            if (q[-1, 0] < q[0, 0]): q = q[::-1]
            out.append(q)
    else:
        t = np.radians(float(p.get('ang', 0))); X, Y = np.array([np.cos(t), np.sin(t)]), np.array([-np.sin(t), np.cos(t)]); q = V @ np.c_[X, Y]; lo, hi = q.min(0), q.max(0)
        for i in range(n):
            y = lo[1] + (hi[1] - lo[1]) * (i + .5) / n; x = np.arange(lo[0], hi[0], .25); ok = a.sd(q, np.c_[x, np.full(len(x), y)]) > 0; e = np.flatnonzero(np.diff(np.r_[0, ok.astype(int), 0])).reshape(-1, 2)
            for j, k in e:
                if x[k - 1] - x[j] > max(2., 2 * w): out.append(np.array([[x[j], y], [x[k - 1], y]]) @ np.c_[X, Y].T)
    R = []
    for q in out:
        l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]; s = np.linspace(0, l[-1], max(3, int(l[-1] * 2))); P = np.c_[np.interp(s, l, q[:, 0]), np.interp(s, l, q[:, 1])]; ok = L.at(L.D, P) > w + 1.6; e = np.flatnonzero(np.diff(np.r_[0, ok.astype(int), 0])).reshape(-1, 2)
        for j, k in e:
            if s[k - 1] - s[j] > max(2., 2 * w): Q = P[j:k]; R.append(Q[[0, -1]] if len(q) == 2 else Q[np.unique(np.linspace(0, len(Q) - 1, 14).astype(int))])
    return R


def barrels(lenses, L):
    """Barrel radius of each lens: slightly larger than the lens, but neighbours touch neither each other nor the lamp edge."""
    out = []
    for p in lenses:
        r = float(p['r']); R = r * float(np.clip(1.10 + (float(p.get('open', 1.12)) - 1.12) * .25, 1.08, 1.24)) + .6
        if p.get('halo', 'none') != 'none': R = max(R, r * 1.03 + 2 * float(p.get('halow', 1.3)) + 1.9)  # a shroud with a light ring is wider
        c = collar(p)
        if c: R = max(R, r * 1.03 + .9 + c[0] + c[1] + (2 * float(p.get('halow', 1.3)) + 1.6 if p.get('halo', 'none') != 'none' else 0))
        for q in lenses:
            if q is p: continue
            l = float(np.hypot(p['x'] - q['x'], p['y'] - q['y']))
            if l > 1: R = min(R, l * r / (r + float(q['r'])) - 1.5)
        out.append(max(R, r * 1.045))
    return out


GLASS = .138


def sliced(p):
    """"""
    if p.get('bowl') != 'lid': return None
    h = (max(.1, float(p.get('lid', .6))) + GLASS) * float(p['r'])
    if h > .985 * float(p['r']): return None
    return float(p.get('ang', 0)) + np.pi / 2, h


def bend(p, R):
    """"""
    r = float(p['r']); h = sliced(p)[1] + R - r; q = min(max(.02 * r, .12 * r + R - r), .9 * h); return h, q, float(np.sqrt(max(0., (R - q) ** 2 - (h - q) ** 2))), q


def corner(p): h, q, xc, _ = bend(p, float(p['r'])); return float(np.arctan2(xc, h - q))


def rim(p, R, t):
    """"""
    t = np.asarray(t, float); c = np.array([float(p['x']), float(p['y'])]); k = sliced(p)
    if k is None: return c + R * np.c_[np.cos(t), np.sin(t)]
    h, q, xc, _ = bend(p, R); h1, q1, x1, _ = bend(p, float(p['r'])); d1 = np.arctan2(x1, h1); d2 = np.arctan2(x1, h1 - q1); e = np.arctan2(xc, h - q)
    d = (t - k[0] + np.pi) % (2 * np.pi) - np.pi; g = np.sign(d); d = np.abs(d); a = e * np.clip((d - d1) / max(1e-6, d2 - d1), 0, 1); b = e + (np.pi - e) * np.clip((d - d2) / (np.pi - d2), 0, 1)
    x = np.where(d < d1, xc * np.tan(np.minimum(d, d1)) / np.tan(d1), np.where(d < d2, xc + q * np.sin(a), R * np.sin(b))); y = np.where(d < d1, h, np.where(d < d2, h - q + q * np.cos(a), R * np.cos(b)))
    n = np.array([np.cos(k[0]), np.sin(k[0])]); return c + y[:, None] * n + (g * x)[:, None] * np.array([-n[1], n[0]])


def room(p, R, G):
    """"""
    w = G - np.array([float(p['x']), float(p['y'])]); l = np.linalg.norm(w, axis=1); k = sliced(p)
    if k is None: return R - l
    h, q, xc, _ = bend(p, R); n = np.array([np.cos(k[0]), np.sin(k[0])]); y = w @ n; x = np.abs(w @ np.array([-n[1], n[0]])); a = y - (h - q); b = l - (R - q); e = np.arctan2(xc, h - q); th = np.arctan2(x, y)
    corner = (x > xc) & (th < e) & (a > 0); return q - np.where(corner, np.hypot(x - xc, a), np.maximum(a, b))


def halo(p, R):
    """Light ring in the lens shroud: (radius, half width) or None if it does not fit."""
    if p.get('halo', 'none') == 'none': return None
    w = min(float(p.get('halow', 1.3)), (R - float(p['r']) * 1.03 - 1.5) / 2)
    return (R - .95 - w, w) if w >= .45 else None


def ears(i, lenses, R, inside, keep):
    """Three mounting ears around the barrel: they turn to where there is room. inside(q) - distance to the edge of the opening, keep - other parts (points, radius)."""
    p = lenses[i]; best = (0, -9., []); k9 = sliced(p)
    for a0 in np.arange(0, 120, 6):
        ok = []
        for a1 in (a0, a0 + 120, a0 + 240):
            t = np.radians(a1); q = np.array([p['x'], p['y']]) + (R[i] + 2.6) * np.array([np.cos(t), np.sin(t)]); m = float(inside(q)) - 2.6
            if k9 is not None and abs((t - k9[0] + np.pi) % (2 * np.pi) - np.pi) < np.arccos(min(1., k9[1] / float(p['r']))) + 2.8 / R[i]: m = -9.
            for j, o in enumerate(lenses):
                if j != i: m = min(m, -float(room(o, R[j], q[None])[0]) - 2.8)
            for V, w in keep: m = min(m, float(np.linalg.norm(V - q, axis=1).min()) - w - 2.4)
            if m > 0: ok.append((round(float(t), 3), m))
        c = (len(ok), min([m for _, m in ok], default=-9.), [t for t, _ in ok])
        if c[:2] > best[:2]: best = c
    return best[2]


def quad(p):
    """Four corners of the tray: counter-clockwise, the first side is the long lower one."""
    V = np.array(p['pts'], float)[:4]; x, y = V.T
    if (x * np.roll(y, -1) - np.roll(x, -1) * y).sum() < 0: V = V[::-1]
    l = [np.linalg.norm(V[(i + 1) % 4] - V[i]) for i in range(4)]; k = 0 if l[0] + l[2] >= l[1] + l[3] else 1
    if V[[k, (k + 1) % 4], 1].sum() > V[[(k + 2) % 4, (k + 3) % 4], 1].sum(): k += 2
    return np.roll(V, -k, axis=0)


LIFT9 = 2.5
def level_depth(p, o): return round(TUBE[min(3, max(1, int(p.get('level', 2))))] * scale(o) + 1.6 + float(p.get('dz', 0)), 2)


def is_quad(p): return len(p['pts']) == 4 and not p.get('curve') and p.get('soft') is None and p.get('grid', 'auto') == 'auto' and not any(v is not None for v in p.get('ps') or [])


def tray_outline(p):
    """"""
    if is_quad(p): return quad(p)
    V = np.array(lampa_region(p), float); V = V[np.linalg.norm(V - np.roll(V, 1, axis=0), axis=1) > .05]
    return V if (V[:, 0] * np.roll(V[:, 1], -1) - np.roll(V[:, 0], -1) * V[:, 1]).sum() > 0 else V[::-1]


def around(V, k=12): return np.concatenate([s + (t - s) * np.linspace(0, 1, k)[:, None] for s, t in zip(V, np.roll(V, -1, axis=0))])


def strip(p, V):
    """"""
    K = np.array(p['pts'], float); K = K[:: 1 if (K[:, 0] * np.roll(K[:, 1], -1) - np.roll(K[:, 0], -1) * K[:, 1]).sum() > 0 else -1]; n = len(K); at = [int(np.argmin(np.linalg.norm(V - k, axis=1))) for k in K]; N = len(V); area = lambda q: (q[:, 0] * np.roll(q[:, 1], -1) - np.roll(q[:, 0], -1) * q[:, 1]).sum() / 2; full = area(V); best = None
    chain = lambda i, j: V[[(at[i] + k) % N for k in range((at[j] - at[i]) % N + 1)]]
    for i in range(n):
        for j in range(i + 2, n):
            if (j + 1) % n == i: continue
            A, B = chain((i + 1) % n, j), chain((j + 1) % n, i)[::-1]
            if len(A) < 2 or len(B) < 2: continue
            la, lb = (np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))] for q in (A, B)); T = (la[-1] + lb[-1]) / 2; ma, mb = (j - i - 1) % n, (i - j - 1) % n
            if ma == mb and ma > 1:
                ka = np.array([la[(at[(i + 1 + k) % n] - at[(i + 1) % n]) % N] for k in range(ma + 1)]); kb = np.array([lb[-1 - (at[(j + 1 + k) % n] - at[(j + 1) % n]) % N] for k in range(mb + 1)])[::-1]
            else: ka, kb = np.array([0, la[-1]]), np.array([0, lb[-1]])
            kn = (ka / la[-1] + kb / lb[-1]) / 2
            f = lambda u, v, A=A, B=B, la=la, lb=lb, ka=ka, kb=kb, kn=kn: (lambda sa, sb: np.c_[np.interp(sa, la, A[:, 0]), np.interp(sa, la, A[:, 1])] * (1 - v) + np.c_[np.interp(sb, lb, B[:, 0]), np.interp(sb, lb, B[:, 1])] * v)(np.interp(u, kn, ka), np.interp(u, kn, kb))
            u = np.linspace(0, 1, 25); P0, P1 = f(u, 0.), f(u, 1.); w = np.linalg.norm(P1 - P0, axis=1); q = [area(np.array([P0[k], P0[k + 1], P1[k + 1], P1[k]])) for k in range(24)]
            if min(q) < full * .004 or abs(sum(q) - full) > .05 * full: continue
            g = float(w.mean() / T + .5 * w.std() / w.mean())
            if best is None or g < best[0]: best = (g, f, kn)
    return None if best is None or best[0] > 1.1 else best[1:]


def tray_cells(p, V, turn):
    """"""
    n, m = int(np.clip(int(p.get('cols', 5)), 1, 24)), int(np.clip(int(p.get('rows', 2)), 1, 6)); S = strip(p, V) if p.get('grid', 'auto') != 'even' else None; C = []; area = lambda q: abs((q[:, 0] * np.roll(q[:, 1], -1) - np.roll(q[:, 0], -1) * q[:, 1]).sum()) / 2
    if S:
        f, kn = S; e0, e1 = f(np.array([0., 1.]), .5); back = e1[0] < e0[0]; ln = float(np.linalg.norm(np.diff(f(np.linspace(0, 1, 40), .5), axis=0), axis=1).sum()); wd = float(np.linalg.norm(f(np.linspace(0, 1, 9), 0.) - f(np.linspace(0, 1, 9), 1.), axis=1).mean()); gs, gt = min(.12 / n, .28 / ln), min(.12 / m, .34 / wd)
        for i in range(n):
            a0, a1 = i / n + gs, (i + 1) / n - gs; u = np.unique(np.r_[a0, [k for k in kn if a0 + .01 < k < a1 - .01], np.linspace(a0, a1, 4 if p.get('curve') else 2)])
            for j in range(m): q = np.r_[f(u, j / m + gt), f(u[::-1], (j + 1) / m - gt)]; d = f(np.array([a1]), .5)[0] - f(np.array([a0]), .5)[0]; C.append((q, 1 - (i + .5) / n if back else (i + .5) / n, float(np.arctan2(d[1], d[0]))))
        s = f(np.array([.5 / n, 1 - .5 / n]), .5); seg = [*(s[1] if back else s[0]), *(s[0] if back else s[1]), wd / 2 * .8]
    else:
        E = np.roll(V, -1, axis=0) - V; e = E[np.argmax(np.linalg.norm(E, axis=1))]; t = np.arctan2(e[1], e[0]); t = (t + np.pi / 2) % np.pi - np.pi / 2; X, Y = np.array([np.cos(t), np.sin(t)]), np.array([-np.sin(t), np.cos(t)]); q = V @ np.c_[X, Y]; lo, hi = q.min(0), q.max(0); W, H = (hi - lo) / [n, m]; g = min(.28, .12 * W, .12 * H); st = max(.12, min(W, H) / 24)
        for i in range(n):
            for j in range(m):
                x, y = np.arange(-st, W + 2 * st, st), np.arange(-st, H + 2 * st, st); XX, YY = np.meshgrid(x, y); P = lo + [i * W, j * H] + np.c_[XX.ravel(), YY.ravel()]; d = np.minimum.reduce([XX.ravel(), W - XX.ravel(), YY.ravel(), H - YY.ravel(), a.sd(q, P)]).reshape(XX.shape) - g
                for r in a.contourpy.contour_generator(x, y, d).lines(0):
                    r = a.simp(r[:-1], .03) if len(r) > 6 else r[:0]
                    if len(r) > 2 and area(r) > .14 * (W - 2 * g) * (H - 2 * g): C.append(((lo + [i * W, j * H] + r) @ np.c_[X, Y].T, (i + .5) / n, float(t)))
        c = (lo + hi) / 2; seg = [*(np.array([lo[0] + W / 2, c[1]]) @ np.c_[X, Y].T), *(np.array([hi[0] - W / 2, c[1]]) @ np.c_[X, Y].T), float(hi[1] - lo[1]) / 2 * .8]
    if not C: return [], seg
    s = np.array([c[1] for c in C]); s = (s - s.min()) / max(1e-6, np.ptp(s)); s = {'back': 1 - s, 'out': np.abs(2 * s - 1), 'in': 1 - np.abs(2 * s - 1), 'all': s * 0}.get(turn, s); ccw = lambda q: q if (q[:, 0] * np.roll(q[:, 1], -1) - np.roll(q[:, 0], -1) * q[:, 1]).sum() > 0 else q[::-1]
    return [[ccw(q).round(2).ravel().tolist(), int(round(float(k) * 31)), round(t, 2)] for (q, _, t), k in zip(C, s)], [round(float(v), 2) for v in seg]


def cells(V, p, turn):
    """Order of the tray columns, 0..1: from the grille to the fender or as chosen for the whole lamp."""
    n = int(np.clip(int(p.get('cols', 5)), 1, 24)); s = (np.arange(n) + .5) / n; s = (s - s[0]) / max(1e-6, s[-1] - s[0]) if n > 1 else s * 0
    if V[1, 0] < V[0, 0]: s = 1 - s
    s = {'back': 1 - s, 'out': np.abs(2 * s - 1), 'in': 1 - np.abs(2 * s - 1), 'all': s * 0}.get(turn, s)
    return [int(round(float(x) * 31)) for x in s]


def inside_lens(V, lenses):  # the whole tube is in front of a lens: "X", needle
    for i, p in enumerate(lenses):
        if np.linalg.norm(V - [p['x'], p['y']], axis=1).max() < float(p['r']) * 1.12: return i
    return -1


def depth(p, V, lenses, o):
    lv = int(p.get('level', 1)); dz = float(p.get('dz', 0)); i = inside_lens(V, lenses)
    if i >= 0 and lv: q = lenses[i]; return max(.2, LENS - float(q.get('dz', 0)) * -1 - .19 * float(q['r']) - 2.6 + min(0., dz))
    return max(-1.5 + dz, -7.5) if lv == 0 else min(66., max(.2 if dz >= -.01 else FRONT, TUBE[lv] * scale(o) + dz))



def away(G, V):
    """Distance from each grid point to a polyline."""
    o = np.full(len(G), 1e9)
    for s, t in zip(V, V[1:]):
        e = t - s; q = np.clip((G - s) @ e / max(1e-9, float(e @ e)), 0, 1); o = np.minimum(o, np.linalg.norm(G - s - q[:, None] * e, axis=1))
    return o


def resting(f, plates):
    """Number of the plate an inlay lies on (for the most part), or -1."""
    best = (.5, -1); n = max(1, int((f > 0).sum()))
    for i, h in enumerate(plates):
        k = float(((f > 0) & (h > 0)).sum()) / n
        if k > best[0]: best = (k, i)
    return best[1]


def ccw(h):
    V = np.array(h, float); return V if (V[:, 0] * np.roll(V[:, 1], -1) - np.roll(V[:, 0], -1) * V[:, 1]).sum() > 0 else V[::-1]


def skirt(p): return SKIRT.index(p['skirt']) if p.get('skirt') in SKIRT else None


def plane(p, d):
    """Plate depth: one for all of it or a rigid tilt by the depths of its corners."""
    z = (list(p.get('pz') or []) + [0.] * len(p['pts']))[:len(p['pts'])]
    if not any(z): return d, None
    V = np.array(p['pts'], float); k = np.linalg.lstsq(np.c_[np.ones(len(V)), V], np.array(z, float), rcond=None)[0]; return d + float(k[0]), [round(float(k[1]), 4), round(float(k[2]), 4)]


def body(L, lenses, rings, tubes, parts, o, field, regions, points, warn):
    """-> (p, re, warn) or None if the mask cannot be built in this opening."""
    z = float(np.clip(L.T / 45, .55, 1.15)); k = float(o.get('steps', 1)); R = barrels(lenses, L); I = []; t = np.arange(48) * np.pi / 24
    for p, r in zip(lenses, R): I.append((rim(p, r + 1.6, t), np.zeros(48)))
    for p in rings: I.append((rim(p, float(p['r']) * 1.04 + 2., t), np.zeros(48)))
    for p in tubes:  # deep light guides live inside the opening; the upper ones lie above the mask and do not touch it
        V = points(p)
        if len(V) < 2 or int(p.get('level', 1)) < 1 or depth(p, V, lenses, o) + max([0, *(p.get('pz') or [])]) < 13 or inside_lens(V, lenses) >= 0: continue
        l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(V, axis=0), axis=1))]; s = np.linspace(0, l[-1], max(8, int(l[-1]))); w0, w1 = float(p.get('w0', 2.4)), float(p.get('w1', p.get('w0', 2.4)))
        I.append((np.c_[np.interp(s, l, V[:, 0]), np.interp(s, l, V[:, 1])], w0 + (w1 - w0) * s / l[-1] + .9))
    for p in parts:  # a badge on the middle and deep level also stands inside the opening, on the top one it lies above the mask
        if p['type'] != 'badge' or int(p.get('level', 1)) < 2: continue
        w = float(p['w']); h = w * .255; b = np.radians(float(p.get('rot', 0) or 0)); ax, ay = np.array([np.cos(b), np.sin(b)]), np.array([-np.sin(b), np.cos(b)])
        I.append((np.array([np.array([p['x'], p['y']]) + i * w * ax + j * h * ay for i in np.linspace(-1, 1, 9) for j in (-1, 0, 1)]), np.full(27, 1.8)))
    trays = [(p, tray_outline(p)) for p in parts if p['type'] == 'tray' and len(p['pts']) >= 3]
    for p, V in trays:  # the turn signal tray also stands inside the opening
        W = around(V); I.append((W, np.full(len(W), 1.9)))
    for p in parts:
        if p['type'] == 'glow' and len(p['pts']) > 2 and level_depth(p, o) >= 13: W = around(tray_outline({**p, 'grid': 'even'})); I.append((W, np.full(len(W), 1.6)))
    plain = False; S, O = frames.layout(np.array(L.P, float), I, z, max(.2, k), most=11.5)
    if len(S) < 2:
        plain = True; m = max(1.2, min([2.1 + 6.6 * z * max(.2, k)] + [float((L.at(L.D, q) - w).min()) for q, w in I])); f = L.D - m
    else:
        C = frames.contour(S, O[2])
        if C is None: return None
        f = np.minimum(a.sd(a.simp(C, .02), L.G), L.D - 2.6)
        if L.D.max() < 14 and (f > 0).sum() < .5 * (L.D > 2).sum(): f = L.D - max(1.2, .16 * float(L.D.max()))
    if (f > 0).sum() < .35 * (L.D > 6).sum(): return None
    small = float(L.D.max()) < 14; turn = lambda f, r: field(L, field(L, f) - r) + r; op = f
    for r in (9. * z, 5. * z, 1.8):
        op = turn(f, r)
        if small and (op > 0).sum() < .8 * (f > 0).sum(): continue
        if all((L.at(op, q) - w).min() > min(-.25, (L.at(f, q) - w).min() - .4) for q, w in I): break
    rg = regions(L, op)
    if not rg: return None
    size = lambda r: abs(sum(r[i] * r[(i + 3) % len(r)] - r[(i + 2) % len(r)] * r[i + 1] for i in range(0, len(r), 2))); rg.sort(key=lambda x: -size(x[0])); O1 = rg[0][0]; op = a.sd(np.array(O1, float).reshape(-1, 2) / 10, L.G)
    hole = np.full(len(L.G), -99.)
    for p, r in zip(lenses, R): hole = np.maximum(hole, room(p, r + .9, L.G))
    for p in rings: hole = np.maximum(hole, room(p, float(p['r']) * 1.04 + 1., L.G))
    ring0 = hole.copy(); cut = np.full(len(L.G), -99.); pl, fields, P = [], [], []; EM9 = {}; OV9 = []
    for p in parts:
        if p['type'] != 'plate' or len(p['pts']) < 3: continue
        s = np.minimum.reduce([a.sd(lampa_region(p), L.G), L.D - 1., *(-a.sd(ccw(h), L.G) for h in p.get('holes') or [])]); lv = int(p.get('level', 2))
        if s.max() < .6: warn.append((p, 'The plate is outside the lamp: drag it inside')); continue
        if lv == 4: cut = np.maximum(cut, s)
        else: P.append((p, s, *plane(p, min(70., max(FRONT, (4.6, 11., 19.)[lv - 1] * scale(o) + float(p.get('dz', 0))))), lv))
    way = [(V, max(float(p.get('w0', 2.4)), float(p.get('w1', p.get('w0', 2.4)))), depth(p, V, lenses, o) + 1.6 + max([0, *(p.get('pz') or [])])) for p in tubes for V in [points(p)] if len(V) > 1 and int(p.get('level', 1)) and inside_lens(V, lenses) < 0]
    for i, (p, s, d, tilt, lv) in enumerate(P):
        deep = d + (L.G @ np.array(tilt) if tilt else 0.); f = np.minimum(s, 99. if p.get('over') else -ring0)
        for q, s2, d2, t2, _ in P[i + 1:]:  # two plates at one height: the upper one in the list gives way to the lower one
            if abs(d2 - d) < .8 and not (tilt or t2): f = np.minimum(f, -s2 - .1)
        for V, w, dt in way:  # a tube that falls inside a plate gets a channel in it
            thick = min(4.4, max(1.6, w * 1.7))
            f = np.where(deep < dt + thick + 2., np.minimum(f, away(L.G, V) - w - 1.1), f)
        f = np.minimum(f, -cut); R9 = regions(L, f, small=2)
        if len(R9) > 1:
            sz = [abs(sum(r[i] * r[(i + 3) % len(r)] - r[(i + 2) % len(r)] * r[i + 1] for i in range(0, len(r), 2))) for r in (x[0] for x in R9)]
            for x, q in zip(R9, sz):
                if q < .06 * max(sz): C9 = np.array(x[0], float).reshape(-1, 2) / 10; f = np.where(a.sd(C9 if (C9[:, 0] * np.roll(C9[:, 1], -1) - np.roll(C9[:, 0], -1) * C9[:, 1]).sum() > 0 else C9[::-1], L.G) > -.6, np.minimum(f, -.5), f)
            R9 = [x for x, q in zip(R9, sz) if q >= .06 * max(sz)]
        if not R9: warn.append((p, 'No room is left for the plate: it is fully taken by a lens, a cut or other parts')); continue
        if p.get('em'): EM9.update({len(pl) + k: finishes.CODE[p['em']] for k in range(len(R9))})
        for x in R9: pl.append([x, round(d, 2), lv - 1, MATS.index(p['mat']) if p.get('mat') in MATS else -1, skirt(p), *([tilt] if tilt else [])]); fields.append(f); OV9.append(bool(p.get('over')))
    GP = []; X9 = [np.array(p['pts'], float)[:, 0] if p.get('pts') else points(p)[:, 0] for p in parts if p['type'] in ('glow', 'tube') and p.get('role') in ('turn', 'amber') and (p.get('look') not in GEM or p.get('look') == 'blink') and (p['type'] == 'glow' or len(points(p)) > 1)]
    lo9, hi9 = (min(x.min() for x in X9), max(x.max() for x in X9)) if X9 else (0., 1.)
    for p in parts:
        if p['type'] != 'glow' or len(p['pts']) < 3: continue
        f = np.minimum.reduce([a.sd(tray_outline({**p, 'grid': 'even'}), L.G), L.D - 1.9, *([] if p.get('ring') else [-ring0 - .5]), *(-a.sd(ccw(h), L.G) for h in p.get('holes') or [])]); R9 = regions(L, f, small=3)
        if not R9: warn.append((p, 'No room left for the light panel: a lens or the lamp edge covers it')); continue
        t = np.radians(float(p.get('ga', 270))); g9 = np.array([np.cos(t), np.sin(t)]); role = p.get('role', 'drl')
        for x in R9:
            q = np.array(x[0], float).reshape(-1, 2) / 10 @ g9; m9 = np.ptp(q); k9 = float(np.clip(float(p.get('gk', 1)), 0, 1)); GP.append([x, round(level_depth(p, o) - LIFT9 * (float(np.max(L.D)) < 14), 2), blades.CODE[p['look'], role if role in ROLES else 'drl'] if p.get('look') in blades.LOOKS else GEM[p['look']] if p.get('look') in GEM else 70 + GLOW.get(p.get('look', 'body'), 0) * 4 + (ROLES.index(role) if role in ROLES else 0), round(float(lo9), 1), round(float(hi9), 1), WAYS.get(o.get('turn'), 0), [round(float(g9[0]), 3), round(float(g9[1]), 3), round(float(q.min() - (1 - k9) * 3 * m9), 1), round(float(q.max()), 1)], round(float(np.clip(float(p.get('thick', 3)), 1, 8)), 1)])
    # the housing is cut out under a plate: above the housing it stands on its skirt, below it lies in a well with walls
    under = np.max([f - .35 for f, ov in zip(fields, OV9) if not ov], axis=0) if not all(OV9) else np.full(len(L.G), -99.)
    frame = regions(L, np.minimum(L.D + 1.6, -np.maximum(op, np.minimum(np.maximum.reduce([ring0, cut, under]), L.D - 1.8))), small=6)
    mask = regions(L, np.minimum(op + 2.8, -np.maximum.reduce([ring0, cut, under])), small=4)
    re = dict(z=scale(o), o=O1, h=[round(r, 2) for r in R], fields=fields, sk=-1 if o.get('skirt') == 'none' else SKIRT.index(o['skirt']) if o.get('skirt') in SKIRT else 1); re.update({k: v for k, v in (('pl', pl),) if v})
    if any(p.get('glass') == 'rect' for p in lenses): import rectlens; re['rl'] = [rectlens.record(p) for p in lenses]
    if any(sliced(p) for p in lenses): re['lc'] = [[round(float(np.cos(k[0])), 4), round(float(np.sin(k[0])), 4), round(k[1], 2)] if k else 0 for k in map(sliced, lenses)]
    cl = [collar_entry(p, r) for p, r in zip(lenses, R)]
    if any(cl): re['cl'] = cl
    if GP: re['gp'] = GP
    if plain: re['rd'] = 1
    # lens module: clamp ring and three mounting ears
    re['lk'] = [LOCK.get(p.get('hold', 'lugs'), 2) for p in lenses]
    for p, r in zip(lenses, R):
        if p.get('halo', 'none') != 'none' and halo(p, r) is None: warn.append((p, 'Not enough room for the light ring: make the lens smaller or move the neighbours apart'))
    busy = [(around(V), 1.) for _, V in trays] + [(np.concatenate([s + (t - s) * np.linspace(0, 1, 12)[:, None] for s, t in zip(V, V[1:])]), float(p.get('w', 1.2)) + .4) for p in parts if p['type'] == 'wall' and len(p['pts']) > 1 for V in [np.array(p['pts'], float)]] + [(V, w + .6) for V, w, d in way]
    re['ea'] = [ears(i, lenses, R, lambda q: L.at(op, q[None])[0], busy) if p.get('ears', True) else [] for i, p in enumerate(lenses)]
    if trays: re['tr'] = [[V.round(2).ravel().tolist(), int(np.clip(int(p.get('rows', 2)), 1, 6)), cells(V, p, o.get('turn', 'auto')), {'amber': 0, 'turn': 1, 'drl': 2}.get(p.get('role', 'amber'), 0) + (3 if p.get('look') == 'even' else 0), round(TUBE[min(3, max(1, int(p.get('level', 2))))] * scale(o) + 1.6 + float(p.get('dz', 0)), 2)] for p, V in trays if is_quad(p)]
    if trays and not re['tr']: del re['tr']
    tc = []
    for p, V in trays:
        if is_quad(p): continue
        C, seg = tray_cells(p, V, o.get('turn', 'auto'))
        if not C: warn.append((p, 'The tray is too narrow for that many cells: use fewer rows')); continue
        tc.append([V.round(2).ravel().tolist(), C, {'amber': 0, 'turn': 1, 'drl': 2}.get(p.get('role', 'amber'), 0) + (3 if p.get('look') == 'even' else 0), level_depth(p, o), seg])
    if tc: re['tc'] = tc
    for p, V in trays:
        if not p.get('trim') and L.at(L.D, V).min() < 3: warn.append((p, 'The tray goes over the edge of the lamp'))
        C4 = around(V)
        if any(room(q, r + .8, C4).max() > 0 for q, r in zip(lenses, R)): warn.append((p, 'The tray touches a lens'))
    W = [p for p in parts if p['type'] == 'wall' and len(p['pts']) > 1]
    for p in W:
        if not p.get('trim') and L.at(L.D, soften(p, 2.4)[0] if p.get('curve') else np.array(p['pts'], float)).min() < 2: warn.append((p, 'The wall goes over the edge of the lamp'))
    re_w = [[q.round(2).ravel().tolist(), round(float(p.get('w', .8)), 2), level_depth(p, o), int(p.get('edge', 'chrome') == 'chrome'), 0, None, MATS.index(p['mat']) if p.get('mat') in MATS else MATS.index('silver') if p.get('edge', 'chrome') == 'chrome' else -1] for p in parts if p['type'] == 'slats' and len(p['pts']) > 2 for q in lamels(p, L)]
    if W: re['w'] = [[Vw.round(2).ravel().tolist(), round(float(p.get('w', 1.2)), 2), round(min(66., max(FRONT, TUBE[min(3, max(1, int(p.get('level', 2))))] * scale(o) + 1.6 + float(p.get('dz', 0)))), 2), int(p.get('edge') == 'chrome'), -1 if skirt(p) is None else skirt(p), Zw.round(2).tolist() if np.any(Zw) else None, MATS.index(p['mat']) if p.get('mat') in MATS else -1] for p in W for Vw, Zw in [soften(p, float(p.get('w', 1.2)) + 1.2)]]
    if W:  # segments that block the light: the longest ones
        G2 = sorted(([*map(float, s), *map(float, t)] for p in W for q in [p['pts'] if not p.get('curve') else [C[int(i)] for C in [soften(p, 2.4)[0]] for i in np.linspace(0, len(C) - 1, min(len(C), 1 + max(3, 8 // len(W))))]] for s, t in zip(q, q[1:])), key=lambda e: -np.hypot(e[2] - e[0], e[3] - e[1]))[:8]; re['wl'] = [[round(v, 1) for v in e] for e in G2]
    if re_w: re['w'] = re.get('w', []) + re_w
    if o.get('ed'): re['ed'] = 1; re['pe'] = [EM9.get(i, -1) for i in range(len(pl))]
    LF = [p for p in parts if p['type'] == 'loft']
    if LF:
        ix = {p.get('id'): i for i, p in enumerate(lenses)}; cu = [ix[p['cup']] for p in LF if p.get('cup') in ix]
        if cs := [ix[p['cup']] for p in LF if p.get('slim') and p.get('cup') in ix]: re['cs'] = cs
        if cu: re['cu'] = cu
        re['lf'] = [[[[np.round(np.array(r['pts'], float), 2).ravel().tolist(), np.round(np.array(r['z'], float), 2).tolist(), ix.get(r.get('ref'), -1)] for r in p['rings']], [finishes.CODE.get(m, -1) for m in p['mats']], finishes.CODE.get(p.get('cap'), -1), p.get('ao') or [.9] * len(p['rings'])] for p in LF]
    if o.get('tex') in ('rib', 'rings'): re['tx'] = 1 if o['tex'] == 'rib' else 2
    re['rb'] = [round(float(np.cos(np.radians(float(o.get('texa', 60))))), 3), round(float(np.sin(np.radians(float(o.get('texa', 60))))), 3), round(float(np.clip(float(o.get('texs', 2.2)), 1., 6.)), 2)]
    for p in parts:
        if p['type'] == 'badge': re['b'] = round(TUBE[min(3, max(1, int(p.get('level', 1))))] * scale(o) + 1.6 + float(p.get('dz', 0)), 2)
        if p['type'] == 'rev' and p.get('level'): re['rv'] = round(TUBE[min(3, max(1, int(p['level'])))] * scale(o) + 1.6 + float(p.get('dz', 0)), 2)
    return [frame, [], mask], re
