import Phaser from 'phaser';
import { MAP_HEIGHT, MAP_WIDTH } from './config/officeMap.js';
import { OfficeScene } from './game/OfficeScene.js';
import { SocketClient } from './net/SocketClient.js';
import { HudController } from './ui/HudController.js';

const socket = new SocketClient();

let officeScene = null;

const hud = new HudController({
  onSend: (type, payload) => {
    const ok = socket.send(type, payload);
    if (!ok) {
      hud.showNotice('Sem conexão com o servidor. Aguardando reconexão...');
    }
  },
  onSpeedChange: (speed) => {
    officeScene?.setSpeedMultiplier(speed);
  },
  onLazyBossChange: (enabled) => {
    officeScene?.setLazyBoss(enabled);
  },
  onThemeChange: (theme) => {
    officeScene?.setCharacterTheme(theme);
  },
});

officeScene = new OfficeScene({
  onBossClick: () => hud.openBossDialog(),
  onBookClick: (book) => hud.openDeskBookModal(book),
  onBookshelfClick: () => hud.openBookshelfModal(),
  onBubbleHover: (info) => hud.showBubblePreview(info),
  onBubbleHoverEnd: (fromId) => hud.hideBubblePreview(fromId),
});

// Inicialização do Phaser 3 em modo pixelArt (sem blur)
const gameConfig = {
  type: Phaser.AUTO,
  parent: 'game-container',
  width: MAP_WIDTH,
  height: MAP_HEIGHT,
  backgroundColor: '#141013',
  pixelArt: true,
  antialias: false,
  roundPixels: true,
  scale: {
    mode: Phaser.Scale.FIT,
    autoCenter: Phaser.Scale.CENTER_BOTH,
  },
  scene: [officeScene],
};

// eslint-disable-next-line no-new
new Phaser.Game(gameConfig);

// --- Integração WebSocket -> Phaser Scene + HUD ---

socket.onStatus((status) => {
  hud.setConnectionStatus(status);
});

socket.on('STATE_SNAPSHOT', (snapshot) => {
  hud.setMode(snapshot.mode || 'demo');
  if (Array.isArray(snapshot.ollamaModels)) {
    hud.setOllamaModels(snapshot.ollamaModels, snapshot.ollamaModel || '');
  }
  hud.setPendingQuestion(snapshot.pendingQuestion || null);
  hud.setDeskBook(snapshot.deskBook || null);
  hud.setArchivedBooks(snapshot.archivedBooks || []);
  if (snapshot.coffeeBreak?.active) {
    hud.showCoffeeBreak(snapshot.coffeeBreak);
  } else {
    hud.hideCoffeeBreak();
  }
  officeScene.applySnapshot(snapshot);

  hud.clearLogs();
  const logs = Array.isArray(snapshot.logs) ? snapshot.logs : [];
  for (const item of logs) {
    appendEventToLog(item);
  }
});

socket.on('MODE_CHANGED', (payload) => {
  hud.setMode(payload.mode);
  if (Array.isArray(payload.ollamaModels) && payload.ollamaModels.length > 0) {
    hud.setOllamaModels(payload.ollamaModels, payload.ollamaModel || '');
  }
  const labels = {
    demo: 'Demo',
    sdk: 'Antigravity SDK',
    agy: 'Antigravity CLI (agy)',
    ollama: `Ollama Local${payload.ollamaModel ? ` (${payload.ollamaModel})` : ''}`,
  };
  const label = labels[payload.mode] || payload.mode;
  hud.showNotice(`Modo alterado para: ${label}`);
  hud.addMessageCard({
    title: 'Sistema',
    markdown: `Modo alterado para **${label}**.`,
    kind: 'system',
    timestamp: payload.timestamp,
  });
});

socket.on('AGENT_STATE', (payload) => {
  officeScene.handleAgentState(payload);
  if (payload.state === 'IDLE_AT_DESK') {
    hud.clearLiveThought(payload.agentId);
  }
});

socket.on('AGENT_THOUGHT', (payload) => {
  officeScene.handleAgentThought(payload);
  hud.showLiveThought(payload);
});

socket.on('AGENT_MESSAGE', (payload) => {
  officeScene.handleAgentMessage(payload);
  appendEventToLog(payload);
});

socket.on('BOSS_ASK_USER', (payload) => {
  const questionObj = {
    questionId: payload.questionId,
    question: payload.question,
    context: payload.context || '',
    templatePreview: payload.templatePreview || null,
  };
  hud.setPendingQuestion(questionObj);
  officeScene.handleBossAskUser(questionObj, () => {
    hud.showNotice('❗ O Chefe está na sala acenando! Clique nele para responder.');
  });
  appendEventToLog(payload);
});

socket.on('BOSS_QUESTION_RESOLVED', () => {
  hud.setPendingQuestion(null);
  officeScene.handleBossQuestionResolved();
});

socket.on('USER_REPLY_ACK', (payload) => {
  hud.setPendingQuestion(null);
  officeScene.handleBossQuestionResolved();
  appendEventToLog(payload);
});

socket.on('BOOK_READY', (payload) => {
  const book = payload.book || payload;
  officeScene.setDeskBook(book, {
    onReady: (deliveredBook) => {
      hud.setDeskBook(deliveredBook);
      hud.showNotice(`📘 Livro pronto sobre a mesa do Chefe: "${deliveredBook.title || 'Novo Livro'}"!`);
    },
  });
  appendEventToLog(payload);
});

socket.on('BOOK_ARCHIVED', (payload) => {
  hud.setDeskBook(null);
  officeScene.setDeskBook(null);
  if (Array.isArray(payload.archivedBooks)) {
    hud.setArchivedBooks(payload.archivedBooks);
    officeScene.setArchivedBooks(payload.archivedBooks);
  } else if (payload.book) {
    const next = [...hud.state.archivedBooks, payload.book];
    hud.setArchivedBooks(next);
    officeScene.setArchivedBooks(next);
  }
  hud.showNotice('📚 Livro arquivado na prateleira com sucesso! Relatório de Auditoria gerado.');
  appendEventToLog(payload);
  if (payload.book && (payload.book.hasAuditReport || payload.book.auditReportUrl)) {
    hud.openAuditReportModal(payload.book);
  }
});

socket.on('COFFEE_BREAK_START', (payload) => {
  hud.showCoffeeBreak(payload);
  officeScene.startCoffeeBreak();
  const durLabel =
    payload.isExact !== false && payload.pauseSeconds
      ? `por ${hud._formatDuration(Number(payload.pauseSeconds))}`
      : '(aguardando liberação de cota)';
  hud.showNotice(`☕ Limite de tokens exaurido! Equipe na Cafeteria ${durLabel}.`, 6000);
  appendEventToLog(payload);
});

socket.on('COFFEE_BREAK_END', (payload) => {
  hud.hideCoffeeBreak();
  officeScene.endCoffeeBreak();
  hud.showNotice(payload.message || '☕ Pausa encerrada! Equipe voltando às mesas.');
  appendEventToLog(payload);
});

socket.on('SYSTEM_NOTICE', (payload) => {
  hud.showNotice(payload.message || '');
  appendEventToLog(payload);
});

function appendEventToLog(ev) {
  if (!ev || !ev.type) return;
  switch (ev.type) {
    case 'AGENT_MESSAGE': {
      const fromName = hud.formatAgentName(ev.from);
      const toName = hud.formatAgentName(ev.to);
      hud.addMessageCard({
        title: `${fromName} → ${toName}`,
        markdown: ev.fullText || ev.summary || '',
        kind: ev.from === 'boss' ? 'boss' : 'message',
        timestamp: ev.timestamp,
      });
      break;
    }
    case 'BOSS_ASK_USER':
      hud.addMessageCard({
        title: '👑 Editor-Chefe (Aguardando você)',
        markdown: ev.question || '',
        kind: 'boss',
        timestamp: ev.timestamp,
      });
      break;
    case 'USER_REPLY_ACK':
      hud.addMessageCard({
        title: 'Você → Editor-Chefe',
        markdown: ev.text || '',
        kind: 'boss',
        timestamp: ev.timestamp,
      });
      break;
    case 'BOOK_READY': {
      const book = ev.book || ev;
      hud.addMessageCard({
        title: '📘 Livro entregue na mesa do Chefe',
        markdown: `**${book.title || 'Sem título'}**\n\n${book.summary || ''}`,
        kind: 'book',
        timestamp: ev.timestamp,
      });
      break;
    }
    case 'BOOK_ARCHIVED': {
      const book = ev.book || {};
      hud.addMessageCard({
        title: '📚 Livro arquivado na prateleira',
        markdown: `**${book.title || 'Sem título'}** arquivado com sucesso (somente leitura).`,
        kind: 'book',
        timestamp: ev.timestamp,
      });
      break;
    }
    case 'COFFEE_BREAK_START':
      hud.addMessageCard({
        title: `☕ Limite de Tokens Exaurido (${ev.pauseSeconds || 60}s)`,
        markdown: ev.message || `Limite de cota atingido (\`RESOURCE_EXHAUSTED\`). Equipe na Cafeteria.`,
        kind: 'system',
        timestamp: ev.timestamp,
      });
      break;
    case 'COFFEE_BREAK_END':
      hud.addMessageCard({
        title: '☕ Fim da Pausa na Cafeteria',
        markdown: ev.message || 'A equipe retornou às suas mesas.',
        kind: 'system',
        timestamp: ev.timestamp,
      });
      break;
    case 'SYSTEM_NOTICE':
      hud.addMessageCard({
        title: 'Sistema',
        markdown: ev.message || '',
        kind: 'system',
        timestamp: ev.timestamp,
      });
      break;
    default:
      break;
  }
}

// Conecta ao backend WebSocket
socket.connect();
