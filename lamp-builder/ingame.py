""""""
import base64, json, os, re, zlib
HERE = os.path.dirname(os.path.abspath(__file__))


TABS = {
    'colours': ['color', 'accent', 'lensColor', 'beamColor', 'grilleColor', 'strobeColor', 'flow', 'flowSpeed', 'lensAlways', 'power', 'halo', 'coverGlow', 'mirror', 'badge'],
    'light': ['lights', 'beam', 'beamPower', 'corner', 'startup', 'turn', 'turnDim', 'drl', 'rear', 'mute', 'stockGlow', 'stockTail'],
    'strobes': ['strobe', 'flashMs', 'flashes', 'gapMs', 'pauseMs', 'road', 'races'],
    'more': [],
}
SKIP = ('style', 'grille', 'place', 'forget')


def tabs(M):
    L = {x['key']: x for x in M['settings'] if x['key'] not in SKIP}; used = {k for t in TABS.values() for k in t}; assert used <= set(L), used - set(L); T = {t: list(k) for t, k in TABS.items()}; T['more'] = [k for k in L if k not in used]

    def row(k):
        x = L[k]; r = [k, x['label'], x['type']]
        if x['type'] == 'select': r.append([[o['value'], o.get('label', o['value'])] if isinstance(o, dict) else [o, o] for o in x['options']])
        if x['type'] == 'number': r += [x['min'], x['max'], x['step'], (' ' + x['unit']) if x.get('unit') else '']
        return r
    return {t: [row(k) for k in ks] for t, ks in T.items()}, {k: x['default'] for k, x in L.items()}


def ingame(s, swap, unpack):
    j = lambda x: json.dumps(x, separators=(',', ':'), ensure_ascii=False).replace('</', '<\\/')
    b = open(os.path.join(HERE, 'fogs.json'), 'rb').read(); k = zlib.compressobj(9, zlib.DEFLATED, -15); z = base64.b64encode(k.compress(b) + k.flush()).decode()
    m = re.search(r'(id="nfsu2-widget">)(.*?)(</script>)', s, re.S); M = json.loads(m[2]); T, D = tabs(M)
    M['hotkeys'].append({'id': 'fog', 'label': 'Fog lamps on / off', 'default': 'Alt+O'})
    for x in M['hotkeys']:
        if x['id'] == 'style': x['label'] = 'Neon Optics menu: lamps, colours, settings'
    s = s[:m.start(2)] + '\n' + json.dumps(M, indent=2, ensure_ascii=False) + '\n' + s[m.end(2):]

    s = swap(s, "  let cfg = { ...api.settings };\n", "  let host = { ...api.settings }, own = {}; try { own = JSON.parse(api.getKV('tune') || '{}') || {}; } catch { own = {}; } // chosen in the menu inside the game, on top of the game's own list\n  for (const k of Object.keys(own)) if (typeof own[k] !== typeof host[k]) delete own[k];\n  let cfg = { ...host, ...own };\n")
    s = swap(s, "  listen('settings', (next) => {\n    const old = cfg; cfg = { ...next };", "  listen('settings', (next) => { let n = 0; for (const k in own) if (next[k] !== host[k]) { delete own[k]; n++; } host = { ...next }; if (n) api.setKV('tune', JSON.stringify(own)); retune(); if (packs.open && packs.tab !== 'packs') paintTune(); });\n  function retune() {\n    const old = cfg; cfg = { ...host, ...own };")
    a = s.index("  function retune() {"); e = s.index("    loadCar();\n  });\n", a); s = s[:e] + "    loadCar();\n  }\n" + s[e + len("    loadCar();\n  });\n"):]

    s = swap(s, "  const carName = () => carId.split('.')[0], planOf", "  let alias = ''; const carName = () => alias || carId.split('.')[0], planOf")
    s = swap(s, "  for (const k in PLAN) STYLES[k] = {", "  const FOG = (" + unpack + ")({ a: { b: { c: [%d, %s] } } }).a.b.c, TABS = %s, FACTORY = %s;\n  Object.assign(FLEET.F, FOG.shells); for (const k in FOG.designs) PLAN['fog:' + k] = { F: { [FOG.designs[k].shell]: FOG.designs[k].Z }, R: {} };\n" % (len(b), j(z), j(T), j(D)) + "  for (const k in PLAN) STYLES[k] = {")

    D9 = json.load(open(os.path.join(HERE, 'extras.json'), encoding='utf8')); d9 = j({k: {'name': z['name'], 'end': z['end'], 'shell': z['shell'], 'lip': z['lip'], 'Z': z['Z']} for k, z in D9.items()}).encode(); k = zlib.compressobj(9, zlib.DEFLATED, -15); z9 = base64.b64encode(k.compress(d9) + k.flush()).decode()
    s = swap(s, "  for (const k in PLAN) STYLES[k] = {", "  const MORE = (" + unpack + ")({ a: { b: { c: [%d, %s] } } }).a.b.c; PLAN.stock9 = { F: {}, R: {} }; for (const id in MORE) { const q = MORE[id]; FLEET[q.end][id] = q.shell; PLAN.stock9[q.end][id] = q.Z; }\n" % (len(d9), j(z9)) + "  for (const k in PLAN) STYLES[k] = {")
    s = swap(s, "    for (let i = 0; i < 40 && F[2] < .42; i++) F = unitVector(along(F, [0, 0, 1], .05));", "    const flat9 = Boolean(solid && solid.flat); for (let i = 0; i < 40 && F[2] < (flat9 ? .985 : .42); i++) F = unitVector(along(F, [0, 0, 1], .05)); // a lamp on the flank looks where its glass looks")
    s = swap(s, "A0 = along(along(left, F, -dot(left, F)), B, -dot(left, B)), A = unitVector(A0);", "A0 = flat9 ? cross(B, F) : along(along(left, F, -dot(left, F)), B, -dot(left, B)), A = unitVector(A0);")
    s = swap(s, "if (packs.end !== 'front') api.setKV(rearKey(), id);", "if (packs.end !== 'front') api.setKV(rearKey(), id); extraDue = true;")
    s = swap(s, "if (built.size > 7)", "if (built.size > 13)")

    s = swap(s, "    show(saved); rearDue = true;\n  }\n", "    show(saved); rearDue = true; readFog(); readMore();\n  }\n")
    s = swap(s, "shown = null; shownRear = null; rearDue = false; carTimer", "shown = null; shownRear = null; rearDue = false; dropFog(); dropMore(); carTimer")
    s = swap(s, "setup.open && setup.part === 'rear' ? null : front]) {", "setup.open && setup.part === 'rear' ? null : front, setup.open && setup.part === 'rear' ? null : fogs, ...(setup.open ? [] : extras)]) {")
    s = swap(s, "    const near = cameraInCar(v)[1] >= 0 ? 1 : -1, front = shown, list = [];", "    if ((fogDue || fogs && fogs.poly !== poly()) && !carTimer && !setup.open) showFog();\n    if ((extraDue || extras.length && extras[0].poly !== poly()) && !carTimer && !setup.open) showMore();\n    const near = cameraInCar(v)[1] >= 0 ? 1 : -1, front = shown, list = [];")
    s = swap(s, "const drawing = (shown || ", "const drawing = (shown || fogs || extras.length || extraDue && !setup.open || fog.on && fogDue || ")
    s = swap(s, "if (drawing) { drawLamps(v, project, strobe, now); drawSign(v); }", "if (drawing) { drawLamps(v, project, strobe, now); drawSign(v); if (packs.open || !fogArea.hidden) placeFogArea(project); }")
    s = swap(s, "    const yzx = (p) => [p[1], p[2], p[0]], f = shown.f,", "    if (shown.fog) { const q = on ? fogLit(name, now) : 0, w = fog.power * q; flash = 0; lowBeam = 1.7 * w; highBeam = 0; drl = (['rake', 'slot', 'blade'].includes(fog.design) ? 4 : 2) * w; eyes = 1.7 * w; color = linear(fog.color); }\n    const yzx = (p) => [p[1], p[2], p[0]], f = shown.f,")
    s = swap(s, "const part = (x) => [w / x.d / x.w, h / x.d / x.h],", "const part = (x) => [Math.ceil(w / x.d) / x.w, Math.ceil(h / x.d) / x.h],")
    s = swap(s, "[rear || swap ? 0 : { rainbow", "[rear || swap || shown.fog ? 0 : { rainbow")
    s = swap(s, "const all = linear(cfg.lensColor || '#ffffff'), dyed = (cfg.lensColor || '#ffffff').toLowerCase() !== '#ffffff', w = cfg.lensAlways ? 2 : dyed ? 1 : 0;", "const lc = (shown.fog ? fog.lens : cfg.lensColor) || '#ffffff', all = linear(lc).map((x) => x * (shown.fog ? 2.4 * fog.power : 1)), dyed = shown.fog || lc.toLowerCase() !== '#ffffff', w = cfg.lensAlways && !shown.fog ? 2 : dyed ? 1 : 0;")
    s = swap(s, "    if (autoPlaced && BODY[own]) {", "    if (shown.fog || shown.extra) { const m = visor(shown), a = [[1, 0, 0], [0, 1, 0], [0, 0, 1]]; if (m) list.push({ mesh: m, m: [...a.flatMap((q) => [...put(v.side9, q), 0]), 0, 0, 0, 1] }); }\n    if (autoPlaced && BODY[own] && !shown.fog && !shown.extra) {")

    s = swap(s, "  const styleNow = () => { const own = carId && api.getKV(styleKey());", "  const SAME9 = { mypiqhg5dznr: 'myliqfg5dznr', myc2c9cb5fdd: 'my95e222672b', mymjwxoidtor: 'myijgvoictor', my00632b274f: 'my49a8105ea0', myee9dff5d27: 'my98165cb4d6' }, same9 = (x) => STYLES[x] ? x : SAME9[x];\n  const styleNow = () => { const own = carId && same9(api.getKV(styleKey()));")
    s = swap(s, "const own = rear && carId && api.getKV('lampstyleR.' + carId), x =", "const own = rear && carId && same9(api.getKV('lampstyleR.' + carId)), x =")
    s = swap(s, "    $('packCards').innerHTML = Object.keys(STYLE_NAMES).filter(", "    const inPart = (id, part) => part === 'mine' ? MINE[id] && (planOf(id, rear) || packs.end === 'both' && planOf(id, true)) : !MINE[id] && Boolean(NEW_NAMES[id]) === (part === 'new');\n    for (const [part, label] of [['mine', 'My lamps'], ['new', 'Aggressive'], ['tubes', 'Neon tubes']]) packBox.querySelector(`[data-part=\"${part}\"]`).textContent = `${label} (${Object.keys(STYLE_NAMES).filter((id) => inPart(id, part)).length})`;\n    $('packCards').innerHTML = Object.keys(STYLE_NAMES).filter(")

    bz = open(os.path.join(HERE, 'rear_rim.json'), 'rb').read(); k = zlib.compressobj(9, zlib.DEFLATED, -15); zz = base64.b64encode(k.compress(bz) + k.flush()).decode()
    s = swap(s, "  for (const k in PLAN) STYLES[k] = {", "  const BRIM = (" + unpack + ")({ a: { b: { c: [%d, %s] } } }).a.b.c;\n" % (len(bz), j(zz)) + "  for (const k in PLAN) STYLES[k] = {")
    s = swap(s, "const m = visor(shown), a =", "const m = shown.panel ? brim(shown) : visor(shown), a =")
    s = swap(s, "    if (autoPlaced && BODY[own] && !shown.fog && !shown.extra) {", "    if (shown.rear && !shown.extra) { const m = brim(shown); if (m) list.push({ mesh: m, m: [...[[1, 0, 0], [0, 1, 0], [0, 0, 1]].flatMap((q) => [...put(v.side9, q), 0]), 0, 0, 0, 1] }); }\n    if (autoPlaced && BODY[own] && !shown.fog && !shown.extra) {")
    s = swap(s, "    if (shownRear && G) for (const m of Object.values(shownRear.gpu)) m.free();\n", "    if (shownRear && G) { for (const m of Object.values(shownRear.gpu)) m.free(); if (shownRear.visor) shownRear.visor.mesh.free(); }\n")
    s = swap(s, "const BLUR = `#version 300 es", open(os.path.join(HERE, 'rear_shader.js'), encoding='utf8').read() + "const BLUR = `#version 300 es")
    s = swap(s, "shade: [VS, SHADE],", "shade: [VS, SHADE], panel: [VS, PANEL_FS],")
    s = swap(s, "for (const side of [-near, near]) {", "for (const side of set.panel ? [1] : [-near, near]) {")
    s = swap(s, "const glow = long / 950,", "const glow = long / (shown.panel ? 2400 : 950),")
    s = swap(s, "    gl.depthMask(false); gl.enable(gl.STENCIL_TEST); gl.stencilOp(gl.KEEP, gl.KEEP, gl.REPLACE);\n", "    if (shown.panel) drawPanel(v, VP, panelLight(on, stop, now), sun); else {\n    gl.depthMask(false); gl.enable(gl.STENCIL_TEST); gl.stencilOp(gl.KEEP, gl.KEEP, gl.REPLACE);\n")
    s = swap(s, "gl.uniform1f(G.final.u.uNear, aero ? .07 : .22);", "gl.uniform1f(G.final.u.uNear, aero || shown.panel ? .07 : .22);")
    s = swap(s, "use(G.glass); shown.gpu.glass.draw();\n    gl.disable(gl.BLEND);", "use(G.glass); shown.gpu.glass.draw();\n    }\n    gl.disable(gl.BLEND);")
    s = swap(s, "    const front = covers(v);\n", "    const front = covers({ ...v, side9: side });\n")

    s = swap(s, "  // ---- Game events ----\n", open(os.path.join(HERE, 'ingame.js'), encoding='utf8').read() + '\n' + open(os.path.join(HERE, 'extras.js'), encoding='utf8').read() + '\n' + open(os.path.join(HERE, 'rear.js'), encoding='utf8').read() + "  // ---- Game events ----\n")
    s = swap(s, "const packs = { open: false,", "const packs = { tab: 'packs', open: false,")
    s = swap(s, "    const rear = packs.end === 'rear', sel = chosen(rear), name = carName();\n", "    const rear = packs.end === 'rear', sel = chosen(rear), name = carName(), first = packs.tab === 'packs';\n    for (const b of packBox.querySelectorAll('[data-tab]')) b.classList.toggle('on', b.dataset.tab === packs.tab); $('packTools').hidden = $('packCards').hidden = !first; tuneBox.hidden = first; $('packCar').textContent = name; if (!first) { paintTune(); api.refreshInteractive(); return; }\n")
    s = swap(s, "packs.was = [api.getKV(styleKey()), api.getKV(rearKey()), api.getKV('signtext')];", "packs.was = [api.getKV(styleKey()), api.getKV(rearKey()), api.getKV('signtext'), JSON.stringify(own), JSON.stringify(fog), JSON.stringify(more)];")
    s = swap(s, "api.setKV('signtext', packs.was[2]); loadCar(); }", "api.setKV('signtext', packs.was[2]); own = JSON.parse(packs.was[3]); api.setKV('tune', packs.was[3]); fog = JSON.parse(packs.was[4]); saveFog(); more = JSON.parse(packs.was[5]); saveMore(); retune(); loadCar(); }")
    s = swap(s, "packs.open = open; paintPacks(); if (!open) api.releaseFocus();", "packs.open = open; paintPacks(); if (!open) { fogArea.hidden = true; api.refreshInteractive(); api.releaseFocus(); }")
    s = swap(s, "    if (id === 'day') {", "    if (id === 'fog') { if (!carId) return; setFog('on', !fog.on); say(fog.on ? 'fog lamps are on. Their place, look and colour: ' + (hot('style') || 'the menu') + ', Fog lamps.' : 'fog lamps are off.', 4); api.beep(fog.on ? 760 : 520, 60, .12); if (packs.open) paintPacks(); return; }\n    if (id === 'day') {")
    s = swap(s, "style: ['Alt+L', 'choose lamps'],", "style: ['Alt+L', 'lamps, colours, all settings'], fog: ['Alt+O', 'fog lamps on / off'],")

    a = s.index('  <header><b>Lamp packs</b>'); e = s.index('</header>', a) + 9; H = s[a:e]; btn = lambda q: re.search(r'<button[^>]*%s[^>]*>.*?</button>' % q, H)[0]
    tab = lambda k, t: '<button type="button" data-tab="%s">%s</button>' % (k, t)
    s = s[:a] + '  <header><b>Neon Optics</b><span id="packCar"></span></header>\n  <nav>' + tab('packs', 'Lamps') + tab('extra', 'Extra lamps') + tab('fog', 'Fog lamps') + tab('light', 'Light') + tab('colours', 'Colours') + tab('strobes', 'Strobes') + tab('more', 'More') + '</nav>\n  <header id="packTools">' + H[H.index('</span>') + 7:H.index('<button type="button" id="packOk"')].strip() + btn('id="packFit"') + '</header>' + s[e:]
    s = swap(s, '  <div id="packCards"></div>\n</div>\n', '  <div id="packCards"></div>\n  <div id="tuneRows" hidden></div>\n  <footer>' + btn('id="packNo"') + btn('id="packOk"') + '</footer>\n</div>\n<div id="fogArea" data-widget-interactive hidden></div>\n')
    return swap(s, "  [hidden] { display: none !important; }\n", """  /* a narrow column on the left: the whole car stays in sight, and the panel of Photo mode on the right is not covered */
  #packs { user-select: none; left: 18px; right: auto; top: 18px; bottom: 18px; width: clamp(264px, 25vw, 348px); margin: 0; padding: 0; display: flex; flex-direction: column; border-top: 0; border-radius: 10px; background: rgba(13,14,18,.93); box-shadow: 0 0 0 1px rgba(255,255,255,.07), 0 12px 40px rgba(0,0,0,.45); font: 13px/1.3 sans-serif; overflow: hidden; }
  #packs header { padding: 14px 16px 0; align-items: baseline; gap: 10px; } #packs header b { font-size: 16px; } #packs header span { font-size: 12px; margin: 0; }
  #packs nav { display: flex; flex-wrap: wrap; gap: 2px 16px; padding: 8px 16px 0; border-bottom: 1px solid #2a2d35; } #packs nav button { padding: 7px 0; border: 0; border-bottom: 2px solid transparent; border-radius: 0; background: none; color: #9aa0ab; } #packs nav button:hover { color: #fff; background: none; } #packs nav button.on { color: #fff; border-color: #c8f088; }
  #packs #packTools { display: flex; flex-wrap: wrap; gap: 6px; padding: 12px 16px 0; align-items: center; } #packTools s { width: 100%; height: 0; } #packTools button { flex: 1 1 auto; padding: 7px 8px; } #packTools label { flex: 1 1 100%; display: flex; align-items: center; justify-content: space-between; gap: 10px; } #packs #packText { width: 56%; } #packTools label + button { margin: 0; }
  #packCards { flex: 1; min-height: 0; overflow: auto; grid-auto-flow: row; grid-template-columns: 1fr 1fr; grid-auto-rows: min-content; gap: 8px; margin: 12px 0 0; padding: 1px 16px 12px; } #packCards i { height: clamp(34px, 7vh, 62px); }
  #tuneRows { flex: 1; min-height: 0; overflow: hidden auto; display: block; margin: 0; max-height: none; padding: 6px 16px 12px; scrollbar-width: thin; } #packCards, #tuneRows { scrollbar-width: thin; scrollbar-color: #3c414b transparent; } #tuneRows .full { display: grid; grid-template-columns: 1fr 1fr; gap: 6px; padding: 8px 0 10px; } #tuneRows .full span { grid-column: 1 / -1; color: #8b919d; font-size: 12px; line-height: 1.4; } #tuneRows .full .flip { grid-column: 1 / -1; }
  #tuneRows .r { display: flex; justify-content: space-between; align-items: center; gap: 12px; min-height: 38px; border-bottom: 1px solid rgba(255,255,255,.055); } #tuneRows .r > span { color: #d3d7de; } #tuneRows .r b { color: #c8f088; font-weight: 600; margin-left: 4px; white-space: nowrap; } #tuneRows input[type=range] { flex: 0 0 42%; width: 42%; min-width: 0; padding: 0; border: 0; background: none; accent-color: #c8f088; }
  #tuneRows .r.c { flex-direction: column; align-items: flex-start; gap: 7px; padding: 9px 0; } #packs em { display: flex; justify-content: space-between; gap: 4px; align-items: center; font-style: normal; width: 100%; } #tuneRows em button { flex: 0 1 18px; min-width: 0; width: auto; aspect-ratio: 1; padding: 0; border: 0; border-radius: 50%; } #tuneRows em button.on { box-shadow: 0 0 0 2px #0d0e12, 0 0 0 4px #c8f088; } #tuneRows input[type=color] { width: 26px; height: 22px; padding: 0; border: 1px solid #3c414b; border-radius: 4px; background: none; cursor: pointer; }
  #tuneRows select { flex: 0 1 54%; min-width: 0; padding: 6px 8px; border: 1px solid #3c414b; border-radius: 5px; background: #0c0d10; color: #fff; font: inherit; } #tuneRows .r .flip { position: relative; flex: none; width: 38px; height: 21px; padding: 0; border: 0; border-radius: 11px; font-size: 0; background: #3a3e47; } #tuneRows .r .flip::after { content: ''; position: absolute; left: 3px; top: 3px; width: 15px; height: 15px; border-radius: 50%; background: #aab0bb; transition: left .12s; } #tuneRows .r .flip.on { background: #c8f088; } #tuneRows .r .flip.on::after { left: 20px; background: #14160d; }
  #tuneRows .r:last-child { border: 0; } #tuneReset { flex: 1; background: none !important; color: #8b919d !important; padding: 8px 0 !important; text-align: right; } #tuneReset:hover { color: #fff !important; }
  #packs footer { display: grid; grid-template-columns: 1fr 1.6fr; gap: 8px; padding: 12px 16px 14px; border-top: 1px solid #2a2d35; } #packs footer button { padding: 10px; font-size: 14px; }
  @media (max-height: 560px) { #packs { top: 8px; bottom: 8px; } #packs header { padding-top: 9px; } #packs nav button { padding: 4px 0; } #tuneRows .r { min-height: 30px; } #packs footer { padding: 8px 16px; } #packs footer button { padding: 6px; } }
  #fogArea { position: fixed; box-sizing: border-box; pointer-events: auto; cursor: grab; border: 2px dashed rgba(200,240,136,.6); border-radius: 50%; touch-action: none; } #fogArea.drag { cursor: grabbing; border-color: #c8f088; }
  [hidden] { display: none !important; }
""")
