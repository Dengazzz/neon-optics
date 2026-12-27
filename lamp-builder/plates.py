""""""
import json, os
from lampcore import DEV

NEW_REAR = ('MUSTANGGT', 'ECLIPSE')


GLSL = '''  if(m>=65&&m<=67){ // reflex glass: a field of tiny cube corners under a clear face, amber, ruby or frosted
   vec3 dye=m==65?vec3(1.,.27,.012):m==66?vec3(1.,.022,.022):vec3(.80,.86,.94);vec2 q0=p/.92,h0=vec2(1.,1.732),a0=mod(q0,h0)-h0*.5,b0=mod(q0-h0*.5,h0)-h0*.5,c0=dot(a0,a0)<dot(b0,b0)?a0:b0;
   float wd=fwidth(q0.x)+fwidth(q0.y),kw=smoothstep(.75,.22,wd),an=atan(c0.y,c0.x)+.5236,sec=floor(an/2.0944+.5)*2.0944-.5236;vec2 dir=vec2(cos(sec),sin(sec)),ac=abs(c0);float ed=.5-max(ac.x,dot(ac,vec2(.5,.866))),seam=smoothstep(.0,.10+wd*.5,ed);
   vec3 nn=normalize(n+uAx*vec3(dir*.62*kw,0.));vec3 back=env(normalize(reflect(-v,nn)*vec3(.6,1.,1.)),.16),coat=env(reflect(-v,n),.03);float fr=.045+.955*pow(1.-f,5.),shade=mix(.80,mix(.45,1.,seam)*(.72+.28*dot(dir,vec2(.5,.866))),kw);
   vec3 W=emi(p+na.xy*3.,2.),W3=emi(p,3.);float lamp=m==65?uAmber*.62*smoothstep(uFill+.05,uFill-.05,0.):m==66?uDrl*.16*uPure+uStop*.55:uDrl*.10;
   col=dye*shade*(mix(.040,.30,uDay)+dot(back,vec3(.33))*.85+(W.r+W3.r*.6)*dot(uColor,vec3(.33))*uDrl*.10)+dye*lamp*(.55+.55*shade)+(W.b*.10)*cT*dye+coat*fr*1.1;o=vec4(col,1);return;}
  if(m>=70&&m<=81){ // luminous plates: light runs inside the body, leaves through the whole face and gathers at the cut edge
   int role=(m-70)-(m-70)/4*4,lk=(m-70)/4;float d=max(vUv.y,0.),g0=clamp(vC-1.,0.,1.),ww=fwidth(d)+.015,on=uDrl,face=smoothstep(.15,.75,abs(dot(n,uAx[2])));vec3 tn=uColor;
   if(role==2){tn=uAcc;on=uEyes*.9;}if(role==3){tn=AMB;on=max(uAmber,.12*step(.01,uEyes));}
   if(role==1&&uAmber>0.){float k=step(vUv.x,uFill+.001);tn=mix(tn,AMB,k);on=mix(on,uAmber*.95,k);}
   float red=max(uPure,role==3?1.:0.),fr=.045+.955*pow(1.-f,5.),lip=1.-smoothstep(.55,1.05+ww,d),line=soft(d,2.3,.20+ww),E,hotk;vec3 rf=env(reflect(-v,n),.04),idle;
   if(lk==0){float flow=pow(g0,1.35);E=mix(.10,.86,flow)*(.86+.14*smoothstep(0.,3.,d))+lip*(.40+.55*flow)-line*.10*(.3+flow);hotk=clamp(.02+.50*flow*flow+lip*.34,0.,.70);idle=vec3(.030,.033,.038)*(1.+3.2*uDay)*(.55+.45*g0)+vec3(.05)*lip*(.4+uDay)+env(normalize(refract(-v,n,.7)*vec3(-1.,1.,-1.)),.35)*.06;}
   else if(lk==1){vec2 t=fract(p/.62)-.5;float kd=keep(fwidth(p.x/.62)),dots=mix(1.,.90+.22*smoothstep(.34,.14,length(t)),kd);E=.92*dots*(1.-.30*lip);hotk=.34;idle=vec3(.042,.045,.050)*(1.+3.*uDay)*mix(1.,.85+.3*smoothstep(.34,.14,length(t)),kd);}
   else{float deep=exp(-d*.55);E=lip*2.0+.10+.22*deep+line*.10;hotk=lip*.62;idle=vec3(.005,.006,.007)*(1.+uDay)+env(normalize(refract(-v,n,.68)*vec3(-1.,1.,-1.)),.18)*vec3(.17,.19,.22)*(1.-.4*uDay)+vec3(.07,.08,.09)*lip*(.5+uDay);}
   if(role==3)idle=mix(idle,idle*vec3(1.5,.50,.08)+vec3(.030,.0085,0.),.85);else idle=mix(idle,idle*vec3(1.5,.16,.18)+vec3(.022,.001,.002),uPure);
   vec3 hot=mix(tn,vec3(1),hotk*(1.-.86*red)*(tn.b<.05?.35:1.));E*=mix(.55,1.,face);
   col=idle*(1.-.85*min(on,1.))+hot*on*E*.88+rf*fr*1.15;o=vec4(col,1);return;}
'''


COLLAR = '''        // a collar around the glass: a dark cone with fine bright notches, a chrome lip, and on one side a wide frosted arc
        const cl9 = RE.cl && RE.cl[li]; if (cl9) { const [w1, w2, fins, a0, a1, rl] = cl9, kc = l.Rb / RE.h[li], ri = l.R * 1.03, rs = l.Rb - .9 - w2 * kc, inn = hl ? Math.min(rs, Math.max(ri + 1, Math.max(...pairs(Z.g[hl[0]][0]).map((q) => Math.hypot(q[0] - l.x, q[1] - l.y))) * kc - Z.g[hl[0]][1] * kT - 1.0)) : rs, z0 = -2.1, z1 = -.5, zr = (r) => z0 + (z1 - z0) * (r - ri) / Math.max(.1, inn - ri);
          turn3(c, [[inn + .12, .2, .9, M.aSilver], [inn - .30, .2, 1, M.aSilver], [inn - .42, z1, .6, M.aSilver], [inn - .44, z1, .55, M.aColl], [ri + .55, zr(ri + .55), .5, M.aColl], [ri + .5, z0 + .75, .9, M.aSilver], [ri + .06, z0 + .75, 1, M.aSilver], [ri, z0 - 1.6, .3]], 0, 2 * Math.PI, l);
          if (fins) { const n9 = Math.max(18, Math.round(2 * Math.PI * (ri + inn) / 2 / 1.75)), rA = ri + (inn - ri) * .24, rB = inn - (inn - ri) * .13, dw = .30; for (let k = 0; k < n9; k++) { const an = (k + .5) / n9 * 2 * Math.PI, p0 = l.at(rA, an), p1 = l.at(rB, an), tx = p1[0] - p0[0], ty = p1[1] - p0[1], tl = Math.hypot(tx, ty) || 1, nx = -ty / tl * dw, ny = tx / tl * dw, P9 = (p, s, z) => along(along(along(c, A, (p[0] + nx * s) * u), B, (p[1] + ny * s) * u), F, z * u), h = .55, ZA = zr(rA), ZB = zr(rB), up = unitVector(along(side(p0[2], p0[3]).map((v) => v * -.10), F, 1));
              g.quad(g.add(P9(p0, -.7, ZA + h), up, 0, 1, M.aSilver + OWN), g.add(P9(p1, -1, ZB + h), up, 0, 1, M.aSilver + OWN), g.add(P9(p1, 1, ZB + h), up, 0, 1, M.aSilver + OWN), g.add(P9(p0, .7, ZA + h), up, 0, 1, M.aSilver + OWN));
              for (const s of [-1, 1]) { const nn = unitVector(along(side(nx * s, ny * s), F, .25)); g.quad(g.add(P9(p0, s * .7, ZA + h), nn, 0, .8, M.aEdge + OWN), g.add(P9(p1, s, ZB + h), nn, 0, .8, M.aEdge + OWN), g.add(P9(p1, s, ZB - .3), nn, 0, .2, M.aEdge + OWN), g.add(P9(p0, s * .7, ZA - .3), nn, 0, .2, M.aEdge + OWN)); }
              const ne = side(-p0[2], -p0[3]); g.quad(...[[-.7, h], [.7, h], [.7, -.3], [-.7, -.3]].map(([s, z]) => g.add(P9(p0, s, ZA + z), ne, 0, .7, M.aEdge + OWN))); } }
          if (w2 > 0) { const r0 = rs + .35, r1 = l.Rb - .35, m = Math.max(r1 - r0, 1), n = SEG(72), full = a1 - a0 > 6.28, code = rl < 0 ? M.aFrost + OWN : 70 + rl, zt = 1.5; turn3(c, [[l.Rb - .25, .1, .6, M.aColl], [rs, .1, .5, M.aColl]], 0, 2 * Math.PI, l);
            const rowsC = [[r1, zt - .9, 0, 0], [r1 - .22, zt - .2, .15, .7], [r1 - .7, zt, .7, 1], [(r0 + r1) / 2, zt + .15, m / 2, 1], [r0 + .7, zt, .7, 1], [r0 + .22, zt - .2, .15, -.7], [r0, zt - .9, 0, 0]], ids = rowsC.map(([r, z, d, t], e) => Array.from({ length: n + 1 }, (_, k) => { const a = a0 + (a1 - a0) * k / n, w = l.at(r, a), sd = e < 3 ? 1 - t * .85 : e > 3 ? -(1 - Math.abs(t) * .85) : 0, dn = full ? d : Math.min(d, Math.min(k, n - k) / n * (a1 - a0) * r), gg = full ? .75 : .30 + .70 * Math.sin(Math.PI * k / n); return g.add(along(along(along(c, A, w[0] * u), B, w[1] * u), F, z * u), unitVector(along(side(w[2], w[3]).map((v) => v * sd), F, 1 - Math.abs(sd) * .8)), rl < 0 ? 0 : .5, rl < 0 ? .95 : dn, code, 1 + gg); }));
            for (let e = 0; e < rowsC.length - 1; e++) for (let k = 0; k < n; k++) g.quad(ids[e][k], ids[e][k + 1], ids[e + 1][k + 1], ids[e + 1][k]);
            turn3(c, [[r1, zt - .9, .8, M.aSilver], [r1 + .28, zt - .7, 1, M.aSilver], [r1 + .30, -.6, .5]], a0, a1, l); turn3(c, [[r0 - .30, -.4, .5, M.aSilver], [r0 - .28, zt - .7, 1, M.aSilver], [r0, zt - .9, .8]], a0, a1, l);
            if (!full) for (const a of [a0, a1]) { const p0 = l.at(r0 - .3, a), p1 = l.at(r1 + .3, a), s = a === a0 ? -1 : 1, nn = side(-p0[3] * s, p0[2] * s); g.quad(...[[p0, zt - .1], [p1, zt - .1], [p1, -.6], [p0, -.6]].map(([p, z]) => g.add(along(along(along(c, A, p[0] * u), B, p[1] * u), F, z * u), nn, 0, .8, M.aSilver + OWN))); }
            if (rl >= 0 && rl !== 3) for (let k = 0; k < 3; k++) { const w = l.at((r0 + r1) / 2, a0 + (a1 - a0) * (k + .5) / 3); spots.push(along(along(along(c, A, w[0] * u), B, w[1] * u), F, 2 * u)); }
            if (rl >= 0) map.push(['DTAM'[rl], [...Array.from({ length: 25 }, (_, k) => l.rim(r1, a0 + (a1 - a0) * k / 24)), ...Array.from({ length: 25 }, (_, k) => l.rim(r0, a1 - (a1 - a0) * k / 24))], null]); } }
'''

PLATES = '''      // luminous plates: a solid piece of light guide with a rounded cut edge, standing on a dark carrier
      const SG = (RE.gp || []).length ? skin(T0, 2) : null; for (const [rg, d, code, lo, hi, way, gd, th] of RE.gp || []) { const RR = rg.map(ring), depthIn = (p) => RR.reduce((m, f, i) => Math.min(m, i ? -f(p[0], p[1]) : f(p[0], p[1])), 1e9), R0 = pairs(rg[0]), try9 = [...spread(R0, true, 2)]; { const xs = R0.map((p) => p[0]), ys = R0.map((p) => p[1]); for (let x = Math.min(...xs); x < Math.max(...xs); x += 2.5) for (let y = Math.min(...ys); y < Math.max(...ys); y += 2.5) if (depthIn([x, y]) > .4) try9.push([x, y]); }
        const free9 = try9.filter((p) => read(DO, p[0], p[1]) > .8), lift = Math.max(0, ...free9.map((p) => (lowest(p) - read(T0, p[0], p[1])) / u + d + th + .5)), t9 = (p) => Math.min(read(T0, p[0], p[1]) - (d - lift) * u, read(GL, p[0], p[1]) - 1.1 * u), run9 = (p) => { const t = clamp((p[0] - lo) / Math.max(1, hi - lo), 0, 1); return way === 1 ? 1 - t : way === 2 ? Math.abs(2 * t - 1) : way === 3 ? 1 - Math.abs(2 * t - 1) : way === 4 ? 0 : t; }, gr = (p) => clamp((p[0] * gd[0] + p[1] * gd[1] - gd[2]) / Math.max(.5, gd[3] - gd[2]), 0, 1);
        for (const r of [rg]) sheet(r, { t: t9, n: SG.n }, code, () => .9, { roll: .55, wall: Math.min(1.5, th * .6), fine: 1.7, em: code, uv: (p) => [run9(p), Math.max(0, depthIn(p)), 1.0001 + gr(p) * .999], skirt: (r9, top) => { const base9 = r9.map((p) => Math.min(lowest(p) - .5 * u, t9(p) - th * u)); band(r9, true, top.map((t) => t - Math.min(1.4, th * .55) * u), base9, { sk: 0, body: M.aColl }); } });
        if (code < 70) continue; const role = (code - 70) % 4, c9 = try9.filter((p) => depthIn(p) > .3); if (role !== 3) for (let k = 0; k < 5; k++) { const p = c9[Math.floor((k + .5) / 5 * c9.length)]; if (p) spots.push(at(Q(p), t9(p) + 1 * u)); } map.push(['DTAM'[role], R0, null]); }
'''


def parts(s, swap):
    s = swap(s, 'const spots = [], map = [];', ''); s = swap(s, '    const RE = Z.re, OWN = 100;', '    const spots = [], map = [], RE = Z.re, OWN = 100;')
    s = swap(s, 'lBack: 64 }', 'lBack: 64, aAmb: 65, aRub: 66, aFrost: 67, aSilver: 68 }')
    s = swap(s, 'M.aFloor, M.aRib], ZM', 'M.aFloor, M.aRib, M.aAmb, M.aRub, M.aFrost, M.aSilver], ZM')
    s = swap(s, '  if(m==52){ // one cup', GLSL + '  if(m==52){ // one cup')
    s = swap(s, '  else if(m==41){float w=vUv.y/2.4', '  else if(m==68){alb=vec3(.020);f0=vec3(.86,.88,.92);rough=.16;} // bright chrome\n  else if(m==41){float w=vUv.y/2.4')
    s = swap(s, 'if(own&&m!=41){f0*=', 'if(own&&m!=41&&m!=68){f0*=')
    s = swap(s, '(m==40?strips(r,rough)*.55:', '(m==40||m==68?strips(r,rough)*(m==68?.80:.55):')
    s = swap(s, '(m==40?1.5:m==41?1.9:m==49?1.0', '(m==40||m==68?1.5:m==41?1.9:m==49?1.0')

    s = swap(s, 'bend = () => 1, skirt = null } = {}) => {', 'bend = () => 1, skirt = null, uv = null } = {}) => { const U9 = (q, v, m) => { const x = uv ? uv(q) : [q[0], v, 1]; return [x[0], x[1], m + OWN, x[2]]; };')
    s = swap(s, 'g.quad(g.add(pt(r[i], ia, x), nn(fa, na, x), r[i][0], v, em + OWN), g.add(pt(r[j], ib, x), nn(fb, nb, x), r[j][0], v, em + OWN), g.add(pt(r[j], ib, y), nn(fb, nb, y), r[j][0], v, em + OWN), g.add(pt(r[i], ia, y), nn(fa, na, y), r[i][0], v, em + OWN)); }',
             'if (uv) { const mx = (p, q, x) => { const a = Math.sin(x * Math.PI / 2); return [q[0] + (p[0] - q[0]) * a, q[1] + (p[1] - q[1]) * a]; }; g.quad(g.add(pt(r[i], ia, x), nn(fa, na, x), ...U9(mx(r[i], ia, x), v, em)), g.add(pt(r[j], ib, x), nn(fb, nb, x), ...U9(mx(r[j], ib, x), v, em)), g.add(pt(r[j], ib, y), nn(fb, nb, y), ...U9(mx(r[j], ib, y), v, em)), g.add(pt(r[i], ia, y), nn(fa, na, y), ...U9(mx(r[i], ia, y), v, em))); } else g.quad(g.add(pt(r[i], ia, x), nn(fa, na, x), r[i][0], v, em + OWN), g.add(pt(r[j], ib, x), nn(fb, nb, x), r[j][0], v, em + OWN), g.add(pt(r[j], ib, y), nn(fb, nb, y), r[j][0], v, em + OWN), g.add(pt(r[i], ia, y), nn(fa, na, y), r[i][0], v, em + OWN)); }')
    s = swap(s, 'g.quad(g.add(a, wa, r[i][0], v * .6, mat + OWN), g.add(b, wb, r[j][0], v * .6, mat + OWN), g.add(along(b, F, -wall * u), wb, r[j][0], .04, mat + OWN), g.add(along(a, F, -wall * u), wa, r[i][0], .04, mat + OWN));',
             'if (uv) g.quad(g.add(a, wa, ...U9(r[i], v, mat)), g.add(b, wb, ...U9(r[j], v, mat)), g.add(along(b, F, -wall * u), wb, ...U9(r[j], v, mat)), g.add(along(a, F, -wall * u), wa, ...U9(r[i], v, mat))); else g.quad(g.add(a, wa, r[i][0], v * .6, mat + OWN), g.add(b, wb, r[j][0], v * .6, mat + OWN), g.add(along(b, F, -wall * u), wb, r[j][0], .04, mat + OWN), g.add(along(a, F, -wall * u), wa, r[i][0], .04, mat + OWN));')
    s = swap(s, 'ids.set(k, g.add(put(p), s.n(p), p[0], ao(p), mat + OWN)); return ids.get(k); };\n        const put2', 'ids.set(k, uv ? g.add(put(p), s.n(p), ...U9(p, 1, mat)) : g.add(put(p), s.n(p), p[0], ao(p), mat + OWN)); return ids.get(k); };\n        const put2')

    s = swap(s, '...(RE.tc || []).map((c) => [c[0], 0, 0, 0, c[3]])]) {', '...(RE.tc || []).map((c) => [c[0], 0, 0, 0, c[3]]), ...(RE.gp || []).map((c) => [c[0][0].map((v) => v / 10), 0, 0, 0, c[1]])]) {')
    s = swap(s, '...(RE.tc || []).map((t) => t[3] + 6), ', '...(RE.tc || []).map((t) => t[3] + 6), ...(RE.gp || []).map((t) => t[1] + 6), ')
    s = swap(s, '      // baffles: thin rigid walls', PLATES + '      // baffles: thin rigid walls')
    s = swap(s, '        for (const an of (RE.ea && RE.ea[li]) || []) { // three ears', COLLAR + '        for (const an of (RE.ea && RE.ea[li]) || []) { // three ears')
    s = swap(s, 'if (!hl) lathe9(c, st, MAT[ZM[2]], false);', 'if (!hl && !(RE.cl && RE.cl[li])) lathe9(c, st, MAT[ZM[2]], false);')
    s = swap(s, 'l.hk = l.Rb / RE.h[li];\n', 'l.hk = l.Rb / RE.h[li]; const cc9 = RE.cl && RE.cl[li];\n')
    s = swap(s, "[i1 - .35, .55, 1, M.aEdge], [Math.max(l.R * 1.005, i1 - .7), .3, .9, MAT[ZM[2]]], [l.R * 1.0, -1.6, .6, MAT[ZM[2]]], [l.R * 1.0, -6, .1]]", "[i1 - .35, .55, 1, M.aEdge], ...(cc9 ? [[i1 - .5, .3, .6]] : [[Math.max(l.R * 1.005, i1 - .7), .3, .9, MAT[ZM[2]]], [l.R * 1.0, -1.6, .6, MAT[ZM[2]]], [l.R * 1.0, -6, .1]])]")
    return s


def rear(s, swap, pack, unpack):
    """"""
    out = DEV; L = json.load(open(os.path.join(out, 'new_rear.json'))); FL = json.load(open(os.path.join(out, 'fleet.json')))['R']; A = json.load(open(os.path.join(out, 'aero.json')))
    J = lambda v: json.dumps(v, separators=(',', ':'))
    round5 = lambda v: [round5(x) for x in v] if isinstance(v, list) else {k: round5(x) for k, x in v.items()} if isinstance(v, dict) else round(v, 5) if isinstance(v, float) and abs(v) < 100 else v
    code = "  Object.assign(REAR, %s); Object.assign(FLEET.R, %s); for (const [k, v] of Object.entries(%s(%s))) if (AERO[k]) Object.assign(AERO[k].R, v.R);\n" % (J(round5(L)), J({c: FL[c] for c in NEW_REAR}), unpack, J(pack({k: {'F': {}, 'R': {c: A[k]['R'][c] for c in NEW_REAR if c in A[k]['R']}} for k in A})))
    i = s.index('  const REAR = {'); j = s.index('\n', i) + 1; return s[:j] + code + s[j:]
