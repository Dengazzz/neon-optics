  // ---- Fog lamps: small lamps of the same build. They stand on the bumper, are dragged along it with the mouse and are saved per car ----
  const FOG0 = { on: false, design: 'eye', y: .55, z: .28, ahead: 0, size: 100, turn: 0, tilt: 0, roll: 0, mode: 'on', color: '#ffffff', lens: '#fff0c8', power: 1 };
  let fog = { ...FOG0 }, fogs = null, fogDue = false; const fogLevel = { L: 0, R: 0, at: 0 };
  const fogKey = () => 'fog.' + carId, fogAny = () => 'fog.' + carName();
  function readFog() {
    let k = null; try { k = JSON.parse(api.getKV(fogKey()) || api.getKV(fogAny()) || 'null'); } catch { k = null; }
    const C = FOG.cars[carName()]; fog = { ...FOG0, ...(C && C.at ? { y: C.at[0], z: C.at[1] } : {}) };
    for (const x in FOG0) if (k && typeof k[x] === typeof FOG0[x] && (typeof k[x] !== 'number' || Number.isFinite(k[x]))) fog[x] = k[x];
    if (!FOG.designs[fog.design]) fog.design = FOG0.design;
    fogDue = true;
  }
  function saveFog() { const j = JSON.stringify(fog); api.setKV(fogKey(), j); api.setKV(fogAny(), j); }
  function dropFog() { if (fogs && G) { for (const m of Object.values(fogs.gpu)) m.free(); if (fogs.visor) fogs.visor.mesh.free(); } fogs = null; }
  const [FY, FZ, FS0, FNY, FNZ] = FOG.grid;
  function bumper(y, z) { // how far ahead the body stands at this place, metres
    const M = FOG.cars[carName()]; if (!M) return 2.05;
    const a = clamp((Math.abs(y) - FY) / FS0, 0, FNY - 1.001), b = clamp((z - FZ) / FS0, 0, FNZ - 1.001), i = Math.floor(a), j = Math.floor(b), u = a - i, w = b - j, q = (m, n) => M.x[(j + n) * FNY + i + m];
    return ((q(0, 0) * (1 - u) + q(1, 0) * u) * (1 - w) + (q(0, 1) * (1 - u) + q(1, 1) * u) * w) / 1000;
  }
  function front9(y, z) { // the same, but as the body really is: with the lip of the hood and the holes of the grille
    const M = FOG.cars[carName()], [y0, z0, st, ny, nz] = FOG.true; if (!M || !M.t) return bumper(y, z);
    if (!M.T) { M.T = new Float32Array(ny * nz); for (let j = 0; j < nz; j++) { let q = 0; for (let i = 0; i < ny; i++) M.T[j * ny + i] = (q += M.t[j * ny + i]) * .003; } }
    const a = (Math.abs(y) - y0) / st, b = (z - z0) / st; if (a > ny - 1 || b < 0) return 0; const A = Math.min(a, ny - 1.001), B = Math.min(b, nz - 1.001), i = Math.floor(A), j = Math.floor(B), u = A - i, w = B - j, q = (m, n) => M.T[(j + n) * ny + i + m];
    return (q(0, 0) * (1 - u) + q(1, 0) * u) * (1 - w) + (q(0, 1) * (1 - u) + q(1, 1) * u) * w;
  }
  function showFog() {
    dropFog(); fogDue = false; if (!fog.on || !G) return;
    const D9 = FOG.designs[fog.design]; let b; alias = D9.shell;
    try { b = makeLamp({ ...DEFAULTS, ...MOVES, v: 1, rear: false, size: 1, style: 'fog:' + fog.design, pts: FLEET.F[D9.shell].edge }); } finally { alias = ''; }
    const gpu = {}; for (const name of ['g', 'rim', 'glass', 'dome']) { b[name].n = b[name].i.length; gpu[name] = upload(b[name]); }
    if (b.aero) { const x = lightMap(b.aero.map, b.aero.n, b.aero.h, b.aero.tiers); gpu.map = { ...x, free() { gl.deleteTexture(x.t); } }; }
    fogs = { fog: true, base: b, poly: poly(), aero: b.aero, sil: b.sil, shelf: b.shelf, aim: b.aim, style: fog.design, zones: b.zones, cells: false, plate: null, gpu }; poseFog();
  }
  function poseFog() { // the lamp itself stays as it is built, only its place, turn and scale change
    if (!fogs) return; const b = fogs.base, e = .05, s = clamp(fog.size, 40, 250) / 100, d = Array.isArray(shift) && shift.length === 3 && shift.every(Number.isFinite) ? shift : [0, 0, 0];
    const sy = (bumper(fog.y + e, fog.z) - bumper(Math.max(0, fog.y - e), fog.z)) / (fog.y + e - Math.max(0, fog.y - e)), sz = (bumper(fog.y, fog.z + e) - bumper(fog.y, fog.z - e)) / (2 * e);
    const yaw = clamp(Math.atan(-sy) * .7, 0, .38) + fog.turn * Math.PI / 180, pitch = clamp(Math.atan(-sz), -.30, .45) + fog.tilt * Math.PI / 180, r = fog.roll * Math.PI / 180;
    const X = [Math.cos(yaw) * Math.cos(pitch), Math.sin(yaw) * Math.cos(pitch), Math.sin(pitch)], Y0 = unitVector(cross([0, 0, 1], X)), Z0 = cross(X, Y0), Y = along(Y0.map((q) => q * Math.cos(r)), Z0, Math.sin(r)), Z = cross(X, Y);
    const c = [bumper(fog.y, fog.z) + .004 + fog.ahead / 1000 + d[0], fog.y + d[1], fog.z + d[2]], way = (p) => [0, 1, 2].map((i) => p[0] * X[i] + p[1] * Y[i] + p[2] * Z[i]), go = (p) => along(c, way(p), s);
    fogs.f = { ...b.f, c: go(b.f.c), u: way(b.f.u), v: way(b.f.v), n: way(b.f.n), k: b.f.k * s };
    fogs.lights = b.lights.map(go); fogs.edge = b.edge.map(go); fogs.hull = b.hull && b.hull.map(go); fogs.eyes = b.eyes.map((q) => ({ ...q, c: go(q.c) })); fogs.c = c;
  }
  function fogLit(name, now) { // lamps with a filament come on and go out softly
    if (now !== fogLevel.at) { const dt = clamp((now - fogLevel.at) / 1000, 0, .2); fogLevel.at = now; for (const q of ['L', 'R']) { const steer = clamp(Number(car.steer) || 0, -1, 1) * (q === 'R' ? 1 : -1), s = car.signals || {}, want = fog.mode === 'on' || packs.open && packs.tab === 'fog' ? 1 : fog.mode === 'lights' ? (car.lights > 0 ? 1 : 0) : steer > .12 || !s.hazards && (q === 'L' ? s.left : s.right) ? 1 : 0; fogLevel[q] += clamp(want - fogLevel[q], -dt / .35, dt / .18); } }
    return fogLevel[name];
  }

  // ---- Fog lamps: dragging ----
  const fogArea = $('fogArea'), grip = { on: false, dy: 0, dz: 0, side: 1, x: -1, y: -1 };
  function onBumper(ray) { // where the line of sight meets the body
    const d = Array.isArray(shift) && shift.length === 3 && shift.every(Number.isFinite) ? shift : [0, 0, 0], gapAt = (t) => { const p = along(ray.o, ray.d, t); return p[0] - d[0] - bumper(p[1], p[2] - d[2]) - fog.ahead / 1000; };
    let a = 0, g0 = gapAt(0); if (g0 < 0) return null;
    for (let t = .03; t < 14; t += .03) { const g1 = gapAt(t); if (g1 <= 0) { let lo = a, hi = t; for (let i = 0; i < 12; i++) { const m = (lo + hi) / 2; if (gapAt(m) > 0) lo = m; else hi = m; } const p = along(ray.o, ray.d, hi); return [Math.abs(p[1]), p[2] - d[2], p[1]]; } a = t; g0 = g1; }
    return null;
  }
  function placeFogArea(project) {
    const show = packs.open && packs.tab === 'fog' && fogs && lastView; let c = null;
    if (show) { const side = grip.on ? grip.side : cameraInCar(lastView)[1] >= 0 ? 1 : -1, n = toSide(side, fogs.f.n); if (dot(n, sub(cameraInCar(lastView), toSide(side, fogs.c))) > 0) c = project(toSide(side, fogs.c)); }
    const ok = Boolean(c && c[0] > packBox.offsetLeft + packBox.offsetWidth + 6 && c[0] < stage.w && c[1] > 0 && c[1] < stage.h); if (fogArea.hidden === ok) { fogArea.hidden = !ok; api.refreshInteractive(); }
    if (ok && Math.hypot(c[0] - grip.x, c[1] - grip.y) > (grip.on ? 40 : 1)) { const k = clamp(Math.max(...fogs.edge.map((p) => { const q = project(toSide(grip.on ? grip.side : cameraInCar(lastView)[1] >= 0 ? 1 : -1, p)); return q ? Math.hypot(q[0] - c[0], q[1] - c[1]) : 0; })) * 1.5, 46, Math.min(stage.w, stage.h) * .2); grip.x = c[0]; grip.y = c[1]; Object.assign(fogArea.style, { left: c[0] - k + 'px', top: c[1] - k + 'px', width: k * 2 + 'px', height: k * 2 + 'px' }); }
  }
  fogArea.addEventListener('pointerdown', (e) => { if (e.button || !fogs || !lastView) return; const ray = clickRay(e.clientX, e.clientY), p = ray && onBumper(ray); if (!p) return; grip.on = true; grip.side = p[2] >= 0 ? 1 : -1; grip.dy = fog.y - p[0]; grip.dz = fog.z - p[1]; fogArea.classList.add('drag'); try { fogArea.setPointerCapture(e.pointerId); } catch { /* the pointer is already up */ } });
  fogArea.addEventListener('pointermove', (e) => { if (!grip.on || !lastView) return; const ray = clickRay(e.clientX, e.clientY), p = ray && onBumper(ray); if (!p) return; fog.y = Math.round(clamp(p[0] + grip.dy, .055, .95) * 1000) / 1000; fog.z = Math.round(clamp(p[1] + grip.dz, .10, .88) * 1000) / 1000; poseFog(); syncFog(); });
  for (const name of ['pointerup', 'pointercancel', 'lostpointercapture']) fogArea.addEventListener(name, () => { if (grip.on) { grip.on = false; fogArea.classList.remove('drag'); saveFog(); } });
  fogArea.addEventListener('wheel', (e) => { e.preventDefault(); fog.size = clamp(Math.round(fog.size * Math.exp(-e.deltaY * .0008)), 40, 250); poseFog(); syncFog(); saveFog(); }, { passive: false });

  // ---- The settings of the widget, inside the game: every one of them, live on the car ----
  const SWATCH = ['#ffffff', '#fff0c8', '#ffd05a', '#ff8a00', '#ff2a3a', '#ff3df0', '#8a5bff', '#2f7bff', '#9fd0ff', '#1fe8c8', '#5cff5c'];
  const FOG_ROWS = [['mode', 'When they shine', 'select', [['on', 'Always'], ['lights', 'With the headlights'], ['corner', 'Only the inner one in a bend']]], ['color', 'Neon colour', 'color'], ['lens', 'Light in the lens', 'color'], ['power', 'Brightness', 'number', .2, 2, .1, ''], ['z', 'Up / down', 'number', .10, .88, .002, 'mm'], ['y', 'Outward / inward', 'number', .055, .95, .002, 'mm'], ['ahead', 'Forward / back', 'number', -200, 200, 1, ' mm'], ['size', 'Size', 'number', 40, 250, 1, '%'], ['turn', 'Turn sideways', 'number', -60, 60, 1, '°'], ['tilt', 'Tilt up / down', 'number', -45, 45, 1, '°'], ['roll', 'Roll', 'number', -180, 180, 1, '°']];
  const esc = (x) => String(x).replace(/[&<>"]/g, (c) => '&#' + c.charCodeAt(0) + ';'), told = (x, unit) => (unit === 'mm' ? Math.round(x * 1000) + ' mm' : Math.round(x * 100) / 100 + (unit || ''));
  function rowOf(where, [id, label, type, ...o], x) {
    const at = `data-${where}="${id}"`;
    if (type === 'bool') return `<label class="r"><span>${esc(label)}</span><button type="button" ${at} data-v="${x ? '' : 1}" class="flip ${x ? 'on' : ''}">${x ? 'On' : 'Off'}</button></label>`;
    if (type === 'select') return `<label class="r"><span>${esc(label)}</span><select ${at}>${o[0].map(([v, t]) => `<option value="${esc(v)}" ${v === x ? 'selected' : ''}>${esc(t)}</option>`).join('')}</select></label>`;
    if (type === 'color') return `<div class="r c"><span>${esc(label)}</span><em>${SWATCH.map((c) => `<button type="button" ${at} data-v="${c}" title="${c}" style="background:${c}" class="${c === String(x).toLowerCase() ? 'on' : ''}"></button>`).join('')}<input type="color" ${at} value="${esc(x)}" title="Any colour"></em></div>`;
    return `<label class="r"><span>${esc(label)} <b>${told(x, o[3])}</b></span><input type="range" ${at} data-u="${esc(o[3] || '')}" min="${o[0]}" max="${o[1]}" step="${o[2]}" value="${x}"></label>`;
  }
  const tuneBox = $('tuneRows');
  function paintTune() {
    const tab = packs.tab, isFog = tab === 'fog'; let h = '';
    if (isFog) {
      h = `<div class="full"><button type="button" data-fogon class="flip ${fog.on ? 'on' : ''}">${fog.on ? 'Fog lamps are on' : 'Put fog lamps on'}</button>${Object.entries(FOG.designs).map(([id, q]) => `<button type="button" data-fogkind="${id}" class="${fog.on && fog.design === id ? 'on' : ''}">${esc(q.name)}</button>`).join('')}<span>Look at the front bumper, then drag the lamp with the mouse. Wheel: size. The other side is mirrored.</span></div>`;
      if (fog.on) h += FOG_ROWS.map((r) => rowOf('fog', r, fog[r[0]])).join('');
    } else if (tab === 'extra') h = moreRows(); else h = (TABS[tab] || []).map((r) => rowOf('tune', r, cfg[r[0]])).join('') + (tab === 'more' ? '<div class="r"><span>Lamps marked by hand on this car</span><button type="button" id="tuneForget">Remove</button></div>' : '');
    tuneBox.innerHTML = h + '<div class="r"><span></span><button type="button" id="tuneReset">Default values of this page</button></div>';
  }
  function syncFog() { if (!packs.open || packs.tab !== 'fog') return; for (const id of ['y', 'z', 'size']) { const q = tuneBox.querySelector(`[data-fog="${id}"]`); if (q) { q.value = fog[id]; q.previousElementSibling.querySelector('b').textContent = told(fog[id], q.dataset.u); } } }
  let tuneTimer = 0; const tuneLater = () => { if (!tuneTimer) tuneTimer = setTimeout(() => { tuneTimer = 0; try { retune(); } catch (e) { broke(e); } }, 60); };
  function setTune(id, v) { if (v === host[id]) delete own[id]; else own[id] = v; api.setKV('tune', JSON.stringify(own)); tuneLater(); }
  function setFog(id, v) { fog[id] = v; if (id === 'design' || id === 'on') fogDue = true; else poseFog(); saveFog(); }
  const typed = (b) => { const id = b.dataset.tune || b.dataset.fog || b.dataset.more, was = b.dataset.fog ? fog[id] : b.dataset.more ? MORE0[id] : cfg[id]; return typeof was === 'boolean' ? Boolean(b.dataset.v) : typeof was === 'number' ? Number(b.value) : b.tagName === 'BUTTON' ? b.dataset.v : b.value; };
  const give = (b) => (b.dataset.fog ? setFog(b.dataset.fog, typed(b)) : b.dataset.more ? setMore(b.dataset.more, typed(b)) : setTune(b.dataset.tune, typed(b)));
  tuneBox.addEventListener('input', (e) => { const b = e.target; if (!(b.dataset.tune || b.dataset.fog || b.dataset.more)) return; give(b); if (b.type === 'range') b.previousElementSibling.querySelector('b').textContent = told(Number(b.value), b.dataset.u); });
  tuneBox.addEventListener('change', (e) => { if (e.target.tagName === 'SELECT' || e.target.type === 'color') setTimeout(() => { if (packs.open) paintTune(); }, 80); });
  tuneBox.addEventListener('click', (e) => { try {
    const b = e.target.closest('button'); if (!b) return;
    if ('fogon' in b.dataset) setFog('on', !fog.on); else if (b.dataset.fogkind) { fog.on = true; setFog('design', b.dataset.fogkind); }
    else if (b.dataset.moreid) packs.more = b.dataset.moreid; else if (b.dataset.moreall) { for (const id in more) more[id].pick = b.dataset.moreall; extraDue = true; saveMore(); }
    else if (b.dataset.tune || b.dataset.fog) { give(b); if (tuneTimer) { clearTimeout(tuneTimer); tuneTimer = 0; retune(); } }
    else if (b.id === 'tuneForget') { api.setKV(key(), null); loadCar(); }
    else if (b.id === 'tuneReset') { if (packs.tab === 'fog') { const { on, design } = fog; api.setKV(fogKey(), null); api.setKV(fogAny(), null); readFog(); Object.assign(fog, { on, design }); saveFog(); } else if (packs.tab === 'extra') { for (const id in more) more[id] = { ...MORE0 }; extraDue = true; saveMore(); } else { for (const r of TABS[packs.tab] || []) { if (host[r[0]] === FACTORY[r[0]]) delete own[r[0]]; else own[r[0]] = FACTORY[r[0]]; } api.setKV('tune', JSON.stringify(own)); retune(); } }
    api.beep(720, 40, .08); paintTune(); api.refreshInteractive();
  } catch (x) { broke(x); } });
  const giveBack = (e) => { const t = e.target; if (!/^(text|color|select-one)$/.test(t.type || '')) setTimeout(() => { t.blur?.(); api.releaseFocus?.(); }, 0); };   // the menu that keeps the keyboard swallows the next Alt+L
  packBox.addEventListener('pointerup', giveBack); packBox.addEventListener('change', (e) => { if (e.target.type === 'select-one') setTimeout(() => api.releaseFocus?.(), 0); });
  packBox.addEventListener('click', (e) => { const b = e.target.closest('[data-tab]'); if (b) { packs.tab = b.dataset.tab; paintPacks(); } });

