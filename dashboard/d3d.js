/* d3d.js: chhota 3D engine (three.js r128, cdnjs) for Studio + My HQ.
   D3D.pillars(el, items, opts)  -> channels ke 3D pillars (1 ya 2 stacked segment), har pillar pe asli number ka label
   D3D.orbs(el, items)           -> apps ke gole (rang = haal), ring mein
   D3D.tilt(root)                -> cards ko touch/hover pe halka 3D tilt
   Har mount pichhla scene saaf karta hai; screen se bahar ho to ruk jaata hai; "reduce motion" pe ghoomna band. */
(function () {
  const SRC = "https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js";
  let loading = null; const live = new Map();
  const RM = matchMedia("(prefers-reduced-motion: reduce)").matches;
  function load() { if (window.THREE) return Promise.resolve(); if (!loading) loading = new Promise((ok, no) => { const s = document.createElement("script"); s.src = SRC; s.onload = ok; s.onerror = no; document.head.appendChild(s); }); return loading; }
  const css = (v, el) => { v = String(v || "").trim(); const m = v.match(/^var\((--[\w-]+)(?:,\s*([^)]+))?\)$/); return m ? (getComputedStyle(el || document.documentElement).getPropertyValue(m[1]).trim() || m[2] || "#888") : v; };
  const ink = () => getComputedStyle(document.body).color || "#ddd";
  function label(text, sub, color) {
    const c = document.createElement("canvas"), x = c.getContext("2d"), W = 512, H = 160; c.width = W; c.height = H;
    x.font = "700 64px system-ui,sans-serif"; x.fillStyle = color; x.textAlign = "center"; x.fillText(text, W / 2, 70);
    if (sub) { x.font = "500 44px system-ui,sans-serif"; x.globalAlpha = .75; x.fillText(sub, W / 2, 130); }
    const t = new THREE.CanvasTexture(c); t.minFilter = THREE.LinearFilter;
    const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: t, transparent: true, depthTest: false })); s.scale.set(2.4, .75, 1); return s;
  }
  /* ek line ka label, chaudai fix (w units); lamba text ho to font chhota, kabhi kat'ta nahi */
  function tag(text, w, color, bold) {
    const c = document.createElement("canvas"), x = c.getContext("2d"), W = 320, H = 96; c.width = W; c.height = H;
    let f = bold ? 76 : 50; const fam = (bold ? "700 " : "500 ");
    do { x.font = fam + f + "px system-ui,sans-serif"; f -= 2; } while (x.measureText(text).width > W - 12 && f > 20);
    x.fillStyle = color; x.globalAlpha = bold ? 1 : .8; x.textAlign = "center"; x.textBaseline = "middle"; x.fillText(text, W / 2, H / 2);
    const t = new THREE.CanvasTexture(c); t.minFilter = THREE.LinearFilter;
    const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: t, transparent: true, depthTest: false })); s.scale.set(w, w * H / W, 1); return s;
  }
  function stage(el, h) {
    kill(el); el.innerHTML = ""; el.style.position = "relative"; el.style.height = h + "px"; el.style.touchAction = "pan-y";
    const w = el.clientWidth || 360, R = new THREE.WebGLRenderer({ antialias: true, alpha: true });
    R.setPixelRatio(Math.min(2, devicePixelRatio || 1)); R.setSize(w, h); el.appendChild(R.domElement);
    const S = new THREE.Scene(), C = new THREE.PerspectiveCamera(38, w / h, .1, 100);
    S.add(new THREE.HemisphereLight(0xffffff, 0x445566, .9)); const L = new THREE.DirectionalLight(0xffffff, .7); L.position.set(4, 8, 6); S.add(L);
    const st = { R, S, C, el, ang: .6, drag: null, vis: true, raf: 0, spin: !RM };
    const io = new IntersectionObserver(e => { st.vis = e[0].isIntersecting; }); io.observe(el); st.io = io;
    const cv = R.domElement;
    cv.addEventListener("pointerdown", e => { st.drag = e.clientX; st.spin = false; });
    addEventListener("pointerup", st.up = () => { st.drag = null; });
    cv.addEventListener("pointermove", e => { if (st.drag != null) { st.ang -= (e.clientX - st.drag) * .01; st.drag = e.clientX; } });
    st.ro = new ResizeObserver(() => { const w2 = el.clientWidth; if (w2) { R.setSize(w2, h); C.aspect = w2 / h; C.updateProjectionMatrix(); } }); st.ro.observe(el);
    live.set(el, st); return st;
  }
  /* sway = samne se halka jhoolna (labels kabhi ek dusre pe nahi chadhte); bina sway = poora ghoomna */
  function loop(st, dist, y, look, sway) { let t = 0; const f = () => { st.raf = requestAnimationFrame(f); if (!st.vis) return;
      let a = st.ang; if (sway != null) { if (st.spin) t += .008; a = st.ang + Math.sin(t) * sway; } else if (st.spin) st.ang += .003;
      st.C.position.set(Math.sin(a) * dist, y, Math.cos(a) * dist); st.C.lookAt(0, look == null ? y * .35 : look, 0); st.R.render(st.S, st.C); }; f(); }
  function kill(el) { const st = live.get(el); if (!st) return; cancelAnimationFrame(st.raf); st.io.disconnect(); st.ro.disconnect(); removeEventListener("pointerup", st.up);
    st.S.traverse(o => { if (o.geometry) o.geometry.dispose(); if (o.material) { if (o.material.map) o.material.map.dispose(); o.material.dispose(); } }); st.R.dispose(); live.delete(el); for (const [k, v] of keyed) if (v === st) keyed.delete(k); }
  const kfmt = n => n >= 1e6 ? (n / 1e6).toFixed(1).replace(/\.0$/, "") + "M" : n >= 1e3 ? (n / 1e3).toFixed(1).replace(/\.0$/, "") + "K" : String(Math.round(n));
  /* items: [{label, a, b?, colorA, colorB?}]  a (+ b stacked on top). Height linear in value: sach jaisa, koi jhooth nahi. */
  function reuse(el, key, sig, h) {
    const st = keyed.get(key); if (!st || st.sig !== sig) { if (st) kill(st.el); return false; }
    if (st.el === el) return true;
    el.innerHTML = ""; el.style.position = "relative"; el.style.height = h + "px"; el.style.touchAction = "pan-y"; el.appendChild(st.R.domElement);
    live.delete(st.el); st.io.disconnect(); st.io.observe(el); st.ro.disconnect(); st.ro.observe(el); st.el = el; live.set(el, st); return true;
  }
  const keyed = new Map();
  async function pillars(el, items, opts = {}) {
    if (!el) return; const sig = JSON.stringify(items), key = opts.key || "p"; if (window.THREE && reuse(el, key, sig, opts.height || 240)) return;
    try { await load(); } catch (e) { el.innerHTML = `<div class="muted" style="padding:12px">3D load nahi hua (internet?).</div>`; return; }
    const h = opts.height || 240, st = stage(el, h), n = items.length, gap = 1.6, mx = Math.max(1, ...items.map(i => (i.a || 0) + (i.b || 0))), H = 3.2, col = ink();
    st.ang = 0; /* seedha samne se */
    const base = new THREE.Mesh(new THREE.BoxGeometry(n * gap + .4, .06, 1.6), new THREE.MeshStandardMaterial({ color: css("var(--line)", el), roughness: 1 })); base.position.y = -.03; st.S.add(base);
    items.forEach((it, i) => {
      const x = (i - (n - 1) / 2) * gap; let y = 0;
      [[it.a, it.colorA, 0], [it.b, it.colorA, 1]].forEach(([v, c, lt]) => { if (!v) return; const hh = Math.max(.04, v / mx * H);
        const k = new THREE.Color(css(c, el)); if (lt) k.lerp(new THREE.Color(0xffffff), .5);
        const m = new THREE.Mesh(new THREE.BoxGeometry(.9, Math.max(.02, hh - .03), .9), new THREE.MeshStandardMaterial({ color: k, roughness: .45, metalness: .1 }));
        m.position.set(x, y + hh / 2, 0); st.S.add(m); y += hh; });
      const num = tag(kfmt((it.a || 0) + (it.b || 0)), gap * .95, col, 1); num.position.set(x, y + .32, 0); st.S.add(num);
      const nm = tag(it.label, gap * .95, col, 0); nm.position.set(x, -.38, .95); st.S.add(nm);
    });
    /* camera itni door ki poori chaudai + sabse uncha number frame mein aaye */
    const asp = (el.clientWidth || 360) / h, tv = Math.tan(19 * Math.PI / 180), halfW = (n * gap) / 2 + .3, top = H + .8;
    const dist = Math.max(halfW / (tv * asp), (top + .9) / 2 / tv) * 1.12;
    loop(st, dist, top * .62, top * .42 - .2, .32); st.sig = sig; keyed.set(key, st);
  }
  /* items: [{label, color, alert}] apps ke gole: saaf grid (4 kataar), samne se; label har gole ke neeche, kabhi overlap nahi */
  async function orbs(el, items, opts = {}) {
    if (!el) return; const sig = JSON.stringify(items), key = opts.key || "o", n = items.length, cols = Math.min(4, n || 1), rows = Math.ceil(n / cols);
    const h = opts.height || Math.max(170, rows * 78 + 30); if (window.THREE && reuse(el, key, sig, h)) return;
    try { await load(); } catch (e) { el.innerHTML = ""; return; }
    const st = stage(el, h), gx = 1.7, gy = 1.45, col = ink(); st.ang = 0; const balls = [];
    items.forEach((it, i) => { const r = Math.floor(i / cols), c = i % cols, inRow = Math.min(cols, n - r * cols);
      const x = (c - (inRow - 1) / 2) * gx, y = ((rows - 1) / 2 - r) * gy + .25;
      const m = new THREE.Mesh(new THREE.SphereGeometry(it.alert ? .38 : .3, 28, 20), new THREE.MeshStandardMaterial({ color: css(it.color, el), roughness: .35, emissive: css(it.color, el), emissiveIntensity: it.alert ? .4 : .08 }));
      m.position.set(x, y, 0); st.S.add(m); balls.push([m, i]);
      const s = tag(it.label, gx * .95, col, 0); s.position.set(x, y - .58, 0); st.S.add(s); });
    /* alert wale gole halka dhadakte hain */
    st.S.onBeforeRender = () => { if (RM) return; const t = performance.now() / 400; balls.forEach(([m, i]) => { if (items[i].alert) m.scale.setScalar(1 + Math.sin(t + i) * .08); }); };
    const asp = (el.clientWidth || 360) / h, tv = Math.tan(19 * Math.PI / 180), halfW = cols * gx / 2, halfH = rows * gy / 2 + .2;
    const dist = Math.max(halfW / (tv * asp), halfH / tv) * 1.08;
    loop(st, dist, 0, 0, .28); st.sig = sig; keyed.set(key, st);
  }
  /* halka tilt: cards ko 3D feel (touch pe dabne jaisa) */
  function tilt(root) {
    if (RM || tilt.on) return; tilt.on = 1;
    root.addEventListener("pointermove", e => { const c = e.target.closest && e.target.closest(".card,.vt-kpi>div,.task,.kpi"); if (!c || e.pointerType === "touch") return;
      const b = c.getBoundingClientRect(), px = (e.clientX - b.left) / b.width - .5, py = (e.clientY - b.top) / b.height - .5;
      c.style.transform = `perspective(700px) rotateX(${(-py * 4).toFixed(2)}deg) rotateY(${(px * 5).toFixed(2)}deg) translateZ(0)`; });
    root.addEventListener("pointerout", e => { const c = e.target.closest && e.target.closest(".card,.vt-kpi>div,.task,.kpi"); if (c && !c.contains(e.relatedTarget)) c.style.transform = ""; });
  }
  window.D3D = { pillars, orbs, tilt, kill };
  addEventListener("DOMContentLoaded", () => tilt(document.body));
})();
