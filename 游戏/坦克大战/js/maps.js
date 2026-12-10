/** 13×13 固定地图。0 空地，1 砖墙，2 钢墙，3 基地。 */

export const COLS = 13;
export const ROWS = 13;
export const EMPTY = 0;
export const BRICK = 1;
export const STEEL = 2;
export const BASE = 3;

export const SPAWN_POINTS = [
  { row: 0, col: 0 },
  { row: 0, col: 6 },
  { row: 0, col: 12 },
];

export const PLAYER_SPAWNS = {
  p1: { row: 11, col: 5 },
  p2: { row: 11, col: 7 },
};

const BASE_ROW = 12;
const BASE_COL = 6;

function blank() {
  return Array.from({ length: ROWS }, () => Array(COLS).fill(EMPTY));
}

/** 基地左右用墙包住，正面留一块砖，两侧出生点保持可通行。 */
function sealBase(grid, side) {
  grid[BASE_ROW][BASE_COL - 1] = side;
  grid[BASE_ROW][BASE_COL + 1] = side;
  grid[BASE_ROW - 1][BASE_COL] = BRICK;
  grid[BASE_ROW][BASE_COL] = BASE;
  grid[PLAYER_SPAWNS.p1.row][PLAYER_SPAWNS.p1.col] = EMPTY;
  grid[PLAYER_SPAWNS.p2.row][PLAYER_SPAWNS.p2.col] = EMPTY;
}

function clearEnemySpawns(grid) {
  SPAWN_POINTS.forEach((spot) => {
    grid[spot.row][spot.col] = EMPTY;
  });
}

function level1() {
  const grid = blank();
  for (let row = 0; row < ROWS; row += 1) {
    for (let col = 0; col < COLS; col += 1) {
      const margin = row < 2 || row > 10 || col < 2 || col > 10;
      if (margin && (row + col) % 2 === 0) grid[row][col] = BRICK;
    }
  }
  sealBase(grid, BRICK);
  clearEnemySpawns(grid);
  // 正中出生点与基地同列，正前方留一串砖，避免开局被直线打穿。
  grid[1][6] = BRICK;
  grid[8][6] = BRICK;
  grid[9][6] = BRICK;
  grid[10][6] = BRICK;
  return grid;
}

function level2() {
  const grid = blank();
  const gaps = {
    4: new Set([2, 10]),
    8: new Set([4, 9]),
  };
  Object.keys(gaps).forEach((rowKey) => {
    const row = Number(rowKey);
    for (let col = 0; col < COLS; col += 1) {
      if (!gaps[row].has(col)) grid[row][col] = BRICK;
    }
  });
  sealBase(grid, BRICK);
  clearEnemySpawns(grid);
  return grid;
}

function level3() {
  const grid = blank();
  for (let row = 1; row <= 10; row += 1) {
    grid[row][4] = STEEL;
    grid[row][8] = STEEL;
  }
  [1, 2].forEach((col) => {
    grid[6][col] = BRICK;
  });
  grid[6][6] = BRICK;
  [10, 11].forEach((col) => {
    grid[6][col] = BRICK;
  });
  sealBase(grid, BRICK);
  clearEnemySpawns(grid);
  return grid;
}

function level4() {
  const grid = blank();
  for (let col = 2; col <= 10; col += 1) grid[6][col] = BRICK;
  for (let row = 2; row <= 10; row += 1) grid[row][6] = BRICK;
  sealBase(grid, STEEL);
  clearEnemySpawns(grid);
  return grid;
}

function level5() {
  const grid = blank();
  for (let row = 0; row < ROWS; row += 1) {
    for (let col = 0; col < COLS; col += 1) grid[row][col] = STEEL;
  }
  const open = (row, col) => {
    grid[row][col] = EMPTY;
  };
  for (let col = 0; col < COLS; col += 1) open(0, col);
  open(1, 12);
  for (let col = 4; col <= 12; col += 1) open(2, col);
  open(3, 4);
  for (let col = 0; col <= 4; col += 1) open(4, col);
  open(5, 0);
  for (let col = 0; col <= 8; col += 1) open(6, col);
  open(7, 8);
  for (let col = 8; col <= 12; col += 1) open(8, col);
  open(9, 12);
  for (let col = 4; col <= 12; col += 1) open(10, col);
  for (let col = 4; col <= 7; col += 1) open(11, col);
  grid[2][8] = BRICK;
  grid[4][2] = BRICK;
  grid[6][5] = BRICK;
  grid[8][10] = BRICK;
  grid[10][8] = BRICK;
  sealBase(grid, STEEL);
  clearEnemySpawns(grid);
  return grid;
}

export const LEVELS = [level1, level2, level3, level4, level5];

export function cloneLevel(index) {
  return LEVELS[index]().map((row) => row.slice());
}

export const ENEMY_STATS = [
  { speed: 2, fire: 2 },
  { speed: 2.5, fire: 1.75 },
  { speed: 3, fire: 1.5 },
  { speed: 3.5, fire: 1.25 },
  { speed: 4, fire: 1 },
];
