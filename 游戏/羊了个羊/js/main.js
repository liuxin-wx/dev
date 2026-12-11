import { createAudio } from "./audio.js";
import {
  ICONS,
  LEVELS,
  UNIT,
  covered,
  overlaps,
  createDeal,
  layoutSize,
  matchIds,
  moveOut,
  phaseOf,
  pushTile,
  removeMatches,
  reshuffleTypes,
} from "./model.js";

const SAVE_KEY = "sheep.cleared";
const CLEAR_MS = window.matchMedia("(prefers-reduced-motion: reduce)").matches ? 0 : 240;

const audio = createAudio();
const clearedEl = document.querySelector("#cleared");
const levelLabel = document.querySelector("#level-label");
const leftLabel = document.querySelector("#left-label");
const board = document.querySelector("#board");
const world = document.querySelector("#world");
const mask = document.querySelector("#mask");
const maskTitle = document.querySelector("#mask-title");
const maskText = document.querySelector("#mask-text");
const holdEl = document.querySelector("#hold");
const slotEl = document.querySelector("#slot");
const hintEl = document.querySelector("#hint");
const toastEl = document.querySelector("#toast");
const startBtn = document.querySelector("#start");
const retryBtn = document.querySelector("#retry");
const nextBtn = document.querySelector("#next");
const againBtn = document.querySelector("#again");
const homeBtn = document.querySelector("#home");
const restartBtn = document.querySelector("#restart");
const undoBtn = document.querySelector("#undo");
const outBtn = document.querySelector("#out");
const shuffleBtn = document.querySelector("#shuffle");

const state = {
  phase: "ready",
  level: 0,
  spec: LEVELS[0],
  cards: [],
  slot: [],
  hold: [],
  history: [],
  undoLeft: 3,
  outLeft: 3,
  shuffleLeft: 3,
  faceDown: true,
  busy: false,
};

let toastTimer = 0;

function loadCleared() {
  const value = Number(localStorage.getItem(SAVE_KEY));
  return Number.isFinite(value) ? value : 0;
}

function rememberClear(levelNumber) {
  const next = Math.max(loadCleared(), levelNumber);
  localStorage.setItem(SAVE_KEY, String(next));
  clearedEl.textContent = String(next);
}

function wait(ms) {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

function toast(text) {
  toastEl.hidden = false;
  toastEl.textContent = text;
  window.clearTimeout(toastTimer);
  toastTimer = window.setTimeout(() => {
    toastEl.hidden = true;
  }, 1600);
}

function snapshot() {
  return {
    cards: state.cards.map((card) => ({ id: card.id, type: card.type, where: card.where })),
    slot: [...state.slot],
    hold: [...state.hold],
  };
}

function restore(snap) {
  const byId = new Map(snap.cards.map((card) => [card.id, card]));
  for (const card of state.cards) {
    const prev = byId.get(card.id);
    card.type = prev.type;
    card.where = prev.where;
  }
  state.slot = [...snap.slot];
  state.hold = [...snap.hold];
}

function remember() {
  state.history.push(snapshot());
  if (state.history.length > 40) state.history.shift();
}

function leftCount() {
  return state.cards.filter((card) => card.where !== "gone").length;
}

function beginDeal(level, faceDown) {
  const deal = createDeal(level);
  state.level = level;
  state.spec = deal.spec;
  state.cards = deal.cards;
  state.slot = [];
  state.hold = [];
  state.history = [];
  state.undoLeft = 3;
  state.outLeft = 3;
  state.shuffleLeft = 3;
  state.faceDown = faceDown;
  state.busy = false;
}

function setMask(mode) {
  mask.hidden = mode === "play";
  startBtn.hidden = mode !== "ready";
  retryBtn.hidden = mode !== "lose";
  nextBtn.hidden = !(mode === "win" && state.level < LEVELS.length - 1);
  againBtn.hidden = !(mode === "win" && state.level === LEVELS.length - 1);
  homeBtn.hidden = mode === "ready" || mode === "play";
  restartBtn.hidden = mode !== "play";

  if (mode === "ready") {
    maskTitle.textContent = "羊了个羊";
    maskText.textContent = "点没有被盖住的牌，放进下面的槽。凑齐三张一样的就消除。槽里放满 7 张就输了。撤回、移出、洗牌每关各 3 次。";
  } else if (mode === "lose") {
    maskTitle.textContent = "槽满了";
    maskText.textContent = "七张牌没凑出三张一样的。这一关可以重开。";
  } else if (mode === "win" && state.level === LEVELS.length - 1) {
    maskTitle.textContent = "全部回家";
    maskText.textContent = "四关都清空了。";
  } else if (mode === "win") {
    maskTitle.textContent = "过关";
    maskText.textContent = `${state.spec.name}的牌都消完了。`;
  }
}

function tileMarkup(card, place, clearing, size) {
  const icon = ICONS[card.type] || ICONS[0];
  const faceDown = state.faceDown && place === "board";
  const blocked = place === "board" && covered(card, state.cards);
  const classes = ["tile", place === "board" ? "board" : "dock"];
  if (faceDown) classes.push("down");
  else if (blocked) classes.push("cold");
  else if (place === "board" || place === "hold") classes.push("hot");
  if (clearing.has(card.id)) classes.push("clearing");

  const style = [];
  if (place === "board") {
    const left = (card.x - size.minX) * UNIT.x;
    const top = (card.y - size.minY) * UNIT.y;
    style.push(`left:${left}px`, `top:${top}px`, `z-index:${card.z * 1000 + Math.round(card.y * 10)}`);
    const under = state.cards.filter((other) => (
      other.where === "board" && other.id !== card.id && other.z < card.z && overlaps(other, card)
    )).length;
    const depth = Math.min(under, 4);
    if (depth) {
      const papers = Array.from({ length: depth }, (_, i) => `${(i + 1) * 3}px ${(i + 1) * 3}px 0 #f4e7d6`).join(",");
      style.push(`box-shadow:${papers},0 8px 14px rgba(50,70,20,.16)`);
    }
  }
  if (!faceDown) style.push(`background:${icon.wash}`);

  let label = `${icon.name}，在槽里`;
  if (faceDown) label = "牌背";
  else if (place === "board") label = `${icon.name}，${blocked ? "被挡住了" : "可以点"}`;
  else if (place === "hold") label = `${icon.name}，点了放回槽里`;

  const iconSvg = `<svg class="icon" viewBox="0 0 64 64" aria-hidden="true"><use href="#${icon.symbol}"></use></svg>`;
  if (place === "slot") {
    return `<div class="${classes.join(" ")}" style="${style.join(";")}" aria-label="${label}">${iconSvg}</div>`;
  }
  return `<button type="button" class="${classes.join(" ")}" data-tile="${card.id}" style="${style.join(";")}" aria-label="${label}">${iconSvg}</button>`;
}

function fitBoard() {
  const size = layoutSize(state.spec.layout);
  const scale = Math.min(1, board.clientWidth / size.width);
  world.style.width = `${size.width}px`;
  world.style.height = `${size.height}px`;
  world.style.transform = `translateX(-50%) scale(${scale})`;
  board.style.height = `${Math.ceil(size.height * scale + 28)}px`;
}

function render(options = {}) {
  const clearing = options.clearing || new Set();
  const size = layoutSize(state.spec.layout);
  const boardCards = state.cards
    .filter((card) => card.where === "board")
    .sort((a, b) => a.z - b.z || a.y - b.y || a.x - b.x);
  world.innerHTML = boardCards.map((card) => tileMarkup(card, "board", clearing, size)).join("");
  fitBoard();

  const cells = [];
  for (let i = 0; i < 7; i += 1) {
    const id = state.slot[i];
    const card = id == null ? null : state.cards.find((item) => item.id === id);
    cells.push(`<div class="cell">${card ? tileMarkup(card, "slot", clearing, size) : ""}</div>`);
  }
  slotEl.innerHTML = cells.join("");

  if (!state.hold.length) {
    holdEl.hidden = true;
    holdEl.innerHTML = "";
  } else {
    holdEl.hidden = false;
    const holds = state.hold.map((id) => state.cards.find((card) => card.id === id));
    holdEl.innerHTML = `<span>移出</span><div class="hold-row">${holds.map((card) => tileMarkup(card, "hold", clearing, size)).join("")}</div>`;
  }

  const spec = state.spec;
  levelLabel.textContent = state.phase === "ready" ? "准备开始" : `第 ${state.level + 1} 关 · ${spec.name}`;
  leftLabel.textContent = `剩余 ${leftCount()}`;
  hintEl.textContent = state.phase === "play"
    ? "亮着的牌可以点。盖住的要先拿走上面的。三张相同会消掉。"
    : "撤回、移出、洗牌每关各 3 次。";

  undoBtn.disabled = state.phase !== "play" || state.busy || !state.undoLeft || !state.history.length;
  outBtn.disabled = state.phase !== "play" || state.busy || !state.outLeft || !state.slot.length || state.hold.length > 0;
  shuffleBtn.disabled = state.phase !== "play" || state.busy || !state.shuffleLeft || !state.cards.some((card) => card.where === "board");
  restartBtn.disabled = state.phase !== "play" || state.busy;
  undoBtn.lastElementChild.textContent = String(state.undoLeft);
  outBtn.lastElementChild.textContent = String(state.outLeft);
  shuffleBtn.lastElementChild.textContent = String(state.shuffleLeft);
}

function shake(id) {
  const el = world.querySelector(`[data-tile="${id}"]`);
  if (!el) return;
  el.classList.remove("shake");
  void el.offsetWidth;
  el.classList.add("shake");
}

function finish(phase) {
  state.phase = phase;
  state.busy = false;
  if (phase === "win") {
    rememberClear(state.level + 1);
    audio.play("win");
  } else {
    audio.play("fail");
  }
  setMask(phase);
  render();
}

async function onTile(id) {
  if (state.phase !== "play" || state.busy) return;
  const card = state.cards.find((item) => item.id === id);
  if (!card || (card.where !== "board" && card.where !== "hold")) return;
  if (card.where === "board" && covered(card, state.cards)) {
    shake(id);
    audio.play("bump");
    return;
  }
  remember();
  pushTile(state.cards, state.slot, state.hold, id);
  const clearing = new Set(matchIds(state.cards, state.slot));
  audio.play(clearing.size ? "match" : "tap");
  if (clearing.size) state.busy = true;
  render({ clearing });
  if (clearing.size) {
    await wait(CLEAR_MS);
    removeMatches(state.cards, state.slot, [...clearing]);
    state.busy = false;
  }
  const phase = phaseOf(state.cards, state.slot);
  if (phase === "play") render();
  else finish(phase);
}

function onUndo() {
  if (undoBtn.disabled) return;
  restore(state.history.pop());
  state.undoLeft -= 1;
  audio.play("undo");
  render();
}

function onMoveOut() {
  if (outBtn.disabled) {
    if (state.phase === "play" && state.hold.length) toast("先把移出来的牌点回槽里");
    return;
  }
  remember();
  moveOut(state.cards, state.slot, state.hold);
  state.outLeft -= 1;
  audio.play("out");
  render();
}

function onShuffle() {
  if (shuffleBtn.disabled) return;
  remember();
  const solution = reshuffleTypes(state.cards, state.slot, state.hold, state.spec);
  if (!solution) {
    state.history.pop();
    toast("这手牌洗不开");
    return;
  }
  state.shuffleLeft -= 1;
  audio.play("shuffle");
  render();
}

function playLevel(level) {
  beginDeal(level, false);
  state.phase = "play";
  setMask("play");
  audio.unlock();
  audio.play("start");
  render();
}

startBtn.addEventListener("click", () => {
  state.faceDown = false;
  state.phase = "play";
  setMask("play");
  audio.unlock();
  audio.play("start");
  render();
});

retryBtn.addEventListener("click", () => playLevel(state.level));
nextBtn.addEventListener("click", () => playLevel(state.level + 1));
againBtn.addEventListener("click", () => playLevel(0));
homeBtn.addEventListener("click", () => {
  beginDeal(0, true);
  state.phase = "ready";
  setMask("ready");
  render();
});
restartBtn.addEventListener("click", () => {
  if (state.phase !== "play" || state.busy) return;
  playLevel(state.level);
});
undoBtn.addEventListener("click", onUndo);
outBtn.addEventListener("click", onMoveOut);
shuffleBtn.addEventListener("click", onShuffle);

document.querySelector("#stage").addEventListener("click", (event) => {
  const button = event.target.closest("[data-tile]");
  if (!button) return;
  onTile(Number(button.dataset.tile));
});

window.addEventListener("resize", fitBoard);
document.addEventListener("pointerdown", () => audio.unlock(), { once: true });

clearedEl.textContent = String(loadCleared());
beginDeal(0, true);
state.phase = "ready";
setMask("ready");
render();
