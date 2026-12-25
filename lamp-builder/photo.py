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


def circles(gray, mask, S, rmin, rmax, top=4):  # edge voting: where the directions meet there is the centre of a lens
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
        if v < .30 or v < .42 * out[0][0]: break
        if all(np.hypot(x - q[1], y - q[2]) > .82 * (r + q[3]) for q in keep): keep.append((v, x, y, r))
        if len(keep) == top: break
    return keep


def arcfit(V):  # a closed round line? -> (x, y, r)
    c = V.mean(0); r = np.linalg.norm(V - c, axis=1); return (c, r.mean()) if r.std() < .07 * r.mean() else None


def load(url): return Image.open(io.BytesIO(base64.b64decode(url.split(',', 1)[1]))).convert('RGB')


def find(side, car, im, corners, sens=.5, want=('tube', 'lens'), only_inside=True, flip=False):
    """Returns suggested parts in lamp units."""
    L = lampcore.base(side, car); S = 3.; n, h = L.n, L.h; I = flat(im, corners, n, h, S); A = np.asarray(I, float); H, W = A.shape[:2]
    yy, xx = np.mgrid[0:H, 0:W]; q = np.c_[(xx.ravel() + .5) / S, h - (yy.ravel() + .5) / S]; D = L.at(L.D, q).reshape(H, W); mask = D > (1.2 if only_inside else -99); lum = A.max(2) * .6 + A.mean(2) * .4; out = []; w0 = 2.4; tubes = []
    def unit(p): return np.c_[(np.array(p)[:, 1] + .5) / S, h - (np.array(p)[:, 0] + .5) / S]
    if 'tube' in want:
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
        T = L.T * S
        for v, x, y, r in circles(lum, mask, S, max(5 * S, T * .13), min(T * .56, 34 * S), 3):
            out.append(dict(type='lens', x=round((x + .5) / S, 1), y=round(h - (y + .5) / S, 1), r=round(r / S * .94, 1), role='auto', bowl='round', open=1.12, lid=.6, ang=0, dz=0, score=round(float(v), 2)))
        def rim(p):  # a thin line exactly on the edge of a lens is the lens itself, not a tube
            V = np.array(lampcore.points(p)); V = np.concatenate([u + (v - u) * np.linspace(0, 1, 9)[:, None] for u, v in zip(V, V[1:])]); return max(p['w0'], p['w1']) < 1.3 and any(np.median(np.abs(np.hypot(V[:, 0] - q['x'], V[:, 1] - q['y']) - q['r'])) < 3 for q in out)
        tubes = [p for p in tubes if not rim(p)]
    if side == 'R':
        for p in [p for p in tubes if p.get('circle')]: x, y, r = p['circle']; out.append(dict(type='ring', x=x, y=y, r=r, score=p['score']))
        tubes = [p for p in tubes if not p.get('circle')]
    return tubes + out


def straight(im, corners, side, car, S=4):  # straightened backdrop
    L = lampcore.base(side, car); I = flat(im, corners, L.n, L.h, S); b = io.BytesIO(); I.save(b, 'JPEG', quality=88); return 'data:image/jpeg;base64,' + base64.b64encode(b.getvalue()).decode()
