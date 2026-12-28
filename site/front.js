(() => {
const $ = i => document.getElementById(i), D = JSON.parse($("data").textContent);
document.documentElement.classList.add("js");
let round = 0;

function deal(focus) {
  const pair = D.pairs[round], long = pair[0].min > pair[1].min ? pair[0] : pair[1];
  $("told").textContent = ""; $("next").hidden = true;
  $("pair").replaceChildren(...pair.map(k => {
    const b = document.createElement("button"), top = document.createElement("span"), who = document.createElement("b"), time = document.createElement("em"), bar = document.createElement("i");
    b.type = "button"; who.textContent = k.who; time.textContent = `${k.min} minutes`; bar.style.width = `${k.width}%`;
    top.append(who, " ", time); b.append(top, bar);
    b.onclick = () => {
      if (b.getAttribute("aria-disabled")) return;
      [...$("pair").children].forEach((o, i) => {
        o.setAttribute("aria-disabled", "true");
        const t = o.querySelector("em"); t.textContent = pair[i].fell ? "Fell" : "Stood"; t.className = pair[i].fell ? "fell" : "";
      });
      b.classList.add("pick");
      $("told").textContent = `${k.fell ? "Right." : "No."} ${long.fell ? "The longer one fell." : `This time the shorter one fell. That happens about ${D.miss}.`}`;
      $("next").textContent = round + 1 < D.pairs.length ? "Next two" : "Start again"; $("next").hidden = false;
    };
    return b;
  }));
  if (focus) $("pair").firstChild.focus({ preventScroll: true });
}
$("next").onclick = () => { round = (round + 1) % D.pairs.length; deal(true); };
deal(false);

// The one motion on the page: the two bars in the story grow once, the first time they are seen.
const bars = $("bars");
if ("IntersectionObserver" in window && !matchMedia("(prefers-reduced-motion: reduce)").matches && bars.getBoundingClientRect().top > innerHeight) {
  bars.classList.add("wait-in");
  new IntersectionObserver((e, o) => { if (e[0].isIntersecting) { o.disconnect(); bars.classList.add("go"); bars.classList.remove("wait-in"); } }, { threshold: .35 }).observe(bars);
}
})();
