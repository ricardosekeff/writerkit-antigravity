import { AGENT_BY_ID } from '../config/agents.js';
import { renderMarkdown } from './markdown.js';

const BOOK_TYPES = [
  'Livro-texto (Didático)',
  'Manual Técnico / Documentação',
  'Tese / Dissertação Acadêmica',
  'Monografia / TCC',
  'Artigo Científico Extenso',
];

const WRITING_TONES = [
  'Científico Rigoroso (Foco em formalismo matemático e teórico)',
  'Acadêmico Padrão (Linguagem formal, foco em citações e pesquisa)',
  'Técnico / Pragmático (Direto ao ponto, focado no mercado e execução)',
  'Didático / Acessível (Linguagem amigável, analogias, passo a passo)',
];

const CODE_LANGUAGES = [
  'Python',
  'JavaScript',
  'TypeScript',
  'Java',
  'C / C++',
  'C#',
  'Rust',
  'Go',
  'Dart',
  'Node.js (Ecossistema)',
  'React (Ecossistema)',
  'SQL / Banco de Dados',
  'Outra / Múltiplas',
];

const BIBLIOGRAPHY_TYPES = ['Livros', 'Artigos Científicos', 'Revistas', 'Sites'];

const WRITING_DENSITIES = [
  'Muito superficial (no máximo 3 páginas por capítulo)',
  'Superficial (no máximo 5 páginas por capítulo)',
  'Denso (entre 10 e 15 páginas por capítulo)',
  'Muito Denso (no mínimo 25 páginas por capítulo)',
];

/**
 * Controla o HUD superior, a Lateral Esquerda (Formulário completo WriterKit + Leitor Markdown),
 * e modais de Livro na Mesa / Prateleira.
 */
export class HudController {
  constructor({ onSend, onSpeedChange, onLazyBossChange, onThemeChange }) {
    this.onSend = onSend;
    this.onSpeedChange = onSpeedChange;
    this.onLazyBossChange = onLazyBossChange;
    this.onThemeChange = onThemeChange;

    this.state = {
      mode: 'demo',
      theme: 'office',
      pendingQuestion: null,
      deskBook: null,
      archivedBooks: [],
      speed: 1,
      lazyBoss: false,
      activeTab: 'boss',
      messageCount: 0,
    };

    // Referências HUD Superior
    this.wsStatusEl = document.getElementById('ws-status');
    this.wsStatusTextEl = document.getElementById('ws-status-text');
    this.modeSelectEl = document.getElementById('mode-select');
    this.ollamaModelWrapEl = document.getElementById('ollama-model-wrap');
    this.ollamaModelSelectEl = document.getElementById('ollama-model-select');
    this.themeSelectEl = document.getElementById('theme-select');
    this.speedButtons = Array.from(document.querySelectorAll('.speed-btn'));
    this.lazyBossBtnEl = document.getElementById('btn-lazy-boss');
    this.testCoffeeBtnEl = document.getElementById('btn-test-coffee');
    this.shelfBtnEl = document.getElementById('btn-bookshelf');
    this.shelfCountEl = document.getElementById('shelf-count');
    this.toastEl = document.getElementById('system-toast');

    // Referências Lateral Esquerda
    this.tabBossEl = document.getElementById('tab-boss');
    this.tabMessagesEl = document.getElementById('tab-messages');
    this.msgCountEl = document.getElementById('msg-count');
    this.panelBossEl = document.getElementById('panel-boss');
    this.panelMessagesEl = document.getElementById('panel-messages');
    this.bossDynamicAreaEl = document.getElementById('boss-dynamic-area');
    this.messagesFeedEl = document.getElementById('messages-feed');

    // Painel de Pausa na Cafeteria + Relógio de Ponteiros
    this.coffeePanelEl = document.getElementById('coffee-break-panel');
    this.coffeeMessageEl = document.getElementById('coffee-break-message');
    this.coffeeDigitalClockEl = document.getElementById('coffee-digital-clock');
    this.coffeeRemainingEl = document.getElementById('coffee-remaining');
    this.coffeeDurationLabelEl = document.getElementById('coffee-duration-label');
    this.clockHourHandEl = document.getElementById('clock-hour-hand');
    this.clockMinuteHandEl = document.getElementById('clock-minute-hand');
    this.clockSecondHandEl = document.getElementById('clock-second-hand');
    this.coffeeTimer = null;
    this.coffeeResumeAtMs = null;

    // Faixa de Streaming de Pensamentos ao vivo
    this.liveThoughtStripEl = document.getElementById('live-thought-strip');
    this.liveThoughtAgentEl = document.getElementById('live-thought-agent');
    this.liveThoughtKindEl = document.getElementById('live-thought-kind');
    this.liveThoughtTextEl = document.getElementById('live-thought-text');
    this.liveThoughtAgentId = null;

    // Leitor imediato de hover (na lateral esquerda)
    this.hoverReaderEl = document.getElementById('hover-reader');
    this.hoverReaderPortraitEl = document.getElementById('hover-reader-portrait');
    this.hoverReaderSpeakerEl = document.getElementById('hover-reader-speaker');
    this.hoverReaderBadgeEl = document.getElementById('hover-reader-badge');
    this.hoverReaderBodyEl = document.getElementById('hover-reader-body');
    this.activeBubbleHoverId = null;

    // Modal (Livro na Mesa / Prateleira)
    this.modalBackdropEl = document.getElementById('modal-backdrop');
    this.modalIconEl = document.getElementById('modal-icon');
    this.modalTitleEl = document.getElementById('modal-title');
    this.modalBodyEl = document.getElementById('modal-body');
    this.modalFooterEl = document.getElementById('modal-footer');
    this.modalCloseEl = document.getElementById('modal-close');

    this.toastTimer = null;
    this._bindEvents();
    this._renderBossSidebar();
  }

  _bindEvents() {
    this.modeSelectEl.addEventListener('change', () => {
      const mode = this.modeSelectEl.value;
      this.state.mode = mode;
      this._toggleOllamaWrap();
      this.onSend('SET_MODE', { mode });
    });

    this.ollamaModelSelectEl?.addEventListener('change', () => {
      const model = this.ollamaModelSelectEl.value;
      if (model) {
        this.onSend('SET_OLLAMA_MODEL', { model });
      }
    });

    this.themeSelectEl?.addEventListener('change', () => {
      const theme = this.themeSelectEl.value === 'heroes' ? 'heroes' : 'office';
      this.state.theme = theme;
      this.onThemeChange?.(theme);
      this.showNotice(
        theme === 'heroes'
          ? '🦸 Temática de personagens alterada para: Super-Heróis!'
          : '🏢 Temática de personagens alterada para: Escritório!',
        2800,
      );
    });

    for (const btn of this.speedButtons) {
      btn.addEventListener('click', () => {
        const speed = Number(btn.dataset.speed);
        this.setSpeed(speed);
      });
    }

    this.lazyBossBtnEl?.addEventListener('click', () => {
      this.setLazyBoss(!this.state.lazyBoss);
    });

    this.testCoffeeBtnEl?.addEventListener('click', () => {
      this.onSend('TRIGGER_COFFEE_BREAK', { pauseSeconds: 20 });
    });

    this.shelfBtnEl.addEventListener('click', () => this.openBookshelfModal());

    this.tabBossEl.addEventListener('click', () => this.switchTab('boss'));
    this.tabMessagesEl.addEventListener('click', () => this.switchTab('messages'));

    this.modalCloseEl.addEventListener('click', () => this.closeModal());
    this.modalBackdropEl.addEventListener('click', (e) => {
      if (e.target === this.modalBackdropEl) {
        this.closeModal();
      }
    });
    window.addEventListener('keydown', (e) => {
      if (e.key === 'Escape' && !this.modalBackdropEl.classList.contains('hidden')) {
        this.closeModal();
      }
    });
  }

  switchTab(tab) {
    this.state.activeTab = tab;
    const isBoss = tab === 'boss';
    this.tabBossEl.classList.toggle('active', isBoss);
    this.tabBossEl.setAttribute('aria-selected', String(isBoss));
    this.tabMessagesEl.classList.toggle('active', !isBoss);
    this.tabMessagesEl.setAttribute('aria-selected', String(!isBoss));
    this.panelBossEl.classList.toggle('hidden', !isBoss);
    this.panelMessagesEl.classList.toggle('hidden', isBoss);
  }

  setConnectionStatus(status) {
    this.wsStatusEl.classList.remove('status-connected', 'status-connecting', 'status-disconnected');
    if (status === 'connected') {
      this.wsStatusEl.classList.add('status-connected');
      this.wsStatusTextEl.textContent = 'Conectado';
    } else if (status === 'connecting') {
      this.wsStatusEl.classList.add('status-connecting');
      this.wsStatusTextEl.textContent = 'Conectando...';
    } else {
      this.wsStatusEl.classList.add('status-disconnected');
      this.wsStatusTextEl.textContent = 'Reconectando...';
    }
  }

  setSpeed(speed) {
    this.state.speed = speed;
    for (const btn of this.speedButtons) {
      btn.classList.toggle('active', Number(btn.dataset.speed) === speed);
    }
    this.onSpeedChange?.(speed);
  }

  setLazyBoss(enabled) {
    this.state.lazyBoss = Boolean(enabled);
    if (this.lazyBossBtnEl) {
      this.lazyBossBtnEl.setAttribute('aria-pressed', String(this.state.lazyBoss));
      this.lazyBossBtnEl.classList.toggle('rpg-btn-gold', this.state.lazyBoss);
      this.lazyBossBtnEl.textContent = this.state.lazyBoss
        ? '😴 Chefe Preguiçoso: ON'
        : '😴 Chefe Preguiçoso: OFF';
    }
    this.onLazyBossChange?.(this.state.lazyBoss);
    this.showNotice(
      this.state.lazyBoss
        ? '😴 Chefe Preguiçoso ATIVADO: ele não sai da mesa e chama os agentes na sua sala.'
        : '👑 Chefe Preguiçoso DESATIVADO: o Chefe caminha até a mesa dos agentes.',
      3200,
    );
  }

  setMode(mode) {
    if (!mode) return;
    this.state.mode = mode;
    this.modeSelectEl.value = mode;
    this._toggleOllamaWrap();
  }

  _toggleOllamaWrap() {
    if (!this.ollamaModelWrapEl) return;
    this.ollamaModelWrapEl.classList.toggle('hidden', this.state.mode !== 'ollama');
  }

  setOllamaModels(models, selectedModel = '') {
    if (!this.ollamaModelSelectEl) return;
    const list = Array.isArray(models) ? models : [];
    this.ollamaModelSelectEl.innerHTML = '';
    if (list.length === 0) {
      const opt = document.createElement('option');
      opt.value = '';
      opt.textContent = '(nenhum modelo)';
      this.ollamaModelSelectEl.appendChild(opt);
      return;
    }
    for (const m of list) {
      const opt = document.createElement('option');
      opt.value = m;
      opt.textContent = m;
      if (m === selectedModel) opt.selected = true;
      this.ollamaModelSelectEl.appendChild(opt);
    }
  }

  setPendingQuestion(question) {
    this.state.pendingQuestion = question || null;
    this._renderBossSidebar();
    if (this.state.pendingQuestion) {
      this.switchTab('boss');
    }
  }

  setDeskBook(book) {
    this.state.deskBook = book || null;
    this._renderBossSidebar();
  }

  setArchivedBooks(books) {
    this.state.archivedBooks = Array.isArray(books) ? books : [];
    this.shelfCountEl.textContent = String(this.state.archivedBooks.length);
  }

  /**
   * Exibe a mensagem completa formatada em Markdown na lateral esquerda ao passar o mouse sobre personagem/balão.
   */
  showBubblePreview({ fromId, toId, badge, summary, fullText }) {
    if (!this.hoverReaderEl) return;
    this.activeBubbleHoverId = fromId || null;
    const def = AGENT_BY_ID[fromId];
    const fromName = this.formatAgentName(fromId);
    const toName = toId ? this.formatAgentName(toId) : null;

    if (this.hoverReaderPortraitEl) {
      this.hoverReaderPortraitEl.style.backgroundColor = def?.palette?.shirt || '#2b4475';
      const spriteUrl = `/sprites/${this.state.theme}/${fromId}_portrait.png`;
      this.hoverReaderPortraitEl.innerHTML = `<img src="${spriteUrl}" alt="" style="width:100%;height:100%;object-fit:contain;image-rendering:pixelated;" />`;
    }
    this.hoverReaderSpeakerEl.textContent = toName ? `${fromName} → ${toName}` : fromName;
    this.hoverReaderBadgeEl.textContent = badge || 'Mensagem';
    this.hoverReaderBodyEl.innerHTML = renderMarkdown(fullText || summary || '');
    this.hoverReaderEl.classList.remove('hidden');
  }

  hideBubblePreview(fromId = null) {
    if (!this.hoverReaderEl) return;
    if (fromId && this.activeBubbleHoverId && fromId !== this.activeBubbleHoverId) {
      return;
    }
    this.activeBubbleHoverId = null;
    this.hoverReaderEl.classList.add('hidden');
  }

  showCoffeeBreak(info) {
    if (!this.coffeePanelEl || !info) return;
    const isExact = info.isExact !== false && Number.isFinite(Number(info.pauseSeconds)) && Number(info.pauseSeconds) > 0;
    const pauseSeconds = isExact ? Number(info.pauseSeconds) : null;

    if (isExact && pauseSeconds) {
      const resumeDate = info.resumeAt
        ? new Date(info.resumeAt)
        : new Date(Date.now() + pauseSeconds * 1000);
      this.coffeeResumeAtMs = resumeDate.getTime();
      const resumeTimeStr = resumeDate.toLocaleTimeString('pt-BR');
      const durText = this._formatDuration(pauseSeconds);
      this.coffeeDurationLabelEl.textContent = `Pausa exata: ${durText} (retoma às ${resumeTimeStr})`;
    } else {
      this.coffeeResumeAtMs = null;
      this.coffeeDurationLabelEl.textContent = 'Tempo de retorno não informado pelo Antigravity';
      if (this.coffeeRemainingEl) {
        this.coffeeRemainingEl.textContent = 'Indeterminado';
      }
    }

    this.coffeeMessageEl.innerHTML = renderMarkdown(
      info.message ||
        `### ☕ Limite de tokens exaurido (\`RESOURCE_EXHAUSTED\`)\n\nA equipe foi para a Cafeteria aguardando liberação de cota.`,
    );
    this.coffeePanelEl.classList.remove('hidden');

    this._tickCoffeeClock();
    if (this.coffeeTimer) clearInterval(this.coffeeTimer);
    this.coffeeTimer = setInterval(() => this._tickCoffeeClock(), 1000);
  }

  _formatDuration(totalSec) {
    const h = Math.floor(totalSec / 3600);
    const m = Math.floor((totalSec % 3600) / 60);
    const s = totalSec % 60;
    if (h > 0) return `${h}h ${String(m).padStart(2, '0')}m ${String(s).padStart(2, '0')}s`;
    if (m > 0) return `${m}m ${String(s).padStart(2, '0')}s`;
    return `${s}s`;
  }

  hideCoffeeBreak() {
    if (this.coffeeTimer) {
      clearInterval(this.coffeeTimer);
      this.coffeeTimer = null;
    }
    this.coffeeResumeAtMs = null;
    this.coffeePanelEl?.classList.add('hidden');
  }

  _tickCoffeeClock() {
    const now = new Date();
    const h = now.getHours();
    const m = now.getMinutes();
    const s = now.getSeconds();

    const hourDeg = ((h % 12) + m / 60) * 30;
    const minDeg = (m + s / 60) * 6;
    const secDeg = s * 6;

    this.clockHourHandEl?.setAttribute('transform', `rotate(${hourDeg} 50 50)`);
    this.clockMinuteHandEl?.setAttribute('transform', `rotate(${minDeg} 50 50)`);
    this.clockSecondHandEl?.setAttribute('transform', `rotate(${secDeg} 50 50)`);

    if (this.coffeeDigitalClockEl) {
      this.coffeeDigitalClockEl.textContent = now.toLocaleTimeString('pt-BR');
    }

    if (this.coffeeRemainingEl) {
      if (this.coffeeResumeAtMs) {
        const remSec = Math.max(0, Math.ceil((this.coffeeResumeAtMs - Date.now()) / 1000));
        const hh = Math.floor(remSec / 3600);
        const mm = String(Math.floor((remSec % 3600) / 60)).padStart(2, '0');
        const ss = String(remSec % 60).padStart(2, '0');
        this.coffeeRemainingEl.textContent = hh > 0 ? `${String(hh).padStart(2, '0')}:${mm}:${ss}` : `${mm}:${ss}`;
      } else {
        this.coffeeRemainingEl.textContent = 'Indeterminado';
      }
    }
  }

  showLiveThought({ agentId, thought, kind }) {
    if (!this.liveThoughtStripEl || !thought) return;
    this.liveThoughtAgentId = agentId || null;
    this.liveThoughtAgentEl.textContent = `🧠 ${this.formatAgentName(agentId)}`;
    this.liveThoughtKindEl.textContent = kind === 'tool_call' ? 'Ferramenta' : 'Pensando';
    this.liveThoughtTextEl.innerHTML = renderMarkdown(thought);
    this.liveThoughtStripEl.classList.remove('hidden');
  }

  clearLiveThought(agentId = null) {
    if (!this.liveThoughtStripEl) return;
    if (agentId && this.liveThoughtAgentId && agentId !== this.liveThoughtAgentId) {
      return;
    }
    this.liveThoughtAgentId = null;
    this.liveThoughtStripEl.classList.add('hidden');
  }

  showNotice(message, durationMs = 4500) {
    if (!message) return;
    this.toastEl.textContent = message;
    this.toastEl.classList.remove('hidden');
    if (this.toastTimer) {
      clearTimeout(this.toastTimer);
    }
    this.toastTimer = setTimeout(() => {
      this.toastEl.classList.add('hidden');
    }, durationMs);
  }

  clearLogs() {
    this.state.messageCount = 0;
    this.msgCountEl.textContent = '0';
    this.messagesFeedEl.innerHTML =
      '<div class="empty-state">Nenhuma mensagem ainda. Configure o livro na aba <strong>Chefe &amp; Setup</strong> para começar.</div>';
  }

  /**
   * Adiciona uma mensagem formatada em Markdown ao feed da lateral esquerda.
   */
  addMessageCard({ title, markdown, kind = 'message', timestamp = null }) {
    if (this.state.messageCount === 0) {
      this.messagesFeedEl.innerHTML = '';
    }
    this.state.messageCount += 1;
    this.msgCountEl.textContent = String(this.state.messageCount);

    const card = document.createElement('article');
    card.className = `msg-card msg-${kind}`;

    const header = document.createElement('div');
    header.className = 'msg-card-header';

    const titleEl = document.createElement('span');
    titleEl.className = 'msg-card-title';
    titleEl.textContent = title;

    const timeEl = document.createElement('span');
    timeEl.className = 'msg-card-time';
    const dt = timestamp ? new Date(timestamp) : new Date();
    const hh = String(dt.getHours()).padStart(2, '0');
    const mm = String(dt.getMinutes()).padStart(2, '0');
    const ss = String(dt.getSeconds()).padStart(2, '0');
    timeEl.textContent = `${hh}:${mm}:${ss}`;

    header.append(titleEl, timeEl);

    const body = document.createElement('div');
    body.className = 'md-content';
    body.innerHTML = renderMarkdown(markdown);

    card.append(header, body);
    this.messagesFeedEl.prepend(card);

    while (this.messagesFeedEl.children.length > 80) {
      this.messagesFeedEl.removeChild(this.messagesFeedEl.lastChild);
    }
  }

  formatAgentName(id) {
    const def = AGENT_BY_ID[id];
    if (!def) return id;
    return this.state.theme === 'heroes' ? def.heroName : def.name;
  }

  /**
   * Clicar no Chefe no mapa foca imediatamente a aba Chefe & Setup na lateral esquerda.
   */
  openBossDialog() {
    this.switchTab('boss');
    this._renderBossSidebar();
    const firstInput = this.bossDynamicAreaEl.querySelector('textarea, input');
    if (firstInput) {
      firstInput.focus();
    }
  }

  _renderBossSidebar() {
    if (!this.bossDynamicAreaEl) return;
    this.bossDynamicAreaEl.innerHTML = '';

    if (this.state.pendingQuestion) {
      this._renderBossQuestionPanel(this.state.pendingQuestion);
      return;
    }

    if (this.state.deskBook) {
      this._renderBossReviewPanel(this.state.deskBook);
      return;
    }

    this._renderWriterKitSetupForm();
  }

  _renderBossQuestionPanel(pending) {
    const wrap = document.createElement('div');
    wrap.className = 'wk-form';

    const callout = document.createElement('div');
    callout.className = 'speech-callout md-content';
    callout.innerHTML = renderMarkdown(
      `### ❗ O Chefe aguarda sua resposta\n\n${pending.question || ''}` +
        (pending.context ? `\n\n> ${pending.context}` : ''),
    );
    wrap.appendChild(callout);

    // Se houver prévia de template criado do zero, exibe botão para visualizar antes de aceitar/rejeitar
    if (pending.templatePreview && Array.isArray(pending.templatePreview.files)) {
      const previewBtn = this._makeBtn(
        `👁️ Visualizar Template Criado (${pending.templatePreview.files.length} arquivo(s))`,
        'rpg-btn rpg-btn-gold',
        () => this.openTemplatePreviewModal(pending.templatePreview, pending.questionId),
      );
      wrap.appendChild(previewBtn);
    }

    // Se houver conteúdo completo para inspeção (ementário, capítulos, imagens, PDF), exibe botão para abrir modal integral
    if (pending.inspection) {
      const inspectBtn = this._makeBtn(
        `🔍 Inspecionar Integralmente (${pending.inspection.title || 'Detalhes'})`,
        'rpg-btn rpg-btn-gold',
        () => this.openInspectionModal(pending.inspection, pending.questionId),
      );
      wrap.appendChild(inspectBtn);
    }

    const field = document.createElement('div');
    field.className = 'wk-field';
    const label = document.createElement('label');
    label.textContent = pending.templatePreview
      ? 'Deseja pedir algum ajuste no template? (opcional):'
      : 'Sua resposta ao Chefe:';
    const textarea = document.createElement('textarea');
    textarea.className = 'rpg-textarea';
    textarea.rows = 4;
    textarea.placeholder = pending.templatePreview
      ? 'Ex.: Quero margens de 3cm e fonte mais formal, ou clique em Aceitar Template.'
      : 'Ex.: Aprovado! Pode seguir com a produção dos capítulos.';
    field.append(label, textarea);
    wrap.appendChild(field);

    const actions = document.createElement('div');
    actions.className = 'wk-actions-row';

    const approveQuickBtn = this._makeBtn(
      pending.templatePreview ? '✅ Aceitar Template' : '✅ Aprovar e continuar',
      'rpg-btn rpg-btn-green',
      () => {
        this.onSend('USER_REPLY', {
          questionId: pending.questionId,
          text: pending.templatePreview
            ? 'Aceito o template criado! Pode seguir.'
            : 'Aprovado! Pode seguir com a produção.',
        });
      },
    );

    const sendBtn = this._makeBtn(
      pending.templatePreview ? '✏️ Solicitar Ajustes' : 'Enviar Resposta',
      'rpg-btn rpg-btn-gold',
      () => {
        const text = textarea.value.trim();
        if (!text) {
          this.showNotice(
            pending.templatePreview
              ? 'Descreva o ajuste desejado no template ou clique em Aceitar Template.'
              : 'Digite sua resposta antes de enviar.',
          );
          return;
        }
        this.onSend('USER_REPLY', {
          questionId: pending.questionId,
          text: pending.templatePreview ? `Ajustar template: ${text}` : text,
        });
      },
    );

    actions.append(approveQuickBtn, sendBtn);
    wrap.appendChild(actions);
    this.bossDynamicAreaEl.appendChild(wrap);
  }

  /**
   * Modal para visualizar os arquivos e DNA do template criado do zero antes de aceitar ou rejeitar.
   */
  openTemplatePreviewModal(preview, questionId = null) {
    if (!preview || !Array.isArray(preview.files)) return;
    this._openModal({ icon: '🎨', title: preview.title || 'Pré-visualização do Template LaTeX' });

    const dna = preview.dna || {};
    const dnaBox = document.createElement('div');
    dnaBox.className = 'speech-callout md-content';
    dnaBox.innerHTML = renderMarkdown(
      `**DNA do Template:**\n` +
        `- **Comandos:** \`${(dna.allowed_commands || []).join('`, `') || 'Padrão'}\`\n` +
        `- **Ambientes:** \`${(dna.allowed_environments || []).join('`, `') || 'Padrão'}\`\n` +
        `- **Cores:** \`${(dna.official_colors || []).join('`, `') || 'Padrão'}\``,
    );
    this.modalBodyEl.appendChild(dnaBox);

    const tabsRow = document.createElement('div');
    tabsRow.className = 'template-tabs';
    const codePre = document.createElement('pre');
    codePre.className = 'template-code-view';
    const codeEl = document.createElement('code');
    codePre.appendChild(codeEl);

    const selectFile = (idx) => {
      const f = preview.files[idx];
      if (!f) return;
      codeEl.textContent = f.content || '';
      Array.from(tabsRow.children).forEach((btn, i) => {
        btn.classList.toggle('active', i === idx);
      });
    };

    preview.files.forEach((f, idx) => {
      const tabBtn = this._makeBtn(f.path, 'rpg-btn rpg-btn-sm', () => selectFile(idx));
      tabsRow.appendChild(tabBtn);
    });

    this.modalBodyEl.append(tabsRow, codePre);
    selectFile(0);

    const closeBtn = this._makeBtn('Fechar', 'rpg-btn rpg-btn-secondary', () => this.closeModal());
    if (questionId) {
      const acceptBtn = this._makeBtn('✅ Aceitar Template e Continuar', 'rpg-btn rpg-btn-green', () => {
        this.onSend('USER_REPLY', {
          questionId,
          text: 'Aceito o template criado! Pode seguir.',
        });
        this.closeModal();
      });
      this.modalFooterEl.append(closeBtn, acceptBtn);
    } else {
      this.modalFooterEl.append(closeBtn);
    }
  }

  /**
   * Modal para inspeção integral de ementário, capítulos, imagens ou PDF apresentados pelo Chefe.
   */
  openInspectionModal(inspection, questionId = null) {
    if (!inspection) return;
    this._openModal({ icon: '🔍', title: inspection.title || 'Inspeção Integral' });

    if (inspection.markdown) {
      const mdBox = document.createElement('div');
      mdBox.className = 'inspection-md-box md-content';
      mdBox.innerHTML = renderMarkdown(inspection.markdown);
      this.modalBodyEl.appendChild(mdBox);
    }

    if (Array.isArray(inspection.images) && inspection.images.length > 0) {
      const gallery = document.createElement('div');
      gallery.className = 'inspection-gallery';
      for (const img of inspection.images) {
        const fig = document.createElement('figure');
        fig.className = 'inspection-figure';
        const el = document.createElement('img');
        el.src = typeof img === 'string' ? img : img.url;
        el.alt = typeof img === 'string' ? 'Imagem do livro' : (img.caption || 'Imagem do livro');
        fig.appendChild(el);
        if (typeof img !== 'string' && img.caption) {
          const cap = document.createElement('figcaption');
          cap.textContent = img.caption;
          fig.appendChild(cap);
        }
        gallery.appendChild(fig);
      }
      this.modalBodyEl.appendChild(gallery);
    }

    if (inspection.pdfUrl) {
      const iframe = document.createElement('iframe');
      iframe.className = 'book-pdf-iframe';
      iframe.src = `${inspection.pdfUrl}#view=FitH`;
      iframe.title = inspection.title || 'Pré-visualização PDF';
      this.modalBodyEl.appendChild(iframe);
    }

    if (Array.isArray(inspection.files) && inspection.files.length > 0) {
      const tabsRow = document.createElement('div');
      tabsRow.className = 'template-tabs';
      const pre = document.createElement('pre');
      pre.className = 'template-code-view';
      const code = document.createElement('code');
      pre.appendChild(code);

      const selectIdx = (idx) => {
        const f = inspection.files[idx];
        if (!f) return;
        code.textContent = f.content || '';
        Array.from(tabsRow.children).forEach((b, i) => b.classList.toggle('active', i === idx));
      };
      inspection.files.forEach((f, idx) => {
        tabsRow.appendChild(this._makeBtn(f.path, 'rpg-btn rpg-btn-sm', () => selectIdx(idx)));
      });
      this.modalBodyEl.append(tabsRow, pre);
      selectIdx(0);
    }

    const closeBtn = this._makeBtn('Fechar', 'rpg-btn rpg-btn-secondary', () => this.closeModal());
    if (questionId) {
      const approveBtn = this._makeBtn('✅ Aprovar e Continuar', 'rpg-btn rpg-btn-green', () => {
        this.onSend('USER_REPLY', {
          questionId,
          text: 'Aprovado! Pode seguir com a produção.',
        });
        this.closeModal();
      });
      this.modalFooterEl.append(closeBtn, approveBtn);
    } else {
      this.modalFooterEl.appendChild(closeBtn);
    }
  }

  /**
   * Modal simulador de livro aberto para inspecionar o PDF compilado online antes de arquivar.
   */
  openBookPdfModal(book) {
    if (!book) return;
    const bookId = book.bookId || book.id;
    const pdfUrl = book.pdfUrl || (bookId ? `/api/books/${encodeURIComponent(bookId)}/pdf` : null);
    this._openModal({
      icon: '📖',
      title: `Leitura do Livro — ${book.title || bookId || 'WriterKit'}`,
    });

    const stage = document.createElement('div');
    stage.className = 'book-simulator-stage';

    const cover = document.createElement('div');
    cover.className = 'book-simulator-binding';

    const headerBar = document.createElement('div');
    headerBar.className = 'book-simulator-header';
    const methodLabel = book.pdfCompileMethod && book.pdfCompileMethod !== 'none'
      ? `Compilado via ${book.pdfCompileMethod}`
      : 'Compilação LaTeX';
    headerBar.innerHTML = `<span><strong>${book.title || 'Livro'}</strong> · v${book.version || 1}</span><span>${methodLabel}</span>`;
    cover.appendChild(headerBar);

    if (book.hasPdf && pdfUrl) {
      const pageWrap = document.createElement('div');
      pageWrap.className = 'book-simulator-page-wrap';
      const spine = document.createElement('div');
      spine.className = 'book-simulator-spine';
      const iframe = document.createElement('iframe');
      iframe.className = 'book-pdf-iframe';
      iframe.src = `${pdfUrl}#view=FitH&toolbar=1`;
      iframe.title = `PDF de ${book.title || 'Livro'}`;
      pageWrap.append(spine, iframe);
      cover.appendChild(pageWrap);
    } else {
      const noticeBox = document.createElement('div');
      noticeBox.className = 'speech-callout md-content';
      noticeBox.innerHTML = renderMarkdown(
        `### ⚠️ PDF não disponível para leitura online\n\n` +
          `${book.pdfCompileNotice || 'Nenhum ambiente TeX (TeX Live / MiKTeX) foi detectado nesta máquina.'}\n\n` +
          `Os arquivos fonte LaTeX (\`main.tex\`, \`chapters/\`, \`configs/\`, \`templates/\`) estão prontos para download no pacote \`.zip\`.`,
      );
      cover.appendChild(noticeBox);
    }

    stage.appendChild(cover);
    this.modalBodyEl.appendChild(stage);

    const closeBtn = this._makeBtn('Fechar', 'rpg-btn rpg-btn-secondary', () => this.closeModal());
    const dlBtn = this._makeBtn('⬇ Baixar Pacote (.zip)', 'rpg-btn rpg-btn-gold', () => {
      this._triggerDownload(book);
    });
    if (book.hasPdf && pdfUrl) {
      const openTabBtn = this._makeBtn('↗ Abrir PDF em nova aba', 'rpg-btn', () => {
        window.open(pdfUrl, '_blank', 'noopener,noreferrer');
      });
      this.modalFooterEl.append(closeBtn, openTabBtn, dlBtn);
    } else {
      this.modalFooterEl.append(closeBtn, dlBtn);
    }
  }

  /**
   * Modal com o Relatório de Auditoria completo (linha do tempo de todos os agentes).
   */
  async openAuditReportModal(book) {
    if (!book) return;
    const bookId = book.bookId || book.id;
    const reportUrl = book.auditReportUrl || (bookId ? `/api/books/${encodeURIComponent(bookId)}/audit-report` : null);
    this._openModal({
      icon: '📋',
      title: `Relatório de Auditoria — ${book.title || bookId || 'Livro'}`,
    });

    const contentBox = document.createElement('div');
    contentBox.className = 'inspection-md-box md-content';
    contentBox.textContent = 'Carregando linha do tempo completa de auditoria...';
    this.modalBodyEl.appendChild(contentBox);

    const closeBtn = this._makeBtn('Fechar', 'rpg-btn rpg-btn-secondary', () => this.closeModal());
    const dlReportBtn = this._makeBtn('⬇ Baixar Relatório (.md)', 'rpg-btn rpg-btn-gold', () => {
      if (!reportUrl) return;
      const a = document.createElement('a');
      a.href = `${reportUrl}?download=1`;
      a.download = `${bookId || 'writerkit'}-audit-report.md`;
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
    });
    this.modalFooterEl.append(closeBtn, dlReportBtn);

    if (!reportUrl) {
      contentBox.textContent = 'Relatório de auditoria indisponível para este livro.';
      return;
    }
    try {
      const resp = await fetch(reportUrl);
      if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
      const data = await resp.json();
      contentBox.innerHTML = renderMarkdown(data.markdown || '_Relatório vazio._');
    } catch (err) {
      contentBox.innerHTML = renderMarkdown(
        `⚠️ Não foi possível carregar o relatório de auditoria (\`${err.message}\`).`,
      );
    }
  }

  _renderBossReviewPanel(book) {
    const bookId = book.bookId || book.id;
    const wrap = document.createElement('div');
    wrap.className = 'wk-form';

    const texWarning = !book.hasPdf && book.pdfCompileNotice
      ? `\n\n> ⚠️ **Compilação PDF:** ${book.pdfCompileNotice}`
      : (book.hasPdf ? `\n\n> ✅ **PDF compilado** (${book.pdfCompileMethod || 'LaTeX'}) — clique em **📖 Folhear Livro (PDF)** para inspecionar antes de aprovar.` : '');

    const callout = document.createElement('div');
    callout.className = 'speech-callout md-content';
    callout.innerHTML = renderMarkdown(
      `### 📘 Livro pronto sobre a mesa!\n\n` +
        `**${book.title || 'Sem título'}** (v${book.version || 1})\n\n` +
        `${book.summary || ''}${texWarning}\n\n` +
        `Você pode **folhear o PDF**, baixar o pacote (\`.zip\`), pedir ajustes à equipe ou aprovar e arquivar na prateleira (gerando o **Relatório de Auditoria** completo).`,
    );
    wrap.appendChild(callout);

    const field = document.createElement('div');
    field.className = 'wk-field';
    const label = document.createElement('label');
    label.textContent = 'Comentário de revisão para o Chefe (opcional):';
    const textarea = document.createElement('textarea');
    textarea.className = 'rpg-textarea';
    textarea.rows = 3;
    textarea.placeholder = 'Ex.: Detalhe melhor o Capítulo 2 com mais exemplos práticos.';
    field.append(label, textarea);
    wrap.appendChild(field);

    const actions = document.createElement('div');
    actions.className = 'wk-actions';

    const readBookBtn = this._makeBtn('📖 Folhear Livro (PDF)', 'rpg-btn rpg-btn-gold', () => {
      this.openBookPdfModal(book);
    });

    const downloadBtn = this._makeBtn('⬇ Baixar Livro (.zip)', 'rpg-btn', () => {
      this._triggerDownload(book);
    });

    const feedbackBtn = this._makeBtn('✏️ Enviar Comentário de Revisão', 'rpg-btn', () => {
      const comment = textarea.value.trim();
      if (!comment) {
        this.showNotice('Escreva um comentário antes de pedir revisão.');
        return;
      }
      this.onSend('USER_BOOK_FEEDBACK', { bookId, comment });
    });

    const archiveBtn = this._makeBtn(
      '✅ Aprovar e Arquivar (+ Relatório de Auditoria)',
      'rpg-btn rpg-btn-green',
      () => {
        this.onSend('USER_APPROVE_ARCHIVE', { bookId });
      },
    );

    actions.append(readBookBtn, downloadBtn, feedbackBtn, archiveBtn);
    wrap.appendChild(actions);
    this.bossDynamicAreaEl.appendChild(wrap);
  }

  _renderWriterKitSetupForm() {
    const form = document.createElement('form');
    form.className = 'wk-form';

    const intro = document.createElement('div');
    intro.className = 'speech-callout md-content';
    intro.innerHTML = renderMarkdown(
      `**Editor-Chefe:** Antes de iniciar a produção, informe **todos** os parâmetros do **WriterKit** abaixo para eu alinhar a equipe.`,
    );
    form.appendChild(intro);

    // 1. Título
    const titleInput = document.createElement('input');
    titleInput.type = 'text';
    titleInput.className = 'rpg-input';
    titleInput.placeholder = 'Ex.: Algoritmos e Estruturas de Dados em Python';
    titleInput.required = true;
    form.appendChild(this._wrapField('1. Nome / Título do livro ou projeto *', titleInput));

    // 2. Tipo de obra
    const typeSelect = this._makeSelect(BOOK_TYPES, BOOK_TYPES[0]);
    form.appendChild(this._wrapField('2. Tipo de obra *', typeSelect));

    // 3. Tom de escrita
    const toneSelect = this._makeSelect(WRITING_TONES, WRITING_TONES[3]);
    form.appendChild(this._wrapField('3. Tom principal da escrita *', toneSelect));

    // 4. Template LaTeX (Criar do zero vs Enviar existente)
    const templateModeSelect = document.createElement('select');
    templateModeSelect.className = 'rpg-select';
    templateModeSelect.innerHTML = `
      <option value="create" selected>🎨 Criar um template LaTeX do zero (com pré-visualização)</option>
      <option value="existing">📂 Já possuo um template (enviar arquivos/diretório)</option>
    `;

    const uploadedTemplateFiles = {};
    const existingTemplateBox = document.createElement('div');
    existingTemplateBox.className = 'template-upload-box hidden';

    const uploadStatus = document.createElement('div');
    uploadStatus.className = 'template-upload-status';
    uploadStatus.textContent = 'Nenhum arquivo selecionado ainda.';

    const readSelectedFiles = async (fileList) => {
      const allowed = /\.(tex|cls|sty|bib)$/i;
      let count = 0;
      for (const file of Array.from(fileList || [])) {
        const rel = file.webkitRelativePath || file.name;
        if (!allowed.test(rel)) continue;
        try {
          uploadedTemplateFiles[rel] = await file.text();
          count += 1;
        } catch {
          // ignora erro de leitura isolado
        }
      }
      const keys = Object.keys(uploadedTemplateFiles);
      if (keys.length > 0) {
        uploadStatus.textContent = `✔ ${keys.length} arquivo(s) pronto(s): ${keys.slice(0, 3).join(', ')}${keys.length > 3 ? '...' : ''}`;
      } else if (count === 0) {
        uploadStatus.textContent = '⚠ Selecione arquivos .tex, .cls, .sty ou .bib.';
      }
    };

    const filesInput = document.createElement('input');
    filesInput.type = 'file';
    filesInput.multiple = true;
    filesInput.accept = '.tex,.cls,.sty,.bib';
    filesInput.className = 'hidden';
    filesInput.addEventListener('change', () => readSelectedFiles(filesInput.files));

    const dirInput = document.createElement('input');
    dirInput.type = 'file';
    dirInput.multiple = true;
    dirInput.setAttribute('webkitdirectory', '');
    dirInput.setAttribute('directory', '');
    dirInput.className = 'hidden';
    dirInput.addEventListener('change', () => readSelectedFiles(dirInput.files));

    const uploadBtnsRow = document.createElement('div');
    uploadBtnsRow.className = 'wk-actions-row';
    uploadBtnsRow.append(
      this._makeBtn('📄 Selecionar Arquivos', 'rpg-btn rpg-btn-sm', () => filesInput.click()),
      this._makeBtn('📁 Selecionar Diretório', 'rpg-btn rpg-btn-sm', () => dirInput.click()),
    );

    const templatePathInput = document.createElement('input');
    templatePathInput.type = 'text';
    templatePathInput.className = 'rpg-input';
    templatePathInput.placeholder = 'Ou informe o caminho local (ex.: /home/usuario/template)';

    existingTemplateBox.append(filesInput, dirInput, uploadBtnsRow, templatePathInput, uploadStatus);

    templateModeSelect.addEventListener('change', () => {
      existingTemplateBox.classList.toggle('hidden', templateModeSelect.value !== 'existing');
    });

    form.append(
      this._wrapField('4. Template LaTeX *', templateModeSelect),
      existingTemplateBox,
    );

    // 5. Idioma + Padrão bibliográfico
    const rowLang = document.createElement('div');
    rowLang.className = 'wk-row-2';
    const langSelect = this._makeSelect(['pt-BR', 'en-US', 'es-ES'], 'pt-BR');
    const stdSelect = this._makeSelect(['ABNT', 'IEEE', 'APA', 'ACM'], 'ABNT');
    rowLang.append(
      this._wrapField('5. Idioma *', langSelect),
      this._wrapField('Padrão bibliográfico *', stdSelect),
    );
    form.appendChild(rowLang);

    // 5. Código-fonte? + Linguagem
    const hasCodeCheck = document.createElement('input');
    hasCodeCheck.type = 'checkbox';
    hasCodeCheck.checked = true;
    const hasCodeLabel = document.createElement('label');
    hasCodeLabel.className = 'wk-check-item';
    hasCodeLabel.append(hasCodeCheck, document.createTextNode('O livro terá exemplos de código-fonte'));

    const codeLangSelect = this._makeSelect(CODE_LANGUAGES, 'Python');
    const codeLangWrap = this._wrapField('Linguagem de programação principal *', codeLangSelect);
    hasCodeCheck.addEventListener('change', () => {
      codeLangWrap.classList.toggle('hidden', !hasCodeCheck.checked);
    });
    form.append(this._wrapField('5. Exemplos de código', hasCodeLabel), codeLangWrap);

    // 6. Fontes bibliográficas (checkboxes)
    const bibGrid = document.createElement('div');
    bibGrid.className = 'wk-checkbox-grid';
    const bibInputs = [];
    for (const bib of BIBLIOGRAPHY_TYPES) {
      const cb = document.createElement('input');
      cb.type = 'checkbox';
      cb.value = bib;
      cb.checked = bib === 'Livros' || bib === 'Artigos Científicos';
      bibInputs.push(cb);
      const item = document.createElement('label');
      item.className = 'wk-check-item';
      item.append(cb, document.createTextNode(bib));
      bibGrid.appendChild(item);
    }
    form.appendChild(this._wrapField('6. Fontes bibliográficas permitidas *', bibGrid));

    // 7. Densidade dos capítulos + Quantidade de capítulos
    const densitySelect = this._makeSelect(WRITING_DENSITIES, WRITING_DENSITIES[2]);
    const numChaptersInput = document.createElement('input');
    numChaptersInput.type = 'number';
    numChaptersInput.min = '1';
    numChaptersInput.max = '30';
    numChaptersInput.className = 'rpg-input';
    numChaptersInput.placeholder = 'Ex.: 8 (opcional — deixe vazio para o Planejamento sugerir)';
    form.append(
      this._wrapField('7. Densidade de escrita dos capítulos *', densitySelect),
      this._wrapField('8. Quantidade de capítulos desejada', numChaptersInput),
    );

    // 9. Observações / Escopo
    const notesArea = document.createElement('textarea');
    notesArea.className = 'rpg-textarea';
    notesArea.rows = 3;
    notesArea.placeholder = 'Público-alvo, tópicos obrigatórios, requisitos especiais...';
    form.appendChild(this._wrapField('9. Escopo / Observações adicionais', notesArea));

    // Botões
    const actions = document.createElement('div');
    actions.className = 'wk-actions';

    const submitBtn = this._makeBtn('👑 Enviar Configuração ao Chefe', 'rpg-btn rpg-btn-gold', () => {
      const bookTitle = titleInput.value.trim();
      const bibliographyTypes = bibInputs.filter((c) => c.checked).map((c) => c.value);
      if (!bookTitle) {
        this.showNotice('Informe o nome/título do livro antes de enviar ao Chefe.');
        titleInput.focus();
        return;
      }
      if (bibliographyTypes.length === 0) {
        this.showNotice('Selecione pelo menos um tipo de fonte bibliográfica.');
        return;
      }
      const templateMode = templateModeSelect.value;
      const templatePath = templatePathInput.value.trim();
      const hasUploadedTemplates = Object.keys(uploadedTemplateFiles).length > 0;
      if (templateMode === 'existing' && !hasUploadedTemplates && !templatePath) {
        this.showNotice('Envie os arquivos/diretório do seu template ou informe o caminho local.');
        return;
      }

      const config = {
        bookTitle,
        bookType: typeSelect.value,
        writingTone: toneSelect.value,
        templateMode,
        templatePath,
        templateFiles: hasUploadedTemplates ? { ...uploadedTemplateFiles } : null,
        language: langSelect.value,
        bibliographyStandard: stdSelect.value,
        hasCode: hasCodeCheck.checked,
        codeLanguage: hasCodeCheck.checked ? codeLangSelect.value : 'Nenhum',
        bibliographyTypes,
        writingDensity: densitySelect.value,
        numChapters: numChaptersInput.value.trim() ? Number(numChaptersInput.value.trim()) : null,
        extraNotes: notesArea.value.trim(),
      };

      this.onSend('USER_COMMAND', { text: bookTitle, config });
      this.switchTab('messages');
    });

    const sampleBtn = this._makeBtn('⚡ Preencher Exemplo Rápido', 'rpg-btn', () => {
      titleInput.value = 'Guia Prático de Python Assíncrono com FastAPI';
      typeSelect.value = BOOK_TYPES[0];
      toneSelect.value = WRITING_TONES[3];
      langSelect.value = 'pt-BR';
      stdSelect.value = 'ABNT';
      hasCodeCheck.checked = true;
      codeLangWrap.classList.remove('hidden');
      codeLangSelect.value = 'Python';
      densitySelect.value = WRITING_DENSITIES[1];
      notesArea.value = 'Foco em desenvolvedores intermediários, com exemplos testáveis e diagramas TikZ.';
    });

    actions.append(submitBtn, sampleBtn);
    form.appendChild(actions);

    form.addEventListener('submit', (e) => {
      e.preventDefault();
      submitBtn.click();
    });

    this.bossDynamicAreaEl.appendChild(form);
  }

  _wrapField(labelText, controlEl) {
    const div = document.createElement('div');
    div.className = 'wk-field';
    const lbl = document.createElement('span');
    lbl.className = 'wk-field-label';
    lbl.textContent = labelText;
    div.append(lbl, controlEl);
    return div;
  }

  _makeSelect(options, defaultValue) {
    const sel = document.createElement('select');
    sel.className = 'rpg-select';
    for (const optText of options) {
      const opt = document.createElement('option');
      opt.value = optText;
      opt.textContent = optText;
      if (optText === defaultValue) opt.selected = true;
      sel.appendChild(opt);
    }
    return sel;
  }

  closeModal() {
    this.modalBackdropEl.classList.add('hidden');
    this.modalBodyEl.innerHTML = '';
    this.modalFooterEl.innerHTML = '';
  }

  _openModal({ icon, title }) {
    this.modalIconEl.textContent = icon;
    this.modalTitleEl.textContent = title;
    this.modalBodyEl.innerHTML = '';
    this.modalFooterEl.innerHTML = '';
    this.modalBackdropEl.classList.remove('hidden');
  }

  /**
   * Interação ao clicar no livro sobre a Mesa de Entrega.
   */
  openDeskBookModal(book) {
    if (!book) return;
    this._openModal({ icon: '📘', title: book.title || 'Livro Pronto na Mesa' });

    const pdfBadge = document.createElement('div');
    pdfBadge.innerHTML = book.hasPdf
      ? '<span class="badge badge-pdf">✔ Contém PDF (main.pdf) + fontes LaTeX (.zip)</span>'
      : '<span class="badge badge-nopdf">ℹ Pacote completo com fontes (.zip)</span>';
    this.modalBodyEl.appendChild(pdfBadge);

    if (book.summary) {
      const summaryBox = document.createElement('div');
      summaryBox.className = 'speech-callout md-content';
      summaryBox.innerHTML = renderMarkdown(book.summary);
      this.modalBodyEl.appendChild(summaryBox);
    }

    const talkBtn = this._makeBtn('👑 Revisar / Arquivar na lateral', 'rpg-btn', () => {
      this.closeModal();
      this.openBossDialog();
    });

    const downloadBtn = this._makeBtn('⬇ Baixar (.zip + PDF)', 'rpg-btn rpg-btn-gold', () => {
      this._triggerDownload(book);
    });

    this.modalFooterEl.append(talkBtn, downloadBtn);
  }

  /**
   * Interação ao clicar na Prateleira de Arquivo (somente leitura).
   */
  openBookshelfModal() {
    this._openModal({
      icon: '📚',
      title: `Prateleira de Arquivo (${this.state.archivedBooks.length})`,
    });

    const notice = document.createElement('div');
    notice.className = 'archive-notice';
    notice.textContent =
      '🔒 Arquivo somente leitura: livros arquivados na prateleira permanecem disponíveis para download, mas não podem mais ser enviados de volta ao Chefe para revisão.';
    this.modalBodyEl.appendChild(notice);

    if (this.state.archivedBooks.length === 0) {
      const empty = document.createElement('div');
      empty.className = 'empty-state';
      empty.textContent = 'Nenhum livro arquivado ainda. Aprove um livro sobre a mesa do Chefe para guardá-lo aqui.';
      this.modalBodyEl.appendChild(empty);
    } else {
      for (const book of this.state.archivedBooks) {
        const card = document.createElement('div');
        card.className = 'book-card';

        const info = document.createElement('div');
        info.className = 'book-card-info';

        const title = document.createElement('div');
        title.className = 'book-card-title';
        title.textContent = book.title || book.bookId || 'Livro Arquivado';

        const meta = document.createElement('div');
        meta.className = 'book-card-meta';
        const pdfText = book.hasPdf ? 'Com PDF + fontes (.zip)' : 'Fontes (.zip)';
        const when = book.archivedAt ? ` • Arquivado em ${new Date(book.archivedAt).toLocaleString('pt-BR')}` : '';
        meta.textContent = `${pdfText}${when}`;

        info.append(title, meta);

        const cardActions = document.createElement('div');
        cardActions.className = 'book-card-actions';

        if (book.hasPdf) {
          const readBtn = this._makeBtn('📖 PDF', 'rpg-btn rpg-btn-sm', () => {
            this.openBookPdfModal(book);
          });
          cardActions.appendChild(readBtn);
        }

        if (book.hasAuditReport || book.auditReportUrl) {
          const auditBtn = this._makeBtn('📋 Auditoria', 'rpg-btn rpg-btn-sm', () => {
            this.openAuditReportModal(book);
          });
          cardActions.appendChild(auditBtn);
        }

        const dlBtn = this._makeBtn('⬇ .zip', 'rpg-btn rpg-btn-sm rpg-btn-gold', () => {
          this._triggerDownload(book);
        });
        cardActions.appendChild(dlBtn);

        card.append(info, cardActions);
        this.modalBodyEl.appendChild(card);
      }
    }

    const closeBtn = this._makeBtn('Fechar', 'rpg-btn rpg-btn-secondary', () => this.closeModal());
    this.modalFooterEl.appendChild(closeBtn);
  }

  _triggerDownload(book) {
    const bookId = book.bookId || book.id;
    const url = book.downloadUrl || (bookId ? `/api/books/${encodeURIComponent(bookId)}/download` : null);
    if (!url) {
      this.showNotice('URL de download indisponível para este livro.');
      return;
    }
    const a = document.createElement('a');
    a.href = url;
    a.download = `${bookId || 'writerkit-book'}.zip`;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
  }

  _makeBtn(label, className, onClick) {
    const btn = document.createElement('button');
    btn.type = 'button';
    btn.className = className;
    btn.textContent = label;
    btn.addEventListener('click', onClick);
    return btn;
  }
}
