"""A lamp of separate parts, like a real one: outer mask, inner mask in the depth, free-standing lens barrels, light guides on holders.

The heights are worked out by the widget (widget.py, assembly.js); here are only the outlines in plan. Depths in lamp units (2.2 mm) from the front plane:
  at depth 1 (factor re.z = 1.7): light guides 8 / 19 / 29, edge of the lens barrel 25, inner edge of the outer mask 27, inner mask 37-43, floor 78.
  opts.deep changes the depth of the whole lamp together with the tubes.
"""
import numpy as np
import aero as a
soften = lampa_region = None  # given by lampcore.py
import frames

TUBE = (0, 3.8, 10.3, 16.2)  # tube levels 1..3 at factor 1 (the widget adds 1.6)
LENS = 15.
LOCK = {'none': 0, 'smooth': 1, 'lugs': 2, 'bolts': 3}
FRONT = -6.5  # the part does not fit closer to the glass
SKIRT = ('smooth', 'flute', 'step', 'knurl')
MATS = ('piano', 'satin', 'black', 'carbon', 'chrome', 'comb', 'rib')


def scale(o): return round(1.7 * float(np.clip(float(o.get('deep', 1)), .5, 1.6)), 3)


def barrels(lenses, L):
    """Barrel radius of each lens: slightly larger than the lens, but neighbours touch neither each other nor the lamp edge."""
    out = []
    for p in lenses:
        r = float(p['r']); R = r * float(np.clip(1.10 + (float(p.get('open', 1.12)) - 1.12) * .25, 1.08, 1.24)) + .6
        if p.get('halo', 'none') != 'none': R = max(R, r * 1.03 + 2 * float(p.get('halow', 1.3)) + 1.9)  # a shroud with a light ring is wider
        for q in lenses:
            if q is p: continue
            l = float(np.hypot(p['x'] - q['x'], p['y'] - q['y']))
            if l > 1: R = min(R, l * r / (r + float(q['r'])) - 1.5)
        out.append(max(R, r * 1.045))
    return out


def halo(p, R):
    """Light ring in the lens shroud: (radius, half width) or None if it does not fit."""
    if p.get('halo', 'none') == 'none': return None
    w = min(float(p.get('halow', 1.3)), (R - float(p['r']) * 1.03 - 1.5) / 2)
    return (R - .95 - w, w) if w >= .45 else None


def ears(i, lenses, R, inside, keep):
    """Three mounting ears around the barrel: they turn to where there is room. inside(q) - distance to the edge of the opening, keep - other parts (points, radius)."""
    p = lenses[i]; best = (0, -9., [])
    for a0 in np.arange(0, 120, 6):
        ok = []
        for a1 in (a0, a0 + 120, a0 + 240):
            t = np.radians(a1); q = np.array([p['x'], p['y']]) + (R[i] + 2.6) * np.array([np.cos(t), np.sin(t)]); m = float(inside(q)) - 2.6
            for j, o in enumerate(lenses):
                if j != i: m = min(m, float(np.hypot(*(q - [o['x'], o['y']]))) - R[j] - 2.8)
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


def cells(V, p, turn):
    """Order of the tray columns, 0..1: from the grille to the fender or as chosen for the whole lamp."""
    n = int(np.clip(int(p.get('cols', 5)), 1, 16)); s = (np.arange(n) + .5) / n; s = (s - s[0]) / max(1e-6, s[-1] - s[0]) if n > 1 else s * 0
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


def skirt(p): return SKIRT.index(p['skirt']) if p.get('skirt') in SKIRT else None


def plane(p, d):
    """Plate depth: one for all of it or a rigid tilt by the depths of its corners."""
    z = (list(p.get('pz') or []) + [0.] * len(p['pts']))[:len(p['pts'])]
    if not any(z): return d, None
    V = np.array(p['pts'], float); k = np.linalg.lstsq(np.c_[np.ones(len(V)), V], np.array(z, float), rcond=None)[0]; return d + float(k[0]), [round(float(k[1]), 4), round(float(k[2]), 4)]


def body(L, lenses, rings, tubes, parts, o, field, regions, points, warn):
    """-> (p, re, warn) or None if the mask cannot be built in this opening."""
    z = float(np.clip(L.T / 45, .55, 1.15)); k = float(o.get('steps', 1)); R = barrels(lenses, L); I = []; t = np.arange(48) * np.pi / 24; ring = np.c_[np.cos(t), np.sin(t)]
    for p, r in zip(lenses, R): I.append((np.array([p['x'], p['y']]) + (r + 1.6) * ring, np.zeros(48)))
    for p in rings: I.append((np.array([p['x'], p['y']]) + (float(p['r']) * 1.04 + 2.) * ring, np.zeros(48)))
    for p in tubes:  # deep light guides live inside the opening; the upper ones lie above the mask and do not touch it
        V = points(p)
        if len(V) < 2 or int(p.get('level', 1)) < 1 or depth(p, V, lenses, o) + max([0, *(p.get('pz') or [])]) < 13 or inside_lens(V, lenses) >= 0: continue
        l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(V, axis=0), axis=1))]; s = np.linspace(0, l[-1], max(8, int(l[-1]))); w0, w1 = float(p.get('w0', 2.4)), float(p.get('w1', p.get('w0', 2.4)))
        I.append((np.c_[np.interp(s, l, V[:, 0]), np.interp(s, l, V[:, 1])], w0 + (w1 - w0) * s / l[-1] + .9))
    for p in parts:  # a badge on the middle and deep level also stands inside the opening, on the top one it lies above the mask
        if p['type'] != 'badge' or int(p.get('level', 1)) < 2: continue
        w = float(p['w']); h = w * .255; b = np.radians(float(p.get('rot', 0) or 0)); ax, ay = np.array([np.cos(b), np.sin(b)]), np.array([-np.sin(b), np.cos(b)])
        I.append((np.array([np.array([p['x'], p['y']]) + i * w * ax + j * h * ay for i in np.linspace(-1, 1, 9) for j in (-1, 0, 1)]), np.full(27, 1.8)))
    trays = [(p, quad(p)) for p in parts if p['type'] == 'tray' and len(p['pts']) >= 4]
    for p, V in trays:  # the turn signal tray also stands inside the opening
        W = np.concatenate([V[i] + (V[(i + 1) % 4] - V[i]) * np.linspace(0, 1, 12)[:, None] for i in range(4)]); I.append((W, np.full(len(W), 1.9)))
    S, O = frames.layout(np.array(L.P, float), I, z, max(.2, k), most=11.5)
    if len(S) < 2: return None
    C = frames.contour(S, O[2])
    if C is None: return None
    f = np.minimum(a.sd(a.simp(C, .02), L.G), L.D - 2.6)
    if (f > 0).sum() < .35 * (L.D > 6).sum(): return None
    turn = lambda f, r: field(L, field(L, f) - r) + r; op = f
    for r in (9. * z, 5. * z, 1.8):
        op = turn(f, r)
        if all((L.at(op, q) - w).min() > min(-.25, (L.at(f, q) - w).min() - .4) for q, w in I): break
    rg = regions(L, op)
    if not rg: return None
    size = lambda r: abs(sum(r[i] * r[(i + 3) % len(r)] - r[(i + 2) % len(r)] * r[i + 1] for i in range(0, len(r), 2))); rg.sort(key=lambda x: -size(x[0])); O1 = rg[0][0]; op = a.sd(np.array(O1, float).reshape(-1, 2) / 10, L.G)
    hole = np.full(len(L.G), -99.)
    for p, r in zip(lenses, R): hole = np.maximum(hole, r + .9 - np.linalg.norm(L.G - [p['x'], p['y']], axis=1))
    for p in rings: hole = np.maximum(hole, float(p['r']) * 1.04 + 1. - np.linalg.norm(L.G - [p['x'], p['y']], axis=1))
    ring0 = hole.copy(); cut = np.full(len(L.G), -99.); pl, fields, P = [], [], []
    for p in parts:
        if p['type'] != 'plate' or len(p['pts']) < 3: continue
        s = np.minimum(a.sd(lampa_region(p), L.G), L.D - 1.); lv = int(p.get('level', 2))
        if s.max() < .6: warn.append((p, 'The plate is outside the lamp: drag it inside')); continue
        if lv == 4: cut = np.maximum(cut, s)
        else: P.append((p, s, *plane(p, min(70., max(FRONT, (4.6, 11., 19.)[lv - 1] * scale(o) + float(p.get('dz', 0))))), lv))
    way = [(V, max(float(p.get('w0', 2.4)), float(p.get('w1', p.get('w0', 2.4)))), depth(p, V, lenses, o) + 1.6 + max([0, *(p.get('pz') or [])])) for p in tubes for V in [points(p)] if len(V) > 1 and int(p.get('level', 1)) and inside_lens(V, lenses) < 0]
    for i, (p, s, d, tilt, lv) in enumerate(P):
        deep = d + (L.G @ np.array(tilt) if tilt else 0.); f = np.minimum(s, -ring0)
        for q, s2, d2, t2, _ in P[i + 1:]:  # two plates at one height: the upper one in the list gives way to the lower one
            if abs(d2 - d) < .8 and not (tilt or t2): f = np.minimum(f, -s2 - .1)
        for V, w, dt in way:  # a tube that falls inside a plate gets a channel in it
            thick = min(4.4, max(1.6, w * 1.7))
            f = np.where(deep < dt + thick + 2., np.minimum(f, away(L.G, V) - w - 1.1), f)
        f = np.minimum(f, -cut); R9 = regions(L, f, small=2)
        if not R9: warn.append((p, 'No room is left for the plate: it is fully taken by a lens, a cut or other parts')); continue
        for x in R9: pl.append([x, round(d, 2), lv - 1, MATS.index(p['mat']) if p.get('mat') in MATS else -1, skirt(p), *([tilt] if tilt else [])]); fields.append(f)
    # the housing is cut out under a plate: above the housing it stands on its skirt, below it lies in a well with walls
    under = np.max([f - .35 for f in fields], axis=0) if fields else np.full(len(L.G), -99.)
    frame = regions(L, np.minimum(L.D + 1.6, -np.maximum(op, np.minimum(np.maximum.reduce([ring0, cut, under]), L.D - 1.8))), small=6)
    mask = regions(L, np.minimum(op + 2.8, -np.maximum.reduce([ring0, cut, under])), small=4); lids = []
    for i, (p, r) in enumerate(zip(lenses, R)):  # lid: a separate shutter over the barrel
        if p.get('bowl') != 'lid': continue
        an = float(p.get('ang', 0)); q = L.G - [p['x'], p['y']]; h = q @ np.array([-np.sin(an), np.cos(an)]) - float(p.get('lid', .5)) * float(p['r'])
        for x in regions(L, np.minimum(np.minimum(h, r + .4 - np.linalg.norm(q, axis=1)), L.D - .8), small=3): lids.append([i, x])
    re = dict(z=scale(o), o=O1, h=[round(r, 2) for r in R], fields=fields, sk=-1 if o.get('skirt') == 'none' else SKIRT.index(o['skirt']) if o.get('skirt') in SKIRT else 1); re.update({k: v for k, v in (('l', lids), ('pl', pl)) if v})
    # lens module: clamp ring and three mounting ears
    re['lk'] = [LOCK.get(p.get('hold', 'lugs'), 2) for p in lenses]
    for p, r in zip(lenses, R):
        if p.get('halo', 'none') != 'none' and halo(p, r) is None: warn.append((p, 'Not enough room for the light ring: make the lens smaller or move the neighbours apart'))
    busy = [(V[None] if V.ndim == 1 else np.concatenate([V[i] + (V[(i + 1) % 4] - V[i]) * np.linspace(0, 1, 12)[:, None] for i in range(4)]), 1.) for _, V in trays] + [(np.concatenate([s + (t - s) * np.linspace(0, 1, 12)[:, None] for s, t in zip(V, V[1:])]), float(p.get('w', 1.2)) + .4) for p in parts if p['type'] == 'wall' and len(p['pts']) > 1 for V in [np.array(p['pts'], float)]] + [(V, w + .6) for V, w, d in way]
    re['ea'] = [ears(i, lenses, R, lambda q: L.at(op, q[None])[0], busy) if p.get('ears', True) else [] for i, p in enumerate(lenses)]
    if trays: re['tr'] = [[V.round(2).ravel().tolist(), int(np.clip(int(p.get('rows', 2)), 1, 6)), cells(V, p, o.get('turn', 'auto')), {'amber': 0, 'turn': 1, 'drl': 2}.get(p.get('role', 'amber'), 0) + (3 if p.get('look') == 'even' else 0), round(TUBE[min(3, max(1, int(p.get('level', 2))))] * scale(o) + 1.6 + float(p.get('dz', 0)), 2)] for p, V in trays]
    for p, V in trays:
        if L.at(L.D, V).min() < 3: warn.append((p, 'The tray goes over the edge of the lamp'))
        C4 = np.concatenate([V[i] + (V[(i + 1) % 4] - V[i]) * np.linspace(0, 1, 12)[:, None] for i in range(4)])
        if any(np.linalg.norm(C4 - [q['x'], q['y']], axis=1).min() < r + .8 for q, r in zip(lenses, R)): warn.append((p, 'The tray touches a lens'))
    W = [p for p in parts if p['type'] == 'wall' and len(p['pts']) > 1]
    for p in W:
        if L.at(L.D, np.array(p['pts'], float)).min() < 2: warn.append((p, 'The wall goes over the edge of the lamp'))
    if W: re['w'] = [[Vw.round(2).ravel().tolist(), round(float(p.get('w', 1.2)), 2), round(min(66., max(FRONT, TUBE[min(3, max(1, int(p.get('level', 2))))] * scale(o) + 1.6 + float(p.get('dz', 0)))), 2), int(p.get('edge') == 'chrome'), -1 if skirt(p) is None else skirt(p), Zw.round(2).tolist() if np.any(Zw) else None, MATS.index(p['mat']) if p.get('mat') in MATS else -1] for p in W for Vw, Zw in [soften(p, float(p.get('w', 1.2)) + 1.2)]]
    if W:  # segments that block the light: the longest ones
        G2 = sorted(([*map(float, s), *map(float, t)] for p in W for s, t in zip(p['pts'], p['pts'][1:])), key=lambda e: -np.hypot(e[2] - e[0], e[3] - e[1]))[:8]; re['wl'] = [[round(v, 1) for v in e] for e in G2]
    if o.get('tex') in ('rib', 'rings'): re['tx'] = 1 if o['tex'] == 'rib' else 2
    re['rb'] = [round(float(np.cos(np.radians(float(o.get('texa', 60))))), 3), round(float(np.sin(np.radians(float(o.get('texa', 60))))), 3), round(float(np.clip(float(o.get('texs', 2.2)), 1., 6.)), 2)]
    for p in parts:
        if p['type'] == 'badge': re['b'] = round(TUBE[min(3, max(1, int(p.get('level', 1))))] * scale(o) + 1.6 + float(p.get('dz', 0)), 2)
    return [frame, [], mask], re
