import {
  BASE,
  BRICK,
  COLS,
  EMPTY,
  ENEMY_STATS,
  PLAYER_SPAWNS,
  ROWS,
  SPAWN_POINTS,
  STEEL,
  cloneLevel,
} from "./maps.js";

const PLAYER_SPEED = 4;
const BULLET_SPEED = 8;
const LEVEL_QUOTA = 20;
const MAX_ENEMIES = 4;
const LEVEL_COUNT = 5;
const SPAWN_SHIELD = 1;

const DIRS = {
  up: { col: 0, row: -1 },
  down: { col: 0, row: 1 },
  left: { col: -1, row: 0 },
  right: { col: 1, row: 0 },
};

function inBounds(row, col) {
  return row >= 0 && col >= 0 && row < ROWS && col < COLS;
}

function opposite(dir) {
  return { up: "down", down: "up", left: "right", right: "left" }[dir];
}

/**
 * 坦克大战对局。地图、生命、计分和胜负都在这里结算，不碰页面。
 * sound(name) 用来播放开始、射击、击毁、掉命、过关、失败、通关。
 */
export function createGame(options) {
  const rand = (options && options.rand) || Math.random;
  const sound = (options && options.sound) || function () {};
  const state = {
    phase: "menu",
    mode: "single",
    level: 1,
    grid: cloneLevel(0),
    players: [],
    enemies: [],
    bullets: [],
    spawned: 0,
    killed: 0,
    spawnCursor: 0,
    transition: 0,
    result: "",
    nextId: 1,
  };

  function cellOf(unit) {
    const cells = [{ row: unit.row, col: unit.col }];
    if (unit.progress > 0) cells.push({ row: unit.nextRow, col: unit.nextCol });
    return cells;
  }

  function tankOn(row, col, ignore) {
    const all = state.players.filter((p) => p.alive).concat(state.enemies);
    return all.find((unit) => unit !== ignore && cellOf(unit).some((cell) => cell.row === row && cell.col === col));
  }

  function canTankEnter(unit, row, col) {
    if (!inBounds(row, col)) return false;
    const tile = state.grid[row][col];
    if (tile !== EMPTY) return false;
    return !tankOn(row, col, unit);
  }

  function aliveEnemies() {
    return state.enemies.length;
  }

  function makePlayer(id) {
    const spawn = PLAYER_SPAWNS[id];
    return {
      id: id,
      team: "player",
      row: spawn.row,
      col: spawn.col,
      spawn: spawn,
      dir: "up",
      progress: 0,
      nextRow: spawn.row,
      nextCol: spawn.col,
      queuedDir: null,
      speed: PLAYER_SPEED,
      bullet: null,
      alive: true,
      waiting: false,
      invuln: SPAWN_SHIELD,
      lives: 3,
      score: 0,
      fireTimer: 0,
    };
  }

  function resetPlayers() {
    state.players.forEach((player) => {
      player.bullet = null;
      player.progress = 0;
      player.queuedDir = null;
      player.dir = "up";
      player.fireTimer = 0;
      if (player.lives <= 0) {
        player.alive = false;
        player.waiting = false;
        return;
      }
      player.row = player.spawn.row;
      player.col = player.spawn.col;
      player.nextRow = player.spawn.row;
      player.nextCol = player.spawn.col;
      player.alive = true;
      player.waiting = false;
      player.invuln = SPAWN_SHIELD;
    });
  }

  function loadLevel(index) {
    state.level = index + 1;
    state.grid = cloneLevel(index);
    state.enemies = [];
    state.bullets = [];
    state.spawned = 0;
    state.killed = 0;
    state.spawnCursor = 0;
    state.players.forEach((player) => {
      player.bullet = null;
    });
    resetPlayers();
    refill();
  }

  function spawnEnemy(spot) {
    const stats = ENEMY_STATS[state.level - 1];
    const enemy = {
      id: "e" + state.nextId,
      team: "enemy",
      row: spot.row,
      col: spot.col,
      dir: "down",
      progress: 0,
      nextRow: spot.row,
      nextCol: spot.col,
      speed: stats.speed,
      fire: stats.fire,
      fireTimer: 0,
      bullet: null,
      alive: true,
    };
    state.nextId += 1;
    state.spawned += 1;
    state.enemies.push(enemy);
  }

  /** 同屏最多 4 辆，本关最多出场 20 辆。三个出生点被占满就等下一帧。 */
  function refill() {
    let tries = 0;
    while (aliveEnemies() < MAX_ENEMIES && state.spawned < LEVEL_QUOTA && tries < 3) {
      const spot = SPAWN_POINTS[state.spawnCursor];
      state.spawnCursor = (state.spawnCursor + 1) % SPAWN_POINTS.length;
      tries += 1;
      if (!canTankEnter(null, spot.row, spot.col)) continue;
      spawnEnemy(spot);
      tries = 0;
    }
  }

  function removeBullet(bullet) {
    bullet.alive = false;
    const owner = state.players.concat(state.enemies).find((unit) => unit.bullet === bullet);
    if (owner) owner.bullet = null;
    state.bullets = state.bullets.filter((item) => item.alive);
  }

  function fire(unit) {
    if (!unit.alive || unit.bullet) return;
    const step = DIRS[unit.dir];
    const bullet = {
      ownerId: unit.id,
      team: unit.team,
      dir: unit.dir,
      row: unit.row,
      col: unit.col,
      nextRow: unit.row + step.row,
      nextCol: unit.col + step.col,
      progress: 0.0001,
      speed: BULLET_SPEED,
      alive: true,
    };
    unit.bullet = bullet;
    state.bullets.push(bullet);
    sound("shoot");
  }

  function startMove(unit, dir) {
    unit.dir = dir;
    if (unit.progress > 0) {
      unit.queuedDir = dir;
      return;
    }
    const step = DIRS[dir];
    const row = unit.row + step.row;
    const col = unit.col + step.col;
    if (!canTankEnter(unit, row, col)) return;
    unit.nextRow = row;
    unit.nextCol = col;
    unit.progress = 0.0001;
    unit.queuedDir = null;
  }

  function finishMove(unit) {
    unit.row = unit.nextRow;
    unit.col = unit.nextCol;
    unit.progress = 0;
    if (unit.team === "enemy") {
      const ahead = DIRS[unit.dir];
      const blocked = !canTankEnter(unit, unit.row + ahead.row, unit.col + ahead.col);
      if (blocked || rand() < 0.28) unit.dir = chooseEnemyDir(unit);
      const next = DIRS[unit.dir];
      if (canTankEnter(unit, unit.row + next.row, unit.col + next.col)) {
        unit.nextRow = unit.row + next.row;
        unit.nextCol = unit.col + next.col;
        unit.progress = 0.0001;
      }
      return;
    }
    if (unit.queuedDir) {
      const dir = unit.queuedDir;
      unit.queuedDir = null;
      startMove(unit, dir);
    }
  }

  function canFace(row, col) {
    if (!inBounds(row, col)) return false;
    const tile = state.grid[row][col];
    if (tile === STEEL) return false;
    if (tile === BRICK || tile === BASE) return true;
    return tile === EMPTY;
  }

  function chooseEnemyDir(unit) {
    const target = nearestTarget(unit);
    const choices = Object.keys(DIRS).filter((dir) => {
      const step = DIRS[dir];
      return canFace(unit.row + step.row, unit.col + step.col);
    });
    if (!choices.length) return unit.dir;
    choices.sort((a, b) => directionScore(b, unit, target) - directionScore(a, unit, target));
    if (choices[0] && rand() < 0.7) return choices[0];
    return choices[Math.floor(rand() * choices.length)];
  }

  function nearestTarget(unit) {
    const players = state.players.filter((player) => player.alive);
    let best = { row: 12, col: 6 };
    let distance = Infinity;
    players.forEach((player) => {
      const gap = Math.abs(player.row - unit.row) + Math.abs(player.col - unit.col);
      if (gap < distance) {
        distance = gap;
        best = player;
      }
    });
    return best;
  }

  function directionScore(dir, unit, target) {
    const step = DIRS[dir];
    const row = unit.row + step.row;
    const col = unit.col + step.col;
    const closer = Math.abs(target.row - unit.row) + Math.abs(target.col - unit.col)
      - (Math.abs(target.row - row) + Math.abs(target.col - col));
    return closer * 3 + (dir === "down" ? 1 : 0) + (dir === unit.dir ? 0.5 : 0) - (dir === opposite(unit.dir) ? 1 : 0);
  }

  function advance(unit, dt) {
    let left = dt;
    while (unit.alive !== false && unit.progress > 0 && left > 0) {
      const need = (1 - unit.progress) / unit.speed;
      if (left + 1e-8 < need) {
        unit.progress += unit.speed * left;
        return;
      }
      left -= need;
      finishMove(unit);
    }
  }

  function hitPlayer(player) {
    if (player.invuln > 0) return;
    player.lives -= 1;
    player.alive = false;
    player.progress = 0;
    player.waiting = player.lives > 0;
    if (player.bullet) removeBullet(player.bullet);
    sound("hurt");
  }

  function hitEnemy(enemy, bullet) {
    state.enemies = state.enemies.filter((item) => item !== enemy);
    if (enemy.bullet) removeBullet(enemy.bullet);
    state.killed += 1;
    const shooter = state.players.find((player) => player.id === bullet.ownerId);
    if (shooter) shooter.score += 1;
    sound("kill");
  }

  function arriveBullet(bullet) {
    bullet.row = bullet.nextRow;
    bullet.col = bullet.nextCol;
    bullet.progress = 0;
    if (!inBounds(bullet.row, bullet.col)) {
      removeBullet(bullet);
      return;
    }
    const other = state.bullets.find((item) => item !== bullet && item.alive && item.row === bullet.row && item.col === bullet.col && item.progress <= 0);
    if (other) {
      removeBullet(bullet);
      removeBullet(other);
      return;
    }
    const tile = state.grid[bullet.row][bullet.col];
    if (tile === STEEL || tile === BRICK) {
      if (tile === BRICK) state.grid[bullet.row][bullet.col] = EMPTY;
      removeBullet(bullet);
      return;
    }
    if (tile === BASE) {
      removeBullet(bullet);
      finish("base");
      return;
    }
    const tank = tankOn(bullet.row, bullet.col, null);
    if (tank) {
      if (tank.team === bullet.team) {
        const step = DIRS[bullet.dir];
        bullet.nextRow = bullet.row + step.row;
        bullet.nextCol = bullet.col + step.col;
        bullet.progress = 0.0001;
        return;
      }
      removeBullet(bullet);
      if (tank.team === "player") hitPlayer(tank);
      else hitEnemy(tank, bullet);
      return;
    }
    const step = DIRS[bullet.dir];
    bullet.nextRow = bullet.row + step.row;
    bullet.nextCol = bullet.col + step.col;
    bullet.progress = 0.0001;
  }

  function livingPlayers() {
    return state.players.filter((player) => player.lives > 0);
  }

  function finish(kind) {
    if (state.phase === "over") return;
    state.phase = "over";
    if (kind === "win") {
      state.result = "100 辆敌方坦克已全部消灭";
      sound("win");
    } else if (kind === "base") {
      state.result = "基地被摧毁";
      sound("fail");
    } else if (state.mode === "double") {
      state.result = "两名玩家生命已用完";
      sound("fail");
    } else {
      state.result = "生命已用完";
      sound("fail");
    }
  }

  function checkOutcome() {
    if (state.phase !== "play") return;
    if (livingPlayers().length === 0) {
      finish("lives");
      return;
    }
    if (state.killed >= LEVEL_QUOTA && state.enemies.length === 0) {
      if (state.level >= LEVEL_COUNT) finish("win");
      else {
        state.phase = "transition";
        state.transition = 1.2;
        sound("next");
      }
    }
  }

  function drivePlayer(player, input) {
    if (!player || player.lives <= 0) return;
    if (player.waiting || !player.alive) return;
    const dir = ["up", "down", "left", "right"].find((name) => input && input[name]);
    if (dir) startMove(player, dir);
    else player.queuedDir = null;
    if (input && input.fire) fire(player);
  }

  function thinkEnemy(enemy, dt) {
    enemy.fireTimer += dt;
    if (enemy.fireTimer >= enemy.fire && !enemy.bullet) {
      enemy.fireTimer = 0;
      fire(enemy);
    }
    if (enemy.progress <= 0) {
      const step = DIRS[enemy.dir];
      if (!canTankEnter(enemy, enemy.row + step.row, enemy.col + step.col) || rand() < 0.2) {
        enemy.dir = chooseEnemyDir(enemy);
      }
      const next = DIRS[enemy.dir];
      if (canTankEnter(enemy, enemy.row + next.row, enemy.col + next.col)) {
        enemy.nextRow = enemy.row + next.row;
        enemy.nextCol = enemy.col + next.col;
        enemy.progress = 0.0001;
      }
    }
  }

  function respawn(player) {
    if (!player.waiting) return;
    if (!canTankEnter(null, player.spawn.row, player.spawn.col)) return;
    player.row = player.spawn.row;
    player.col = player.spawn.col;
    player.nextRow = player.spawn.row;
    player.nextCol = player.spawn.col;
    player.progress = 0;
    player.dir = "up";
    player.alive = true;
    player.waiting = false;
    player.invuln = SPAWN_SHIELD;
  }

  function update(dt, input) {
    const step = Math.min(dt, 0.05);
    if (state.phase === "transition") {
      state.transition -= step;
      if (state.transition <= 0) {
        loadLevel(state.level);
        state.phase = "play";
      }
      return;
    }
    if (state.phase !== "play") return;
    state.players.forEach((player) => {
      if (player.invuln > 0) player.invuln -= step;
      drivePlayer(player, input && input[player.id]);
      if (player.alive) advance(player, step);
    });
    state.enemies.slice().forEach((enemy) => {
      if (!state.enemies.includes(enemy)) return;
      thinkEnemy(enemy, step);
      advance(enemy, step);
    });
    state.bullets.slice().forEach((bullet) => {
      if (!bullet.alive || state.phase !== "play") return;
      let left = step;
      while (bullet.alive && state.phase === "play" && left > 0) {
        const need = (1 - bullet.progress) / bullet.speed;
        if (left + 1e-8 < need) {
          bullet.progress += bullet.speed * left;
          return;
        }
        left -= need;
        arriveBullet(bullet);
      }
    });
    if (state.phase !== "play") return;
    state.players.forEach(respawn);
    refill();
    checkOutcome();
  }

  function start(mode) {
    state.phase = "play";
    state.mode = mode === "double" ? "double" : "single";
    state.result = "";
    state.nextId = 1;
    state.players = [makePlayer("p1")];
    if (state.mode === "double") state.players.push(makePlayer("p2"));
    loadLevel(0);
    state.phase = "play";
    sound("start");
  }

  function snapshot() {
    return {
      phase: state.phase,
      mode: state.mode,
      level: state.level,
      result: state.result,
      killed: state.killed,
      spawned: state.spawned,
      remaining: LEVEL_QUOTA - state.killed,
      enemies: state.enemies.map((enemy) => ({
        id: enemy.id,
        row: enemy.row,
        col: enemy.col,
        nextRow: enemy.nextRow,
        nextCol: enemy.nextCol,
        progress: enemy.progress,
        dir: enemy.dir,
        invuln: 0,
      })),
      grid: state.grid,
      players: state.players.map((player) => ({
        id: player.id,
        row: player.row,
        col: player.col,
        nextRow: player.nextRow,
        nextCol: player.nextCol,
        progress: player.progress,
        dir: player.dir,
        lives: player.lives,
        score: player.score,
        alive: player.alive,
        waiting: player.waiting,
        invuln: player.invuln,
      })),
      bullets: state.bullets.filter((bullet) => bullet.alive).map((bullet) => ({
        row: bullet.row,
        col: bullet.col,
        nextRow: bullet.nextRow,
        nextCol: bullet.nextCol,
        progress: bullet.progress,
        dir: bullet.dir,
        team: bullet.team,
      })),
    };
  }

  return { update: update, start: start, snapshot: snapshot };
}

export { DIRS, LEVEL_QUOTA };
