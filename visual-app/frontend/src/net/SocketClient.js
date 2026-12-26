/**
 * Cliente WebSocket com reconexão exponencial para o Visual WriterKit.
 * Conecta automaticamente em ws(s)://${window.location.host}/ws.
 */
export class SocketClient {
  constructor() {
    this.ws = null;
    this.listeners = new Map();
    this.statusListeners = new Set();
    this.reconnectAttempt = 0;
    this.reconnectTimer = null;
    this.manualClose = false;
    this.status = 'disconnected';
  }

  getUrl() {
    const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
    return `${protocol}//${window.location.host}/ws`;
  }

  connect() {
    this.manualClose = false;
    if (this.reconnectTimer) {
      clearTimeout(this.reconnectTimer);
      this.reconnectTimer = null;
    }

    this._setStatus('connecting');

    try {
      this.ws = new WebSocket(this.getUrl());
    } catch (err) {
      console.error('[SocketClient] Falha ao criar WebSocket:', err);
      this._scheduleReconnect();
      return;
    }

    this.ws.addEventListener('open', () => {
      this.reconnectAttempt = 0;
      this._setStatus('connected');
    });

    this.ws.addEventListener('message', (event) => {
      try {
        const data = JSON.parse(event.data);
        if (data && typeof data.type === 'string') {
          this._emit(data.type, data);
          this._emit('*', data);
        }
      } catch (err) {
        console.warn('[SocketClient] Mensagem JSON inválida:', event.data, err);
      }
    });

    this.ws.addEventListener('close', () => {
      this._setStatus('disconnected');
      if (!this.manualClose) {
        this._scheduleReconnect();
      }
    });

    this.ws.addEventListener('error', () => {
      // O evento 'close' disparará em seguida e cuidará da reconexão.
    });
  }

  disconnect() {
    this.manualClose = true;
    if (this.reconnectTimer) {
      clearTimeout(this.reconnectTimer);
      this.reconnectTimer = null;
    }
    if (this.ws) {
      this.ws.close();
      this.ws = null;
    }
  }

  send(type, payload = {}) {
    const message = { type, ...payload };
    if (!this.ws || this.ws.readyState !== WebSocket.OPEN) {
      console.warn('[SocketClient] WebSocket não está conectado. Mensagem ignorada:', message);
      return false;
    }
    this.ws.send(JSON.stringify(message));
    return true;
  }

  on(eventType, handler) {
    if (!this.listeners.has(eventType)) {
      this.listeners.set(eventType, new Set());
    }
    this.listeners.get(eventType).add(handler);
    return () => {
      this.listeners.get(eventType)?.delete(handler);
    };
  }

  onStatus(handler) {
    this.statusListeners.add(handler);
    handler(this.status);
    return () => this.statusListeners.delete(handler);
  }

  _emit(eventType, data) {
    const set = this.listeners.get(eventType);
    if (!set) return;
    for (const handler of set) {
      try {
        handler(data);
      } catch (err) {
        console.error(`[SocketClient] Erro no listener de ${eventType}:`, err);
      }
    }
  }

  _setStatus(nextStatus) {
    this.status = nextStatus;
    for (const handler of this.statusListeners) {
      try {
        handler(nextStatus);
      } catch (err) {
        console.error('[SocketClient] Erro no listener de status:', err);
      }
    }
  }

  _scheduleReconnect() {
    const delayMs = Math.min(15000, 1000 * Math.pow(2, this.reconnectAttempt));
    this.reconnectAttempt += 1;
    this.reconnectTimer = setTimeout(() => {
      this.connect();
    }, delayMs);
  }
}
