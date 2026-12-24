// Setup page: shows which parts answer, and lets you drag one box onto each seat.
"use strict";

const NAMES = {
  camera: "USB camera", ai_model: "AI model", thermo: "Thermo (temperature)", distance: "Distance",
  movement: "Movement", light: "Light", buzzer: "Buzzer", pixels: "Pixels (lights)", vibro: "Vibro (vibration)",
};
const W = 640, H = 480, MIN = 30, SVG = "http://www.w3.org/2000/svg";
const $ = (id) => document.getElementById(id);
const boxes = {}; // seat -> [x, y, w, h]
let loaded = false;

async function post(path, body) {
  const res = await fetch(path, {
    method: "POST", headers: { "Content-Type": "application/json", "X-CabinGuard": "1" }, body: JSON.stringify(body),
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.message || data.error || res.statusText);
}

async function refresh() {
  try {
    const info = await (await fetch("/api/setup")).json();
    $("parts").replaceChildren(...Object.keys(NAMES).map((k) => {
      const li = document.createElement("li"), name = document.createElement("span"), b = document.createElement("b");
      const v = info.parts[k];
      name.textContent = NAMES[k];
      b.textContent = v === true ? "OK" : v === false ? "Not found" : "No answer";
      b.className = v === true ? "yes" : "no";
      li.append(name, b);
      return li;
    }));
    const d = info.detail;
    $("detail").textContent = [d.board, d.camera_ai].filter((t) => t && t !== "ok").join(" | ");
    if (!loaded) {
      for (const z of info.zone_map.zones) boxes[z.id] = z.rect.slice();
      loaded = true;
      draw();
    }
  } catch (_) {
    $("detail").textContent = "The board does not answer. Is the app running?";
  }
  setTimeout(refresh, 1500);
}

function el(tag, attrs) {
  const e = document.createElementNS(SVG, tag);
  for (const [k, v] of Object.entries(attrs)) e.setAttribute(k, v);
  return e;
}

function draw() {
  $("seats").replaceChildren(...Object.entries(boxes).map(([id, [x, y, w, h]]) => {
    const g = el("g", { "data-seat": id });
    const label = el("text", { x: x + 8, y: y + 22 });
    label.textContent = id === "AISLE" ? "Aisle" : id;
    g.append(el("rect", { x, y, width: w, height: h, rx: 8 }), label,
      el("circle", { cx: x + w, cy: y + h, r: 10, "data-corner": 1 }));
    return g;
  }));
}

function pointer(ev) {
  const r = $("seats").getBoundingClientRect();
  return [(ev.clientX - r.left) * W / r.width, (ev.clientY - r.top) * H / r.height];
}

$("seats").addEventListener("pointerdown", (ev) => {
  const g = ev.target.closest("g");
  if (!g) return;
  ev.preventDefault();
  const id = g.dataset.seat, corner = ev.target.dataset.corner, start = pointer(ev), from = boxes[id].slice();
  const clamp = (v, lo, hi) => Math.round(Math.min(hi, Math.max(lo, v)));
  const move = (e) => {
    const [px, py] = pointer(e), dx = px - start[0], dy = py - start[1], b = boxes[id];
    if (corner) {
      b[2] = clamp(from[2] + dx, MIN, W - from[0]);
      b[3] = clamp(from[3] + dy, MIN, H - from[1]);
    } else {
      b[0] = clamp(from[0] + dx, 0, W - from[2]);
      b[1] = clamp(from[1] + dy, 0, H - from[3]);
    }
    draw();
  };
  const up = () => { removeEventListener("pointermove", move); removeEventListener("pointerup", up); };
  addEventListener("pointermove", move);
  addEventListener("pointerup", up);
});

$("testBtn").addEventListener("click", async () => {
  try { await post("/api/test_outputs", {}); $("testMsg").textContent = "Running the test now."; }
  catch (err) { $("testMsg").textContent = err.message; }
});

$("saveBtn").addEventListener("click", async () => {
  try {
    await post("/api/zones", { pin: $("pin").value, zones: boxes });
    $("saveMsg").textContent = "Saved. The seats are kept after a restart.";
  } catch (err) { $("saveMsg").textContent = err.message; }
});

function loadView() {
  const next = new Image();
  next.onload = () => { $("view").src = next.src; setTimeout(loadView, 300); };
  next.onerror = () => setTimeout(loadView, 1500);
  next.src = `/api/view.jpg?t=${Date.now()}`;
}

refresh();
loadView();
