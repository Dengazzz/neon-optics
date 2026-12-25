"""An even frame: each side of the opening is one straight line or one arc, the corners are arcs, all steps are strictly parallel."""
import numpy as np

STEP = 1.0  # step between outline points


def ring(P):
    P = np.array(P, float); P = P[:-1] if np.allclose(P[0], P[-1]) else P
    if (P[:, 0] * np.roll(P[:, 1], -1) - np.roll(P[:, 0], -1) * P[:, 1]).sum() < 0: P = P[::-1]
    C = np.r_[P, P[:1]]; l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]; n = int(l[-1] / STEP); t = np.arange(n) * l[-1] / n
    return np.c_[np.interp(t, l, C[:, 0]), np.interp(t, l, C[:, 1])]


class Prim:
    """A straight line (R = 0) or an arc. dist > 0 inside the lamp; at(o): points moved by o inwards, with a margin at the ends."""
    def __init__(s, Q):
        a, b = Q[0], Q[-1]; d = b - a; l = np.linalg.norm(d); s.R = 0.; c = Q.mean(0); u = np.linalg.svd(Q - c)[2][0]; u = u if u @ d > 0 else -u
        s.c, s.u, s.n = c, u, np.array([-u[1], u[0]]); s.err = float(np.abs((Q - c) @ s.n).max()); s.l = l
        if s.err > .45 and len(Q) > 6:
            A = np.c_[2 * Q, np.ones(len(Q))]; x = np.linalg.lstsq(A, (Q * Q).sum(1), rcond=None)[0]; R = float(np.sqrt(max(1e-6, x[2] + x[0] ** 2 + x[1] ** 2))); e = float(np.abs(np.linalg.norm(Q - x[:2], axis=1) - R).max())
            if e < s.err * .75 and R < 3000: s.c = x[:2]; s.err = e; m = Q[len(Q) // 2]; t = Q[len(Q) // 2 + 1] - m; v = s.c - m; s.R = R if t[0] * v[1] - t[1] * v[0] > 0 else -R  # R > 0: the arc bulges outwards
        s.Q = Q
        if s.R: w = np.unwrap(np.arctan2(*(Q - s.c).T[::-1])); s.a0, s.a1 = w[0], w[-1]
        else: k = (Q - s.c) @ s.u; s.a0, s.a1 = k[0], k[-1]

    def dist(s, q):
        q = np.atleast_2d(q)
        return (q - s.c) @ s.n if not s.R else (s.R - np.linalg.norm(q - s.c, axis=1) if s.R > 0 else np.linalg.norm(q - s.c, axis=1) + s.R)

    def span(s, q):  # which points lie opposite this side
        q = np.atleast_2d(q)
        if not s.R: k = (q - s.c) @ s.u; return (k > s.a0 - 4) & (k < s.a1 + 4)
        m = (s.a0 + s.a1) / 2; w = np.arctan2(*(q - s.c).T[::-1]); w = (w - m + np.pi) % (2 * np.pi) - np.pi; return np.abs(w) < abs(s.a1 - s.a0) / 2 + 4 / abs(s.R)

    def at(s, o, more=0.):
        if not s.R: k = np.array([s.a0 - more, s.a1 + more]); return s.c + k[:, None] * s.u + s.n * o
        r = abs(s.R) - o * np.sign(s.R); e = min(more / max(4., r), 1.2) * np.sign(s.a1 - s.a0); t = np.linspace(s.a0 - e, s.a1 + e, int(np.clip(abs(s.a1 - s.a0 + 2 * e) / .02, 8, 160))); return s.c + max(.5, r) * np.c_[np.cos(t), np.sin(t)]


_cache = {}


def sides(P, tol=.8):
    k = P.tobytes(), tol
    if k not in _cache: _cache[k] = _sides(P, tol)
    return _cache[k]


def _sides(P, tol):
    """Outline -> list of sides. Rounded corners between the sides belong to none of them."""
    Q = ring(P); n = len(Q); k = 3; d = np.roll(Q, -k, 0) - np.roll(Q, k, 0); w = np.arctan2(d[:, 1], d[:, 0]); turn = (np.roll(w, -k) - np.roll(w, k) + np.pi) % (2 * np.pi) - np.pi  # turn over 6 units of length
    sharp = np.abs(turn) > .26; i = 0; runs = []
    if not sharp.any(): sharp[int(np.argmax(np.abs(turn)))] = True
    s0 = int(np.argmax(sharp)); Q, sharp = np.roll(Q, -s0, 0), np.roll(sharp, -s0); i = 0
    while i < n:
        if sharp[i]: i += 1; continue
        j = i
        while j < n and not sharp[j]: j += 1
        if j - i > 5: runs.append(Q[i:j])
        i = j
    out = []
    for q in runs:
        m = len(q); best = None
        for parts in (1, 2, 3, 4):  # as few pieces as possible, then as exact as possible
            cuts = [()] if parts == 1 else [(c,) for c in range(8, m - 8, 4)] if parts == 2 else [(c, e) for c in range(10, m - 20, 8) for e in range(c + 10, m - 10, 8)] if parts == 3 else [tuple(m * z // 4 for z in (1, 2, 3))]
            for cut in cuts:
                z = [0, *cut, m]; L = [Prim(q[a:b]) for a, b in zip(z, z[1:]) if b - a > 3]
                if not L: continue
                e = max(x.err for x in L)
                if best is None or e < best[0]: best = (e, L)
            if best and best[0] < tol: break
        if best: out += best[1]
    return out


def meet(A, B):  # where two polylines cross; the point nearest to the joint
    a, b = A[:-1], np.diff(A, axis=0); c, d = B[:-1], np.diff(B, axis=0); X = lambda u, v: u[..., 0] * v[..., 1] - u[..., 1] * v[..., 0]; w = c[None] - a[:, None]; k = X(b[:, None], d[None])
    with np.errstate(divide='ignore', invalid='ignore'): t = X(w, d[None]) / k; u = X(w, b[:, None]) / k
    ok = np.argwhere((np.abs(k) > 1e-9) & (t >= 0) & (t <= 1) & (u >= 0) & (u <= 1))
    return [(i, j, a[i] + t[i, j] * b[i]) for i, j in ok]


def polygon(S, o):
    """Closed outline: the sides, moved inwards by their own o, are extended until they meet their neighbours."""
    n = len(S); C = [s.at(x, 45.) for s, x in zip(S, o)]; J = []
    for k in range(n):
        A, B = C[k], C[(k + 1) % n]; mid = (S[k].Q[-1] + S[(k + 1) % n].Q[0]) / 2; H = meet(A, B); H = [h for h in H if np.linalg.norm(h[2] - mid) < 42]
        J.append(min(H, key=lambda h: np.linalg.norm(h[2] - mid)) if H else None)
    out = []
    for k in range(n):
        p, q = J[k - 1], J[k]; A = C[k]; core = S[k].at(o[k]); lo = p[1] + 1 if p else None; hi = q[0] + 1 if q else None
        if lo is None or hi is None:  # the neighbours are almost on one line: the joint is where the side ends
            if lo is None: lo = int(np.argmin(np.linalg.norm(A - core[0], axis=1))) if S[k].R else 0
            if hi is None: hi = int(np.argmin(np.linalg.norm(A - core[-1], axis=1))) + 1 if S[k].R else len(A)
            if not S[k].R: A = core
        out += ([p[2]] if p else []) + list(A[lo:hi]) + ([] if q else [])
    return np.array(out)


def simple(R):  # without self-crossings
    n = len(R); a, b = R, np.roll(R, -1, 0); d = b - a; X = lambda u, v: u[..., 0] * v[..., 1] - u[..., 1] * v[..., 0]; o1 = X(d[:, None], a[None] - a[:, None]); o2 = X(d[:, None], b[None] - a[:, None]); z = (o1 * o2 < -1e-7) & ((o1 * o2).T < -1e-7); return not z.any()


def soft(A, B):  # two sides pass into each other smoothly, without a corner
    a, b = A.at(0), B.at(0); u, v = a[-1] - a[-2], b[1] - b[0]; g = abs((np.arctan2(v[1], v[0]) - np.arctan2(u[1], u[0]) + np.pi) % (2 * np.pi) - np.pi)
    return g < .6 and np.linalg.norm(A.Q[-1] - B.Q[0]) < 14


def _blend(R, S, o, w=13.):
    """Joint of two almost tangent sides: a smooth transition instead of a small corner. Sharp corners are not touched."""
    C = np.r_[R, R[:1]]; l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]; N = max(60, int(l[-1])); t = np.arange(N) * l[-1] / N; X = np.c_[np.interp(t, l, C[:, 0]), np.interp(t, l, C[:, 1])]; keep = None; cut = np.zeros(N, bool); ins = []
    for k in range(len(S)):
        if not soft(S[k], S[(k + 1) % len(S)]): continue
        j = int(np.argmin(np.linalg.norm(X - (S[k].Q[-1] + S[(k + 1) % len(S)].Q[0]) / 2 - (S[k].at(o[k])[-1] - S[k].at(0)[-1]), axis=1))); m = int(min(w + np.linalg.norm(S[k].Q[-1] - S[(k + 1) % len(S)].Q[0]) / 2, .45 * len(S[k].Q), .45 * len(S[(k + 1) % len(S)].Q)) * N / l[-1])
        if m < 3: continue
        p, q = X[(j - m) % N], X[(j + m) % N]; dp, dq = p - X[(j - m - 2) % N], X[(j + m + 2) % N] - q; d = np.linalg.norm(q - p); dp, dq = dp / np.linalg.norm(dp) * d, dq / np.linalg.norm(dq) * d; s = (np.arange(2 * m + 1) / (2 * m))[:, None]
        X[(j - m + np.arange(2 * m + 1)) % N] = p * (2 * s**3 - 3 * s**2 + 1) + dp * (s**3 - 2 * s**2 + s) + q * (3 * s**2 - 2 * s**3) + dq * (s**3 - s**2); cut[(j - m + np.arange(2 * m + 1)) % N] = True
    if not cut.any(): return R
    # the vertices of the original outline outside the transitions stay exact: corners are not cut
    P = [(a, *p) for a, p, c in zip(t, X, cut) if c]; i = np.clip((l[:-1] / l[-1] * N).astype(int), 0, N - 1); P += [(a, *p) for a, p, z in zip(l[:-1], R, i) if not (cut[z] or cut[(z + 1) % N])]
    return np.array(sorted(P))[:, 1:]


def contour(S, o):
    R = polygon(S, o)
    if len(R) < 3 or not simple(R): return None
    B = _blend(R, S, o); return B if simple(B) else R


def layout(P, items, z, k=1., most=6.6):
    """items: (points, half widths). -> sides and insets of the three frame lines: [top, step, inner edge]."""
    S = sides(P); n = len(S); base = [2.1 + max(0., float(s.dist(s.Q).max())) for s in S]; have = [most * z * k] * n
    for i, s in enumerate(S):
        for q, w in items:
            m = s.span(q)
            if m.any(): have[i] = min(have[i], float((s.dist(q)[m] - w[m]).min()) - base[i])
    for _ in range(n):  # smoothly joined sides of the same width, otherwise there is a wave at the joint
        for i in range(n):
            j = (i + 1) % n
            if n > 1 and soft(S[i], S[j]):
                t = max(base[i], base[j]); h = min(have[i] + base[i], have[j] + base[j]) - t; base[i] = base[j] = t; have[i] = have[j] = h
    return S, np.array([[b + max(1., h) * f for f in (.0, .42, 1.)] for b, h in zip(base, have)]).T


def slope(S, x):  # slope of the upper side above point x
    best = None
    for s in S:
        q = s.Q; i = int(np.argmin(np.abs(q[:, 0] - x)))
        if abs(q[i, 0] - x) < 6 and (best is None or q[i, 1] > best[0]): u = q[min(i + 6, len(q) - 1)] - q[max(i - 6, 0)]; best = (q[i, 1], float(np.arctan(u[1] / u[0])) if abs(u[0]) > 1e-6 else 0.)
    return best[1] if best else 0.
