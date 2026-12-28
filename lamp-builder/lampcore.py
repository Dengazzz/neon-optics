""""""
import os, sys, json
os.environ.setdefault('OPENBLAS_NUM_THREADS', '2')
DEV = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data')
import numpy as np
import aero as a
import frames, assembly, blades, housings

DEPTH = (0, 4.6, 9.6)
KIND = {'drl': 'D', 'turn': 'T', 'accent': 'A', 'amber': 'M'}
ROLE = {v: k for k, v in KIND.items()}
LOOK = {'neon': 0, 'glass': 1, 'crystal': 2}
MATS = assembly.MATS
DEFAULT_MATS = ['piano', 'satin', 'black', 'comb']
_base = {}; _chan = {}


def fil(V, w):
    """Corner rounding as in aero.fil, but only a closed outline counts as a circle: long joined tubes do not turn into one."""
    n = len(V)
    if n < 3 or (n > 20 and np.linalg.norm(V[0] - V[-1]) < .35): return V
    o = [V[0]]
    for i in range(1, n - 1):
        p, b, c = V[i - 1], V[i], V[i + 1]; l1, l2 = max(1e-6, np.linalg.norm(b - p)), max(1e-6, np.linalg.norm(c - b)); d1, d2 = (b - p) / l1, (c - b) / l2; g = float(np.arccos(np.clip(d1 @ d2, -1, 1)))
        if g < .03: o.append(b); continue
        t = .47 * min(l1, l2) if g < .38 else min(.30 * min(l1, l2), w * .95 + .5); k = int(np.ceil(g / .07)) + 1; q0, q1 = b - d1 * t, b + d2 * t; u = (np.arange(k + 1) / k)[:, None]; o += list(q0 * (1 - u) ** 2 + b * 2 * u * (1 - u) + q1 * u * u)
    o.append(V[-1]); return np.array(o)


a.fil = fil
slow_sd = a.sd


def sd(P, q):
    """"""
    L = next((b for b in _base.values() if b.G is q), None)
    if L is None or len(P) < 12: return slow_sd(P, q)
    A = np.asarray(P, float); B = np.roll(A, -1, 0); D = B - A; keep = (D * D).sum(1) > 1e-12; A, B, D = A[keep], B[keep], D[keep]; m = len(A)
    n = np.maximum(1, np.ceil(np.linalg.norm(D, axis=1) / .8)).astype(int); own = np.repeat(np.arange(m), n); t = (np.arange(len(own)) - np.repeat(np.r_[0, np.cumsum(n)[:-1]], n) + .5) / np.repeat(n, n); M = (A[own] + D[own] * t[:, None]).astype(np.float32); mm = (M * M).sum(1)
    j, i, G = L._c; near = np.empty(len(G), int)
    for k in range(0, len(G), 4096): near[k:k + 4096] = np.argmin(mm - 2 * G[k:k + 4096] @ M.T, axis=1)
    near = own[near].reshape(len(j), len(i)); ny, nx = L.sh; v = np.clip(np.searchsorted(j, np.arange(ny), 'right') - 1, 0, len(j) - 2); u = np.clip(np.searchsorted(i, np.arange(nx), 'right') - 1, 0, len(i) - 2); best = np.full(len(q), 1e18); dd = (D * D).sum(1)
    for a0, b0 in ((0, 0), (0, 1), (1, 0), (1, 1)):
        c = near[np.ix_(v + a0, u + b0)].ravel()
        for o in (-1, 0, 1):
            e = (c + o) % m; w = q - A[e]; f = np.clip((w * D[e]).sum(1) / dd[e], 0, 1); w = w - D[e] * f[:, None]; best = np.minimum(best, (w * w).sum(1))
    z = np.nonzero(best < 9.)[0]
    for k in range(0, len(z), 4096):
        w = q[z[k:k + 4096], None] - A; f = np.clip((w * D).sum(2) / dd, 0, 1); w -= D * f[..., None]; best[z[k:k + 4096]] = (w * w).sum(2).min(1)
    out = np.sqrt(best).reshape(L.sh); inside = np.zeros(L.sh, bool)
    for r, y in enumerate(L.y):
        k = (A[:, 1] > y) != (B[:, 1] > y)
        if k.any(): inside[r] = (k.sum() - np.searchsorted(np.sort(A[k, 0] + D[k, 0] * (y - A[k, 1]) / D[k, 1]), L.x, 'right')) % 2 == 1
    return np.where(inside, out, -out).ravel()


a.sd = sd


def special(p): return bool(p.get('curve')) or p.get('soft') is not None or any(v is not None for v in p.get('ps') or []) or any(p.get('pz') or [])


def curved(V, Z, hard, shut):
    """"""
    P = np.c_[V, Z]; n = len(P); H = [i for i in range(n) if hard[i]]
    if shut and H: P = np.r_[P[H[0]:], P[:H[0]], P[H[0]:H[0] + 1]]; H = [(i - H[0]) for i in H] + [n]
    elif shut: P = np.r_[P, P[:1]]
    m = len(P); cut = sorted({0, m - 1, *H}); out = []
    for a0, b0 in zip(cut, cut[1:]):
        A = P[a0:b0 + 1]; k = len(A) - 1; h = np.sqrt(np.maximum(np.linalg.norm(np.diff(A[:, :2], axis=0), axis=1), 1e-3)); d = np.diff(A, axis=0) / h[:, None]; T = np.zeros_like(A)
        for i in range(1, k): T[i] = (d[i - 1] * h[i] + d[i] * h[i - 1]) / (h[i - 1] + h[i])
        if shut and len(cut) == 2 and k > 1 and not H: T[0] = T[k] = (d[k - 1] * h[0] + d[0] * h[k - 1]) / (h[k - 1] + h[0])
        else: T[0] = 2 * d[0] - T[1] if k > 1 else d[0]; T[k] = 2 * d[k - 1] - T[k - 1] if k > 1 else d[0]
        for i in range(k):
            N = int(np.clip(np.ceil(np.linalg.norm(A[i + 1, :2] - A[i, :2]) / 1.6), 4, 16)); u = (np.arange(N) / N)[:, None]
            out.append(A[i] * (2 * u ** 3 - 3 * u ** 2 + 1) + T[i] * h[i] * (u ** 3 - 2 * u ** 2 + u) + A[i + 1] * (3 * u ** 2 - 2 * u ** 3) + T[i + 1] * h[i] * (u ** 3 - u ** 2))
    o = np.r_[np.concatenate(out), P[-1:]]; return o[:, :2], o[:, 2]


def soften(p, w, gap=.5):
    """A line with a given corner character: soft 0 - hard bend, 1 - one smooth curve, None - the usual small rounding.
    ps - the same for single points, pz - extra depth at each point. -> (points, depths)."""
    if p.get('circle') or p.get('arc'): V = points(p); return V, np.zeros(len(V))
    V = np.array(p['pts'], float); n = len(V); shut = bool(p.get('closed')) and n > 2; S = list(p.get('ps') or []) + [None] * n; Z = np.array((list(p.get('pz') or []) + [0.] * n)[:n], float); o, z = [], []
    if p.get('curve') and n > 2: o, z = curved(V, Z, [v is not None and v < .03 for v in S[:n]], shut); k = np.r_[True, np.linalg.norm(np.diff(o, axis=0), axis=1) > .02]; return o[k], z[k]
    if not shut: o.append(V[0]); z.append(Z[0])
    for i in range(0 if shut else 1, n if shut else n - 1):
        q, b, c = V[i - 1], V[i], V[(i + 1) % n]; l1, l2 = max(1e-6, np.linalg.norm(b - q)), max(1e-6, np.linalg.norm(c - b)); d1, d2 = (b - q) / l1, (c - b) / l2; g = float(np.arccos(np.clip(d1 @ d2, -1, 1))); s = S[i] if S[i] is not None else p.get('soft')
        t = float(np.clip(s, 0, 1)) * .5 * min(l1, l2) if s is not None else (.47 * min(l1, l2) if g < .38 else min(.30 * min(l1, l2), w * .95 + .5))
        if g < .01 or t < .05: o.append(b); z.append(Z[i]); continue
        k = max(2, int(np.ceil(g / .06))); u = np.arange(k + 1) / k; q0, q1 = b - d1 * t, b + d2 * t; za, zb = Z[i] + (Z[i - 1] - Z[i]) * t / l1, Z[i] + (Z[(i + 1) % n] - Z[i]) * t / l2
        o += list(q0 * ((1 - u) ** 2)[:, None] + b * (2 * u * (1 - u))[:, None] + q1 * (u * u)[:, None]); z += list(za * (1 - u) ** 2 + Z[i] * 2 * u * (1 - u) + zb * u * u)
    if shut: o.append(o[0]); z.append(z[0])
    else: o.append(V[-1]); z.append(Z[-1])
    o, z = np.array(o), np.array(z); k = np.r_[True, np.linalg.norm(np.diff(o, axis=0), axis=1) > .02]
    return o[k], z[k]


def region(p):
    """Outline of a plate or an inlay: corners are hard unless told otherwise."""
    if not p.get('curve') and p.get('soft') is None and not any(v is not None for v in p.get('ps') or []): return np.array(p['pts'], float)
    return soften({**p, 'closed': True, 'soft': p.get('soft') or 0, 'pz': None}, 1.)[0][:-1]


def square(L, h, V, w0, w1, cut):
    """The channel at the open ends of a tube is cut straight like the tube itself, not with a half circle."""
    if np.linalg.norm(V[0] - V[-1]) < .35: return h
    for e, b, w in ((V[0], V[1], w0), (V[-1], V[-2], w1)):
        t = (e - b) / max(1e-6, np.linalg.norm(e - b)); n = t
        if cut and abs(t[0] * cut[1] - t[1] * cut[0]) > .42: n = np.array([-cut[1], cut[0]], float); n = n / np.linalg.norm(n); n = n if n @ t > 0 else -n
        q = L.G - e; r = np.linalg.norm(q, axis=1); box = np.minimum(w + 1.1 - np.abs(q @ np.array([-t[1], t[0]])), 1.4 - q @ n)
        near = (q @ t > 0) & (r < 2.2 * w + 4) & (h < w + 1.15 - r + .02); h = np.where(near, box, h)
    return h


def slim(L, C, r=.9):
    """Removes strips thinner than 2r from a plate: no ragged webs are left between neighbouring channels."""
    return field(L, C + r) - r if C.max() > -r else C


def field(L, H):
    """The same as aero.field (exact distance to the H=0 line) but tens of times faster: nearest vertex through BLAS, then the two segments next to it."""
    if not hasattr(L, '_c'):
        ny, nx = L.sh; j, i = np.arange(0, ny, 2), np.arange(0, nx, 2); j, i = np.unique(np.r_[j, ny - 1]), np.unique(np.r_[i, nx - 1]); gx, gy = np.meshgrid(L.x[i], L.y[j]); L._c = (j, i, np.c_[gx.ravel(), gy.ravel()].astype(np.float32))
    j, i, G = L._c; a0, a1 = [], []
    for l in a.contourpy.contour_generator(L.x, L.y, H.reshape(L.sh)).lines(0.):
        l = np.array(l); d = np.linalg.norm(np.diff(l, axis=0), axis=1); keep = np.r_[True, d > 1e-6]; l = l[keep]
        if len(l) < 2: continue
        a0.append(l[:-1]); a1.append(l[1:])
    sg = np.where(H > 0, 1, -1)
    if not a0: return np.full(len(L.G), -99.)
    A, B = np.concatenate(a0).astype(np.float32), np.concatenate(a1).astype(np.float32); M = (A + B) / 2; best = np.empty(len(G), int); mm = (M * M).sum(1)
    for k in range(0, len(G), 4096): best[k:k + 4096] = np.argmin(mm - 2 * G[k:k + 4096] @ M.T, axis=1)
    out = np.full(len(G), 1e9)
    for o in (-1, 0, 1):
        q = np.clip(best + o, 0, len(A) - 1); d = B[q] - A[q]; t = np.clip(((G - A[q]) * d).sum(1) / np.maximum((d * d).sum(1), 1e-12), 0, 1); out = np.minimum(out, np.linalg.norm(G - A[q] - t[:, None] * d, axis=1))
    F = out.reshape(len(j), len(i)) * sg.reshape(L.sh)[np.ix_(j, i)]  # back to the fine grid
    X = np.arange(L.sh[1]); Y = np.arange(L.sh[0]); u = np.clip(np.searchsorted(i, X, 'right') - 1, 0, len(i) - 2); v = np.clip(np.searchsorted(j, Y, 'right') - 1, 0, len(j) - 2); fu = (X - i[u]) / (i[u + 1] - i[u]); fv = ((Y - j[v]) / (j[v + 1] - j[v]))[:, None]
    R = F[:, u] * (1 - fu) + F[:, u + 1] * fu; return (R[v] * (1 - fv) + R[v + 1] * fv).ravel()


closing = lambda L, A, o, r: field(L, A + o + r) - r if r > 0 else A + o


def smooth_regions(L, Z, tol=.04, small=40):
    """Plates with 0.01 unit precision: arcs stay arcs, straight lines stay straight."""
    pts, offs = a.contourpy.contour_generator(L.x, L.y, Z.reshape(L.sh), fill_type='OuterOffset').filled(0, 1e9); out = []; area = lambda r: abs((r[:, 0] * np.roll(r[:, 1], -1) - np.roll(r[:, 0], -1) * r[:, 1]).sum()) / 2
    for p, f in zip(pts, offs):
        for t in (tol, tol / 2, .01):
            rs = [q for q in (np.round(a.simp(p[i:j], t), 2) for i, j in zip(f, f[1:])) if len(q) > 2]
            if not rs or not a.crossing(rs): break
        if rs and area(rs[0]) > small: out.append([np.round(r * 10, 1).ravel().tolist() for k, r in enumerate(rs) if k == 0 or area(r) > 4])
    return out


try: ZONES = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'extras.json'), encoding='utf8'))
except OSError: ZONES = {}
for _k, _z in ZONES.items(): a.FL[_z['end']][_k] = _z['shell']


def cars():
    return {s: sorted(c for c in a.FL[s] if '.' not in c) for s in 'FR'}


assembly.soften, assembly.lampa_region = soften, region


def outline(side, car):
    P, W = a.frontpoly(a.FL[side][car])
    return P, W


def discs(side, car):  # round lamps set in the body (Skyline): only the rings change
    if side != 'R' or car not in a.OPEN: return None
    return [(c, R, o) for c, R, o in a.project(a.FL['R'][car], a.OPEN[car])]


def base(side, car):
    k = side, car
    if k not in _base: P, W = outline(side, car); _base[k] = a.Lamp(P); field(_base[k], _base[k].D)
    L = _base[k]; M = a.Lamp.__new__(a.Lamp); M.__dict__.update(L.__dict__)
    M._k = k; M.H = np.full(len(L.G), -99.); M.g = []; M.eye = []; M.inf = []; M.rec = {}; M.mk = []
    return M


def points(p):
    if p.get('circle'):
        x, y, r = p['circle']; t = np.linspace(0, 2 * np.pi, 41); return np.c_[x + r * np.cos(t), y + r * np.sin(t)]
    if p.get('arc'):  # arc: centre, radius, angles in degrees
        x, y, r, a0, a1 = p['arc']; t = np.radians(np.linspace(a0, a1, int(np.clip(abs(a1 - a0) / 17 + 3, 4, 20)))); return np.c_[x + r * np.cos(t), y + r * np.sin(t)]
    V = np.array(p['pts'], float)
    if p.get('type') == 'tube' and special(p) and len(V) > 1: return soften(p, max(float(p.get('w0', 2.4)), float(p.get('w1', 2.4))))[0]
    if p.get('closed') and len(V) > 2: V = np.r_[V, V[:1]]
    k = np.r_[True, np.linalg.norm(np.diff(V, axis=0), axis=1) > .3]
    return V[k]


def tube_depth(p):
    lv = int(p.get('level', 1)); dz = float(p.get('dz', 0))
    return (-1.5 if lv == 0 else DEPTH[lv - 1] + 1.5) + dz


def bowl(p):  # edge of the opening around a lens: 40 radii
    r = float(p['r']); th = np.arange(40) * np.pi / 20; k = float(p.get('open', 1.12)); R = np.full(40, max(r * k, r + 1.2)); m = p.get('bowl', 'round')
    if m == 'free' and p.get('rad'): return np.maximum(np.interp(th, np.arange(len(p['rad']) + 1) * 2 * np.pi / len(p['rad']), [*p['rad'], p['rad'][0]]) * r, r * .3)
    if m == 'lid':
        an = float(p.get('ang', 0)); c = np.sin(th - an); lim = float(p.get('lid', .5)) * r
        with np.errstate(divide='ignore', invalid='ignore'): R = np.where(c > 1e-3, np.minimum(R, lim / np.maximum(c, 1e-3)), R)
    return R


def clean_steps(L, tubes, parts, k):
    """Three step fields without a single wave. None if the opening does not allow an even frame."""
    I = []
    for p in tubes:
        V = points(p)
        if len(V) < 2 or not int(p.get('level', 1)) or p.get('channel') == 'none': continue
        w0, w1 = float(p.get('w0', 2.4)), float(p.get('w1', p.get('w0', 2.4))); V = fil(V, max(w0, w1)); l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(V, axis=0), axis=1))]; t = np.linspace(0, l[-1], max(8, int(l[-1]))); I.append((np.c_[np.interp(t, l, V[:, 0]), np.interp(t, l, V[:, 1])], w0 + (w1 - w0) * t / l[-1] + .9))
    for p in parts:
        if p['type'] in ('lens', 'ring'): t = np.arange(48) * np.pi / 24; r = float(p['r']) + .7; I.append((np.c_[p['x'] + r * np.cos(t), p['y'] + r * np.sin(t)], np.zeros(48)))
        if p['type'] in ('badge', 'rev'):
            w = float(p['w']); h = w * .255 if p['type'] == 'badge' else float(p['h']); t = np.radians(float(p.get('rot', 0) or 0)); c, s = np.cos(t), np.sin(t); I.append((np.array([[p['x'] + i * w * c - j * h * s, p['y'] + i * w * s + j * h * c] for i in (-1, -.5, 0, .5, 1) for j in (-1, 1)]), np.full(10, .8)))
    z = float(np.clip(L.T / 45, .55, 1.15)); S, O = frames.layout(np.array(L.P, float), I, z, max(.15, k))
    if len(S) < 2: return None
    R = [frames.contour(S, o) for o in O]
    if any(x is None for x in R): return None
    F = [None] + [np.minimum(a.sd(a.simp(x, .02), L.G), L.D - m) for x, m in zip(R[1:], (2.2, 2.6))]
    if (F[2] > 0).sum() < .45 * (L.D > 6).sum(): return None
    turn = lambda f, r: field(L, field(L, f) - r) + r
    for r in (8. * z, 4. * z, 1.6):  # corner radius: the larger the better, but it must not touch the tubes
        C2 = turn(F[2], r)
        if all((L.at(C2, q) - w).min() > min(-.25, (L.at(F[2], q) - w).min() - .3) for q, w in I): break
    C1 = turn(F[1], r + 2.5)
    # a thin upper edge, then a step and a flat plane
    return [C1, C2, np.full(len(L.G), -50.)], S


def fence(L, parts, say):
    """"""
    out = []
    for p in parts:
        t = p['type']
        if t in ('tube', 'wall') and (p.get('circle') or p.get('arc') or len(p.get('pts') or []) > 1):
            w = max(float(p.get('w0', 2.4)), float(p.get('w1', p.get('w0', 2.4)))) if t == 'tube' else float(p.get('w', 1.2)); S, Z = soften(p, w if t == 'tube' else w + 1.2) if special(p) else (points(p), None)
            if t == 'tube': S = S if special(p) else a.fil(S, w)
            Z = np.zeros(len(S)) if Z is None or len(Z) != len(S) else Z; l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(S, axis=0), axis=1))]; T = l[-1]
            if T < 1e-6 or L.at(L.D, S).min() > -1.2 and L.at(L.D, np.c_[np.interp(np.arange(0, T, 2.), l, S[:, 0]), np.interp(np.arange(0, T, 2.), l, S[:, 1])]).min() > -1.2: out.append(p); continue
            s = np.linspace(0, T, max(16, int(T * 4))); at = lambda q: np.c_[np.interp(q, l, S[:, 0]), np.interp(q, l, S[:, 1])]; ok = L.at(L.D, at(s)) >= w + .4; shut = float(np.linalg.norm(S[0] - S[-1])) < .35 and len(S) > 3; e = np.flatnonzero(np.diff(np.r_[0, ok.astype(int), 0])).reshape(-1, 2); E = [(s[i], s[j - 1]) for i, j in e]
            if shut and len(E) > 1 and ok[0] and ok[-1]: E = [(E[-1][0], T + E[0][1])] + E[1:-1]
            E = [x for x in E if x[1] - x[0] > max(3., 2 * w)]; say(p, 'Outside the lamp frame: trimmed at the edge' if E else 'Completely outside the lamp frame: not shown')
            for s0, s1 in E:
                k = np.r_[s0, [v for v in np.r_[l, l[1:] + T] if s0 + .05 < v < s1 - .05], s1]; q = {**p, 'pts': at(k % T if s1 > T else k).tolist(), 'closed': False, 'soft': 0, 'cut': None, 'trim': True}
                for x in ('circle', 'arc', 'curve', 'ps', 'pz'): q.pop(x, None)
                if np.any(Z): q['pz'] = np.interp(k % T if s1 > T else k, l, Z).tolist()
                if t == 'tube':
                    f0, f1 = s0 / T, min(1., s1 / T); w0, w1 = float(p.get('w0', 2.4)), float(p.get('w1', p.get('w0', 2.4))); a0, a1 = float(p.get('s0', 0)), float(p.get('s1', 1)); q.update(w0=round(w0 + (w1 - w0) * f0, 2), w1=round(w0 + (w1 - w0) * f1, 2), s0=round(a0 + (a1 - a0) * f0, 3), s1=round(a0 + (a1 - a0) * f1, 3))
                out.append(q)
            continue
        if t in ('badge', 'rev', 'lens', 'ring'):
            if p.get('r'): r = float(p['r']); u = np.arange(16) * np.pi / 8; C = r * np.c_[np.cos(u), np.sin(u)]; far = float(L.at(L.D, [float(p['x']), float(p['y'])])[0]) < r * .55
            else: w = float(p['w']); h = w * .255 if t == 'badge' else float(p['h']); b = np.radians(float(p.get('rot', 0) or 0)); X, Y = np.array([np.cos(b), np.sin(b)]), np.array([-np.sin(b), np.cos(b)]); C = np.array([i * w * X + j * h * Y for i in (-1, 0, 1) for j in (-1, 1)]); far = float(L.at(L.D, C + [p['x'], p['y']]).min()) < -.8
            if far:
                gx, gy = np.meshgrid(np.arange(2, L.n, 1.5), np.arange(2, L.h, 1.5)); Q = np.c_[gx.ravel(), gy.ravel()]
                for k in .95 ** np.arange(40):
                    z = np.min([L.at(L.D, Q + v * k) for v in C], axis=0) > 1.2
                    if z.any(): q = Q[z][np.argmin(np.linalg.norm(Q[z] - [float(p['x']), float(p['y'])], axis=1))]; p = {**p, 'x': float(q[0]), 'y': float(q[1]), **({'r': r * k} if p.get('r') else {'w': w * k, **({'h': h * k} if t == 'rev' else {})})}; say(p, 'Outside the lamp frame: moved inside'); break
        elif t == 'tray' and len(p['pts']) > 2:
            V = region(p) if len(p['pts']) > 4 or p.get('curve') else np.array(p['pts'], float)
            if L.at(L.D, V).min() < -1:
                V = V if (V[:, 0] * np.roll(V[:, 1], -1) - np.roll(V[:, 0], -1) * V[:, 1]).sum() > 0 else V[::-1]; R = smooth_regions(L, np.minimum(a.sd(V, L.G), L.D - 1.6)); say(p, 'The tray leaves the lamp frame: trimmed at the edge' if R else 'Completely outside the lamp frame: not shown')
                if not R: continue
                B = max((np.array(x[0], float).reshape(-1, 2) / 10 for x in R), key=lambda q: np.ptp(q[:, 0]) * np.ptp(q[:, 1])); B = a.simp(B, .25); p = {**p, 'pts': (B if len(B) != 4 else np.r_[B, [(B[0] + B[-1]) / 2]]).tolist(), 'trim': True}
                for x in ('curve', 'ps', 'pz', 'soft'): p.pop(x, None)
        out.append(p)
    return out


REAR_LIGHT = {'drl': (3, '#ff1a22'), 'turn': (4, '#ff7a10'), 'rev': (5, '#fff6e6')}


def build(side, car, parts, opts=None):
    """-> (entry, warnings). entry goes into the widget's AERO table as is."""
    o = opts or {}; L = base(side, car); warn = []; ds = discs(side, car); parts = [p for p in parts if not p.get('hidden')]; parts = [{**p, 'pts': p['pts']} if p.get('pts') else p for p in parts]
    say = lambda p, t: warn.append({'id': p.get('id'), 'text': t})
    parts = blades.turn_into(parts if ds else housings.expand(parts, side, car), points); order = {'low': 1, 'bi': 1, 'auto': 0, 'high': 0}
    if not ds: parts = fence(L, parts, say)
    if side == 'R': parts = [{**p, 'role': 'high', 'tint': p.get('tint') or REAR_LIGHT[p.get('job', 'drl')][1]} if p['type'] == 'lens' else p for p in parts]
    lenses = [p for p in parts if p['type'] == 'lens']; tubes = [p for p in parts if p['type'] == 'tube']
    if any(p.get('role', 'auto') != 'auto' for p in lenses): lenses.sort(key=lambda p: order[p.get('role', 'auto')])
    form0 = {'clean': 'real'}.get(o.get('form', 'real'), o.get('form', 'real')); rings0 = [p for p in parts if p['type'] == 'ring']
    extra = []; real = assembly.body(L, lenses, rings0, [p for p in tubes if len(points(p)) > 1], parts, o, field, smooth_regions, points, extra) if form0 == 'real' and not ds else None; bare = []
    for p, t in extra: say(p, t)
    if real is None:
        for p in parts:
            if p['type'] in ('tray', 'wall', 'slats', 'glow'): say(p, 'Trays, walls, ribs and light panels exist only in the "Separate parts" housing')
    halos = {}; cuts9 = []
    if not ds:  # light rings of the lenses: ordinary light guides, but they sit in the shroud of their lens
        for i, (p, r) in enumerate(zip(lenses, assembly.barrels(lenses, L))):
            z = assembly.halo(p, r)
            if not z: continue
            t = {'type': 'tube', 'id': p.get('id'), 'w0': round(z[1], 2), 'w1': round(z[1], 2), 'role': p.get('halor', 'drl'), 'look': p.get('halol', 'neon'), 'level': 2, 'dz': 0, 's0': 0, 's1': 1, 'channel': 'own'}; c = [float(p['x']), float(p['y']), z[0]]; g0 = float(p.get('haloa', 270))
            if assembly.sliced(p) is None: t.update({'circle': c} if p['halo'] == 'full' else {'arc': [*c, g0 + 38, g0 + 322]})
            else:
                full = p['halo'] == 'full'; k = assembly.sliced(p); a0, a1 = np.radians([g0 if full else g0 + 38, g0 + (360 if full else 322)]); e = assembly.corner(p)
                if not full and abs((np.radians(g0) - k[0] + np.pi) % (2 * np.pi) - np.pi) < e + .2: a0, a1 = k[0] + e, k[0] + 2 * np.pi - e; t['cut'] = [round(float(-np.sin(k[0])), 3), round(float(np.cos(k[0])), 3)]
                V = assembly.rim(p, z[0], np.linspace(a0, a1, 181)); V = V[np.r_[True, np.linalg.norm(np.diff(V, axis=0), axis=1) > .05]]; t.update(pts=(V[:-1] if full else V).tolist(), closed=full, soft=0)
            halos[id(t)] = i; tubes = tubes + [t]
    own = []; revs = []
    all3 = (0, 1, 2); deep_order = []
    for p in tubes:
        V = points(p)
        if len(V) < 2: continue
        w0, w1 = float(p.get('w0', 2.4)), float(p.get('w1', p.get('w0', 2.4))); d = tube_depth(p) if real is None else 10. if id(p) in halos else assembly.depth(p, V, lenses, o); H0 = L.H; L.H = np.full(len(L.G), -99.)
        ch = p.get('channel', 'through') if int(p.get('level', 1)) else 'none'
        key = V.tobytes(), w0, w1, str(p.get('cut')); hole = ch != 'none' and not ds and real is None; keep = _chan.setdefault((side, car), {}); known = keep.pop(key, None)
        L.guide(V, w0, w1, KIND[p.get('role', 'drl')], float(p.get('s0', 0)), float(p.get('s1', 1)), d=round(d, 2), cut=p.get('cut') or None, hole=hole and known is None)
        if hole:
            L.H = keep[key] = square(L, L.H, V, w0, w1, p.get('cut')) if known is None else known  # the channel of this tube has already been worked out
            while len(keep) > 80: keep.pop(next(iter(keep)))
        L.g[-1].append(LOOK.get(p.get('look', 'neon'), 0)); L.g[-1].append([1, soften(p, max(w0, w1))[1].round(2).tolist() if any(p.get('pz') or []) else None] if special(p) and p.get('pts') else None)
        if real is not None and (int(p.get('level', 1)) == 0 or id(p) in halos or assembly.inside_lens(V, lenses) >= 0): bare.append(len(L.g) - 1)
        if real is not None and id(p) in halos: real[1].setdefault('hl', []).append([len(L.g) - 1, halos[id(p)]])
        if ch != 'none' and not ds and real is None: deep_order.append(p); own.append((L.H, all3 if ch == 'through' else tuple(k for k in all3 if DEPTH[k] < d + 2.6), ch))
        L.H = H0
        if ds:
            if min(max(np.linalg.norm(V - c, axis=1)) - R for c, R, _ in ds) > .5: say(p, 'The tube goes outside the lamp circle')
        else:
            q = a.fil(V, max(w0, w1)); m = float(L.at(L.D, q).min())
            if m < 0: say(p, 'The tube goes over the edge of the lamp')
            elif m < max(w0, w1) + 1.4 and ch != 'none' and real is None: say(p, 'The tube is too close to the edge: its channel would cut the frame')
    early = clean_steps(L, tubes, parts, float(o.get('steps', 1))) if not ds and real is None and form0 in ('real', 'flat') else None; early, sd2 = early or (None, None)
    for p in lenses:
        x, y, r = float(p['x']), float(p['y']), float(p['r']); R = bowl(p if early is None else {**p, 'bowl': 'round' if p.get('bowl') == 'free' else p.get('bowl', 'round'), 'ang': frames.slope(sd2, x)}); c = np.array([x, y]); q = L.G - c; u = (np.arctan2(q[:, 1], q[:, 0]) / (2 * np.pi) * 40) % 40; i = u.astype(int) % 40; f = u - np.floor(u)
        # a straight line between neighbouring vertices, not an arc: the edge stays crisp
        t0, t1 = i * np.pi / 20, (i + 1) * np.pi / 20; ra, rb = R[i], R[(i + 1) % 40]; tt = u * np.pi / 20
        edge = ra * rb * np.sin(t1 - t0) / np.maximum(1e-6, ra * np.sin(tt - t0) + rb * np.sin(t1 - tt))
        h = edge - np.linalg.norm(q, axis=1)
        if early is not None:  # the opening cuts only the frame and an even web to the next lens
            h = np.minimum(h, early[1] - .9)
            for o2 in lenses:
                if o2 is p: continue
                e = np.array([o2['x'], o2['y']], float) - c; l = np.linalg.norm(e)
                if l > 1: e /= l; h = np.minimum(h, (l * l + r * r - float(o2['r']) ** 2) / (2 * l) - .9 - q @ e)
        own.append((h, all3, 'lens')); L.H = np.maximum(L.H, h)
        E = L.at(L.D, c + R[:, None] * np.c_[np.cos(np.arange(40) * np.pi / 20), np.sin(np.arange(40) * np.pi / 20)])
        if ds: say(p, 'On the rear of this car only the rings change: a lens cannot be placed'); continue
        if float(L.at(L.D, [x, y])[0]) < r * .55: say(p, 'The lens goes over the edge of the lamp')
        elif E.min() < 1.5: say(p, 'The lens opening is cut by the edge of the lamp')
        ang = np.arange(40) * np.pi / 20; lim = []
        for t, rr in zip(ang, R):  # the bowl does not go over the edge of the lamp
            z = np.arange(1, rr + .5, .5); k = np.nonzero(L.at(L.D if early is None else h, c + z[:, None] * [np.cos(t), np.sin(t)]) < (2.6 if early is None else 0.))[0]; lim.append(float(z[k[0]]) if len(k) else float(rr))
        L.eye.append([x, y, r, *lim])
    for p in parts:
        if p['type'] == 'ring':
            c = np.array([p['x'], p['y']], float); r = float(p['r']); L.inf.append([*c, r]); k9 = assembly.sliced(p); cuts9.append([round(float(np.cos(k9[0])), 4), round(float(np.sin(k9[0])), 4), round(k9[1], 2)] if k9 else [])
            if not ds:
                own.append((assembly.room(p, r + 1.2, L.G), all3, 'ring'))
                if float(L.at(L.D, c)[0]) < r + 2: say(p, 'The ring goes over the edge of the lamp')
            elif min(np.linalg.norm(c - q) + r - R for q, R, _ in ds) > .5: say(p, 'The ring is larger than the lamp circle')
        if p['type'] in ('badge', 'rev') and not ds:
            w = float(p['w']); h = w * .255 if p['type'] == 'badge' else float(p['h']); L.rec[p['type']] = [float(p['x']), float(p['y']), w, h]
            if p['type'] == 'rev': revs.append([round(float(p['x']), 1), round(float(p['y']), 1), round(w, 1), round(h, 1), round(float(np.radians(float(p.get('rot', 0) or 0))), 3), assembly.level_depth(p, o) if real is not None and p.get('level') else 7, int(np.clip(int(p.get('n') or 0), 0, 12)), round(float(p.get('slant', 1)), 2)])
            t = np.radians(float(p.get('rot', 0) or 0)); ax, ay = np.array([np.cos(t), np.sin(t)]), np.array([-np.sin(t), np.cos(t)]); c = np.array([p['x'], p['y']], float); q = L.G - c
            if abs(t) > 1e-4: L.rec[p['type']].append(float(t))
            f = np.minimum(w + .8 - np.abs(q @ ax), h + .8 - np.abs(q @ ay)); own.append((f, all3, 'rec'))
            if float(L.at(L.D, c + np.array([i * w * ax + j * h * ay for i in (-1, 1) for j in (-1, 1)])).min()) < 1.5: say(p, 'The part goes over the edge of the lamp')
    r1 = lambda v: [round(float(x), 1) for x in v]
    out = dict(n=round(float(L.n), 1), p=[[], [], []], v=[])
    if ds:
        out['open'] = [[round(float(v), 4) for v in q] for *_, q in ds]
        if not L.inf: out['dc'] = [r1([*c, R * .9]) for c, R, _ in ds]  # circles without rings: the widget places the light plane by them
    elif real is not None:
        out['p'], out['re'] = real; plates = out['re'].pop('fields'); vp = []
        out['h'] = round(max(max(r[0][1::2]) for r in out['p'][0]) / 10, 1)
        if bare: out['re']['n'] = bare
        vm = []
        for p in parts:
            if p['type'] != 'inlay' or len(p['pts']) < 3: continue
            f = np.minimum(a.sd(region(p), L.G), L.D - .6); on = assembly.resting(f, plates); rg = smooth_regions(L, f if on < 0 else np.minimum(f, plates[on] - .9), small=6); out['v'] += rg; vm += [MATS.index(p.get('mat', 'carbon'))] * len(rg); vp += [on] * len(rg)
        if vm: out['vm'] = vm
        if any(v >= 0 for v in vp): out['re']['vp'] = vp
    else:
        k = float(o.get('steps', 1)); form = 'clean' if form0 in ('real', 'flat') else form0; clean = [c.copy() for c in early] if early is not None else None; form = 'frame' if form == 'clean' and clean is None else form; auto = np.full(len(L.G), -99.)
        for h, lv, kind in own:
            if kind in ('through', 'lens', 'ring', 'rec'): auto = np.maximum(auto, h)
        C = [np.full(len(L.G), -50.) for _ in all3]
        if clean is not None: C = clean
        elif form != 'flow':  # the step edges do not depend on where each tube lies
            C = [np.full(len(L.G), -50.) for _ in all3]; z = float(np.clip(L.T / 45, .55, 1.15)) * k
            if form == 'facet' and own:
                Q = [a.fil(points(p), 1.) for p in tubes if len(points(p)) > 1 and int(p.get('level', 1))] + [np.array([[p['x'] + p['r'] * np.cos(t), p['y'] + p['r'] * np.sin(t)] for t in np.arange(8) * np.pi / 4 + np.pi / 8]) for p in parts if p['type'] in ('lens', 'ring')]
                if Q: h = a.sd(np.array(a.hull(np.concatenate(Q))), L.G); C[0] = np.minimum(h + 4.4 + 4.6 * z, L.D - 2.4); C[1] = np.minimum(h + 4.4 + 1.2 * z, L.D - 4.4)
            else: C[0], C[1] = L.D - 2.2 - 2.6 * z, L.D - 2.2 - 6.2 * z
        elif auto.max() > 0:
            A = field(L, np.minimum(auto, L.D - 2.0))
            C = [closing(L, A, 5.4 * k, 4.5 * min(1, k + .1)), closing(L, A, 2.7 * k, 2.6 * min(1, k + .1)), closing(L, A, 0., 2. if k > .3 else .3)]
        for p in parts:
            if p['type'] != 'plate' or len(p['pts']) < 3: continue
            s = a.sd(region(p), L.G); lv = int(p.get('level', 2)); st = float(p.get('step', 2.4))
            for i in all3: C[i] = np.maximum(C[i], s - st * i) if lv > i + 1 else np.minimum(C[i], -s)
        if clean is not None:  # the tubes stand on a flat plane; openings only for lenses, rings and whatever is sunk into the floor
            hole = np.full(len(L.G), -99.)
            for h, lv, kind in own:
                if kind in ('lens', 'ring'): hole = np.maximum(hole, h)
            for p, (h, lv, kind) in zip(deep_order, [x for x in own if x[2] in ('through', 'own')]):
                if tube_depth(p) > DEPTH[2] - .6: hole = np.maximum(hole, h)
            C[2] = np.maximum(C[2], np.minimum(hole, C[1] - .9)); pass
        else:
            for h, lv, kind in own:
                for i in lv: C[i] = np.maximum(C[i], h)
        if form not in ('flow', 'clean'): C = [slim(L, c) for c in C]
        C = [np.minimum(c, L.D - m) for c, m in zip(C, (2.0, 2.2, 2.4))]; C[1] = np.minimum(C[1], C[0] - .4); C[2] = np.minimum(C[2], C[1] - .4)
        lid = np.full(len(L.G), -9.); vm = []
        for p in parts:
            if p['type'] != 'inlay' or len(p['pts']) < 3: continue
            f = np.minimum(np.minimum(a.sd(region(p), L.G), L.D - 1.2), -C[1] - .8); rg = a.regions(L, f, small=6, tol=.35)
            if not rg: say(p, 'Not enough room for the inlay: there is a channel or a lens here')
            out['v'] += rg; vm += [MATS.index(p.get('mat', 'carbon'))] * len(rg); lid = np.maximum(lid, f)
        if vm: out['vm'] = vm
        tol = [t if k > .3 else .3 for t in (1.15, .75, .1)]
        if form != 'flow': tol = [.1, .1, .1]
        elif any(p['type'] == 'plate' for p in parts): tol = [.35, .3, .1]
        out['p'] = [smooth_regions(L, np.minimum(np.minimum(-C[i], L.D - 1.0), -lid) if i == 0 else np.minimum(-C[i], L.D - 1.0)) for i in all3] if clean is not None else [a.regions(L, np.minimum(np.minimum(-C[i], L.D - 1.0), -lid) if i == 0 else np.minimum(-C[i], L.D - 1.0), tol=tol[i], small=((14, 10, 8) if form == 'flow' else (40, 40, 40))[i]) for i in all3]
    way = {'out': 1, 'in': 2}.get(o.get('turn')); S = [points(p)[:, 0] for p in tubes if p.get('role') in ('turn', 'amber') and len(points(p)) > 1] if way else []; sweep = [round(float(min(x.min() for x in S)), 1), round(float(max(x.max() for x in S)), 1), way] if S else None
    out['g'] = [[np.round(V * 10, 1).ravel().tolist() if raw else np.round(V * 10).astype(int).ravel().tolist(), round(w0, 2), round(w1, 2), kd, round(u0, 2), round(u1, 2), d, [round(float(c), 2) for c in cut] if cut is not None else 0, *([lk, sweep if sweep and kd in 'TM' else None, *raw] if raw else [lk, sweep] if sweep and kd in 'TM' else [lk] if lk else [])] for V, w0, w1, kd, u0, u1, d, cut, lk, raw in L.g]
    out['eye'] = [r1(e) for e in L.eye]; out['inf'] = [r1(e) + k for e, k in zip(L.inf, cuts9)]; out.update({k: r1(v[:4]) + [round(x, 3) for x in v[4:]] for k, v in L.rec.items()})
    if len(revs) > 1 or any(q[6] or q[7] != 1 for q in revs): out['revs'] = revs; out.pop('rev', None)
    if any(p.get('lean') for p in parts if p['type'] == 'ring') and not ds: out['il'] = [round(float(np.clip(float(p.get('lean') or 0), 0, 1)), 2) for p in parts if p['type'] == 'ring']
    if lenses and out['eye']:
        out['er'] = [{'auto': 0, 'low': 1, 'high': 2, 'bi': 3}[p.get('role', 'auto')] for p in lenses]; out['ez'] = [round(float(p.get('dz', 0)), 1) for p in lenses]
        if not any(out['er']): del out['er']
        if not any(out['ez']): del out['ez']
    if lenses and out['eye'] and any(p.get('tint') for p in lenses):  # own light colour inside the lens: [r, g, b, when it shines]
        out['ec'] = [[*(int(p['tint'][i:i + 2], 16) for i in (1, 3, 5)), REAR_LIGHT[p.get('job', 'drl')][0] if side == 'R' else 2 if p.get('glow') == 'always' else 1] if p.get('tint') else 0 for p in lenses]
    if abs(float(o.get('shine', 1)) - 1) > 1e-3: out['gl'] = round(float(o['shine']), 2)  # reflection on the inner side of the glass
    m = o.get('mats') or DEFAULT_MATS
    if m != DEFAULT_MATS: out['m'] = [MATS.index(x) for x in m]
    return out, warn


def parts_of(entry):
    """A ready widget lamp -> parts that can be edited."""
    P = []; n = 0
    def add(**k):
        nonlocal n; n += 1; P.append({'id': 'd%d' % n, **k})
    for e in entry['eye']:
        r = e[2]; rad = [round(max(v, r * .3) / r, 3) for v in e[3:]]; add(type='lens', x=e[0], y=e[1], r=r, role='auto', bowl='free', rad=rad, open=1.12, lid=.5, ang=.3)
    for x, y, r, *k in entry['inf']: add(type='ring', x=x, y=y, r=r, **(dict(bowl='lid', lid=round(k[2] / r - assembly.GLASS, 2), ang=round(float(np.arctan2(k[1], k[0]) - np.pi / 2), 2)) if k else {}))
    for g in entry['g']:
        l, w0, w1, kd, s0, s1, d, cut = g[:8]; V = np.array(l, float).reshape(-1, 2) / 10; shut = bool(np.allclose(V[0], V[-1], atol=.35) and len(V) > 3); q = dict(w0=w0, w1=w1, role=ROLE[kd], look='neon', s0=s0, s1=s1, cut=cut or None)
        lv = 0 if d < 0 else 1 + int(np.argmin([abs(d - 1.5 - z) for z in DEPTH])); dz = round(d - (-1.5 if lv == 0 else DEPTH[lv - 1] + 1.5), 2); q.update(level=lv, dz=dz, channel='through' if lv else 'none')
        if shut and len(V) > 20: c = V[1:].mean(0); add(type='tube', circle=[round(float(c[0]), 1), round(float(c[1]), 1), round(float(np.linalg.norm(V - c, axis=1).mean()), 1)], **q)
        else: add(type='tube', pts=(V[:-1] if shut else V).round(1).tolist(), closed=shut, **q)
    if 'badge' in entry: x, y, w, h = entry['badge'][:4]; add(type='badge', x=x, y=y, w=w)
    if 'rev' in entry: x, y, w, h = entry['rev'][:4]; add(type='rev', x=x, y=y, w=w, h=h)
    for x, y, w, h, t, d, k, s in entry.get('revs', []): add(type='rev', x=x, y=y, w=w, h=h, rot=round(float(np.degrees(t)), 1), n=k, slant=s)
    return P


def edge_ring(side, car, m):  # lamp outline, inset m
    L = base(side, car); return L.inner(float(m), tol=.8).round(1).tolist()


def move(parts, src, dst):
    """A drawing from one car to another: the place follows the height of the opening, circles stay circles."""
    A, B = base(*src), base(*dst); da, db = discs(*src), discs(*dst); k = min(B.n / A.n, B.T / A.T) if not (da or db) else 1.
    def span(L, x):
        i = int(np.clip(round((x + 2) / a.ST), 0, L.sh[1] - 1)); c = np.nonzero(L.D.reshape(L.sh)[:, i] > 0)[0]
        return (L.y[c[0]], L.y[c[-1]]) if len(c) else (0, L.h)
    def pt(p, m=0.):
        x, y = p; u = x / A.n; X = float(np.clip(u, .02, .98)) * B.n; a0, a1 = span(A, float(np.clip(u, .02, .98)) * A.n); b0, b1 = span(B, X); v = float(np.clip((y - a0) / max(1, a1 - a0), .03, .97)); q = np.array([X, b0 + v * (b1 - b0)])
        for _ in range(50):  # inwards until there is enough room
            d = float(B.at(B.D, q)[0]); 
            if d >= m: break
            g = np.array([float(B.at(B.D, q + e)[0] - B.at(B.D, q - e)[0]) for e in ([.6, 0], [0, .6])]); l = np.linalg.norm(g)
            if l < 1e-6: break
            q = q + g / l * min(1.5, m - d + .1)
        return q
    out = []
    for p in json.loads(json.dumps(parts)):
        if p['type'] in ('lens', 'ring'):
            r = p['r'] * k; q = pt((p['x'], p['y']), r * (.9 if p['type'] == 'lens' else 1) + 2); r = min(r, float(B.at(B.D, q)[0]) - 1.6); p.update(x=round(float(q[0]), 1), y=round(float(q[1]), 1), r=round(max(4., r), 1))
        elif p['type'] in ('badge', 'rev'):
            w = max(6., p['w'] * min(1, k)); q = pt((p['x'], p['y']), 4.5); hh = lambda w: w * .255 if p['type'] == 'badge' else p['h'] * min(1, k)
            for _ in range(8):  # the nearest place where the whole part fits
                gx, gy = np.meshgrid(np.arange(2, B.n, 1.5), np.arange(2, B.h, 1.5)); Q = np.c_[gx.ravel(), gy.ravel()]; z = np.min([B.at(B.D, Q + [i * w, j * hh(w)]) for i in (-1, 0, 1) for j in (-1, 1)], axis=0) > 1.9
                if z.any(): q = Q[z][np.argmin(np.linalg.norm(Q[z] - q, axis=1))]; break
                w *= .88
            p.update(x=round(float(q[0]), 1), y=round(float(q[1]), 1), w=round(w, 1))
            if 'h' in p: p['h'] = round(p['h'] * min(1, k), 1)
        elif p['type'] in ('tray', 'wall'):  # rigid part: the nearest place where all of it fits
            V = np.array(p['pts'], float); c = (V.min(0) + V.max(0)) / 2; q0 = pt(c); s = min(1., k); gx, gy = np.meshgrid(np.arange(2, B.n, 1.5), np.arange(2, B.h, 1.5)); Q = np.c_[gx.ravel(), gy.ravel()]; m = 4. if p['type'] == 'tray' else 1.; V2 = q0 + (V - c) * s
            for _ in range(10):
                z = np.min([B.at(B.D, Q + v) for v in (V - c) * s], axis=0) > m
                if z.any(): V2 = Q[z][np.argmin(np.linalg.norm(Q[z] - q0, axis=1))] + (V - c) * s; break
                s *= .9
            p['pts'] = np.round(V2, 1).tolist()
        elif p.get('arc'): r = p['arc'][2] * k; q = pt(p['arc'][:2], min(r, float(B.D.max()) - 4)); p['arc'] = [round(float(q[0]), 1), round(float(q[1]), 1), round(r, 1), *p['arc'][3:]]
        elif p.get('circle'): r = p['circle'][2] * k; q = pt(p['circle'][:2], r + 3.5); p['circle'] = [round(float(q[0]), 1), round(float(q[1]), 1), round(r, 1)]
        else:
            V = np.array(p['pts'], float); w = max(p.get('w0', 0), p.get('w1', 0)); m = w * min(1, k) + 3 if p['type'] == 'tube' and p.get('level', 1) else 0
            if p['type'] == 'tube' and np.ptp(V, axis=0).max() < .45 * A.n: c = (V.min(0) + V.max(0)) / 2; q = pt(c, min(float(B.D.max()) * .8, np.ptp(V, axis=0).min() * k / 2 + m)); V2 = q + (V - c) * k; V2 = B.tuck(V2, m) if m else V2
            else: V2 = np.array([pt(v, m) for v in V])
            p['pts'] = np.round(V2, 1).tolist()
            if 'w0' in p: p['w0'], p['w1'] = round(p['w0'] * min(1.15, max(.6, k)), 2), round(p['w1'] * min(1.15, max(.6, k)), 2)
        out.append(p)
    return out


if __name__ == '__main__':  # check: every ready lamp must survive being turned into parts and back
    import time
    A = json.load(open(os.path.join(DEV, 'aero.json'))); bad = 0; part, of = (int(x) for x in (sys.argv[1:3] or (0, 1)))
    for s in 'FR':
        for c in [c for c in a.FL[s] if '.' not in c][part::of]:
            t = time.time(); E, w = build(s, c, parts_of(A['sign'][s][c])); t = time.time() - t; Z = A['sign'][s][c]
            same = [len(E[k]) == len(Z[k]) for k in ('g', 'eye', 'inf')]; ok = all(same) and (all(E['p']) or 'open' in E or 're' in E and E['p'][0] and E['p'][2]); bad += not ok
            print(s, c, '%.2fs' % t, 'ok' if ok else 'BAD', 're' if 're' in E else '--', [len(x) for x in E['p']], [len(x) for x in Z['p']], [x['text'] for x in w])
    print('bad', bad)
