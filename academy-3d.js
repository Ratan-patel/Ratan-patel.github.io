/* RatanSec Academy — Lightweight 3D Cyber Globe, Onion-Routing Visualizer & Card Tilt FX
 * Pure HTML5 Canvas 2D 3D-projection (zero external libraries, fast on mobile & desktop).
 * Respects prefers-reduced-motion. For authorized defensive/educational visualization only.
 */
(function () {
  "use strict";

  var REDUCED = typeof window !== "undefined" &&
    window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  var PALETTES = {
    gold: {
      a: [217, 178, 95],   // gold
      b: [52, 211, 153],   // mint
      c: [167, 139, 250],  // violet
      line: "rgba(217,178,95,",
      arc: "rgba(52,211,153,",
    },
    emerald: {
      a: [52, 211, 153],   // mint
      b: [56, 189, 248],   // cyan
      c: [217, 178, 95],   // gold
      line: "rgba(52,211,153,",
      arc: "rgba(56,189,248,",
    },
    violet: {
      a: [167, 139, 250],  // violet
      b: [56, 189, 248],   // cyan
      c: [217, 178, 95],   // gold
      line: "rgba(167,139,250,",
      arc: "rgba(56,189,248,",
    },
  };

  function rgba(rgb, alpha) {
    return "rgba(" + rgb[0] + "," + rgb[1] + "," + rgb[2] + "," + alpha.toFixed(3) + ")";
  }

  function initHeroGlobe(canvas) {
    if (!canvas || !canvas.getContext) return;
    var ctx = canvas.getContext("2d");
    var pal = PALETTES[canvas.dataset.theme || "gold"] || PALETTES.gold;

    // Build Fibonacci sphere nodes
    var N = 84;
    var nodes = [];
    var golden = Math.PI * (3 - Math.sqrt(5));
    for (var i = 0; i < N; i++) {
      var y = 1 - (i / (N - 1)) * 2;
      var r = Math.sqrt(Math.max(0, 1 - y * y));
      var theta = golden * i;
      nodes.push({ x: Math.cos(theta) * r, y: y, z: Math.sin(theta) * r, p: (i % 7) * 0.9 });
    }

    // Build near-neighbor edges + orbital multi-hop routes (onion-relay arcs)
    var edges = [];
    for (var a = 0; a < N; a++) {
      for (var b = a + 1; b < N; b++) {
        var dx = nodes[a].x - nodes[b].x;
        var dy = nodes[a].y - nodes[b].y;
        var dz = nodes[a].z - nodes[b].z;
        if (dx * dx + dy * dy + dz * dz < 0.34) edges.push([a, b]);
      }
    }
    var routes = [
      [3, 19, 44, 67],
      [11, 29, 55, 76],
      [7, 36, 61, 80],
      [15, 42, 69, 25],
    ];

    var W = 0, H = 0, dpr = 1;
    function resize() {
      dpr = Math.min(window.devicePixelRatio || 1, 2);
      var rect = canvas.parentElement.getBoundingClientRect();
      W = Math.max(320, rect.width);
      H = Math.max(260, rect.height);
      canvas.width = Math.round(W * dpr);
      canvas.height = Math.round(H * dpr);
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    }
    resize();
    window.addEventListener("resize", resize, { passive: true });

    var rotY = 0, rotX = 0.24, targetX = 0.24, targetY = 0;
    var host = canvas.parentElement;
    host.addEventListener("pointermove", function (e) {
      var rect = host.getBoundingClientRect();
      var nx = (e.clientX - rect.left) / Math.max(1, rect.width) - 0.5;
      var ny = (e.clientY - rect.top) / Math.max(1, rect.height) - 0.5;
      targetX = 0.24 + ny * 0.38;
      targetY = nx * 0.45;
    }, { passive: true });

    function project(pt, cx, cy, rad, rx, ry) {
      var cy1 = Math.cos(ry), sy1 = Math.sin(ry);
      var x1 = pt.x * cy1 + pt.z * sy1;
      var z1 = -pt.x * sy1 + pt.z * cy1;
      var cx1 = Math.cos(rx), sx1 = Math.sin(rx);
      var y2 = pt.y * cx1 - z1 * sx1;
      var z2 = pt.y * sx1 + z1 * cx1;
      var scale = 2.9 / (2.9 - z2);
      return { x: cx + x1 * rad * scale, y: cy + y2 * rad * scale, z: z2, s: scale };
    }

    function drawRing(cx, cy, rad, tiltX, tiltZ, col, t, speed) {
      ctx.beginPath();
      var steps = 64;
      for (var i = 0; i <= steps; i++) {
        var ang = (i / steps) * Math.PI * 2;
        var px = Math.cos(ang), pz = Math.sin(ang), py = 0;
        // tilt X
        var y1 = py * Math.cos(tiltX) - pz * Math.sin(tiltX);
        var z1 = py * Math.sin(tiltX) + pz * Math.cos(tiltX);
        // tilt Z
        var x2 = px * Math.cos(tiltZ) - y1 * Math.sin(tiltZ);
        var y2 = px * Math.sin(tiltZ) + y1 * Math.cos(tiltZ);
        var p = project({ x: x2 * 1.24, y: y2 * 1.24, z: z1 * 1.24 }, cx, cy, rad, rotX, rotY * 0.45);
        if (i === 0) ctx.moveTo(p.x, p.y);
        else ctx.lineTo(p.x, p.y);
      }
      ctx.strokeStyle = rgba(col, 0.24);
      ctx.lineWidth = 1.15;
      ctx.stroke();

      // Orbiting packet beacon
      var pang = t * speed;
      var opx = Math.cos(pang), opz = Math.sin(pang);
      var oy1 = -opz * Math.sin(tiltX), oz1 = opz * Math.cos(tiltX);
      var ox2 = opx * Math.cos(tiltZ) - oy1 * Math.sin(tiltZ);
      var oy2 = opx * Math.sin(tiltZ) + oy1 * Math.cos(tiltZ);
      var bp = project({ x: ox2 * 1.24, y: oy2 * 1.24, z: oz1 * 1.24 }, cx, cy, rad, rotX, rotY * 0.45);
      var g = ctx.createRadialGradient(bp.x, bp.y, 0, bp.x, bp.y, 10);
      g.addColorStop(0, rgba(col, 0.95));
      g.addColorStop(1, rgba(col, 0));
      ctx.fillStyle = g;
      ctx.beginPath();
      ctx.arc(bp.x, bp.y, 10, 0, Math.PI * 2);
      ctx.fill();
    }

    var start = performance.now();
    function frame(now) {
      var t = (now - start) / 1000;
      ctx.clearRect(0, 0, W, H);

      var cx = W > 820 ? W * 0.77 : W * 0.5;
      var cy = H * 0.5;
      var rad = Math.min(W > 820 ? W * 0.23 : W * 0.36, H * 0.46, 235);

      rotY = t * 0.16 + targetY;
      rotX += (targetX - rotX) * 0.05;

      // Ambient cyber grid horizon glow
      var glow = ctx.createRadialGradient(cx, cy, rad * 0.1, cx, cy, rad * 1.65);
      glow.addColorStop(0, rgba(pal.a, 0.12));
      glow.addColorStop(0.55, rgba(pal.b, 0.05));
      glow.addColorStop(1, "rgba(7,19,32,0)");
      ctx.fillStyle = glow;
      ctx.fillRect(0, 0, W, H);

      // Project nodes
      var proj = nodes.map(function (n) { return project(n, cx, cy, rad, rotX, rotY); });

      // Wireframe constellation edges
      ctx.lineWidth = 0.8;
      for (var e = 0; e < edges.length; e++) {
        var p1 = proj[edges[e][0]];
        var p2 = proj[edges[e][1]];
        var depth = ((p1.z + p2.z) * 0.5 + 1) * 0.5;
        if (depth < 0.22) continue;
        ctx.strokeStyle = pal.line + (0.04 + depth * 0.17).toFixed(3) + ")";
        ctx.beginPath();
        ctx.moveTo(p1.x, p1.y);
        ctx.lineTo(p2.x, p2.y);
        ctx.stroke();
      }

      // Multi-hop animated routes (Tor-style relay paths)
      routes.forEach(function (chain, rIdx) {
        for (var h = 0; h < chain.length - 1; h++) {
          var s = proj[chain[h]];
          var d = proj[chain[h + 1]];
          var mx = (s.x + d.x) * 0.5 + (s.x - cx) * 0.14;
          var my = (s.y + d.y) * 0.5 + (s.y - cy) * 0.14;
          ctx.beginPath();
          ctx.moveTo(s.x, s.y);
          ctx.quadraticCurveTo(mx, my, d.x, d.y);
          ctx.strokeStyle = pal.arc + (0.18 + 0.12 * Math.sin(t * 2 + rIdx)).toFixed(3) + ")";
          ctx.lineWidth = 1.3;
          ctx.stroke();

          var u = (t * 0.45 + rIdx * 0.27 + h * 0.33) % 1;
          var qx = (1 - u) * (1 - u) * s.x + 2 * (1 - u) * u * mx + u * u * d.x;
          var qy = (1 - u) * (1 - u) * s.y + 2 * (1 - u) * u * my + u * u * d.y;
          ctx.fillStyle = rgba(rIdx % 2 === 0 ? pal.b : pal.c, 0.95);
          ctx.beginPath();
          ctx.arc(qx, qy, 2.3, 0, Math.PI * 2);
          ctx.fill();
        }
      });

      // Orbital rings
      drawRing(cx, cy, rad, 1.18, 0.32, pal.a, t, 0.55);
      drawRing(cx, cy, rad, 1.35, -0.58, pal.b, t, -0.42);
      drawRing(cx, cy, rad, 0.85, 0.88, pal.c, t, 0.33);

      // Nodes (depth-sorted highlights)
      for (var i = 0; i < proj.length; i++) {
        var pt = proj[i];
        var dnorm = (pt.z + 1) * 0.5;
        var pulse = 0.75 + 0.25 * Math.sin(t * 2.4 + nodes[i].p);
        var nr = (1.1 + dnorm * 2.2) * (i % 9 === 0 ? 1.45 : 1);
        var col = i % 9 === 0 ? pal.b : i % 5 === 0 ? pal.c : pal.a;
        ctx.fillStyle = rgba(col, (0.16 + dnorm * 0.75) * pulse);
        ctx.beginPath();
        ctx.arc(pt.x, pt.y, nr, 0, Math.PI * 2);
        ctx.fill();
      }

      if (!REDUCED) requestAnimationFrame(frame);
    }
    requestAnimationFrame(frame);
  }

  // Interactive 3-Hop Onion-Routing Educational Visualizer (#onionCanvas)
  function initOnionViz() {
    var canvas = document.getElementById("onionCanvas");
    if (!canvas || !canvas.getContext) return;
    var ctx = canvas.getContext("2d");
    var cap = document.getElementById("onionCaption");
    var stepBtn = document.getElementById("btnOnionStep");
    var toggleBtn = document.getElementById("btnOnionToggle");

    var stages = [
      { label: "0 · Analyst Workstation", note: "Isolated VM (Tails / Whonix / Ratan OS) wraps read-only CTI query in 3 nested encryption layers: L3(Exit) + L2(Middle) + L1(Guard)." },
      { label: "1 · Guard Relay (Entry)", note: "Knows your source IP ONLY — peels outer Layer 1. Cannot see destination or query content." },
      { label: "2 · Middle Relay", note: "Knows only Guard → Exit hop — peels Layer 2. Cannot link source identity to final service." },
      { label: "3 · Exit / v3 Rendezvous", note: "Peels final Layer 3 to reach authorized public CTI / .onion v3 service. Knows destination, NOT origin IP." },
      { label: "4 · Authorized CTI Target", note: "Passive read-only brand/breach check (e.g. Ahmia / DeepDarkCTI / HIBP). Zero illicit interaction or downloads." },
    ];

    var activeHop = 0;
    var playing = !REDUCED;
    var lastSwap = performance.now();

    function draw(now) {
      var dpr = Math.min(window.devicePixelRatio || 1, 2);
      var rect = canvas.getBoundingClientRect();
      var W = Math.max(300, rect.width || 680);
      var H = 190;
      if (canvas.width !== Math.round(W * dpr) || canvas.height !== Math.round(H * dpr)) {
        canvas.width = Math.round(W * dpr);
        canvas.height = Math.round(H * dpr);
      }
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      ctx.clearRect(0, 0, W, H);

      if (playing && now - lastSwap > 2400) {
        activeHop = (activeHop + 1) % stages.length;
        lastSwap = now;
      }

      var pad = W < 500 ? 34 : 58;
      var stepX = (W - pad * 2) / (stages.length - 1);
      var cy = 86;
      var colors = ["#d9b25f", "#38bdf8", "#a78bfa", "#34d399", "#fb7185"];
      var shortNames = ["Analyst\nVM", "Guard\nRelay", "Middle\nRelay", "Exit / v3\nRendezvous", "CTI\nSource"];

      // Connecting hops
      for (var i = 0; i < stages.length - 1; i++) {
        var x1 = pad + i * stepX, x2 = pad + (i + 1) * stepX;
        var layers = Math.max(1, 3 - i);
        for (var l = 0; l < layers; l++) {
          ctx.beginPath();
          var off = (l - (layers - 1) / 2) * 5;
          ctx.moveTo(x1, cy + off);
          ctx.lineTo(x2, cy + off);
          ctx.strokeStyle = i < activeHop ? "rgba(52,211,153,0.72)" : "rgba(148,163,184,0.28)";
          ctx.lineWidth = i === activeHop - 1 ? 2.1 : 1.2;
          ctx.stroke();
        }
      }

      // Moving packet
      var px = pad + Math.min(activeHop, stages.length - 1) * stepX;
      var glow = ctx.createRadialGradient(px, cy, 4, px, cy, 34);
      glow.addColorStop(0, "rgba(217,178,95,0.45)");
      glow.addColorStop(1, "rgba(217,178,95,0)");
      ctx.fillStyle = glow;
      ctx.beginPath();
      ctx.arc(px, cy, 34, 0, Math.PI * 2);
      ctx.fill();

      // Draw hop nodes + onion rings showing remaining layers
      for (var n = 0; n < stages.length; n++) {
        var nx = pad + n * stepX;
        var isActive = n === activeHop;
        var layersLeft = n === 0 ? 3 : n === 1 ? 2 : n === 2 ? 1 : 0;
        for (var r = layersLeft; r >= 1; r--) {
          ctx.beginPath();
          ctx.arc(nx, cy, 16 + r * 5, 0, Math.PI * 2);
          ctx.strokeStyle = isActive ? colors[r % colors.length] : "rgba(167,139,250,0.24)";
          ctx.lineWidth = 1.2;
          ctx.stroke();
        }
        ctx.beginPath();
        ctx.arc(nx, cy, isActive ? 17 : 14, 0, Math.PI * 2);
        ctx.fillStyle = isActive ? colors[n] : "#0d2034";
        ctx.fill();
        ctx.lineWidth = 2;
        ctx.strokeStyle = colors[n];
        ctx.stroke();

        ctx.fillStyle = isActive ? "#06111c" : "#dce8f5";
        ctx.font = "700 11px ui-monospace, monospace";
        ctx.textAlign = "center";
        ctx.fillText(String(n + 1), nx, cy + 4);

        var lines = shortNames[n].split("\n");
        ctx.fillStyle = isActive ? "#ffffff" : "#9cb2c9";
        ctx.font = (isActive ? "700" : "600") + " 11px system-ui, sans-serif";
        ctx.fillText(lines[0], nx, cy + 42);
        ctx.fillText(lines[1], nx, cy + 56);
      }

      if (cap) {
        cap.textContent = "Hop " + stages[activeHop].label + " — " + stages[activeHop].note;
      }
      if (!REDUCED) requestAnimationFrame(draw);
    }

    if (stepBtn) {
      stepBtn.addEventListener("click", function () {
        playing = false;
        if (toggleBtn) toggleBtn.textContent = "▶ Auto-Play";
        activeHop = (activeHop + 1) % stages.length;
        lastSwap = performance.now();
        if (REDUCED) requestAnimationFrame(draw);
      });
    }
    if (toggleBtn) {
      toggleBtn.addEventListener("click", function () {
        playing = !playing;
        toggleBtn.textContent = playing ? "⏸ Pause" : "▶ Auto-Play";
        lastSwap = performance.now();
      });
    }
    requestAnimationFrame(draw);
  }

  // Subtle 3D perspective card tilt on desktop pointers
  function initTilt() {
    if (REDUCED || window.matchMedia("(hover: none)").matches) return;
    var els = document.querySelectorAll(".pcard, .ccard, .pbox, .tcard, .hero-panel, .cti-card");
    els.forEach(function (el) {
      el.style.transition = "transform 0.18s ease, border-color 0.2s ease, box-shadow 0.2s ease";
      el.addEventListener("pointermove", function (e) {
        var r = el.getBoundingClientRect();
        var px = (e.clientX - r.left) / Math.max(1, r.width) - 0.5;
        var py = (e.clientY - r.top) / Math.max(1, r.height) - 0.5;
        el.style.transform = "perspective(900px) rotateX(" + (-py * 4.5).toFixed(2) + "deg) rotateY(" + (px * 5.2).toFixed(2) + "deg) translateY(-3px)";
      });
      el.addEventListener("pointerleave", function () {
        el.style.transform = "";
      });
    });
  }

  // Smooth scroll reveal
  function initReveal() {
    if (REDUCED || typeof IntersectionObserver === "undefined") return;
    var items = document.querySelectorAll(".pcard, .ccard, .pbox, .tcard, .rbox, .step-box, .cti-card");
    var style = document.createElement("style");
    style.textContent = ".rv3d{opacity:0;transform:translateY(16px);transition:opacity .5s ease,transform .5s ease}.rv3d.in{opacity:1;transform:none}";
    document.head.appendChild(style);
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (en) {
        if (en.isIntersecting) {
          en.target.classList.add("in");
          io.unobserve(en.target);
        }
      });
    }, { threshold: 0.08 });
    items.forEach(function (el) {
      el.classList.add("rv3d");
      io.observe(el);
    });
  }

  function boot() {
    document.querySelectorAll("canvas.acad-3d-canvas").forEach(initHeroGlobe);
    initOnionViz();
    initTilt();
    initReveal();
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", boot);
  } else {
    boot();
  }
})();
