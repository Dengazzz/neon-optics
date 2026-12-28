""""""
import hashlib, json, multiprocessing, os
from concurrent.futures import ProcessPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__)); DIR = os.path.join(HERE, 'cache')
CODE = hashlib.sha1(b''.join(open(os.path.join(HERE, f), 'rb').read() for f in ('lampcore.py', 'frames.py', 'assembly.py', 'projector.py', 'blades.py', 'housings.py', 'rectlens.py', 'finishes.py', 'extras.json'))).hexdigest()


def name(t): return os.path.join(DIR, hashlib.sha1((CODE + json.dumps(t, sort_keys=True, ensure_ascii=False)).encode()).hexdigest() + '.json')


def one(t):
    import lampcore
    E, w = lampcore.build(*t); r = json.loads(json.dumps([E, w])); p = name(t); q = p + '.%d.tmp' % os.getpid(); open(q, 'w', encoding='utf8').write(json.dumps(r, separators=(',', ':'), ensure_ascii=False)); os.replace(q, p); return r


def many(T):
    """"""
    os.makedirs(DIR, exist_ok=True); out = [None] * len(T); miss = []
    for i, t in enumerate(T):
        try: out[i] = json.load(open(name(t), encoding='utf8')); os.utime(name(t))
        except (OSError, ValueError): miss.append(i)
    if len(miss) > 6:
        with ProcessPoolExecutor(max(2, min(6, (os.cpu_count() or 4) // 2)), mp_context=multiprocessing.get_context('spawn')) as e: R = list(e.map(one, [T[i] for i in miss], chunksize=2))
    else: R = [one(T[i]) for i in miss]
    for i, r in zip(miss, R): out[i] = r
    return out
