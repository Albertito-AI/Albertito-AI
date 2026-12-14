"use strict";
const byId = id => document.getElementById(id);
const duration = 900000;
let remaining = duration, end = null, extra = false;
function render() {
  if (end !== null) remaining = Math.max(0, end - Date.now());
  if (!remaining) end = null;
  const seconds = Math.ceil(remaining / 1000);
  byId("clock").textContent = [Math.floor(seconds / 60), seconds % 60].map(n => String(n).padStart(2, "0")).join(":");
  const label = !seconds ? "Time. Check your proofs." : extra ? "Proof tiebreak" :
    seconds > 480 ? "Round 1 · Rank Rescue" : seconds > 60 ? "Swap roles · The Nine Badges" : "Exchange answers";
  const status = (end === null && seconds ? (remaining === duration ? "Ready · " : "Paused · ") : "") + label;
  if (byId("stage").textContent !== status) byId("stage").textContent = status;
  const toggle = byId("start");
  toggle.disabled = !seconds;
  const caption = end !== null ? "Pause" : remaining === duration ? "Start" : "Resume";
  if (toggle.textContent !== caption) toggle.textContent = caption;
}
byId("start").onclick = () => {
  if (end === null) end = Date.now() + remaining;
  else { render(); end = null; }
  render();
};
byId("reset").onclick = () => { end = null; remaining = duration; extra = false; render(); };
byId("extra").onclick = () => {
  extra = true; end = Date.now() + 180000; render();
  byId("clock").scrollIntoView({block:"center"});
};
const boxes = Array.from(document.querySelectorAll('input[type="checkbox"]'));
function score() {
  byId("points").textContent = boxes.filter(b => b.checked).length + " / 4";
}
for (const box of boxes) box.onchange = () => {
  if (box === byId("five") && box.checked) byId("six").checked = true;
  if (box === byId("six") && !box.checked) byId("five").checked = false;
  score();
};
byId("clear").onclick = () => { for (const b of boxes) b.checked = false; score(); };
byId("share").onclick = async () => {
  const input = byId("invite");
  input.value = "Two players. Two puzzles. Fifteen minutes. Can your pair score four points in Albert Tan Sin Hon’s Tan Rank Lab relay? Play the same boards and compare proofs. https://albertito-ai.github.io/Albertito-AI/math-arcade/club-relay/\nLab https://alberttansinhon.com/tan-rank-lab/\nManual https://alberttansinhon.com/tan-rank-lab/manual/";
  try {
    await navigator.clipboard.writeText(input.value);
    byId("copied").textContent = "Invitation copied.";
    input.hidden = true;
  } catch {
    input.hidden = false; input.focus(); input.select();
    byId("copied").textContent = "Copy the selected invitation.";
  }
};
render(); score(); setInterval(render, 250);
