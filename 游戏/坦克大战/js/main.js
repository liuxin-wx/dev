import { COLS, ROWS } from "./maps.js";
import { createAudio } from "./audio.js";
import { createGame } from "./engine.js";

const TILE = 40;
const BEST_KEY = "tankBattle.best";
const audio = createAudio();
const game = createGame({ sound: (name) => audio.play(name) });

const canvas = document.querySelector("canvas");
const ctx = canvas.getContext("2d");
canvas.width = COLS * TILE;
canvas.height = ROWS * TILE;

const hud = document.querySelector("#hud");
const mask = document.querySelector("#mask");
const maskTitle = document.querySelector("#mask-title");
const maskText = document.querySelector("#mask-text");
const best1 = document.querySelector("#best1");
const best2 = document.querySelector("#best2");
const again = document.querySelector("#again");
const keys = new Set();
let last = 0;
let mode = "single";

function bests() {
  try {
    return JSON.parse(localStorage.getItem(BEST_KEY)) || { p1: 0, p2: 0 };
  } catch (err) {
    return { p1: 0, p2: 0 };
  }
}

function showBests() {
  const scores = bests();
  best1.textContent = String(scores.p1 || 0);
  best2.textContent = String(scores.p2 || 0);
}

function saveBests(snapshot) {
  const scores = bests();
  snapshot.players.forEach((player) => {
    scores[player.id] = Math.max(scores[player.id] || 0, player.score);
  });
  localStorage.setItem(BEST_KEY, JSON.stringify(scores));
  showBests();
}

function inputFor(prefix) {
  const map = prefix === "p1"
    ? { up: "arrowup", down: "arrowdown", left: "arrowleft", right: "arrowright", fire: " " }
    : { up: "w", down: "s", left: "a", right: "d", fire: "f" };
  return {
    up: keys.has(map.up),
    down: keys.has(map.down),
    left: keys.has(map.left),
    right: keys.has(map.right),
    fire: keys.has(map.fire),
  };
}

function drawTile(grid, row, col) {
  const tile = grid[row][col];
  const x = col * TILE;
  const y = row * TILE;
  ctx.fillStyle = "#6d7a4d";
  ctx.fillRect(x, y, TILE, TILE);
  if (tile === 1) {
    ctx.fillStyle = "#a24b32";
    ctx.fillRect(x + 1, y + 1, TILE - 2, TILE - 2);
    ctx.strokeStyle = "#6d2e22";
    ctx.strokeRect(x + 3, y + 3, TILE - 6, TILE - 6);
  } else if (tile === 2) {
    ctx.fillStyle = "#8e99a3";
    ctx.fillRect(x + 1, y + 1, TILE - 2, TILE - 2);
    ctx.strokeStyle = "#d5dde4";
    ctx.strokeRect(x + 6, y + 6, TILE - 12, TILE - 12);
  } else if (tile === 3) {
    ctx.fillStyle = "#e6c56a";
    ctx.beginPath();
    ctx.moveTo(x + TILE / 2, y + 6);
    ctx.lineTo(x + TILE - 7, y + TILE - 7);
    ctx.lineTo(x + 7, y + TILE - 7);
    ctx.closePath();
    ctx.fill();
  }
}

function drawTank(player) {
  const shiftCol = player.progress > 0 ? (player.nextCol - player.col) * player.progress : 0;
  const shiftRow = player.progress > 0 ? (player.nextRow - player.row) * player.progress : 0;
  const x = (player.col + shiftCol) * TILE;
  const y = (player.row + shiftRow) * TILE;
  ctx.save();
  ctx.translate(x + TILE / 2, y + TILE / 2);
  const turn = { up: 0, right: Math.PI / 2, down: Math.PI, left: -Math.PI / 2 }[player.dir];
  ctx.rotate(turn);
  ctx.globalAlpha = player.invuln > 0 && Math.floor(player.invuln * 8) % 2 === 0 ? 0.45 : 1;
  ctx.fillStyle = player.id === "p2" ? "#7fbf7f" : player.id === "p1" ? "#e0b15a" : "#d1614a";
  ctx.fillRect(-12, -12, 24, 24);
  ctx.fillRect(-3, -20, 6, 12);
  ctx.restore();
}

function drawBullet(bullet) {
  const shiftCol = (bullet.nextCol - bullet.col) * bullet.progress;
  const shiftRow = (bullet.nextRow - bullet.row) * bullet.progress;
  const x = (bullet.col + shiftCol) * TILE + TILE / 2;
  const y = (bullet.row + shiftRow) * TILE + TILE / 2;
  ctx.fillStyle = "#f4efe2";
  ctx.beginPath();
  ctx.arc(x, y, 4, 0, Math.PI * 2);
  ctx.fill();
}

function render() {
  const view = game.snapshot();
  ctx.clearRect(0, 0, canvas.width, canvas.height);
  if (!view.grid) return;
  for (let row = 0; row < ROWS; row += 1) {
    for (let col = 0; col < COLS; col += 1) drawTile(view.grid, row, col);
  }
  view.players.filter((player) => player.alive).forEach(drawTank);
  view.enemies.forEach((enemy) => drawTank(Object.assign({ id: "enemy" }, enemy)));
  view.bullets.forEach(drawBullet);
  const bits = ["第 " + view.level + " 关", "剩余 " + view.remaining];
  view.players.forEach((player) => {
    const name = player.id === "p1" ? "玩家一" : "玩家二";
    bits.push(name + " 生命 " + player.lives + " 分数 " + player.score);
  });
  hud.textContent = view.phase === "menu" ? "选择单人或双人开始" : bits.join("    ");
}

function openMask(title, text, showAgain) {
  mask.hidden = false;
  maskTitle.textContent = title;
  maskText.textContent = text;
  again.hidden = !showAgain;
  document.querySelector(".actions").hidden = showAgain;
}

function start(nextMode) {
  audio.unlock();
  mode = nextMode;
  keys.clear();
  game.start(nextMode);
  mask.hidden = true;
  again.hidden = true;
  document.querySelector(".actions").hidden = false;
}

document.querySelector("#single").addEventListener("click", () => start("single"));
document.querySelector("#double").addEventListener("click", () => start("double"));
again.addEventListener("click", () => start(mode));

window.addEventListener("keydown", (event) => {
  const key = event.key.toLowerCase();
  if (["arrowup", "arrowdown", "arrowleft", "arrowright", " "].includes(key)) event.preventDefault();
  keys.add(key === " " ? " " : key);
  audio.unlock();
});

window.addEventListener("keyup", (event) => {
  const key = event.key.toLowerCase();
  keys.delete(key === " " ? " " : key);
});

function frame(now) {
  try {
    const dt = last ? (now - last) / 1000 : 0;
    last = now;
    const before = game.snapshot().phase;
    game.update(dt, { p1: inputFor("p1"), p2: inputFor("p2") });
    const view = game.snapshot();
    if (before !== "over" && view.phase === "over") {
      saveBests(view);
      openMask(view.result.indexOf("全部消灭") >= 0 ? "通关" : "失败", view.result, true);
    } else if (view.phase === "transition") {
      mask.hidden = false;
      maskTitle.textContent = "进入下一关";
      maskText.textContent = "生命和分数保留。";
      again.hidden = true;
      document.querySelector(".actions").hidden = true;
    } else if (view.phase === "play") {
      mask.hidden = true;
    }
    render();
  } catch (err) {
    console.error(err);
  }
  requestAnimationFrame(frame);
}

showBests();
openMask("坦克大战", "玩家一使用方向键和空格。玩家二使用 W A S D 和 F。", false);
document.querySelector(".actions").hidden = false;
render();
requestAnimationFrame(frame);
