  // ---- The bumper in front of the rear lamps. The body around each lamp, ring by ring (its usual height over all the bumpers and wide kits of this car, the game does not say which one is on) ----
  function brim(e) {
    const id = e.panel ? e.extra : carId.split('.')[0], lip = BRIM.lip[id], line = lip && (e.panel ? PANEL9.edge : (FLEET.R[id] || {}).edge); if (!lip || !line) return null;
    const d = e.panel ? fineTune() : Array.isArray(shift) && shift.length === 3 && shift.every(Number.isFinite) ? shift : [0, 0, 0], key = 'b' + id + [d[0], d[2]].join(); if (e.visor && e.visor.key === key) return e.visor.mesh;
    if (e.visor) { e.visor.mesh.free(); e.visor = null; }
    const N9 = BRIM.n, at = [0]; line.forEach((p, i) => at.push(at[i] + Math.hypot(...sub(line[(i + 1) % line.length], p)))); let j = 0;
    const E = Array.from({ length: N9 }, (_, i) => { const s = i * at[line.length] / N9; while (at[j + 1] < s) j++; const a = line[j]; return along(a, sub(line[(j + 1) % line.length], a), (s - at[j]) / (at[j + 1] - at[j] || 1)); }), c = [0, 1, 2].map((k) => E.reduce((s, p) => s + p[k], 0) / N9);
    let n = [0, 0, 0]; E.forEach((p, i) => { const q = cross(sub(p, c), sub(E[(i + 1) % N9], c)); n = n.map((x, k) => x + q[k]); }); n = unitVector(n[0] > 0 ? n : n.map((x) => -x));
    let O = E.map((_, i) => unitVector(cross(sub(E[(i + 1) % N9], E[(i + N9 - 1) % N9]), n))); if (O.reduce((s, o, i) => s + dot(o, sub(E[i], c)), 0) < 0) O = O.map((o) => o.map((x) => -x));
    const g = new Mesh(); BRIM.ring.forEach((r, k) => E.forEach((p, i) => { const q = along(along(p, O[i], r / 1000), n, lip[k][i] * .002); g.add([q[0] - d[0], q[1], q[2] + d[2]], [0, 0, 1], 0, 0, 0); }));
    for (let k = 0; k < BRIM.ring.length - 1; k++) for (let i = 0; i < N9; i++) { const a = k * N9 + i, b = k * N9 + (i + 1) % N9; g.quad(a, b, b + N9, a + N9); }
    g.n = g.i.length; e.visor = { key, mesh: upload(g) }; return e.visor.mesh;
  }

  // ---- Eclipse: the panel between the rear lamps with a glowing frame, the name and the ring of the lock ----
  const PANEL9 = { y: .300, z0: .606, z1: .731, at: (y, z) => { const a = Math.abs(y); return (a < .19 ? 2.0505 - a / .19 * .0095 : 2.041 - (a - .19) / .106 * .012) + (z - .604) / .128 * .0095; } };
  PANEL9.edge = [...[.3, .19, 0, -.19, -.3].map((y) => [y, .606]), ...[-.3, -.19, 0, .19, .3].map((y) => [y, .731])].map(([y, z]) => [PANEL9.at(y, z), y, z]);
  if (!MORE['ECLIPSE.panel']) MORE['ECLIPSE.panel'] = { name: 'Glowing panel', end: 'R', panel: true };
  function panelMesh() {
    const g = new Mesh(), Y = [-.3, -.245, -.19, -.095, 0, .095, .19, .245, .3], { y, z0, z1, at } = PANEL9;
    for (const z of [z0, z1]) for (const q of Y) { const n = unitVector([1, -(at(q + .06, z) - at(q - .06, z)) / .12, -.074]); g.add([at(q, z) + .0025, q, z], n, (y - q) / (2 * y), (z1 - z) / (z1 - z0), 0); }
    for (let i = 0; i < Y.length - 1; i++) g.quad(i, i + 1, i + 1 + Y.length, i + Y.length); g.n = g.i.length; return upload(g);
  }
  // red channel: the bright lines, green: their light inside the glass, blue: the bodies of the letters
  const LOOK9 = { full: 'fnr', fname: 'fn', text: 'nr', name: 'n', frame: 'f' }, HIT9 = [['bright', 'Everything brighter'], ['frame', 'Frame lights up'], ['name', 'Name lights up'], ['fill', 'Whole panel fills'], ['flash', 'Three flashes, then steady'], ['none', 'No reaction']]; // f frame, n name, r ring of the lock
  function panelTexture(kind) {
    const W = 2048, H = 432, k = W / 600, box = () => { const c = document.createElement('canvas'), q = c.getContext('2d'); c.width = W; c.height = H; q.fillStyle = '#000'; q.fillRect(0, 0, W, H); q.lineCap = 'square'; q.lineJoin = 'round'; return [c, q]; }, [cl, l] = box(), [cb, b] = box();
    for (const q of [l, b]) q.scale(k, H / 125);
    if (kind.includes('f')) { l.strokeStyle = '#fff'; l.lineWidth = 2.6; l.strokeRect(4.2, 4.2, 591.6, 116.6); l.strokeStyle = '#777'; l.lineWidth = 1; l.strokeRect(8.2, 8.2, 583.6, 108.6); }
    if (kind.includes('n')) {
      const h = 27, letters = { // width, thickness, strokes: M / L points, Q control + end; y runs up
        E: [55, 7, 'M51.5 23.5L20 23.5Q3.5 23.5 3.5 13.5Q3.5 3.5 20 3.5L51.5 3.5', 'M17 13.5L52.5 13.5'], C: [56, 7, 'M52.5 23.5L20 23.5Q3.5 23.5 3.5 13.5Q3.5 3.5 20 3.5L52.5 3.5'], L: [58, 8, 'M4 23L4 4L54 4'], I: [16, 9, 'M8 22.5L8 4.5'],
        P: [60, 7.5, 'M3.75 3.75L3.75 23.25L44 23.25Q56.2 23.25 56.2 16.6Q56.2 10 44 10L15 10'], S: [58, 7, 'M54.5 23.5L13 23.5Q3.5 23.5 3.5 18.5Q3.5 13.5 13 13.5L45 13.5Q54.5 13.5 54.5 8.5Q54.5 3.5 45 3.5L3.5 3.5'] };
      const word = [...'ECLIPSE'], gap = 13.5, all = word.reduce((s, c) => s + letters[c][0] + gap, -gap); let x = 300 - all / 2;
      for (const ch of word) { const [w, t, main, bar] = letters[ch], path = (s) => new Path2D(s.replace(/([MLQ ])?(-?[\d.]+) (-?[\d.]+)/g, (_, c, a, y) => (c || ' ') + (x + Number(a)) + ' ' + (88 - Number(y)))), p = path(main);
        l.strokeStyle = '#fff'; l.lineWidth = t; l.stroke(p); l.strokeStyle = '#000'; l.lineWidth = t - 3.4; l.stroke(p); b.strokeStyle = '#fff'; b.lineWidth = t - 2.4; b.stroke(p);
        if (bar) { l.strokeStyle = '#fff'; l.lineWidth = 3.4; l.stroke(path(bar)); } x += w + gap; }
    }
    if (kind.includes('r')) { l.strokeStyle = '#fff'; l.lineWidth = 4.6; l.beginPath(); l.arc(300, 28, 11.5, 0, 7); l.stroke(); b.fillStyle = '#fff'; b.beginPath(); b.arc(300, 28, 9.5, 0, 7); b.fill();
    }
    const [co, o] = box(), [cg, g] = box(); o.globalCompositeOperation = 'lighter';
    g.globalCompositeOperation = 'lighter'; for (const [r, a] of [[9, .85], [26, .75], [60, .55]]) { g.filter = `blur(${r}px)`; g.globalAlpha = a; g.drawImage(cl, 0, 0); }
    [[cl, '#f00'], [cg, '#0f0'], [cb, '#00f']].forEach(([c, tone]) => { const q = c.getContext('2d'); q.setTransform(1, 0, 0, 1, 0, 0); q.filter = 'none'; q.globalAlpha = 1; q.globalCompositeOperation = 'multiply'; q.fillStyle = tone; q.fillRect(0, 0, W, H); o.drawImage(c, 0, 0); });
    const t = gl.createTexture(), an = gl.getExtension('EXT_texture_filter_anisotropic'); gl.activeTexture(gl.TEXTURE3); gl.bindTexture(gl.TEXTURE_2D, t); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE, co); gl.generateMipmap(gl.TEXTURE_2D);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE); if (an) gl.texParameterf(gl.TEXTURE_2D, an.TEXTURE_MAX_ANISOTROPY_EXT, Math.min(8, gl.getParameter(an.MAX_TEXTURE_MAX_ANISOTROPY_EXT)));
    return t;
  }
  function panelLamp(id, style) {
    const c = [PANEL9.at(0, .6685), 0, .6685], mesh = panelMesh(), kind = LOOK9[style] || 'fnr', t = panelTexture(kind.includes('f') ? 'f' : ''), t2 = panelTexture(kind.replace('f', '')), b = { f: { c, n: [1, 0, 0], u: [0, 1, 0], v: [0, 0, 1], k: 1 }, lights: [], edge: PANEL9.edge, hull: null, eyes: [] };
    return { extra: id, panel: true, rear: true, base: b, poly: poly(), zones: true, cells: false, plate: null, style, kind, gpu: { mesh, tex: { t, t2, free() { gl.deleteTexture(t); gl.deleteTexture(t2); } } } };
  }
  // how the panel answers the brakes: [frame, name, light through the whole glass]
  function panelLight(on, stop, now) {
    if (!on) return [0, 0, 0]; const tail = cfg.power * (car.lights === 0 ? 0 : .55), full = cfg.power * 1.15, { kind } = shown; let hit = (more[shown.extra] || MORE0).brake;
    if (stop && !shown.stop9) shown.since9 = now; shown.stop9 = stop; const lit = stop ? full : tail;
    if (hit === 'frame' && !kind.includes('f') || hit === 'name' && !kind.includes('n')) hit = 'bright'; // that part is switched off: the rest answers instead
    if (hit === 'none') return [tail, tail, 0]; if (hit === 'frame') return [stop ? full : 0, tail, 0]; if (hit === 'name') return [tail, stop ? full : 0, 0]; if (hit === 'fill') return [lit, lit, stop ? cfg.power : 0];
    if (hit === 'flash' && stop) { const t = now - shown.since9, k = t < 540 && t % 180 > 90 ? .12 : 1; return [full * k, full * k, 0]; }
    return [lit, lit, 0];
  }
  function drawPanel(v, VP, [frame, name, fill], sun) {
    const { f, base, gpu } = shown, s = f.k, a = [[1, 0, 0], [0, 1, 0], [0, 0, 1]].flatMap((q) => [...put(1, q).map((x) => x * s), 0]), o = put(1, f.c.map((x, i) => x - base.f.c[i] * s)), { p, u } = G.panel;
    gl.colorMask(true, true, true, true); gl.depthMask(true); gl.disable(gl.STENCIL_TEST); gl.useProgram(p); gl.uniformMatrix4fv(u.uVP, false, VP); gl.uniformMatrix4fv(u.uM, false, [...a, ...o, 1]); const e = cameraInCar(v); gl.uniform3fv(u.uEye, [e[1], e[2], e[0]]);
    gl.uniform4f(u.uLit, frame, name, sun, fill); [[gpu.tex.t, u.uTex, 3], [gpu.tex.t2, u.uTex2, 5]].forEach(([t, at, i]) => { gl.activeTexture(gl.TEXTURE0 + i); gl.bindTexture(gl.TEXTURE_2D, t); gl.uniform1i(at, i); }); gpu.mesh.draw();
  }
