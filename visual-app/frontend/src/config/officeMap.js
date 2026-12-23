import { AGENT_DEFS } from './agents.js';

export const TILE_SIZE = 32;
export const MAP_COLS = 28;
export const MAP_ROWS = 21;
export const MAP_WIDTH = MAP_COLS * TILE_SIZE;   // 896 px
export const MAP_HEIGHT = MAP_ROWS * TILE_SIZE; // 672 px

/**
 * Áreas especiais da sala privativa do Chefe.
 */
export const BOSS_ROOM = {
  xMin: 1,
  xMax: 12,
  yMin: 2,
  yMax: 5,
  doorTiles: [
    { x: 6, y: 6 },
    { x: 7, y: 6 },
  ],
  bookshelf: {
    tileX: 2,
    tileY: 1,
    widthTiles: 3, // ocupa (2,1), (3,1), (4,1) na parede norte
  },
  reviewDesk: {
    tileX: 10,
    tileY: 3,
    widthTiles: 2, // ocupa (10,3) e (11,3)
  },
};

/**
 * Área da Cafeteria (canto superior direito) para pausas de cota (RESOURCE_EXHAUSTED).
 */
export const CAFETERIA = {
  xMin: 14,
  xMax: 26,
  yMin: 2,
  yMax: 5,
  counter: {
    tileX: 18,
    tileY: 2,
    widthTiles: 3, // ocupa (18,2), (19,2), (20,2)
  },
  spots: [
    { x: 15, y: 2 },
    { x: 16, y: 2 },
    { x: 17, y: 2 },
    { x: 21, y: 2 },
    { x: 22, y: 2 },
    { x: 24, y: 2 },
    { x: 15, y: 3 },
    { x: 17, y: 3 },
    { x: 18, y: 3 },
    { x: 19, y: 3 },
    { x: 20, y: 3 },
    { x: 21, y: 3 },
    { x: 24, y: 3 },
    { x: 15, y: 4 },
    { x: 17, y: 4 },
    { x: 18, y: 4 },
    { x: 19, y: 4 },
    { x: 20, y: 4 },
    { x: 22, y: 4 },
    { x: 23, y: 4 },
    { x: 24, y: 4 },
    { x: 16, y: 5 },
    { x: 18, y: 5 },
    { x: 20, y: 5 },
    { x: 22, y: 5 },
    { x: 24, y: 5 },
  ],
};

/**
 * Decorações estáticas (plantas, luminárias, estante decorativa do lounge).
 * Cada entrada indica se bloqueia caminhada.
 */
export const DECORATIONS = [
  // Sala do Chefe
  { type: 'plant', x: 1, y: 2, blocking: true },
  { type: 'lamp', x: 12, y: 2, blocking: true },
  { type: 'plant', x: 1, y: 5, blocking: true },
  { type: 'plant', x: 12, y: 5, blocking: true },

  // Cafeteria (canto superior direito: colunas 14..26, linhas 2..5)
  { type: 'bookshelf-decor', x: 15, y: 1, blocking: false },
  { type: 'bookshelf-decor', x: 23, y: 1, blocking: false },
  { type: 'plant', x: 14, y: 2, blocking: true },
  { type: 'plant', x: 26, y: 2, blocking: true },
  { type: 'coffee-table', x: 16, y: 4, blocking: true },
  { type: 'coffee-table', x: 22, y: 3, blocking: true },
  { type: 'lamp', x: 25, y: 3, blocking: true },

  // Cantos do Salão da Redação
  { type: 'plant', x: 1, y: 7, blocking: true },
  { type: 'plant', x: 26, y: 7, blocking: true },
  { type: 'lamp', x: 1, y: 19, blocking: true },
  { type: 'lamp', x: 26, y: 19, blocking: true },
];

/**
 * Constrói a grade de caminhabilidade para o EasyStar.js.
 * 0 = caminhável, 1 = bloqueado.
 */
export function buildWalkableGrid() {
  const grid = Array.from({ length: MAP_ROWS }, () => Array(MAP_COLS).fill(0));

  // Paredes externas: norte (y=0, y=1), sul (y=MAP_ROWS-1), oeste (x=0), leste (x=MAP_COLS-1)
  for (let x = 0; x < MAP_COLS; x++) {
    grid[0][x] = 1;
    grid[1][x] = 1;
    grid[MAP_ROWS - 1][x] = 1;
  }
  for (let y = 0; y < MAP_ROWS; y++) {
    grid[y][0] = 1;
    grid[y][MAP_COLS - 1] = 1;
  }

  // Parede divisória da Sala do Chefe (parede sul em y=6, x=1..13; parede leste em x=13, y=2..6)
  for (let x = 1; x <= 13; x++) {
    grid[6][x] = 1;
  }
  for (let y = 2; y <= 6; y++) {
    grid[y][13] = 1;
  }

  // Porta aberta da Sala do Chefe
  for (const door of BOSS_ROOM.doorTiles) {
    grid[door.y][door.x] = 0;
  }

  // Mesa de Entrega (Review Desk) na Sala do Chefe (2 tiles de largura)
  grid[BOSS_ROOM.reviewDesk.tileY][BOSS_ROOM.reviewDesk.tileX] = 1;
  grid[BOSS_ROOM.reviewDesk.tileY][BOSS_ROOM.reviewDesk.tileX + 1] = 1;

  // Balcão da Cafeteria (3 tiles de largura)
  for (let i = 0; i < CAFETERIA.counter.widthTiles; i++) {
    grid[CAFETERIA.counter.tileY][CAFETERIA.counter.tileX + i] = 1;
  }

  // Mesas de todos os 10 agentes (cada mesa ocupa 2 tiles de largura)
  for (const agent of AGENT_DEFS) {
    const { x, y } = agent.deskFurnitureTile;
    grid[y][x] = 1;
    grid[y][x + 1] = 1;
  }

  // Decorações bloqueantes
  for (const dec of DECORATIONS) {
    if (dec.blocking && dec.y >= 0 && dec.y < MAP_ROWS && dec.x >= 0 && dec.x < MAP_COLS) {
      grid[dec.y][dec.x] = 1;
    }
  }

  // Garantir explicitamente que deskTile, visitTile e waveTile sejam sempre caminháveis
  for (const agent of AGENT_DEFS) {
    grid[agent.deskTile.y][agent.deskTile.x] = 0;
    grid[agent.visitTile.y][agent.visitTile.x] = 0;
    if (agent.waveTile) {
      grid[agent.waveTile.y][agent.waveTile.x] = 0;
    }
  }

  return grid;
}

/**
 * Converte coordenadas de tile (x, y) para o centro em pixels.
 */
export function tileToWorld(tileX, tileY) {
  return {
    x: tileX * TILE_SIZE + TILE_SIZE / 2,
    y: tileY * TILE_SIZE + TILE_SIZE / 2,
  };
}

/**
 * Converte coordenadas em pixels para o tile correspondente.
 */
export function worldToTile(worldX, worldY) {
  return {
    x: Math.max(0, Math.min(MAP_COLS - 1, Math.floor(worldX / TILE_SIZE))),
    y: Math.max(0, Math.min(MAP_ROWS - 1, Math.floor(worldY / TILE_SIZE))),
  };
}
