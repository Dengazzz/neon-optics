// A stand-in for the game: exactly as much as the widget needs
const H = {}, KV = { lampshift: '[-0.011,0,0.0438]' }, errs = [];
addEventListener('error', (e) => { errs.push(String(e.message)); parent.postMessage({ kind: 'engine-error', text: String(e.message) }, location.origin); });
window.nfsu2Widget = { settings: { ...BASE }, on: (e, f) => { H[e] = f; }, beep() {}, setBusy() {}, getKV: (k) => KV[k] ?? null, setKV: (k, v) => { KV[k] = v; return true; }, refreshInteractive() {}, releaseFocus() {}, carLooks: { set() {} } };
const rawContext = HTMLCanvasElement.prototype.getContext;
HTMLCanvasElement.prototype.getContext = function (t, o) { return rawContext.call(this, t, t === 'webgl2' ? { ...o, preserveDrawingBuffer: true } : o); };
