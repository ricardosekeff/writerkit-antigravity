import { MAP_HEIGHT, MAP_WIDTH, tileToWorld, worldToTile } from '../config/officeMap.js';
import { stripMarkdownForBubble } from '../ui/markdown.js';

export const AgentStates = {
  IDLE_AT_DESK: 'IDLE_AT_DESK',
  WORKING_AT_DESK: 'WORKING_AT_DESK',
  WALKING_TO_AGENT: 'WALKING_TO_AGENT',
  WAITING_AT_DESK: 'WAITING_AT_DESK',
  CONVERSING: 'CONVERSING',
  RETURNING_TO_DESK: 'RETURNING_TO_DESK',
  WAVING_FOR_USER: 'WAVING_FOR_USER',
  COFFEE_BREAK: 'COFFEE_BREAK',
};

const BASE_WALK_SPEED = 110; // px/s no multiplicador 1x
const SPRITE_BASE_SCALE = 1.38; // 43px úteis * 1.38 ~= 59px (mesma proporção do personagem sentado trabalhando)

export class AgentSprite {
  constructor(scene, def, pathManager, theme = 'office', station = {}) {
    this.scene = scene;
    this.def = def;
    this.id = def.id;
    this.pathManager = pathManager;
    this.theme = theme;
    this.deskImg = station.deskImg || null;
    this.workSprite = station.workSprite || null;

    this.state = AgentStates.IDLE_AT_DESK;
    this.desiredDeskState = AgentStates.IDLE_AT_DESK;
    this.currentTaskText = '';
    this.currentThought = '';

    // Fila de tarefas (mensagens ou retorno/aceno)
    this.taskQueue = [];
    this.activeTask = null;

    // Caminho A* atual
    this.path = [];
    this.pathIndex = 0;
    this.onPathComplete = null;

    // Timers internos (acumulados com delta * speedMultiplier)
    this.converseElapsedMs = 0;
    this.converseDurationMs = 3000;
    this.shoutElapsedMs = 0;
    this.shoutDurationMs = 0;
    this.animClockMs = 0;
    this.isSpeechHovered = false;

    // Sincronização de atendimento na mesa, aceno do Chefe e pausa na Cafeteria
    this.activeVisitorId = null;
    this.pendingBossWave = false;
    this.pendingBossWaveCallback = null;
    this.inCoffeeBreak = false;
    this.cafeWanderElapsedMs = 0;
    this.cafeWanderIntervalMs = 2400;

    // Posição inicial na cadeira (deskTile) — totalmente imóvel quando sem trabalho
    const startPos = tileToWorld(def.deskTile.x, def.deskTile.y);
    this.baseX = startPos.x;
    this.baseY = startPos.y;

    // Sombra suave no chão sob os pés (visível apenas quando em pé/andando)
    this.shadow = scene.add.ellipse(startPos.x, startPos.y + 4, 30, 10, 0x090c14, 0.34);
    this.shadow.setDepth(startPos.y - 1);
    this.shadow.setVisible(false);

    const texKey = this._resolveTextureKey(theme);
    this.sprite = scene.add.sprite(startPos.x, startPos.y, texKey, 0);
    this.sprite.setOrigin(0.5, 0.84);
    this.sprite.setScale(SPRITE_BASE_SCALE);
    this.sprite.setFrame(0);
    // Começa sentado na mesa (usando o sprite exato da folha working)
    this.sprite.setVisible(false);

    // Ícone flutuante ('...' para WAITING_AT_DESK, '!' para WAVING_FOR_USER, ou xícara de café)
    this.statusIcon = scene.add.sprite(startPos.x, startPos.y - 52, 'icon-wait', 0);
    this.statusIcon.setVisible(false);
    this.statusIcon.setDepth(8500);

    // Balão de diálogo RPG 16-bit (criado sob demanda / reutilizado)
    this.speechContainer = null;

    // Última mensagem / estado atual para exibição ao passar o mouse sobre o personagem
    this.lastMessageInfo = null;
    this.isCharacterHovered = false;

    const bindHover = (targetObj) => {
      if (!targetObj) return;
      targetObj.setInteractive({ useHandCursor: true });
      targetObj.on('pointerover', () => {
        this.isCharacterHovered = true;
        targetObj.setTint(0xfff4d1);
        const info = this.getHoverDialogueInfo();
        if (info) {
          this.scene.callbacks.onBubbleHover?.(info);
        }
      });
      targetObj.on('pointerout', () => {
        this.isCharacterHovered = false;
        targetObj.clearTint();
        if (!this.isSpeechHovered) {
          this.scene.callbacks.onBubbleHoverEnd?.(this.id);
        }
      });
    };

    bindHover(this.sprite);
    bindHover(this.workSprite);
    this._syncSeatedVisual();
  }

  _resolveTextureKey(theme) {
    const candidate = `char-${theme}-${this.id}`;
    if (this.scene.textures.exists(candidate)) {
      return candidate;
    }
    return `char-${this.id}`;
  }

  _animKey(name) {
    const themed = `${this.theme}-${this.id}-${name}`;
    if (this.scene.anims.exists(themed)) return themed;
    return `${this.id}-${name}`;
  }

  setTheme(theme) {
    this.theme = theme === 'heroes' ? 'heroes' : 'office';
    const currentAnim = this.sprite.anims.currentAnim?.key || '';
    const texKey = this._resolveTextureKey(this.theme);
    const currentFrame = Number(this.sprite.frame?.name ?? 0);
    this.sprite.setTexture(texKey, Number.isFinite(currentFrame) ? currentFrame : 0);

    const match = currentAnim.match(/-(walk-down|walk-up|walk-left|walk-right)$/);
    if (match && this.sprite.anims.isPlaying) {
      this.sprite.play(this._animKey(match[1]), true);
    }

    if (this.workSprite) {
      const workKey = `work-${this.theme}-${this.id}`;
      if (this.scene.textures.exists(workKey)) {
        this.workSprite.setTexture(workKey, 0);
      }
    }
    this._syncSeatedVisual();
  }

  _syncSeatedVisual() {
    const seated = this.isAtDesk();
    if (this.workSprite && this.deskImg) {
      this.workSprite.setVisible(seated);
      this.deskImg.setVisible(!seated);
      this.sprite.setVisible(!seated);
      this.shadow?.setVisible(!seated);
      if (seated) {
        if (this.state === AgentStates.WORKING_AT_DESK && !this.isBusyWithVisitor()) {
          this.workSprite.play(this._animKey('working'), true);
        } else {
          this.workSprite.stop();
          this.workSprite.setFrame(0);
        }
      } else {
        this.workSprite.stop();
      }
    }
  }

  _resetSpriteMotion() {
    this.sprite.setAngle(0);
    this.sprite.setScale(SPRITE_BASE_SCALE, SPRITE_BASE_SCALE);
  }

  get x() {
    return this.sprite.x;
  }

  get y() {
    return this.sprite.y;
  }

  getHoverDialogueInfo() {
    // 0. Se está na Cafeteria em pausa por RESOURCE_EXHAUSTED
    if (this.inCoffeeBreak) {
      return {
        fromId: this.id,
        toId: null,
        badge: '☕ Pausa na Cafeteria',
        summary: 'Tomando um café enquanto o limite de tokens é restabelecido.',
        fullText: `**${this.def.name}** está na **Cafeteria** tomando café durante a pausa de cota (\`RESOURCE_EXHAUSTED\`).`,
      };
    }

    // 1. Se o Chefe está acenando com pergunta pendente para o usuário
    if (this.def.isBoss && this.state === AgentStates.WAVING_FOR_USER && this.scene.pendingBossQuestion) {
      return {
        fromId: this.id,
        toId: null,
        badge: 'Aguardando você',
        summary: this.scene.pendingBossQuestion.question,
        fullText: this.scene.pendingBossQuestion.question,
      };
    }

    // 2. Se está conversando agora, mostra a mensagem ativa
    if (
      this.state === AgentStates.CONVERSING &&
      (this.activeTask?.type === 'TALK' || this.activeTask?.type === 'SUMMONED_BY_BOSS')
    ) {
      const isSummoned = this.activeTask.type === 'SUMMONED_BY_BOSS';
      return {
        fromId: isSummoned ? 'boss' : this.id,
        toId: isSummoned ? this.id : this.activeTask.targetId,
        badge: isSummoned ? 'Ouvindo o Chefe' : 'Falando',
        summary: this.activeTask.summary,
        fullText: this.activeTask.fullText || this.activeTask.summary,
      };
    }

    // 3. Se está indo ou esperando na mesa de outro agente, mostra a mensagem que leva
    if (
      (this.state === AgentStates.WALKING_TO_AGENT || this.state === AgentStates.WAITING_AT_DESK) &&
      (this.activeTask?.type === 'TALK' || this.activeTask?.type === 'SUMMONED_BY_BOSS')
    ) {
      const isSummoned = this.activeTask.type === 'SUMMONED_BY_BOSS';
      const badge = isSummoned
        ? this.state === AgentStates.WAITING_AT_DESK
          ? 'Aguardando o Chefe'
          : 'Indo à sala do Chefe'
        : this.state === AgentStates.WAITING_AT_DESK
          ? 'Esperando na mesa'
          : 'Indo conversar';
      return {
        fromId: this.id,
        toId: this.activeTask.targetId,
        badge,
        summary: this.activeTask.summary,
        fullText: this.activeTask.fullText || this.activeTask.summary,
      };
    }

    // 4. Se tem uma última mensagem registrada, mostra-a
    if (this.lastMessageInfo) {
      return this.lastMessageInfo;
    }

    // 5. Se está trabalhando na mesa, mostra o pensamento ao vivo (se houver) ou a tarefa atual
    if (this.currentThought && this.state === AgentStates.WORKING_AT_DESK) {
      return {
        fromId: this.id,
        toId: null,
        badge: '🧠 Pensando agora',
        summary: this.currentThought,
        fullText: `**Tarefa:** ${this.currentTaskText || 'Em andamento'}\n\n${this.currentThought}`,
      };
    }
    if (this.currentTaskText) {
      return {
        fromId: this.id,
        toId: null,
        badge: this.state === AgentStates.WORKING_AT_DESK ? 'Trabalhando' : 'Na mesa',
        summary: this.currentTaskText,
        fullText: this.currentTaskText,
      };
    }

    return {
      fromId: this.id,
      toId: null,
      badge: 'Na mesa',
      summary: `${this.def.name} está aguardando novas instruções.`,
      fullText: `${this.def.name} está em sua mesa aguardando novas instruções.`,
    };
  }

  _refreshHoverPreviewIfActive() {
    if (this.isCharacterHovered || this.isSpeechHovered) {
      const info = this.getHoverDialogueInfo();
      if (info) {
        this.scene.callbacks.onBubbleHover?.(info);
      }
    }
  }
  isAtDesk() {
    return (
      this.state === AgentStates.IDLE_AT_DESK ||
      this.state === AgentStates.WORKING_AT_DESK
    );
  }

  isBusyWithVisitor() {
    return this.activeVisitorId !== null;
  }

  canAcceptVisitor(visitorId) {
    if (!this.isAtDesk()) return false;
    return this.activeVisitorId === null || this.activeVisitorId === visitorId;
  }

  acceptVisitor(visitor) {
    this.activeVisitorId = visitor.id;
    // Pausa animação de digitação enquanto atende o visitante na mesa
    if (this.workSprite && this.isAtDesk()) {
      this.workSprite.stop();
      this.workSprite.setFrame(1);
    }
  }

  releaseVisitor(visitorId) {
    if (this.activeVisitorId === visitorId) {
      this.activeVisitorId = null;
      if (this.isAtDesk()) {
        this._applyDeskState();
      }
      this._tryStartNextTask();
    }
  }

  isTargetingAgent(agentId) {
    if (
      (this.activeTask?.type === 'TALK' || this.activeTask?.type === 'SUMMONED_BY_BOSS') &&
      this.activeTask.targetId === agentId
    ) {
      return (
        this.state === AgentStates.WALKING_TO_AGENT ||
        this.state === AgentStates.WAITING_AT_DESK ||
        this.state === AgentStates.CONVERSING
      );
    }
    return false;
  }

  /**
   * Atualiza o estado de trabalho na mesa vindo do backend (AGENT_STATE).
   * Regra: o agente só inicia WORKING_AT_DESK quando estiver definitivamente na própria mesa
   * E não houver nenhum outro agente ainda a caminho/conversando para lhe entregar a tarefa!
   */
  setDesiredDeskState(rawState, taskText = '') {
    this.currentTaskText = taskText || '';
    const normalized = String(rawState || '').toUpperCase();
    if (normalized === 'WORKING_AT_DESK' || normalized === 'WORKING') {
      this.desiredDeskState = AgentStates.WORKING_AT_DESK;
    } else if (normalized === 'WAVING_FOR_USER' && this.def.isBoss) {
      this.startWavingForUser();
      return;
    } else {
      this.desiredDeskState = AgentStates.IDLE_AT_DESK;
      this.currentThought = '';
    }

    // Só aplica WORKING_AT_DESK imediatamente se já estiver na mesa e ninguém estiver indo lhe entregar uma mensagem
    if (this.isAtDesk()) {
      if (
        this.desiredDeskState === AgentStates.WORKING_AT_DESK &&
        (this.isBusyWithVisitor() || this.scene.hasPendingVisitorsFor(this.id))
      ) {
        return;
      }
      this._applyDeskState();
    }
  }

  setLiveThought(thoughtText) {
    this.currentThought = String(thoughtText || '').trim();
    this._refreshHoverPreviewIfActive();
  }

  /**
   * Enfileira uma entrega de mensagem (AGENT_MESSAGE) para outro agente.
   */
  enqueueMessage(targetId, summary, fullText = null) {
    this.taskQueue.push({
      type: 'TALK',
      targetId,
      summary: summary || 'Trocando informações...',
      fullText: fullText || summary || 'Trocando informações...',
    });
    this._tryStartNextTask();
  }

  /**
   * Modo Chefe Preguiçoso: o agente foi chamado pelo Chefe para ir até a sala do Chefe.
   */
  enqueueSummonedByBoss(summary, fullText = null) {
    this.taskQueue.push({
      type: 'SUMMONED_BY_BOSS',
      targetId: 'boss',
      summary: summary || 'Ouvindo instruções do Chefe...',
      fullText: fullText || summary || 'Ouvindo instruções do Chefe...',
    });
    this._tryStartNextTask();
  }

  /**
   * Modo Chefe Preguiçoso: o Chefe grita da própria mesa chamando um agente
   * com balãozinho em formato de grito (várias pontas) exibindo o nome do agente.
   */
  shoutForAgent(targetFirstName, targetId) {
    if (!this.isAtDesk() || this.isBusyWithVisitor()) return;
    const shoutLabel = `${String(targetFirstName || targetId).toUpperCase()}!`;
    const fullNote = `📢 ${this.def.firstName} chamou ${targetFirstName} até a sala do Chefe!`;
    this.lastMessageInfo = {
      fromId: this.id,
      toId: targetId,
      badge: 'Chamando da mesa',
      summary: shoutLabel,
      fullText: fullNote,
    };
    this._showSpeechBubble(shoutLabel, fullNote, targetId, { style: 'shout' });
    this.shoutElapsedMs = 0;
    this.shoutDurationMs = 1900;
  }

  /**
   * Chefe solicita falar com o usuário:
   * - Deve sempre voltar primeiro para sua sala/mesa.
   * - Antes de levantar e acenar, deve atender todos os agentes esperando ou indo à sua mesa.
   */
  requestWaveForUser(onStartWaving = null) {
    if (!this.def.waveTile) return;
    if (this.state === AgentStates.WAVING_FOR_USER) {
      this._showStatusIcon('alert');
      onStartWaving?.();
      return;
    }
    this.pendingBossWave = true;
    if (onStartWaving) {
      this.pendingBossWaveCallback = onStartWaving;
    }
    this._tryStartBossWave();
  }

  /**
   * Alias de compatibilidade (chama requestWaveForUser respeitando a sincronização).
   */
  startWavingForUser(onStartWaving = null) {
    this.requestWaveForUser(onStartWaving);
  }

  _canStartBossWaveNow() {
    if (!this.pendingBossWave || !this.def.waveTile) return false;
    if (!this.isAtDesk()) return false;
    if (this.activeTask !== null || this.taskQueue.length > 0) return false;
    if (this.isBusyWithVisitor()) return false;
    if (this.scene.hasPendingVisitorsFor(this.id)) return false;
    return true;
  }

  _tryStartBossWave() {
    if (!this._canStartBossWaveNow()) return;

    const cb = this.pendingBossWaveCallback;
    this.pendingBossWave = false;
    this.pendingBossWaveCallback = null;

    this._hideSpeechBubble();
    this.activeTask = { type: 'WAVE' };
    this._walkToTile(this.def.waveTile, AgentStates.WALKING_TO_AGENT, () => {
      this.state = AgentStates.WAVING_FOR_USER;
      this.sprite.stop();
      this.sprite.setFrame(0);
      this._showStatusIcon('alert');
      cb?.();
    });
  }

  /**
   * Chefe encerra o aceno e retorna à sua mesa.
   */
  stopWavingForUser() {
    this.pendingBossWave = false;
    this.pendingBossWaveCallback = null;
    this._hideStatusIcon();
    this._hideSpeechBubble();
    if (this.state === AgentStates.WAVING_FOR_USER || this.activeTask?.type === 'WAVE') {
      this.activeTask = null;
      this._returnToDesk();
    }
  }

  /**
   * Teleporta imediatamente para a mesa (usado em STATE_SNAPSHOT inicial).
   */
  snapToDesk(deskState = AgentStates.IDLE_AT_DESK) {
    this.taskQueue = [];
    this.activeTask = null;
    this.activeVisitorId = null;
    this.pendingBossWave = false;
    this.pendingBossWaveCallback = null;
    this.path = [];
    this.onPathComplete = null;
    this._hideSpeechBubble();
    this._hideStatusIcon();

    const pos = tileToWorld(this.def.deskTile.x, this.def.deskTile.y);
    this.sprite.setPosition(pos.x, pos.y);
    this.desiredDeskState =
      deskState === AgentStates.WORKING_AT_DESK
        ? AgentStates.WORKING_AT_DESK
        : AgentStates.IDLE_AT_DESK;
    this._applyDeskState();
  }

  snapToWave() {
    if (!this.def.waveTile) return;
    this.taskQueue = [];
    this.activeTask = { type: 'WAVE' };
    this.activeVisitorId = null;
    this.pendingBossWave = false;
    this.pendingBossWaveCallback = null;
    this.path = [];
    this.onPathComplete = null;
    this._hideSpeechBubble();
    const pos = tileToWorld(this.def.waveTile.x, this.def.waveTile.y);
    this.sprite.setPosition(pos.x, pos.y);
    this.state = AgentStates.WAVING_FOR_USER;
    this._syncSeatedVisual();
    this.sprite.stop();
    this.sprite.setFrame(0);
    this._showStatusIcon('alert');
  }

  /**
   * Envia o agente para a Cafeteria durante pausa de cota (RESOURCE_EXHAUSTED).
   */
  startCoffeeBreak(initialSpot) {
    this.inCoffeeBreak = true;
    this.activeVisitorId = null;
    this._hideSpeechBubble();
    this._hideStatusIcon();
    this.cafeWanderElapsedMs = 0;
    this.cafeWanderIntervalMs = 1800 + Math.floor(Math.random() * 2400);

    const dest = initialSpot || this.scene.pickRandomCafeSpot();
    this._walkToTile(dest, AgentStates.COFFEE_BREAK, () => {
      if (!this.inCoffeeBreak) return;
      this.state = AgentStates.COFFEE_BREAK;
      this.sprite.stop();
      this.sprite.setFrame(0);
      this._showStatusIcon('coffee');
    });
  }

  /**
   * Encerra a pausa na Cafeteria e retorna o agente à sua própria mesa.
   */
  endCoffeeBreak() {
    if (!this.inCoffeeBreak) return;
    this.inCoffeeBreak = false;
    this._hideStatusIcon();
    this._returnToDesk();
  }

  /**
   * Loop por frame chamado pelo OfficeScene.update(time, delta).
   */
  update(deltaMs, speedMultiplier) {
    // 1. Movimento ao longo do caminho A*
    if (
      (this.state === AgentStates.WALKING_TO_AGENT ||
        this.state === AgentStates.RETURNING_TO_DESK ||
        this.state === AgentStates.COFFEE_BREAK) &&
      this.path.length > 0
    ) {
      this._stepAlongPath(deltaMs, speedMultiplier);
    }

    // 1b. Movimentação aleatória na Cafeteria durante a pausa de café
    if (this.inCoffeeBreak && this.state === AgentStates.COFFEE_BREAK && this.path.length === 0) {
      this.cafeWanderElapsedMs += deltaMs * speedMultiplier;
      if (this.cafeWanderElapsedMs >= this.cafeWanderIntervalMs) {
        this.cafeWanderElapsedMs = 0;
        this.cafeWanderIntervalMs = 2000 + Math.floor(Math.random() * 2600);
        const nextSpot = this.scene.pickRandomCafeSpot();
        this._walkToTile(nextSpot, AgentStates.COFFEE_BREAK, () => {
          if (!this.inCoffeeBreak) return;
          this.sprite.stop();
          const idleFrames = [0, 4, 8, 12];
          this.sprite.setFrame(idleFrames[Math.floor(Math.random() * idleFrames.length)]);
          this._showStatusIcon('coffee');
        });
      }
    }

    // 2. Regra de Espera (CRÍTICA): aguarda o destinatário retornar à própria mesa e ficar livre
    if (
      this.state === AgentStates.WAITING_AT_DESK &&
      (this.activeTask?.type === 'TALK' || this.activeTask?.type === 'SUMMONED_BY_BOSS')
    ) {
      const target = this.scene.getAgent(this.activeTask.targetId);
      if (!target) {
        this._beginConversing(null);
      } else if (target.canAcceptVisitor(this.id)) {
        this._beginConversing(target);
      } else if (
        target.state === AgentStates.WAITING_AT_DESK &&
        target.activeTask?.targetId === this.id &&
        this.id > target.id
      ) {
        // Evita deadlock mútuo (A esperando B e B esperando A): um retorna à mesa e reenfileira
        const postponedTask = this.activeTask;
        this.activeTask = null;
        this.taskQueue.unshift(postponedTask);
        this._returnToDesk();
      }
    }

    // 2b. Temporizador do balão de grito do Chefe Preguiçoso
    if (this.shoutDurationMs > 0) {
      if (!this.isSpeechHovered && !this.isCharacterHovered) {
        this.shoutElapsedMs += deltaMs * speedMultiplier;
      }
      if (this.shoutElapsedMs >= this.shoutDurationMs) {
        this.shoutDurationMs = 0;
        this.shoutElapsedMs = 0;
        if (!this.isBusyWithVisitor() && this.state !== AgentStates.CONVERSING) {
          this._hideSpeechBubble();
        }
      }
    }

    // 3. Duração da conversa (balão de diálogo) — pausa timer enquanto mouse estiver sobre o balão ou personagem
    if (this.state === AgentStates.CONVERSING) {
      const talkedTargetId = this.activeTask?.targetId;
      const talkedTarget = talkedTargetId ? this.scene.getAgent(talkedTargetId) : null;
      const isSummoned = this.activeTask?.type === 'SUMMONED_BY_BOSS';
      const speakerHovered =
        this.isSpeechHovered ||
        this.isCharacterHovered ||
        (isSummoned && talkedTarget && (talkedTarget.isSpeechHovered || talkedTarget.isCharacterHovered));

      if (!speakerHovered) {
        this.converseElapsedMs += deltaMs * speedMultiplier;
      }
      if (this.converseElapsedMs >= this.converseDurationMs) {
        this._hideSpeechBubble();
        if (isSummoned && talkedTarget) {
          talkedTarget._hideSpeechBubble();
        }
        this.activeTask = null;

        if (talkedTarget && talkedTarget.id !== this.id) {
          talkedTarget.releaseVisitor(this.id);
        }

        // Sempre retorna à mesa se houver alguém indo ao seu encontro, esperando na sua mesa,
        // se foi chamado pelo Chefe (deve voltar à sua mesa), ou se for o Chefe com aceno pendente
        const mustReturnToDesk =
          isSummoned ||
          this.scene.hasPendingVisitorsFor(this.id) ||
          (this.def.isBoss && this.pendingBossWave);

        if (!mustReturnToDesk && this.taskQueue.length > 0) {
          this._tryStartNextTask();
        } else {
          this._returnToDesk();
        }
      }
    }

    // 3b. Se o agente está sentado na mesa:
    // - Só inicia WORKING_AT_DESK depois que todos os visitantes a caminho terminarem de falar com ele
    // - Só sai para próxima tarefa se nenhum outro agente estiver indo ao seu encontro
    if (this.isAtDesk() && this.activeTask === null) {
      if (
        this.state === AgentStates.IDLE_AT_DESK &&
        this.desiredDeskState === AgentStates.WORKING_AT_DESK &&
        !this.isBusyWithVisitor() &&
        !this.scene.hasPendingVisitorsFor(this.id)
      ) {
        this._applyDeskState();
      }
      if (this.taskQueue.length > 0) {
        this._tryStartNextTask();
      }
    }

    // 3c. Chefe verifica se já pode levantar da mesa e acenar para o usuário
    if (this.def.isBoss && this.pendingBossWave) {
      this._tryStartBossWave();
    }

    // 4. Y-sorting e elementos acoplados
    this.animClockMs += deltaMs * Math.max(0.6, Math.min(2.2, speedMultiplier));
    if (this.state === AgentStates.WAVING_FOR_USER) {
      const wave = Math.sin((this.animClockMs / 1000) * 10);
      this.sprite.setAngle(wave * 6);
      this.sprite.setScale(SPRITE_BASE_SCALE, SPRITE_BASE_SCALE * (1 + Math.abs(wave) * 0.06));
    } else {
      this._resetSpriteMotion();
    }

    this.sprite.setDepth(this.sprite.y);
    if (this.shadow) {
      this.shadow.setPosition(this.sprite.x, this.sprite.y + 4);
      this.shadow.setDepth(this.sprite.y - 1);
    }

    if (this.statusIcon.visible) {
      this.statusIcon.setPosition(this.sprite.x, this.sprite.y - 66);
      this.statusIcon.setDepth(this.sprite.y + 100);
    }

    if (this.speechContainer) {
      this._positionSpeechBubble();
    }
  }

  _tryStartNextTask() {
    if (this.inCoffeeBreak) return;
    if (this.activeTask !== null) return;
    if (this.isBusyWithVisitor()) return;
    // REGRA ANTI-CORRIDA (CRÍTICA): um agente só pode sair da sua mesa se, e somente se,
    // nenhum outro agente estiver indo ao seu encontro, esperando ou conversando na sua mesa!
    if (this.scene.hasPendingVisitorsFor(this.id)) return;
    if (this.taskQueue.length === 0) {
      if (this.def.isBoss && this.pendingBossWave) {
        this._tryStartBossWave();
      }
      return;
    }

    const task = this.taskQueue.shift();
    if (task.type === 'TALK' || task.type === 'SUMMONED_BY_BOSS') {
      const target = this.scene.getAgent(task.targetId);
      if (!target || target.id === this.id) {
        // Mensagem para si mesmo ou alvo inválido: apenas exibe brevemente na mesa
        this.activeTask = task;
        this._beginConversing(null);
        return;
      }

      // Marca imediatamente activeTask e estado WALKING_TO_AGENT de forma síncrona
      // para que target.scene.hasPendingVisitorsFor(target.id) retorne true no mesmo instante!
      this.activeTask = task;
      this.state = AgentStates.WALKING_TO_AGENT;
      this._hideStatusIcon();
      this._hideSpeechBubble();
      this._refreshHoverPreviewIfActive();

      this._walkToTile(target.def.visitTile, AgentStates.WALKING_TO_AGENT, () => {
        // Chegou ao visitTile da mesa do destinatário: checa Regra de Espera!
        if (target.canAcceptVisitor(this.id)) {
          this._beginConversing(target);
        } else {
          this.state = AgentStates.WAITING_AT_DESK;
          this.sprite.stop();
          this.sprite.setFrame(4); // voltado para a mesa esperando o colega
          this._showStatusIcon('wait');
          this._refreshHoverPreviewIfActive();
        }
      });
    }
  }

  _beginConversing(target) {
    // Garantia estrita: só comunica quando realmente chegou ao destino (path concluído) e target está na mesa
    if (target && !target.canAcceptVisitor(this.id)) {
      this.state = AgentStates.WAITING_AT_DESK;
      this.sprite.stop();
      this.sprite.setFrame(4);
      this._showStatusIcon('wait');
      return;
    }

    this._hideStatusIcon();
    this.state = AgentStates.CONVERSING;

    // Trava o destinatário na mesa para atender o visitante e vira para a mesa (frente=0, costas=4, dir=8, esq=12)
    if (target) {
      target.acceptVisitor(this);
      const dx = target.x - this.sprite.x;
      const dy = target.y - this.sprite.y;
      this.sprite.stop();
      if (Math.abs(dy) >= Math.abs(dx)) {
        this.sprite.setFrame(dy < 0 ? 4 : 0);
      } else {
        this.sprite.setFrame(dx < 0 ? 12 : 8);
      }
    } else {
      this.sprite.stop();
    }

    const text = this.activeTask?.summary || '...';
    const fullText = this.activeTask?.fullText || text;

    if (this.activeTask?.type === 'SUMMONED_BY_BOSS' && target) {
      // No modo Chefe Preguiçoso, quem fala com balão na cabeça é o CHEFE!
      target.shoutDurationMs = 0;
      target.lastMessageInfo = {
        fromId: target.id,
        toId: this.id,
        badge: 'Instrução do Chefe',
        summary: text,
        fullText,
      };
      this.lastMessageInfo = {
        fromId: target.id,
        toId: this.id,
        badge: 'Recebeu do Chefe',
        summary: text,
        fullText,
      };
      target._showSpeechBubble(text, fullText, this.id);
      target._refreshHoverPreviewIfActive();
    } else {
      this.lastMessageInfo = {
        fromId: this.id,
        toId: target?.id || null,
        badge: 'Última fala',
        summary: text,
        fullText,
      };
      this._showSpeechBubble(text, fullText, target?.id || null);
    }
    this._refreshHoverPreviewIfActive();

    // Duração proporcional ao texto (2.6s a 4.4s em 1x)
    this.converseElapsedMs = 0;
    this.converseDurationMs = Math.max(2600, Math.min(4400, 2000 + text.length * 26));
  }

  _returnToDesk() {
    this._hideStatusIcon();
    this._hideSpeechBubble();
    this._walkToTile(this.def.deskTile, AgentStates.RETURNING_TO_DESK, () => {
      this._applyDeskState();
      // Só parte para próxima tarefa se ninguém estiver indo/esperando na sua mesa
      if (!this.scene.hasPendingVisitorsFor(this.id)) {
        this._tryStartNextTask();
      }
    });
  }

  _applyDeskState() {
    if (
      this.desiredDeskState === AgentStates.WORKING_AT_DESK &&
      (this.isBusyWithVisitor() || this.scene.hasPendingVisitorsFor(this.id))
    ) {
      this.state = AgentStates.IDLE_AT_DESK;
    } else {
      this.state = this.desiredDeskState;
    }
    this.sprite.stop();
    this.sprite.setFrame(0);
    this._syncSeatedVisual();
  }

  async _walkToTile(destTile, walkingState, onComplete) {
    this.state = walkingState;
    this._syncSeatedVisual();
    this.onPathComplete = onComplete;

    const currentTile = worldToTile(this.sprite.x, this.sprite.y);
    const path = await this.pathManager.findPath(currentTile, destTile);

    // Se o estado mudou enquanto o path era resolvido, aborta
    if (this.state !== walkingState) return;

    if (!path || path.length === 0) {
      const destPos = tileToWorld(destTile.x, destTile.y);
      this.sprite.setPosition(destPos.x, destPos.y);
      this.path = [];
      this.pathIndex = 0;
      const cb = this.onPathComplete;
      this.onPathComplete = null;
      if (cb) cb();
      return;
    }

    this.path = path;
    this.pathIndex = 0;
  }

  _stepAlongPath(deltaMs, speedMultiplier) {
    const stepPx = (BASE_WALK_SPEED * speedMultiplier * deltaMs) / 1000;
    let remaining = stepPx;

    while (remaining > 0 && this.pathIndex < this.path.length) {
      const targetTile = this.path[this.pathIndex];
      const targetPos = tileToWorld(targetTile.x, targetTile.y);
      const dx = targetPos.x - this.sprite.x;
      const dy = targetPos.y - this.sprite.y;
      const dist = Math.hypot(dx, dy);

      if (dist <= remaining) {
        this.sprite.setPosition(targetPos.x, targetPos.y);
        remaining -= dist;
        this.pathIndex += 1;
      } else {
        const vx = dx / dist;
        const vy = dy / dist;
        this.sprite.x += vx * remaining;
        this.sprite.y += vy * remaining;
        this._playWalkAnim(vx, vy, speedMultiplier);
        remaining = 0;
      }
    }

    if (this.pathIndex >= this.path.length) {
      this.path = [];
      this.pathIndex = 0;
      const cb = this.onPathComplete;
      this.onPathComplete = null;
      if (cb) cb();
    }
  }

  _playWalkAnim(vx, vy, speedMultiplier) {
    let dir = 'down';
    if (Math.abs(vx) > Math.abs(vy)) {
      dir = vx < 0 ? 'left' : 'right';
    } else {
      dir = vy < 0 ? 'up' : 'down';
    }
    const animKey = this._animKey(`walk-${dir}`);
    if (this.sprite.anims.currentAnim?.key !== animKey) {
      this.sprite.play(animKey, true);
    }
    this.sprite.anims.timeScale = Math.max(0.6, Math.min(2.4, speedMultiplier));
  }

  _showStatusIcon(kind) {
    if (kind === 'alert') {
      this.statusIcon.setTexture('icon-alert');
      this.statusIcon.play('icon-alert-anim', true);
    } else if (kind === 'coffee') {
      this.statusIcon.setTexture('icon-coffee');
      this.statusIcon.play('icon-coffee-anim', true);
    } else {
      this.statusIcon.setTexture('icon-wait');
      this.statusIcon.play('icon-wait-anim', true);
    }
    this.statusIcon.setVisible(true);
  }

  _hideStatusIcon() {
    this.statusIcon.setVisible(false);
    this.statusIcon.stop();
  }

  _showSpeechBubble(rawText, fullText = null, targetId = null, options = {}) {
    this._hideSpeechBubble();

    const isShout = options.style === 'shout';
    const clean = String(rawText || '').trim();
    const cleanFull = String(fullText || clean).trim();
    const display = isShout ? clean : stripMarkdownForBubble(clean, 46);

    const textObj = this.scene.add.text(0, 0, display, {
      fontFamily: 'Trebuchet MS, Segoe UI, sans-serif',
      fontSize: isShout ? '13px' : '11px',
      fontStyle: 'bold',
      color: isShout ? '#6b0f0f' : '#fdf6e3',
      wordWrap: { width: 168, useAdvancedWrap: true },
      lineSpacing: 2,
    });
    textObj.setOrigin(0.5, 0.5);

    const padX = isShout ? 18 : 10;
    const padY = isShout ? 13 : 7;
    const boxW = Math.max(isShout ? 84 : 64, Math.ceil(textObj.width) + padX * 2);
    const boxH = Math.max(isShout ? 42 : 26, Math.ceil(textObj.height) + padY * 2);

    const buildStarburstPoints = (rxOuter, ryOuter, rxInner, ryInner, spikes = 14) => {
      const pts = [];
      const total = spikes * 2;
      for (let i = 0; i < total; i++) {
        const angle = (i * Math.PI) / spikes - Math.PI / 2;
        const isOuter = i % 2 === 0;
        const rx = isOuter ? rxOuter : rxInner;
        const ry = isOuter ? ryOuter : ryInner;
        pts.push({ x: Math.cos(angle) * rx, y: Math.sin(angle) * ry });
      }
      return pts;
    };

    const drawBubbleBg = (gfx, highlighted) => {
      gfx.clear();
      if (isShout) {
        const rxOut = boxW / 2 + 8;
        const ryOut = boxH / 2 + 7;
        const rxIn = boxW / 2 - 4;
        const ryIn = boxH / 2 - 4;

        // Sombra do balão de grito
        const shadowPts = buildStarburstPoints(rxOut, ryOut, rxIn, ryIn).map((p) => ({
          x: p.x + 2,
          y: p.y + 3,
        }));
        gfx.fillStyle(0x090c14, 0.5);
        gfx.fillPoints(shadowPts, true);

        // Contorno escuro com várias pontas
        const borderPts = buildStarburstPoints(rxOut + 2, ryOut + 2, rxIn + 1, ryIn + 1);
        gfx.fillStyle(0x3b0b0b, 1);
        gfx.fillPoints(borderPts, true);

        // Preenchimento amarelo/laranja vibrante estilo quadrinhos/SNES
        const fillPts = buildStarburstPoints(rxOut, ryOut, rxIn, ryIn);
        gfx.fillStyle(highlighted ? 0xfff099 : 0xffd43b, 1);
        gfx.fillPoints(fillPts, true);

        // Miolo claro para máxima legibilidade do nome
        const innerPts = buildStarburstPoints(rxOut - 5, ryOut - 4, rxIn - 2, ryIn - 2);
        gfx.fillStyle(0xfff5cc, 1);
        gfx.fillPoints(innerPts, true);

        // Pontinha direcional apontando para o Chefe
        gfx.fillStyle(0x3b0b0b, 1);
        gfx.fillTriangle(-6, ryIn, 6, ryIn, 0, ryOut + 8);
        gfx.fillStyle(0xffd43b, 1);
        gfx.fillTriangle(-4, ryIn - 1, 4, ryIn - 1, 0, ryOut + 5);
        return;
      }

      // Sombra
      gfx.fillStyle(0x090c14, 0.55);
      gfx.fillRoundedRect(-boxW / 2 + 2, -boxH / 2 + 2, boxW, boxH, 4);
      // Borda externa escura
      gfx.fillStyle(0x2c1b10, 1);
      gfx.fillRoundedRect(-boxW / 2 - 2, -boxH / 2 - 2, boxW + 4, boxH + 4, 5);
      // Borda clara estilo SNES (dourada no hover)
      gfx.fillStyle(highlighted ? 0xf4c542 : 0xf6e7c1, 1);
      gfx.fillRoundedRect(-boxW / 2, -boxH / 2, boxW, boxH, 4);
      // Fundo azul RPG
      gfx.fillStyle(highlighted ? 0x1f3563 : 0x162647, 1);
      gfx.fillRoundedRect(-boxW / 2 + 2, -boxH / 2 + 2, boxW - 4, boxH - 4, 3);
      // Rabicho apontando para a cabeça do agente
      gfx.fillStyle(highlighted ? 0xf4c542 : 0xf6e7c1, 1);
      gfx.fillTriangle(-5, boxH / 2, 5, boxH / 2, 0, boxH / 2 + 7);
      gfx.fillStyle(highlighted ? 0x1f3563 : 0x162647, 1);
      gfx.fillTriangle(-3, boxH / 2 - 1, 3, boxH / 2 - 1, 0, boxH / 2 + 5);
    };

    const gfx = this.scene.add.graphics();
    drawBubbleBg(gfx, false);

    const container = this.scene.add.container(0, 0, [gfx, textObj]);
    container.setSize(boxW, boxH);
    container.setInteractive({ useHandCursor: true });
    container.setData('boxW', boxW);
    container.setData('boxH', boxH);
    container.setDepth(9200);

    container.on('pointerover', () => {
      this.isSpeechHovered = true;
      drawBubbleBg(gfx, true);
      this.scene.callbacks.onBubbleHover?.({
        fromId: this.id,
        toId: targetId,
        badge: 'Falando',
        summary: clean,
        fullText: cleanFull,
      });
    });

    container.on('pointerout', () => {
      this.isSpeechHovered = false;
      drawBubbleBg(gfx, false);
      if (!this.isCharacterHovered) {
        this.scene.callbacks.onBubbleHoverEnd?.(this.id);
      }
    });

    this.speechContainer = container;
    this._positionSpeechBubble();
  }

  _positionSpeechBubble() {
    if (!this.speechContainer) return;
    const boxW = this.speechContainer.getData('boxW') || 120;
    const boxH = this.speechContainer.getData('boxH') || 36;

    const minX = boxW / 2 + 8;
    const maxX = MAP_WIDTH - boxW / 2 - 8;
    const bx = Math.max(minX, Math.min(maxX, this.sprite.x));
    const by = Math.max(boxH / 2 + 8, this.sprite.y - 68 - boxH / 2);

    this.speechContainer.setPosition(Math.round(bx), Math.round(by));
    this.speechContainer.setDepth(9200 + Math.round(this.sprite.y));
  }

  _hideSpeechBubble() {
    if (this.isSpeechHovered) {
      this.isSpeechHovered = false;
      this.scene.callbacks.onBubbleHoverEnd?.(this.id);
    }
    if (this.speechContainer) {
      this.speechContainer.destroy(true);
      this.speechContainer = null;
    }
  }
}
