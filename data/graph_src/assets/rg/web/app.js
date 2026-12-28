/* Research Graph dashboard — vanilla JS, no dependencies.
 *
 * Fetches /api/graph, runs a small self-authored force-directed layout on a
 * <canvas>, colors nodes by type and outlines them by status, labels edges by
 * kind, and shows node detail in a side panel. All offline; no external code. */

"use strict";

const TYPE_COLORS = {
  hypothesis: "#6ea8fe",
  finding:    "#5fd0a0",
  dead_end:   "#e06c75",
  question:   "#d6a85f",
  artifact:   "#b58cff",
  note:       "#8a93a3",
};
const DEFAULT_COLOR = "#8a93a3";

// status -> outline {color, width, dash}
const STATUS_STYLE = {
  open:         { color: "#3a4452", width: 1.5, dash: [] },
  confirmed:    { color: "#5fd0a0", width: 3,   dash: [] },
  refuted:      { color: "#e06c75", width: 3,   dash: [] },
  inconclusive: { color: "#d6a85f", width: 2,   dash: [4, 3] },
  abandoned:    { color: "#6b7480", width: 2,   dash: [2, 4] },
};
const DEFAULT_STATUS = { color: "#3a4452", width: 1.5, dash: [] };

const typeColor = (t) => TYPE_COLORS[t] || DEFAULT_COLOR;
const statusStyle = (s) => STATUS_STYLE[s] || DEFAULT_STATUS;

// ---------------------------------------------------------------------------
// State
// ---------------------------------------------------------------------------
const canvas = document.getElementById("canvas");
const ctx = canvas.getContext("2d");

let nodes = [];          // {id,type,title,...,x,y,vx,vy}
let edges = [];          // {source,target,kind,...}
let nodeById = new Map();
let view = { scale: 1, offsetX: 0, offsetY: 0 };
let selectedId = null;
let query = "";
let dragNode = null;
let panning = false;
let lastMouse = { x: 0, y: 0 };
let dpr = window.devicePixelRatio || 1;

// ---------------------------------------------------------------------------
// Layout (force simulation)
// ---------------------------------------------------------------------------
const SIM = {
  repulsion: 9000,   // many-body repulsion numerator (force = repulsion / d2)
  minDist2: 400,     // floor on d2 for repulsion (= 20^2) — prevents explosive forces
  spring: 0.008,     // edge spring constant (loose; edges stretch freely)
  restLen: 140,      // base ideal edge length (scaled up by graph size, see below)
  center: 0.0015,    // weak gravity toward world origin
  damping: 0.82,     // velocity retained per tick
  maxSpeed: 30,      // per-node speed clamp (world units/tick) — kills blow-up
};

// Cooling schedule (alpha = simulation "temperature").
let alpha = 1;
const ALPHA_DECAY = 0.02;    // exponential cool-down per tick (~4.4s to rest @60fps)
const ALPHA_MIN = 0.005;     // stop stepping below this
const ALPHA_REHEAT = 0.7;    // alpha floor restored on interaction

function reheat() { alpha = Math.max(alpha, ALPHA_REHEAT); }

function stepSimulation() {
  const n = nodes.length;

  // Size-adaptive spacing: bigger graphs get longer edges and more spread.
  const sizeBoost = 1 + Math.min(n, 400) / 200;          // 1.0 .. ~3.0
  const restLen = SIM.restLen * sizeBoost;               // 140 .. ~420
  const repulsion = SIM.repulsion * (0.5 + 0.5 * sizeBoost);

  for (let i = 0; i < n; i++) {
    const a = nodes[i];
    a.fx = 0; a.fy = 0;
  }
  // Repulsion between every pair (fine for graphs up to a few hundred nodes).
  for (let i = 0; i < n; i++) {
    const a = nodes[i];
    for (let j = i + 1; j < n; j++) {
      const b = nodes[j];
      let dx = a.x - b.x, dy = a.y - b.y;
      let d2 = dx * dx + dy * dy;
      if (d2 < 0.01) { dx = Math.random() - 0.5; dy = Math.random() - 0.5; d2 = 0.01; }
      // Floor d2 so near-coincident nodes can't produce an explosive force.
      const eff = d2 < SIM.minDist2 ? SIM.minDist2 : d2;
      const f = repulsion / eff;
      const d = Math.sqrt(d2);
      const fx = (dx / d) * f, fy = (dy / d) * f;
      a.fx += fx; a.fy += fy;
      b.fx -= fx; b.fy -= fy;
    }
  }
  // Loose spring attraction along edges.
  for (const e of edges) {
    const a = nodeById.get(e.source), b = nodeById.get(e.target);
    if (!a || !b) continue;
    const dx = b.x - a.x, dy = b.y - a.y;
    const d = Math.hypot(dx, dy) || 0.01;
    const f = (d - restLen) * SIM.spring;
    const fx = (dx / d) * f, fy = (dy / d) * f;
    a.fx += fx; a.fy += fy;
    b.fx -= fx; b.fy -= fy;
  }
  // Centering + alpha-scaled, clamped integration.
  for (const node of nodes) {
    node.fx += -node.x * SIM.center;
    node.fy += -node.y * SIM.center;
    if (node === dragNode) { node.vx = 0; node.vy = 0; continue; }
    node.vx = (node.vx + node.fx) * SIM.damping;
    node.vy = (node.vy + node.fy) * SIM.damping;
    // Clamp speed so no node can fly off during a transient large force.
    const sp = Math.hypot(node.vx, node.vy);
    if (sp > SIM.maxSpeed) {
      const k = SIM.maxSpeed / sp;
      node.vx *= k; node.vy *= k;
    }
    // Scale displacement by temperature so the layout cools to rest.
    node.x += node.vx * alpha;
    node.y += node.vy * alpha;
  }

  // Cool down toward zero.
  alpha += (0 - alpha) * ALPHA_DECAY;
}

// ---------------------------------------------------------------------------
// Coordinate transforms (world <-> screen)
// ---------------------------------------------------------------------------
function worldToScreen(x, y) {
  return { x: x * view.scale + view.offsetX, y: y * view.scale + view.offsetY };
}
function screenToWorld(x, y) {
  return { x: (x - view.offsetX) / view.scale, y: (y - view.offsetY) / view.scale };
}
const nodeRadius = (node) =>
  8 + (node.confidence != null ? node.confidence * 6 : 2);

// ---------------------------------------------------------------------------
// Rendering
// ---------------------------------------------------------------------------
function matches(node) {
  if (!query) return true;
  const q = query.toLowerCase();
  return (node.title || "").toLowerCase().includes(q) ||
         (node.body || "").toLowerCase().includes(q) ||
         (node.outcome || "").toLowerCase().includes(q) ||
         (node.type || "").toLowerCase().includes(q) ||
         node.id.toLowerCase().includes(q);
}

function draw() {
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  ctx.clearRect(0, 0, canvas.width / dpr, canvas.height / dpr);

  // Edges
  ctx.lineWidth = 1;
  for (const e of edges) {
    const a = nodeById.get(e.source), b = nodeById.get(e.target);
    if (!a || !b) continue;
    const pa = worldToScreen(a.x, a.y), pb = worldToScreen(b.x, b.y);
    const active = query && (matches(a) || matches(b));
    ctx.strokeStyle = active ? "rgba(110,168,254,0.55)" : "rgba(120,130,145,0.28)";
    ctx.beginPath();
    ctx.moveTo(pa.x, pa.y);
    ctx.lineTo(pb.x, pb.y);
    ctx.stroke();
    drawArrow(pa, pb, nodeRadius(b) * view.scale);
    if (view.scale > 0.75) {
      const mx = (pa.x + pb.x) / 2, my = (pa.y + pb.y) / 2;
      ctx.fillStyle = "rgba(138,147,163,0.85)";
      ctx.font = "10px 'Roboto Mono', monospace";
      ctx.textAlign = "center";
      ctx.fillText(e.kind, mx, my - 3);
    }
  }

  // Nodes
  for (const node of nodes) {
    const p = worldToScreen(node.x, node.y);
    const r = nodeRadius(node) * view.scale;
    const dim = query && !matches(node);
    const st = statusStyle(node.status);
    ctx.globalAlpha = dim ? 0.18 : 1;

    ctx.beginPath();
    ctx.arc(p.x, p.y, r, 0, Math.PI * 2);
    ctx.fillStyle = typeColor(node.type);
    ctx.fill();

    ctx.setLineDash(st.dash);
    ctx.lineWidth = (node.id === selectedId ? st.width + 2 : st.width);
    ctx.strokeStyle = node.id === selectedId ? "#ffffff" : st.color;
    ctx.stroke();
    ctx.setLineDash([]);

    if (view.scale > 0.6 && !dim) {
      ctx.fillStyle = "#d7dde5";
      ctx.font = "11px Roboto, sans-serif";
      ctx.textAlign = "center";
      const label = node.title.length > 26 ? node.title.slice(0, 25) + "…" : node.title;
      ctx.fillText(label, p.x, p.y + r + 12);
    }
    ctx.globalAlpha = 1;
  }
}

function drawArrow(pa, pb, targetR) {
  const ang = Math.atan2(pb.y - pa.y, pb.x - pa.x);
  const tipX = pb.x - Math.cos(ang) * (targetR + 2);
  const tipY = pb.y - Math.sin(ang) * (targetR + 2);
  const size = 6;
  ctx.fillStyle = "rgba(120,130,145,0.45)";
  ctx.beginPath();
  ctx.moveTo(tipX, tipY);
  ctx.lineTo(tipX - Math.cos(ang - 0.4) * size, tipY - Math.sin(ang - 0.4) * size);
  ctx.lineTo(tipX - Math.cos(ang + 0.4) * size, tipY - Math.sin(ang + 0.4) * size);
  ctx.closePath();
  ctx.fill();
}

function frame() {
  if (alpha >= ALPHA_MIN) stepSimulation();  // step only while warm; cool to idle
  draw();                                    // always repaint (pan/zoom/drag stay live)
  requestAnimationFrame(frame);
}

// ---------------------------------------------------------------------------
// Hit testing & interaction
// ---------------------------------------------------------------------------
function nodeAt(sx, sy) {
  for (let i = nodes.length - 1; i >= 0; i--) {
    const node = nodes[i];
    const p = worldToScreen(node.x, node.y);
    const r = nodeRadius(node) * view.scale + 3;
    if ((sx - p.x) ** 2 + (sy - p.y) ** 2 <= r * r) return node;
  }
  return null;
}

function relMouse(evt) {
  const rect = canvas.getBoundingClientRect();
  return { x: evt.clientX - rect.left, y: evt.clientY - rect.top };
}

canvas.addEventListener("mousedown", (evt) => {
  const m = relMouse(evt);
  const hit = nodeAt(m.x, m.y);
  if (hit) {
    dragNode = hit;
    hit.vx = 0; hit.vy = 0;   // pin: zero velocity while grabbed
    reheat();                 // re-warm so neighborhood re-relaxes
    selectNode(hit.id);
  } else {
    panning = true;
    canvas.classList.add("grabbing");
  }
  lastMouse = m;
});

window.addEventListener("mousemove", (evt) => {
  const m = relMouse(evt);
  if (dragNode) {
    const w = screenToWorld(m.x, m.y);
    dragNode.x = w.x; dragNode.y = w.y;
    reheat();
  } else if (panning) {
    view.offsetX += m.x - lastMouse.x;
    view.offsetY += m.y - lastMouse.y;
  }
  lastMouse = m;
});

window.addEventListener("mouseup", () => {
  dragNode = null;
  panning = false;
  canvas.classList.remove("grabbing");
});

canvas.addEventListener("wheel", (evt) => {
  evt.preventDefault();
  const m = relMouse(evt);
  const before = screenToWorld(m.x, m.y);
  const factor = evt.deltaY < 0 ? 1.1 : 1 / 1.1;
  view.scale = Math.max(0.2, Math.min(4, view.scale * factor));
  const after = screenToWorld(m.x, m.y);
  view.offsetX += (after.x - before.x) * view.scale;
  view.offsetY += (after.y - before.y) * view.scale;
}, { passive: false });

// ---------------------------------------------------------------------------
// Side panel
// ---------------------------------------------------------------------------
const panel = document.getElementById("panel");
const panelBody = document.getElementById("panel-body");

function selectNode(id) {
  selectedId = id;
  const node = nodeById.get(id);
  if (!node) return;
  const outgoing = edges.filter((e) => e.source === id);
  const incoming = edges.filter((e) => e.target === id);
  const esc = (s) => (s == null ? "" : String(s)
    .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;"));

  let html = "";
  html += `<span class="p-type" style="background:${typeColor(node.type)}">${esc(node.type)}</span> `;
  html += `<span class="p-status">${esc(node.status)}</span>`;
  html += `<div class="p-title">${esc(node.title)}</div>`;
  html += `<div class="p-id">${esc(node.id)}</div>`;

  if (node.confidence != null) {
    html += `<div class="p-field"><div class="p-label">confidence ${node.confidence}</div>`;
    html += `<div class="p-meter"><div style="width:${Math.round(node.confidence * 100)}%"></div></div></div>`;
  }
  if (node.body) html += field("body", esc(node.body));
  if (node.outcome) html += field("outcome", esc(node.outcome));
  if (node.tags && node.tags.length)
    html += `<div class="p-field"><div class="p-label">tags</div>` +
            node.tags.map((t) => `<span class="p-tag">${esc(t)}</span>`).join("") + `</div>`;

  html += edgeList("outgoing", outgoing, "target");
  html += edgeList("incoming", incoming, "source");

  panelBody.innerHTML = html;
  panel.classList.remove("hidden");
  panelBody.querySelectorAll(".p-edge").forEach((el) => {
    el.addEventListener("click", () => {
      const tid = el.getAttribute("data-id");
      const t = nodeById.get(tid);
      if (t) { selectNode(tid); centerOn(t); }
    });
  });

  function field(label, value) {
    return `<div class="p-field"><div class="p-label">${label}</div><div class="p-value">${value}</div></div>`;
  }
  function edgeList(label, list, endpoint) {
    if (!list.length) return "";
    const rows = list.map((e) => {
      const other = nodeById.get(e[endpoint]);
      const title = other ? esc(other.title) : esc(e[endpoint]);
      const arrow = endpoint === "target" ? "→" : "←";
      return `<div class="p-edge" data-id="${esc(e[endpoint])}">` +
             `<span class="kind">${arrow} ${esc(e.kind)}</span> ${title}</div>`;
    }).join("");
    return `<div class="p-field"><div class="p-label">${label} (${list.length})</div>${rows}</div>`;
  }
}

function centerOn(node) {
  view.offsetX = canvas.clientWidth / 2 - node.x * view.scale;
  view.offsetY = canvas.clientHeight / 2 - node.y * view.scale;
}

document.getElementById("panel-close").addEventListener("click", () => {
  panel.classList.add("hidden");
  selectedId = null;
});

// ---------------------------------------------------------------------------
// Data loading
// ---------------------------------------------------------------------------
async function load() {
  const res = await fetch("/api/graph");
  const data = await res.json();
  const prev = nodeById;
  nodeById = new Map();
  nodes = data.nodes.map((n) => {
    const old = prev.get(n.id);
    return Object.assign({}, n, {
      x: old ? old.x : (Math.random() - 0.5) * 400,
      y: old ? old.y : (Math.random() - 0.5) * 400,
      vx: 0, vy: 0,
    });
  });
  nodes.forEach((n) => nodeById.set(n.id, n));
  edges = data.edges;
  renderStats(data);
  renderLegend();
  alpha = 1;   // full reheat on (re)load so the layout relaxes from scratch
}

function renderStats(data) {
  const byStatus = {};
  data.nodes.forEach((n) => { byStatus[n.status] = (byStatus[n.status] || 0) + 1; });
  const parts = Object.keys(byStatus).sort().map((k) => `${k} ${byStatus[k]}`);
  document.getElementById("stats").textContent =
    `${data.nodes.length} nodes · ${data.edges.length} edges` +
    (parts.length ? `  ·  ${parts.join("  ")}` : "");
}

function renderLegend() {
  const presentTypes = [...new Set(nodes.map((n) => n.type))];
  const presentStatus = [...new Set(nodes.map((n) => n.status))];
  document.getElementById("legend-types").innerHTML = presentTypes.map((t) =>
    `<div class="legend-row"><span class="swatch" style="background:${typeColor(t)}"></span>${t}</div>`
  ).join("") || '<div class="legend-hint">no nodes yet</div>';
  document.getElementById("legend-status").innerHTML = presentStatus.map((s) => {
    const st = statusStyle(s);
    return `<div class="legend-row"><span class="swatch ring" style="border:2px ${st.dash.length ? "dashed" : "solid"} ${st.color}"></span>${s}</div>`;
  }).join("");
}

// ---------------------------------------------------------------------------
// Resize, search, refresh
// ---------------------------------------------------------------------------
function resize() {
  dpr = window.devicePixelRatio || 1;
  canvas.width = canvas.clientWidth * dpr;
  canvas.height = canvas.clientHeight * dpr;
  if (view.offsetX === 0 && view.offsetY === 0) {
    view.offsetX = canvas.clientWidth / 2;
    view.offsetY = canvas.clientHeight / 2;
  }
}
window.addEventListener("resize", resize);

document.getElementById("search").addEventListener("input", (e) => {
  query = e.target.value.trim();
});
document.getElementById("refresh").addEventListener("click", load);

// ---------------------------------------------------------------------------
// Boot
// ---------------------------------------------------------------------------
resize();
load().then(() => requestAnimationFrame(frame));
