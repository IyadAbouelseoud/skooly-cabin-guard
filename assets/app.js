// CabinGuard local dashboard. No external scripts, fonts or CDNs: it must work offline.
"use strict";

const I18N = {
  en: {
    tagline: "Skooly knows who got on. CabinGuard checks nobody is left behind.",
    setup: "Setup", pin: "Driver PIN", view: "What the AI sees", viewHint: "Outlines only. The real picture never leaves the board and is never saved.", lItem: "Bag left", judges: "Numbers and proof", local: "Works without internet", simulated: "Practice: pretend sensors", why: "Why this result",
    trial: "Test trial label", notTrial: "Not a test trial", truthPerson: "Person really present",
    truthEmpty: "Cabin really empty", endTrip: "End trip and check cabin", ack: "Acknowledge alert",
    hazard: "The person has been helped off the bus", confirm: "I walked the bus. Nobody is inside.",
    close: "Close trip", cabin: "Cabin seat map", cabinHint: "Back of the bus at the top, camera at the front (bottom).",
    lPerson: "Person", lUncertain: "Uncertain", lClear: "Seen empty", lHidden: "Not visible", lUnknown: "Not checked",
    scenario: "Simulator scenario", sensors: "Sensors", metrics: "Measured on this run", evidence: "Evidence and sync",
    timeline: "Tamper-evident log", front: "FRONT: camera", aisle: "aisle",
    privacy: "No faces, no identities, no video stored or sent. A human always confirms the inspection.",
    expected: "Expected result", noReasons: "At the last stop, press End trip.",
    temp: "Air temperature", hum: "Humidity", light: "Light (relative)", dist: "Distance, seat 1A",
    move: "Movement", missing: "missing", stale: "stale", endToAlert: "Button to answer",
    detToAlert: "Person seen to alarm", inferP50: "AI time per picture (typical)", inferP95: "AI time per picture (slow)",
    frames: "Pictures checked", scanTime: "Scan duration", model: "Model", bridge: "MCU link",
    outbox: "Waiting to sync", synced: "Synced to Skooly", online: "Skooly server", chain: "Log integrity",
    chainOk: "intact", chainBad: "TAMPERED at event", escalated: "Escalated to the school: no one acknowledged",
    heat: "Heat escalation", lang: "العربية", rise: "Temp trend",
  },
  ar: {
    tagline: "سكولي يعرف من صعد، وكابن قارد يتأكد أن لا أحد بقي في الحافلة.",
    setup: "الإعداد", pin: "رمز السائق", view: "ما يراه الذكاء الاصطناعي", viewHint: "خطوط فقط. الصورة الحقيقية لا تغادر اللوحة ولا تُحفظ أبداً.", lItem: "حقيبة متروكة", judges: "الأرقام والأدلة", local: "يعمل بدون إنترنت", simulated: "تدريب: مستشعرات وهمية", why: "سبب النتيجة",
    trial: "تصنيف التجربة", notTrial: "ليست تجربة اختبار", truthPerson: "يوجد شخص فعلاً",
    truthEmpty: "المقصورة فارغة فعلاً", endTrip: "إنهاء الرحلة وفحص المقصورة", ack: "تأكيد استلام التنبيه",
    hazard: "تم إنزال الشخص من الحافلة", confirm: "تفقّدت الحافلة ولا أحد فيها",
    close: "إغلاق الرحلة", cabin: "خريطة مقاعد المقصورة", cabinHint: "مؤخرة الحافلة في الأعلى، والكاميرا في المقدمة (الأسفل).",
    lPerson: "شخص", lUncertain: "غير مؤكد", lClear: "شوهد فارغاً", lHidden: "غير مرئي", lUnknown: "لم يُفحص",
    scenario: "سيناريو المحاكاة", sensors: "المستشعرات", metrics: "قياسات هذا الفحص", evidence: "الأدلة والمزامنة",
    timeline: "سجل الأحداث (مقاوم للتلاعب)", front: "المقدمة: الكاميرا", aisle: "الممر",
    privacy: "لا وجوه ولا هويات ولا فيديو يُحفظ أو يُرسل. الإنسان يؤكد الفحص دائماً.",
    expected: "النتيجة المتوقعة", noReasons: "عند آخر محطة، اضغط إنهاء الرحلة.",
    temp: "حرارة الهواء", hum: "الرطوبة", light: "الإضاءة (نسبية)", dist: "المسافة، المقعد 1A",
    move: "الحركة", missing: "مفقود", stale: "قديم", endToAlert: "من إنهاء الرحلة إلى التنبيه",
    detToAlert: "من الرصد إلى التنبيه", inferP50: "زمن الاستدلال p50", inferP95: "زمن الاستدلال p95",
    frames: "صور جيدة مفحوصة", scanTime: "مدة الفحص", model: "النموذج", bridge: "اتصال المتحكم",
    outbox: "بانتظار المزامنة", synced: "تمت مزامنته مع سكولي", online: "خادم سكولي", chain: "سلامة السجل",
    chainOk: "سليم", chainBad: "تم العبث عند الحدث", escalated: "تم التصعيد إلى المدرسة: لم يرد أحد",
    heat: "تصعيد الحرارة", lang: "English", rise: "اتجاه الحرارة",
  },
};

let lang = localStorage.getItem("cg-lang") || "en";
let last = null;
const $ = (id) => document.getElementById(id);
const t = (k) => (I18N[lang] && I18N[lang][k]) || I18N.en[k] || k;

async function api(path, body) {
  const opts = body === undefined ? {} : {
    method: "POST", headers: { "Content-Type": "application/json", "X-CabinGuard": "1" }, body: JSON.stringify(body),
  };
  const res = await fetch(path, opts);
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.message || data.error || res.statusText);
  return data;
}

function applyLang() {
  document.documentElement.lang = lang;
  document.documentElement.dir = lang === "ar" ? "rtl" : "ltr";
  document.querySelectorAll("[data-i18n]").forEach((el) => { el.textContent = t(el.dataset.i18n); });
  $("langBtn").textContent = t("lang");
}

function fmt(v, unit, digits = 1) {
  return v === null || v === undefined ? "–" : `${Number(v).toFixed(digits)}${unit}`;
}

function sensorRow(label, r, unit, digits) {
  if (!r || !r.valid) return [label, `<span class="bad">${t("missing")}</span>`];
  return [label, fmt(r.value, unit, digits)];
}

function table(el, rows) {
  el.innerHTML = rows.map(([k, v]) => `<tr><td>${k}</td><td>${v}</td></tr>`).join("");
}

function esc(s) {
  return String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
}

function seatState(s, id) {
  const st = s.zones[id] || "unknown";
  return st !== "person" && (s.items || []).some((i) => i.zone === id) ? "item" : st;
}

function renderView(s) {
  $("viewSeats").innerHTML = s.zone_map.zones.filter((z) => z.row > 0).map((z) => {
    const [x, y, w, h] = z.rect.map(Number);
    return `<rect class="s-${seatState(s, z.id)}" x="${x}" y="${y}" width="${w}" height="${h}" rx="8"/><text x="${x + 8}" y="${y + h - 10}">${esc(z.id)}</text>`;
  }).join("");
}

function renderCabin(s) {
  const zones = s.zone_map.zones;
  const rows = [...new Set(zones.filter((z) => z.row > 0).map((z) => z.row))].sort((a, b) => b - a);
  const aisle = seatState(s, "AISLE");
  const seat = (id) => {
    const item = (s.items || []).find((i) => i.zone === id);
    return `<div class="seat z-${seatState(s, id)}">${esc(id)}${item ? `<small>${esc(item.label)}</small>` : ""}</div>`;
  };
  let html = "";
  for (const r of rows) {
    const a = zones.find((z) => z.row === r && z.side === "A");
    const b = zones.find((z) => z.row === r && z.side === "B");
    html += `<div class="row">${a ? seat(a.id) : "<div></div>"}<div class="aisle z-${aisle}">${t("aisle")}</div>${b ? seat(b.id) : "<div></div>"}</div>`;
  }
  html += `<div class="front">${t("front")}</div>`;
  $("cabin").innerHTML = html;
}

function render(s) {
  last = s;
  $("simBadge").hidden = !s.simulated;
  $("tripBadge").textContent = s.trip_id;
  const st = $("status");
  st.dataset.state = s.state;
  st.classList.toggle("escalated", s.escalated && !s.acknowledged);
  $("stateText").textContent = s.state_text;
  $("stateSub").textContent = s.escalated ? t("escalated") : s.busy ? "…" : "";
  const reasons = s.reason_text.length ? s.reason_text : [t("noReasons")];
  $("reasons").innerHTML = reasons.map((r) => `<li>${esc(r)}</li>`).join("");

  const decided = ["URGENT", "RECHECK", "CLEAR_CANDIDATE", "FAULT"].includes(s.state);
  $("endTrip").disabled = s.busy || !(s.state === "TRIP_ACTIVE" || decided);
  $("ackBtn").hidden = !(s.state === "URGENT" && !s.acknowledged);
  $("confirmBox").hidden = !["URGENT", "RECHECK", "CLEAR_CANDIDATE"].includes(s.state) || s.busy;
  $("hazardRow").hidden = s.state !== "URGENT";
  $("closeBtn").hidden = s.state !== "HUMAN_CONFIRMED";
  renderCabin(s);
  renderView(s);

  const sn = s.sensors || {};
  table($("sensors"), [
    sensorRow(t("temp"), sn.thermo_c, " °C", 1),
    sensorRow(t("hum"), sn.humidity, " %", 0),
    sensorRow(t("light"), sn.light_rel, "", 2),
    sensorRow(t("dist"), sn.distance_mm, " mm", 0),
    sensorRow(t("move"), sn.movement_g, " g", 2),
    [t("rise"), fmt(s.temp_rise_c_per_min, " °C/min", 2)],
  ]);
  const m = s.metrics || {};
  table($("metrics"), [
    [t("endToAlert"), fmt(m.end_trip_to_alert_ms, " ms", 0)],
    [t("detToAlert"), fmt(m.detection_to_alert_ms, " ms", 0)],
    [t("inferP50"), fmt(m.inference_ms_p50, " ms", 0)],
    [t("inferP95"), fmt(m.inference_ms_p95, " ms", 0)],
    [t("frames"), m.frames_valid ?? "–"],
    [t("scanTime"), fmt(m.scan_duration_s, " s", 1)],
    [t("heat"), s.heat_escalation ? `<span class="bad">ON</span>` : "–"],
  ]);
  const o = s.outbox || {};
  const online = o.configured ? (o.online === null ? "…" : o.online ? `<span class="ok">online</span>` : `<span class="bad">offline</span>`) : "not configured";
  table($("evidence"), [
    [t("model"), esc(s.detector.model_id || "?")],
    [t("bridge"), s.bridge_ok ? `<span class="ok">OK</span>` : `<span class="bad">LOST</span>`],
    [t("chain"), s.log_chain.ok ? `<span class="ok">${t("chainOk")} (${s.log_chain.events})</span>` : `<span class="bad">${t("chainBad")} ${s.log_chain.first_bad_event}</span>`],
    [t("outbox"), o.pending ?? 0],
    [t("synced"), o.synced_total ?? 0],
    [t("online"), online],
  ]);
}

async function refreshTimeline() {
  try {
    const events = await api("/api/events?limit=30");
    $("timeline").innerHTML = events.map((e) => {
      const why = (e.reasons || []).join(", ");
      return `<li><code>#${e.id}</code><span><b>${esc(e.event_type)}</b> · ${esc(e.state)}${why ? " · " + esc(why) : ""}</span><code>${esc(e.hash.slice(0, 10))}…</code></li>`;
    }).join("");
  } catch (_) { /* dashboard keeps going; the status poll shows connection problems */ }
}

async function poll() {
  try {
    render(await api(`/api/status?lang=${lang}`));
  } catch (err) {
    $("stateText").textContent = "Dashboard lost the board";
    $("status").dataset.state = "FAULT";
  }
}

// The outline picture is only asked for while this page is open, so the board saves work otherwise.
function loadView() {
  if (document.hidden) { setTimeout(loadView, 1000); return; }
  const next = new Image();
  next.onload = () => { $("view").src = next.src; $("viewCard").hidden = false; setTimeout(loadView, 300); };
  next.onerror = () => setTimeout(loadView, 2000);
  next.src = `/api/view.jpg?t=${Date.now()}`;
}

async function loadScenarios() {
  try {
    const data = await api("/api/sim/scenarios");
    $("simPanel").hidden = false;
    const sel = $("scenario");
    sel.innerHTML = data.scenarios.map((s) => `<option value="${esc(s.name)}">${esc(s.title)}</option>`).join("");
    sel.value = data.current;
    const showExpected = () => {
      const s = data.scenarios.find((x) => x.name === sel.value);
      $("scenarioExpected").textContent = s ? `${t("expected")}: ${s.expected}` : "";
    };
    showExpected();
    sel.addEventListener("change", async () => {
      await api("/api/sim/scenario", { name: sel.value });
      showExpected();
    });
  } catch (_) { /* not in simulator mode */ }
}

function act(fn) {
  return async () => {
    $("msg").textContent = "";
    try { await fn(); } catch (err) { $("msg").textContent = err.message; }
    poll(); refreshTimeline();
  };
}

$("endTrip").addEventListener("click", act(() => api("/api/end_trip", { truth: $("truth").value || null })));
$("ackBtn").addEventListener("click", act(() => api("/api/ack", {})));
$("confirmBtn").addEventListener("click", act(async () => {
  await api("/api/confirm", { pin: $("pin").value, hazard_resolved: $("hazard").checked });
  $("pin").value = ""; $("hazard").checked = false;
}));
$("closeBtn").addEventListener("click", act(() => api("/api/close", {})));
$("langBtn").addEventListener("click", () => {
  lang = lang === "en" ? "ar" : "en";
  localStorage.setItem("cg-lang", lang);
  applyLang();
  poll();
});

applyLang();
loadScenarios();
loadView();
poll();
refreshTimeline();
setInterval(poll, 500);
setInterval(refreshTimeline, 2000);
