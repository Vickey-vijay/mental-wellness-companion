"""The animated breathing circle, written as a Streamlit v2 component (HTML, CSS and JavaScript).

It runs entirely in the browser, so a Streamlit rerun cannot make it stutter.
For people who prefer less motion it shows only the words and a countdown.
"""
from __future__ import annotations

import streamlit as st

_HTML = """
<div class="bx">
  <div class="stage"><div class="circle"></div><div class="num"></div></div>
  <div class="label" aria-live="polite">Press Start when you are ready</div>
  <div class="left"></div>
  <div class="row">
    <button type="button" class="start">Start</button>
    <button type="button" class="stop" hidden>Stop</button>
  </div>
</div>
"""

_CSS = """
.bx { display:flex; flex-direction:column; align-items:center; gap:14px; padding:12px 0 4px;
      font-family: var(--st-font, sans-serif); color: var(--st-text-color, #1f2d33); }
.stage { position:relative; width:260px; height:260px; display:flex; align-items:center; justify-content:center; }
.circle { position:absolute; inset:0; border-radius:50%; background: var(--st-primary-color, #2f6f6b);
          opacity:0.22; transform:scale(0.55); }
.num { position:relative; font-size:2.6rem; font-family: Georgia, serif; }
.label { font-size:1.35rem; font-family: Georgia, serif; min-height:2rem; text-align:center; }
.left { font-size:0.95rem; opacity:0.7; min-height:1.2rem; }
.row { display:flex; gap:10px; }
button { font: inherit; padding:8px 22px; border-radius:2px; cursor:pointer;
         border:1px solid var(--st-primary-color, #2f6f6b); background: transparent; color: var(--st-primary-color, #2f6f6b); }
button.start { background: var(--st-primary-color, #2f6f6b); color:#fff; }
button:focus-visible { outline:2px solid var(--st-text-color, #1f2d33); outline-offset:2px; }
"""

_JS = """
const RUNS = new WeakMap();

function fmt(sec) {
  const s = Math.max(0, Math.ceil(sec));
  return String(Math.floor(s / 60)).padStart(2, "0") + ":" + String(s % 60).padStart(2, "0");
}

export default function (component) {
  const { data, parentElement, setTriggerValue } = component;
  const root = parentElement.querySelector(".bx");
  if (!root) return;
  const sig = JSON.stringify([data.key, data.total_seconds, data.run_id]);

  const previous = RUNS.get(parentElement);
  if (previous && previous.sig === sig) {          // same run, just a rerun of the page
    previous.trigger = setTriggerValue;
    return previous.cleanup;
  }
  if (previous) previous.cleanup();

  const circle = root.querySelector(".circle");
  const label = root.querySelector(".label");
  const num = root.querySelector(".num");
  const left = root.querySelector(".left");
  const startBtn = root.querySelector(".start");
  const stopBtn = root.querySelector(".stop");
  const reduced = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  if (reduced) circle.style.display = "none";

  const run = { sig, trigger: setTriggerValue, timer: null, startedAt: 0, phaseIndex: -1 };
  const cycle = data.phases.reduce((a, p) => a + p.seconds, 0);

  function stopTimer() { if (run.timer) { clearInterval(run.timer); run.timer = null; } }

  function tick() {
    const elapsed = (performance.now() - run.startedAt) / 1000;
    if (elapsed >= data.total_seconds) {
      stopTimer();
      label.textContent = "Well done. You can go back to the chat now.";
      num.textContent = "";
      left.textContent = "";
      stopBtn.hidden = true;
      circle.style.transition = reduced ? "none" : "transform 1.5s ease";
      circle.style.transform = "scale(" + data.min_scale + ")";
      run.trigger("finished", true);
      return;
    }
    let t = elapsed % cycle, idx = 0;
    for (; idx < data.phases.length; idx++) {
      if (t < data.phases[idx].seconds) break;
      t -= data.phases[idx].seconds;
    }
    const phase = data.phases[Math.min(idx, data.phases.length - 1)];
    if (idx !== run.phaseIndex) {
      run.phaseIndex = idx;
      label.textContent = phase.label;
      if (!reduced) {
        circle.style.transition = "transform " + phase.seconds + "s linear";
        circle.style.transform = "scale(" + phase.to_scale + ")";
      }
    }
    num.textContent = String(Math.ceil(phase.seconds - t));
    left.textContent = fmt(data.total_seconds - elapsed) + " left";
  }

  startBtn.onclick = () => {
    startBtn.hidden = true;
    stopBtn.hidden = false;
    run.startedAt = performance.now();
    run.phaseIndex = -1;
    tick();
    run.timer = setInterval(tick, 200);
  };
  stopBtn.onclick = () => {
    stopTimer();
    run.trigger("stopped", true);
  };

  run.cleanup = () => { stopTimer(); RUNS.delete(parentElement); };
  RUNS.set(parentElement, run);
  return run.cleanup;
}
"""

def breathing_circle(data: dict, run_id: int, key: str):
    """Show the breathing circle. The result has .finished and .stopped (True once, when they happen)."""
    component = st.components.v2.component("breathing_circle", html=_HTML, css=_CSS, js=_JS)
    return component(
        data={**data, "run_id": run_id},
        key=key,
        on_finished_change=lambda: None,
        on_stopped_change=lambda: None,
    )
