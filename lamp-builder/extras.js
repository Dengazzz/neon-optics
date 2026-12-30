  // ---- Extra lamps: every other lamp this body has from the factory (fog, grille, side markers, repeaters). They are built like the big ones ----
  const MORE0 = { pick: 'auto', up: 0, ahead: 0, side: 0, size: 100, brake: 'bright' }, moreOf = () => Object.keys(MORE).filter((id) => id.startsWith(carId.split('.')[0] + '.'));
  let extras = [], extraDue = false, more = {};
  const moreKey = () => 'extra.' + carId, moreAny = () => 'extra.' + carId.split('.')[0], sideOf = (id) => MORE[id].end, packsWith = (id) => Object.keys(PLAN).filter((k) => !k.startsWith('fog:') && k !== 'stock9' && id in PLAN[k][sideOf(id)]);
  function readMore() {
    let k = null; try { k = JSON.parse(api.getKV(moreKey()) || api.getKV(moreAny()) || 'null'); } catch { k = null; }
    more = {}; for (const id of moreOf()) { more[id] = { ...MORE0 }; const q = k && k[id]; for (const x in MORE0) if (q && typeof q[x] === typeof MORE0[x] && (typeof q[x] !== 'number' || Number.isFinite(q[x]))) more[id][x] = q[x]; }
    extraDue = true;
  }
  function saveMore() { const j = JSON.stringify(more); api.setKV(moreKey(), j); api.setKV(moreAny(), j); }
  function dropMore() { if (G) for (const x of extras) { for (const m of Object.values(x.gpu)) m.free(); if (x.visor) x.visor.mesh.free(); } extras = []; }
  function morePack(id) { // which drawing this lamp takes: the chosen pack when it has one, the one just sent from the workshop, or the pick of the player
    const p = (more[id] || MORE0).pick; if (MORE[id].panel) return p === 'off' ? '' : LOOK9[p] ? p : 'full'; const has = (k) => Boolean(k && PLAN[k] && id in PLAN[k][sideOf(id)]); if (p === 'off') return ''; if (p !== 'auto') return has(p) ? p : p === 'moya' ? '' : 'stock9';
    const c = sideOf(id) === 'R' && api.getKV('lampstyleR.' + carId) || styleNow(); return has(c) ? c : LIVE && has(LIVE.id) ? LIVE.id : '';
  }
  function showMore() {
    dropMore(); extraDue = false; if (!G || cfg.auto === false) return;
    for (const id of moreOf()) { const style = morePack(id), rear = sideOf(id) === 'R'; if (!style || rear && cfg.rear === false) continue; if (MORE[id].panel) { const e = panelLamp(id, style); extras.push(e); poseMore(e); continue; } let b; alias = id;
      try { b = makeLamp({ ...DEFAULTS, ...MOVES, v: 1, rear, size: 1, style, pts: FLEET[sideOf(id)][id].edge }); } finally { alias = ''; }
      const gpu = {}; for (const name of ['g', 'rim', 'glass', 'dome']) { b[name].n = b[name].i.length; gpu[name] = upload(b[name]); } if (b.aero) { const x = lightMap(b.aero.map, b.aero.n, b.aero.h, b.aero.tiers); gpu.map = { ...x, free() { gl.deleteTexture(x.t); } }; }
      const e = { extra: id, rear, base: b, poly: poly(), bare: b.bare, aero: b.aero, sil: b.sil, shelf: b.shelf, aim: b.aim, style, zones: b.zones, cells: false, plate: null, gpu }; extras.push(e); poseMore(e); }
  }
  // The body around a small lamp, ring by ring: what stands in front of the lamp hides it (a grille lamp sits deep, the hood lip covers it from above)
  const RING0 = [4, 10, 20, 40, 80, 150, 250, 400], RING1 = [3, 8, 14, 21, 29, 38, 48, 59, 71, 84, 98, 114, 132, 155, 185, 225, 280, 350, 450];
  function visor(e) {
    const d = fineTune(), key = e.fog ? [fog.y, fog.z, fog.size, fog.turn, fog.tilt, fog.roll, fog.ahead, fog.design, carId, shift].join() : 'x' + d.join(); if (e.visor && e.visor.key === key) return e.visor.mesh;
    if (e.visor) { e.visor.mesh.free(); e.visor = null; } const lip = e.fog ? null : MORE[e.extra].lip; if (!e.fog && !lip) return null;
    const RINGS = e.fog ? RING1 : RING0, VN = e.fog ? 64 : 32, all = e.fog ? e.edge : FLEET[sideOf(e.extra)][e.extra].edge, E = Array.from({ length: VN }, (_, i) => all[Math.floor(i * all.length / VN)]), c = [0, 1, 2].map((k) => all.reduce((s, p) => s + p[k], 0) / all.length);
    let n = [0, 0, 0]; all.forEach((p, i) => { const q = cross(sub(p, c), sub(all[(i + 1) % all.length], c)); n = n.map((x, k) => x + q[k]); }); n = e.fog ? [1, 0, 0] : unitVector(n[0] + n[1] * .5 + n[2] * .4 > 0 ? n : n.map((x) => -x));
    let O = E.map((_, i) => unitVector(cross(sub(E[(i + 1) % VN], E[(i + VN - 1) % VN]), n))); if (O.reduce((s, o, i) => s + dot(o, sub(E[i], c)), 0) < 0) O = O.map((o) => o.map((x) => -x));
    const g = new Mesh(), s0 = e.fog ? (Array.isArray(shift) && shift.length === 3 && shift.every(Number.isFinite) ? shift : [0, 0, 0]) : [e.rear ? -d[0] : d[0], e.rear ? 0 : d[1], d[2]];
    RINGS.forEach((r, j) => E.forEach((p, i) => { let q = along(p, O[i], r / 1000); if (e.fog) q = [s0[0] + Math.max(p[0] - s0[0] - .5, front9(q[1] - s0[1], q[2] - s0[2]) - .006), q[1], q[2]]; else q = along(q, n, lip[j][i] * .003).map((x, k) => x + s0[k]); g.add(q, [0, 0, 1], 0, 0, 0); }));
    for (let j = 0; j < RINGS.length - 1; j++) for (let i = 0; i < VN; i++) { const a = j * VN + i, b = j * VN + (i + 1) % VN; g.quad(a, b, b + VN, a + VN); }
    g.n = g.i.length; e.visor = { key, mesh: upload(g) }; return e.visor.mesh;
  }
  function poseMore(e) {
    const m = more[e.extra] || MORE0, b = e.base, s = clamp(m.size, 50, 200) / 100, d = fineTune(), c0 = b.f.c, c = [c0[0] + (e.rear ? -d[0] - m.ahead / 1000 : d[0] + m.ahead / 1000), c0[1] + (e.rear ? 0 : d[1]) + (e.panel ? 0 : m.side / 1000), c0[2] + d[2] + m.up / 1000], go = (p) => along(c, sub(p, c0), s);
    e.f = { ...b.f, c, k: b.f.k * s }; e.lights = b.lights.map(go); e.edge = b.edge.map(go); e.hull = b.hull && b.hull.map(go); e.eyes = b.eyes.map((q) => ({ ...q, c: go(q.c) }));
  }
  const MORE_ROWS = [['up', 'Up / down', 'number', -150, 150, 1, ' mm'], ['ahead', 'Forward / back', 'number', -150, 150, 1, ' mm'], ['side', 'Outward / inward', 'number', -150, 150, 1, ' mm'], ['size', 'Size', 'number', 50, 200, 1, '%']];
  function moreRows() {
    const L = moreOf(); if (!L.length) return '<div class="full"><span>This body has no other lamps of its own. Fog lamps can be put on any car, on their own page.</span></div>';
    if (!L.includes(packs.more)) packs.more = L[0]; const id = packs.more, m = more[id], P = packsWith(id);
    return `<div class="full">${L.map((q) => `<button type="button" data-moreid="${q}" class="${q === id ? 'on' : ''}">${morePack(q) ? '● ' : ''}${esc(MORE[q].name)}</button>`).join('')}<button type="button" data-moreall="stock9">All on</button><button type="button" data-moreall="off">All off</button><span>The body has these lamps from the factory. With another bumper switch off what no longer fits, or move it.</span></div>`
      + rowOf('more', ['pick', MORE[id].name, 'select', MORE[id].panel ? [['auto', 'Frame, name, lock ring'], ['fname', 'Frame and name'], ['text', 'Name and lock ring'], ['name', 'Name only'], ['frame', 'Frame only'], ['off', 'Off']] : [['auto', 'As in the chosen pack'], ['stock9', 'Standard'], ...P.map((k) => [k, MINE_NAMES[k] || k]), ['off', 'Off']]], m.pick) + (MORE[id].panel && morePack(id) ? rowOf('more', ['brake', 'When braking', 'select', HIT9], m.brake) : '') + (morePack(id) ? MORE_ROWS.filter((r) => !MORE[id].panel || r[0] !== 'side').map((r) => rowOf('more', r, m[r[0]])).join('') : '');
  }
  function setMore(k, v) { const id = packs.more, m = more[id]; if (!m) return; m[k] = v; if (k === 'pick') extraDue = true; else for (const e of extras) if (e.extra === id) poseMore(e); saveMore(); }

