/** 羊了个羊规则与可通关发牌。牌面在“有一步能赢的点击顺序”上分配，所以关卡有解，乱点仍会输。 */

export const ICONS = [
  { name: "小羊", symbol: "sheep", wash: "#fffdf8" },
  { name: "花朵", symbol: "flower", wash: "#fff0f6" },
  { name: "萝卜", symbol: "carrot", wash: "#fff3e8" },
  { name: "四叶草", symbol: "clover", wash: "#eefbf0" },
  { name: "星星", symbol: "star", wash: "#fff8e4" },
  { name: "铃铛", symbol: "bell", wash: "#fff6dc" },
  { name: "太阳", symbol: "sun", wash: "#fff9e8" },
  { name: "蘑菇", symbol: "mushroom", wash: "#ffecec" },
];

export const TILE_PX = { w: 58, h: 68 };
export const UNIT = { x: 28, y: 31 };
const TILE = { w: 2, h: 2 };
const SLOT_LIMIT = 7;

export function overlaps(a, b) {
  const ix = Math.min(a.x + TILE.w, b.x + TILE.w) - Math.max(a.x, b.x);
  const iy = Math.min(a.y + TILE.h, b.y + TILE.h) - Math.max(a.y, b.y);
  return ix > 0.15 && iy > 0.15;
}

export function covered(card, cards) {
  return cards.some(
    (other) =>
      other.where === "board" &&
      other.id !== card.id &&
      other.z > card.z &&
      overlaps(other, card),
  );
}

export function layoutSize(layout) {
  let minX = Infinity;
  let minY = Infinity;
  let maxX = 0;
  let maxY = 0;
  for (const spot of layout) {
    minX = Math.min(minX, spot.x);
    minY = Math.min(minY, spot.y);
    maxX = Math.max(maxX, spot.x);
    maxY = Math.max(maxY, spot.y);
  }
  return {
    minX,
    minY,
    width: (maxX - minX) * UNIT.x + TILE_PX.w,
    height: (maxY - minY) * UNIT.y + TILE_PX.h,
  };
}

function grid(cols, rows, z, ox, oy) {
  const list = [];
  for (let row = 0; row < rows; row += 1) {
    for (let col = 0; col < cols; col += 1) {
      list.push({ x: ox + col * TILE.w, y: oy + row * TILE.h, z });
    }
  }
  return list;
}

function pile(x, y, z, count) {
  const list = [];
  for (let i = 0; i < count; i += 1) list.push({ x, y, z: z + i });
  return list;
}

export const LEVELS = [
  {
    name: "草地",
    kinds: 4,
    pressure: 3,
    layout: [
      ...grid(5, 4, 0, 0, 0),
      ...grid(3, 2, 1, 2, 2),
      ...grid(2, 1, 2, 3, 3),
      ...pile(11, 0, 1, 4),
      ...pile(11, 5, 1, 4),
    ],
  },
  {
    name: "羊圈",
    kinds: 6,
    pressure: 4,
    layout: [
      ...grid(6, 4, 0, 0, 0),
      ...grid(4, 3, 1, 2, 1),
      ...grid(3, 2, 2, 3, 2),
      ...grid(2, 2, 3, 4, 2),
      ...pile(13, 0, 1, 10),
      ...pile(13, 5, 1, 10),
    ],
  },
  {
    name: "云坡",
    kinds: 7,
    pressure: 4,
    layout: [
      ...grid(7, 4, 0, 0, 0),
      ...grid(5, 3, 1, 2, 1),
      ...grid(3, 3, 2, 4, 2),
      ...grid(2, 2, 3, 5, 3),
      ...pile(0, 8, 1, 11),
      ...pile(12, 8, 1, 11),
      ...grid(3, 2, 4, 5, 3),
      ...pile(6, 3, 5, 6),
    ],
  },
  {
    name: "山顶",
    kinds: 8,
    pressure: 5,
    layout: [
      ...grid(8, 5, 0, 0, 0),
      ...grid(6, 4, 1, 2, 1),
      ...grid(4, 3, 2, 4, 2),
      ...grid(3, 2, 3, 5, 3),
      ...grid(2, 1, 4, 6, 4),
      ...pile(0, 0, 2, 12),
      ...pile(14, 0, 2, 12),
      ...pile(0, 8, 2, 6),
      ...pile(14, 8, 2, 6),
    ],
  },
];

function countsOf(list) {
  const map = new Map();
  for (const type of list) map.set(type, (map.get(type) || 0) + 1);
  return map;
}

function shuffle(list) {
  for (let i = list.length - 1; i > 0; i -= 1) {
    const j = Math.floor(Math.random() * (i + 1));
    [list[i], list[j]] = [list[j], list[i]];
  }
  return list;
}

function buildQuota(boardCount, slotTypes, holdTypes, kinds) {
  const fixed = countsOf([...slotTypes, ...holdTypes]);
  const quota = new Map();
  let reserved = 0;
  for (const [type, count] of fixed) {
    const need = (3 - (count % 3)) % 3;
    if (!need) continue;
    quota.set(type, need);
    reserved += need;
  }
  const rest = boardCount - reserved;
  if (rest < 0 || rest % 3 !== 0) return null;
  const bag = [];
  for (let i = 0; i < rest / 3; i += 1) bag.push(i % kinds);
  shuffle(bag);
  for (const type of bag) quota.set(type, (quota.get(type) || 0) + 3);
  return quota;
}

function exposedCards(boardCards, remaining) {
  return boardCards.filter((card) => {
    if (!remaining.has(card.id)) return false;
    return !boardCards.some(
      (other) =>
        remaining.has(other.id) &&
        other.id !== card.id &&
        other.z > card.z &&
        overlaps(other, card),
    );
  });
}

function pushClear(slot, type) {
  slot.push(type);
  let seen = 0;
  for (const item of slot) if (item === type) seen += 1;
  if (seen < 3) return;
  let removed = 0;
  for (let i = slot.length - 1; i >= 0 && removed < 3; i -= 1) {
    if (slot[i] !== type) continue;
    slot.splice(i, 1);
    removed += 1;
  }
}

function chooseAction(exposed, holdSim, slotSim, quota, pressure, mode) {
  const have = countsOf(slotSim);
  const distinct = have.size;
  const crowded = slotSim.length >= pressure;
  const distinctCap = mode === "safe" ? 2 : Math.max(2, pressure - 1);
  const actions = [];

  for (const card of exposed) {
    for (const [rawType, left] of quota) {
      if (left <= 0) continue;
      const type = Number(rawType);
      const n = have.get(type) || 0;
      if (n !== 2 && slotSim.length >= SLOT_LIMIT - 1) continue;
      let score = Math.random();
      if (mode === "safe") {
        if (n === 2) score += 20;
        else if (n === 1 && slotSim.length >= 2) score += 8;
        else if (n === 0 && distinct >= distinctCap) score -= 12;
        else score += 1;
      } else if (n === 2) score += crowded ? 18 : 2;
      else if (n === 1) score += crowded ? 8 : 5;
      else score += (crowded ? -7 : 3) + (distinct >= distinctCap ? -10 : 0);
      actions.push({ kind: "board", id: card.id, type, score });
    }
  }

  holdSim.forEach((item, index) => {
    const n = have.get(item.type) || 0;
    if (n !== 2 && slotSim.length >= SLOT_LIMIT - 1) return;
    let score = Math.random();
    if (n === 2) score += 22;
    else if (slotSim.length >= SLOT_LIMIT - 2) score -= 6;
    else score += 1;
    actions.push({ kind: "hold", index, id: item.id, score });
  });

  if (!actions.length) return null;
  actions.sort((a, b) => b.score - a.score);
  if (mode === "safe") return actions[0];
  const best = actions[0].score;
  const pool = actions.filter((action) => action.score >= best - 1.2);
  return pool[Math.floor(Math.random() * pool.length)];
}

function solve(boardCards, { kinds, pressure, slot, hold, mode }) {
  const quota = buildQuota(
    boardCards.length,
    slot,
    hold.map((item) => item.type),
    kinds,
  );
  if (!quota) return null;
  const remaining = new Set(boardCards.map((card) => card.id));
  const types = new Map();
  const slotSim = [...slot];
  const holdSim = hold.map((item) => ({ id: item.id, type: item.type }));
  const solution = [];
  let guard = boardCards.length + hold.length + 2;

  while ((remaining.size || holdSim.length) && guard > 0) {
    guard -= 1;
    const exposed = exposedCards(boardCards, remaining);
    const action = chooseAction(exposed, holdSim, slotSim, quota, pressure, mode);
    if (!action) return null;
    if (action.kind === "board") {
      quota.set(action.type, quota.get(action.type) - 1);
      remaining.delete(action.id);
      types.set(action.id, action.type);
      pushClear(slotSim, action.type);
      solution.push({ kind: "board", id: action.id });
    } else {
      const [item] = holdSim.splice(action.index, 1);
      pushClear(slotSim, item.type);
      solution.push({ kind: "hold", id: item.id });
    }
    if (slotSim.length >= SLOT_LIMIT) return null;
  }

  if (guard <= 0 || remaining.size || holdSim.length || slotSim.length) return null;
  for (const left of quota.values()) if (left !== 0) return null;
  return { types, solution };
}

function deal(boardCards, options) {
  for (let attempt = 0; attempt < 40; attempt += 1) {
    const solved = solve(boardCards, { ...options, mode: "fun" });
    if (solved) return solved;
  }
  return solve(boardCards, { ...options, mode: "safe" });
}

export function createDeal(levelIndex) {
  const spec = LEVELS[levelIndex];
  if (!spec) throw new Error("没有这一关");
  const cards = spec.layout.map((spot, id) => ({
    id,
    x: spot.x,
    y: spot.y,
    z: spot.z,
    type: 0,
    where: "board",
  }));
  const solved = deal(cards, { kinds: spec.kinds, pressure: spec.pressure, slot: [], hold: [] });
  if (!solved) throw new Error(`${spec.name}发牌失败`);
  for (const card of cards) card.type = solved.types.get(card.id);
  return { cards, spec, solution: solved.solution };
}

export function reshuffleTypes(cards, slotIds, holdIds, spec) {
  const board = cards.filter((card) => card.where === "board");
  if (!board.length) return null;
  const byId = new Map(cards.map((card) => [card.id, card]));
  const slot = slotIds.map((id) => byId.get(id).type);
  const hold = holdIds.map((id) => ({ id, type: byId.get(id).type }));
  const solved = deal(board, { kinds: spec.kinds, pressure: spec.pressure, slot, hold });
  if (!solved) return null;
  for (const card of board) card.type = solved.types.get(card.id);
  return solved.solution;
}

export function pushTile(cards, slot, hold, id) {
  const card = cards.find((item) => item.id === id);
  if (!card) return false;
  if (card.where === "board") {
    if (covered(card, cards)) return false;
  } else if (card.where === "hold") {
    const index = hold.indexOf(id);
    if (index < 0) return false;
    hold.splice(index, 1);
  } else {
    return false;
  }
  card.where = "slot";
  slot.push(id);
  return true;
}

export function matchIds(cards, slot) {
  const groups = new Map();
  for (const id of slot) {
    const type = cards.find((card) => card.id === id).type;
    const list = groups.get(type) || [];
    list.push(id);
    groups.set(type, list);
  }
  const matched = [];
  for (const list of groups.values()) {
    if (list.length >= 3) matched.push(...list.slice(0, 3));
  }
  return matched;
}

export function removeMatches(cards, slot, ids) {
  const drop = new Set(ids);
  for (let i = slot.length - 1; i >= 0; i -= 1) {
    if (!drop.has(slot[i])) continue;
    cards.find((card) => card.id === slot[i]).where = "gone";
    slot.splice(i, 1);
  }
}

export function phaseOf(cards, slot) {
  if (slot.length >= SLOT_LIMIT) return "lose";
  if (cards.every((card) => card.where === "gone")) return "win";
  return "play";
}

export function moveOut(cards, slot, hold) {
  if (!slot.length || hold.length) return false;
  const moved = slot.splice(0, Math.min(3, slot.length));
  for (const id of moved) {
    cards.find((card) => card.id === id).where = "hold";
    hold.push(id);
  }
  return true;
}
