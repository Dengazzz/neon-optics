(() => {
  const N = (a) => { const l = Math.hypot(...a) || 1; return a.map((x) => x / l); }, C = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]], D = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
  const cw = [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 7, 9, 0, 1], st = { world: true, menu: false }, PAINT = { graphite: [.055, .057, .064], silver: [.30, .31, .33], white: [.62, .62, .60], red: [.30, .012, .014], blue: [.012, .05, .26], lime: [.24, .36, .02] };
  const S = { car: '', side: 'F', day: false, paint: 'graphite', lights: 1, turn: '', brake: false, back: false, cam: { yaw: 0, pitch: .12, dist: 1.1 }, to: null, focus: [2, .6, .6], bodyOn: true };
  const HOME = {}; let B = null, dirty = true, drawn = 0;

  // ---- car body ----
  const cv = document.createElement('canvas'); cv.id = 'body3d'; document.body.append(cv); const g = rawContext.call(cv, 'webgl2', { antialias: true, preserveDrawingBuffer: true });
  const sh = (t, s) => { const o = g.createShader(t); g.shaderSource(o, s); g.compileShader(o); if (!g.getShaderParameter(o, g.COMPILE_STATUS)) console.error(g.getShaderInfoLog(o)); return o; }, p = g.createProgram();
  g.attachShader(p, sh(g.VERTEX_SHADER, `#version 300 es
layout(location=0)in vec3 p;layout(location=1)in vec3 n;layout(location=2)in float k;layout(location=3)in vec2 t;uniform mat4 V,P;out vec3 a,b;out vec2 q;flat out float w;void main(){a=p;b=n;w=k;q=t;gl_Position=P*V*vec4(p+vec3(7.,9.,0.),1);}`));
  g.attachShader(p, sh(g.FRAGMENT_SHADER, `#version 300 es
precision highp float;precision highp sampler2DArray;in vec3 a,b;in vec2 q;flat in float w;uniform sampler2DArray T;uniform vec3 E,U;uniform float Y;out vec4 o;float s(float x,float c,float q){x=(x-c)/q;return exp(-x*x);}
vec3 e(vec3 r){vec3 nt=mix(vec3(.012,.013,.016),vec3(.05,.055,.07),smoothstep(-.2,1.,r.z))+vec3(.16,.14,.12)*s(r.z,.05,.14)+vec3(1.1)*s(r.z,.80,.10)*s(r.y,.25,.4)+vec3(.5,.6,.8)*s(r.z,.45,.08)*s(r.y,-.45,.5);
vec3 dy=mix(vec3(.16,.16,.15),mix(vec3(.75,.80,.86),vec3(.35,.5,.75),max(r.z,0.)),smoothstep(-.1,.1,r.z));return mix(nt,dy,Y);}
void main(){vec3 v=normalize(E-a),n=normalize(b);if(dot(n,v)<0.)n=-n;float f=max(dot(n,v),0.);vec3 r=reflect(-v,n);vec3 c;float z=pow(1.-f,4.),L=.5+.5*n.z,D=mix(.25,.8,Y);
if(w>9.5){vec4 t=texture(T,vec3(q,floor(w-10.+.01)));vec3 x=pow(t.rgb,vec3(2.2));if(fract(w)>.25){if(t.a<.45)discard;c=x*(D*L+.06)+e(r)*(.12*x+.04+.4*z);}else{x*=t.a;c=x*(D*L*.55+.05)+e(r)*(.5*x+.02+.15*z);}}
else if(w>2.5)c=vec3(.02)*L+e(r)*(.62+.3*z);
else if(w>1.5)c=vec3(.010,.0105,.0115)*(D*L*1.5+.05)+e(r)*(.012+.10*z);
else c=w>.5?vec3(.01)+e(r)*(.08+.9*z):U*(mix(.22,.75,Y)*(.5+.5*n.z)+.05)+e(r)*(.10*U+.05+.6*pow(1.-f,4.));o=vec4(pow(c/(c+.8)*1.3,vec3(.4545)),1);}`));
  g.linkProgram(p); const U = (n) => g.getUniformLocation(p, n), LOC = Object.fromEntries(['V', 'P', 'E', 'U', 'Y', 'T'].map((n) => [n, U(n)])), bufs = [0, 1, 2, 3].map(() => g.createBuffer());
  function loadBody(b) { g.useProgram(p); [[b.p, 3], [b.n, 3], [b.k, 1], [b.uv || new Array(b.k.length * 2).fill(0), 2]].forEach(([d, s], i) => { g.bindBuffer(g.ARRAY_BUFFER, bufs[i]); g.bufferData(g.ARRAY_BUFFER, new Float32Array(d), g.STATIC_DRAW); g.enableVertexAttribArray(i); g.vertexAttribPointer(i, s, g.FLOAT, false, 0, 0); }); B = b.p.length / 3; skin(b); }
 
  const tex = g.createTexture(); const mip = () => { g.generateMipmap(g.TEXTURE_2D_ARRAY); for (const [k, v] of [[g.TEXTURE_WRAP_S, g.REPEAT], [g.TEXTURE_WRAP_T, g.REPEAT], [g.TEXTURE_MIN_FILTER, g.LINEAR_MIPMAP_LINEAR], [g.TEXTURE_MAG_FILTER, g.LINEAR]]) g.texParameteri(g.TEXTURE_2D_ARRAY, k, v); };
  g.bindTexture(g.TEXTURE_2D_ARRAY, tex); g.texImage3D(g.TEXTURE_2D_ARRAY, 0, g.RGBA, 1, 1, 1, 0, g.RGBA, g.UNSIGNED_BYTE, new Uint8Array([9, 9, 10, 255])); mip();
  let turnSkin = 0; async function skin(b) { const my = ++turnSkin; g.activeTexture(g.TEXTURE0); g.bindTexture(g.TEXTURE_2D_ARRAY, tex); g.texImage3D(g.TEXTURE_2D_ARRAY, 0, g.RGBA, 1, 1, 1, 0, g.RGBA, g.UNSIGNED_BYTE, new Uint8Array([9, 9, 10, 255])); mip(); if (!b.tex) return; const i = new Image(); i.src = b.tex; await i.decode(); const m = await createImageBitmap(i, { premultiplyAlpha: 'none', colorSpaceConversion: 'none' }); if (my !== turnSkin) return; g.activeTexture(g.TEXTURE0); g.bindTexture(g.TEXTURE_2D_ARRAY, tex); g.texImage3D(g.TEXTURE_2D_ARRAY, 0, g.RGBA, m.width, m.height / b.layers, b.layers, 0, g.RGBA, g.UNSIGNED_BYTE, m); mip(); touch(); }
  function drawBody(v) {
    const Q = Math.min(3, Math.max(2, devicePixelRatio || 1)), bw = Math.round(innerWidth * Q), bh = Math.round(innerHeight * Q); if (cv.width !== bw || cv.height !== bh) { cv.width = bw; cv.height = bh; } g.viewport(0, 0, cv.width, cv.height);
    g.clearColor(...(S.day ? [.62, .68, .73, 1] : [.055, .06, .07, 1])); g.clear(16640); if (!B || !S.bodyOn) return; g.useProgram(p); g.enable(g.DEPTH_TEST);
    g.uniformMatrix4fv(LOC.V, false, v.view); g.uniformMatrix4fv(LOC.P, false, v.proj); g.uniform3fv(LOC.E, v.eye); g.uniform3fv(LOC.U, PAINT[S.paint] || PAINT.graphite); g.uniform1f(LOC.Y, S.day ? 1 : 0); g.uniform1i(LOC.T, 0); g.activeTexture(g.TEXTURE0); g.bindTexture(g.TEXTURE_2D_ARRAY, tex); g.drawArrays(g.TRIANGLES, 0, B);
  }

  // ---- camera around the lamp ----
  function view() {
    const c = S.cam, back = S.side === 'R' ? Math.PI : 0, a = c.yaw + back, eye0 = [S.focus[0] + c.dist * Math.cos(a) * Math.cos(c.pitch), S.focus[1] + c.dist * Math.sin(a) * Math.cos(c.pitch), Math.max(.04, S.focus[2] + c.dist * Math.sin(c.pitch))];
    const T = (q) => [q[0] + 7, q[1] + 9, q[2]], eye = T(eye0), at = T(S.focus), z = N(at.map((v, i) => v - eye[i])), x = N(C(z, [0, 0, 1])), y = C(x, z), f = 2.35, k = f * innerHeight / innerWidth;
    const v = { state: st, camera: 'photo', carWorld: cw, eye: eye0, view: [x[0], y[0], z[0], 0, x[1], y[1], z[1], 0, x[2], y[2], z[2], 0, -D(x, eye), -D(y, eye), -D(z, eye), 1], proj: [k, 0, 0, 0, 0, f, 0, 0, 0, 0, 1.0002, 1, 0, 0, -.1, 0], rect: [0, 0, 1, 1] };
    if (S.day) Object.assign(v, { daytime: true, sunElev: .6, sun: [.5, .4, .77] }); return v;
  }
  const feed = () => ({ car: true, carModel: S.car, carKey: 7, state: st, lights: S.lights, brake: S.brake ? 1 : 0, gear: S.back ? -1 : 1, signals: S.turn === 'both' ? { hazards: true } : S.turn ? { [S.turn]: true } : {} });
  function frame() {
    if (S.to) { const c = S.cam, t = S.to; let far = 0; for (const k of ['yaw', 'pitch', 'dist']) { const d = t[k] - c[k]; c[k] += d * .22; far = Math.max(far, Math.abs(d)); } if (far < .002) { S.cam = { ...t }; S.to = null; } dirty = true; }
    if (S.car && (dirty || S.turn)) draw();
    requestAnimationFrame(frame);
  }
  function draw() { dirty = false; if (S.zone !== undefined) more9(S.zone, true); const v = view(); drawBody(v); H.car(feed()); W.carNow(); H.view(v); drawn++; if (window.Engine.onView) Engine.onView(); }
  const touch = () => { dirty = true; }, more9 = (z, soft) => { if (W.more) W.more(z, 'moya', soft); };
  function rebuild(side) { if (!S.car) return; if (side) { for (const k of [...W.built.keys()]) if (k.split('|')[2] === side) W.built.delete(k); } else W.built.clear(); H.car({ ...feed(), carModel: 'NONE' }); W.carNow(); H.car(feed()); W.carNow(); W.showBoth(); touch(); }

  // ---- mouse ----
  const grab = document.createElement('div'); grab.id = 'grab'; document.body.append(grab); let drag = null;
  grab.addEventListener('pointerdown', (e) => { drag = [e.clientX, e.clientY, S.cam.yaw, S.cam.pitch, e.button || e.shiftKey, [...S.focus]]; S.to = null; grab.setPointerCapture(e.pointerId); grab.classList.add('on'); });
  grab.addEventListener('pointermove', (e) => { if (!drag) return; const dx = e.clientX - drag[0], dy = e.clientY - drag[1];
    if (drag[4]) { const k = S.cam.dist / innerHeight / 1.17, a = S.cam.yaw + (S.side === 'R' ? Math.PI : 0); S.focus = [drag[5][0] + Math.sin(a) * dx * k, drag[5][1] - Math.cos(a) * dx * k, drag[5][2] + dy * k]; }
    else { S.cam.yaw = drag[2] - dx * .006; S.cam.pitch = Math.max(-.35, Math.min(1.4, drag[3] + dy * .006)); } touch(); });
  const drop = () => { drag = null; grab.classList.remove('on'); }; grab.addEventListener('pointerup', drop); grab.addEventListener('pointercancel', drop); grab.addEventListener('contextmenu', (e) => e.preventDefault());
  grab.addEventListener('wheel', (e) => { e.preventDefault(); S.to = null; S.cam.dist = Math.max(S.zone ? .16 : .35, Math.min(9, S.cam.dist * Math.exp(e.deltaY * .0012))); touch(); }, { passive: false }); addEventListener('resize', touch);
  grab.addEventListener('dblclick', () => Engine.look('lamp'));

  // lamp coordinates -> screen point: the handles of the 3D plan are drawn with it
  function space() { const s = S.zone ? W.extras.find((x) => x.extra === S.zone) : S.side === 'R' ? W.rear : W.shown; if (!s || !s.aero || !s.aero.sp) return null; const f = s.f, sp = s.aero.sp, v = view().view, k = 2.35 * innerHeight / innerWidth, w = innerWidth / 2, h = innerHeight / 2, my = Math.sign(f.c[1] || 1) === Math.sign(S.focus0[1] || 1) ? 1 : -1, mx = S.side === 'R' ? -1 : 1;
    const px = (q) => { const c = [0, 1, 2].map((i) => f.c[i] + f.k * (q[0] * f.u[i] + q[1] * f.v[i] + q[2] * f.n[i])), x = c[0] * mx + 7, y = c[1] * my + 9, z = c[2], a = v[0] * x + v[4] * y + v[8] * z + v[12], b = v[1] * x + v[5] * y + v[9] * z + v[13], d = Math.max(.02, v[2] * x + v[6] * y + v[10] * z + v[14]); return [w + w * k * a / d, h - h * 2.35 * b / d]; };
    return { pt: (p, d) => px(sp.pt(p, d)), flat: (c, r) => { const g = sp.flatOf ? sp.flatOf(c, r) : (p, d) => sp.flat(c, r, p, d); return (p, d) => px(g(p, d)); }, under: (p, bare) => (sp.under ? sp.under(p, bare) : 20), front: sp.front, back: sp.back }; }
  window.Engine = {
    onView: null, space, orbit(dx, dy) { S.to = null; S.cam.yaw -= dx * .006; S.cam.pitch = Math.max(-.6, Math.min(1.5, S.cam.pitch + dy * .006)); touch(); }, slide(dx, dy) { S.to = null; const k = S.cam.dist / innerHeight / 1.17, a = S.cam.yaw + (S.side === 'R' ? Math.PI : 0); S.focus = [S.focus[0] + Math.sin(a) * dx * k, S.focus[1] - Math.cos(a) * dx * k, S.focus[2] + dy * k]; touch(); }, zoom(d) { S.to = null; S.cam.dist = Math.max(S.zone ? .16 : .25, Math.min(9, S.cam.dist * Math.exp(d * .0012))); touch(); },
    async setCar(car, side) {
      const zone = car.includes('.') ? car : ''; car = car.split('.')[0]; const same = S.car === car && S.zone === zone; S.side = side; S.zone = zone;
      if (S.car !== car) { const b = await fetch('/api/body/' + car); loadBody(b.ok ? await b.json() : { p: [], n: [], k: [] }); S.car = car; more9(zone); rebuild(); } else if (!same) { more9(zone); touch(); }
      const E = zone ? W.FLEET[side][zone].edge : (side === 'R' ? W.REAR : W.LIBRARY)[car], c = [0, 1, 2].map((i) => E.reduce((a, q) => a + q[i], 0) / E.length); if (zone && side === 'R') c[0] = -Math.abs(c[0]); if (zone) { const n = W.normal(zone), r = Math.max(...E.map((q) => Math.hypot(...q.map((v, i) => v - E.reduce((a, t) => a + t[i], 0) / E.length)))); HOME.zyaw = Math.atan2(n[1], n[0]) * (side === 'R' ? -1 : 1) * .85; HOME.near = Math.max(.2, r * 3.4); } S.focus = c; S.focus0 = [...c]; HOME.focus = [...c]; HOME.yaw = side === 'R' ? -Math.atan2(c[1], 1.7) * .9 : Math.atan2(c[1], 1.7) * .9; Engine.look('lamp', true); touch();
    },
    look(k, now) { const y = (S.zone ? HOME.zyaw : HOME.yaw) || .3, near = S.zone ? HOME.near : .62; S.focus = [...HOME.focus]; const V = { lamp: { yaw: y, pitch: S.zone ? .10 : .20, dist: near }, straight: { yaw: S.zone ? y : 0, pitch: .06, dist: near * 2 }, side: { yaw: S.zone ? y - Math.sign(y) * .7 : y * 2.9, pitch: .10, dist: S.zone ? near * 1.6 : 1.2 }, top: { yaw: y, pitch: .75, dist: 1.2 }, game: { yaw: S.zone ? y * .7 : y * .8, pitch: .18, dist: 3.6 }, car: { yaw: S.zone ? y : y * 1.9, pitch: .16, dist: 4.6 } }[k]; if (k === 'car' || k === 'game') S.focus = [HOME.focus[0], HOME.focus[1] * (k === 'car' ? 0 : .3), HOME.focus[2]]; if (now) { S.cam = { ...V }; S.to = null; } else S.to = V; touch(); },
    setLamp(side, car, entry) { const T = W.PLAN.moya[side]; if (entry) T[car] = entry; else delete T[car]; if (car === S.zone) { for (const k of [...W.built.keys()]) if (k.split('|')[0] === car) W.built.delete(k); more9(car); touch(); } else if (car === S.car && !S.zone) rebuild(side); },
    set(o) { for (const k of ['day', 'paint', 'lights', 'turn', 'brake', 'back', 'bodyOn']) if (k in o) S[k] = o[k]; if (o.paint && W.paint) W.paint((PAINT[S.paint] || PAINT.graphite).map((x) => Math.pow(x, 1 / 2.2))); if (o.cfg) W.set(o.cfg); if (o.quiet !== true) { W.set({ lights: 'full' }); } touch(); },
    settings(o) { W.set(o); touch(); }, next: async () => { if (S.to) { S.cam = { ...S.to }; S.to = null; } if (S.car) draw(); }, info: () => ({ drawn, errs, car: S.car, shown: Boolean(W.shown), rear: Boolean(W.rear), focus: S.focus }), camera: S,
    picture() { if (S.car) draw(); const c = document.createElement('canvas'); const Q = Math.max(1, Math.min(2, 1600 / innerWidth)); c.width = innerWidth * Q; c.height = innerHeight * Q; const q = c.getContext('2d'); q.scale(Q, Q); q.imageSmoothingQuality = 'high'; q.drawImage(cv, 0, 0, innerWidth, innerHeight); const l = document.getElementById('gl'), r = l.getBoundingClientRect(); if (r.width) q.drawImage(l, r.left, r.top, r.width, r.height); return c.toDataURL('image/jpeg', .9); },
  };
  const go = () => { try { W.finish(); } catch (e) { errs.push(String(e)); } if (!W.ready) { setTimeout(go, 60); return; } requestAnimationFrame(frame); parent.postMessage({ kind: 'engine-ready' }, location.origin); if (window.onEngine) window.onEngine(); };
  setTimeout(go, 30);
})();
