"use strict";
const $ = (id) => document.getElementById(id);

const STEPS = [
  ["Set the stage", "Get your tools ready"],
  ["Understand", "Read the brief, ask questions"],
  ["Spec", "Write the one-page plan"],
  ["Build small", "Tools first, then the agent"],
  ["Prove it", "Run tests, read the results"],
  ["Fix one", "Fix the most important failure"],
  ["Close", "Say what works and what's next"],
];
const CHECKPOINTS = [[15, "Plan agreed"], [35, "First live call"], [50, "First test table"]];
const MAX_MIN = 60;
const CHANNEL = { voice: "Phone call", phone: "Phone call", chat: "Chat", email: "Email" };
const STUCK = "I'm stuck on this step. Explain it again more simply, with an example.";
const WORDS = "Explain the technical words in your last message in plain English.";

let sid = null, S = null, busy = false, clockBase = 0, clockAt = 0, pendingSpec = null, cases = [];

/* ---------- API ---------- */
async function api(path, opts) {
  const r = await fetch(path, opts);
  let body = null;
  try { body = await r.json(); } catch (e) { /* no body */ }
  if (!r.ok) throw new Error((body && (body.detail || body.error)) || "Something went wrong (" + r.status + "). Try again.");
  return body;
}
const post = (p, data) => api(p, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(data) });

/* ---------- safe rendering: escape first, then a few markdown bits ---------- */
function esc(s) { return s.replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c])); }
function inline(s) { return esc(s).replace(/`([^`\n]+)`/g, "<code>$1</code>").replace(/\*\*([^*\n]+)\*\*/g, "<strong>$1</strong>"); }

function copyButton(getText) {
  const b = document.createElement("button");
  b.type = "button"; b.className = "copy"; b.textContent = "Copy";
  b.addEventListener("click", async () => {
    try { await navigator.clipboard.writeText(getText()); b.textContent = "Copied"; b.classList.add("done"); }
    catch (e) { b.textContent = "Select and copy"; }
    setTimeout(() => { b.textContent = "Copy"; b.classList.remove("done"); }, 1600);
  });
  return b;
}

function friendlyPosition(t) {
  return t.split("·").map((x) => x.trim())
    .filter((x) => x && !/^start$/i.test(x))
    .map((x) => x.replace(/^beat (\d+) of (\d+)$/i, "part $1 of $2").replace(/^gate (\d) at (\d+)$/i, "checkpoint $1 at $2 min"))
    .join(" · ");
}
function renderProse(text, el, isCoach, first) {
  const lines = text.split("\n");
  const d = document.createElement("div"); d.className = "prose";
  lines.forEach((line, i) => {
    const t = line.trim();
    if (isCoach && first && i === 0 && /(Step \d+ of \d+|beat \d+ of \d+)/i.test(t)) {
      const e = document.createElement("p"); e.className = "eyebrow"; e.textContent = friendlyPosition(t); el.appendChild(e); return;
    }
    if (isCoach && /^[✓✗]/.test(t)) {
      const s = document.createElement("span"); s.className = "check " + (t[0] === "✓" ? "ok" : "no"); s.innerHTML = inline(t); d.appendChild(s); return;
    }
    if (d.childNodes.length) d.appendChild(document.createElement("br"));
    const span = document.createElement("span"); span.innerHTML = inline(line); d.appendChild(span);
  });
  if (d.childNodes.length) el.appendChild(d);
}

function render(el, text, isCoach) {
  el.textContent = "";
  const parts = text.split(/^```[^\n]*\n([\s\S]*?)^```[ \t]*$/m);
  let first = true;
  parts.forEach((p, i) => {
    if (i % 2 === 1) {
      const wrap = document.createElement("div"); wrap.className = "codewrap";
      const pre = document.createElement("pre"); const code = document.createElement("code");
      code.textContent = p.replace(/\n$/, "");
      pre.appendChild(code); wrap.appendChild(pre); wrap.appendChild(copyButton(() => code.textContent)); el.appendChild(wrap);
      first = false;
    } else if (p.trim()) {
      p.trim().split(/\n{2,}/).forEach((para) => { renderProse(para, el, isCoach, first); first = false; });
    }
  });
}

function addMsg(role, text) {
  document.querySelectorAll(".msg.latest").forEach((m) => m.classList.remove("latest"));
  const a = document.createElement("article"); a.className = "msg " + role + " latest";
  const who = document.createElement("h3"); who.className = "who"; who.textContent = role === "user" ? "You" : "Coach";
  const body = document.createElement("div"); body.className = "body";
  a.appendChild(who); a.appendChild(body); $("log").appendChild(a);
  if (text) render(body, text, role !== "user");
  scrollLog();
  return body;
}
function scrollLog() { const l = $("log"); l.scrollTop = l.scrollHeight; if (window.innerWidth <= 960) l.lastElementChild && l.lastElementChild.scrollIntoView({ block: "end" }); }

/* ---------- "your next move" + quick replies ---------- */
function lastCoachText() {
  const msgs = (S && S.messages) || [];
  for (let i = msgs.length - 1; i >= 0; i--) if (msgs[i].role !== "user" && msgs[i].content) return msgs[i].content;
  return "";
}
function updateNext(text) {
  const lines = (text || "").split("\n").map((l) => l.trim()).filter((l) => l && !l.startsWith("```"));
  const last = lines.length ? lines[lines.length - 1].replace(/\*\*/g, "") : "";
  const next = $("next"), q = $("quick");
  q.textContent = "";
  if (!last) { next.hidden = true; return; }
  next.hidden = false;
  $("next-text").innerHTML = inline(last).replace(/&quot;([^&]{1,24})&quot;/g, "<mark>“$1”</mark>");
  const chips = [];
  const m = last.match(/["“]([a-z][a-z ]{0,14})["”]/i);
  if (m && /type|say|send|reply/i.test(last)) chips.push([m[1], m[1], true]);
  else if (/\bdone\b/i.test(last)) chips.push(["done", "done", true]);
  else if (/\bnext\b/i.test(last)) chips.push(["next", "next", true]);
  chips.push(["I'm stuck", STUCK, false], ["What do these words mean?", WORDS, false]);
  chips.forEach(([label, text, main]) => {
    const b = document.createElement("button"); b.type = "button"; b.textContent = label; if (main) b.className = "main";
    b.addEventListener("click", () => send(text, false)); q.appendChild(b);
  });
  if (/paste/i.test(last)) {
    const h = document.createElement("span"); h.className = "hint"; h.textContent = "Paste the last lines Claude Code printed into the box below.";
    q.appendChild(h);
  }
}

/* ---------- start page ---------- */
async function loadHealth() {
  const h = await api("/api/health");
  $("key-missing").hidden = !!h.key_present;
  $("cost-cap").textContent = "$" + Number(h.cost_cap_usd).toFixed(2);
}

async function loadCases(selectSlug) {
  const box = $("cases");
  try { cases = await api("/api/cases"); } catch (e) { $("setup-error").textContent = e.message; cases = []; }
  box.textContent = "";
  const order = { easy: 0, medium: 1, hard: 2 };
  cases.sort((a, b) => (order[a.difficulty] ?? 1) - (order[b.difficulty] ?? 1));
  cases.forEach((c, i) => {
    const l = document.createElement("label"); l.className = "case";
    const inp = document.createElement("input"); inp.type = "radio"; inp.name = "case"; inp.value = c.slug;
    inp.checked = selectSlug ? c.slug === selectSlug : i === 0;
    inp.addEventListener("change", syncFolderHint);
    const b = document.createElement("span"); b.className = "case-body";
    const t = document.createElement("span"); t.className = "case-title"; t.textContent = c.title;
    const meta = document.createElement("span"); meta.className = "case-meta";
    [[c.difficulty, "chip " + c.difficulty], [CHANNEL[c.channel] || c.channel, "chip"], [c.agent_name ? "Agent: " + c.agent_name : "", "chip"]]
      .filter(([x]) => x).forEach(([txt, cls]) => { const s = document.createElement("span"); s.className = cls; s.textContent = txt; meta.appendChild(s); });
    const s = document.createElement("span"); s.className = "case-text"; s.textContent = c.summary || "";
    b.append(t, meta, s); l.append(inp, b); box.appendChild(l);
  });
  if (!cases.length) { const p = document.createElement("p"); p.className = "hint"; p.textContent = "No practice problems yet. Make one below."; box.appendChild(p); }
  syncFolderHint();
}
function selectedCase() { const i = document.querySelector('input[name="case"]:checked'); return i ? i.value : ""; }
function syncFolderHint() {
  const slug = selectedCase() || "my-first-agent";
  $("mkdir-cmd").textContent = "mkdir -p ~/coach-builds/" + slug;
  $("folder-input").placeholder = "~/coach-builds/" + slug;
}
document.querySelectorAll("[data-copy]").forEach((b) => {
  const fresh = copyButton(() => $(b.dataset.copy).textContent); b.replaceWith(fresh);
});

$("setup-form").addEventListener("submit", async (e) => {
  e.preventDefault(); $("setup-error").textContent = "";
  const slug = selectedCase();
  if (!slug) { $("setup-error").textContent = "Pick a practice problem first (question 1)."; return; }
  const mode = document.querySelector('input[name="mode"]:checked').value;
  $("start-btn").disabled = true;
  try {
    const r = await post("/api/sessions", { case_slug: slug, mode, build_folder: $("folder-input").value.trim() });
    sid = r.id; localStorage.setItem("abc-session", sid);
    enter(r.state);
    send("start", true);
  } catch (err) {
    $("setup-error").textContent = /folder/i.test(err.message) ? err.message + " Make the folder first (question 3), or leave the box empty." : err.message;
  }
  $("start-btn").disabled = false;
});

/* ---------- generator ---------- */
$("gen-toggle").addEventListener("click", () => {
  const g = $("gen"), open = g.hidden; g.hidden = !open; $("gen-toggle").setAttribute("aria-expanded", String(open));
  if (open) $("gen-req").focus();
});
async function generate(random) {
  const req = $("gen-req").value.trim();
  if (!random && !req) { $("gen-status").textContent = "Describe the agent in a sentence first, or press Surprise me."; return; }
  ["gen-go", "gen-random"].forEach((id) => ($(id).disabled = true));
  $("gen-preview").hidden = true; $("gen-save").hidden = true;
  $("gen-status").textContent = "Writing your practice problem… this takes a minute or two. You can leave this page open.";
  try {
    const spec = await post("/api/cases/generate", { requirements: req, random, difficulty: $("gen-diff").value || null });
    pendingSpec = spec; showPreview(spec);
    $("gen-status").textContent = "Here it is. If it looks right, add it to your list.";
    $("gen-save").hidden = false;
  } catch (err) { $("gen-status").textContent = err.message; }
  ["gen-go", "gen-random"].forEach((id) => ($(id).disabled = false));
}
function showPreview(s) {
  const p = $("gen-preview"); p.textContent = "";
  const h = document.createElement("h4"); h.textContent = s.title || "New practice problem";
  const sum = document.createElement("p"); sum.textContent = s.summary || "";
  const dl = document.createElement("dl");
  [["Company", s.company], ["Agent", s.agent_name], ["Channel", CHANNEL[s.channel] || s.channel], ["Difficulty", s.difficulty],
   ["Rules", (s.rules || []).length], ["Tools", (s.tools || []).length], ["Test scenarios", (s.scenarios || []).length]]
    .forEach(([k, v]) => { if (v === undefined || v === null || v === "") return; const dt = document.createElement("dt"); dt.textContent = k; const dd = document.createElement("dd"); dd.textContent = String(v); dl.append(dt, dd); });
  p.append(h, sum, dl);
  if ((s.rules || []).length) {
    const t = document.createElement("p"); t.className = "hint"; t.textContent = "Some of its rules:";
    const ul = document.createElement("ul");
    s.rules.slice(0, 4).forEach((r) => { const li = document.createElement("li"); li.textContent = r.text || r.id; ul.appendChild(li); });
    p.append(t, ul);
  }
  p.hidden = false;
}
$("gen-go").addEventListener("click", () => generate(false));
$("gen-random").addEventListener("click", () => generate(true));
$("gen-save").addEventListener("click", async () => {
  try {
    const r = await post("/api/cases", { spec: pendingSpec });
    $("gen-status").textContent = "Added. It's selected above.";
    $("gen-save").hidden = true; $("gen-preview").hidden = true;
    await loadCases(r.slug);
  } catch (err) { $("gen-status").textContent = err.message; }
});

/* ---------- coaching screen ---------- */
function enter(state) {
  $("setup").hidden = true; $("app").hidden = false; $("restart").hidden = false;
  $("log").textContent = "";
  (state.messages || []).forEach((m, i) => { if (!(i === 0 && m.role === "user" && m.content === "start")) addMsg(m.role, m.content); });
  const c = cases.find((x) => x.slug === state.case_slug);
  const modeName = { guided: "Learn step by step", paced: "Against the clock", drill: "Mock interview" }[state.mode] || state.mode;
  $("top-case").textContent = (c ? c.title : state.case_slug) + " · " + modeName; $("top-case").hidden = false;
  apply(state); refreshBuild();
  $("chat-input").focus();
}

function apply(state) {
  S = state; clockBase = state.elapsed_s || 0; clockAt = Date.now();
  const step = state.step ?? 0;
  const ol = $("steps"); ol.textContent = "";
  STEPS.forEach(([name, what], i) => {
    const li = document.createElement("li");
    const n = document.createElement("span"); n.className = "s-name"; n.textContent = (i === 0 ? "" : i + ". ") + name;
    const w = document.createElement("span"); w.className = "s-what"; w.textContent = what;
    li.append(n, w);
    if (i === step) { li.className = "current"; li.setAttribute("aria-current", "step"); } else if (i < step) li.className = "done";
    ol.appendChild(li);
  });
  const cur = ol.querySelector(".current"); if (cur) cur.scrollIntoView({ block: "nearest", inline: "center" });

  const sp = state.spend || {}, cap = sp.cap_usd || 5, usd = sp.usd || 0;
  $("cost-usd").textContent = "$" + Number(usd).toFixed(2); $("cost-cap").textContent = "$" + Number(cap).toFixed(2);
  $("cost").classList.toggle("warn", usd >= cap * 0.8);

  $("clock-panel").hidden = state.mode === "guided";
  $("t-start").hidden = !!state.clock_running; $("t-pause").hidden = !state.clock_running;
  $("t-start").textContent = state.elapsed_s ? "Resume clock" : "Start clock";
  $("t-gate").hidden = !state.next_gate;
  $("debrief").hidden = !(state.mode === "drill" && state.phase !== "debrief");

  $("folder-form").hidden = !!state.build_dir;
  $("build-path").textContent = state.build_dir || "No folder chosen yet. The coach will help you make one, then add it here.";
  if (!busy) updateNext(lastCoachText());
  tick();
}

function tick() {
  if (!S || S.mode === "guided") return;
  const s = S.clock_running ? clockBase + (Date.now() - clockAt) / 1000 : clockBase;
  const min = s / 60;
  $("clock").textContent = String(Math.floor(s / 60)).padStart(2, "0") + ":" + String(Math.floor(s % 60)).padStart(2, "0");
  $("track-fill").style.setProperty("--w", Math.min(100, (min / MAX_MIN) * 100) + "%");
  const hit = S.gate_minutes || {}; const ul = $("checkpoints"); ul.textContent = "";
  let late = false;
  CHECKPOINTS.forEach(([at, name], i) => {
    const li = document.createElement("li"); const k = String(i + 1);
    const a = document.createElement("span"); a.textContent = name;
    const b = document.createElement("span");
    if (hit[k] !== undefined) { li.className = "hit"; b.textContent = "✓ at " + Math.round(hit[k]) + " min"; }
    else if (S.next_gate === i + 1) {
      li.className = "next-cp" + (min > at ? " late" : ""); b.textContent = "by " + at + " min";
      late = min > at;
    } else b.textContent = "by " + at + " min";
    li.append(a, b); ul.appendChild(li);
  });
  $("track").dataset.state = late ? "late" : "ok";
  $("clock-note").textContent = !S.clock_running && !S.elapsed_s ? "Start the clock when you begin Step 1." :
    late ? "You're past this checkpoint. Cut scope: make the smallest version work, then move on." : "";
}
setInterval(tick, 1000);

async function clock(action) { try { apply(await post("/api/sessions/" + sid + "/clock", { action })); } catch (e) { setStatus(e.message, true); } }
$("t-start").addEventListener("click", () => clock("start"));
$("t-pause").addEventListener("click", () => clock("pause"));
$("t-gate").addEventListener("click", () => clock("gate"));
$("debrief").addEventListener("click", async () => {
  try { apply(await post("/api/sessions/" + sid + "/phase", { phase: "debrief" })); send("The hour is over. Start the debrief.", false); }
  catch (e) { setStatus(e.message, true); }
});
$("folder-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  try { apply(await post("/api/sessions/" + sid + "/folder", { path: $("folder-set").value.trim() })); refreshBuild(); setStatus("Build folder saved. The coach can now check your work."); }
  catch (err) { setStatus(err.message, true); }
});

async function refreshBuild() {
  if (!sid) return;
  try {
    const b = await api("/api/sessions/" + sid + "/build");
    $("build-note").textContent = S && S.build_dir ? (b.note || "") : "";
    const files = b.files || [];
    const ul = $("files"); ul.textContent = "";
    files.slice(0, 80).forEach((f) => { const li = document.createElement("li"); li.textContent = f; ul.appendChild(li); });
    if (!files.length) { const li = document.createElement("li"); li.textContent = "Nothing yet"; ul.appendChild(li); }
    $("files-count").textContent = files.length ? "(" + files.length + ")" : "";
    $("commits").textContent = b.git_log || "No saved checkpoints yet.";
    $("diffstat").textContent = [b.git_status, b.diff_stat].filter(Boolean).join("\n");
  } catch (e) { $("build-note").textContent = e.message; }
}
$("refresh").addEventListener("click", refreshBuild);

/* ---------- chat ---------- */
function setStatus(t, err) { const s = $("status"); s.textContent = t || ""; s.classList.toggle("error", !!err); }
function setBusy(b) {
  busy = b; $("send").disabled = b;
  $("quick").querySelectorAll("button").forEach((x) => (x.disabled = b));
}

async function send(text, hidden) {
  if (busy || !text.trim()) return;
  setBusy(true); setStatus("");
  if (!hidden) addMsg("user", text);
  const body = addMsg("coach", "");
  body.innerHTML = '<span class="typing" aria-label="Coach is writing"><i></i><i></i><i></i></span>';
  let acc = "", failed = false;
  try {
    const r = await fetch("/api/sessions/" + sid + "/messages", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ text, retry: false }) });
    if (!r.ok) { let d = {}; try { d = await r.json(); } catch (e) {} throw new Error(d.detail || d.error || "Something went wrong (" + r.status + "). Try again."); }
    const reader = r.body.getReader(), dec = new TextDecoder(); let buf = "";
    for (;;) {
      const { value, done } = await reader.read(); if (done) break;
      buf += dec.decode(value, { stream: true });
      let i;
      while ((i = buf.indexOf("\n\n")) >= 0) {
        const line = buf.slice(0, i).trim(); buf = buf.slice(i + 2);
        if (!line.startsWith("data:")) continue;
        let ev; try { ev = JSON.parse(line.slice(5)); } catch (e) { continue; }
        if (ev.type === "text") { acc += ev.text; render(body, acc, true); scrollLog(); }
        else if (ev.type === "retract") { acc = ""; body.innerHTML = '<span class="typing"><i></i><i></i><i></i></span>'; setStatus("Tidying up the reply…"); }
        else if (ev.type === "tool") setStatus("Checking your build folder" + (ev.input && ev.input.path ? ": " + ev.input.path : "") + "…");
        else if (ev.type === "notice") setStatus(ev.message);
        else if (ev.type === "lint_flag") { /* format notes are for maintainers, not learners */ }
        else if (ev.type === "error") { failed = true; setStatus(ev.message, true); if (!acc) body.parentElement.remove(); }
        else if (ev.type === "state") apply(ev.state);
      }
    }
  } catch (err) { failed = true; setStatus(err.message, true); if (!acc) body.parentElement.remove(); }
  setBusy(false);
  if (!failed) setStatus("");
  updateNext(acc || lastCoachText());
  refreshBuild(); $("chat-input").focus();
}
$("chat-form").addEventListener("submit", (e) => { e.preventDefault(); const t = $("chat-input").value; if (!t.trim() || busy) return; $("chat-input").value = ""; send(t, false); });
$("chat-input").addEventListener("keydown", (e) => { if (e.key === "Enter" && !e.shiftKey && !e.isComposing) { e.preventDefault(); $("chat-form").requestSubmit(); } });

/* ---------- help + start over ---------- */
const help = $("help");
STEPS.forEach(([n, w]) => { const li = document.createElement("li"); li.innerHTML = "<b>" + esc(n) + "</b>: " + esc(w); $("steps-help").appendChild(li); });
$("help-open").addEventListener("click", () => help.showModal());
$("help-close").addEventListener("click", () => help.close());
help.addEventListener("click", (e) => { if (e.target === help) help.close(); });
$("restart").addEventListener("click", () => {
  if (!confirm("Start over with a new problem? This conversation stays saved on this computer, but this page will go back to the start.")) return;
  localStorage.removeItem("abc-session"); sid = null; S = null;
  $("app").hidden = true; $("setup").hidden = false; $("restart").hidden = true; $("top-case").hidden = true;
  $("cost-usd").textContent = "$0.00"; window.scrollTo(0, 0);
});

(async function init() {
  await loadHealth().catch(() => {});
  await loadCases();
  const old = localStorage.getItem("abc-session");
  if (old) {
    try { sid = old; enter(await api("/api/sessions/" + old)); }
    catch (e) { sid = null; localStorage.removeItem("abc-session"); }
  }
})();
