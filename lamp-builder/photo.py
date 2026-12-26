"""Photo -> draft: alignment by 4 points, glowing lines -> tubes, circles -> lenses."""
import io, base64
import numpy as np
from PIL import Image, ImageFilter
import lampcore
a = lampcore.a


def homography(src, dst):  # 4 points src -> dst
    A = []; b = []
    for (x, y), (u, v) in zip(src, dst): A += [[x, y, 1, 0, 0, 0, -u * x, -u * y], [0, 0, 0, x, y, 1, -v * x, -v * y]]; b += [u, v]
    h = np.linalg.solve(np.array(A, float), np.array(b, float)); return np.append(h, 1).reshape(3, 3)


def flat(im, corners, n, h, S):  # corners: where the corners of the opening are in the photo (top left, top right, bottom right, bottom left), in pixels
    W, Hh = int(round(n * S)), int(round(h * S)); M = homography([(0, 0), (W, 0), (W, Hh), (0, Hh)], corners); return im.transform((W, Hh), Image.PERSPECTIVE, tuple(M.ravel()[:8]), Image.BICUBIC)


def _gauss(x, r):
    k = max(1, int(3 * r)); w = np.exp(-np.arange(-k, k + 1) ** 2 / (2 * r * r)); w /= w.sum()
    p = np.pad(x, ((k, k), (0, 0)), 'edge'); y = sum(w[i] * p[i:i + x.shape[0]] for i in range(2 * k + 1)); p = np.pad(y, ((0, 0), (k, k)), 'edge'); return sum(w[i] * p[:, i:i + x.shape[1]] for i in range(2 * k + 1))


def thin(B):  # Zhang-Suen skeleton
    B = np.pad(B.astype(np.uint8), 1)
    while True:
        gone = 0
        for s in (0, 1):
            P = [np.roll(B, d, (0, 1)) for d in ((1, 0), (1, -1), (0, -1), (-1, -1), (-1, 0), (-1, 1), (0, 1), (1, 1))]; n = sum(P); t = sum((P[i] == 0) & (P[(i + 1) % 8] == 1) for i in range(8)); c = (P[0] * P[2] * P[4] == 0) & (P[2] * P[4] * P[6] == 0) if s == 0 else (P[0] * P[2] * P[6] == 0) & (P[0] * P[4] * P[6] == 0)
            k = (B == 1) & (n >= 2) & (n <= 6) & (t == 1) & c; gone += k.sum(); B[k] = 0
        if not gone: return B[1:-1, 1:-1].astype(bool)


def depth(B):  # distance to the edge of the spot (in pixels)
    d = np.zeros(B.shape); c = np.pad(B, 1); k = 0
    while c.any() and k < 60: d += c[1:-1, 1:-1]; e = c & np.roll(c, 1, 0) & np.roll(c, -1, 0) & np.roll(c, 1, 1) & np.roll(c, -1, 1); c = e; k += 1
    return d


def trace(K):  # skeleton -> lines between ends and forks
    px = {tuple(p) for p in np.argwhere(K)}; nb = lambda p: [q for q in ((p[0] + i, p[1] + j) for i, j in ((0, 1), (1, 0), (0, -1), (-1, 0), (1, 1), (1, -1), (-1, 1), (-1, -1))) if q in px]
    deg = {p: len(nb(p)) for p in px}; ends = [p for p in px if deg[p] == 1] + [p for p in px if deg[p] > 2]; used = set(); L = []
    def walk(p, q):
        l = [p, q]; used.add((p, q)); used.add((q, p))
        while deg[l[-1]] == 2:
            n = [r for r in nb(l[-1]) if r != l[-2] and (l[-1], r) not in used]
            if not n: break
            used.add((l[-1], n[0])); used.add((n[0], l[-1])); l.append(n[0])
            if l[-1] == l[0]: break
        return l
    for p in ends:
        for q in nb(p):
            if (p, q) not in used: L.append(walk(p, q))
    for p in px:
        if deg[p] == 2 and not any((p, q) in used for q in nb(p)): L.append(walk(p, nb(p)[0]))
    return L


def corners_in(L, gap):  # two ends close together and nothing else around: a corner of one tube
    L = [np.array(l, float) for l in L]
    while True:
        E = [(i, e, l[-e]) for i, l in enumerate(L) for e in (0, 1)]; hit = None
        for a0 in range(len(E)):
            near = [b for b in range(len(E)) if b != a0 and E[b][0] != E[a0][0] and np.linalg.norm(E[b][2] - E[a0][2]) < gap]
            if len(near) == 1 and sum(np.linalg.norm(E[c][2] - E[near[0]][2]) < gap for c in range(len(E)) if E[c][0] != E[near[0]][0]) == 1: hit = E[a0], E[near[0]]; break
        if not hit: return L
        (i, e, _), (j, f, _) = hit; A = L[i] if e else L[i][::-1]; B = L[j][::-1] if f else L[j]; L = [l for k, l in enumerate(L) if k not in (i, j)] + [np.r_[A, B]]


def bridge(L, lum, gap):  # a gap that is as bright inside as at its ends: one tube
    L = [np.array(l, float) for l in L]; g = _gauss(lum, 1.5); val = lambda p: g[np.clip(np.rint(p[..., 0]).astype(int), 0, g.shape[0] - 1), np.clip(np.rint(p[..., 1]).astype(int), 0, g.shape[1] - 1)]
    while True:
        best = None
        for i in range(len(L)):
            for j in range(i + 1, len(L)):
                for e in (0, 1):
                    for f in (0, 1):
                        p, q = L[i][-e], L[j][-f]; d = np.linalg.norm(p - q)
                        if d > gap or best and d >= best[0]: continue
                        w = val(p + (q - p) * np.linspace(0, 1, 24)[:, None])
                        if w.min() > .82 * min(np.median(val(L[i])), np.median(val(L[j]))): best = d, i, j, e, f
        if not best: return L
        _, i, j, e, f = best; A = L[i] if e else L[i][::-1]; B = L[j][::-1] if f else L[j]; L = [l for k, l in enumerate(L) if k not in (i, j)] + [np.r_[A, B]]


def longer(V, wa, wb):  # the skeleton is half a thickness shorter than the tube at each end
    a0, b0 = a.un(V[0] - V[1] + 1e-9), a.un(V[-1] - V[-2] + 1e-9); V = V.copy(); V[0] += a0 * wa * .8; V[-1] += b0 * wb * .8; return V


def join(L, gap):  # pieces of one line that continue each other are joined again
    L = [np.array(l, float) for l in L]
    dirn = lambda l, e: a.un((l[0] - l[min(len(l) - 1, 8)]) if e == 0 else (l[-1] - l[max(0, len(l) - 9)]) + 1e-9)
    while True:
        best = None
        for i in range(len(L)):
            for j in range(i + 1, len(L)):
                for e in (0, 1):
                    for f in (0, 1):
                        p, q = L[i][-e], L[j][-f]; d = np.linalg.norm(p - q)
                        if d > gap: continue
                        c = -float(dirn(L[i], e) @ dirn(L[j], f))
                        if c > .72 and (best is None or c - d / gap > best[0]): best = (c - d / gap, i, j, e, f)
        if not best: return L
        _, i, j, e, f = best; A = L[i] if e else L[i][::-1]; B = L[j][::-1] if f else L[j]; L = [l for k, l in enumerate(L) if k not in (i, j)] + [np.r_[A, B]]


def circles(gray, mask, S, rmin, rmax, top=4, least=.30):  # edge voting: where the directions meet there is the centre of a lens
    g = _gauss(gray, 1.3); gy, gx = np.gradient(g); m = np.hypot(gx, gy); th = np.quantile(m[mask], .82) if mask.any() else 1; ys, xs = np.nonzero((m > max(th, 2.)) & mask); H, W = gray.shape; R = np.arange(rmin, rmax + 1, 1.)
    if not len(ys): return []
    ux, uy = gx[ys, xs] / m[ys, xs], gy[ys, xs] / m[ys, xs]; out = []
    for r in R:
        A = np.zeros((H, W))
        for s in (1, -1): cx = np.rint(xs + s * ux * r).astype(int); cy = np.rint(ys + s * uy * r).astype(int); k = (cx >= 0) & (cx < W) & (cy >= 0) & (cy < H); np.add.at(A, (cy[k], cx[k]), 1.)
        A = _gauss(A, 1.6) / (2 * np.pi * r) * 11
        for _ in range(3):
            i = int(A.argmax()); y, x = divmod(i, W); v = A.flat[i]
            if v <= 0: break
            if mask[y, x]: out.append((v * (r / rmax) ** .22, x, y, r))
            A[max(0, y - 9):y + 10, max(0, x - 9):x + 10] = 0
    out.sort(reverse=True); keep = []
    for v, x, y, r in out:
        if v < least or v < .42 * out[0][0]: break
        if all(np.hypot(x - q[1], y - q[2]) > .82 * (r + q[3]) for q in keep): keep.append((v, x, y, r))
        if len(keep) == top: break
    return keep


def arcfit(V):  # a closed round line? -> (x, y, r)
    c = V.mean(0); r = np.linalg.norm(V - c, axis=1); return (c, r.mean()) if r.std() < .07 * r.mean() else None


def load(url): return Image.open(io.BytesIO(base64.b64decode(url.split(',', 1)[1]))).convert('RGB')


DBG = False

def blobs(B, least=1):
    B = B.copy(); H, W = B.shape; F = B.ravel().tolist(); out = []
    for s in np.flatnonzero(B).tolist():
        if not F[s]: continue
        F[s] = False; q = [s]
        for p in q:
            x = p % W
            for r in (p - W, p + W, p - 1 if x else -1, p + 1 if x < W - 1 else -1):
                if 0 <= r < H * W and F[r]: F[r] = False; q.append(r)
        if len(q) >= least: out.append(np.divmod(np.array(q), W))
    return sorted(out, key=lambda b: -len(b[0]))


def grown(B, r):
    if r < 0: return ~grown(~B, -r)
    yy, xx = np.mgrid[-r:r + 1, -r:r + 1]; k = yy * yy + xx * xx <= r * r + .5; o = np.zeros_like(B); P = np.pad(B, r)
    for y, x in zip(yy[k], xx[k]): o |= P[r + y:r + y + B.shape[0], r + x:r + x + B.shape[1]]
    return o


def closed(B, r): return grown(grown(B, r), -r)
def opened(B, r): return grown(grown(B, -r), r)


def filled(B):
    o = np.zeros(np.array(B.shape) + 2, bool); o[1:-1, 1:-1] = B; h = ~o
    for b in blobs(h):
        if b[0].min() > 0: o[b] = True
    return o[1:-1, 1:-1]


def spine(M):
    K = {tuple(p) for p in np.argwhere(thin(M))}
    if len(K) < 2: return None
    N = lambda p: [(p[0] + i, p[1] + j) for i in (-1, 0, 1) for j in (-1, 0, 1) if (i or j) and (p[0] + i, p[1] + j) in K]
    def far(s):
        import heapq
        D = {s: 0.}; U = {s: None}; Q = [(0., s)]
        while Q:
            d, p = heapq.heappop(Q)
            if d > D[p]: continue
            for r in N(p):
                e = d + (1.414 if r[0] != p[0] and r[1] != p[1] else 1.)
                if e < D.get(r, 1e9): D[r] = e; U[r] = p; heapq.heappush(Q, (e, r))
        t = max(D, key=D.get); l = []; p = t
        while p is not None: l.append(p); p = U[p]
        return t, l
    s = max(blobs_of(K), key=len)[0]; t, _ = far(s); return np.array(far(t)[1], float)


def convex(P):
    P = sorted(map(tuple, np.round(P, 2))); o = []
    for L in (P, P[::-1]):
        s = []
        for p in L:
            while len(s) > 1 and (s[-1][0] - s[-2][0]) * (p[1] - s[-2][1]) - (s[-1][1] - s[-2][1]) * (p[0] - s[-2][0]) <= 0: s.pop()
            s.append(p)
        o += s[:-1]
    o = np.array(o); return abs((o[:, 0] * np.roll(o[:, 1], -1) - np.roll(o[:, 0], -1) * o[:, 1]).sum()) / 2


def blobs_of(K):
    K = set(K); out = []
    while K:
        q = [K.pop()]
        for p in q:
            for i in (-1, 0, 1):
                for j in (-1, 0, 1):
                    r = (p[0] + i, p[1] + j)
                    if r in K: K.remove(r); q.append(r)
        out.append(q)
    return out


def shape_of(b, S, h):
    P = np.c_[(b[1] + .5) / S, h - (b[0] + .5) / S]; c = P.mean(0); w, V = np.linalg.eigh(np.cov((P - c).T) + np.eye(2) * 1e-6); X = V[:, 1]; X = X if X[0] >= 0 else -X; Y = np.array([-X[1], X[0]]); q = (P - c) @ np.c_[X, Y]; lo, hi = np.quantile(q, .02, axis=0), np.quantile(q, .98, axis=0)
    return dict(P=P, c=c + (lo + hi) / 2 @ np.c_[X, Y].T, X=X, Y=Y, a=max(.3, (hi[0] - lo[0]) / 2), b=max(.3, (hi[1] - lo[1]) / 2), area=len(P) / S / S)


def rows_of(Z):
    L = [z for z in Z]; out = []
    while len(L) > 2:
        m = [(sum(1 for q in L if .4 < q['area'] / z['area'] < 2.5), -i) for i, z in enumerate(L)]; z0 = L[-max(m)[1]]; G = [q for q in L if .35 < q['area'] / z0['area'] < 2.8]
        near = lambda p, q: np.linalg.norm(p['c'] - q['c']) < 1.8 * np.sqrt(4 * max(p['a'] * p['b'], q['a'] * q['b'])) + 1.5
        C = []; R = list(G)
        while R:
            q = [R.pop()]
            for p in q:
                for r in [r for r in R if near(p, r)]: R = [x for x in R if x is not r]; q.append(r)
            C.append(q)
        q = max(C, key=len)
        if len(q) < 3: break
        out.append(q); L = [x for x in L if not any(x is y for y in q)]
    return out


def chain(q):
    c = np.array([z['c'] for z in q]); i = int(np.argmax(np.linalg.norm(c - c.mean(0), axis=1))); o = [i]
    while len(o) < len(q): d = np.linalg.norm(c - c[o[-1]], axis=1); d[o] = 1e9; o.append(int(np.argmin(d)))
    return [q[i] for i in o]


def tray_of(q, role, peak):
    m = 1; c = np.array([z['c'] for z in q]); w, V = np.linalg.eigh(np.cov((c - c.mean(0)).T)); s = (c - c.mean(0)) @ V; size = np.median([np.sqrt(4 * z['a'] * z['b']) for z in q])
    if len(q) >= 6 and s[:, 0].std() > .33 * size:
        t = np.sort(s[:, 0]); g = np.flatnonzero(np.diff(t) > .45 * size); m2 = len(g) + 1
        if 1 < m2 <= 6 and all(len(x) >= 2 for x in np.split(t, g + 1)) and max(np.ptp(x) for x in np.split(t, g + 1)) < .45 * size:
            ex = np.median([z['a'] for z in q]) * 1.1; lo, hi = s.min(0) - ex, s.max(0) + ex; Q = np.array([[lo[0], lo[1]], [hi[0], lo[1]], [hi[0], hi[1]], [lo[0], hi[1]]]) @ V.T + c.mean(0)
            return dict(type='tray', pts=Q.round(1).tolist(), rows=m2, cols=max(1, round(len(q) / m2)), role=role, look='led' if peak else 'even', level=2, dz=0, score=len(q))
    q = chain(q); md = np.median([z['area'] for z in q])
    while len(q) > 4:
        c = np.array([z['c'] for z in q]); g = np.linalg.norm(np.diff(c, axis=0), axis=1); bad = [i for i in range(1, len(q) - 1) if q[i]['area'] < .5 * md and min(g[i - 1], g[i]) < .75 * np.median(g)]
        if not bad: break
        q.pop(bad[0])
    c = np.array([z['c'] for z in q]); n = len(q); DBG and print('row', [(c0.round().tolist(), round(z['area'], 1)) for c0, z in zip(c, q)])
    for _ in range(2 if n > 4 else 0): c = np.r_[c[:1], (c[:-2] + 2 * c[1:-1] + c[2:]) / 4, c[-1:]]
    T = np.gradient(c, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; off = []
    for z, t in zip(q, T):
        N = np.array([-t[1], t[0]]); X = z['X'] if z['a'] > 1.3 * z['b'] and abs(z['X'] @ N) > .55 else N; X = X if X @ N > 0 else -X; k = np.quantile(np.abs((z['P'] - z['c']) @ N), .95) / abs(X @ N); off.append(X * k)
    off = np.array(off); sm = np.array([off[max(0, i - 1):i + 2].mean(0) for i in range(n)]); g = np.linalg.norm(np.diff(c, axis=0), axis=1).mean() / 2; C = np.r_[[c[0] - T[0] * g], c, [c[-1] + T[-1] * g]]; O = np.r_[[sm[0]], sm, [sm[-1]]] * (1.42 if peak else 1.06)
    Q = a.dp(C, .8 if len(C) < 5 else .55); k = sorted({int(np.argmin(np.linalg.norm(C - v, axis=1))) for v in Q}); k = k if len(k) < 3 else sorted({*k, *[(i + j) // 2 for i, j in zip(k, k[1:]) if j - i > 3]})
    p = dict(type='tray', pts=np.r_[(C - O)[k], (C + O)[k][::-1]].round(1).tolist(), rows=1, cols=n, role=role, look='led' if peak else 'even', level=2, dz=0, score=n)
    if len(k) > 2: e = [0] + [None] * (len(k) - 2) + [0]; p.update(curve=True, ps=e + e)
    return p


def pieces(side, car, im, corners, sens, want):
    """"""
    L = lampcore.base(side, car); S = 4.; n, h = L.n, L.h; A = np.asarray(flat(im, corners, n, h, S), float); A = np.stack([_gauss(A[..., i], .8) for i in range(3)], 2); H, W = A.shape[:2]; yy, xx = np.mgrid[0:H, 0:W]; D = L.at(L.D, np.c_[(xx.ravel() + .5) / S, h - (yy.ravel() + .5) / S]).reshape(H, W); ins = D > .8
    V = A.max(2); C = V - A.min(2); sat = C / np.maximum(V, 1); hue = np.where(A[..., 0] >= V - .01, (A[..., 1] - A[..., 2]) / np.maximum(C, 1) * 60, 180.); red = (hue < 21) & (hue > -22) & (sat > .5) & ins; amb = (hue >= 21) & (hue < 58) & (sat > .45) & ins; out = []; busy = np.zeros((H, W), bool); u2 = lambda v: v * S * S
    def lit(M, name):
        if (M & (V > 150)).sum() < u2(12): return []
        best = None; top = np.quantile(V[M & (V > 110)], .97)
        for k in (.80, .74, .68, .62, .56, .50, .44) if name == 'amb' else (.86 - .30 * sens, .92 - .30 * sens):
            B = opened(filled(closed(M & (V > top * k), 1)), 1); z = [b for b in blobs(B, u2(3.5))]; r = sum(len(q) for q in rows_of([shape_of(b, S, h) for b in z])) + .002 * sum(len(b[0]) for b in z) / u2(1)
            if best is None or r > best[0] + .4: best = (r, z)
        return best[1]
    def outline_of(b, tol):
        m = np.zeros((H + 2, W + 2)); m[b[0] + 1, b[1] + 1] = 1; l = max(a.contourpy.contour_generator(z=_gauss(m, 1.6)).lines(.5), key=len); P = np.c_[(l[:, 0] - .5) / S, h - (l[:, 1] - .5) / S]; Q = a.dp(P, tol)[:-1]; return Q if len(Q) <= 12 else a.dp(P, tol * 1.9)[:-1]
    def tube(b, role):
        m = np.zeros((H, W), bool); m[b] = True; l = spine(m)
        if l is None or len(l) < 4: return None
        P = np.c_[(l[:, 1] + .5) / S, h - (l[:, 0] + .5) / S]; P = np.array([P[max(0, i - 3):i + 4].mean(0) for i in range(len(P))]); ar = len(b[0]) / S / S; ln = np.linalg.norm(np.diff(P, axis=0), axis=1).sum(); w = ar / 2 / max(ln, 1.)
        for _ in range(3): w = ar / 2 / (ln + 1.4 * w)
        if ln < 2.6 * w: return None
        w = float(np.clip(w * .92, .6, 7)); Q = a.dp(P, .9); Q = a.dp(P, 1.6) if len(Q) > 9 else Q; Q = longer(Q, w * 1.0, w * 1.0); Q = Q if Q[0][0] < Q[-1][0] else Q[::-1]
        p = dict(type='tube', pts=Q.round(1).tolist(), w0=round(w, 1), w1=round(w, 1), role=role, look='neon', level=1, dz=0, s0=0, s1=1, channel='through', closed=False, score=float(ln)); g = np.abs(np.diff(np.unwrap(np.arctan2(*np.diff(Q, axis=0).T[::-1]))))
        if len(Q) > 3 and (len(g) and g.max() < 1.1): p['curve'] = True
        return p
    def take(z, role):
        Q = [shape_of(b, S, h) for b in z]; done = set()
        if 'tray' in want:
            T = [i for i, q in enumerate(Q) if q['a'] < 4.2 * q['b']]
            for q in rows_of([Q[i] for i in T]):
                J = [i for i in T if any(Q[i] is y for y in q)]; pk = np.median([np.quantile(V[z[i]], .95) / max(1, np.quantile(V[z[i]], .2)) for i in J]) > (1.1 if role == 'amber' else 1.3); out.append(tray_of(q, role, pk)); done |= set(J)
                for i in J: busy[z[i]] = True
        for i, b in enumerate(z):
            if i in done or Q[i]['area'] < (7 if role == 'drl' or not ra else 14): continue
            busy[b] = True; q = Q[i]
            if role != 'drl' and 'tray' in want and q['a'] < 2.7 * q['b'] and q['area'] > 30:
                P = outline_of(b, 1.2); out.append(dict(type='tray', pts=P.round(1).tolist(), rows=int(np.clip(round(q['b'] / 4), 1, 4)), cols=int(np.clip(round(q['a'] / 4), 1, 8)), role=role, look='even', level=2, dz=0, score=q['area'])); continue
            p = tube(b, role) if 'tube' in want else None
            if p: out.append(p)
    DBG and print('amb', [(shape_of(b, S, h)['c'].round().tolist(), len(b[0]) // 16) for b in lit(amb, 'amb')])
    ra, rr = lit(amb, 'amb'), lit(red, 'red') if side == 'R' else []; take(ra, 'amber'); take(rr, 'drl' if side == 'F' else 'turn' if not ra else 'drl')
    if side == 'F' and 'tube' in want:
        w = (sat < .2) & (V > 226 - 60 * sens) & (D > 1.5) & ~busy; B = opened(closed(w, 1), 2)
        for b in blobs(B, u2(9))[:14]:
            q = shape_of(b, S, h); m = np.zeros((H, W), bool); m[b] = True; rim = grown(m, 6) & ~grown(m, 2)
            if np.median(V[rim]) > .62 * np.median(V[b]) or (D[b] < 2.2).mean() > .12: continue
            p = tube(b, 'drl')
            if p: out.append(p); busy[b] = True
    for p in out:
        if p['type'] == 'tray': P = lampcore.region(p); P = P if (P[:, 0] * np.roll(P[:, 1], -1) - np.roll(P[:, 0], -1) * P[:, 1]).sum() > 0 else P[::-1]; busy |= a.sd(P, np.c_[(xx.ravel() + .5) / S, h - (yy.ravel() + .5) / S]).reshape(H, W) > -3.5
    near = grown(busy, 5)
    if side == 'R' and 'rev' in want:
        B = opened(filled(closed((sat < .30) & (V > 118 - 40 * (sens - .35)) & (D > 3) & ~busy, 5)), 6)
        for b in blobs(B, u2(28))[:4]:
            q = shape_of(b, S, h)
            if q['area'] < .55 * 4 * q['a'] * q['b'] or q['a'] > 6 * q['b']: continue
            X = q['X']; t = float(np.degrees(np.arctan2(X[1], X[0]))); w, hh = q['a'], q['b']
            if hh > .72 * w: r = np.ptp(q['P'], axis=0) / 2; t, w, hh = 0., r[0], r[1]
            out.append(dict(type='rev', x=round(float(q['c'][0]), 1), y=round(float(q['c'][1]), 1), w=round(float(w) * .97, 1), h=round(float(hh) * .97, 1), rot=round(t, 1) if abs(t) > 4 else 0, n=int(np.clip(round(w / hh), 1, 6)), slant=.3, level=2, dz=0, score=q['area'])); busy[b] = True
    def zone(B, least, most, make):
        for b in blobs(B, u2(least))[:most]:
            Q = outline_of(b, 1.1); q = shape_of(b, S, h); DBG and print('zone', make(b), q['c'].round(), round(q['area']), round(q['area'] / (4 * q['a'] * q['b']), 2), float(np.median(D[b])))
            if len(Q) > 2 and q['area'] > .8 * convex(Q) and q['area'] > .5 * 4 * q['a'] * q['b']: out.append(dict(pts=Q.round(1).tolist(), score=q['area'], **make(b))); busy[b] = True
    if 'zone' in want:
        if side == 'R': zone(opened(closed(red & (V > 38) & ~near & (D > 2.5), 2), 7), 60, 1, lambda b: dict(type='inlay', mat='comb', name='Reflector'))
        lum = A.mean(2); hf = _gauss(np.abs(lum - _gauss(lum, 1.6)), 5); dark = (lum < 88) & (C < 34) & ins & ~grown(busy, 6) & (D > 3); 
        if dark.sum() > u2(100):
            gy, gx = np.gradient(_gauss(lum, .7)); gg = [_gauss(x, 6) for x in (gx * gx, gy * gy, gx * gy)]; co = np.sqrt((gg[0] - gg[1]) ** 2 + 4 * gg[2] ** 2) / np.maximum(gg[0] + gg[1], 1e-6); th = max(1.1, 1.5 * float(np.median(hf[dark]))); DBG and print('hf', th, [round(float(hf[int((h - y) * S), int(x * S)]), 2) for x, y in ((66, 75), (72, 78), (62, 72), (45, 90), (8, 45))], [bool(dark[int((h - y) * S), int(x * S)]) for x, y in ((66, 75), (72, 78), (62, 72))])
            zone(opened(closed(dark & (lum < 74) & (hf > 1.15) & (hf < 3.6), 3), 8), 75, 2, lambda b: dict(type='inlay', mat='rib' if np.median(co[b]) > .9 else 'carbon'))
    return out, busy, S


def find(side, car, im, corners, sens=.5, want=('tube', 'lens'), only_inside=True, flip=False):
    """Returns suggested parts in lamp units."""
    L = lampcore.base(side, car); S = 3.; n, h = L.n, L.h; I = flat(im, corners, n, h, S); A = np.asarray(I, float); H, W = A.shape[:2]
    more, took, S2 = pieces(side, car, im, corners, sens, want) if set(want) & {'tray', 'rev', 'zone'} else ([], None, 1)
    yy, xx = np.mgrid[0:H, 0:W]; q = np.c_[(xx.ravel() + .5) / S, h - (yy.ravel() + .5) / S]; D = L.at(L.D, q).reshape(H, W); mask = D > (1.2 if only_inside else -99); lum = A.max(2) * .6 + A.mean(2) * .4; out = []; w0 = 2.4; tubes = []; coloured = [p for p in more if p['type'] == 'tube' and p['role'] != 'amber']
    if took is not None: took = grown(took, 4)[np.clip((yy * S2 / S).astype(int), 0, took.shape[0] - 1), np.clip((xx * S2 / S).astype(int), 0, took.shape[1] - 1)]
    def unit(p): return np.c_[(np.array(p)[:, 1] + .5) / S, h - (np.array(p)[:, 0] + .5) / S]
    if 'tube' in want and not coloured:
        if took is not None: mask = mask & ~took
        loc = lum - _gauss(lum, 9 * S); sc = np.maximum(loc, 0); sc[~mask] = 0; hi = np.quantile(sc[mask], .995) if mask.any() else 1; B = (sc > hi * (.74 - .56 * sens)) & (lum > np.quantile(lum[mask], .55 + .25 * (1 - sens))) & mask
        B = _gauss(B.astype(float), 1.1) > .5; d = depth(B); K = thin(B)
        raw = [l for l in trace(K) if len(l) > 2]; J = bridge(corners_in(join(raw, 6 * S), 5.5 * S), lum, 26 * S)
        for l in J:
            V = unit(l); ln = np.linalg.norm(np.diff(V, axis=0), axis=1).sum()
            if ln < 9 + 7 * (1 - sens): continue
            i = np.clip(np.rint(l).astype(int), 0, [H - 1, W - 1]); w = d[i[:, 0], i[:, 1]] / S; k = max(2, len(w) // 5); half = lambda z: float(np.clip(np.median(z) * .95, .7, 6)); wa, wb = half(w[:k]), half(w[-k:])
            if ln < 3.2 * max(wa, wb): continue
            shut = np.linalg.norm(V[0] - V[-1]) < 7 and ln > 30; f = arcfit(V) if shut else None; col = np.median(A[i[:, 0], i[:, 1]], 0); role = 'amber' if col[0] > 150 and col[2] < .55 * col[0] and side == 'F' else 'drl'
            p = dict(type='tube', w0=round(wa, 1), w1=round(wb, 1), role=role, look='neon', level=1, dz=0, s0=0, s1=1, channel='through', score=float(ln))
            if f: p['circle'] = [round(float(f[0][0]), 1), round(float(f[0][1]), 1), round(float(f[1]), 1)]
            else:
                P = a.dp(V, 1.5); 
                if len(P) > 9: P = a.dp(V, 2.4)
                if not shut: P = longer(P, wa, wb)
                p.update(pts=P.round(1).tolist(), closed=bool(shut))
                if shut: p['pts'] = p['pts'][:-1]
            tubes.append(p)
        tubes.sort(key=lambda p: -p['score']); tubes = tubes[:12]
    if 'lens' in want and side == 'F':
        T = L.T * S; found = []
        for v, x, y, r in circles(lum, mask, S, max(5 * S, T * .13), min(T * .56, 34 * S), 3):
            found.append((x, y, r)); out.append(dict(type='lens', x=round((x + .5) / S, 1), y=round(h - (y + .5) / S, 1), r=round(r / S * .94, 1), role='auto', bowl='round', open=1.12, lid=.6, ang=0, dz=0, score=round(float(v), 2)))
        if not found:
            B = circles(np.log(lum + 12) * 60, mask, S, max(5 * S, T * .13), min(T * .56, 34 * S), 2, .2); C = circles(lum, mask, S, max(5 * S, T * .13), min(T * .56, 34 * S), 2, .2)
            for v, x, y, r in B[:1]:
                if any(np.hypot(x - q[1], y - q[2]) < 4 * S and abs(r - q[3]) < .3 * r for q in C): out.append(dict(type='lens', x=round((x + .5) / S, 1), y=round(h - (y + .5) / S, 1), r=round(r / S * .94, 1), role='auto', bowl='round', open=1.12, lid=.6, ang=0, dz=0, score=round(float(v), 2)))
        def rim(p):  # a thin line exactly on the edge of a lens is the lens itself, not a tube
            V = np.array(lampcore.points(p)); V = np.concatenate([u + (v - u) * np.linspace(0, 1, 9)[:, None] for u, v in zip(V, V[1:])]); return max(p['w0'], p['w1']) < 1.3 and any(np.median(np.abs(np.hypot(V[:, 0] - q['x'], V[:, 1] - q['y']) - q['r'])) < 3 for q in out)
        tubes = [p for p in tubes if not rim(p)]
    if side == 'R':
        for p in [p for p in tubes if p.get('circle')]: x, y, r = p['circle']; out.append(dict(type='ring', x=x, y=y, r=r, score=p['score']))
        tubes = [p for p in tubes if not p.get('circle')]
    more = [p for p in more if p['type'] != 'inlay' or all(np.linalg.norm(np.mean(p['pts'], axis=0) - [q['x'], q['y']]) > 1.5 * q['r'] for q in out if q.get('r'))]
    return [{k: float(v) if isinstance(v, np.floating) else v for k, v in p.items()} for p in more + tubes + out]


def straight(im, corners, side, car, S=4):  # straightened backdrop
    L = lampcore.base(side, car); I = flat(im, corners, L.n, L.h, S); b = io.BytesIO(); I.save(b, 'JPEG', quality=88); return 'data:image/jpeg;base64,' + base64.b64encode(b.getvalue()).decode()
