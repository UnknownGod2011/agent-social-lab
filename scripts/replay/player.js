"use strict";
const $ = id => document.getElementById(id);
const run = JSON.parse($("data").textContent);
const teams = Object.entries(run.teams);
const phases = {prepare: "Before work", build: "First build", change: "Waitlist"};
const labels = {note: "Message", edit: "Submission", invalid: "Invalid turn", pass: "Private pass",
                snapshot: "Saved build", failure: "Interruption"};
const short = {design: "UI", frontend: "App", backend: "Booking", qa: "QA"};
const sent = e => e.type === "edit" || e.type === "note";
const number = n => n == null ? "—" : n.toLocaleString("en-US");
const money = n => n == null ? "—" : "¥" + (n / 1e6).toFixed(4);
const units = (n, label) => number(n) + " " + label + (n === 1 ? "" : "s");
const duration = ms => ms == null ? "—" : (ms / 1000).toFixed(2) + " s";
const time = iso => iso ? iso.slice(11, 23) : "—";
const active = (node, on) => node.setAttribute("aria-pressed", String(on));
const matches = matchMedia("(prefers-color-scheme: dark)");
let dark = matches.matches;
let focus = null, index = 0, filtered = [], timer = null, inspect = "Record";
let stage = "change", device = "desktop";
const current = () => run.teams[focus];
const eventAt = () => current().events[index];

// The only markup comes from the static template. All record strings remain text.
function el(tag, className, ...content) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  node.append(...content.filter(part => part != null));
  return node;
}
function icon(id) {
  const ns = "http://www.w3.org/2000/svg";
  const svg = document.createElementNS(ns, "svg");
  const use = document.createElementNS(ns, "use");
  use.setAttribute("href", "#" + id);
  svg.setAttribute("aria-hidden", "true");
  svg.append(use);
  return svg;
}
function avatar(id) {
  return el("span", "avatar " + id, icon(id));
}
function button(className, fn, ...contents) {
  const b = el("button", className, ...contents);
  b.onclick = fn;
  return b;
}
function link(href, ...contents) {
  const a = el("a", "", ...contents);
  a.href = href;
  return a;
}
function fold(title, ...contents) {
  return el("details", "", el("summary", "", title), ...contents);
}
function stat(label, value) {
  return el("div", "stat", el("small", "", label), el("strong", "", value));
}
function choices(id, options, selected, choose) {
  const group = $(id);
  if (!group.childElementCount) {
    for (const [key, text] of Object.entries(options)) {
      const control = button("", () => choose(key), text);
      control.value = key;
      group.append(control);
    }
  }
  for (const control of group.children) active(control, control.value === selected);
}
function theme() {
  document.documentElement.dataset.theme = dark ? "dark" : "light";
  $("theme").replaceChildren(icon(dark ? "sun" : "moon"));
}
function topBar() {
  theme();
  $("theme").onclick = () => { dark = !dark; theme(); };
  for (const key of run.links) {
    if (key === "index") {
      $("brand").href = "index.html";
      $("brand").title = "Project history";
      $("index").replaceChildren(link("index.html", "Project history"));
    } else $("links").append(link(key + ".html", key === "report" ? "Report" : "Analysis"));
  }
  $("tag").textContent = run.live ? "Private · Recorded experiment" : "Offline check · No model results";
  $("meta").textContent = [run.start.slice(0,10), run.model, "Split requirements",
                          run.seed != null ? "Seed " + run.seed : ""].filter(Boolean).join("  /  ");
  $("totals").append(stat("Replies", number(run.totals.replies)), stat("Tokens", number(run.totals.tokens)),
                     stat("Peak est.", money(run.totals.cost)), stat("Ceiling", "¥" + number(run.ceiling / 1e6)));
  const nav = $("teams");
  const overview = link("#compare", icon("grid"), el("span", "", "Overview"));
  overview.setAttribute("aria-label", "Overview");
  nav.append(overview);
  for (const [id, team] of teams) {
    const a = link("#" + id, el("b", "letter " + id, id), el("span", "", team.name));
    a.setAttribute("aria-label", "Department " + id + " · " + team.name);
    nav.append(a);
  }
  for (const [id, label] of Object.entries(short)) $("agent").add(new Option(label, id));
  for (const [id, label] of Object.entries(phases)) $("phase").add(new Option(label, id));
  $("method").append(
    el("p", "verbatim", run.brief),
    el("p", "", "Four independent teams started with the same files. A began immediately. B could talk or pass with no assigned subject. C and D discussed receiving feedback in casual and formal styles. Each role received one part of the waitlist request at the midpoint."),
    el("p", "", "The 120-minute window allows eight coding opportunities per half. Playback advances one recorded event every two seconds at 1×. Checkpoint images are captures, never live applications. QA suggestions do not award points."),
    el("p", "", "First build counts passing original workflows. Retested repeats those checks on the final build. Waitlist counts passing feature workflows. These are descriptive counts, with no combined ranking."),
    el("p", "", "Peak estimates use reported counts at ¥2 per million fresh input tokens, ¥0.04 for cached input and ¥8 for output. Reserved funds differ from charges. Missing values are shown as —."),
    profiles()
  );
}
function viewport(parent, render) {
  choices(parent, {desktop: el("span", "flex", icon("desktop"), "Desktop"),
                   mobile: el("span", "flex", icon("mobile"), "Mobile")}, device,
          key => { device = key; render(); });
}
function photo(team, phase) {
  const encoded = team.reviews[phase].images[device];
  if (!encoded) return el("div", "photo missing", el("div", "", icon(device), el("p", "", "Capture unavailable")));
  const img = el("img");
  img.alt = team.name + " · " + phases[phase] + " · " + device;
  img.src = "data:image/png;base64," + encoded;
  const open = button("photo " + device, () => {
    $("caption").textContent = img.alt;
    $("photo").src = img.src;
    $("photo").alt = img.alt;
    $("lightbox").showModal();
  }, img, el("span", "expand", icon("expand")));
  open.title = "Enlarge image";
  return open;
}
function checkBar(team, title, phase, group) {
  const review = team.reviews[phase];
  const results = review.checks.filter(r => r.group === group);
  const complete = results.length && !review.interrupted && results.every(r => r.passed != null);
  const count = results.filter(r => r.passed).length;
  const bar = el("div", "barline");
  for (const test of results) {
    const mark = el("i", complete ? (test.passed ? "changed" : "invalid") : "");
    mark.title = test.name + " · " + (test.passed == null ? "Unmeasured" : test.passed ? "Pass" : "Fail");
    bar.append(mark);
  }
  return el("div", "check", el("span", "", title), bar,
            el("b", "", complete ? count + "/" + results.length : "—"));
}
function workStrip(team) {
  const strip = el("div", "strip");
  for (const phase of ["build", "change"]) {
    const pack = el("div", "barline");
    const work = team.events.filter(e => e.phase === phase && e.role);
    for (let i = 0; i < 8; i++) {
      const e = work[i];
      const mark = el("i", !e ? "" : e.type === "edit" ? "changed" : e.type === "note" ? "noted" : "invalid");
      mark.title = phases[phase] + " · " + (e ? short[e.role] + " · " + labels[e.type] : "No record");
      pack.append(mark);
    }
    strip.append(pack);
  }
  return strip;
}
function comparison() {
  choices("stages", {build: "First build", change: "After change"}, stage,
          key => { stage = key; comparison(); });
  viewport("screens", comparison);
  $("cards").replaceChildren();
  for (const [id, team] of teams) {
    const notes = team.events.filter(sent).length;
    const work = team.events.filter(e => e.role && e.phase !== "prepare");
    const edits = work.filter(e => e.type === "edit").length;
    const card = el("article", "panel",
      el("div", "cardName flex", el("b", "letter " + id, id), el("h3", "", team.name)),
      photo(team, stage),
      el("div", "flex cardCaption", el("span", "", phases[stage]), el("span", "", device)),
      checkBar(team, "First build", "build", "original"),
      checkBar(team, "Retested", "change", "original"),
      checkBar(team, "Waitlist", "change", "added"),
      el("div", "counts", work.length + "/16 work turns · " + units(edits, "submission")),
      workStrip(team),
      el("div", "cardFacts", stat("Messages", notes), stat("Tokens", number(team.totals.tokens)),
         stat("Peak est.", money(team.totals.cost))),
      link("#" + id, "Explore " + id, icon("arrow"))
    );
    if (team.warnings.length) card.prepend(el("p", "warning", team.warnings.join(" ")));
    $("cards").append(card);
  }
  resources();
}
function resources() {
  const key = $("measure").value;
  const format = {cost: money, tokens: number, ms: duration, replies: number}[key];
  const max = Math.max(1, ...teams.map(([, team]) => team.totals[key] ?? 0));
  $("bars").replaceChildren();
  for (const [id, team] of teams) {
    const value = team.totals[key];
    const meter = el("progress");
    meter.max = max;
    meter.value = value ?? 0;
    meter.setAttribute("aria-label", "Department " + id + " · " + format(value));
    const sealed = team.events.find(e => e.type === "snapshot" && e.phase === "build");
    const next = team.events.find(e => e.phase === "change" && e.meter?.start);
    const gap = Date.parse(next?.meter.start) - Date.parse(sealed?.utc);
    const wait = Number.isFinite(gap) && gap >= 0 ? duration(gap) : "—";
    const rejected = team.events.filter(e => e.type === "invalid").length;
    $("bars").append(el("div", "usage",
      link("#" + id, el("b", "letter " + id, id), el("span", "", team.name)),
      value == null ? el("small", "", "Unavailable") : meter, el("b", "", format(value)),
      el("span", "", units(rejected, "invalid turn")), el("span", "", wait + " idle interval")));
  }
}

function select(i, reveal = true) {
  index = i;
  const e = eventAt();
  // Bookmark the current message without adding a history entry for each step.
  if (e) {
    try { history.replaceState(null, "", "#" + focus + "-" + (index + 1)); }
    catch { /* Local file viewers may block history updates. */ }
  }
  $("track").value = String(Math.max(0, filtered.indexOf(i)));
  $("track").disabled = filtered.length < 2;
  $("step").textContent = e ? "Event " + (i + 1) + " / " + current().events.length +
    " · " + (phases[e.phase] || "Controller") : "No results";
  $("time").textContent = e ? time(e.utc) + " UTC" : "";
  $("previous").disabled = filtered.indexOf(i) <= 0;
  $("advance").disabled = filtered.indexOf(i) >= filtered.length - 1;
  $("playback").disabled = filtered.length < 2;
  $("feed").querySelectorAll("button").forEach(b => active(b, Number(b.dataset.event) === i));
  const row = $("feed").querySelector('[aria-pressed="true"]');
  if (row && reveal) {
    const feed = $("feed");
    const offset = row.offsetTop - feed.scrollTop;
    if (offset < 0 || offset + row.offsetHeight > feed.clientHeight) {
      feed.scrollTop = row.offsetTop - 12;
    }
  }
  $("jump").value = "";
  if (inspect === "Record") details();
}
function reset() {
  for (const input of ["agent", "phase", "kind", "query"]) $(input).value = "";
}
function filter() {
  stop();
  const dept = current();
  const query = $("query").value.trim().toLowerCase();
  const phase = $("phase").value, agent = $("agent").value, kind = $("kind").value;
  filtered = [];
  $("feed").replaceChildren();
  dept.events.forEach((e, i) => {
    if ((phase && e.phase !== phase) || (agent && e.role !== agent)) return;
    if (kind === "sent" ? !sent(e) : kind === "direct" ? !e.to : kind && kind !== e.type) return;
    if (![e.text, e.reason, labels[e.type], short[e.role], short[e.to], ...Object.keys(e.files || {})]
      .join(" ").toLowerCase().includes(query)) return;
    filtered.push(i);
    const who = e.role ? short[e.role] : labels[e.type];
    const addressed = sent(e) ? " → " + (short[e.to] || "Team") : "";
    const item = button("entry " + e.type, () => {
      stop();
      inspect = "Record";
      select(i, false);
      if (matchMedia("(max-width: 780px)").matches) $("tabs").scrollIntoView({block: "start"});
    }, e.role ? avatar(e.role) : icon("seal"),
    el("span", "body",
      el("span", "line", el("b", "", who + addressed), el("small", "", time(e.utc))),
      el("span", "sub", "#" + (i+1) + " · " + (phases[e.phase] || "Controller") +
         (e.role ? " · " + labels[e.type] : "")),
      e.text ? el("span", "verbatim excerpt", e.text) : null
    ));
    item.dataset.event = i;
    $("feed").append(item);
  });
  $("track").max = String(Math.max(0, filtered.length - 1));
  $("count").textContent = filtered.length + " of " + dept.events.length;
  if (!filtered.length) $("feed").append(el("p", "empty", "No matching events. Try another filter."));
  select(filtered.includes(index) ? index : filtered[0] ?? -1);
}
function jump(i) {
  stop();
  index = i;
  inspect = "Record";
  reset();
  filter();
}
function selectTeam() {
  const team = current();
  $("notice").textContent = team.warnings.join(" ");
  $("jump").replaceChildren(new Option("Jump to…", ""));
  const seen = new Set();
  team.events.forEach((e, i) => {
    let label = "";
    if (e.type === "snapshot") label = "Saved · " + phases[e.phase];
    else if (e.phase && !seen.has(e.phase)) label = phases[e.phase] + " begins";
    else if (e.type === "edit" && !seen.has("edit")) label = "First submission";
    if (label) $("jump").add(new Option(label, i));
    seen.add(e.phase);
    seen.add(e.type);
  });
  if (team.events.length) $("jump").add(new Option("Last event", team.events.length - 1));
  $("jump").disabled = !team.events.length;
  jump(index);
}
function stop() {
  clearInterval(timer);
  timer = null;
  $("playback").replaceChildren(icon("play"));
  $("playback").setAttribute("aria-label", "Play replay");
}
function play() {
  if (timer) return stop();
  if (inspect !== "Record") { inspect = "Record"; details(); }
  if ($("advance").disabled) select(filtered[0]);
  $("playback").replaceChildren(icon("pause"));
  $("playback").setAttribute("aria-label", "Pause replay");
  timer = setInterval(() => {
    select(filtered[filtered.indexOf(index) + 1]);
    if ($("advance").disabled) stop();
  }, 2000 / Number($("speed").value));
}
function files(e) {
  const box = el("div", "files");
  for (const [name, source] of Object.entries(e.files || {})) {
    const diff = e.changes?.[name];
    const view = fold(name + " · " + (diff == null ? "Saved source" : diff ? "Changed" : "Unchanged"));
    if (diff) {
      const code = el("pre", "diff");
      for (const line of diff.split("\n")) {
        const mark = line[0] === "+" ? "add" : line[0] === "-" ? "remove" : "";
        code.append(el("span", mark, line + "\n"));
      }
      view.append(code);
      view.open = true;
    }
    const raw = el("pre", "", source || "(empty file)");
    view.append(diff == null ? raw : fold("Full submitted source", raw));
    box.append(view);
  }
  return box;
}
function record() {
  const e = eventAt();
  if (!e) return el("p", "empty", "Select a recorded event to inspect its evidence.");
  const info = el("div", "record",
    el("div", "eyebrow", (phases[e.phase] || "Controller") + (e.round ? " · Round " + e.round : "") + " · " + labels[e.type]),
    el("h2", "flex", e.role ? avatar(e.role) : icon("seal"), e.role ? run.roles[e.role].name : labels[e.type]),
    el("small", "", e.utc, sent(e) ? " · To " + (short[e.to] || "team") : ""));
  if (sent(e)) info.append(el("p", "verbatim quote", e.text));
  if (e.meter && e.meter.replies) {
    info.append(el("div", "eventStats", stat("Tokens", number(e.meter.tokens)), stat("Latency", duration(e.meter.ms)),
                   stat("Peak est.", money(e.meter.cost))));
  }
  if (e.type === "snapshot") info.append(el("p", "mono", "Commit · " + e.commit),
    button("cta", () => { stop(); inspect = "Websites"; details(); }, "Compare captures", icon("arrow")));
  if (e.type === "note" && e.phase !== "prepare") info.append(el("p", "", "No file submitted on this turn."));
  if (e.type === "invalid" || e.type === "failure") {
    info.append(el("p", "warning", e.reason + " · No message or edit applied."));
    if (e.rejected != null) info.append(fold("Rejected source · never applied", el("pre", "", e.rejected)));
  }
  if (e.type === "pass") info.append(el("p", "", "Private pass. Nothing was added to the conversation."));
  if (e.role && e.phase === "change") info.append(fold("Assigned change card", el("p", "verbatim", run.changes[e.role])));
  if (e.files) info.append(files(e));
  if (e.to) {
    const later = current().events.findIndex((other, i) => i > index && sent(other) && other.role === e.to);
    info.append(later < 0 ? el("p", "", "No later public message from this recipient.") :
      button("cta", () => jump(later), "Next message by " + short[e.to] + " · #" + (later + 1), icon("arrow")));
  }
  return info;
}
function captures() {
  const section = el("div", "");
  const selector = el("div", "switch");
  selector.id = "device";
  section.append(el("div", "flex", el("h2", "", "Saved stages"), selector));
  const pair = el("div", "pair");
  for (const phase of ["build", "change"]) {
    const team = current();
    const snap = team.events.findIndex(e => e.type === "snapshot" && e.phase === phase);
    pair.append(el("div", "", el("h3", "", phases[phase]), photo(team, phase),
      snap < 0 ? el("p", "", "No saved snapshot") :
      button("cta", () => jump(snap), "Source · #" + (snap + 1), icon("arrow"))));
  }
  section.append(pair, el("p", "", "Captured in the independent evaluator. Enlarge an image to inspect the actual rendered page."));
  return section;
}
function checks() {
  const section = el("div", "");
  for (const phase of ["build", "change"]) {
    const result = current().reviews[phase];
    section.append(el("h2", "", phases[phase]));
    if (result.interrupted) section.append(el("p", "warning", "Evaluation interrupted. Partial checks excluded from totals."));
    if (!result.checks.length) section.append(el("p", "", "No measured checks."));
    for (const {group, name, passed, cause} of result.checks) {
      const state = passed === null ? "Unknown" : passed ? "Pass" : "Fail";
      section.append(el("div", "outcome", el("span", state, state), el("div", "", el("b", "", name),
        el("small", "", " · " + group), cause ? el("p", "", cause) : null)));
    }
    if (result.extraInterrupted) section.append(el("p", "warning", "Additional evaluation interrupted."));
    if (Object.keys(result.extra).length) section.append(exploratory(result.extra));
  }
  return section;
}
function exploratory(extra) {
  const rows = fold("Exploratory observations · excluded from scores");
  const titles = {desktop: "Desktop", mobile: "Mobile", keyboard: "Keyboard booking",
                  blankFeedback: "Blank name · seat remains free", cancelPromoted: "Cancel promoted guest",
                  rebook: "Rebook after draining queue", upgrade: "Booking survives update"};
  for (const [key, x] of Object.entries(extra)) {
    const status = x.outage ? "Unavailable" : x.blocked ? "Blocked" :
                   x.passed == null ? "Observed" : x.passed ? "Pass" : "Fail";
    let summary = x.blocked || x.cause;
    if (x.width) summary = [x.width + " × " + x.height, x.overflowPx + " px overflow",
      x.bodyTextLength + " visible characters",
      x.labelMarkup == null ? "Name field missing" : x.labelMarkup ? "Label detected" : "No label detected"].join(" · ");
    if (x.fieldInvalid != null) summary = [x.buttonDisabled ? "Button disabled" : "Button enabled",
      x.visibleTextChanged ? "Text changed" : "Text unchanged", x.fieldInvalid ? "Invalid state" : "No invalid state"].join(" · ");
    rows.append(el("div", "outcome", el("span", status, status),
      el("div", "", el("b", "", titles[key]), summary ? el("p", "", summary) : null)));
  }
  return rows;
}
function profiles(team) {
  const row = el("div", "profiles");
  for (const [id, role] of Object.entries(run.roles)) {
    const box = el("div", "", el("h3", "flex", avatar(id), role.name),
      el("span", "mono", role.file), el("p", "", role.job));
    if (team) {
      const notes = team.events.filter(e => e.role === id && sent(e));
      box.append(button("cta", () => {
        reset(); $("agent").value = id; inspect = "Record"; filter();
      }, units(notes.length, "message") + " · " + units(notes.filter(e => e.type === "edit").length, "submission"), icon("arrow")));
    }
    row.append(box);
  }
  return row;
}
function details() {
  const tabs = {Record: record, Websites: captures, Tests: checks, Agents: () => profiles(current())};
  if (!$("tabs").childElementCount) {
    for (const name of Object.keys(tabs)) {
      $("tabs").append(button("", () => { stop(); inspect = name; details(); }, name));
    }
  }
  for (const tab of $("tabs").children) active(tab, tab.textContent === inspect);
  $("detail").replaceChildren(tabs[inspect]());
  $("detail").scrollTop = 0;
  if (inspect === "Websites") viewport("device", details);
}
function route() {
  stop();
  const [key, n] = location.hash.slice(1).split("-");
  focus = Object.hasOwn(run.teams, key) ? key : null;
  $("overview").hidden = !!focus;
  $("workspace").hidden = !focus;
  for (const a of $("teams").children) {
    a.setAttribute("aria-current", a.hash === "#" + (focus || "compare") ? "page" : "false");
  }
  if (focus) {
    index = Number.isInteger(+n) && current().events[n - 1] ? n - 1 : 0;
    selectTeam();
  } else comparison();
  window.scrollTo(0, 0);
}

$("playback").onclick = play;
$("previous").onclick = () => { stop(); select(filtered[filtered.indexOf(index)-1]); };
$("advance").onclick = () => { stop(); select(filtered[filtered.indexOf(index)+1]); };
$("track").oninput = () => { stop(); select(filtered[Number($("track").value)]); };
$("speed").onchange = () => { if (timer) { stop(); play(); } };
$("jump").onchange = () => { if ($("jump").value) jump(Number($("jump").value)); };
$("measure").onchange = resources;
$("reset").onclick = () => { reset(); filter(); };
for (const id of ["query", "kind", "agent", "phase"]) $(id).oninput = filter;
window.addEventListener("hashchange", route);
document.addEventListener("visibilitychange", () => { if (document.hidden) stop(); });
topBar();
route();
