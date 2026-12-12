/* Mass particles: drawn on a canvas laid over the engine image.
   Geometry comes from window.GEOM (set in app.py); flow state from window.__engine. */
(function () {
  const G = window.GEOM;
  const inlet = [], exhaust = [];
  let last = performance.now();
  const rnd = (a, b) => a + Math.random() * (b - a);
  const make = (x0, x1) => ({ x: rnd(x0, x1), u: rnd(-0.85, 0.85), k: rnd(0.8, 1.2) });

  function hInlet(x, open) {
    if (x <= G.mouth_x) return G.max_h + (open - G.max_h) * (x / G.mouth_x);
    const t = Math.min(1, (x - G.mouth_x) / (G.comp_end_x - G.mouth_x));
    return open + (G.comp_h - open) * t;
  }
  function hExhaust(x) {
    const t = (x - G.noz_start_x) / (G.exit_x - G.noz_start_x);
    return G.noz_h + (G.plume_h - G.noz_h) * t;
  }
  function dot(ctx, x, y, fill, alpha) {
    ctx.globalAlpha = Math.max(0, alpha);
    ctx.beginPath();
    ctx.arc(x, y, 3.2, 0, 6.2832);
    ctx.fillStyle = fill;
    ctx.fill();
    ctx.lineWidth = 1;
    ctx.strokeStyle = 'rgba(255,255,255,.9)';
    ctx.stroke();
  }

  function frame(now) {
    requestAnimationFrame(frame);
    const dt = Math.min(0.05, (now - last) / 1000);
    last = now;
    const c = document.getElementById('particle-canvas');
    if (!c) return;
    const ctx = c.getContext('2d'), W = c.width, H = c.height;
    ctx.clearRect(0, 0, W, H);

    const p = window.__engine || { mdot: 12, areaFrac: 0.25, paused: false };
    const on = p.mdot > 0.01;
    const flow = 1 - Math.exp(-Math.max(p.mdot, 0) / 80);          // 0..1, saturates at high mass flow
    const speed = (on && !p.paused) ? 0.04 + 0.40 * flow : 0;      // image widths per second (0 when paused)
    const n = on ? Math.round(10 + 40 * flow) : 0;
    const open = G.min_h + p.areaFrac * (G.max_h - G.min_h);

    while (inlet.length < n) inlet.push(make(0, G.comp_end_x));
    while (inlet.length > n) inlet.pop();
    while (exhaust.length < n) exhaust.push(make(G.noz_start_x, G.exit_x));
    while (exhaust.length > n) exhaust.pop();

    for (const q of inlet) {
      q.x += speed * q.k * dt;
      if (q.x > G.comp_end_x) { q.x = 0; q.u = rnd(-0.85, 0.85); }
      const y = 0.5 + q.u * hInlet(q.x, open);
      const a = Math.min(1, q.x / 0.03) * Math.min(1, (G.comp_end_x - q.x) / 0.06);
      dot(ctx, q.x * W, (1 - y) * H, 'rgba(56,189,248,.95)', a);
    }
    for (const q of exhaust) {
      q.x += speed * 1.8 * q.k * dt;
      if (q.x > G.exit_x) { q.x = G.noz_start_x; q.u = rnd(-0.85, 0.85); }
      const y = 0.5 + q.u * hExhaust(q.x);
      const a = Math.min(1, (q.x - G.noz_start_x) / 0.03) * Math.min(1, (G.exit_x - q.x) / 0.08);
      dot(ctx, q.x * W, (1 - y) * H, 'rgba(251,146,60,.95)', a);
    }
    ctx.globalAlpha = 1;
  }
  requestAnimationFrame(frame);
})();
