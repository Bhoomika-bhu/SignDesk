"use strict";
const $ = id => document.getElementById(id);
const video = $("video"), canvas = $("overlay"), ctx = canvas.getContext("2d");
const REPLIES = {
  hotel: ["Welcome! How can I help you?", "May I see your ID, please?", "Your room is ready.", "Please wait a moment.", "The restroom is down the hall."],
  hospital: ["How can I help you?", "Where does it hurt?", "Please take a seat. The doctor will see you soon.", "May I see your ID, please?", "Do you need a wheelchair?"],
  bank: ["How can I help you today?", "Please take a token and wait.", "May I see your ID, please?", "Please go to counter 2.", "Please sign this form."],
};
const state = { mode: "words", items: [], spelling: "", running: false };

async function api(path, body) {
  const r = await fetch(path, body ? { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) } : undefined);
  if (!r.ok) throw new Error((await r.json().catch(() => ({}))).error || r.statusText);
  return r.json();
}
function show(text, confidence, hint) {
  $("current").textContent = text || "–";
  $("meter").style.width = Math.round((confidence || 0) * 100) + "%";
  if (hint !== undefined) $("hint").textContent = hint;
}

/* ---------- sentence ---------- */
let sentenceRequest = 0;
async function render() {
  const box = $("tokens");
  box.replaceChildren(...state.items.map(i => Object.assign(document.createElement("span"), { textContent: i.text })));
  if (state.spelling) box.append(Object.assign(document.createElement("span"), { textContent: state.spelling, className: "typing" }));
  const items = state.items.concat(state.spelling ? [{ kind: "spelled", text: state.spelling }] : []);
  const mine = ++sentenceRequest;
  const text = items.length ? (await api("/api/sentence", { items })).sentence : "";
  if (mine === sentenceRequest) { $("sentence").textContent = text || "Your sentence appears here."; $("sentence").dataset.text = text; }
  return text;
}
function finishWord() {
  if (!state.spelling) return;
  state.items.push({ kind: "spelled", text: state.spelling });
  state.spelling = "";
  render();
}
function addSign(word) { finishWord(); state.items.push({ kind: "sign", text: word }); $("suggest").replaceChildren(); render(); }
function addLetter(letter) { state.spelling += letter; render(); }
function remove() { if (state.spelling) state.spelling = state.spelling.slice(0, -1); else state.items.pop(); render(); }
function clearAll() { state.items = []; state.spelling = ""; $("suggest").replaceChildren(); render(); }
function speak(text) { if (text && window.speechSynthesis) { speechSynthesis.cancel(); speechSynthesis.speak(new SpeechSynthesisUtterance(text)); } }

/* ---------- desk side ---------- */
function log(who, text) {
  const li = document.createElement("li");
  li.className = who;
  li.append(Object.assign(document.createElement("b"), { textContent: (who === "staff" ? "Staff" : "Visitor") + " · " + new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }) }), text);
  $("log").append(li);
  $("log").scrollTop = $("log").scrollHeight;
}
function reply(text) { if (!text.trim()) return; $("replyText").textContent = text; $("reply").hidden = false; log("staff", text); }
function quickReplies() {
  $("quick").replaceChildren(...REPLIES[$("venue").value].map(t => Object.assign(document.createElement("button"), { textContent: t, type: "button", onclick: () => reply(t) })));
}
async function send() {
  finishWord();
  const text = await render();
  if (!text) return;
  log("visitor", text);
  if ($("aloud").checked) speak(text);
  clearAll();
}

/* ---------- word signs ---------- */
const clip = { frames: [], before: [], active: false, seen: 0, lastHand: 0, holding: false, started: 0, busy: false };
const round = list => list ? list.map(p => [+p.x.toFixed(4), +p.y.toFixed(4), +p.z.toFixed(4)]) : null;
const visibleHand = h => h && h[0].y < 0.98;

function resetClip() { Object.assign(clip, { frames: [], before: [], active: false, seen: 0 }); $("status").classList.remove("rec"); }
function wordFrame(res) {
  if (clip.busy) return;
  const now = performance.now();
  const hasHand = visibleHand(res.leftHandLandmarks) || visibleHand(res.rightHandLandmarks);
  const frame = { face: round(res.faceLandmarks && res.faceLandmarks.slice(0, 468)), pose: round(res.poseLandmarks),
    left: round(res.leftHandLandmarks), right: round(res.rightHandLandmarks) };
  if (hasHand) clip.lastHand = now;
  if (!clip.active) {
    clip.before = clip.before.concat([frame]).slice(-6);
    clip.seen = hasHand ? clip.seen + 1 : 0;
    if (clip.seen >= 3 || clip.holding) {
      Object.assign(clip, { active: true, frames: clip.before.slice(), started: now, lastHand: now });
      $("status").textContent = "Recording sign";
      $("status").classList.add("rec");
    } else $("status").textContent = "Ready";
    return;
  }
  clip.frames.push(frame);
  const ended = !clip.holding && now - clip.lastHand > 600;
  if (ended || clip.frames.length >= 240 || now - clip.started > 9000) finishClip();
}
async function finishClip() {
  const frames = clip.frames;
  while (frames.length && !frames[frames.length - 1].left && !frames[frames.length - 1].right) frames.pop();
  resetClip();
  clip.holding = false;
  $("hold").classList.remove("on");
  if (frames.length < 6) return;
  clip.busy = true;
  $("status").textContent = "Reading sign";
  try {
    const out = await api("/api/word", { frames, width: video.videoWidth || 4, height: video.videoHeight || 3 });
    show(out.word || "Not sure", out.confidence, !out.word ? out.reason : out.method === "rule" ? "Added by movement rule (experimental). Wrong? Press Delete." : `Added, ${Math.round(out.confidence * 100)}% confidence. Wrong? Press Delete.`);
    if (out.word) addSign(out.word);
    $("suggest").replaceChildren(...out.alternatives.filter(a => a.word !== out.word && a.confidence > 0.02).map(a =>
      Object.assign(document.createElement("button"), { textContent: a.word, onclick: () => { if (out.word) state.items.pop(); addSign(a.word); } })));
  } catch (e) { show("Error", 0, e.message); }
  clip.busy = false;
}

/* ---------- letters ---------- */
const spell = {};
function resetSpell() { Object.assign(spell, { candidate: "", since: 0, armed: true, anchor: null, lastSeen: 0, path: [], shape: null, moving: false, still: 0, prev: null, busy: false, last: null }); }
resetSpell();
const dist = (a, b) => Math.hypot(a[0] - b[0], a[1] - b[1]);

async function endMotion() {
  const { path, shape, palm } = spell;
  spell.path = []; spell.moving = false; spell.candidate = "";
  const { result } = await api("/api/motion", { shape, path, palm });
  if (!result) return;
  // The starting pose may already have been typed as a still letter: replace it.
  const l = spell.last;
  if (l && performance.now() - l.at < 2500 && state.spelling.endsWith(l.letter) && (shape === "J" ? "I" : "DXGL").includes(l.letter))
    state.spelling = state.spelling.slice(0, -1);
  addLetter(result.letter);
  spell.armed = false; spell.anchor = null; spell.last = null;
  show(result.letter, result.confidence, "Moving letter recognised (experimental).");
}
async function spellFrame(res) {
  const now = performance.now();
  const hand = res.multiHandLandmarks && res.multiHandLandmarks[0];
  if (!hand) {
    $("status").textContent = "Show your hand";
    if (spell.moving && !spell.busy) { spell.busy = true; await endMotion().catch(() => {}); spell.busy = false; }
    if (spell.lastSeen && now - spell.lastSeen > 1200) { finishWord(); resetSpell(); show("", 0, "Word finished."); }
    spell.armed = true; spell.candidate = ""; spell.prev = null; spell.path = []; spell.moving = false;
    return;
  }
  $("status").textContent = "Reading letters";
  spell.lastSeen = now;
  if (spell.busy) return;
  spell.busy = true;
  try {
    const W = video.videoWidth, H = video.videoHeight;
    const points = hand.map(p => [p.x, p.y]);
    const out = await api("/api/letter", { hand: points, left: $("hand").value === "left", width: W, height: H });
    const at = i => [hand[i].x * W / H, hand[i].y];
    const palm = dist(at(0), at(9));
    const centre = at(0);
    // movement of the fingertip that would draw J or Z, in palm lengths per second
    const shape = spell.moving ? spell.shape : out.shape;
    if (shape) {
      const tip = at(shape === "J" ? 20 : 8);
      const speed = spell.prev && spell.prev.shape === shape ? dist(tip, spell.prev.tip) / palm / ((now - spell.prev.t) / 1000) : 0;
      spell.prev = { tip, t: now, shape };
      if (!spell.moving && speed > 1.4) { spell.moving = true; spell.shape = shape; spell.palm = palm; spell.still = 0; }
      if (spell.moving) {
        spell.path.push(tip);
        spell.still = speed < 0.7 ? spell.still || now : 0;
        show("…", 0, `Tracking a ${shape} movement. Stop when the letter is drawn.`);
        if ((spell.still && now - spell.still > 450) || spell.path.length > 90) await endMotion();
        return;
      }
      spell.path = [tip];
    } else spell.prev = null;
    if (!spell.armed && spell.anchor && dist(centre, spell.anchor) > 0.7 * palm) { spell.armed = true; spell.candidate = ""; }
    if (out.confidence < 0.6) { spell.candidate = ""; show("?", out.confidence, "Hold the letter clearly."); return; }
    if (out.letter !== spell.candidate) {
      if (spell.candidate) spell.armed = true;
      spell.candidate = out.letter; spell.since = now;
    }
    const held = now - spell.since;
    show(out.letter, out.confidence, spell.armed ? `Hold still… ${Math.round(out.confidence * 100)}%` : "Added. Change letter to continue.");
    if (spell.armed && held > 900) {
      addLetter(out.letter);
      spell.armed = false; spell.anchor = centre; spell.last = { letter: out.letter, at: now };
    }
  } catch (e) { show("Error", 0, e.message); }
  finally { spell.busy = false; }
}

/* ---------- camera and tracking ---------- */
// Word signs need face, body and both hands (Holistic). Letters use the dedicated, more precise hand tracker (Hands).
const trackers = {};
function drawFrame(handsFound, pose) {
  canvas.width = video.videoWidth; canvas.height = video.videoHeight;
  ctx.clearRect(0, 0, canvas.width, canvas.height);
  for (const hand of handsFound) {
    if (!hand) continue;
    drawConnectors(ctx, hand, HAND_CONNECTIONS, { color: "#ffc857", lineWidth: 3 });
    drawLandmarks(ctx, hand, { color: "#ffffff", radius: 3 });
  }
  if (pose) drawConnectors(ctx, pose, [[11, 12], [11, 13], [13, 15], [12, 14], [14, 16]], { color: "#4fd1c5", lineWidth: 2 });
}
async function tracker(mode) {
  if (trackers[mode]) return trackers[mode];
  $("status").textContent = "Loading tracking (first time takes a few seconds)";
  let t;
  if (mode === "words") {
    t = new Holistic({ locateFile: f => "/static/vendor/holistic/" + f });
    t.setOptions({ modelComplexity: 1, smoothLandmarks: true, refineFaceLandmarks: false, minDetectionConfidence: 0.5, minTrackingConfidence: 0.5 });
    t.onResults(res => { if (state.mode !== "words") return; drawFrame([res.leftHandLandmarks, res.rightHandLandmarks], res.poseLandmarks); wordFrame(res); });
  } else {
    t = new Hands({ locateFile: f => "/static/vendor/hands/" + f });
    t.setOptions({ maxNumHands: 1, modelComplexity: 1, minDetectionConfidence: 0.5, minTrackingConfidence: 0.5 });
    t.onResults(res => { if (state.mode !== "spell") return; drawFrame(res.multiHandLandmarks || []); spellFrame(res); });
  }
  await t.initialize();
  return trackers[mode] = t;
}
async function startCamera() {
  $("start").hidden = true;
  $("status").textContent = "Starting camera";
  try {
    video.srcObject = await navigator.mediaDevices.getUserMedia({ video: { width: 640, height: 480 }, audio: false });
    await video.play();
    await tracker("words");
    state.running = true;
    modeSet(state.mode);
    const loop = async () => {
      try { await (await tracker(state.mode)).send({ image: video }); }
      catch (e) { $("status").textContent = "Tracking stopped: reload the page"; console.error(e); return; }
      requestAnimationFrame(loop);
    };
    loop();
  } catch (e) {
    $("start").hidden = false;
    $("status").textContent = "Could not start";
    show("", 0, "Allow camera access, close other apps using the camera, then try again. (" + e.message + ")");
  }
}
function modeSet(mode) {
  finishWord();
  state.mode = mode;
  resetClip(); resetSpell();
  $("modeWords").classList.toggle("on", mode === "words");
  $("modeSpell").classList.toggle("on", mode === "spell");
  $("hold").hidden = mode !== "words";
  $("suggest").replaceChildren();
  show("", 0, mode === "words" ? "Make one sign, then lower your hands." : "Hold each letter still for a moment.");
}
function hold(on) {
  if (!state.running || state.mode !== "words" || on === clip.holding) return;
  clip.holding = on;
  $("hold").classList.toggle("on", on);
  if (!on && clip.active) finishClip();
}

$("start").onclick = startCamera;
$("modeWords").onclick = () => modeSet("words");
$("modeSpell").onclick = () => modeSet("spell");
$("hold").onpointerdown = () => hold(true);
$("hold").onpointerup = $("hold").onpointerleave = () => hold(false);
$("space").onclick = finishWord;
$("del").onclick = remove;
$("clear").onclick = clearAll;
$("speak").onclick = () => speak($("sentence").dataset.text);
$("send").onclick = send;
$("replyClose").onclick = () => $("reply").hidden = true;
$("replyForm").onsubmit = e => { e.preventDefault(); reply($("staffText").value); $("staffText").value = ""; };
$("venue").onchange = quickReplies;
$("newVisitor").onclick = () => { clearAll(); resetClip(); resetSpell(); $("log").replaceChildren(); $("reply").hidden = true; };
const typing = e => ["INPUT", "SELECT"].includes(e.target.tagName);
addEventListener("keydown", e => {
  if (typing(e)) return;
  if (e.code === "Space") { e.preventDefault(); if (!e.repeat) state.mode === "words" ? hold(true) : finishWord(); }
  if (e.code === "Backspace") { e.preventDefault(); remove(); }
});
addEventListener("keyup", e => { if (e.code === "Space" && !typing(e)) { e.preventDefault(); hold(false); } });
quickReplies();
modeSet("words");
api("/api/info").then(i => $("wordList").textContent = "Words: " + i.words.join(", ") + ". Letters: A–Z. Experimental (rule-based): " + i.experimental.join(", ") + ".").catch(() => {});
