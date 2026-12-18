/* d3d.js: chhota 3D engine (three.js r128, cdnjs) for Studio + My HQ.
   D3D.pillars(el, items, opts)  -> channels ke 3D pillars (1 ya 2 stacked segment), har pillar pe asli number ka label
   D3D.orbs(el, items)           -> apps ke gole (rang = haal), ring mein
   D3D.city(el, items, opts)     -> command center / channel city: har item ek tower (rang, oonchai = number), ghumao, tap = opts.onPick(i); opts.face = chuna tower ghoom ke saamne aaye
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

  /* items: [{label, color, h (activity, number), alert}] -> towers ek gol platform pe. Oonchai h ke barabar (linear, sach jaisa).
     Drag = ghumao (360), tap = opts.onPick(i) (selected tower upar label + ring). opts.sel = pehle se chuna index. */
  async function city(el, items, opts = {}) {
    if (!el) return false; const h = opts.height || 290, sig = JSON.stringify(items), key = opts.key;
    if (key && window.THREE && reuse(el, key, sig, h)) { const o = keyed.get(key); o.onPick = opts.onPick; o.pick(opts.sel); return o; }
    try { await load(); } catch (e) { return false; }
    let st; try { st = stage(el, h); } catch (e) { return false; }
    const n = items.length, col = ink(), mx = Math.max(1, ...items.map(i => i.h || 0)), H = 2.6, R0 = n <= 1 ? 0 : Math.max(1.6, n * .34);
    st.ang = .5;
    const plat = new THREE.Mesh(new THREE.CylinderGeometry(R0 + 1, R0 + 1.15, .14, 64), new THREE.MeshStandardMaterial({ color: css("var(--surface-2)", el), roughness: .9 }));
    plat.position.y = -.07; st.S.add(plat);
    const grid = new THREE.Mesh(new THREE.RingGeometry(R0 - .05, R0 + .05, 64), new THREE.MeshBasicMaterial({ color: css("var(--line)", el), side: THREE.DoubleSide }));
    grid.rotation.x = -Math.PI / 2; grid.position.y = .01; st.S.add(grid);
    const towers = [], rings = [];
    items.forEach((it, i) => {
      const a = i / n * Math.PI * 2, x = Math.sin(a) * R0, z = Math.cos(a) * R0, hh = .12 + (it.h || 0) / mx * H, c = new THREE.Color(css(it.color, el));
      const m = new THREE.Mesh(new THREE.BoxGeometry(.56, hh, .56), new THREE.MeshStandardMaterial({ color: c, roughness: .4, metalness: .15, emissive: c, emissiveIntensity: it.alert ? .35 : .06 }));
      m.position.set(x, hh / 2, z); m.userData = { i, hh }; st.S.add(m); towers.push(m);
      const cap = new THREE.Mesh(new THREE.BoxGeometry(.6, .05, .6), new THREE.MeshBasicMaterial({ color: c.clone().lerp(new THREE.Color(0xffffff), .45) }));
      cap.position.set(x, hh + .02, z); st.S.add(cap);
      if (it.alert) { const r = new THREE.Mesh(new THREE.RingGeometry(.42, .5, 40), new THREE.MeshBasicMaterial({ color: c, transparent: true, opacity: .8, side: THREE.DoubleSide }));
        r.rotation.x = -Math.PI / 2; r.position.set(x, .02, z); st.S.add(r); rings.push(r); }
    });
    let lbl = null, selRing = null;
    const pick = (i, fire) => {
      if (lbl) { st.S.remove(lbl); lbl.material.map.dispose(); lbl.material.dispose(); lbl = null; }
      if (selRing) { st.S.remove(selRing); selRing.geometry.dispose(); selRing.material.dispose(); selRing = null; }
      towers.forEach(t => t.scale.set(1, 1, 1));
      if (i == null || !towers[i]) return; const t = towers[i];
      t.scale.set(1.18, 1, 1.18);
      lbl = tag(items[i].label, opts.labelSize || 2.2, col, 1); lbl.position.set(t.position.x, t.userData.hh + .45, t.position.z); st.S.add(lbl);
      selRing = new THREE.Mesh(new THREE.RingGeometry(.5, .62, 40), new THREE.MeshBasicMaterial({ color: css("var(--accent)", el), side: THREE.DoubleSide }));
      selRing.rotation.x = -Math.PI / 2; selRing.position.set(t.position.x, .03, t.position.z); st.S.add(selRing);
      if (opts.face) st.target = i / n * Math.PI * 2 + (opts.faceOff || 0);   // chuna tower saamne (peeche chhupe nahi)
      st.spin = false; if (fire && st.onPick) st.onPick(i);
    };
    /* tap (hilaaye bina) = raycast */
    const cv = st.R.domElement, ray = new THREE.Raycaster(), v2 = new THREE.Vector2(); let down = null;
    cv.addEventListener("pointerdown", e => { down = [e.clientX, e.clientY]; });
    cv.addEventListener("pointerup", e => { if (!down || Math.hypot(e.clientX - down[0], e.clientY - down[1]) > 8) return; down = null;
      const b = cv.getBoundingClientRect(); v2.set((e.clientX - b.left) / b.width * 2 - 1, -(e.clientY - b.top) / b.height * 2 + 1);
      ray.setFromCamera(v2, st.C); const hit = ray.intersectObjects(towers)[0]; if (hit) pick(hit.object.userData.i, true); });
    st.onPick = opts.onPick; st.pick = i => pick(i, false); if (opts.sel != null) pick(opts.sel, false);
    st.S.onBeforeRender = () => { if (st.target != null) { if (st.drag != null) st.target = null; else { let d = (st.target - st.ang) % (Math.PI * 2); if (d > Math.PI) d -= Math.PI * 2; if (d < -Math.PI) d += Math.PI * 2; if (Math.abs(d) < .002 || RM) { st.ang = st.target; st.target = null; } else st.ang += d * .12; } }
      if (RM) return; const t = performance.now() / 500; rings.forEach((r, k) => { const s = 1 + ((t + k * .7) % 2) * .5; r.scale.set(s, s, s); r.material.opacity = Math.max(0, .9 - ((t + k * .7) % 2) * .45); }); };
    const asp = (el.clientWidth || 360) / h, tv = Math.tan(19 * Math.PI / 180), half = R0 + 1.2;
    const dist = Math.max(half / (tv * asp), (H + 1) / tv * .62) * 1.05;
    const z = opts.zoom || 1; loop(st, dist * .92 * z, dist * .4 * z, H * (opts.look || .16)); st.sig = sig; if (key) keyed.set(key, st); return st;
  }
  /* halka tilt: cards ko 3D feel (touch pe dabne jaisa) */
  function tilt(root) {
    if (RM || tilt.on) return; tilt.on = 1;
    const SEL = ".card,.vt-kpi>div,.task,.kpi,.kt";
    root.addEventListener("pointerdown", e => { const c = e.target.closest && e.target.closest(".kt"); if (!c || e.pointerType !== "touch") return;
      const b = c.getBoundingClientRect(), px = (e.clientX - b.left) / b.width - .5, py = (e.clientY - b.top) / b.height - .5;
      c.style.transform = `perspective(500px) rotateX(${(-py * 10).toFixed(2)}deg) rotateY(${(px * 12).toFixed(2)}deg) scale(.98)`; setTimeout(() => { c.style.transform = ""; }, 260); });
    root.addEventListener("pointermove", e => { const c = e.target.closest && e.target.closest(SEL); if (!c || e.pointerType === "touch") return;
      const b = c.getBoundingClientRect(), px = (e.clientX - b.left) / b.width - .5, py = (e.clientY - b.top) / b.height - .5;
      c.style.transform = `perspective(700px) rotateX(${(-py * 4).toFixed(2)}deg) rotateY(${(px * 5).toFixed(2)}deg) translateZ(0)`; });
    root.addEventListener("pointerout", e => { const c = e.target.closest && e.target.closest(SEL); if (c && !c.contains(e.relatedTarget)) c.style.transform = ""; });
  }
  window.D3D = { pillars, orbs, city, tilt, kill, RM };
  addEventListener("DOMContentLoaded", () => tilt(document.body));
})();
