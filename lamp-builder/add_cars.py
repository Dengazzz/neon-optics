#!/usr/bin/env python3
"""Shows real cars in the 3D view. The car bodies are read from YOUR OWN copy of Need for Speed Underground 2.

    python3 add_cars.py "/path/to/Need for Speed Underground 2"

They are saved in data/ on this computer. They belong to the game: do not share them.
Without this step the builder works too, the lamp is just shown without a car around it."""
import json, os, struct, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); DATA = os.path.join(HERE, 'data')
PARTS = 'FRONT_BUMPER REAR_BUMPER HOOD TRUNK BODY BASE SKIRT ROOF DOOR_LEFT DOOR_RIGHT FENDER QUARTER FRONT_WINDOW FRONT_LEFT_WINDOW'.split()
VERTEX = np.dtype([('p', '<3f4'), ('n', '<3f4'), ('c', '<u4'), ('t', '<2f4')])


def chunks(d, o, e):
    while o + 8 <= e:
        i, n = struct.unpack_from('<II', d, o); yield i, o + 8, n; o += 8 + n


def skip(d, b, e):
    while b < e and d[b] == 0x11: b += 1
    return b


def models(path):
    d = open(path, 'rb').read(); out = []
    for i, b, n in chunks(d, 0, len(d)):
        if i != 0x80134000: continue
        for i2, b2, n2 in chunks(d, b, b + n):
            if i2 != 0x80134010: continue
            m = {}
            for i3, b3, n3 in chunks(d, b2, b2 + n2):
                if i3 == 0x134011: s = skip(d, b3, b3 + n3); m['name'] = d[s + 164:s + 192].split(b'\0')[0].decode('latin1')
                if i3 == 0x80134100:
                    for i4, b4, n4 in chunks(d, b3, b3 + n3):
                        if i4 == 0x134b01: m['v'] = (b4, b4 + n4)
                        if i4 == 0x134b03: m['i'] = (b4, b4 + n4)
            if 'name' in m and 'v' in m and 'i' in m: out.append(m)
    return d, out


def mesh(d, m):
    b, e = m['v']; b = skip(d, b, e); v = np.frombuffer(d[e - (e - b) // 36 * 36:e], dtype=VERTEX)
    b, e = m['i']; b = skip(d, b, e); i = np.frombuffer(d[b:b + (e - b) // 2 * 2], dtype='<u2'); return v, i[:len(i) // 3 * 3]


def body(path, car):
    d, all_ = models(path); cut = max(len(m['name']) for m in all_); P, N, K = [], [], []  # long part names are cut short in the file
    for w in PARTS:
        for pre in ('KIT00_', ''):
            L = [m for m in all_ if m['name'] == (car + '_' + pre + w + '_A')[:cut]]
            if not L: continue
            v, i = max((mesh(d, m) for m in L), key=lambda q: len(q[1]))
            if len(i): P.append(v['p'][i]); N.append(v['n'][i]); K.append(np.full(len(i), 1 if 'WINDOW' in w else 0))
            break
    return {'p': np.round(np.concatenate(P), 3).ravel().tolist(), 'n': np.round(np.concatenate(N), 2).ravel().tolist(), 'k': np.concatenate(K).tolist()}


def find(folder, *names):
    """A path below the folder, upper and lower case do not matter."""
    for n in names:
        hit = next((x for x in os.listdir(folder) if x.lower() == n.lower()), None) if os.path.isdir(folder) else None
        if not hit: return None
        folder = os.path.join(folder, hit)
    return folder


def main():
    if len(sys.argv) < 2: print(__doc__); return 1
    game = os.path.expanduser(sys.argv[1]); cars = find(game, 'CARS') or (game if os.path.basename(os.path.normpath(game)).lower() == 'cars' else None)
    if not cars: print('There is no CARS folder in', game); return 1
    ids = json.load(open(os.path.join(DATA, 'fleet.json'), encoding='utf8')); done = 0
    for c in sorted({*ids['F'], *ids['R']}):
        f = find(cars, c, 'GEOMETRY.BIN')
        if not f: print('%-12s not found' % c); continue
        try: b = body(f, c); json.dump(b, open(os.path.join(DATA, 'body_%s.json' % c), 'w'), separators=(',', ':')); done += 1; print('%-12s ok' % c)
        except Exception as e: print('%-12s failed: %s' % (c, e))
    print('Cars ready: %d. Reload the builder page.' % done); return 0 if done else 1


if __name__ == '__main__': sys.exit(main())
