"""The widget for the builder and for the game: takes the latest Neon Optics and adds your own lamps."""
import base64, json, os, re, zlib, shutil, struct, subprocess, tempfile, zipfile
from lampcore import DEV
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(DEV, 'neon-optics-base.html')
import projector, ingame, plates, glass


def swap(s, old, new, n=1):
    assert s.count(old) == n, (s.count(old), old[:90]); return s.replace(old, new)



def keys(s):
    """"""
    s = swap(s, "  const broke = (e) => say(", """  const HOT = { style: ['Alt+L', 'choose lamps'], place: ['Alt+P', 'move and fit them'], day: ['Alt+G', 'running lights only'], drl: ['Alt+H', '3D lamps on / off'], strobe: ['Alt+J', 'strobes on / off'] };
  const hot = (id) => (api.hotkeys ? api.hotkeys[id] || '' : HOT[id][0]);
  let hintUntil = 0;
  function startHint() {
    if (!hintUntil) hintUntil = performance.now() + 15000;
    const L = Object.keys(HOT).filter((id) => hot(id) && (id !== 'strobe' || cfg.strobe !== 'off')).map((id) => hot(id) + ': ' + HOT[id][1]);
    say('running.' + (remote ? '' : L.length ? '\\n' + L.join('\\n') : ' Its keys are off, turn them on in Settings, Shortcuts.'), (hintUntil - performance.now()) / 1000);
  }
  const broke = (e) => say(""")
    a = s.index("          say((saved ? 'running. '"); b = s.index('\n', a); s = s[:a] + '          startHint();' + s[b:]
    s = swap(s, "  api.on('layout', (l) => { remote = Boolean(l && l.remote); });", "  api.on('layout', (l) => { remote = Boolean(l && l.remote); });\n  api.on('hotkeys', () => { if (hintUntil > performance.now() && !statusBox.hidden) startHint(); });")
    s = swap(s, '<div id="status" style="', '<div id="status" style="white-space:pre-line;')
    s = swap(s, "Alt+L opens the menu with all packs, separately", "The menu with all packs (Alt+L, or your own key under Shortcuts) picks them separately")
    s = swap(s, "Alt+G switches it while driving.", "Alt+G, or your own key under Shortcuts, switches it while driving.")
    return swap(s, "Also in the packs menu (Alt+L). Place: Alt+P, then the first button.", "Also in the packs menu (Alt+L). Place: Alt+P, then the first button. Your own keys: Shortcuts.")



AXLES = {"PEUGOT": [1.185, -1.308], "FOCUS": [1.18, -1.44], "COROLLA": [1.35, -1.05], "240SX": [1.39, -1.0488], "MIATA": [1.03, -1.26], "CIVIC": [1.3658, -1.2683], "PEUGOT106": [1.19, -1.185], "CORSA": [1.1463, -1.3415], "HUMMER": [1.521, -1.5854], "NAVIGATOR": [1.6341, -1.3903], "ESCALADE": [1.6829, -1.2683], "TIBURON": [1.23, -1.3], "SENTRA": [1.32, -1.22], "CELICA": [1.265, -1.35], "IS300": [1.5122, -1.2439], "SUPRA": [1.3011, -1.2525], "GOLF": [1.1704, -1.3507], "A3": [1.17, -1.41], "RSX": [1.28, -1.29], "ECLIPSE": [1.2194, -1.264], "TT": [1.085, -1.34], "RX8": [1.385, -1.31], "350Z": [1.3658, -1.295], "G35": [1.5, -1.3659], "3000GT": [1.24, -1.235], "GTO": [1.439, -1.35], "MUSTANGGT": [1.445, -1.26], "SKYLINE": [1.3414, -1.32], "LANCEREVO8": [1.365, -1.23], "RX7": [1.24, -1.21], "IMPREZAWRX": [1.2725, -1.2558]}


def patched():
    s = open(SRC, encoding="utf8").read()
    # own sets next to the ready ones
    s = swap(s, "  Object.assign(PLAN, AERO);\n", "  Object.assign(PLAN, AERO);\n  const MINE = /*MINE*/{}/*MINE*/, MINE_NAMES = /*NAMES*/{}/*NAMES*/, LIVE = /*LIVE*/null/*LIVE*/;\n  Object.assign(PLAN, MINE);\n")
    s = swap(s, '"slash": "Slash"};', '"slash": "Slash", ...MINE_NAMES};')
    s = swap(s, "return 'sign'; return PLAN[x] && !planOf(x, rear) ? 'neon' : x; };", "return 'sign'; return PLAN[x] && !planOf(x, rear) ? (MINE[x] && planOf('sign', rear) ? 'sign' : 'neon') : x; };")
    s = swap(s, "planOf('sign', true) || {}).open) return 'sign';", "planOf('sign', true) || {}).open) return 'sign'; if (LIVE && !rear && carId && LIVE.cars.includes(carName()) && api.getKV('live.' + carId) !== LIVE.stamp) { api.setKV('live.' + carId, LIVE.stamp); if (LIVE.front.includes(carName())) api.setKV(styleKey(), LIVE.id); if (LIVE.rear.includes(carName())) api.setKV('lampstyleR.' + carId, LIVE.id); return styleFor(rear); }")
    # menu section "My lamps"
    s = swap(s, '<button type="button" data-part="new">Aggressive</button>', '<button type="button" data-part="mine" id="packMine" hidden>My lamps</button><button type="button" data-part="new">Aggressive</button>')
    s = swap(s, "filter((id) => Boolean(NEW_NAMES[id]) === (packs.part === 'new'))", "filter((id) => packs.part === 'mine' ? MINE[id] && (planOf(id, rear) || packs.end === 'both' && planOf(id, true)) : !MINE[id] && Boolean(NEW_NAMES[id]) === (packs.part === 'new'))")
    s = swap(s, "packs.part = NEW_NAMES[styleNow()] ? 'new' : 'tubes';", "$('packMine').hidden = !Object.keys(MINE).length; packs.part = MINE[styleNow()] || MINE[styleFor(true)] ? 'mine' : NEW_NAMES[styleNow()] ? 'new' : 'tubes';")
    # level materials, inlays, role and depth of the lenses, look of the tubes
    s = swap(s, "const kT = clamp(model.tube / 100, .4, 1.8)", "const MAT = [M.aGloss, M.aStep, M.aColl, M.aInlay, M.aEdge, M.aFloor, M.aRib], ZM = Z.m || [0, 1, 2, 5]; const kT = clamp(model.tube / 100, .4, 1.8)")
    s = swap(s, "for (const r of Z.v) { const o", "for (const [vi, r] of Z.v.entries()) { const o")
    s = swap(s, "4.4, M.aInlay); }", "4.4, MAT[Z.vm ? Z.vm[vi] : 3]); }")
    s = swap(s, "plate(r, D[0], M.aGloss,", "plate(r, D[0], MAT[ZM[0]],"); s = swap(s, "plate(r, D[1], M.aStep,", "plate(r, D[1], MAT[ZM[1]],"); s = swap(s, "plate(r, D[2], M.aColl,", "plate(r, D[2], MAT[ZM[2]],")
    s = swap(s, "36, M.aFloor);", "36, MAT[ZM[3]]);")
    s = swap(s, "for (const [l, w00, w11, kind, s0, s1, d1, cut] of Z.g) {", "for (const [l, w00, w11, kind, s0, s1, d1, cut, look = 0, sweep = null] of Z.g) {")
    s = swap(s, "Math.max(0, pn[e][1]))), r.s, z > 8", "Math.max(0, pn[e][1]))), r.s + look * 2, z > 8"); s = swap(s, "side(t[0] * o, t[1] * o), r.s, z > 8", "side(t[0] * o, t[1] * o), r.s + look * 2, z > 8")
    s = swap(s, "c = at(c2, base - 13 * u), ang", "zE = (Z.ez ? Z.ez[i] : 0) + 13, c = at(c2, base - zE * u), ang"); s = swap(s, "t: base - 13 * u, c, outer", "t: base - zE * u, c, outer")
    s = swap(s, "kind = last === 0 ? M.bi : i === last ? M.low : M.high;", "kind = Z.er && Z.er[i] ? [0, M.low, M.high, M.bi][Z.er[i]] : last === 0 ? M.bi : i === last ? M.low : M.high;")
    s = swap(s, "Math.max(g0 - g1, .0015), -.12, .12)", "Math.max(g0 - g1, .0015), -ST9, ST9)"); s = swap(s, "    const hit = solid ? (q) =>", "    const ST9 = f.k < .09 ? .02 / f.k : .12, hit = solid ? (q) =>"); s = swap(s, ": Math.min(flatT(q) - drop, over(q))) - 9 * u - d * u;", ": Math.min(flatT(q) - drop, over(q))) - (f.k < .09 ? 4 : 9) * u - d * u;")
    s = swap(s, "    return { spots, map, T };\n", "    if (!spots.length) spots.push(P3([Z.n / 2, (Z.h || 40) / 2], 400)); // an empty housing without a single tube\n    return { spots, map, T };\n")

    b9 = open(os.path.join(HERE, 'assembly.js'), encoding='utf8').read(); b9 = b9[b9.index("      // a lens with a cut brow"):]; b9 = b9[:b9.index("return l; };\n") + 13]
    s = swap(s, "const M = { gloss: 0,", b9 + open(os.path.join(HERE, 'cutglass.js'), encoding='utf8').read() + "const M = { gloss: 0,")
    s = swap(s, "for (const [x, y, R0] of Z.inf) {\n", "for (const [i9, [x, y, R0, ...k9]] of Z.inf.entries()) {\n")
    s = swap(s, "base = discs ? T(c2) : floor([x, y], R), c = at(c2, base - (discs", "w9 = discs ? null : leaning(T, Q, x, y, R, RE && Z.il ? Z.il[i9] : 0), v9 = g.v.length, base = discs ? T(c2) : w9.base, c = at(c2, base - (discs")
    s = swap(s, "tn = [a1, b1];\n      g.lathe(c, X, [[Ru * 1.04, (D1 ? -4.4 : -30) * u]", "tn = [a1, b1], l9 = shaped({ x, y, R, Rb: R * 1.04 }, k9.length ? k9 : null, R0, R0 * 1.04), turn9 = (pf, m, uv) => l9.cut ? cutLathe(g, l9, c, X, a1, b1, pf, m, u, uv) : g.lathe(c, X, pf, m, 144, false, uv, tn);\n      turn9([[Ru * 1.04, (D1 ? -4.4 : RE ? -RS.back : -30) * u]")
    s = swap(s, "[Ru * .945, -.4 * u]], M.aEdge, 144, false, 1, tn);\n      g.lathe(c, X, [[Ru * .945, -.4 * u]", "[Ru * .945, -.4 * u]], M.aEdge, 1);\n      turn9([[Ru * .945, -.4 * u]")
    s = swap(s, "[Ru * .845, -1.6 * u]], M.gR, 144, false, 1 / Ru, tn);\n      g.lathe(c, X, [[Ru * .85, -1.5 * u], [0, -1.5 * u]], M.aInf, 144, true, 1 / (Ru * .85), tn);", '''[Ru * .845, -1.6 * u]], M.gR, 1 / Ru);
      if (!l9.cut) g.lathe(c, X, [[Ru * .85, -1.5 * u], [0, -1.5 * u]], M.aInf, 144, true, 1 / (Ru * .85), tn);
      else { // the cut is told to the shader through whole steps of uv: angle in degrees, distance in hundredths
        const iA = (Math.round(l9.cut.a * 180 / Math.PI) % 360 + 360) % 360, iH = Math.max(1, Math.round((l9.cut.h / R - .15) / .85 * 100)), c3 = along(c, X, -1.5 * u), mid = g.add(c3, X, 4 * iA, 4 * iH, M.aInf), E9 = Array.from({ length: 145 }, (_, i) => { const w = l9.at(R * .85, i * Math.PI / 72); return g.add(along(along(c3, a1, w[0] * u), b1, w[1] * u), X, 4 * iA + w[0] / (R * .85), 4 * iH + w[1] / (R * .85), M.aInf); }); for (let i = 0; i < 144; i++) g.i.push(mid, E9[i], E9[i + 1]); }
      if (w9 && (w9.sx || w9.sy)) for (let k = v9; k < g.v.length; k += 10) { // the whole tunnel leans along the glass: its outline in plan stays the same
        const q = g.v.slice(k, k + 3), h9 = (w9.sx * (dot(q, A) - c2[0]) + w9.sy * (dot(q, B) - c2[1])) / u, m = g.v.slice(k + 3, k + 6), nf = dot(m, F), n2 = unitVector(along(along(m, A, -w9.sx / u * nf), B, -w9.sy / u * nf)); for (let e = 0; e < 3; e++) { g.v[k + e] = q[e] + F[e] * h9; g.v[k + 3 + e] = n2[e]; } }''')
    s = swap(s, "Ru * .85 * Math.sin(k * Math.PI / 2)), F, .02));\n    }\n    if (Z.rev)", "Ru * .85 * Math.sin(k * Math.PI / 2)), F, .02 + (w9 ? (w9.sx * Math.cos(k * Math.PI / 2) + w9.sy * Math.sin(k * Math.PI / 2)) * R * .85 : 0)));\n    }\n    if (Z.rev)")
    s = swap(s, "outer: Array.from({ length: 24 }, (_, k) => [c2[0] + Ru * Math.cos(k * Math.PI / 12), c2[1] + Ru * Math.sin(k * Math.PI / 12)]) }); map.push(['R', null, [Array.from({ length: 41 }, (_, k) => [x + R * .9 * Math.cos(k * Math.PI / 20), y + R * .9 * Math.sin(k * Math.PI / 20)])", "outer: Array.from({ length: 24 }, (_, k) => { const w = l9.at(R, k * Math.PI / 12); return [c2[0] + w[0] * u, c2[1] + w[1] * u]; }) }); map.push(['R', null, [Array.from({ length: 41 }, (_, k) => l9.rim(R * .9, k * Math.PI / 20))")
    a9 = s.index("  if(m==50){ // endless tunnel"); b9 = s.index("return;}", a9); t9 = s[a9:b9]
    t9 = t9.replace("vUv", "q0").replace("\n   float a=atan(q0.y,q0.x)", "\n   vec2 k0=floor((vUv+2.)/4.),q0=vUv-4.*k0,n0=vec2(cos(radians(k0.x)),sin(radians(k0.x)));float h0=k0.y*.01;\n   float a=atan(q0.y,q0.x)", 1).replace("float r=length(q),w", "float r=length(q);if(h0>0.){float e0=dot(q,n0)-(h0-.035)*sc,d0=r-.965*sc,k1=.10*sc,j0=max(k1-abs(e0-d0),0.)/k1;r=.965*sc+max(e0,d0)+j0*j0*k1*.25;}float w", 1)
    assert "h0>0." in t9 and "n0=vec2" in t9; s = s[:a9] + t9 + s[b9:]
    s = swap(s, "const P9 = Z.inf.flatMap(", "const P9 = (Z.inf.length ? Z.inf : Z.dc).flatMap(")
    # rotation of the badge and the reverse light, direction of the turn signal
    s = swap(s, "[x, y, w, h2] = Z.badge, rect = (k) => [[-1, -1], [1, -1], [1, 1], [-1, 1]].map(([a, b]) => Q([x + a * (w + k), y + b * (h2 + k)]))", "[x, y, w, h2, turn = 0] = Z.badge, rect = (k) => [[-1, -1], [1, -1], [1, 1], [-1, 1]].map(([a, b]) => { const p = a * (w + k), q = b * (h2 + k); return Q([x + p * Math.cos(turn) - q * Math.sin(turn), y + p * Math.sin(turn) + q * Math.cos(turn)]); })")
    s = swap(s, "const [x, y, w, h2] = Z.rev, k = clamp(Math.round(w / h2 * 1.1), 2, 6)", "const [x, y, w, h2, turn = 0] = Z.rev, spin = ([a, b]) => [x + (a - x) * Math.cos(turn) - (b - y) * Math.sin(turn), y + (a - x) * Math.sin(turn) + (b - y) * Math.cos(turn)], k = clamp(Math.round(w / h2 * 1.1), 2, 6)")
    s = swap(s, "[a + s * .5, y + h2]], c = [a + w1 / 2, y], IN", "[a + s * .5, y + h2]].map(spin), c = spin([a + w1 / 2, y]), IN")
    s = swap(s, "return { p, w, c, s: s0 + (s1 - s0) * run[i] / len }; });", "const sx = sweep ? Math.abs(2 * clamp((p[0] - sweep[0]) / Math.max(1, sweep[1] - sweep[0]), 0, 1) - 1) : 0; return { p, w, c, s: sweep ? (sweep[2] === 1 ? sx : 1 - sx) : s0 + (s1 - s0) * run[i] / len }; });")
    # shader: 0 - milky neon, 1 - clear glass tube with a thin thread, 2 - cut crystal
    s = swap(s, "s=m==48?fract(atan(vUv.y,vUv.x)/6.2832+.25):vUv.x;vec3 tn=uColor;", "look=m==48?0.:floor(vUv.x*.5+.001),s=m==48?fract(atan(vUv.y,vUv.x)/6.2832+.25):vUv.x-look*2.;vec3 tn=uColor;\n   if(look>1.5){float q=(p.x+p.y)/2.4,kw=keep(fwidth(q));vec2 e=vec2(fract(q)-.5,fract((p.x-p.y)/2.4)-.5);n=normalize(n+uAx*vec3(e*vec2(1.,1.)*1.1*kw,0.));f=max(dot(n,v),0.);}")
    s = swap(s, "core=1.-smoothstep(.30-w,.42+w,y),edge=smoothstep(.70-w,.90+w,y);", "core=look>.5&&look<1.5?1.-smoothstep(.11-w,.20+w,y):look>1.5?.45*(1.-smoothstep(.2,.8,y)):1.-smoothstep(.30-w,.42+w,y),edge=smoothstep(.70-w,.90+w,y);")
    s = swap(s, "float body=side>.5?.42*exp(-(ya-1.)*2.2):mix(mix(.62,1.75,core),.26,edge);", "float body=side>.5?.42*exp(-(ya-1.)*2.2):mix(mix(.62,1.75,core),.26,edge);\n   if(look>.5&&look<1.5&&side<.5){float wall=smoothstep(.62,.86,y)*(1.-smoothstep(.93,1.02,y));body=mix(.16+.30*(1.-smoothstep(.15,.7,y)),2.3,core)+.34*wall;off=off*1.25+env(reflect(-v,n),.02)*(.16+.5*wall)+vec3(.012,.014,.018)*wall;}\n   if(look>1.5&&side<.5){vec3 h=env(reflect(-v,n),.02);body=.42+1.5*pow(max(dot(n,normalize(v+vec3(0.,0.,.25))),0.),14.);off=off*1.2+h*.22;}")


    s = swap(s, "const NUDGE = [.011, 0, -.0438];", """const NUDGE = [0, 0, 0], AXLES = @AXLES@;
  const ride = { f: 0, r: 0 };
  listen('car-info', (m) => { // the Stance mod lowers the body, front and rear, in millimetres; sent on every change
    const t = (m && m.stance) || {}, mm = (x) => (t.on ? clamp(Number(x) || 0, -80, 80) / 1000 : 0);
    ride.f = mm(t.frontHeight); ride.r = mm(t.rearHeight);
  });
  function seated(v) { // the body stands on the wheels: lowered or raised, it moves and tilts, the game's matrix does not
    if (!ride.f && !ride.r) return v;
    const W = v.carWorld.slice(), [xf, xr] = AXLES[carName()] || [1.3, -1.3], k = (ride.f - ride.r) / (xf - xr), h = ride.r - k * xr, up = W.slice(8, 11), fw = W.slice(0, 3), l = Math.hypot(1, k);
    for (let i = 0; i < 3; i++) { W[12 + i] += up[i] * h; W[i] = (fw[i] + up[i] * k) / l; W[8 + i] = (up[i] - fw[i] * k) / l; }
    return { ...v, carWorld: W };
  }""".replace('@AXLES@', json.dumps(AXLES)))
    s = swap(s, "    let d = null, kept = {};\n", "    if (own) m = null; let d = null, kept = {}; // known cars never need old marks\n")
    s = swap(s, "else { try { d = JSON.parse(api.getKV('lampshift') || 'null'); } catch { d = null; } }", "else if (!own) { try { d = JSON.parse(api.getKV('lampshift') || 'null'); } catch { d = null; } }")

    s = swap(s, "for (const x of ['rear', 'sign']) if (k && k[x]) kept[x] = k[x];", "for (const x of ['rear', 'sign']) if (k && k[x]) kept[x] = { ...k[x], ...(k.seat === 2 ? {} : MOVES) }; if (!k || k.seat !== 2) for (const x of Object.keys(MOVES)) delete kept[x];")
    s = swap(s, "noted(JSON.stringify({ size, tube, eye, up,", "noted(JSON.stringify({ seat: 2, size, tube, eye, up,")
    s = swap(s, "    lastView = v;\n", "    v = seated(v);\n    lastView = v;\n")

    s = swap(s, "right: lv[1] }; // null = the car's normal headlights", "right: lv[1] }; // null = the car's normal headlights\n    const ours = cfg.stockGlow !== true && cfg.drl && drlOn && shown && G && !(setup.open && setup.mode === 'mark'), low = () => .05; if (ours) head = { mode: 'stock', color: beam.color, left: low(lv[0]), right: low(lv[1]) };")

    s = swap(s, "restLight(); if (cfg.beam !== 'game' && mode === 0) beam.was = 0; return; }", "restLight(); if (cfg.beam !== 'game' && mode === 0 && !dayOnly) beam.was = 0; return; }")
    s = swap(s, "left: s.L ? 3 : 0, right: s.R ? 3 : 0,", "left: s.L ? (ours ? .05 : 3) : 0, right: s.R ? (ours ? .05 : 3) : 0,")
    s = swap(s, "shownRear && G && !setup.open ? { brake", "shownRear && G && !(setup.open && setup.mode === 'mark') ? { brake")
    s = swap(s, "? { brake: 'off', ...(shownRear.bare", "? { color: [1, 1, 1], brake: 'off', ...(shownRear.bare")
    # the edge of the lens bowl hides under the plate instead of poking through it as a thin arc
    s = swap(s, "return P3([x + r * Math.cos(a), y + r * Math.sin(a)], 9.2); }", "return P3([x + r * Math.cos(a), y + r * Math.sin(a)], 10.6); }")
    # chamfers turned away from the eye do not shine: otherwise a dotted line runs along the edges
    s = swap(s, "int m=int(vM+.5);vec3 v=normalize(uEye-vP),n=normalize(vN);if(dot(n,v)<0.)n=-n;", "int m=int(vM+.5);vec3 v=normalize(uEye-vP),n=normalize(vN);float turned=m==40||m==41?smoothstep(.04,.30,dot(n,v)):1.;if(dot(n,v)<0.)n=-n;")
    s = swap(s, " // a curved or patterned surface inside one pixel gets rougher instead of glittering\n", " f0*=turned;rough=mix(1.,rough,turned);occ*=mix(.1,1.,turned);add*=turned;\n // a curved or patterned surface inside one pixel gets rougher instead of glittering\n")


    s = swap(s, "tailJson = 'null';", "tailJson = 'null', headAt = 0, tailAt = 0; const AGAIN = 700; // ms: the site may forget our looks, so they are repeated")
    s = swap(s, "if (json === headJson) return;", "if (json === headJson && (!head || performance.now() - headAt < AGAIN)) return; headAt = performance.now();")
    s = swap(s, "if (tj !== tailJson) { tailJson = tj;", "if (tj !== tailJson || tail && performance.now() - tailAt > AGAIN) { tailJson = tj; tailAt = performance.now();")

    s = swap(s, "const mute = { on: false, at: 0, off: false };", "const mute = { on: false, at: 0, sent: 0, odd: 0, off: false };")
    s = swap(s, "if (mute.on && !active && now - mute.at < 350) mute.off = true;", "if (mute.on && !active) { mute.odd = now - mute.at < 350 ? mute.odd + 1 : 0; if (mute.odd > 2) mute.off = true; }")
    s = swap(s, "&& Boolean(shown && shownRear && G) && cfg.drl && drlOn && !setup.open;", "&& Boolean(shown && shownRear && G) && cfg.drl && drlOn && !(setup.open && setup.mode === 'mark');")
    s = swap(s, "    if (want === mute.on) return;\n    mute.on = want; mute.at = now;", "    if (want === mute.on && (!want || now - mute.sent < AGAIN)) return;\n    if (want !== mute.on) mute.at = now; mute.on = want; mute.sent = now;")
    s = keys(s)
    s = assembled(s)
    s = detail(s)
    s = projector.lens(s, swap); s = plates.parts(s, swap); s = glass.glass(s, swap); s = plates.rear(s, swap, pack, UNPACK); s = rear_parts(s)
    import finishes, blades, rectlens; s = rectlens.apply(blades.apply(finishes.apply(s, swap), swap), swap)
    return drivein(offline(ingame.ingame(quick(s), swap, UNPACK)))


def rear_parts(s):
    """"""
    s = swap(s, "    if (Z.rev) { const [x, y, w, h2, turn = 0] = Z.rev,", "    for (const RV of Z.revs || (Z.rev ? [Z.rev] : [])) { const [x, y, w, h2, turn = 0, rvd = 0, rvn = 0, rvs = 1] = RV,")
    s = swap(s, "k = clamp(Math.round(w / h2 * 1.1), 2, 6), w1 = (2 * w - (k - 1)) / k, s = h2 * .7;", "k = rvn || clamp(Math.round(w / h2 * 1.1), 2, 6), w1 = (2 * w - (k - 1)) / k, s = clamp(h2 * .7 * rvs, -w1 * 1.6, w1 * 1.6);")
    s = swap(s, "rz = (Z.re && Z.re.rv) || 7,", "rz = rvd || (Z.re && Z.re.rv) || 7,")
    was = "if(uGlow[i].w>1.5)on=max(on,.6*step(.01,uEyes));"; assert s.count(was) == 2; s = s.replace(was, "if(uGlow[i].w>2.5)on=min(1.3,uGlow[i].w<3.5?uDrl:uGlow[i].w<4.5?uAmber:uRev);else " + was)
    s = swap(s, "if(uGlow[li].w>1.5)dem=step(.01,uEyes);}on=max(on,dem*.55);", "if(uGlow[li].w>2.5)on=min(2.,uGlow[li].w<3.5?uDrl:uGlow[li].w<4.5?uAmber:uRev);else if(uGlow[li].w>1.5)dem=step(.01,uEyes);}on=max(on,dem*.55);")
    return swap(s, "flash ? 0 : c[3]]", "flash && c[3] < 3 ? 0 : c[3]]")


def assembled(s):
    """A lamp of separate parts (Z.re), own light colour inside a lens (Z.ec), reflection on the inner side of the glass (Z.gl)."""
    s = swap(s, "Q, T, u, hit, rear, eyes, block, model, glass, scale, shift3 }) {", "Q, T, u, hit, over = hit, rear, eyes, block, model, glass, scale, shift3 }) {"); s = swap(s, "aeroLamp({ g, Z, A, B, F, at, Q, T, u, hit, rear", "aeroLamp({ g, Z, A, B, F, at, Q, T, u, hit, over, rear")
    s = swap(s, "    for (const [vi, r] of Z.v.entries()) { const o", open(os.path.join(HERE, 'assembly.js'), encoding='utf8').read() + "    if (!RE) for (const [vi, r] of Z.v.entries()) { const o")
    for k in '012': s = swap(s, "for (const r of Z.p[%s]) plate(" % k, "if (!RE) for (const r of Z.p[%s]) plate(" % k)
    s = swap(s, "[x1, y1], [x0, y1]])], 36, MAT[ZM[3]]);", "[x1, y1], [x0, y1]])], RE ? RS.back : 36, MAT[ZM[3]]);")
    s = swap(s, "if (!bare) sweep(rimPath.filter(", "if (!bare && !(Z && Z.re)) sweep(rimPath.filter(")  # the housing wall at the edge is covered by the mask itself
    # light guide: a solid bar with its own dark holder and legs instead of an endless wall
    s = swap(s, "for (const [l, w00, w11, kind, s0, s1, d1, cut, look = 0, sweep = null] of Z.g) {", "for (const [gi, [l, w00, w11, kind, s0, s1, d1, cut, look = 0, sweep = null, raw = 0, bz = null]] of Z.g.entries()) {")
    # exact line (soft or hard corners are already worked out) and its own depth at each point
    s = swap(s, " : s0 + (s1 - s0) * run[i] / len }; });", " : s0 + (s1 - s0) * run[i] / len, z: bz ? bz[i] || 0 : 0 }; });")
    s = swap(s, "c: o, s: a.s + (b.s - a.s) * t }", "c: o, s: a.s + (b.s - a.s) * t, z: a.z + (b.z - a.z) * t }")
    s = swap(s, "pt = (r, k, z) => P3([r.p[0] + r.c[0] * r.w * k, r.p[1] + r.c[1] * r.w * k], z)", "pt = (r, k, z) => P3([r.p[0] + r.c[0] * r.w * k, r.p[1] + r.c[1] * r.w * k], z + r.z)")
    # a tube in front of a lens stands close to the lens, not at the outer plastic: otherwise it drifts aside at an angle
    s = swap(s, "    const P3 = (p, d) => { const q = Q(p); return at(q, T(q, d)); }, normal", "    const P3 = (p, d) => { const q = Q(p); return at(q, T(q, d)); }, P30 = P3, normal")
    s = swap(s, "w1 = w11 * kT, d = d1 < 0", "w1 = w11 * kT, d0 = d1 < 0")
    s = swap(s, "- Math.max(0, kT - 1) * 3,  V = fillet(", "- Math.max(0, kT - 1) * 3, L9 = RE && RE.n && RE.n.includes(gi) ? RS.near(pairs(l)) : null, d = RE && !L9 && d1 >= 0 ? RS.up(pairs(l), Math.max(w0, w1), d0, bz) : d0, H9 = RE && RE.hl && RE.hl.find((h) => h[0] === gi), P3 = H9 ? (p, z) => { const l = RS.lens[H9[1]], k = l.hk || 1; return at(Q([l.x + (p[0] - l.x) * k, l.y + (p[1] - l.y) * k]), l.t + (.9 + d - z) * u); } : L9 ? (p, z) => at(Q(p), L9.t + (.41 * L9.R + 1.4 + d - z) * u) : P30, V = fillet(")
    s = swap(s, "map.push([kind, shut ? null :", "if (H9) map.push([kind, null, [V, w0 * .7]]); else map.push([kind, shut ? null :")  # a ring in the shroud hardly doubles on the glass
    s = swap(s, "[.007, .000], [.010, -.03]], M.rubber, true);", "[.007, .000], Z && Z.re ? [.008, -.005] : [.010, -.03]], M.rubber, true);")  # the mask starts right under the seal, otherwise the seal cuts it with a ragged line
    s = swap(s, "V = fillet(pairs(l), Math.max(w00, w11)), n = V.length", "V = raw ? pairs(l) : fillet(pairs(l), Math.max(w00, w11)), n = V.length")
    # module parts: the light ring sits in the shroud of its lens, tray cells, mask ribs
    s = swap(s, "aInf: 50, aColl: 51 };", "aInf: 50, aColl: 51, aCell: 52, aRib: 53, aRings: 54, aSkA: 55, aSkB: 56, aSkC: 57 };")
    # the badge of an assembled lamp is already placed as a separate part on its level
    s = swap(s, "        if (Z.p) { const nb = tilt(0, 0), lay", "        if (aero && aero.plate) plate = aero.plate; else if (Z.p) { const nb = tilt(0, 0), lay")
    # lamp switched off: housing and glass are visible, no light (needed by the builder)
    s = swap(s, "on = cfg.drl && drlOn, rear = Boolean(shown.rear)", "on = cfg.drl && drlOn && !cfg.unlit, rear = Boolean(shown.rear)")
    s = swap(s, "deep2 = (z) => d + (z > 8 ? 10 : z * hi);", "bare2 = RE && RE.n && RE.n.includes(gi), thick = clamp(W * 1.7, 1.6, 4.4), deep2 = (z) => d + (z > 8 ? (RE ? thick : 10) : z * hi);")
    s = swap(s, "      if (kind !== 'M') for (let i = 0; i < 6; i++) spots.push(", """      if (RE && !bare2) { const e = .62, z0 = d + thick - .5, z1 = d + thick + 1.5, row = (k, z, nn) => rail.map((r) => g.add(P3([r.p[0] + r.c[0] * (r.w * Math.sign(k) + e * k), r.p[1] + r.c[1] * (r.w * Math.sign(k) + e * k)], z + r.z), nn(r), r.s, 1, M.aStep)), strip = (a, b) => { for (let i = 0; i < N - 1; i++) g.quad(a[i], b[i], b[i + 1], a[i + 1]); };
        for (const k of [1, -1]) { const out2 = (r) => { const q = Math.hypot(...r.c) || 1; return side(r.c[0] * k / q, r.c[1] * k / q); }; strip(row(k * .02, z0, () => F), row(k, z0, () => F)); strip(row(k, z0, out2), row(k, z1, out2)); }
        const legs = Math.max(2, Math.round(len / 34)); for (let q = 0; q < legs; q++) { const i0 = Math.round((q + .5) / legs * (N - 1)), r = rail[i0], b1 = rail[Math.min(N - 1, i0 + 1)].p, b0 = rail[Math.max(0, i0 - 1)].p, q1 = Math.hypot(b1[0] - b0[0], b1[1] - b0[1]) || 1, d2 = [(b1[0] - b0[0]) / q1, (b1[1] - b0[1]) / q1], h = r.w * .8, c4 = [[-1, -1], [1, -1], [1, 1], [-1, 1]].map(([i, j]) => { const p = [r.p[0] + d2[0] * i * 1.3 - d2[1] * j * h, r.p[1] + d2[1] * i * 1.3 + d2[0] * j * h]; return [P3(p, z1 - .2 + r.z), p]; });
          c4.forEach(([p, a0], i) => { const [b, e0] = c4[(i + 1) % 4], nn = side(...[[-d2[1] * -1, -d2[0]], [d2[0], d2[1]], [-d2[1], d2[0]], [-d2[0], -d2[1]]][i]), low = (x, y) => { const dn = Math.max(0, dot(x, F) - RS.surf(y) + .4 * u); return along(x, F, -dn); }; g.quad(...[[p, .7], [b, .7], [low(b, e0), .12], [low(p, a0), .12]].map(([x, v]) => g.add(x, nn, 0, v, MAT[ZM[1]] + OWN))); }); } }
      if (kind !== 'M') for (let i = 0; i < 6; i++) spots.push(""")
    # lens: an assembled lamp has a separate barrel instead of a bowl, the glass is slightly sunk into it
    s = swap(s, "c = at(c2, base - zE * u), ang", "c = RE ? at(c2, RS.lens[i].t - 1.5 * u) : at(c2, base - zE * u), ang")
    s = swap(s, "      for (let k = 0; k < n; k += 2) { const mid = ", "      if (!RE) for (let k = 0; k < n; k += 2) { const mid = ")
    s = swap(s, "      g.lathe(c, F, [[Ru * 1.02, -Ru * 2.4],", "      const held = RE && RE.lk && RE.lk[i]; if (!held) g.lathe(c, F, [[Ru * 1.02, -Ru * 2.4],")
    s = swap(s, "[Ru * .95, -.6 * u]], M.aEdge, 112, false, 1, tn);", "[Ru * .95, -.6 * u]], RE ? MAT[ZM[2]] : M.aEdge, 112, false, 1, tn);")
    s = swap(s, "g.lathe(c, F, st, M.aWall, 112, false, 1, tn);", "if (!held) g.lathe(c, F, st, M.aWall, 112, false, 1, tn);")
    s = swap(s, "      g.lathe(c, F, [[Ru * .90, -Ru * .25],", "      if (!held) g.lathe(c, F, [[Ru * .90, -Ru * .25],")
    s = swap(s, "Ru * .72 * (Math.cos(a) - Math.cos(1.12))]; }), kind, 112, true", "Ru * .72 * (Math.cos(a) - Math.cos(1.12))]; }), kind + 200 * (i % 6 + 1), 112, true")
    s = swap(s, "    return { spots, map, T };\n", "    return { sp: RS && RS.sp, spots, map, T, ec: Z.ec, gl: Z.gl, plate: RS && RS.plate, tr: RS && RS.tr || [], wl: RE && RE.wl || [], rb: RE && RE.rb || [1, 0, 2.2], lz: Z.inf && Z.inf.length || Z.open ? [] : Z.eye.map((e, i) => [e[0], e[1], e[2] * kE, Z.er && Z.er[i] ? Z.er[i] : Z.eye.length === 1 ? 3 : i === Z.eye.length - 1 ? 1 : 2, RE ? RS.lens[i].t : T(Q([e[0], e[1]]), 13), RE && RS.lens[i].cut ? [...RS.lens[i].cut.n, (RS.lens[i].cut.h / RS.lens[i].R - .138) / .865] : [0, 1, 9]]) };\n")
    s = swap(s, "zoneSpots.push(...x.spots); aero = {", "zoneSpots.push(...x.spots); aero = { sp: x.sp || { pt: (p, d) => at(Q(p), x.T(Q(p), d)), flat: (c, r, p, d) => at(Q(p), x.T(Q(c), d)), front: () => -6, back: 40 }, ec: x.ec || [], plate: x.plate, tr: x.tr || [], wl: x.wl || [], rb: x.rb || [1, 0, 2.2], lz: x.lz || [], gl: x.gl === undefined ? 1 : x.gl,")
    # shader of the parts
    s = swap(s, "int m=int(vM+.5);vec3 v=", "int m=int(vM+.5),li=-1;bool own=false;if(m>=200){li=m/200-1;m-=200*(li+1);}else if(m>=100){own=true;m-=100;}vec3 v=")
    s = swap(s, "uniform sampler2D uTex;uniform highp sampler2DArray uMap;", "uniform sampler2D uTex;uniform vec4 uGlow[6],uLens[6],uTray[3],uWall[8];uniform vec3 uCut[6];uniform vec2 uTrayR[3];uniform vec3 uRib;uniform highp sampler2DArray uMap;")
    s = swap(s, "uniform mat3 uAx,uLx;uniform vec4 uBox,uPl,uMs;\n", "uniform mat3 uAx,uLx;uniform vec4 uBox,uPl,uMs;\n// distance to the lit edge of a lens, round or with a cut side\nfloat rimOf(int i,vec2 p){vec4 L=uLens[i];return max(length(p-L.xy)-L.z,dot(p-L.xy,uCut[i].xy)-(uCut[i].z*.865+.138)*L.z);}\n// a baffle between the point and the light keeps the light out\nfloat dam(vec2 p,vec2 l){float o=1.;vec2 d=l-p;for(int i=0;i<8;i++){vec4 W=uWall[i];vec2 e=W.zw-W.xy;if(dot(e,e)<.01)break;float q=d.x*e.y-d.y*e.x;if(abs(q)<1e-4)continue;vec2 a=W.xy-p;float t=(a.x*e.y-a.y*e.x)/q,s=(a.x*d.y-a.y*d.x)/q;o*=1.-.9*smoothstep(.01,.05,t)*smoothstep(1.,.96,t)*smoothstep(-.03,.03,s)*smoothstep(1.03,.97,s);}return o;}\n")
    s = swap(s, "  col+=tone*on*(up*(", "  float dem=0.;if(li>=0&&uGlow[li].w>.5){tone=uGlow[li].rgb;if(uGlow[li].w>1.5)dem=step(.01,uEyes);}\n  col+=tone*dem*(1.-.6*min(on,1.))*(.10+.55*exp(-rr*1.8)+1.3*exp(-rr*16.));\n  col+=tone*on*(up*(")
    s = swap(s, "ao*=1.-.55*sh.w; // each layer throws its shadow on the ones below", "ao*=1.-.55*sh.w;if(own)ao=vUv.y; // each layer throws its shadow on the ones below")
    s = swap(s, "occ=mix(1.,.25,smoothstep(0.,26.,vUv.y));}\n  else if(m==42)", "occ=own?1.:mix(1.,.25,smoothstep(0.,26.,vUv.y));}\n  else if(m==42)")
    s = swap(s, "+SHINE(S)*(Fr*1.5+.02)*near*(m==39?.34:m==51?.45:m==49?.8:1.)*(.12+.88*occ);", "+SHINE(S)*(Fr*1.5+.02)*near*(m==39?.34:m==51?.45:m==49?.8:1.)*(.12+.88*occ);\n  if(own){vec3 W1=emi(p+na.xy*7.,3.),W2=emi(p+na.xy*3.,2.);add+=(SHINE(W1)*.8+SHINE(W2)*.5)*(m==39?.030:m==40?.024:.026)*(.25+.75*ao)*(.45+.55*max(na.z,0.));\n   for(int i=0;i<6;i++){vec4 L=uLens[i];if(L.w<.5)continue;float on=min(1.3,L.w<1.5?uLow:L.w<2.5?uHigh:max(uLow,uHigh));vec3 t=uGlow[i].w>.5?uGlow[i].rgb:vec3(.93,.97,1.);if(uGlow[i].w>1.5)on=max(on,.6*step(.01,uEyes));float d0=rimOf(i,p),d=max(0.,d0);add+=t*on*(.055*exp(-d*.45)*smoothstep(-.3,.6,d0+.01*L.z+.3)+.018*exp(-d*.09))*(.3+.7*ao)*dam(p,L.xy);}\n   for(int i=0;i<3;i++){if(uTrayR[i].y<.5)continue;vec4 L=uTray[i];float kd=uTrayR[i].y,am=kd<2.5?uAmber:0.;vec3 t=am>0.?AMB*am:kd<1.5?vec3(0.):uColor*uDrl;if(t.r+t.g+t.b<.002)continue;vec2 e=(L.zw-L.xy)*(am>0.?clamp(uFill,.05,1.):1.),c=L.xy+e*clamp(dot(p-L.xy,e)/max(dot(e,e),.01),0.,1.);float d=max(0.,length(p-c)-uTrayR[i].x);add+=t*(.085*exp(-d*.30)+.020*exp(-d*.08))*(.25+.75*ao)*dam(p,c);}}")
    s = swap(s, "  occ*=ao;vec3 dn=fwidth(n);", "  if(m==53||m==54){vec2 dr=uRib.xy;float h=dot(p,dr);if(m==54){float b=1e9;for(int i=0;i<6;i++){vec4 L=uLens[i];if(L.w<.5)continue;float d=rimOf(i,p);if(d<b){b=d;dr=d>length(p-L.xy)-L.z+1e-4?uCut[i].xy:normalize(p-L.xy+1e-5);h=d;}}}\n   float q=h/uRib.z,w=fwidth(q),kw=keep(w),x=fract(q)-.5;if(m==54)kw*=1.-smoothstep(.8,1.6,w);n=normalize(n+uAx*vec3(dr,0.)*x*1.35*kw);alb=vec3(.012,.0125,.0135);f0=vec3(.085,.088,.095);rough=.30;occ*=mix(.72,1.-.75*smoothstep(.34,.5,abs(x)),kw);} // fluted mask: rounded grooves, straight or around the lens\n  if(m>=55&&m<=57){vec3 ax=uAx*vec3(0.,0.,1.),tg=normalize(cross(n,ax)+1e-5);float a=vUv.x/1.8,b=z/1.8,w=max(fwidth(a),fwidth(b)),kw=keep(w);vec2 c=m==55?vec2(fract(a)-.5,0.):m==56?vec2(0.,fract(b)-.5):fract(vec2(a+b,a-b)*.5)-.5;vec2 k=m==57?vec2(c.x+c.y,c.x-c.y)*.8:c;n=normalize(n+(tg*k.x+ax*k.y)*1.9*kw);float e=max(abs(c.x),abs(c.y));alb=vec3(.011,.0115,.0125);f0=vec3(.095,.098,.106);rough=.30;occ*=mix(.7,1.-.8*smoothstep(.32,.5,e),kw);} // finished sides: flutes, steps, knurl\n  if(own&&m==39){alb=vec3(.010,.0105,.0115);f0=vec3(.060,.063,.070);rough=.34;}\n  if(own&&m!=41){f0*=mix(1.,.42,uDay);alb*=mix(1.,.5,uDay);}\n  occ*=ao;vec3 dn=fwidth(n);")
    s = swap(s, "  if(m==50){ // endless tunnel", '''  if(m==52){ // one cup of the turn signal tray: a bright reflector with its own diode, or an even field of light
   float q=floor(vUv.x*.25),kd=floor(q/32.),s=(q-32.*kd)/31.;bool even=kd>2.5;if(even)kd-=3.;vec2 c=vec2(vUv.x-q*4.-1.,vUv.y);float r=length(c),on=kd<.5?0.:uDrl,ww=fwidth(r)+.03;vec3 tn=uColor;
   if(uAmber>0.&&kd<1.5){float k=step(s,uFill+.001);tn=mix(tn,AMB,k);on=mix(on,uAmber,k);}
   float chip=1.-smoothstep(.20-ww,.27+ww,r),dome=1.-smoothstep(.34-ww,.40+ww,r);vec3 rf=env(reflect(-v,n),.12);
   vec3 idle=kd<1.5?vec3(1.,.42,.06):vec3(1.);col=rf*vec3(.34,.35,.38)*(.30+.70*smoothstep(.2,1.1,r))*(1.-.7*dome)+vec3(.006)+dome*(rf*.10+idle*.022*(1.+2.*uDay));
   if(even)col=rf*.10+idle*.020*(1.+2.*uDay);
   vec3 hot=mix(tn,tn.b<.05?vec3(1.,.62,.16):vec3(1.),.6*chip*(1.-.8*uPure));col=col*(1.-.6*min(on,1.))+on*(even?tn*(.95+.35*exp(-r*r*1.4)):hot*(chip*2.1+dome*.55)+tn*(.50*exp(-r*1.1)+.30*f*f));o=vec4(col,1);return;}
  if(m==50){ // endless tunnel''')
    # the reflection of the tubes does not change with a jump at depth 1: otherwise a ragged border shows on the frame
    s = swap(s, "(z<1.?na.xy*3.:vec2(0)),clamp(ro*4.+dst*.035,0.,3.))*(z>1.?1.:.45);", "na.xy*3.*(1.-smoothstep(-1.,5.,z)),clamp(ro*4.+dst*.035+(own?3.*(1.-smoothstep(.10,.55,ra.z)):0.),0.,3.))*mix(.45,1.,smoothstep(-1.,5.,z))*(own?mix(.25,1.,smoothstep(.02,.5,ra.z)):1.);")
    # glass: the light of the tubes is visible on its inner side: a soft reflection on the plastic, a pale second reflection and a glowing edge
    s = swap(s, "const GLASS = COMMON + `void main(){tone();", "const GLASS = COMMON + `uniform highp sampler2DArray uMap;uniform mat3 uAx,uLx;uniform vec4 uBox,uMs;uniform float uInner,uLensT[6];uniform vec4 uGlow[6],uLens[6];uniform vec3 uCut[6];\nvec3 emi(vec2 p,float s){vec2 t=(p+uMs.z)/uMs.xy;float a=floor(s);return mix(texture(uMap,vec3(t,a)),texture(uMap,vec3(t,min(a+1.,3.))),s-a).rgb;}\nvoid main(){tone();")
    s = swap(s, "+vec3(.002)*ink;o=vec4(c,max(", """+vec3(.002)*ink;
 if(uInner>.001){vec3 g=vL*uLx,va=v*uAx,na=n*uAx;vec2 p=(g.xy-uBox.xy)/uBox.z,sl=va.xy/max(va.z,.35),b=na.xy/max(na.z,.35);float gr=1.-max(dot(n,v),0.),fi=.05+.95*gr*gr*gr;
  vec3 cT=uAmber>0.?mix(uColor*uDrl,vec3(1.,.25,.008)*uAmber,smoothstep(0.,.6,uFill)):uColor*uDrl;
  vec2 q=p-sl*24.+b*10.;vec3 haze=emi(p+b*3.,3.)*.005+emi(p+b*3.,2.)*.005,ghost=(emi(q,.5)*.17+emi(q-sl*7.,1.2)*.08)*(fi+.35),lip=emi(p,3.)*.20*exp(-max(vC,0.)*70.),e=(haze+ghost+lip)*uInner;
  c+=e.r*uColor*uDrl+e.g*uAcc*uEyes*.9+e.b*cT;
  // the lens beam passes through the plastic: a bright spot opposite the lens, a pale circle of the second reflection and a long soft halo
  for(int i=0;i<6;i++){vec4 L=uLens[i];if(L.w<.5)continue;float on=min(1.3,L.w<1.5?uLow:L.w<2.5?uHigh:max(uLow,uHigh));vec3 t=uGlow[i].w>.5?uGlow[i].rgb:vec3(.93,.97,1.);if(uGlow[i].w>1.5)on=max(on,.6*step(.01,uEyes));if(on<.01)continue;
   vec2 look=sl*(g.z-uLensT[i])/uBox.z,h=(p-look+b*2.-L.xy)/L.z,r=(p-look*.62+b*8.-L.xy)/(L.z*.8),w=(p-look*.25+b*2.-L.xy)/L.z;float d=length(h),k=max(length(r),dot(r,uCut[i].xy)-uCut[i].z*.865+1.);
   c+=t*on*uInner*(.030*exp(-d*d*.8)+.045*exp(-d*.80)+.022*exp(-dot(w,w)*.5)+.045*smoothstep(1.25,.55,k)*(fi+.55)+.05*exp(-abs(h.y)*7.)*exp(-abs(h.x)*.55));}}
 o=vec4(c,max(""")
    s = swap(s, "      if (u.uMap) { gl.activeTexture(gl.TEXTURE4);", "      if (u.uGlow) { const all = linear(cfg.lensColor || '#ffffff'), dyed = (cfg.lensColor || '#ffffff').toLowerCase() !== '#ffffff', w = cfg.lensAlways ? 2 : dyed ? 1 : 0; gl.uniform4fv(u.uGlow, Array.from({ length: 6 }, (_, i) => { const c = aero && aero.ec[i]; return c ? [...linear('#' + c.slice(0, 3).map((x) => x.toString(16).padStart(2, '0')).join('')), flash ? 0 : c[3]] : [...all, flash ? 0 : w]; }).flat()); }\n      if (u.uLens) gl.uniform4fv(u.uLens, Array.from({ length: 6 }, (_, i) => (aero && aero.lz[i]) || [0, 0, 1, 0]).flatMap((x) => x.slice(0, 4))); if (u.uCut) gl.uniform3fv(u.uCut, Array.from({ length: 6 }, (_, i) => (aero && aero.lz[i] && aero.lz[i][5]) || [0, 1, 9]).flat()); if (u.uLensT) gl.uniform1fv(u.uLensT, Array.from({ length: 6 }, (_, i) => (aero && aero.lz[i] ? aero.lz[i][4] : 0)));\n      if (u.uTray) { gl.uniform4fv(u.uTray, [0, 1, 2].flatMap((i) => (aero && aero.tr[i] ? aero.tr[i].slice(0, 4) : [0, 0, 0, 0]))); gl.uniform2fv(u.uTrayR, [0, 1, 2].flatMap((i) => (aero && aero.tr[i] ? aero.tr[i].slice(4, 6) : [1, 0]))); }\n      if (u.uWall) gl.uniform4fv(u.uWall, Array.from({ length: 8 }, (_, i) => (aero && aero.wl[i]) || [0, 0, 0, 0]).flat()); if (u.uRib) gl.uniform3fv(u.uRib, aero ? aero.rb : [1, 0, 2.2]);\n      if (u.uInner) gl.uniform1f(u.uInner, aero && aero.box ? aero.gl * clamp(cfg.coverGlow === undefined ? 1 : Number(cfg.coverGlow), 0, 3) : 0);\n      if (u.uMap) { gl.activeTexture(gl.TEXTURE4);")
    m = re.search(r'(id="nfsu2-widget">)(.*?)(</script>)', s, re.S); M = json.loads(m[2]); at = next(i for i, x in enumerate(M['settings']) if x['key'] == 'accent') + 1
    M['settings'].insert(next(i for i, x in enumerate(M['settings']) if x['key'] == 'stockTail'), {'key': 'stockGlow', 'label': "Keep the glow of the game's own headlights", 'group': 'Lamps', 'type': 'bool', 'default': False, 'help': 'Off: only our lamps are seen, the road stays lit by the game.'})
    M['settings'][at:at] = [{'key': 'lensColor', 'label': 'Light inside the lenses', 'group': 'Lamps', 'type': 'color', 'default': '#ffffff', 'help': 'White is the normal beam. Lenses with their own colour from the constructor keep it.'}, {'key': 'lensAlways', 'label': 'Lens colour always on', 'group': 'Lamps', 'type': 'bool', 'default': False, 'help': 'The lenses glow in their colour even with the low beam off.'}, {'key': 'coverGlow', 'label': 'Reflection inside the cover glass', 'group': 'Lamps', 'type': 'number', 'default': 1, 'min': 0, 'max': 3, 'step': 0.1, 'help': 'How much of the tubes\' light is seen on the inner side of the clear cover.'}]
    return s[:m.start(2)] + '\n' + json.dumps(M, indent=2, ensure_ascii=False) + '\n' + s[m.end(2):]


def detail(s):
    """Quality: more facets, smoothing with a margin, maximum by default; if the game slows down the widget lowers only the lamp detail."""
    # new setting keys: the maximum turns on by itself for everyone who had an older version
    s = s.replace('cfg.glow', 'cfg.power').replace('cfg.quality', 'cfg.detail')
    m = re.search(r'(id="nfsu2-widget">)(.*?)(</script>)', s, re.S); M = json.loads(m[2]); S = {x['key']: x for x in M['settings']}
    S['glow'].update(key='power', default=2); S['halo']['default'] = 1.5
    S['quality'].update(key='detail', default='ultra', help='Ultra has several times more polygons and the smoothest edges.'); S['quality']['options'] = [{'value': 'ultra', 'label': 'Ultra'}, {'value': 'high', 'label': 'High'}, {'value': 'normal', 'label': 'Medium'}, {'value': 'low', 'label': 'Low'}]
    M['settings'].insert(M['settings'].index(S['quality']) + 1, {'key': 'autoDetail', 'label': 'Protect the frame rate', 'group': 'Lamps', 'type': 'bool', 'default': True, 'help': 'If the lamps slow the game down, their quality is lowered one step and you are told about it. The glow stays the same.'})
    s = s[:m.start(2)] + '\n' + json.dumps(M, indent=2, ensure_ascii=False) + '\n' + s[m.end(2):]
    s = swap(s, "const QUALITY = { low: { cap: [900, 560], samples: 2 }, normal: { cap: [1400, 800], samples: 4 }, high: { cap: [2000, 1080], samples: 4 } };\n  const quality = () => QUALITY[cfg.detail] || QUALITY.normal;", """const QUALITY = { low: { cap: [900, 560], samples: 2, over: 1, poly: .7 }, normal: { cap: [1400, 800], samples: 4, over: 1, poly: 1 }, high: { cap: [2000, 1080], samples: 4, over: 1.5, poly: 1.5 }, ultra: { cap: [2560, 1440], samples: 4, over: 2, poly: 2.2 } };
  const LADDER = ['ultra', 'high', 'normal', 'low'], LEVEL_NAME = { ultra: 'Ultra', high: 'High', normal: 'Medium', low: 'Low' }, wanted = () => Math.max(0, LADDER.indexOf(cfg.detail));
  // How many steps the quality is lowered because the game was slow. Only the lamps' detail changes, never their light.
  const guard = { drop: clamp(Number(api.getKV('lampdrop')) || 0, 0, 3), n: 0, cpu: 0, bad: 0, good: 0, at: 0, rest: 0, floor: 0, before: 0, off: false, last: 0, gaps: [] };
  const levelNow = () => LADDER[Math.min(3, wanted() + (cfg.autoDetail === false ? 0 : guard.drop))], quality = () => QUALITY[levelNow()], poly = () => quality().poly;
  function regrade(step, text) { guard.drop = clamp(guard.drop + step, 0, 3 - wanted()); api.setKV('lampdrop', String(guard.drop)); Object.assign(guard, { bad: 0, good: 0, n: 0, rest: performance.now() + 4000 }); if (text) say(text, 10); if (saved && !setup.open) { show(saved); rearDue = true; } }
  function watch(now, spent) { // about every two seconds: what do the lamps cost and does the game keep its pace
    if (cfg.autoDetail === false || setup.open || document.hidden) { guard.at = 0; return; }
    const gap = now - guard.last; guard.last = now; if (gap > 0 && gap < 400) guard.gaps.push(gap); guard.cpu += spent; guard.n++;
    if (!guard.at || now < guard.rest || gap > 1500) { Object.assign(guard, { at: now, n: 0, cpu: 0, gaps: [] }); return; } if (now - guard.at < 2000 || guard.n < 10) return;
    const said = car && car.perf && Number(car.perf.fps), mid = guard.gaps.sort((a, b) => a - b)[guard.gaps.length >> 1] || 16, fps = said > 0 ? said : 1000 / mid, cost = guard.cpu / guard.n;
    Object.assign(guard, { at: now, n: 0, cpu: 0, gaps: [], fps, cost }); if (guard.off) return;
    if (guard.before) { const helped = fps > guard.before * 1.07; guard.before = 0; if (!helped) { guard.off = true; regrade(-1, 'the lamps are not what slows the game, their quality is back to ' + LEVEL_NAME[LADDER[Math.min(3, wanted() + guard.drop - 1)]] + '.'); return; } } // lowering did not help, so it was not the lamps
    const slow = fps < 45 || cost > 7; guard.bad = slow ? guard.bad + 1 : 0; guard.good = !slow && fps > 57 && cost < 1.6 ? guard.good + 1 : 0;
    if (guard.bad >= 2 && wanted() + guard.drop < 3) { guard.floor = guard.drop + 1; guard.before = fps; regrade(1, 'the game is slowing down (' + Math.round(fps) + ' fps). Lamp quality lowered to ' + LEVEL_NAME[LADDER[Math.min(3, wanted() + guard.drop + 1)]] + ', the glow stays at full.'); }
    else if (guard.good >= 15 && guard.drop > guard.floor) regrade(-1, 'the game runs smoothly, lamp quality is back to ' + LEVEL_NAME[LADDER[wanted() + guard.drop - 1]] + '.');
  }""")
    s = swap(s, "    placeGL(list);\n    for (const r of list) { shown = r.set; try { drawLamp(v, r, strobe, now); } finally { shown = front; } }", "    const t0 = performance.now(); placeGL(list);\n    for (const r of list) { shown = r.set; try { drawLamp(v, r, strobe, now); } finally { shown = front; } }\n    watch(performance.now(), performance.now() - t0);")
    s = swap(s, "const cap = quality().cap, q = Math.min(1, ...list", "const cap = quality().cap, q = Math.min(quality().over * clamp(devicePixelRatio || 1, 1, 2), ...list")
    s = swap(s, "    if (!carId || (['moveAhead', 'moveSide', 'moveUp']", "    if (old.detail !== cfg.detail || old.autoDetail !== cfg.autoDetail) { Object.assign(guard, { drop: 0, floor: 0, bad: 0, off: false, before: 0 }); api.setKV('lampdrop', '0'); if (carId && !setup.open) loadCar(); }\n    if (!carId || (['moveAhead', 'moveSide', 'moveUp']")
    s = swap(s, "model.size, model.lift, model.tube, model.eye].join('|')", "model.size, model.lift, model.tube, model.eye, poly()].join('|')")
    # more facets: tubes, roundings, lenses, chamfers, light map
    s = swap(s, "LONG = 8, D = [0, 4.6, 9.6];", "LONG = 8 / Math.min(1.6, poly()), PK = poly(), SEG = (n) => 4 * Math.round(n * PK / 4), D = [0, 4.6, 9.6];")
    s = swap(s, "k = Math.ceil(g2 / .07) + 1;", "k = Math.ceil(g2 / .07 * PK) + 1;")
    s = swap(s, "if (n > 20) { const c = [0, 1]", "if (n > 20 && dist(V[0], V[n - 1]) < .35) { const c = [0, 1]")
    s = swap(s, "Array.from({ length: 121 }, (_, k) => [c[0] + r * Math.cos(k * Math.PI / 60), c[1] + r * Math.sin(k * Math.PI / 60)]);", "Array.from({ length: SEG(120) + 1 }, (_, k) => [c[0] + r * Math.cos(k * 2 * Math.PI / SEG(120)), c[1] + r * Math.sin(k * 2 * Math.PI / SEG(120))]);")
    s = swap(s, "const arcs = [0, 1, 2, 3, 4, 5].map((k) => k * Math.PI / 10),", "const AN = Math.max(4, Math.round(5 * PK)), arcs = Array.from({ length: AN + 1 }, (_, k) => k * Math.PI / 2 / AN),")
    a, b = s.index('// projectors sit deep in a faceted bowl'), s.index('// where the light sits, seen from the front'); z = s[a:b]; z = z.replace(', 112, false', ', SEG(112), false').replace(', 112, true', ', SEG(112), true').replace('length: 15 }', 'length: SEG(16) + 1 }').replace('(1 - k / 14)', '(1 - k / SEG(16))'); s = s[:a] + z + s[b:]
    # chamfer on the plate edge: a rounded one of several facets instead of a single one
    s = swap(s, "put2([P3(inn[i], d), P3(inn[j], d), pb, pa], [bev(na), bev(nb), bev(nb), bev(na)], em, [[...inn[i]], [...inn[j]], [...r[j]], [...r[i]]]);", "const BN = PK > 1.2 ? 4 : 1; if (BN === 1) put2([P3(inn[i], d), P3(inn[j], d), pb, pa], [bev(na), bev(nb), bev(nb), bev(na)], em, [[...inn[i]], [...inn[j]], [...r[j]], [...r[i]]]); else for (let e = 0; e < BN; e++) { const at2 = (o, t) => { const x = Math.sin(t * Math.PI / 2), y = 1 - Math.cos(t * Math.PI / 2), q = [inn[o][0] + (r[o][0] - inn[o][0]) * x, inn[o][1] + (r[o][1] - inn[o][1]) * x]; return [P3(q, d + edge * y), q]; }, nn = (v, t) => unitVector(along(side(-v[0] * Math.sin(t * Math.PI / 2), -v[1] * Math.sin(t * Math.PI / 2)), F, Math.cos(t * Math.PI / 2) + .02)), t0 = e / BN, t1 = (e + 1) / BN, a0 = at2(i, t0), a1 = at2(j, t0), b1 = at2(j, t1), b0 = at2(i, t1); put2([a0[0], a1[0], b1[0], b0[0]], [nn(na, t0), nn(nb, t0), nn(nb, t1), nn(na, t1)], em, [a0[1], a1[1], b1[1], b0[1]]); }")
    s = swap(s, "const pad = 12, W = 768,", "const pad = 12, W = [768, 1152, 1536][poly() > 2 ? 2 : poly() > 1.2 ? 1 : 0],")
    s = swap(s, "z1 = P4.map((p) => P3(p, 7)), z2 = IN.map((p) => P3(p, 4.4))", "rz = (Z.re && Z.re.rv) || 7, z1 = P4.map((p) => P3(p, rz)), z2 = IN.map((p) => P3(p, rz - 2.6))")
    s = s.replace("'Neon Optics 16.3: '", "'Neon Optics 16.8: '")
    return s


def quick(s):
    """"""
    s = swap(s, "const along = (a, b, k = 1) => a.map((x, i) => x + b[i] * k);", "const along = (a, b, k = 1) => (a.length === 3 ? [a[0] + b[0] * k, a[1] + b[1] * k, a[2] + b[2] * k] : a.map((x, i) => x + b[i] * k));")
    s = swap(s, "const unitVector = (a) => { const l = Math.hypot(...a) || 1; return a.map((x) => x / l); };", "const unitVector = (a) => { if (a.length === 3) { const l = Math.sqrt(a[0] * a[0] + a[1] * a[1] + a[2] * a[2]) || 1; return [a[0] / l, a[1] / l, a[2] / l]; } const l = Math.hypot(...a) || 1; return a.map((x) => x / l); };", s.count("const unitVector = (a) => { const l = Math.hypot(...a) || 1; return a.map((x) => x / l); };"))
    s = swap(s, "add(p, n, u, w, m, clip = 1) { this.v.push(...p, ...n, u, w, m, clip); return this.v.length / 10 - 1; }", "add(p, n, u, w, m, clip = 1) { this.v.push(p[0], p[1], p[2], n[0], n[1], n[2], u, w, m, clip); return this.v.length / 10 - 1; }")
    s = swap(s, "at = (q, t) => [0, 1, 2].map((i) => A[i] * q[0] + B[i] * q[1] + F[i] * t);", "at = (q, t) => [A[0] * q[0] + B[0] * q[1] + F[0] * t, A[1] * q[0] + B[1] * q[1] + F[1] * t, A[2] * q[0] + B[2] * q[1] + F[2] * t];")
    return s


UNPACK = '''((Z) => { /* every lamp is packed and unpacked only when its car needs it */
    const LB = [3,4,5,6,7,8,9,10,11,13,15,17,19,23,27,31,35,43,51,59,67,83,99,115,131,163,195,227,258], LX = [0,0,0,0,0,0,0,0,1,1,1,1,2,2,2,2,3,3,3,3,4,4,4,4,5,5,5,5,0], DB = [1,2,3,4,5,7,9,13,17,25,33,49,65,97,129,193,257,385,513,769,1025,1537,2049,3073,4097,6145,8193,12289,16385,24577], DX = [0,0,0,0,1,1,2,2,3,3,4,4,5,5,6,6,7,7,8,8,9,9,10,10,11,11,12,12,13,13], CO = [16,17,18,0,8,7,9,6,10,5,11,4,12,3,13,2,14,1,15];
    const tree = (L) => { const n = new Uint16Array(16), o = new Uint16Array(16), s = new Uint16Array(L.length); for (const l of L) n[l]++; n[0] = 0; for (let i = 1; i < 16; i++) o[i] = o[i - 1] + n[i - 1]; L.forEach((l, i) => { if (l) s[o[l]++] = i; }); return [n, s]; };
    const inflate = (t, size) => { const b = atob(t), O = new Uint8Array(size); let p = 0, h = 0, k = 0, w = 0; const bits = (n) => { while (k < n) { h |= b.charCodeAt(p++) << k; k += 8; } const v = h & ((1 << n) - 1); h >>>= n; k -= n; return v; }, sym = ([n, s]) => { let c = 0, f = 0, i = 0; for (let l = 1; l < 16; l++) { c |= bits(1); const m = n[l]; if (c - m < f) return s[i + c - f]; i += m; f = (f + m) << 1; c <<= 1; } throw new Error('lamp data'); };
      for (let last = 0; !last;) { last = bits(1); const kind = bits(2); let A, D; if (kind === 0) { h = k = 0; const n = b.charCodeAt(p) | b.charCodeAt(p + 1) << 8; p += 4; for (let i = 0; i < n; i++) O[w++] = b.charCodeAt(p++); continue; }
        if (kind === 1) { A = tree(Array.from({ length: 288 }, (_, i) => i < 144 ? 8 : i < 256 ? 9 : i < 280 ? 7 : 8)); D = tree(Array(30).fill(5)); } else { const a = bits(5) + 257, d = bits(5) + 1, c = bits(4) + 4, C = Array(19).fill(0); for (let i = 0; i < c; i++) C[CO[i]] = bits(3); const T = tree(C), L = []; while (L.length < a + d) { const s = sym(T); if (s < 16) L.push(s); else { const v = s === 16 ? L[L.length - 1] : 0; let r = s === 16 ? 3 + bits(2) : s === 17 ? 3 + bits(3) : 11 + bits(7); while (r--) L.push(v); } } A = tree(L.slice(0, a)); D = tree(L.slice(a)); }
        for (;;) { const s = sym(A); if (s < 256) O[w++] = s; else if (s === 256) break; else { let n = LB[s - 257] + bits(LX[s - 257]); const e = sym(D), g = DB[e] + bits(DX[e]); for (; n--; w++) O[w] = O[w - g]; } } }
      return JSON.parse(new TextDecoder().decode(O)); };
    for (const P of Object.values(Z)) for (const S of Object.values(P)) for (const c of Object.keys(S)) { const [n, t] = S[c]; Object.defineProperty(S, c, { enumerable: true, configurable: true, get() { const value = inflate(t, n); Object.defineProperty(S, c, { value, enumerable: true, configurable: true, writable: true }); return value; }, set(value) { Object.defineProperty(S, c, { value, enumerable: true, configurable: true, writable: true }); } }); }
    return Z; })'''


def ints(x):
    """"""
    if isinstance(x, float): return int(x) if x.is_integer() else x
    if isinstance(x, list): return [ints(a) for a in x]
    return {k: ints(v) for k, v in x.items()} if isinstance(x, dict) else x


def squeeze(L):
    """"""
    def own(b): k = zlib.compressobj(9, zlib.DEFLATED, -15, 9); return k.compress(b) + k.flush()
    out = [own(b) for b in L]; exe = shutil.which('7z')
    if exe and L:
        with tempfile.TemporaryDirectory() as d:
            for i, b in enumerate(L): open(os.path.join(d, '%05d' % i), 'wb').write(b)
            z = os.path.join(d, 'a.zip')
            if subprocess.run([exe, 'a', '-tzip', '-mm=Deflate', '-mx=9', '-mfb=258', '-mpass=15', '-mmt=4', z, d + '/0*'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode == 0:
                f = open(z, 'rb').read()
                for t in zipfile.ZipFile(z).infolist():
                    o = t.header_offset; n, e = struct.unpack('<HH', f[o + 26:o + 30]); c = f[o + 30 + n + e:o + 30 + n + e + t.compress_size]; i = int(t.filename)
                    if t.compress_type == 8 and len(c) < len(out[i]) and zlib.decompress(c, -15) == L[i]: out[i] = c
    return out


def pack(mine):
    """"""
    K = [(k, s, c) for k, P in mine.items() for s, M in P.items() for c in M]; L = [json.dumps(ints(mine[k][s][c]), separators=(',', ':'), ensure_ascii=False).encode() for k, s, c in K]
    out = {k: {s: {} for s in P} for k, P in mine.items()}
    for (k, s, c), b, z in zip(K, L, squeeze(L)): out[k][s][c] = [len(b), base64.b64encode(z).decode()]
    return out


def fill(s, mine, names, live=None, small=False):
    j = lambda x: json.dumps(x, separators=(',', ':'), ensure_ascii=False).replace('</', '<\\/')
    for tag, v in (('MINE', mine), ('NAMES', names), ('LIVE', live)): s = re.sub(r'/\*%s\*/.*?/\*%s\*/' % (tag, tag), lambda _: UNPACK + '(' + j(pack(v)) + ')' if small and tag == 'MINE' else j(v), s, count=1, flags=re.S)
    if small: a = s.index('  const AERO = {') + 15; v, n = json.JSONDecoder().raw_decode(s[a:]); s = s[:a] + UNPACK + '(' + j(pack(v)) + ')' + s[a + n:]
    return s


def offline(s):
    """"""
    for a, b in (
        ('headAt = 0, tailAt = 0; const AGAIN',
         "headAt = 0, tailAt = 0, seen = false, seenAt = -1e9, held = 1, net = ''; const AGAIN"),
        ('    const json = JSON.stringify(head);\n',
         "    if (seen && ours && !dayOnly && held > 0) head = { mode: 'off' }; // the camera sees the front: the game's own lamps go out completely, ours keep shining\n    const json = JSON.stringify(head);\n"),
        ('  let turnLit = false, litStart = 0;\n',
         '  // Dimmed to 5 % the game\'s own lamps can still show their ring (Look Back, or after the online session has ended), so seen from the front they are off.\n  // From behind they stay on, because only they light the road. Photo mode keeps the light on the road too.\n  function lookAt(v) {\n    const back = Boolean(v.state.lookBack || car.state.lookBack);\n    setSeen(!filming(v.state) && (back || !HIDDEN_CAMERAS.has(v.camera) && cameraInCar(v)[0] > (seen ? -1.6 : -1.2))); // a pure side view counts too, the views from inside the car do not\n  }\n  function setSeen(x) { if (seen && !x) seenAt = performance.now(); seen = x; }\n  // While we hold the game\'s lamps off it reports "lights 0": our lamps must not go out with them\n  function lit9(c) {\n    const off = headJson === \'{"mode":"off"}\' && !dayOnly;\n    if (off || !dayOnly && performance.now() - seenAt < 600) { if (c.lights > 0) held = c.lights; return c.lights === 0 && held > 0 ? { ...c, lights: held } : c; }\n    held = c.lights === undefined ? 1 : c.lights; return c;\n  }\n  // Going online or offline, another world, another car: everything is said to the game anew\n  function anew(c) {\n    const st = c.state || {}, k = [st.network, st.world, st.roam, st.race, c.map, c.carModel, c.carKey].join(); if (k === net) return;\n    if (net) { headJson = tailJson = \'\'; mute.on = mute.off = false; mute.odd = 0; mute.sent = 0; api.carLooks.clear?.(\'self\'); } net = k;\n  }\n\n  let turnLit = false, litStart = 0;\n'),
        ('    steerLight(now); sendHeadlights(strobe);\n',
         '    lookAt(v); steerLight(now); sendHeadlights(strobe);\n'),
        ('    car = c;\n    const id =',
         '    anew(c); car = c = lit9(c);\n    const id ='),
        ('{ hideGL(); restLight(); editorLayer(false); sendHeadlights(NONE); }\n  });',
         '{ setSeen(false); hideGL(); restLight(); editorLayer(false); sendHeadlights(NONE); }\n  });'),
        ('covered(car.state)))) { hideGL();',
         'covered(car.state)))) { setSeen(false); hideGL();'),
    ): s = swap(s, a, b)
    return s


def drivein(s):
    """"""
    for a, b in (
        ("  listen('view', (v) => {\n",
         '  // Driving into the garage or a shop the game shows the car with its own camera ("other"), and a menu may already count as open while the car still rolls in\n  const roll = { p: null, at: -1e9 };\n  function rolling(v) {\n    const p = v.carWorld && v.carWorld.slice(12, 15), now = performance.now(); if (!p) return false;\n    const d = roll.p ? Math.hypot(...sub(p, roll.p)) : 0; if (!roll.p || d > .002) roll.p = p; if (d > .002 && d < 5) roll.at = now;\n    return now - roll.at < 300;\n  }\n  const arriving = (v) => { const go = rolling(v), a = v.state, b = (car && car.state) || {}; return go && Boolean(a.world && a.roam && !a.finished && !b.finished && !a.paused) && !/map/i.test(car && car.screen || \'\'); };\n  function hiddenView(v) { // "other" is hidden only when it looks out of the car itself\n    if (v.camera !== \'other\') return HIDDEN_CAMERAS.has(v.camera);\n    if (v.state.replay) return false; const e = cameraInCar(v); return Math.abs(e[0]) < 2.6 && Math.abs(e[1]) < 1.2 && e[2] < 1.7;\n  }\n  listen(\'view\', (v) => {\n    const come = arriving(v);\n'),
        ('if (car && !setup.open && (!filming(v.state) && (covered(v.state)',
         'if (car && !setup.open && !come && (!filming(v.state) && (covered(v.state)'),
        ('strobe = car.state.menu ? NONE',
         "strobe = car.state.menu || come && v.camera === 'other' ? NONE"),
        ("(!drawing || HIDDEN_CAMERAS.has(v.camera) && !(v.camera === 'other' && v.state.replay))",
         '(!drawing || hiddenView(v))'),
        ('(back || !HIDDEN_CAMERAS.has(v.camera) && cameraInCar(v)[0]',
         '(back || !hiddenView(v) && cameraInCar(v)[0]'),
    ): s = swap(s, a, b)
    return s


def game(mine, names, live, stamp):
    """The finished widget file: the same settings and the same installation as the normal Neon Optics, plus your own lamps."""
    s = fill(patched(), mine, names, live, True); m = re.search(r'(id="nfsu2-widget">)(.*?)(</script>)', s, re.S); M = json.loads(m[2]); M['version'] = '16.10.%d' % stamp
    st = next(x for x in M['settings'] if x['key'] == 'style'); room = 32 - len(st['options'])
    st['options'] = [{'value': k, 'label': ('My lamps: ' + n)[:48]} for k, n in list(names.items())[:room]] + st['options']
    for x in M['settings']:
        h = x.get('help', '')
        if len(h) > 120: x['help'] = SHORT.get(x['key']) or h[:h[:120].rfind('.') + 1] or h[:119] + '…'
        if len(x.get('label', '')) > 48: x['label'] = x['label'][:47] + '…'
    return s[:m.start(2)] + '\n' + json.dumps(M, indent=2, ensure_ascii=False) + '\n' + s[m.end(2):]



SHORT = {'style': 'All packs, front and rear separately: Alt+L or your own key under Shortcuts. For this car only.', 'lights': 'Alt+G or your own key switches it. Running lights only: the game lamps and the road go dark.', 'grille': 'Neon letters in the grille, up to 14. Also in Alt+L. To move them: Alt+P, then the first button.'}


HOOK = '''window.W={guard,PLAN,STYLES,built,show,set:(o)=>{cfg={...cfg,...o}},loadCar,showRear,get shown(){return shown},get rear(){return shownRear},paint(p){paint9=p},fog(o){Object.assign(fog,{on:true,mode:'on'},o);fogDue=true},get fogs(){return fogs},more(id,style,soft){const s=JSON.stringify([id,style,carId]);if(soft&&s===this.m9)return;this.m9=s;more={};for(const k of moreOf())more[k]={...MORE0,pick:k===id?style:'off'};extraDue=true},normal(id){return frameOf(FLEET[MORE[id].end][id].edge).n},get extras(){return extras},FLEET,get ready(){return Boolean(G)},LIBRARY,REAR,finish(){glNow()},carNow(){if(carTimer){clearTimeout(carTimer);carTimer=0;loadCar();}},showBoth(){if(rearDue)showRear();}};'''


def engine():
    """The 3D view page: the real widget code inside a simple stand-in for the game."""
    s = patched(); m = json.loads(re.search(r'id="nfsu2-widget">(.*?)</script>', s, re.S)[1]); base = {x['key']: x['default'] for x in m['settings'] if 'default' in x}; base.update(strobe='off', style='moya', detail='ultra', autoDetail=False, startup=False)
    b = re.search(r'<body>(.*?)<script>(.*?)</script>', s, re.S); js = fill(b[2], {'moya': {'F': {}, 'R': {}}}, {'moya': 'Mine'}).replace('/*@TEST*/', HOOK)
    return '<!doctype html><meta charset=utf-8>%s<link rel=stylesheet href=/web/engine.css>%s<script>window.BASE=%s</script><script src=/web/host.js></script><script>%s</script><script src=/web/engine.js></script>' % (re.search(r'<style>.*?</style>', s, re.S)[0], b[1], json.dumps(base), js)


if __name__ == '__main__': print(len(patched()), len(engine()))
