import Phaser from 'phaser';
import { AGENT_DEFS } from '../config/agents.js';
import {
  BOSS_ROOM,
  CAFETERIA,
  DECORATIONS,
  MAP_COLS,
  MAP_ROWS,
  TILE_SIZE,
  buildWalkableGrid,
  tileToWorld,
} from '../config/officeMap.js';
import { AgentSprite, AgentStates } from './AgentSprite.js';
import { PathManager } from './PathManager.js';
import { SpriteFactory } from './SpriteFactory.js';

const ARCHIVE_SPINE_COLORS = [
  0xc94c4c, 0x3b7a9e, 0x4c9e64, 0xd9a441,
  0x7d4c9e, 0xc97b4c, 0x2e86ab, 0xb83b5e,
  0x5b8c3b, 0x3b4cca, 0xd97724, 0x0f8b8d,
];

export class OfficeScene extends Phaser.Scene {
  constructor(callbacks = {}) {
    super({ key: 'OfficeScene' });
    this.callbacks = callbacks;
    this.speedMultiplier = 1;
    this.lazyBoss = false;
    this.characterTheme = 'office';
    this.agents = new Map();
    this.stationDesks = new Map();
    this.stationWorkSprites = new Map();
    this.stationLabels = new Map();
    this.pathManager = null;

    this.deskBook = null;
    this.pendingDeskBook = null;
    this.pendingDeskBookCallback = null;
    this.pendingBossQuestion = null;
    this.archivedBooks = [];

    this.bookSprite = null;
    this.bookHintBadge = null;
    this.bookshelfSpinesGfx = null;
    this.readyQueue = [];
    this.isReady = false;
  }

  preload() {
    for (const theme of ['office', 'heroes']) {
      for (const def of AGENT_DEFS) {
        this.load.spritesheet(`char-${theme}-${def.id}`, `/sprites/${theme}/${def.id}_sheet.png`, {
          frameWidth: 64,
          frameHeight: 64,
        });
        this.load.spritesheet(`work-${theme}-${def.id}`, `/sprites/${theme}/${def.id}_work.png`, {
          frameWidth: 96,
          frameHeight: 72,
        });
        this.load.image(`desk-${theme}-${def.id}`, `/sprites/${theme}/${def.id}_desk.png`);
      }
    }
  }

  create() {
    SpriteFactory.generateAll(this);
    this._registerThemeCharacterAnimations();

    const walkableGrid = buildWalkableGrid();
    this.pathManager = new PathManager(walkableGrid);

    this._renderFloorAndWalls();
    this._renderBookshelf();
    this._renderReviewDesk();
    this._renderCafeteria();
    this._renderStations();
    this._renderDecorations();
    this._spawnAgents();

    this.isReady = true;

    // Executa chamadas recebidas antes da cena terminar de inicializar
    while (this.readyQueue.length > 0) {
      const fn = this.readyQueue.shift();
      fn();
    }
  }

  _registerThemeCharacterAnimations() {
    const walkAnims = [
      { name: 'walk-down', start: 0, end: 3, rate: 8 },
      { name: 'walk-up', start: 4, end: 7, rate: 8 },
      { name: 'walk-right', start: 8, end: 11, rate: 8 },
      { name: 'walk-left', start: 12, end: 15, rate: 8 },
    ];

    for (const theme of ['office', 'heroes']) {
      for (const def of AGENT_DEFS) {
        const texKey = `char-${theme}-${def.id}`;
        if (this.textures.exists(texKey)) {
          for (const a of walkAnims) {
            const animKey = `${theme}-${def.id}-${a.name}`;
            if (!this.anims.exists(animKey)) {
              this.anims.create({
                key: animKey,
                frames: this.anims.generateFrameNumbers(texKey, {
                  start: a.start,
                  end: a.end,
                }),
                frameRate: a.rate,
                repeat: -1,
              });
            }
          }
        }

        const workTexKey = `work-${theme}-${def.id}`;
        const workAnimKey = `${theme}-${def.id}-working`;
        if (this.textures.exists(workTexKey) && !this.anims.exists(workAnimKey)) {
          this.anims.create({
            key: workAnimKey,
            frames: this.anims.generateFrameNumbers(workTexKey, { start: 0, end: 2 }),
            frameRate: 2.2,
            yoyo: true,
            repeat: -1,
          });
        }
      }
    }
  }

  update(_time, delta) {
    if (!this.isReady) return;
    const clampedDelta = Math.min(delta, 100);
    for (const agent of this.agents.values()) {
      agent.update(clampedDelta, this.speedMultiplier);
    }

    // Sincroniza a exibição do livro na mesa somente quando TODOS os agentes terminaram e estão ociosos em suas mesas
    if (this.pendingDeskBook && this.areAllAgentsFinishedAndIdle()) {
      const book = this.pendingDeskBook;
      const cb = this.pendingDeskBookCallback;
      this.pendingDeskBook = null;
      this.pendingDeskBookCallback = null;
      this._applyDeskBookVisual(book);
      cb?.(book);
    }
  }

  setLazyBoss(enabled) {
    this.lazyBoss = Boolean(enabled);
  }

  setCharacterTheme(theme) {
    const normalized = theme === 'heroes' ? 'heroes' : 'office';
    this.characterTheme = normalized;
    if (!this.isReady) {
      this.readyQueue.push(() => this.setCharacterTheme(normalized));
      return;
    }
    for (const agent of this.agents.values()) {
      agent.setTheme(normalized);
    }
    for (const def of AGENT_DEFS) {
      const deskImg = this.stationDesks.get(def.id);
      if (deskImg && this.textures.exists(`desk-${normalized}-${def.id}`)) {
        deskImg.setTexture(`desk-${normalized}-${def.id}`);
      }
      const labelObj = this.stationLabels.get(def.id);
      if (labelObj) {
        labelObj.setText(normalized === 'heroes' ? def.heroName : def.shortLabel);
      }
    }
  }

  areAllAgentsFinishedAndIdle() {
    for (const agent of this.agents.values()) {
      if (
        agent.state !== AgentStates.IDLE_AT_DESK ||
        agent.activeTask !== null ||
        agent.taskQueue.length > 0 ||
        agent.isBusyWithVisitor() ||
        agent.pendingBossWave
      ) {
        return false;
      }
    }
    return true;
  }

  getAgent(agentId) {
    return this.agents.get(agentId) || null;
  }

  /**
   * Retorna true se algum agente está esperando (WAITING_AT_DESK) na mesa de targetId.
   */
  hasWaitingVisitorsFor(targetId) {
    for (const agent of this.agents.values()) {
      if (
        agent.id !== targetId &&
        agent.state === AgentStates.WAITING_AT_DESK &&
        agent.activeTask?.type === 'TALK' &&
        agent.activeTask.targetId === targetId
      ) {
        return true;
      }
    }
    return false;
  }

  /**
   * Retorna true se algum agente está conversando, esperando ou caminhando até a mesa de targetId.
   */
  hasPendingVisitorsFor(targetId) {
    for (const agent of this.agents.values()) {
      if (agent.id !== targetId && agent.isTargetingAgent(targetId)) {
        return true;
      }
    }
    return false;
  }

  setSpeedMultiplier(speed) {
    const val = Number(speed);
    if (Number.isFinite(val) && val > 0) {
      this.speedMultiplier = val;
    }
  }

  applySnapshot(snapshot) {
    if (!this.isReady) {
      this.readyQueue.push(() => this.applySnapshot(snapshot));
      return;
    }

    this.pendingBossQuestion = snapshot?.pendingQuestion || null;
    const agentsData = snapshot?.agents || {};
    for (const [id, agent] of this.agents.entries()) {
      const info = agentsData[id];
      const state = info?.state || AgentStates.IDLE_AT_DESK;
      if (id === 'boss' && (snapshot?.pendingQuestion || state === AgentStates.WAVING_FOR_USER)) {
        agent.snapToWave();
      } else {
        agent.snapToDesk(state);
      }
    }

    this.setDeskBook(snapshot?.deskBook || null, { immediate: true });
    this.setArchivedBooks(snapshot?.archivedBooks || []);
    if (snapshot?.coffeeBreak?.active) {
      this.startCoffeeBreak();
    }
  }

  pickRandomCafeSpot() {
    const spots = CAFETERIA.spots;
    return spots[Math.floor(Math.random() * spots.length)];
  }

  startCoffeeBreak() {
    if (!this.isReady) {
      this.readyQueue.push(() => this.startCoffeeBreak());
      return;
    }
    const shuffled = [...CAFETERIA.spots].sort(() => Math.random() - 0.5);
    let idx = 0;
    for (const agent of this.agents.values()) {
      const spot = shuffled[idx % shuffled.length];
      idx += 1;
      agent.startCoffeeBreak(spot);
    }
  }

  endCoffeeBreak() {
    if (!this.isReady) {
      this.readyQueue.push(() => this.endCoffeeBreak());
      return;
    }
    for (const agent of this.agents.values()) {
      agent.endCoffeeBreak();
    }
  }

  handleAgentState(payload) {
    if (!this.isReady) {
      this.readyQueue.push(() => this.handleAgentState(payload));
      return;
    }
    const agent = this.agents.get(payload.agentId);
    if (!agent) return;
    agent.setDesiredDeskState(payload.state, payload.task || '');
  }

  handleAgentThought(payload) {
    if (!this.isReady) {
      this.readyQueue.push(() => this.handleAgentThought(payload));
      return;
    }
    const agent = this.agents.get(payload.agentId);
    if (!agent) return;
    agent.setLiveThought(payload.thought || '');
  }

  handleAgentMessage(payload) {
    if (!this.isReady) {
      this.readyQueue.push(() => this.handleAgentMessage(payload));
      return;
    }
    const sender = this.agents.get(payload.from);
    if (!sender) return;
    const summary = payload.summary || payload.fullText || '';
    const fullText = payload.fullText || summary;

    // Modo Chefe Preguiçoso: o Chefe não sai da mesa, grita o nome do agente em balão de grito e o agente vai até a sala dele
    if (this.lazyBoss && payload.from === 'boss' && payload.to && payload.to !== 'boss') {
      const target = this.agents.get(payload.to);
      if (target) {
        sender.shoutForAgent(target.def.firstName || target.def.name, target.id);
        target.enqueueSummonedByBoss(summary, fullText);
        return;
      }
    }

    sender.enqueueMessage(payload.to, summary, fullText);
  }

  handleBossAskUser(questionObj, onStartWaving = null) {
    if (!this.isReady) {
      this.readyQueue.push(() => this.handleBossAskUser(questionObj, onStartWaving));
      return;
    }
    this.pendingBossQuestion = questionObj || null;
    const boss = this.agents.get('boss');
    if (boss) {
      boss.requestWaveForUser(onStartWaving);
    }
  }

  handleBossQuestionResolved() {
    if (!this.isReady) {
      this.readyQueue.push(() => this.handleBossQuestionResolved());
      return;
    }
    this.pendingBossQuestion = null;
    const boss = this.agents.get('boss');
    if (boss) {
      boss.stopWavingForUser();
    }
  }

  setDeskBook(book, { immediate = false, onReady = null } = {}) {
    if (!this.isReady) {
      this.readyQueue.push(() => this.setDeskBook(book, { immediate, onReady }));
      return;
    }
    if (!book || immediate) {
      this.pendingDeskBook = null;
      this.pendingDeskBookCallback = null;
      this._applyDeskBookVisual(book || null);
      if (book) onReady?.(book);
      return;
    }

    // Garante que todos os agentes encerrarão em IDLE_AT_DESK assim que terminarem as filas pendentes
    for (const agent of this.agents.values()) {
      agent.desiredDeskState = AgentStates.IDLE_AT_DESK;
      if (agent.state === AgentStates.WORKING_AT_DESK) {
        agent._applyDeskState();
      }
    }

    if (this.areAllAgentsFinishedAndIdle()) {
      this.pendingDeskBook = null;
      this.pendingDeskBookCallback = null;
      this._applyDeskBookVisual(book);
      onReady?.(book);
    } else {
      this.pendingDeskBook = book;
      this.pendingDeskBookCallback = onReady;
    }
  }

  _applyDeskBookVisual(book) {
    this.deskBook = book || null;
    const hasBook = Boolean(this.deskBook);
    if (this.bookSprite) {
      this.bookSprite.setVisible(hasBook);
      if (hasBook) {
        this.bookSprite.play('book-glow-anim', true);
      } else {
        this.bookSprite.stop();
      }
    }
    if (this.bookHintBadge) {
      this.bookHintBadge.setVisible(hasBook);
    }
  }

  setArchivedBooks(books) {
    if (!this.isReady) {
      this.readyQueue.push(() => this.setArchivedBooks(books));
      return;
    }
    this.archivedBooks = Array.isArray(books) ? books : [];
    this._redrawBookshelfSpines();
  }

  _renderFloorAndWalls() {
    const doorSet = new Set(BOSS_ROOM.doorTiles.map((t) => `${t.x},${t.y}`));

    for (let y = 0; y < MAP_ROWS; y++) {
      for (let x = 0; x < MAP_COLS; x++) {
        const px = x * TILE_SIZE;
        const py = y * TILE_SIZE;

        // Paredes externas
        if (y === 0 || y === MAP_ROWS - 1 || x === 0 || x === MAP_COLS - 1) {
          this.add.image(px, py, 'wall-top').setOrigin(0, 0).setDepth(y === MAP_ROWS - 1 ? 7000 : 1);
          continue;
        }

        // Fachada da parede norte (y = 1)
        if (y === 1) {
          this.add.image(px, py, 'wall-front').setOrigin(0, 0).setDepth(2);
          continue;
        }

        // Parede divisória da Sala do Chefe (y = 6, x = 1..13) e parede leste (x = 13, y = 2..6)
        if ((y === 6 && x >= 1 && x <= 13) || (x === 13 && y >= 2 && y <= 6)) {
          if (doorSet.has(`${x},${y}`)) {
            this.add.image(px, py, 'floor-doorway').setOrigin(0, 0).setDepth(1);
          } else {
            const tex = y === 6 ? 'wall-divider' : 'wall-top';
            this.add.image(px, py, tex).setOrigin(0, 0).setDepth(py + 28);
          }
          continue;
        }

        // Sala do Chefe (tapete vermelho no centro, madeira escura nas bordas)
        if (
          x >= BOSS_ROOM.xMin &&
          x <= BOSS_ROOM.xMax &&
          y >= BOSS_ROOM.yMin &&
          y <= BOSS_ROOM.yMax
        ) {
          const isCarpet = x >= 2 && x <= 11 && y >= 2 && y <= 5;
          this.add
            .image(px, py, isCarpet ? 'floor-carpet' : 'floor-boss-wood')
            .setOrigin(0, 0)
            .setDepth(0);
          continue;
        }

        // Área da Cafeteria (canto superior direito: piso quadriculado acolhedor)
        if (
          x >= CAFETERIA.xMin &&
          x <= CAFETERIA.xMax &&
          y >= CAFETERIA.yMin &&
          y <= CAFETERIA.yMax
        ) {
          const checker = (x + y) % 2;
          this.add.image(px, py, `floor-cafe-${checker}`).setOrigin(0, 0).setDepth(0);
          continue;
        }

        // Piso padrão de tábuas de madeira do Salão da Redação
        const variant = (x + y) % 2;
        this.add.image(px, py, `floor-wood-${variant}`).setOrigin(0, 0).setDepth(0);
      }
    }

    // Borda dourada ao redor do tapete da Sala do Chefe
    const rugGfx = this.add.graphics().setDepth(1);
    rugGfx.lineStyle(2, 0xd4a24c, 0.95);
    rugGfx.strokeRect(2 * TILE_SIZE + 2, 2 * TILE_SIZE + 2, 10 * TILE_SIZE - 4, 4 * TILE_SIZE - 4);

    // Placa discreta da Sala do Chefe
    this.add
      .text(7 * TILE_SIZE, 6 * TILE_SIZE + 22, 'SALA DO CHEFE', {
        fontFamily: 'Trebuchet MS, sans-serif',
        fontSize: '10px',
        fontStyle: 'bold',
        color: '#f4c542',
        backgroundColor: '#24160e',
        padding: { x: 5, y: 1 },
      })
      .setOrigin(0.5, 0.5)
      .setDepth(7500);
  }

  _renderBookshelf() {
    const { tileX, tileY } = BOSS_ROOM.bookshelf;
    const x = tileX * TILE_SIZE;
    const y = tileY * TILE_SIZE - 10;

    const shelf = this.add.image(x, y, 'bookshelf-empty').setOrigin(0, 0).setDepth(10);
    shelf.setInteractive({ useHandCursor: true });
    shelf.on('pointerover', () => shelf.setTint(0xfff1cc));
    shelf.on('pointerout', () => shelf.clearTint());
    shelf.on('pointerdown', () => {
      this.callbacks.onBookshelfClick?.();
    });

    this.bookshelfOrigin = { x, y };
    this.bookshelfSpinesGfx = this.add.graphics().setDepth(11);

    this.add
      .text(x + 48, y + 48, 'Arquivo', {
        fontFamily: 'Trebuchet MS, sans-serif',
        fontSize: '10px',
        fontStyle: 'bold',
        color: '#f6e7c1',
        backgroundColor: 'rgba(24, 16, 12, 0.8)',
        padding: { x: 4, y: 1 },
      })
      .setOrigin(0.5, 0)
      .setDepth(12);
  }

  _redrawBookshelfSpines() {
    if (!this.bookshelfSpinesGfx || !this.bookshelfOrigin) return;
    const gfx = this.bookshelfSpinesGfx;
    gfx.clear();

    const { x, y } = this.bookshelfOrigin;
    const count = Math.min(this.archivedBooks.length, 39); // até 13 livros x 3 prateleiras

    for (let i = 0; i < count; i++) {
      const row = Math.floor(i / 13);
      const col = i % 13;
      const bx = x + 9 + col * 6;
      const by = y + 8 + row * 12;
      const h = 7 + (i % 2);
      const color = ARCHIVE_SPINE_COLORS[i % ARCHIVE_SPINE_COLORS.length];

      gfx.fillStyle(color, 1);
      gfx.fillRect(bx, by + (9 - h), 5, h);
      // Detalhe dourado na lombada
      gfx.fillStyle(0xf6e7c1, 0.8);
      gfx.fillRect(bx + 1, by + (9 - h) + 2, 3, 1);
    }
  }

  _renderReviewDesk() {
    const { tileX, tileY } = BOSS_ROOM.reviewDesk;
    const deskX = tileX * TILE_SIZE;
    const deskY = tileY * TILE_SIZE;

    const desk = this.add
      .image(deskX, deskY, 'desk-review')
      .setOrigin(0, 0)
      .setDepth(deskY + 26);

    desk.setInteractive({ useHandCursor: true });
    desk.on('pointerdown', () => {
      if (this.deskBook) {
        this.callbacks.onBookClick?.(this.deskBook);
      }
    });

    // Rótulo discreto
    this.add
      .text(deskX + 32, deskY + 34, 'Entrega', {
        fontFamily: 'Trebuchet MS, sans-serif',
        fontSize: '10px',
        fontStyle: 'bold',
        color: '#d8f3dc',
        backgroundColor: 'rgba(18, 38, 28, 0.82)',
        padding: { x: 4, y: 1 },
      })
      .setOrigin(0.5, 0)
      .setDepth(deskY + 30);

    // Sprite do livro brilhante sobre a Mesa de Entrega
    this.bookSprite = this.add
      .sprite(deskX + 32, deskY + 10, 'book-glow', 0)
      .setDepth(deskY + 32)
      .setVisible(false);

    this.bookSprite.setInteractive({ useHandCursor: true });
    this.bookSprite.on('pointerover', () => this.bookSprite.setScale(1.12));
    this.bookSprite.on('pointerout', () => this.bookSprite.setScale(1));
    this.bookSprite.on('pointerdown', () => {
      if (this.deskBook) {
        this.callbacks.onBookClick?.(this.deskBook);
      }
    });

    this.bookHintBadge = this.add
      .text(deskX + 32, deskY - 12, 'LIVRO PRONTO!', {
        fontFamily: 'Trebuchet MS, sans-serif',
        fontSize: '9px',
        fontStyle: 'bold',
        color: '#1b1408',
        backgroundColor: '#f4c542',
        padding: { x: 4, y: 1 },
      })
      .setOrigin(0.5, 0.5)
      .setDepth(8400)
      .setVisible(false);
  }

  _renderCafeteria() {
    const { tileX, tileY } = CAFETERIA.counter;
    const cx = tileX * TILE_SIZE;
    const cy = tileY * TILE_SIZE;
    this.add.image(cx, cy, 'coffee-counter').setOrigin(0, 0).setDepth(cy + 26);

    // Placa da Cafeteria
    this.add
      .text((CAFETERIA.xMin + CAFETERIA.xMax + 1) * (TILE_SIZE / 2), 2 * TILE_SIZE - 8, '☕ CAFETERIA', {
        fontFamily: 'Trebuchet MS, sans-serif',
        fontSize: '10px',
        fontStyle: 'bold',
        color: '#ffe8a3',
        backgroundColor: '#3b2113',
        padding: { x: 6, y: 1 },
      })
      .setOrigin(0.5, 0.5)
      .setDepth(7500);
  }

  _renderStations() {
    for (const def of AGENT_DEFS) {
      const deskX = def.deskFurnitureTile.x * TILE_SIZE;
      const deskY = def.deskFurnitureTile.y * TILE_SIZE;
      const stationCenterX = deskX + 32;
      const stationBottomY = deskY + 32;

      // Mesa vazia fiel à folha de estilo (exibida quando o agente levanta e sai da mesa)
      const emptyDeskKey = `desk-${this.characterTheme}-${def.id}`;
      const deskImg = this.add
        .image(stationCenterX, stationBottomY, emptyDeskKey)
        .setOrigin(0.5, 0.92)
        .setScale(0.86)
        .setDepth(deskY + 26)
        .setVisible(false);

      // Sprite de personagem trabalhando na mesa (3 quadros exatos da folha working)
      const workKey = `work-${this.characterTheme}-${def.id}`;
      const workSprite = this.add
        .sprite(stationCenterX, stationBottomY, workKey, 0)
        .setOrigin(0.5, 0.92)
        .setScale(0.86)
        .setDepth(deskY + 27)
        .setVisible(true);

      if (def.isBoss) {
        deskImg.setInteractive({ useHandCursor: true });
        deskImg.on('pointerdown', () => this.callbacks.onBossClick?.());
        workSprite.setInteractive({ useHandCursor: true });
        workSprite.on('pointerdown', () => this.callbacks.onBossClick?.());
      } else {
        workSprite.setInteractive({ useHandCursor: true });
      }

      this.stationDesks.set(def.id, deskImg);
      this.stationWorkSprites.set(def.id, workSprite);

      // Rótulo discreto do papel do agente (atualiza ao trocar temática)
      const labelObj = this.add
        .text(deskX + 32, deskY + 33, def.shortLabel, {
          fontFamily: 'Trebuchet MS, sans-serif',
          fontSize: '10px',
          fontStyle: 'bold',
          color: def.isBoss ? '#ffe699' : '#f5ecd4',
          backgroundColor: 'rgba(20, 14, 10, 0.78)',
          padding: { x: 5, y: 1 },
        })
        .setOrigin(0.5, 0)
        .setDepth(deskY + 30);
      this.stationLabels.set(def.id, labelObj);
    }
  }

  _renderDecorations() {
    for (const dec of DECORATIONS) {
      const px = dec.x * TILE_SIZE;
      const py = dec.y * TILE_SIZE;
      if (dec.type === 'bookshelf-decor') {
        this.add.image(px, py - 10, 'bookshelf-decor').setOrigin(0, 0).setDepth(10);
      } else {
        this.add.image(px, py, dec.type).setOrigin(0, 0).setDepth(py + 24);
      }
    }
  }

  _spawnAgents() {
    for (const def of AGENT_DEFS) {
      const deskImg = this.stationDesks.get(def.id);
      const workSprite = this.stationWorkSprites.get(def.id);
      const agent = new AgentSprite(this, def, this.pathManager, this.characterTheme, {
        deskImg,
        workSprite,
      });
      if (def.isBoss) {
        agent.sprite.on('pointerdown', () => {
          this.callbacks.onBossClick?.();
        });
      }
      this.agents.set(def.id, agent);
    }
  }
}
