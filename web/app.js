const $ = id => document.getElementById(id);
const store = { get() { try { return localStorage.lang; } catch { return null; } }, set(v) { try { localStorage.lang = v; } catch {} } };
let lang = ["ar", "en"].includes(store.get()) ? store.get() : (navigator.language || "").startsWith("ar") ? "ar" : "en";
let setup, me = { cv: null }, kept = { job: "", result: null, hours: 10, all: false, open: new Set() }, visit = 0;

const t = (key, values = {}) => (TEXT[key] || TEXT.e_failed)[lang === "ar" ? 0 : 1].replace(/\{(\w+)\}/g, (_, k) => values[k]);
const esc = v => String(v ?? "").replace(/[&<>"']/g, c => `&#${c.charCodeAt(0)};`);
const pick = item => item[lang];
const skill = id => `<bdi>${esc(pick(setup.skills[id]))}</bdi>`;
const pct = v => Math.round(v * 100) + "%";
const one = v => String(Math.round(v * 10) / 10);
const chips = (ids, kind = "") => `<ul class="chips">${ids.map(s => `<li class="chip ${kind}">${skill(s)}</li>`).join("")}</ul>`;
const row = (name, value, width, note = "", kind = "", extra = "") => `<li><div class="head"><span>${name}</span><span class="num">${value}</span></div><div class="bar ${kind}"><i style="--w:${Math.max(0, Math.min(100, width))}%"></i>${extra}</div>${note ? `<small>${note}</small>` : ""}</li>`;
const trackName = id => esc(pick(setup.tracks[id]));

// The visitor's skills and scores stay in this browser and go along with the requests that need them.
let state = null;
try { state = JSON.parse(localStorage.person || "null"); } catch {}
function keep(value) { state = value; try { value ? localStorage.person = JSON.stringify(value) : localStorage.removeItem("person"); } catch {} }
async function api(path, body) {
  if (path === "cv" && state) body.append("history", JSON.stringify(state.history));
  const options = body instanceof FormData ? { method: "POST", body } : ["setup", "evaluation"].includes(path) ? {}
    : { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(path === "job-link" ? body : { ...body, state }) };
  const response = await fetch("/api/" + path, options);
  const data = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(typeof data.error === "string" ? data.error : "failed");
  if (data.state) keep(data.state);
  return data;
}
const problem = error => t(error instanceof TypeError ? "e_offline" : "e_" + error.message);

// The CV character. Moods: "" (happy), "open" (waiting for a file), "read", "sad".
const guy = (mood = "") => `<svg class="guy ${mood}" viewBox="0 0 212 230" aria-hidden="true"><path class="limb wave" d="M166 150q36-10 34-52"/><path class="limb" d="M42 150q-28 8-26 40"/>
  <path d="M52 10h84l38 36v170q0 14-14 14H52q-14 0-14-14V24q0-14 14-14z" fill="#fff"/><path d="M136 10l38 36h-30q-8 0-8-8z" fill="#7a3ff2"/>
  <g class="look"><g class="blink"><circle cx="82" cy="92" r="9" fill="#3a2358"/><circle cx="130" cy="92" r="9" fill="#3a2358"/></g><path class="smile" d="M88 116q18 16 36 0"/><g class="mouth"><ellipse cx="106" cy="126" rx="21" ry="17"/><path class="tongue" d="M91 134q15-10 30 0q-15 14-30 0"/></g></g>
  <circle cx="64" cy="112" r="8" fill="#ffb1a0"/><circle cx="148" cy="112" r="8" fill="#ffb1a0"/>
  ${[[86, 160], [64, 180], [78, 200]].map(([w, y], i) => `<path class="text" pathLength="100" style="--d:${i * .2}s" d="M62 ${y}h${w}"/>`).join("")}</svg>`;
const still = () => matchMedia("(prefers-reduced-motion: reduce)").matches;
const mood = name => document.querySelectorAll(".stage .guy").forEach(g => g.setAttribute("class", "guy " + name));
addEventListener("pointermove", e => document.querySelectorAll(".guy").forEach(g => {
  const r = g.getBoundingClientRect(), x = e.clientX - r.x - r.width / 2, y = e.clientY - r.y - r.height * .4, far = Math.hypot(x, y) || 1, step = Math.min(8, far / 25);
  g.style.setProperty("--x", x / far * step + "px"); g.style.setProperty("--y", y / far * step + "px");
}));

// It jumps and complains when you press it.
let poke = 0;
addEventListener("click", e => { if (!still()) { const g = e.target.closest?.(".guy"); g?.animate([{ translate: "0 0", rotate: "0deg" }, { scale: "1.15 .82", offset: .15 }, { translate: "0 -46px", rotate: "360deg", scale: ".95 1.06", offset: .6 }, { scale: "1.12 .88", offset: .85 }, { translate: "0 0", rotate: "360deg", scale: "1 1" }], { duration: 850, easing: "ease-in-out" }); const q = g && $("quip"); if (q) { q.textContent = t("quip" + (poke = poke % 3 + 1)); q.getAnimations().forEach(a => a.cancel()); q.animate([{ opacity: 0, transform: "scale(.4)" }, { opacity: 1, transform: "none", offset: .08 }, { opacity: 1, transform: "none", offset: .9 }, { opacity: 0, transform: "none" }], 2600); } } });

const needCv = () => talk([`<h1>${t("need_cv")}</h1>`, `<p>${t("need_cv_t")}</p>`], `<a class="btn" href="#home">${t("start")}</a>`, { tags: ring() });

// The job box: type a name in Arabic or English, or take a suggestion.
const plain = text => text.toLowerCase().replace(/[\u064b-\u0652\u0640]/g, "").replace(/[أإآ]/g, "ا").replace(/ة/g, "ه").replace(/ى/g, "ي").split(/[\s,،/()-]+/).map(w => w.replace(/^ال(?=.{3})/, "")).filter(Boolean);
const COMMON = new Set(plain("developer engineer specialist manager senior junior middle lead intern job مطور مهندس اخصائي مدير مسؤول وظيفه مبرمج متدرب"));
function findJobs(text) {
  const all = plain(text), rare = all.filter(w => !COMMON.has(w)), words = rare.length ? rare : all, joined = words.join("");
  return Object.entries(setup.tracks).map(([id, job]) => {
    const name = plain(job.en + " " + job.ar), other = plain(job.words), hit = (list, w) => list.some(x => x.startsWith(w));
    let score = words.reduce((sum, w) => sum + (hit(name, w) ? 3 : hit(other, w) ? 2 : 0), 0);
    if (joined.length > 2 && name.join("").includes(joined)) score += 3; else if (joined.length > 2 && other.join("").includes(joined)) score += 3;
    if (all.length > 1 && other.join("").includes(all.join(""))) score += 4;
    if (score) score += all.filter(w => COMMON.has(w) && hit(name, w)).length;
    return [id, score];
  }).filter(x => x[1]).sort((a, b) => b[1] - a[1]).slice(0, 6).map(x => x[0]);
}
const picker = hint => `<div class="pick"><input type="search" id="jobname" autocomplete="off" maxlength="80" aria-label="${t(hint)}" placeholder="${t(hint)}"><p class="small" id="jobhint" role="status"></p><div class="row" id="joblist"></div></div>`;
function bindPicker(done) {
  const input = $("jobname"), list = $("joblist"), say = $("jobhint");
  let close = [];
  const draw = () => {
    const typed = input.value.trim(), found = typed ? findJobs(typed) : [], shown = found.length ? found : close;
    say.textContent = typed && !found.length ? t("job_unknown") + (close.length ? " " + t("job_close") : "") : !typed && close.length ? t("job_close") : "";
    list.innerHTML = shown.map(id => `<button type="button" data-track="${id}">${trackName(id)}</button>`).join("");
    list.querySelectorAll("button").forEach(b => b.addEventListener("click", () => { input.disabled = true; list.querySelectorAll("button").forEach(x => x.disabled = true); done(b.dataset.track); }));
  };
  input.addEventListener("input", draw);
  input.addEventListener("keydown", e => { if (e.key === "Enter" && input.value.trim() && findJobs(input.value).length) { e.preventDefault(); list.querySelector("button").click(); } });
  return ids => { close = ids; if (input.isConnected && !input.disabled) draw(); };
}
// The big number counts up from where it was.
function count(from = 0) {
  const b = document.querySelector(".stage h1 b");
  if (!b || still()) return;
  const text = b.textContent, to = parseInt(text), tail = text.replace(/^\d+/, ""), start = performance.now() + (from ? 100 : 650);
  const step = now => { const p = Math.min(1, Math.max(0, (now - start) / 1300)); b.textContent = Math.round(from + (to - from) * (1 - (1 - p) ** 3)) + tail; if (p < 1 && b.isConnected) requestAnimationFrame(step); };
  requestAnimationFrame(step); setTimeout(() => b.textContent = text, 2600);
}
// Things below slide in when they are reached.
function reveal() {
  if (still()) return;
  const seen = new IntersectionObserver(list => list.filter(e => e.isIntersecting).forEach((e, i) => { seen.unobserve(e.target); e.target.style.animationDelay = i * .1 + "s"; e.target.classList.replace("wait", "in"); }));
  document.querySelectorAll(".column > :not(.path), .path li").forEach(x => { x.classList.add("wait"); seen.observe(x); });
}
// Redraw without jumping to the top.
const stay = () => { const y = scrollY; return show(true).then(() => scrollTo({ top: y, behavior: "instant" })); };

// What the person has, the character, and what is left to work on.
// Every page opens with the character talking: speech bubbles, then the visitor's possible replies.
const talk = (says, reply, { mood = "", tags = "", id = "result" } = {}) => `<section class="stage" id="${id}" tabindex="-1"><div class="orbit">${tags}${guy(mood)}<p class="quip" id="quip" role="status"></p></div>
  <div class="chat">${says.map(x => `<div class="say"><div>${x}</div></div>`).join("")}<div class="reply">${reply}</div></div></section>`;
const lines = (first, second) => [`<h1 id="line" role="status">${t(first)}</h1>`, `<p id="hint" role="status">${t(second)}</p>`];
const have = list => `<p>${t(list.length ? "say_have" : "have_none")}</p>${list.length ? chips(list.slice(0, 7)) : ""}`;
const work = list => `<p>${t(list.length ? "say_work" : "work_none")}</p>${list.length ? chips(list.slice(0, 7), "miss") : ""}`;
// Change what it is saying, with a small pop.
function say(first, second) {
  [["line", first], ["hint", second]].forEach(([id, text]) => { const x = $(id); if (!x || text === undefined || x.textContent === text) return; x.textContent = text; if (!still()) x.closest(".say").animate([{ transform: "scale(.85)" }, { transform: "scale(1.03)" }, { transform: "none" }], 350); });
}
// Bubbles arrive one after the other, with typing dots first, while its mouth moves.
async function speak(token) {
  const says = [...document.querySelectorAll(".say, .reply")], face = document.querySelector(".stage .guy"), wait = ms => new Promise(done => setTimeout(done, ms));
  if (!says.length || still()) return;
  says.forEach(x => x.classList.add("hush")); face.classList.add("talk");
  for (const x of says) {
    if (token !== visit) return;
    x.classList.remove("hush");
    if (x.matches(".say")) { x.classList.add("dots"); await wait(550); x.classList.remove("dots"); }
    x.classList.add("in"); await wait(x.matches(".say") ? 450 : 0);
  }
  face.classList.remove("talk");
}
const weeks = n => lang === "en" ? `${n} week${n === 1 ? "" : "s"}` : n === 1 ? "أسبوع" : n === 2 ? "أسبوعين" : `${n} ${n < 11 ? "أسابيع" : "أسبوع"}`;
const face = score => score >= 60 ? "open" : "";
// Extra details stay closed until someone asks for them.
const fold = (id, title, html) => `<details data-fold="${id}" ${kept.open.has(id) ? "open" : ""}><summary>${title}</summary><div class="grid">${html}</div></details>`;
const bindFolds = () => document.querySelectorAll("[data-fold]").forEach(d => d.addEventListener("toggle", () => kept.open[d.open ? "add" : "delete"](d.dataset.fold)));

function planPart({ steps, track }) {
  if (!steps.length) return `<h2>${t("plan_done")}</h2>`;
  const shown = kept.all ? steps : steps.slice(0, 4);
  return `<h2>${t("plan_h", { time: weeks(Math.max(...steps.map(x => x.to_week))) })}</h2>
    <p class="row"><label for="hours">${t("hours")}</label><select id="hours">${[5, 10, 15, 25].map(h => `<option ${h === kept.hours ? "selected" : ""}>${h}</option>`).join("")}</select></p>
    <ol class="path">${shown.map(x => `<li><p class="soft small">${t("week")} <bdi>${x.from_week === x.to_week ? x.from_week : x.from_week + "–" + x.to_week}</bdi> · ${x.hours} ${t("h")}${x.extra ? " · " + t("base") : ""}</p><h3>${skill(x.skill)}</h3>
      <div class="row">${setup.skills[x.skill].link ? `<a href="${esc(setup.skills[x.skill].link)}" target="_blank" rel="noopener noreferrer">${t("resource")}</a>` : ""}<button class="quiet" data-learned="${x.skill}">${t("learned")}</button></div></li>`).join("")}</ol>
    ${shown.length < steps.length ? `<button class="quiet" id="all">${t("show_all", { n: steps.length - shown.length })}</button>` : ""}
    <p><strong>${t("practice")}:</strong> ${setup.projects[track].map(p => esc(p[lang === "ar" ? 1 : 0])).join(lang === "ar" ? "، أو " : ", or ")}.</p><p class="soft small">${t("est")}</p>`;
}

function progressPart() {
  const before = {}, why = r => r === "cv" ? t("r_cv") : r === "track" ? t("r_track") : t("r_skill") + skill(r);
  const items = me.history.map(x => { const old = before[x.track]; before[x.track] = x.score; return { ...x, change: old === undefined ? null : x.score - old }; });
  return `<ul class="bars">${items.map((x, i) => row(`${why(x.reason)} · <span class="soft">${trackName(x.track)}</span>`, `${one(x.score)}${x.change === null ? "" : ` (${x.change >= 0 ? "+" : "−"}${one(Math.abs(x.change))})`}`, x.score, `${new Date(x.at * 1000).toLocaleString(lang === "ar" ? "ar-EG" : "en-GB", { dateStyle: "medium", timeStyle: "short" })}${x.change === null ? " · " + t("first_point") : ""}`, i === items.length - 1 ? "best" : "")).join("")}</ul><p class="soft small">${t("prog_note")}</p>`;
}

const ring = () => {
  const found = me.cv ? Object.keys(me.cv.skills).filter(x => !setup.skills[x].soft) : [], names = [...new Set([...found, "python", "sql", "git", "powerbi", "docker", "excel"])].filter(x => setup.skills[x].en.length <= 11).slice(0, 5);
  return names.map(x => `<span aria-hidden="true">${esc(setup.skills[x].en)}</span>`).join("");
};

const pages = {
  // The character says hello and asks for a CV. After a file is chosen it asks about the job.
  home: () => ({ html: talk(me.cv ? lines("hi_back", "ask_back") : lines("hi", "ask_cv"), `<input type="file" id="file" class="unseen" accept=".pdf,.docx" aria-label="${t("start")}" tabindex="-1"><div class="row" id="ask">${me.cv ? `<a class="btn" href="#me">${t("see_result")}</a>` : ""}<button id="upload" class="${me.cv ? "quiet" : ""}">${t("start")}</button></div>`, { tags: ring(), id: "drop" }), after: bindHome }),

  // The score, what it is made of, and the next step. Everything else is folded.
  me: async () => {
    if (!me.cv) return { html: needCv() };
    const plan = await api("plan", { hours: kept.hours }), score = Math.round(me.readiness.score), d = setup.demand[me.track];
    return { html: `${talk([`<p>${t("ready_for", { job: `<strong>${trackName(me.track)}</strong>` })}</p><h1><b>${score}</b> ${t("of_100")}</h1><p>${t(score >= 75 ? "say_high" : score >= 50 ? "say_mid" : "say_low")}</p>`, have(me.core.filter(c => c.credit >= .7).map(c => c.skill)), work(plan.steps.map(x => x.skill))],
        `<div class="row"><button id="start">${t("start_plan")}</button><button class="quiet" id="other">${t("job_other")}</button></div><div id="change" hidden>${picker("job_type")}</div>`, { mood: face(score) })}
      <section class="column" id="plan">${planPart(plan)}</section>
      <section class="column folds">
        ${fold("points", t("why"), `<ul class="bars">${me.readiness.parts.map(p => row(t("p_" + p.part), `${one(p.points)} / ${p.max}`, 100 * p.points / p.max)).join("")}</ul><h3>${t("core")}</h3><p class="soft small">${t("core_note")} (${d.posts} ${t("posts")}، <bdi>${d.from} – ${d.to}</bdi>)</p><ul class="bars">${me.core.map(c => row(skill(c.skill), pct(c.demand), 100 * c.demand, `<span class="${c.credit >= .7 ? "ok" : "no"}">${t(c.credit >= .7 ? "have" : c.credit ? "part" : "none")}</span>`, c.credit >= .7 ? "" : "old")).join("")}</ul>`)}
        ${cvReport()}${fold("progress", t("progress"), progressPart())}
        <div><button class="quiet" id="forget">${t("forget")}</button></div></section>`, after: (token, calm) => { bindMe(plan.close); count(calm ? kept.score : 0); kept.score = score; } };
  },

  // One box for a link or a job post, then one answer.
  jobs: async () => {
    if (!me.cv) return { html: needCv() };
    const { jobs } = await api("recommend"), r = kept.result;
    return { html: `${r ? report(r) : talk(lines("job_h", "job_ask"), `<form id="jobform"><textarea id="job" rows="2" dir="auto" aria-label="${t("job_box")}" placeholder="${t("job_box")}">${esc(kept.job)}</textarea><button>${t("job_go")}</button></form>`, { tags: ring() })}
      <section class="column"><h2>${t("best_jobs")}</h2><p class="soft small">${t("old_jobs")}</p>${jobs.slice(0, 5).map(j => `<button class="job" data-id="${esc(j.id)}"><span class="pct">${Math.round(j.score)}%</span><strong dir="auto">${esc(j.title)}</strong></button>`).join("")}<p class="error" id="joberror" role="alert"></p></section>`, after: token => { bindJobs(); if (r) count(); } };
  },

  about: async () => {
    const e = await api("evaluation"), top = Math.max(...e.systems.map(s => s.ndcg[0]));
    return { html: `<section class="section wrap grid"><h1>${t("ab_h")}</h1><p>${t("ab_t")}</p>
      <div class="card"><h2>${t("rules")}</h2><div class="scroll"><table><tr><th>${t("rule")}</th><th>${t("ex")}</th><th>${t("share")}</th></tr>${[["r1", "sklearn = Scikit-learn", "100%"], ["r2", "Scikit-learn → Machine Learning", "70%"], ["r3", "MySQL → PostgreSQL", "50%"], ["r4", "Machine Learning → Scikit-learn", "30%"]].map(([k, x, v]) => `<tr><td>${t(k)}</td><td><bdi dir="ltr">${x}</bdi></td><td>${v}</td></tr>`).join("")}</table></div><p class="soft small">${t("rules_t")}</p></div>
      <div class="card"><h2>${t("ev")}</h2><p>${t("ev_t", { cvs: e.cvs, list: e.list })}</p><ul class="bars">${e.systems.map(s => row(t("sys_" + s.id), s.ndcg[0].toFixed(3), 100 * s.ndcg[0], "", s.ndcg[0] === top ? "best" : "", `<u style="--a:${100 * s.ndcg[1]}%;--l:${100 * (s.ndcg[2] - s.ndcg[1])}%"></u><s style="--a:${100 * e.random}%"></s>`)).join("")}</ul><p class="soft small">nDCG@10. ${t("ev_ci")}</p><p><strong>${t("ev_found")}</strong></p><p class="note">${t("ev_limit")}</p></div>
      <div class="card"><h2>${t("ev_new")}</h2><p>${t("ev_new_t", { cvs: e.new_tracks.cvs })}</p><ul class="bars">${e.new_tracks.tracks.map(x => row(trackName(Object.keys(setup.tracks).find(k => setup.tracks[k].category === x.category)), x.M3[0].toFixed(3), 100 * x.M3[0], `<bdi>${x.M3[1].toFixed(2)} – ${x.M3[2].toFixed(2)}</bdi> · TF-IDF <bdi>${x.B1[0].toFixed(3)}</bdi>`, "", `<s style="--a:${100 * e.random}%"></s>`)).join("")}</ul></div>
      <div class="card"><h2>${t("sources")}</h2><div class="row"><a href="https://esco.ec.europa.eu/" target="_blank" rel="noopener noreferrer">ESCO</a><a href="https://aclanthology.org/2024.unlp-1.2" target="_blank" rel="noopener noreferrer">Djinni Recruitment Dataset (MIT)</a><a href="https://huggingface.co/intfloat/multilingual-e5-small" target="_blank" rel="noopener noreferrer">multilingual-e5-small (MIT)</a></div></div></section>` };
  },
};

function cvReport() {
  const list = Object.entries(me.cv.skills), hard = list.filter(([x]) => !setup.skills[x].soft), gentle = list.filter(([x]) => setup.skills[x].soft);
  return fold("found", `${t("found")} (${hard.length})`, `<ul class="proof">${hard.map(([x, i]) => `<li><strong>${skill(x)}</strong><span class="soft" dir="auto">${i.sections[0] === "self" ? t("self") : esc(i.evidence)}</span></li>`).join("")}</ul>${gentle.length ? `<h3>${t("soft")}</h3>${chips(gentle.map(g => g[0]))}` : ""}`)
    + fold("checks", t("checks"), `<ul class="checks">${me.cv.quality.map(q => `<li class="${q.ok ? "ok" : "no"}">${q.ok ? t("c_" + q.code) : t("f_" + q.code) + (q.evidence ? `<bdi>${esc(q.evidence)}</bdi>` : "")}</li>`).join("")}</ul><p class="soft small">${t("checks_note")}</p>`);
}

function report(r) {
  const skills = r.items.filter(i => i.part === "skills").sort((a, b) => b.max - a.max);
  const note = i => i.part === "experience" ? t("years", i) : i.part === "education" ? t("edu") : i.part === "context" ? t("ctx") : t("k_" + i.kind) + (["field", "alternative", "general"].includes(i.kind) ? skill(i.via) : "");
  const items = [...r.items].sort((a, b) => (a.part !== "skills") - (b.part !== "skills") || b.points - a.points);
  return `${talk([`<p>${r.title ? `<strong dir="auto">${esc(r.title)}</strong>` : t("fit")}</p><h1><b>${Math.round(r.score)}%</b> ${t("match")}</h1><p class="small">${t("not_chance")}</p>`, have(skills.filter(i => i.credit >= .7).map(i => i.skill)), work(skills.filter(i => i.credit < .7).map(i => i.skill))],
      `<div class="row"><button id="again">${t("job_again")}</button><a class="btn quiet" href="#me">${t("go_plan")}</a></div>`, { mood: face(r.score) })}
    <section class="column folds">${fold("why", t("why"), `<p class="soft">${t("why_t")}</p><ul class="bars">${items.map(i => row((i.part === "skills" ? skill(i.skill) + (i.required ? "" : ` <span class="soft small">(${t("preferred")})</span>`) : t("p_" + i.part)), `${one(i.points)} / ${one(i.max)}`, 100 * i.points / i.max, note(i))).join("")}</ul>${r.items.some(i => i.part === "context") ? "" : `<p class="soft small">${t("no_ctx")}</p>`}`)}
      ${r.gaps.length ? fold("first", t("first"), `<p class="soft">${t("first_t")}</p><ul class="proof">${r.gaps.slice(0, 7).map(g => `<li><strong>${skill(g.skill)}</strong><span class="soft">${t("gain")} <bdi>${one(g.gain)}</bdi> ${t("pts")}</span></li>`).join("")}</ul><p class="note">${t("honest")}</p>`) : ""}</section>`;
}

// Skills go round the character, in front of it and behind it.
function orbit(token) {
  const box = document.querySelector(".orbit"), tags = [...box.querySelectorAll("span")];
  let angle = .5, last = performance.now(), size = 1;
  const frame = now => {
    if (token !== visit) return;
    const { clientWidth: w, clientHeight: h } = box, state = box.dataset.mood, passed = Math.min(60, now - last);
    last = now; angle += passed * (state === "read" ? .005 : .0009);
    size += ((state === "open" ? .72 : 1) - size) * .1;
    tags.forEach((tag, i) => {
      const a = angle + i * 2 * Math.PI / tags.length, depth = Math.sin(a);
      tag.style.transform = `translate(-50%,-50%) translate(${Math.cos(a) * w * .4 * size}px,${depth * h * .3 * size}px) scale(${.86 + depth * .2})`;
      tag.style.zIndex = depth > 0 ? 2 : 0;
    });
    if (!still()) requestAnimationFrame(frame);
  };
  frame(last);
}

function bindHome() {
  const file = $("file"), drop = $("drop"), ask = $("ask"), feel = name => { mood(name); document.querySelector(".orbit").dataset.mood = name; };
  let busy = false;
  const choose = async chosen => {
    if (!chosen || busy) return;
    say(t("which"), t("privacy")); feel("");
    ask.innerHTML = picker("job_type"); $("jobname").focus({ preventScroll: true });
    const suggest = bindPicker(track => send(chosen, track)), box = $("jobname"), form = new FormData();
    form.append("file", chosen);
    try { suggest((await api("suggest", form)).tracks); } catch (error) { if (box.isConnected && !box.disabled) again(error); }
  };
  const again = error => {
    busy = false;
    say(t("oops"), problem(error)); feel("sad"); file.value = "";
    ask.innerHTML = `<button id="upload">${t("again")}</button>`; $("upload").addEventListener("click", () => file.click());
  };
  const send = async (chosen, track) => {
    busy = true;
    const form = new FormData();
    form.append("file", chosen); form.append("track", track);
    say(t("reading")); feel("read");
    try {
      const [answer] = await Promise.all([api("cv", form), new Promise(done => setTimeout(done, 1500))]);  // long enough to see it read
      me = answer; kept.result = null; kept.all = false; location.hash = "me";
    } catch (error) {
      again(error);
    }
  };
  $("upload").addEventListener("click", () => file.click());
  file.addEventListener("change", () => choose(file.files[0]));
  drop.addEventListener("dragover", e => { e.preventDefault(); feel("open"); });
  drop.addEventListener("dragleave", e => { if (!drop.contains(e.relatedTarget)) feel(""); });
  drop.addEventListener("drop", e => { e.preventDefault(); feel(""); choose(e.dataTransfer.files[0]); });
}

function bindMe(close) {
  bindFolds();
  const suggest = bindPicker(async track => { try { me = await api("track", { track }); kept.result = null; kept.all = false; } catch {} await show(); scrollTo({ top: 0, behavior: "instant" }); });
  suggest(close);
  $("other").addEventListener("click", () => { $("change").hidden = !$("change").hidden; if (!$("change").hidden) $("jobname").focus(); });
  $("start").addEventListener("click", () => $("plan").scrollIntoView({ block: "start" }));
  $("hours")?.addEventListener("change", e => { kept.hours = +e.target.value; stay(); });
  $("all")?.addEventListener("click", () => { kept.all = true; stay(); });
  document.querySelectorAll("[data-learned]").forEach(b => b.addEventListener("click", async () => { b.disabled = true; try { me = await api("learned", { skill: b.dataset.learned }); kept.result = null; } catch {} stay(); }));
  $("forget").addEventListener("click", async () => {
    if (!confirm(t("sure"))) return;
    keep(null); me = { cv: null }; kept.result = null; kept.job = ""; location.hash = "home";
  });
}

function bindJobs() {
  bindFolds();
  const open = result => { kept.result = result; return show().then(() => { scrollTo({ top: 0, behavior: "instant" }); $("result")?.focus({ preventScroll: true }); }); };
  $("again")?.addEventListener("click", () => { kept.result = null; kept.job = ""; show().then(() => $("job")?.focus()); });
  $("job")?.addEventListener("input", e => { kept.job = e.target.value; const linkedin = /^(https?:\/\/)?([\w-]+\.)*(linkedin\.com|lnkd\.in)(\/\S*)?$/i.test(kept.job.trim()); say(t("job_h"), t(linkedin ? "e_link_linkedin" : "job_ask")); });
  $("job")?.addEventListener("keydown", e => { if (e.key === "Enter" && isLink($("job").value)) { e.preventDefault(); $("jobform").requestSubmit(); } });
  $("jobform")?.addEventListener("submit", async event => {
    event.preventDefault();
    const box = $("job"), button = $("jobform").querySelector("button"), link = isLink(box.value);
    button.disabled = box.disabled = true; say(t(link ? "getting" : "weighing"), ""); mood("read"); document.querySelector(".orbit").dataset.mood = "read";
    try {
      if (link) box.value = kept.job = (await api("job-link", { url: box.value.trim() })).job;
      const [result] = await Promise.all([api("match", { job: box.value }), new Promise(done => setTimeout(done, 1000))]);
      if (button.isConnected) await open(result);
    } catch (error) { say(t("oops"), problem(error)); mood("sad"); document.querySelector(".orbit").dataset.mood = ""; button.disabled = box.disabled = false; }
  });
  document.querySelectorAll(".job").forEach(b => b.addEventListener("click", async () => { b.disabled = true; try { await open(await api("match", { job_id: b.dataset.id })); } catch (error) { $("joberror").textContent = problem(error); b.disabled = false; } }));
}
const isLink = text => /^(https?:\/\/\S+|(www\.)?[\w-]+(\.[\w-]+)+(\/\S*)?)$/i.test(text.trim());

async function show(calm) {
  const token = ++visit, id = pages[location.hash.slice(1)] ? location.hash.slice(1) : "home";
  document.documentElement.lang = lang; document.documentElement.dir = lang === "ar" ? "rtl" : "ltr";
  $("lang").textContent = t("other"); $("lang").lang = lang === "ar" ? "en" : "ar";
  $("nav").innerHTML = ["home", "me", "jobs"].map(p => `<a href="#${p}" ${p === id ? 'aria-current="page"' : ""}>${t("n_" + p)}</a>`).join("");
  $("foot").innerHTML = `<img src="/me.jpg" alt="${t("name")}" width="84" height="84"><span>${t("by")} <strong>${t("name")}</strong></span><a href="https://github.com/MarwaWaheed" target="_blank" rel="noopener noreferrer">GitHub</a>`;
  document.body.dataset.page = id;
  document.title = "SkillMizan | " + t("n_" + id);
  let page;
  try { page = await pages[id](); } catch (error) { page = { html: `<section class="section wrap"><p class="error">${problem(error)}</p></section>` }; }
  if (token !== visit) return;
  $("page").innerHTML = page.html;
  page.after?.(token, calm);
  if (document.querySelector(".orbit span")) orbit(token);
  if (!calm) { reveal(); speak(token); }
}

$("lang").addEventListener("click", () => { lang = lang === "ar" ? "en" : "ar"; store.set(lang); show(); });
addEventListener("hashchange", () => show().then(() => scrollTo({ top: 0, behavior: "instant" })));
(async () => {
  try { [setup, me] = await Promise.all([api("setup"), api("me")]); show(); }
  catch (error) { $("page").innerHTML = `<section class="section wrap"><p class="error">${problem(error)}</p></section>`; }
})();
