#!/usr/bin/env python3
"""Lamp Builder: a local server (this computer only). python3 server.py [port] [--auto]"""
import shutil, base64, hashlib, http.server, json, os, re, socket, sys, threading, time, traceback, urllib.parse, webbrowser
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
PORT = next((int(x) for x in sys.argv[1:] if x.isdigit()), 5190); URL = 'http://127.0.0.1:%d/' % PORT
PROJ, OUT, WEB, PHOTO = (os.path.join(HERE, d) for d in ('projects', 'build', 'web', 'photos'))
if not os.path.isdir(PROJ) and os.path.isdir(os.path.join(HERE, 'examples')): shutil.copytree(os.path.join(HERE, 'examples'), PROJ)
for d in (PROJ, OUT, PHOTO): os.makedirs(d, exist_ok=True)


def busy():
    with socket.socket() as s: s.settimeout(.4); return s.connect_ex(('127.0.0.1', PORT)) == 0


VER = max(os.path.getmtime(os.path.join(HERE, f)) for f in ('server.py', 'lampcore.py', 'frames.py', 'assembly.py', 'assembly.js', 'cutglass.js', 'widget.py', 'photo.py', 'baselayout.py', 'projector.py', 'rectlens.py', 'cache.py', 'layering.py', 'ingame.py', 'ingame.js', 'fogs.json', 'extras.js', 'extras.json', 'rear.js', 'rear_shader.js', 'rear_rim.json', 'plates.py', 'glass.py', 'blades.py', 'housings.py', 'finishes.py'))


def older():
    """Is an older version of this same builder running on this port: then its pid."""
    import urllib.request
    try: v = json.load(urllib.request.urlopen(urllib.request.Request(URL + 'api/ping', b'{}'), timeout=3)).get('ver', 0)
    except Exception: return None
    if v >= VER or not os.path.isdir('/proc'): return None
    for p in filter(str.isdigit, os.listdir('/proc')):
        try: a = open('/proc/%s/cmdline' % p, 'rb').read().decode().split('\0'); cwd = os.readlink('/proc/%s/cwd' % p)
        except OSError: continue
        if int(p) != os.getpid() and len(a) > 1 and 'python' in a[0] and any(os.path.realpath(os.path.join(cwd, x)) == os.path.join(HERE, 'server.py') for x in a[1:2]): return int(p)


if __name__ == '__main__' and busy():
    old = older()
    if old:  # the builder was updated: the earlier run gives way, the drawings are kept in files
        os.kill(old, 15); [time.sleep(.1) for _ in range(40) if busy()]
    if busy():
        print('Already running:', URL)
        if '--auto' in sys.argv: webbrowser.open(URL)
        sys.exit()

import lampcore, widget, photo, baselayout, cache, layering
AERO = json.load(open(os.path.join(lampcore.DEV, 'aero.json'))); PACKS = {'sign': 'Signature', 'xray': 'X-Ray', 'claw': 'Claw', 'trident': 'Trident', 'bracket': 'Bracket', 'hexa': 'Hexa', 'apex': 'Apex', 'slash': 'Slash'}
lock = threading.Lock(); seen = [time.time()]; TYPES = {'.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.png': 'image/png', '.jpg': 'image/jpeg', '.svg': 'image/svg+xml'}
clean = lambda s: re.sub(r'[^\w\- ]+', '', str(s), flags=re.U).strip()[:48] or 'Untitled'
TITLE = {'240SX': 'Nissan 240SX', '3000GT': 'Mitsubishi 3000GT', '350Z': 'Nissan 350Z', 'A3': 'Audi A3', 'CELICA': 'Toyota Celica', 'CIVIC': 'Honda Civic', 'ECLIPSE': 'Mitsubishi Eclipse', 'ESCALADE': 'Cadillac Escalade', 'FOCUS': 'Ford Focus', 'G35': 'Infiniti G35', 'GOLF': 'VW Golf GTI', 'GTO': 'Pontiac GTO', 'IMPREZAWRX': 'Subaru Impreza WRX', 'IS300': 'Lexus IS300', 'LANCEREVO8': 'Mitsubishi Lancer Evo VIII', 'MIATA': 'Mazda MX-5 Miata', 'MUSTANGGT': 'Ford Mustang GT', 'NAVIGATOR': 'Lincoln Navigator', 'PEUGOT': 'Peugeot 206', 'RSX': 'Acura RSX', 'SENTRA': 'Nissan Sentra', 'SKYLINE': 'Nissan Skyline R34', 'SUPRA': 'Toyota Supra', 'TIBURON': 'Hyundai Tiburon', 'TT': 'Audi TT', 'RX7': 'Mazda RX-7 (a lamp inside the body)', 'RX8': 'Mazda RX-8'}


def cars(q):
    C = lampcore.cars(); return {'cars': [{'id': c, 'name': TITLE.get(c, c), 'F': c in C['F'], 'R': c in C['R'], 'zones': [{'id': k, 'side': z['end'], 'name': z['title'], 'kind': z['kind']} for k, z in lampcore.ZONES.items() if k.split('.')[0] == c]} for c in sorted({*C['F'], *C['R']}, key=lambda c: TITLE.get(c, c))], 'packs': {**PACKS, 'dop': 'Standard'}}


def lamp(q):
    s, c = q['side'], q['car']; P, W = lampcore.outline(s, c); L = lampcore.base(s, c); ds = lampcore.discs(s, c); return {'n': float(L.n), 'h': float(L.h), 'T': float(L.T), 'mm': round(W * 1000), 'outline': P.round(2).tolist(), 'discs': [[*map(float, d[0]), float(d[1])] for d in ds] if ds else None, 'inner': None if ds else lampcore.edge_ring(s, c, 6)}


def template(q):
    if q['pack'] == 'dop': z = lampcore.ZONES[q['car']]; return {'parts': z['parts'], 'opts': z['opts']}
    return {'parts': lampcore.parts_of(AERO[q['pack']][q['side']][q['car']])}


def scheme(q):
    with lock: return baselayout.make(q['side'], q['car'])


def layers(q):
    with lock: return layering.layers(q['side'], q['car'], q['parts'], q.get('opts'))


def title(c): return TITLE.get(c.split('.')[0], c) + (', ' + lampcore.ZONES[c]['title'].lower() if c in lampcore.ZONES else '')
def thumbs(q):
    if q['car'] in lampcore.ZONES: Z = lampcore.ZONES[q['car']]['Z']; return {'dop': {x: Z.get(x) or [] for x in ('g', 'eye', 'inf', 'n')}}
    return {k: {x: AERO[k][q['side']][q['car']][x] for x in ('g', 'eye', 'inf', 'n')} for k in PACKS if q['car'] in AERO[k][q['side']]}


def build(q):
    with lock: E, w = lampcore.build(q['side'], q['car'], q['parts'], q.get('opts'))
    return {'entry': E, 'warn': w}


def projects(q):
    o = []
    for f in os.listdir(PROJ):
        if f.endswith('.json'):
            p = os.path.join(PROJ, f)
            try: d = json.load(open(p, encoding='utf8')); o.append({'name': f[:-5], 'at': os.path.getmtime(p), 'lamps': sorted(k for k, v in d.get('lamps', {}).items() if v.get('parts'))})
            except Exception as e: o.append({'name': f[:-5], 'at': os.path.getmtime(p), 'lamps': [], 'bad': str(e)})
    return sorted(o, key=lambda x: -x['at'])


path = lambda n: os.path.join(PROJ, clean(n) + '.json')
def load(q): p = path(q['name']); return {**json.load(open(p, encoding='utf8')), 'at': os.path.getmtime(p)}


def save(q):
    p = path(q['name']); d = {k: v for k, v in q['data'].items() if k != 'at'}
    if os.path.exists(p) and q.get('at') and os.path.getmtime(p) > q['at'] + .001 and not q.get('force'): return {'conflict': True, 'at': os.path.getmtime(p)}  # the file was changed from outside
    if os.path.exists(p):  # earlier states are never lost
        h = os.path.join(PROJ, 'history', clean(q['name'])); os.makedirs(h, exist_ok=True); L = sorted(os.listdir(h))
        if not L or time.time() - os.path.getmtime(os.path.join(h, L[-1])) > 300: open(os.path.join(h, time.strftime('%Y-%m-%d_%H-%M-%S') + '.json'), 'w', encoding='utf8').write(open(p, encoding='utf8').read())
    t = p + '.tmp'; open(t, 'w', encoding='utf8').write(json.dumps(d, ensure_ascii=False, indent=1)); os.replace(t, p); return {'at': os.path.getmtime(p), 'name': clean(q['name'])}


def stamp(q): p = path(q['name']); return {'at': os.path.getmtime(p) if os.path.exists(p) else 0}
def rename(q):
    A, B = path(q['name']), path(q['to'])
    if os.path.exists(B): raise ValueError('There is already a set with this name')
    os.replace(A, B); return {'name': clean(q['to']), 'at': os.path.getmtime(B)}


def photo_put(q):
    im = photo.load(q['image']); im.thumbnail((2200, 2200)); n = time.strftime('photo_%Y%m%d_%H%M%S') + '_%03d.jpg' % (time.time() % 1 * 1000); im.save(os.path.join(PHOTO, n), quality=92); return {'file': n, 'w': im.width, 'h': im.height}
def picture(n): from PIL import Image; return Image.open(os.path.join(PHOTO, os.path.basename(n))).convert('RGB')
def photo_flat(q): return {'image': photo.straight(picture(q['file']), q['corners'], q['side'], q['car'])}
def photo_find(q): return {'parts': photo.find(q['side'], q['car'], picture(q['file']), q['corners'], float(q.get('sens', .5)), q.get('want', ['tube', 'lens']))}
def edge(q): return {'ring': lampcore.edge_ring(q['side'], q['car'], q['m'])}
def snapshot(q): d = os.path.join(PROJ, 'previews'); os.makedirs(d, exist_ok=True); open(os.path.join(d, clean(q['name']) + '.jpg'), 'wb').write(base64.b64decode(q['image'].split(',', 1)[1])); return {'ok': True}  # picture of the last view
def transfer(q): return {'parts': lampcore.move(q['parts'], q['src'], q['dst'])}


def code(n):
    """"""
    short = lambda n: 'my%s' % re.sub(r'\W', '', base64.b32encode(n.encode()).decode().lower())[:10]
    same = sorted((f[:-5] for f in os.listdir(PROJ) if f.endswith('.json') and short(f[:-5]) == short(n)), key=lambda x: (len(x), x))
    return short(n) if same[:1] == [n] else 'my' + hashlib.sha1(n.encode()).hexdigest()[:10]


def game(q):
    """Build the widget: one file with all the ticked sets."""
    mine, names, warn = {}, {}, []; live = None; now = q.get('current')
    for i, n in enumerate(q['names']):
        d = load({'name': n}); k = code(clean(n)); Z = {'F': {}, 'R': {}}
        T = [(*key.split(':'), v['parts'], v.get('opts')) for key, v in d.get('lamps', {}).items() if v.get('parts')]
        with lock: R = cache.many(T)
        for (s, c, *_), (E, w) in zip(T, R):
            Z[s][c] = E; warn += [n + ' / ' + title(c) + ': ' + x['text'] for x in w]
        if Z['F'] or Z['R']: mine[k] = Z; names[k] = n
        if n == now and k in mine: live = {'id': k, 'front': [c for c in sorted(Z['F']) if '.' not in c], 'rear': [c for c in sorted(Z['R']) if '.' not in c], 'cars': sorted(c for c in {*Z['F'], *Z['R']} if '.' not in c), 'stamp': str(q.get('stamp') or int(time.time()))}
    if not mine: raise ValueError('There are no lamps in the set yet')
    h = widget.game(mine, names, live, int(time.time() // 60) % 100000); p = os.path.join(OUT, 'neon-optics-my-lamps.html'); t = p + '.tmp'; open(t, 'w', encoding='utf8').write(h); os.replace(t, p)
    return {'file': p, 'kb': len(h.encode()) // 1024, 'packs': names, 'warn': warn}


def folder(q): import subprocess; d = {'build': OUT, 'projects': PROJ}[q.get('what', 'build')]; os.startfile(d) if os.name == 'nt' else subprocess.Popen(['open' if sys.platform == 'darwin' else 'xdg-open', d], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); return {'ok': True}
def ping(q): return {'ok': True, 'ver': VER}


API = {f.__name__: f for f in (cars, lamp, template, scheme, layers, thumbs, build, projects, load, save, stamp, rename, photo_put, photo_flat, photo_find, edge, snapshot, transfer, game, folder, ping)}; ENG = [0, b'']


class Page(http.server.BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'
    def log_message(s, *x): pass
    def send(s, code, body, kind='application/json'):
        b = body if isinstance(body, bytes) else json.dumps(body, ensure_ascii=False).encode(); s.send_response(code); s.send_header('Content-Type', kind + ('; charset=utf-8' if 'image' not in kind else '')); s.send_header('Content-Length', str(len(b))); s.send_header('Cache-Control', 'no-store'); s.end_headers()
        try: s.wfile.write(b)
        except (BrokenPipeError, ConnectionResetError): pass
    def ok(s): return s.headers.get('Host', '') in ('127.0.0.1:%d' % PORT, 'localhost:%d' % PORT) and s.headers.get('Origin', 'http://' + s.headers.get('Host', '')) == 'http://' + s.headers.get('Host', '')  # other sites cannot reach this
    def do_GET(s):
        seen[0] = time.time(); u = urllib.parse.unquote(urllib.parse.urlparse(s.path).path)
        if not s.ok(): return s.send(403, {'error': 'no'})
        if u == '/engine':
            m = max(os.path.getmtime(f) for f in (widget.SRC, widget.__file__, *(os.path.join(HERE, x) for x in ('ingame.py', 'ingame.js', 'extras.js', 'extras.json', 'rear.js', 'rear_shader.js', 'rear_rim.json', 'fogs.json', 'plates.py', 'glass.py', 'projector.py', 'rectlens.py', 'assembly.js', 'blades.py', 'finishes.py'))))
            if ENG[0] != m: ENG[:] = [m, widget.engine().encode()]
            return s.send(200, ENG[1], 'text/html')
        if u.startswith('/api/body/'): c = u[10:]; f = next((f for f in (os.path.join(lampcore.DEV, k + '_%s.json' % c) for k in ('kuz', 'body')) if os.path.exists(f)), ''); ok = c in TITLE and bool(f); return s.send(200 if ok else 404, open(f, 'rb').read() if ok else {'error': 'no car body'})
        root, name = (PHOTO, u[8:]) if u.startswith('/photos/') else (WEB, u[5:]) if u.startswith('/web/') else (WEB, 'index.html' if u == '/' else '')
        f = os.path.join(root, os.path.basename(name)); return s.send(200, open(f, 'rb').read(), TYPES.get(os.path.splitext(f)[1], 'application/octet-stream')) if name and os.path.isfile(f) else s.send(404, {'error': 'no such file'})
    def do_POST(s):
        seen[0] = time.time(); n = int(s.headers.get('Content-Length', 0)); raw = s.rfile.read(n) if n < 60e6 else b''
        if not s.ok(): return s.send(403, {'error': 'no'})
        try: s.send(200, API[s.path[5:]](json.loads(raw or b'{}')))
        except Exception as e: traceback.print_exc(); s.send(400, {'error': str(e) if isinstance(e, ValueError) else '%s: %s' % (type(e).__name__, e)})


def idle(srv):  # page closed for half an hour - the server stops by itself
    while time.time() - seen[0] < 1800: time.sleep(30)
    srv.shutdown()


if __name__ == '__main__':
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', PORT), Page); print('Lamp Builder:', URL, flush=True)
    if '--auto' in sys.argv: threading.Thread(target=idle, args=(srv,), daemon=True).start(); threading.Timer(.4, webbrowser.open, (URL,)).start()
    try: srv.serve_forever()
    except KeyboardInterrupt: pass
