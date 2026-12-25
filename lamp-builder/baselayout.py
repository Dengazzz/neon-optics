"""A ready front lamp base: housing seat, carrier mask with a step, two wells with lenses, light border, amber section, badge."""
import numpy as np
import lampcore
a = lampcore.a; un = lambda v: v / np.linalg.norm(v)


def seg(G, V):
    """Distance from points to a polyline."""
    G = np.atleast_2d(G); d = np.full(len(G), 1e9)
    for p, q in zip(V, V[1:]): e = q - p; t = np.clip((G - p) @ e / max(1e-9, e @ e), 0, 1); d = np.minimum(d, np.linalg.norm(G - p - t[:, None] * e, axis=1))
    return d


def zone(L, F, tol=1.1):
    """The largest F=0 outline in straight segments, or None."""
    if F.max() < 3: return None
    R = max((np.array(l) for l in a.contourpy.contour_generator(L.x, L.y, F.reshape(L.sh)).lines(0.)), key=len); R = np.array(a.simp(R, tol)); return R if len(R) > 2 else None


def front(car, seed=3):
    L = lampcore.base('F', car); G, D = L.G, L.D; c = float(np.clip(L.T / 62, .62, 1.3)); rng = np.random.default_rng(seed)
    X = G[D > 0]; ax = np.linalg.svd(X - X.mean(0), full_matrices=False)[2][0]; ax = ax if ax[0] > 0 else -ax; up = np.array([-ax[1], ax[0]]); L.ax = ax; s = G @ ax; lo, hi = s[D > 0].min(), s[D > 0].max(); P = []
    # light border: from the nose along the lower edge and up to the fender
    w = round(2.1 * c, 1); R = L.inner(w + 5.2 * c, tol=.6); i = int(np.argmin(R @ ax)); R = np.roll(R, -i, 0); k = int(np.argmax(R @ ax + .75 * (R @ up))); V = np.array(a.dp(R[:max(3, k + 1)], 1.6 * c))
    if len(V) > 2 and np.linalg.norm(V[1] - V[0]) < 6 * c: V = V[1:]
    P.append({'type': 'tube', 'id': 'drl', 'pts': V, 'w0': w, 'w1': w, 'role': 'drl', 'look': 'neon', 'level': 1, 'dz': 0, 's0': 0, 's1': 1, 'channel': 'through'})
    F = np.minimum(D - 4.6 * c, seg(G, V) - w - 2.4 * c)
    # two wells: the low beam by the fender is larger, the high beam is nearer to the grille
    q, r = L.circles(np.where(s > lo + .30 * (hi - lo), F, F - 99), 2, seed=seed, row=.10); r = min(r / 1.34, 16.5 * c); lens = []
    for j, (z, n, role, k) in enumerate(zip(q, ('hi', 'lo'), ('high', 'low'), (.88, 1.))):
        lens.append((z, r * k)); P.append({'type': 'lens', 'id': n, 'x': z[0], 'y': z[1], 'r': r * k, 'role': role, 'bowl': 'lid' if n == 'lo' else 'round', 'open': 1.12, 'lid': .42, 'ang': round(float(np.clip(np.arctan2(ax[1], ax[0]) * .7, .18, .6)), 2), 'dz': 0 if n == 'lo' else 3, 'halo': 'full' if n == 'hi' else 'open', 'halow': 1.6, 'halor': 'drl', 'haloa': round(90 + float(np.degrees(np.clip(np.arctan2(ax[1], ax[0]) * .7, .18, .6)))), 'hold': 'lugs'})
    # amber section: the largest place that is left
    F2 = np.min([F] + [np.linalg.norm(G - z, axis=1) - k * 1.42 - 1.2 * c for z, k in lens], axis=0); ok = G[F2 > 2.2 * c]; best = None
    if len(ok):
        N = 6000; z = ok[rng.integers(len(ok), size=N)]; t = rng.uniform(-.7, .7, N) + np.arctan2(ax[1], ax[0]); k = rng.uniform(-.5, .5, N); A = rng.uniform(5 * c, .17 * L.n, N); B = rng.uniform(2.4 * c, 7.5 * c, N)
        e = np.c_[np.cos(t), np.sin(t)] * A[:, None]; f = np.c_[-np.sin(t + k), np.cos(t + k)] * B[:, None]; m = np.full(N, 9.)
        for u, v in [(x, y) for x in (-1, -.5, 0, .5, 1) for y in (-1, 0, 1)]: m = np.minimum(m, L.at(F2, z + u * e + v * f))
        j = int(np.argmax(np.where(m > .3, A * B, 0)))
        if m[j] > .3: best = np.array([z[j] - e[j] - f[j], z[j] + e[j] - f[j], z[j] + e[j] + f[j], z[j] - e[j] + f[j]]); P.append({'type': 'tray', 'id': 'amber', 'pts': best, 'rows': 2 if B[j] > 4 * c else 1, 'cols': int(np.clip(round(A[j] / 3.4), 3, 7)), 'role': 'amber', 'look': 'led', 'level': 2, 'dz': 5})
    # carrier mask: a step at the nose with a slanted cut between the lenses, and a deep field by the fender
    d = un(lens[1][0] - lens[0][0]); d = un(d - .35 * np.array([-d[1], d[0]])); mid = (lens[0][0] * lens[1][1] + lens[1][0] * lens[0][1]) / (lens[0][1] + lens[1][1]); cut = (G - mid) @ d; V2 = np.r_[[V[0] + un(V[0] - V[1]) * L.n], V, [V[-1] + un(V[-1] - V[-2]) * L.n]]; B = np.minimum(D - 3.4 * c, seg(G, V2) - w - 1.6 * c)  # the edges of the mask and the field end at the light border
    for n, fld, lv, sk, mat in (('mask', np.minimum(B, -cut), 2, 'flute', None), ('deep', np.minimum(B, (G - lens[1][0]) @ d - lens[1][1] * .35), 3, 'step', 'carbon')):
        Z = zone(L, fld)
        if Z is not None: P.insert(0, {'type': 'plate', 'id': n, 'pts': Z, 'level': lv, 'dz': 0, 'skirt': sk, **({'mat': mat} if mat else {})})
    # badge on the freest flat place
    F3 = F2 if best is None else np.minimum(F2, -a.sd(best if sum(a.x2(x, y) for x, y in zip(best, np.roll(best, -1, 0))) > 0 else best[::-1], G) - 1.); b = 0
    for W in np.arange(8.5, 4.4, -.5) * min(1, c + .15):
        m = np.min([L.at(F3, G + [u * W, v * W * .255]) for u in (-1, -.5, 0, .5, 1) for v in (-1, 1)], axis=0); j = int(np.argmax(m))
        if m[j] > .4: P.append({'type': 'badge', 'id': 'mach', 'x': G[j][0], 'y': G[j][1], 'w': W, 'level': 2}); break
    return [{k: (np.round(v, 1).tolist() if isinstance(v, np.ndarray) else round(float(v), 1) if isinstance(v, (float, np.floating)) and k not in ('open', 'lid', 'halow', 'ang') else v) for k, v in p.items()} for p in P]


OPTS = {'steps': 1, 'turn': 'auto', 'form': 'real', 'skirt': 'flute', 'tex': 'smooth'}


def make(side, car):
    """Parts of the base. Whatever does not fit shrinks or goes: a ready base has no warnings."""
    if side != 'F': raise ValueError('The base is made for a front lamp')
    P = front(car)
    for _ in range(9):
        E, W = lampcore.build('F', car, P, OPTS); bad = {w['id'] for w in W}
        if not bad: break
        for p in list(P):
            if p['id'] not in bad: continue
            if p['type'] == 'lens' and p['r'] > 4: p['r'] = round(p['r'] * .93, 1)
            elif p['type'] != 'tube': P.remove(p)
    return {'parts': P, 'opts': OPTS, 'warn': W}


def check(c):
    try: r = make('F', c); return c, [p['id'] for p in r['parts']], [p['r'] for p in r['parts'] if p['type'] == 'lens'], r['warn']
    except Exception as e: return c, 'ERROR', repr(e)


if __name__ == '__main__':
    from multiprocessing import Pool
    with Pool(5) as p: [print(*r) for r in p.imap(check, lampcore.cars()['F'])]
