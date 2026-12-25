"""The widget for the builder and for the game: takes the latest Neon Optics and adds your own lamps."""
import json, os, re
from lampcore import DEV
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(DEV, 'neon-optics-base.html')
import projector


def swap(s, old, new, n=1):
    assert s.count(old) == n, (s.count(old), old[:90]); return s.replace(old, new)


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
    s = swap(s, "    return { spots, map, T };\n", "    if (!spots.length) spots.push(P3([Z.n / 2, (Z.h || 40) / 2], 400)); // an empty housing without a single tube\n    return { spots, map, T };\n")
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
    # front lamps sit 30 mm higher in the game; the rear ones and the grille text are not touched
    s = swap(s, "const NUDGE = [.011, 0, -.0438];", "const NUDGE = [.011, 0, -.0438], RAISE = .030;")
    s = swap(s, "pts: (own ? own.edge : line).map((p) => p.map((x, i) => x + d[i])) };", "pts: (own ? own.edge : line).map((p) => p.map((x, i) => x + d[i] + (own && i === 2 ? RAISE : 0))) };")
    # the height a player has set before this version stays where it was
    s = swap(s, "for (const x of ['rear', 'sign']) if (k && k[x]) kept[x] = k[x];", "if (k && !k.raised && kept.up) kept.up -= RAISE * 1000; for (const x of ['rear', 'sign']) if (k && k[x]) kept[x] = k[x];")
    s = swap(s, "noted(JSON.stringify({ size, tube, eye, up,", "noted(JSON.stringify({ raised: 1, size, tube, eye, up,")
    # the edge of the lens bowl hides under the plate instead of poking through it as a thin arc
    s = swap(s, "return P3([x + r * Math.cos(a), y + r * Math.sin(a)], 9.2); }", "return P3([x + r * Math.cos(a), y + r * Math.sin(a)], 10.6); }")
    # chamfers turned away from the eye do not shine: otherwise a dotted line runs along the edges
    s = swap(s, "int m=int(vM+.5);vec3 v=normalize(uEye-vP),n=normalize(vN);if(dot(n,v)<0.)n=-n;", "int m=int(vM+.5);vec3 v=normalize(uEye-vP),n=normalize(vN);float turned=m==40||m==41?smoothstep(.04,.30,dot(n,v)):1.;if(dot(n,v)<0.)n=-n;")
    s = swap(s, " // a curved or patterned surface inside one pixel gets rougher instead of glittering\n", " f0*=turned;rough=mix(1.,rough,turned);occ*=mix(.1,1.,turned);add*=turned;\n // a curved or patterned surface inside one pixel gets rougher instead of glittering\n")
    s = assembled(s)
    s = detail(s)
    s = projector.lens(s, swap)
    return s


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
    s = swap(s, "    return { spots, map, T };\n", "    return { sp: RS && RS.sp, spots, map, T, ec: Z.ec, gl: Z.gl, plate: RS && RS.plate, tr: RS && RS.tr || [], wl: RE && RE.wl || [], rb: RE && RE.rb || [1, 0, 2.2], lz: Z.inf && Z.inf.length || Z.open ? [] : Z.eye.map((e, i) => [e[0], e[1], e[2] * kE, Z.er && Z.er[i] ? Z.er[i] : Z.eye.length === 1 ? 3 : i === Z.eye.length - 1 ? 1 : 2, RE ? RS.lens[i].t : T(Q([e[0], e[1]]), 13)]) };\n")
    s = swap(s, "zoneSpots.push(...x.spots); aero = {", "zoneSpots.push(...x.spots); aero = { sp: x.sp || { pt: (p, d) => at(Q(p), x.T(Q(p), d)), flat: (c, r, p, d) => at(Q(p), x.T(Q(c), d)), front: () => -6, back: 40 }, ec: x.ec || [], plate: x.plate, tr: x.tr || [], wl: x.wl || [], rb: x.rb || [1, 0, 2.2], lz: x.lz || [], gl: x.gl === undefined ? 1 : x.gl,")
    # shader of the parts
    s = swap(s, "int m=int(vM+.5);vec3 v=", "int m=int(vM+.5),li=-1;bool own=false;if(m>=200){li=m/200-1;m-=200*(li+1);}else if(m>=100){own=true;m-=100;}vec3 v=")
    s = swap(s, "uniform sampler2D uTex;uniform highp sampler2DArray uMap;", "uniform sampler2D uTex;uniform vec4 uGlow[6],uLens[6],uTray[3],uWall[8];uniform vec2 uTrayR[3];uniform vec3 uRib;uniform highp sampler2DArray uMap;")
    s = swap(s, "uniform mat3 uAx,uLx;uniform vec4 uBox,uPl,uMs;\n", "uniform mat3 uAx,uLx;uniform vec4 uBox,uPl,uMs;\n// a baffle between the point and the light keeps the light out\nfloat dam(vec2 p,vec2 l){float o=1.;vec2 d=l-p;for(int i=0;i<8;i++){vec4 W=uWall[i];vec2 e=W.zw-W.xy;if(dot(e,e)<.01)break;float q=d.x*e.y-d.y*e.x;if(abs(q)<1e-4)continue;vec2 a=W.xy-p;float t=(a.x*e.y-a.y*e.x)/q,s=(a.x*d.y-a.y*d.x)/q;o*=1.-.9*smoothstep(.01,.05,t)*smoothstep(1.,.96,t)*smoothstep(-.03,.03,s)*smoothstep(1.03,.97,s);}return o;}\n")
    s = swap(s, "  col+=tone*on*(up*(", "  float dem=0.;if(li>=0&&uGlow[li].w>.5){tone=uGlow[li].rgb;if(uGlow[li].w>1.5)dem=step(.01,uEyes);}\n  col+=tone*dem*(1.-.6*min(on,1.))*(.10+.55*exp(-rr*1.8)+1.3*exp(-rr*16.));\n  col+=tone*on*(up*(")
    s = swap(s, "ao*=1.-.55*sh.w; // each layer throws its shadow on the ones below", "ao*=1.-.55*sh.w;if(own)ao=vUv.y; // each layer throws its shadow on the ones below")
    s = swap(s, "occ=mix(1.,.25,smoothstep(0.,26.,vUv.y));}\n  else if(m==42)", "occ=own?1.:mix(1.,.25,smoothstep(0.,26.,vUv.y));}\n  else if(m==42)")
    s = swap(s, "+SHINE(S)*(Fr*1.5+.02)*near*(m==39?.34:m==51?.45:m==49?.8:1.)*(.12+.88*occ);", "+SHINE(S)*(Fr*1.5+.02)*near*(m==39?.34:m==51?.45:m==49?.8:1.)*(.12+.88*occ);\n  if(own){vec3 W1=emi(p+na.xy*7.,3.),W2=emi(p+na.xy*3.,2.);add+=(SHINE(W1)*.8+SHINE(W2)*.5)*(m==39?.030:m==40?.024:.026)*(.25+.75*ao)*(.45+.55*max(na.z,0.));\n   for(int i=0;i<6;i++){vec4 L=uLens[i];if(L.w<.5)continue;float on=min(1.3,L.w<1.5?uLow:L.w<2.5?uHigh:max(uLow,uHigh));vec3 t=uGlow[i].w>.5?uGlow[i].rgb:vec3(.93,.97,1.);if(uGlow[i].w>1.5)on=max(on,.6*step(.01,uEyes));float d=max(0.,length(p-L.xy)-L.z);add+=t*on*(.055*exp(-d*.45)*smoothstep(-.3,.6,length(p-L.xy)-L.z*.99+.3)+.018*exp(-d*.09))*(.3+.7*ao)*dam(p,L.xy);}\n   for(int i=0;i<3;i++){if(uTrayR[i].y<.5)continue;vec4 L=uTray[i];float kd=uTrayR[i].y,am=kd<2.5?uAmber:0.;vec3 t=am>0.?AMB*am:kd<1.5?vec3(0.):uColor*uDrl;if(t.r+t.g+t.b<.002)continue;vec2 e=(L.zw-L.xy)*(am>0.?clamp(uFill,.05,1.):1.),c=L.xy+e*clamp(dot(p-L.xy,e)/max(dot(e,e),.01),0.,1.);float d=max(0.,length(p-c)-uTrayR[i].x);add+=t*(.085*exp(-d*.30)+.020*exp(-d*.08))*(.25+.75*ao)*dam(p,c);}}")
    s = swap(s, "  occ*=ao;vec3 dn=fwidth(n);", "  if(m==53||m==54){vec2 dr=uRib.xy;float h=dot(p,dr);if(m==54){float b=1e9;for(int i=0;i<6;i++){vec4 L=uLens[i];if(L.w<.5)continue;float d=length(p-L.xy)-L.z;if(d<b){b=d;dr=normalize(p-L.xy+1e-5);h=d;}}}\n   float q=h/uRib.z,w=fwidth(q),kw=keep(w),x=fract(q)-.5;if(m==54)kw*=1.-smoothstep(.8,1.6,w);n=normalize(n+uAx*vec3(dr,0.)*x*1.35*kw);alb=vec3(.012,.0125,.0135);f0=vec3(.085,.088,.095);rough=.30;occ*=mix(.72,1.-.75*smoothstep(.34,.5,abs(x)),kw);} // fluted mask: rounded grooves, straight or around the lens\n  if(m>=55&&m<=57){vec3 ax=uAx*vec3(0.,0.,1.),tg=normalize(cross(n,ax)+1e-5);float a=vUv.x/1.8,b=z/1.8,w=max(fwidth(a),fwidth(b)),kw=keep(w);vec2 c=m==55?vec2(fract(a)-.5,0.):m==56?vec2(0.,fract(b)-.5):fract(vec2(a+b,a-b)*.5)-.5;vec2 k=m==57?vec2(c.x+c.y,c.x-c.y)*.8:c;n=normalize(n+(tg*k.x+ax*k.y)*1.9*kw);float e=max(abs(c.x),abs(c.y));alb=vec3(.011,.0115,.0125);f0=vec3(.095,.098,.106);rough=.30;occ*=mix(.7,1.-.8*smoothstep(.32,.5,e),kw);} // finished sides: flutes, steps, knurl\n  if(own&&m==39){alb=vec3(.010,.0105,.0115);f0=vec3(.060,.063,.070);rough=.34;}\n  if(own&&m!=41){f0*=mix(1.,.42,uDay);alb*=mix(1.,.5,uDay);}\n  occ*=ao;vec3 dn=fwidth(n);")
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
    s = swap(s, "const GLASS = COMMON + `void main(){tone();", "const GLASS = COMMON + `uniform highp sampler2DArray uMap;uniform mat3 uAx,uLx;uniform vec4 uBox,uMs;uniform float uInner,uLensT[6];uniform vec4 uGlow[6],uLens[6];\nvec3 emi(vec2 p,float s){vec2 t=(p+uMs.z)/uMs.xy;float a=floor(s);return mix(texture(uMap,vec3(t,a)),texture(uMap,vec3(t,min(a+1.,3.))),s-a).rgb;}\nvoid main(){tone();")
    s = swap(s, "+vec3(.002)*ink;o=vec4(c,max(", """+vec3(.002)*ink;
 if(uInner>.001){vec3 g=vL*uLx,va=v*uAx,na=n*uAx;vec2 p=(g.xy-uBox.xy)/uBox.z,sl=va.xy/max(va.z,.35),b=na.xy/max(na.z,.35);float gr=1.-max(dot(n,v),0.),fi=.05+.95*gr*gr*gr;
  vec3 cT=uAmber>0.?mix(uColor*uDrl,vec3(1.,.25,.008)*uAmber,smoothstep(0.,.6,uFill)):uColor*uDrl;
  vec2 q=p-sl*24.+b*10.;vec3 haze=emi(p+b*3.,3.)*.005+emi(p+b*3.,2.)*.005,ghost=(emi(q,.5)*.17+emi(q-sl*7.,1.2)*.08)*(fi+.35),lip=emi(p,3.)*.20*exp(-max(vC,0.)*70.),e=(haze+ghost+lip)*uInner;
  c+=e.r*uColor*uDrl+e.g*uAcc*uEyes*.9+e.b*cT;
  // the lens beam passes through the plastic: a bright spot opposite the lens, a pale circle of the second reflection and a long soft halo
  for(int i=0;i<6;i++){vec4 L=uLens[i];if(L.w<.5)continue;float on=min(1.3,L.w<1.5?uLow:L.w<2.5?uHigh:max(uLow,uHigh));vec3 t=uGlow[i].w>.5?uGlow[i].rgb:vec3(.93,.97,1.);if(uGlow[i].w>1.5)on=max(on,.6*step(.01,uEyes));if(on<.01)continue;
   vec2 look=sl*(g.z-uLensT[i])/uBox.z,h=(p-look+b*2.-L.xy)/L.z,r=(p-look*.62+b*8.-L.xy)/(L.z*.8),w=(p-look*.25+b*2.-L.xy)/L.z;float d=length(h),k=length(r);
   c+=t*on*uInner*(.030*exp(-d*d*.8)+.045*exp(-d*.80)+.022*exp(-dot(w,w)*.5)+.045*smoothstep(1.25,.55,k)*(fi+.55)+.05*exp(-abs(h.y)*7.)*exp(-abs(h.x)*.55));}}
 o=vec4(c,max(""")
    s = swap(s, "      if (u.uMap) { gl.activeTexture(gl.TEXTURE4);", "      if (u.uGlow) { const all = linear(cfg.lensColor || '#ffffff'), dyed = (cfg.lensColor || '#ffffff').toLowerCase() !== '#ffffff', w = cfg.lensAlways ? 2 : dyed ? 1 : 0; gl.uniform4fv(u.uGlow, Array.from({ length: 6 }, (_, i) => { const c = aero && aero.ec[i]; return c ? [...linear('#' + c.slice(0, 3).map((x) => x.toString(16).padStart(2, '0')).join('')), flash ? 0 : c[3]] : [...all, flash ? 0 : w]; }).flat()); }\n      if (u.uLens) gl.uniform4fv(u.uLens, Array.from({ length: 6 }, (_, i) => (aero && aero.lz[i]) || [0, 0, 1, 0]).flatMap((x) => x.slice(0, 4))); if (u.uLensT) gl.uniform1fv(u.uLensT, Array.from({ length: 6 }, (_, i) => (aero && aero.lz[i] ? aero.lz[i][4] : 0)));\n      if (u.uTray) { gl.uniform4fv(u.uTray, [0, 1, 2].flatMap((i) => (aero && aero.tr[i] ? aero.tr[i].slice(0, 4) : [0, 0, 0, 0]))); gl.uniform2fv(u.uTrayR, [0, 1, 2].flatMap((i) => (aero && aero.tr[i] ? aero.tr[i].slice(4, 6) : [1, 0]))); }\n      if (u.uWall) gl.uniform4fv(u.uWall, Array.from({ length: 8 }, (_, i) => (aero && aero.wl[i]) || [0, 0, 0, 0]).flat()); if (u.uRib) gl.uniform3fv(u.uRib, aero ? aero.rb : [1, 0, 2.2]);\n      if (u.uInner) gl.uniform1f(u.uInner, aero && aero.box ? aero.gl * clamp(cfg.coverGlow === undefined ? 1 : Number(cfg.coverGlow), 0, 3) : 0);\n      if (u.uMap) { gl.activeTexture(gl.TEXTURE4);")
    m = re.search(r'(id="nfsu2-widget">)(.*?)(</script>)', s, re.S); M = json.loads(m[2]); at = next(i for i, x in enumerate(M['settings']) if x['key'] == 'accent') + 1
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
    s = s.replace("'Neon Optics 16.3: '", "'Neon Optics 16.5: '")
    return s


def fill(s, mine, names, live=None):
    j = lambda x: json.dumps(x, separators=(',', ':'), ensure_ascii=False).replace('</', '<\\/')
    for tag, v in (('MINE', mine), ('NAMES', names), ('LIVE', live)): s = re.sub(r'/\*%s\*/.*?/\*%s\*/' % (tag, tag), lambda _: j(v), s, count=1, flags=re.S)
    return s


def game(mine, names, live, stamp):
    """The finished widget file: the same settings and the same installation as the normal Neon Optics, plus your own lamps."""
    s = fill(patched(), mine, names, live); m = re.search(r'(id="nfsu2-widget">)(.*?)(</script>)', s, re.S); M = json.loads(m[2]); M['version'] = '16.5.%d' % stamp
    st = next(x for x in M['settings'] if x['key'] == 'style'); room = 32 - len(st['options'])
    st['options'] = [{'value': k, 'label': ('My lamps: ' + n)[:48]} for k, n in list(names.items())[:room]] + st['options']
    return s[:m.start(2)] + '\n' + json.dumps(M, indent=2, ensure_ascii=False) + '\n' + s[m.end(2):]


HOOK = '''window.W={guard,PLAN,STYLES,built,show,set:(o)=>{cfg={...cfg,...o}},loadCar,showRear,get shown(){return shown},get rear(){return shownRear},get ready(){return Boolean(G)},LIBRARY,REAR,finish(){glNow()},carNow(){if(carTimer){clearTimeout(carTimer);carTimer=0;loadCar();}},showBoth(){if(rearDue)showRear();}};'''


def engine():
    """The 3D view page: the real widget code inside a simple stand-in for the game."""
    s = swap(patched(), 'RAISE = .030;', 'RAISE = 0;'); m = json.loads(re.search(r'id="nfsu2-widget">(.*?)</script>', s, re.S)[1]); base = {x['key']: x['default'] for x in m['settings'] if 'default' in x}; base.update(strobe='off', style='moya', detail='ultra', autoDetail=False, startup=False)
    b = re.search(r'<body>(.*?)<script>(.*?)</script>', s, re.S); js = fill(b[2], {'moya': {'F': {}, 'R': {}}}, {'moya': 'Mine'}).replace('/*@TEST*/', HOOK)
    return '<!doctype html><meta charset=utf-8>%s<link rel=stylesheet href=/web/engine.css>%s<script>window.BASE=%s</script><script src=/web/host.js></script><script>%s</script><script src=/web/engine.js></script>' % (re.search(r'<style>.*?</style>', s, re.S)[0], b[1], json.dumps(base), js)


if __name__ == '__main__': print(len(patched()), len(engine()))
