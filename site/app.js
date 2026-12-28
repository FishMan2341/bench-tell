(() => {
const $ = i => document.getElementById(i), CASES = JSON.parse($("data").textContent), still = matchMedia("(prefers-reduced-motion: reduce)");
const LINES = 45, FAST = 90, LIMIT = 15 * 60;
document.documentElement.classList.add("js");
const mmss = s => { s = Math.max(0, Math.round(s)); return `${s / 60 | 0}:${String(s % 60).padStart(2, "0")}`; };
const audio = new Audio(); audio.preload = "none";
const its = n => n + (n.endsWith("s") ? "'" : "'s");
let c, at = 0, raf = 0, mode = "", guesses = {};

for (let n = 1; n <= LINES; n += n === 1 ? 4 : 5) { const s = document.createElement("span"); s.textContent = n; s.style.top = `${100 * (n - 1) / LINES}%`; $("nums").append(s); }
CASES.forEach((k, i) => {
  const d = { 1: "", 2: "", 3: "" }; let t = 0;
  for (const [role, n] of k.runs) {
    const end = t + n * k.step;
    while (role && t < end - 1e-6) { const r = Math.floor(t / 60 + 1e-9), stop = Math.min(end, (r + 1) * 60), w = (stop - t).toFixed(2); d[role] += `M${(t - r * 60).toFixed(2)} ${r}h${w}v.66h-${w}z`; t = stop; }
    t = end;
  }
  k.d = d; k.dur = t; k.turn = k.change * k.step; k.back = k.rebuttal ? k.rebuttal * k.step : t;
  const b = document.createElement("button"); b.type = "button"; b.textContent = k.button; b.onclick = () => { pick(i); if (!still.matches) run(0, k.dur, k.dur / 2.2); }; $("cases").append(b);
});

function pick(i) {
  halt(); audio.pause(); audio.removeAttribute("src"); c = CASES[i]; c.i = i;
  [...$("cases").children].forEach((b, j) => b.setAttribute("aria-pressed", j === i));
  document.querySelector(".fj").setAttribute("d", c.d[1]); document.querySelector(".fa").setAttribute("d", c.d[2]); document.querySelector(".fe").setAttribute("d", c.d[3]);
  $("svg").setAttribute("aria-label", `${c.appellant} against ${c.appellee}, argued ${c.argued_text}. ${its(c.appellant)} lawyer opens for ${mmss(c.turn)}, ${its(c.appellee)} lawyer is up for ${mmss(c.back - c.turn)}, and the rebuttal takes ${mmss(c.dur - c.back)}. One line per minute.`);
  $("from").textContent = c.from; $("mp3").href = c.audio; $("pos").max = Math.round(c.dur);
  $("turns").replaceChildren(...[[0, c.turn, c.appellant, "appellant"], [c.turn, c.back, c.appellee, "appellee"], [c.back, c.dur, c.appellant, "rebuttal"]].filter(x => x[1] > x[0]).map(([a, b, who, what]) => {
    const e = document.createElement("div"), n = document.createElement("b"), s = document.createElement("span");
    n.textContent = who; s.textContent = what === "rebuttal" ? "rebuttal" : `${what}, ${mmss(b - a)}`; e.dataset.a = a; e.append(n, s);
    e.style.top = `${100 * a / 60 / LINES + .3}%`; e.style.height = `${100 * (b - a) / 60 / LINES - .6}%`; return e;
  }));
  const lim = (c.turn + LIMIT) / 60; $("limit").hidden = c.back - c.turn <= LIMIT + 30; $("limit").style.top = `${100 * lim / LINES}%`;
  $("limit").innerHTML = "<span>15 minutes, the usual limit</span>";
  ask(); seek(c.dur);
}

function seek(t) {
  at = Math.min(c.dur, Math.max(0, t));
  const r = Math.floor(at / 60), x = at - r * 60;
  $("cutp").setAttribute("d", at >= c.dur ? `M0 0H60V${LINES}H0z` : `M0 0H60V${r}H${x.toFixed(2)}V${r + 1}H0z`);
  $("pos").value = at; $("pos").setAttribute("aria-valuetext", `${mmss(at)} of ${mmss(c.dur)}`); $("time").textContent = `${mmss(at)} / ${mmss(c.dur)}`;
  for (const e of $("turns").children) e.style.visibility = +e.dataset.a <= at ? "" : "hidden";
  $("limit").style.visibility = at >= c.turn + LIMIT ? "" : "hidden";
  const left = LIMIT - (Math.min(at, c.back) - c.turn), d = $("digits"), before = at < c.turn;
  d.textContent = before ? "15:00" : left >= 0 ? mmss(left) : "+" + mmss(-left);
  d.className = "digits" + (before ? " off" : left < 0 ? " over" : left < 120 ? " low" : "");
  $("clockp").textContent = before ? `The usual limit. ${its(c.appellee)} clock has not started.` : left >= 0 ? `left of ${its(c.appellee)} usual 15 minutes` : `past ${its(c.appellee)} usual 15 minutes`;
}

function halt() { cancelAnimationFrame(raf); raf = 0; if (mode === "hear") audio.pause(); mode = ""; $("playb").textContent = "Play it fast"; $("hear").textContent = "Hear it"; }
function run(from, to, speed) {
  halt(); mode = "fast"; $("playb").textContent = "Pause"; let last = 0; seek(from);
  const step = now => { if (last) seek(at + Math.min(100, now - last) / 1000 * speed); last = now; if (at >= to) halt(); else raf = requestAnimationFrame(step); };
  raf = requestAnimationFrame(step);
}
$("playb").onclick = () => mode === "fast" ? halt() : run(at >= c.dur ? 0 : at, c.dur, FAST);
$("pos").oninput = e => { const v = +e.target.value, t = v > c.dur - 10 ? c.dur : v; if (mode === "fast") halt(); seek(t); if (mode === "hear") audio.currentTime = t; };

$("hear").onclick = () => {
  if (mode === "hear") return halt();
  halt(); mode = "hear"; $("hear").textContent = "Pause";
  if (at >= c.dur - 1) seek(0);
  const from = at; if (!audio.src) audio.src = c.audio;
  if (audio.readyState) audio.currentTime = from; else audio.addEventListener("loadedmetadata", () => { audio.currentTime = from; }, { once: true });
  audio.play().catch(() => { if (mode === "hear") { halt(); $("sound").firstChild.textContent = "The recording did not load here. Open the "; } });
};
audio.ontimeupdate = () => { if (mode === "hear" && !audio.seeking) seek(audio.currentTime); };
audio.onended = halt;

const turn = p => `rotate(${180 * p - 90}deg)`;
function ask() { $("needle").style.transform = turn(BASE); $("dialp").textContent = "Chance the appellant wins something"; $("told").hidden = true; $("ask").hidden = false; if (guesses[c.appeal] != null) tell(false); }
function tell(focus) {
  halt(); if (audio.src) audio.pause(); seek(c.dur);
  const g = guesses[c.appeal], ok = g === c.won, close = (c.p > .5) === !!c.won, box = $("told"), add = (tag, text, cls) => { const e = document.createElement(tag); e.textContent = text; if (cls) e.className = cls; return e; };
  $("needle").style.transform = turn(c.p); $("dialp").textContent = `${Math.round(100 * c.p)}% chance, the model said after the whole argument`;
  const up = c.checked_minutes ? `about ${c.checked_minutes} minutes` : `${mmss(c.back - c.turn)} by the software's count`;
  const go = add("div", "", "go"), next = add("button", "Next argument", "main"), link = add("a", "Read the ruling (PDF)");
  next.type = "button"; next.onclick = () => { const i = (c.i + 1) % CASES.length; pick(i); if (!still.matches) run(0, c.dur, c.dur / 2.2); $("cases").children[i].focus({ preventScroll: true }); if (innerWidth < 961) $("cases").scrollIntoView({ block: "start" }); };
  link.href = c.ruling; go.append(next, link);
  box.replaceChildren(add("p", c.won ? `${c.says}. ${c.appellant} won something.` : `${c.says}. The ruling stood.`, "court"),
    add("p", `${ok ? "You called it." : "You missed it."} ${close ? "So did the model" : "The model leaned the wrong way"}${close ? (ok ? "" : ", but the other way round") : ""}.`),
    add("p", `${its(c.appellee)} lawyer was up for ${up}. The court ruled ${c.ruled_after_days} days later.`, "small"), go);
  box.children[1].textContent = `${ok ? "You called it" : "You missed it"}${ok === close ? ", and so did the model" : close ? ". The model called it" : ". The model missed it"}. ${c.p > .5 ? "It leaned toward the appellant" : "It expected the ruling to stand"} at ${Math.round(100 * c.p)}%.`;
  $("ask").hidden = true; box.hidden = false; if (focus) box.focus({ preventScroll: true });
}
document.querySelectorAll("[data-g]").forEach(b => b.onclick = () => { guesses[c.appeal] = +b.dataset.g; tell(true); });

pick(0);
if (!still.matches) run(0, c.dur, c.dur / 2.6);

const fc = $("fc"), body = fc.tBodies[0], more = $("more");
more.hidden = false; more.onclick = () => { fc.classList.add("all"); more.hidden = true; body.rows[12].querySelector("a").focus({ preventScroll: true }); };
document.querySelectorAll("[data-s]").forEach(b => b.onclick = () => {
  const k = b.dataset.s; document.querySelectorAll("[data-s]").forEach(o => o.setAttribute("aria-pressed", o === b));
  [...body.rows].sort((x, y) => k === "p" ? y.dataset.p - x.dataset.p : x.dataset[k].localeCompare(y.dataset[k])).forEach((r, i) => { r.classList.toggle("more", i >= 12); body.append(r); });
});
})();
