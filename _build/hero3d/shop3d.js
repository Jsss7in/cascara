// Cascarup – the two bottles for the shop: Original and Cozy Spice, free on a transparent ground, turning gently.
// Built into assets/shop3d.js by _build/hero3d/build-shop.sh. The bottle itself is the one of the opening (hero3d.js).
import {
  WebGLRenderer, Scene, PerspectiveCamera, PMREMGenerator, Group, Mesh, Color, Vector2, Vector3, Plane, Raycaster,
  PlaneGeometry, CircleGeometry, TorusGeometry, MeshPhysicalMaterial, MeshStandardMaterial, MeshBasicMaterial,
  DirectionalLight, DoubleSide, FrontSide, NeutralToneMapping,
} from 'three';
import {
  BOTTLE, MOUTH, CAP_AT, LABEL_Y, lathe, syrupProfile, radiusAt, capGeometry, labelGeometry, labelMap, shadowTexture,
  KINDS, pending, studio,
} from './hero3d.js';

const clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v));
const lerp = (a, b, t) => a + (b - a) * t;
const smooth = (a, b, v) => { const t = clamp((v - a) / (b - a)); return t * t * (3 - 2 * t); };
const easeOut = (t) => 1 - Math.pow(1 - t, 3);
const easeInOut = (t) => (t < .5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2);

const LEVEL = 2.585;                 // the syrup's surface, as in the opening's last picture
const SWAY = 30 * Math.PI / 180, SWAY_S = 9;   // slow swing round the vertical axis: ±30°, one cycle in 9 s
const INTRO_S = 1.2, SPIN_S = 1.6, RISE = .35;

function create(box) {
  const canvas = box.querySelector('canvas');
  const coarse = matchMedia('(pointer: coarse)').matches;
  const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const renderer = new WebGLRenderer({ canvas, antialias: true, alpha: true, powerPreference: 'high-performance' });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
  renderer.setClearColor(0x000000, 0);
  renderer.toneMapping = NeutralToneMapping;
  renderer.localClippingEnabled = true;
  renderer.debug.checkShaderErrors = false;
  renderer.transmissionResolutionScale = coarse ? .35 : .5;
  // three fills the transmission buffer with half transparent white when the canvas is transparent, so the syrup
  // would show through itself; give that pass the page's brown instead (the glass then refracts what is really behind it)
  const setClear = renderer.setClearColor.bind(renderer);
  renderer.setClearColor = (c, a) => ((c === 0xffffff && a === .5) ? setClear(0x543520, 1) : setClear(c, a));
  canvas.style.cssText += ';display:block;width:100%;height:100%;touch-action:pan-y';

  const scene = new Scene();
  const pmrem = new PMREMGenerator(renderer);
  scene.environment = pmrem.fromScene(studio(1), .03).texture;   // key softbox upper left
  scene.environmentIntensity = .9;
  const key = new DirectionalLight('#fff1df', 1.3); key.position.set(-4, 6, 6); scene.add(key);
  const rim = new DirectionalLight('#F2F0E6', .55); rim.position.set(5, 3, -6); scene.add(rim);

  const camera = new PerspectiveCamera(16, 1, .1, 100);

  // one bottle as in the opening: glass (front faces only, as there), syrup with meniscus, aluminium cap, label
  const segs = coarse ? 96 : 128;
  const bottleGeo = lathe(BOTTLE, 0, segs), syrupGeo = lathe(syrupProfile(), .02, 96), capGeo = capGeometry(), labelGeo = labelGeometry();
  const glassMat = new MeshPhysicalMaterial({
    color: '#ffffff', roughness: .03, transmission: 1, thickness: .3, ior: 1.5, clearcoat: 1, clearcoatRoughness: .02,
    attenuationColor: new Color('#e4ebe2'), attenuationDistance: 2.5, transparent: true, side: FrontSide, depthWrite: false,
  });
  const capMat = new MeshPhysicalMaterial({ color: '#dcdcd6', metalness: 1, roughness: .3 });
  const shadowTex = shadowTexture();
  const shade = (sx, sz, o) => {
    const m = new Mesh(new PlaneGeometry(1, 1), new MeshBasicMaterial({ map: shadowTex, transparent: true, depthWrite: false, opacity: o }));
    m.rotation.x = -Math.PI / 2; m.scale.set(sx, sz, 1); m.position.y = .004; return m;
  };
  const rr = radiusAt(LEVEL, .02);
  const bottles = ['original', 'cozy'].map((id, i) => {
    const k = KINDS[id], g = new Group(), fill = new Plane(new Vector3(0, -1, 0), 0);
    const syrup = new Mesh(syrupGeo, new MeshPhysicalMaterial({
      color: '#ffffff', roughness: .05, transmission: 1, thickness: .62, ior: 1.45,
      attenuationColor: new Color(k.syrup), attenuationDistance: .3, clearcoat: 1, clippingPlanes: [fill],
    }));
    const surface = new Mesh(new CircleGeometry(1, 72), new MeshPhysicalMaterial({ color: k.surface, roughness: .05, clearcoat: 1 }));
    surface.rotation.x = -Math.PI / 2; surface.position.y = LEVEL; surface.scale.setScalar(rr);
    const meniscus = new Mesh(new TorusGeometry(1, .006, 8, 96), new MeshPhysicalMaterial({ color: '#a85a34', roughness: .15, transparent: true, opacity: .35 }));
    meniscus.rotation.x = Math.PI / 2; meniscus.position.y = LEVEL; meniscus.scale.set(rr, rr, 1);
    const cap = new Mesh(capGeo, capMat); cap.position.y = CAP_AT;
    const tex = labelMap(k.label);
    const label = new Mesh(labelGeo, new MeshStandardMaterial({ map: tex, emissiveMap: tex, emissive: '#ffffff', emissiveIntensity: .1, roughness: .6, side: DoubleSide }));
    label.position.y = LABEL_Y;
    const glass = new Mesh(bottleGeo, glassMat);
    syrup.renderOrder = surface.renderOrder = meniscus.renderOrder = 1;   // as in the opening: glass first, then what is in it
    // the shadow stays on the floor while the bottle turns: it hangs on the pivot, not on the bottle
    const pivot = new Group(); pivot.add(syrup, surface, meniscus, glass, label, cap);
    const root = new Group(); root.add(shade(2, 1.35, .75), shade(1.1, .72, 1), pivot);
    scene.add(root);
    return { id, root, pivot, fill, glass, label, cap, phase: i * 1.1, spin: -1, x: 0 };
  });
  const targets = bottles.flatMap((b) => [b.glass, b.label, b.cap]);

  // layout: both bottles whole in the frame; wide boxes put each over the middle of its half, narrow ones close together
  let W = 1, H = 1;
  const CY = 1.5;
  function layout(w, h) {
    W = w; H = h;
    renderer.setSize(w, h, false);
    const a = w / h, fov = camera.fov * Math.PI / 180;
    let hv = 3.7;                                           // visible height at the bottles: floor shadow to a little above the cap
    const near = lerp(1.05, 2.2, smooth(1.5, 2.2, a));       // distance of each bottle from the middle at this proportion
    const wideX = Math.min(hv * a / 4, near);                // wide: the middle of its half
    const x = a >= 2.2 ? Math.min(hv * a / 4, 2.2) : lerp(1.05, wideX, smooth(1.5, 2.2, a));
    hv = Math.max(hv, 2 * (x + .75) / a);                    // never let a bottle leave the frame sideways
    bottles[0].x = -x; bottles[1].x = x;
    const dist = (hv / 2) / Math.tan(fov / 2), pitch = 9 * Math.PI / 180;   // a little from above, so the floor shadow shows
    camera.aspect = a;
    camera.position.set(0, CY + dist * Math.sin(pitch), dist * Math.cos(pitch));
    camera.lookAt(0, CY, 0);
    camera.updateProjectionMatrix();
    for (const b of bottles) b.root.position.x = b.x;
  }

  // motion state
  let t0 = performance.now(), last = t0, time = 0, intro = reduce ? 1 : -1;   // intro: -1 waits for ready + first sight
  let px = 0, py = 0, tx = 0, ty = 0;
  const fine = matchMedia('(pointer: fine)').matches && !reduce;
  function draw() {
    const e = easeOut(clamp(intro, 0, 1));
    canvas.style.opacity = e;
    bottles.forEach((b, i) => {
      b.root.position.y = -(1 - e) * RISE;
      b.fill.constant = b.root.position.y + LEVEL;   // the clip plane is in world space: it rides with the rise
      let spin = 0;
      if (b.spin >= 0) { const s = (time - b.spin) / SPIN_S; if (s >= 1) b.spin = -1; else spin = easeInOut(s) * Math.PI * 2; }
      b.pivot.rotation.y = reduce ? 0 : Math.sin(time * 2 * Math.PI / SWAY_S + b.phase) * SWAY + px * .22 + spin;
      b.pivot.rotation.x = -py * .035;
      b.pivot.rotation.z = px * .02 * (i ? -1 : 1);
    });
    renderer.render(scene, camera);
  }

  let visible = true, ready = false, running = false;
  function frame(now) {
    running = false;
    if (!visible || document.hidden || reduce) return;
    const dt = clamp((now - last) / 1000, 0, .1);   // rAF's stamp can be older than go()'s clock: never negative last = now; time += dt;
    if (ready && intro >= 0 && intro < 1) intro = Math.min(1, intro + dt / INTRO_S);
    const k = 1 - Math.exp(-dt * 4);                  // damped: the pointer's lean arrives softly
    px += (tx - px) * k; py += (ty - py) * k;
    draw(); go();
  }
  function go() { if (!running && visible && !document.hidden && !reduce) { running = true; last = performance.now(); requestAnimationFrame(frame); } }

  new ResizeObserver((es) => {
    const r = es[0].contentRect; if (r.width < 2 || r.height < 2) return;
    layout(Math.round(r.width), Math.round(r.height)); if (ready) draw();
  }).observe(box);
  const r0 = box.getBoundingClientRect(); layout(Math.max(2, Math.round(r0.width)), Math.max(2, Math.round(r0.height)));
  canvas.style.opacity = 0;

  if ('IntersectionObserver' in window) {
    new IntersectionObserver((es) => {
      visible = es[es.length - 1].isIntersecting;
      if (visible) { if (ready && intro < 0) intro = 0; if (reduce && ready) draw(); go(); }
    }, { threshold: .1 }).observe(box);
  }
  document.addEventListener('visibilitychange', go);
  canvas.addEventListener('webglcontextlost', (ev) => { ev.preventDefault(); visible = false; box.classList.add('is-fallback'); });

  // pointer: lean with it over the box (only where there is one) and turn a bottle once when it is hit
  const ray = new Raycaster(), ndc = new Vector2();
  const hit = (ev) => {
    const r = canvas.getBoundingClientRect();
    ndc.set(((ev.clientX - r.left) / r.width) * 2 - 1, -((ev.clientY - r.top) / r.height) * 2 + 1);
    ray.setFromCamera(ndc, camera);
    const h = ray.intersectObjects(targets, false)[0];
    return h && bottles.find((b) => b.glass === h.object || b.label === h.object || b.cap === h.object);
  };
  if (fine) {
    box.addEventListener('pointermove', (ev) => {
      const r = box.getBoundingClientRect();
      tx = clamp(((ev.clientX - r.left) / r.width) * 2 - 1, -1, 1); ty = clamp(((ev.clientY - r.top) / r.height) * 2 - 1, -1, 1);
      canvas.style.cursor = hit(ev) ? 'pointer' : '';
    });
    box.addEventListener('pointerleave', () => { tx = ty = 0; canvas.style.cursor = ''; });
  }
  canvas.addEventListener('click', (ev) => {
    const b = hit(ev);
    if (b && b.spin < 0 && !reduce) { b.spin = time; go(); }
  });

  // wait for the labels (as the opening does), draw once so the shaders are built, then tell the page
  (async () => {
    const t = performance.now();
    while (pending.size && performance.now() - t < 6000) await new Promise((r) => setTimeout(r, 60));
    ready = true;
    if (intro < 0 && visible) intro = 0;
    draw();
    box.dataset.ready = '1';
    box.dispatchEvent(new CustomEvent('shop3d:ready'));
    go();
  })();
}

for (const box of document.querySelectorAll('[data-shop3d]')) {
  try { create(box); } catch { box.classList.add('is-fallback'); }
}
