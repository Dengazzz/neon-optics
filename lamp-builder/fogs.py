""""""
import json, os, sys
import numpy as np
import lampcore, aero as a
import layout
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, 'fogs.json')


def rounded(P, r, k=7):
    """"""
    P = np.array(P, float); o = []
    for i, p in enumerate(P):
        x, y = P[i - 1] - p, P[(i + 1) % len(P)] - p; x /= np.linalg.norm(x); y /= np.linalg.norm(y); h = np.arccos(np.clip(x @ y, -1, 1)) / 2; d = r / np.tan(h); m = x + y; c = p + m / np.linalg.norm(m) * r / np.sin(h); s, e = p + x * d - c, p + y * d - c
        A, B = np.arctan2(s[1], s[0]), np.arctan2(e[1], e[0]); B = A + (B - A + np.pi) % (2 * np.pi) - np.pi; t = np.linspace(A, B, k); o += (c + r * np.c_[np.cos(t), np.sin(t)]).tolist()
    return np.array(o)


t = np.linspace(0, 2 * np.pi, 72, endpoint=False)
SHAPES = {
    'FOGROUND': np.c_[48.2 * np.cos(t), 48 * np.sin(t)],
    'FOGWIDE': rounded([[-78, -27], [70, -27], [82, 27], [-64, 27]], 9),
    'FOGSLOT': rounded([[-32, -66], [22, -66], [36, 66], [-14, 66]], 9),
}


def shell(P, bulge=3.4):
    k = max(1, len(P) // 24); e = np.c_[np.zeros(len(P[::k])), P[::k] / 1000]; c, u, v, n = layout.frame(e); R = np.c_[np.zeros(len(P)), P / 1000] - c; r = np.c_[R @ u, R @ v] * 1000; m = np.linalg.norm(r, axis=1).max(); q = bulge * (330 / m) ** 2
    return {'edge': e.round(5).tolist(), 'rim': r.round(2).tolist(), 'dome': {'n': 2, 'w': [bulge, 0, round(-q, 3), 0, 0, round(-q, 3)], 'b': [*np.floor(r.min(0)).tolist(), *np.ceil(r.max(0)).tolist()], 'z': [-5, 20]}}


lens = lambda x, y, r, **k: {'type': 'lens', 'x': x, 'y': y, 'r': r, 'role': 'low', 'bowl': 'round', 'open': 1.12, 'lid': .6, 'ang': 0, 'dz': 0, 'halo': 'none', 'hold': 'lugs', **k}
tube = lambda pts, w=1.9, **k: {'type': 'tube', 'pts': pts, 'w0': w, 'w1': w, 'role': 'drl', 'look': 'neon', 'level': 1, 'dz': 1.9, 's0': 0, 's1': 1, 'channel': 'through', **k}
SMALL = {'form': 'real', 'deep': .5, 'steps': .6, 'skirt': 'step', 'tex': 'rings', 'mats': ['piano', 'satin', 'black', 'rib'], 'turn': 'auto'}
ROUND = {'form': 'real', 'deep': .55, 'steps': .15, 'skirt': 'smooth', 'tex': 'smooth', 'mats': ['piano', 'satin', 'black', 'black'], 'turn': 'auto'}


def designs(box):
    w, h = box['FOGROUND']; o = {}; c = (w / 2, h / 2)

    o['eye'] = ('Projector', 'FOGROUND', [lens(*c, 10.2, hold='smooth', ears=False, collar='fins', collarw=.40, carc='on', carcw=.22, carca=0, carcs=360, carcr='drl', dz=-3)], ROUND)
    o['trio'] = ('Triple', 'FOGROUND', [lens(c[0] + 9.6 * np.cos(q), c[1] + 9.6 * np.sin(q), 4.7, hold='smooth', ears=False, collar='smooth', collarw=.18, carc='on', carcw=.24, carca=0, carcs=360, carcr='drl', dz=-4) for q in np.radians([90, 210, 330])], ROUND)
    side = lambda s: [[c[0] + s * 19.6 * np.cos(q), c[1] + 19.6 * np.sin(q)] for q in np.radians(np.linspace(-68, 68, 15))] + [[c[0] + s * 12.6 * np.cos(q), c[1] + 12.6 * np.sin(q)] for q in np.radians(np.linspace(62, -62, 13))]
    o['louvre'] = ('Louvre', 'FOGROUND', [lens(*c, 7.0, hold='smooth', ears=False, collar='smooth', collarw=.16, carc='on', carcw=.16, carca=0, carcs=360, carcr='drl', dz=-4), *({'type': 'slats', 'pts': side(s), 'n': 10, 'w': .42, 'ang': 0, 'flow': 'even', 'edge': 'chrome', 'level': 2, 'dz': 0} for s in (1, -1))], ROUND)
    w, h = box['FOGWIDE']; o['blade'] = ('Blade', 'FOGWIDE', [lens(w * .72, h * .5, 6.9, ears=False), tube([[8.6, h * .27], [w * .16, h * .74], [w * .50, h * .74]], 1.7, cut=[1, .05])], SMALL)
    o['bar'] = ('Twin', 'FOGWIDE', [lens(w * .32, h * .5, 6.9, ears=False), lens(w * .67, h * .5, 6.9, ears=False)], SMALL)
    w, h = box['FOGSLOT']; o['slot'] = ('Slot', 'FOGSLOT', [lens(w * .42, h * .215, 7.0, ears=False), tube([[w * .44, h * .47], [w * .60, h * .90]], 1.9, cut=[1, 0])], SMALL)
    o['rake'] = ('Claw', 'FOGSLOT', [lens(w * .42, h * .215, 7.0, ears=False), *(tube([[w * .30 + i * 2.4, h * (.45 + i * .17)], [w * .68 + i * 2.4, h * (.52 + i * .17)]], 1.6, cut=[.35, 1]) for i in range(3))], SMALL)
    return o



Y0, Z0, STEP, NY, NZ = 0., .10, .03, 34, 28


def surface(car, Y0=Y0, Z0=Z0, STEP=STEP, NY=NY, NZ=NZ):
    b = json.load(open(os.path.join(lampcore.DEV, 'out', 'body_%s.json' % car))); T = np.array(b['p'], float).reshape(-1, 3, 3); T = T[T[:, :, 0].max(1) > .9]; T = np.r_[T, T * [1, -1, 1]]
    A, B, C = T[:, 0], T[:, 1], T[:, 2]; D = (B[:, 1] - A[:, 1]) * (C[:, 2] - A[:, 2]) - (C[:, 1] - A[:, 1]) * (B[:, 2] - A[:, 2]); ok = np.abs(D) > 1e-9; A, B, C, D = A[ok], B[ok], C[ok], D[ok]; M = np.zeros((NZ, NY))
    for j in range(NZ):
        for i in range(NY):
            y, z = Y0 + i * STEP, Z0 + j * STEP; u = ((y - A[:, 1]) * (C[:, 2] - A[:, 2]) - (C[:, 1] - A[:, 1]) * (z - A[:, 2])) / D; v = ((B[:, 1] - A[:, 1]) * (z - A[:, 2]) - (y - A[:, 1]) * (B[:, 2] - A[:, 2])) / D; k = (u >= -1e-6) & (v >= -1e-6) & (u + v <= 1 + 1e-6)
            if k.any(): M[j, i] = (A[k, 0] + u[k] * (B[k, 0] - A[k, 0]) + v[k] * (C[k, 0] - A[k, 0])).max()
    return M


TRUE = (0., .10, .02, 50, 42)


def true(car):
    """"""
    M = np.round(surface(car, *TRUE) * 1000 / 3).astype(int); return np.diff(M, axis=1, prepend=0).ravel().tolist()


def calm(M):
    """"""
    G = M.copy(); n = np.pad(M, 2, mode='edge')
    big = np.max([n[2 + j:2 + j + NZ, 2 + i:2 + i + NY] for j in (-2, -1, 0, 1, 2) for i in (-2, -1, 0, 1, 2)], axis=0)
    hole = big - M > .10; near = lambda q: np.min([np.pad(q, 2, mode='edge')[2 + j:2 + j + NZ, 2 + i:2 + i + NY] for j in (-2, -1, 0, 1, 2) for i in (-2, -1, 0, 1, 2)], axis=0); shut = near(big); G = np.maximum(M, shut)
    ok = G > .9
    for _ in range(2): p = np.pad(np.where(ok, G, np.nan), 1, mode='edge'); s = np.nanmean([p[1 + j:1 + j + NZ, 1 + i:1 + i + NY] for j in (-1, 0, 1) for i in (-1, 0, 1)], axis=0); G = np.where(ok, .5 * G + .5 * s, 0)
    return G



SPOT = {'3000GT': (.53, .17), '350Z': (.60, .22), 'A3': (.53, .14), 'CELICA': (.53, .16), 'CIVIC': (.60, .17), 'ECLIPSE': (.60, .17), 'ESCALADE': (.67, .12), 'FOCUS': (.52, .22), 'G35': (.62, .18), 'GOLF': (.53, .17), 'GTO': (.69, .18), 'IMPREZAWRX': (.63, .17), 'IS300': (.56, .13), 'LANCEREVO8': (.58, .12), 'MIATA': (.62, .21), 'MUSTANGGT': (.62, .20), 'NAVIGATOR': (.69, .55), 'PEUGOT': (.665, .175), 'RSX': (.60, .15), 'RX7': (.60, .14), 'RX8': (.55, .26), 'SKYLINE': (.60, .165), 'SUPRA': (.62, .28), 'TIBURON': (.60, .18), 'TT': (.60, .12)}


def main():
    for k, P in SHAPES.items(): a.FL['F'][k] = shell(P)
    box = {}
    for k in SHAPES: P, w = lampcore.outline('F', k); box[k] = P.max(0).tolist(); print(k, np.round(box[k], 1), round(w, 3))
    out = {'shells': {k: a.FL['F'][k] for k in SHAPES}, 'designs': {}, 'cars': {}}
    for k, (name, sh, parts, opts) in designs(box).items():
        for i, p in enumerate(parts): p['id'] = 'f%d' % i
        parts = json.loads(json.dumps(parts, default=float)); E, warn = lampcore.build('F', sh, parts, opts); out['designs'][k] = {'name': name, 'shell': sh, 'Z': E}; print(k, len(json.dumps(E)), [q['text'] for q in warn])
    for car in lampcore.cars()['F']:
        if car in SHAPES: continue
        f = os.path.join(lampcore.DEV, 'out', 'body_%s.json' % car)
        if not os.path.exists(f): print('no car body', car); continue
        M = calm(surface(car)); s = list(SPOT[car])
        while (M < .9).any():
            p = np.pad(M, 1); n = np.max([p[1 + j:1 + j + NZ, 1 + i:1 + i + NY] for j in (-1, 0, 1) for i in (-1, 0, 1)], axis=0); M = np.where(M < .9, np.where(n >= .9, np.maximum(n - .03, .91), M), M)
        out['cars'][car] = {'at': s, 'x': np.round(M * 1000).astype(int).ravel().tolist(), 't': true(car)}; print(car, s, end='; ')
    out['grid'] = [Y0, Z0, STEP, NY, NZ]; out['true'] = list(TRUE); json.dump(out, open(OUT, 'w'), separators=(',', ':')); print('\n', os.path.getsize(OUT))


if __name__ == '__main__': main()
