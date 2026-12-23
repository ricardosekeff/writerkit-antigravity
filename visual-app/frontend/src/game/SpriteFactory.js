import { AGENT_DEFS } from '../config/agents.js';

/**
 * Gera proceduralmente todos os tiles 32x32, mobílias 16-bit e spritesheets
 * dos 10 personagens no estilo SNES (Zelda: A Link to the Past), sem blur.
 */
export class SpriteFactory {
  static generateAll(scene) {
    if (scene.textures.exists('floor-wood-0')) {
      return; // Já gerado
    }

    this.generateFloorTiles(scene);
    this.generateWallTiles(scene);
    this.generateFurniture(scene);
    this.generateIconsAndBook(scene);

    for (const agent of AGENT_DEFS) {
      this.generateCharacterSheet(scene, agent);
    }
  }

  static _createCanvas(width, height) {
    const canvas = document.createElement('canvas');
    canvas.width = width;
    canvas.height = height;
    const ctx = canvas.getContext('2d');
    ctx.imageSmoothingEnabled = false;
    return { canvas, ctx };
  }

  static _rect(ctx, x, y, w, h, color) {
    ctx.fillStyle = color;
    ctx.fillRect(Math.floor(x), Math.floor(y), Math.floor(w), Math.floor(h));
  }

  static _addTexture(scene, key, canvas) {
    scene.textures.addCanvas(key, canvas);
  }

  static _addSpriteSheet(scene, key, canvas, frameWidth, frameHeight) {
    scene.textures.addSpriteSheet(key, canvas, {
      frameWidth,
      frameHeight,
    });
  }

  static generateFloorTiles(scene) {
    // 2 variações de piso de tábuas de madeira quente (Salão da Redação)
    for (let variant = 0; variant < 2; variant++) {
      const { canvas, ctx } = this._createCanvas(32, 32);
      this._rect(ctx, 0, 0, 32, 32, '#c7965c');

      // Tábuas horizontais alternadas
      const plankColors = ['#cf9f63', '#c28f55', '#cc9a5e', '#bd8a50'];
      for (let i = 0; i < 4; i++) {
        const y = i * 8;
        this._rect(ctx, 0, y, 32, 7, plankColors[(i + variant) % 4]);
        // Junta inferior
        this._rect(ctx, 0, y + 7, 32, 1, '#9c6d3c');
        // Brilho sutil no topo da tábua
        this._rect(ctx, 0, y, 32, 1, '#dba96e');
        // Junta vertical deslocada
        const seamX = ((i * 11 + variant * 7 + 5) % 26) + 3;
        this._rect(ctx, seamX, y, 1, 7, '#9c6d3c');
        // Pregos sutis
        this._rect(ctx, seamX - 2, y + 3, 1, 1, '#855a2e');
        this._rect(ctx, seamX + 2, y + 3, 1, 1, '#855a2e');
      }
      this._addTexture(scene, `floor-wood-${variant}`, canvas);
    }

    // Piso da Sala do Chefe (madeira nobre mais escura para borda do tapete)
    {
      const { canvas, ctx } = this._createCanvas(32, 32);
      this._rect(ctx, 0, 0, 32, 32, '#8f5d38');
      for (let i = 0; i < 4; i++) {
        const y = i * 8;
        this._rect(ctx, 0, y, 32, 7, i % 2 === 0 ? '#99653e' : '#8a5733');
        this._rect(ctx, 0, y + 7, 32, 1, '#693f22');
        this._rect(ctx, 0, y, 32, 1, '#a8734a');
      }
      this._addTexture(scene, 'floor-boss-wood', canvas);
    }

    // Tapete vermelho real com detalhe dourado (Sala do Chefe)
    {
      const { canvas, ctx } = this._createCanvas(32, 32);
      this._rect(ctx, 0, 0, 32, 32, '#8c1d2c');
      // Textura de trama sutil
      for (let y = 0; y < 32; y += 4) {
        for (let x = 0; x < 32; x += 4) {
          this._rect(ctx, x, y, 2, 2, '#992434');
        }
      }
      // Losango dourado discreto no centro
      this._rect(ctx, 15, 13, 2, 6, '#c79634');
      this._rect(ctx, 13, 15, 6, 2, '#c79634');
      this._rect(ctx, 15, 15, 2, 2, '#f2cf66');
      this._addTexture(scene, 'floor-carpet', canvas);
    }

    // Tapete azul-petróleo do Lounge
    {
      const { canvas, ctx } = this._createCanvas(32, 32);
      this._rect(ctx, 0, 0, 32, 32, '#28536b');
      for (let y = 0; y < 32; y += 4) {
        for (let x = 0; x < 32; x += 4) {
          this._rect(ctx, x, y, 2, 2, '#2f5f7a');
        }
      }
      this._addTexture(scene, 'floor-lounge-rug', canvas);
    }

    // Piso quadriculado acolhedor da Cafeteria (2 variantes 16-bit)
    for (let variant = 0; variant < 2; variant++) {
      const { canvas, ctx } = this._createCanvas(32, 32);
      const c1 = variant === 0 ? '#e8d8be' : '#c99363';
      const c2 = variant === 0 ? '#d9c5a3' : '#b88050';
      this._rect(ctx, 0, 0, 32, 32, c1);
      this._rect(ctx, 0, 0, 32, 2, c2);
      this._rect(ctx, 0, 0, 2, 32, c2);
      this._addTexture(scene, `floor-cafe-${variant}`, canvas);
    }
  }

  static generateWallTiles(scene) {
    // Topo de parede 2.5D (linha 0, divisórias, laterais)
    {
      const { canvas, ctx } = this._createCanvas(32, 32);
      this._rect(ctx, 0, 0, 32, 32, '#3d281c');
      this._rect(ctx, 0, 2, 32, 28, '#543827');
      // Moldura superior e inferior
      this._rect(ctx, 0, 2, 32, 2, '#73503a');
      this._rect(ctx, 0, 28, 32, 2, '#2b1b12');
      // Detalhe de vigas
      this._rect(ctx, 15, 2, 2, 26, '#472f20');
      this._addTexture(scene, 'wall-top', canvas);
    }

    // Fachada de parede 2.5D (linha 1 - reboco quente + rodapé de madeira)
    {
      const { canvas, ctx } = this._createCanvas(32, 32);
      this._rect(ctx, 0, 0, 32, 22, '#e3d0b1');
      this._rect(ctx, 0, 0, 32, 3, '#c4ae8b'); // sombra do topo
      // Papel de parede listrado sutil
      for (let x = 0; x < 32; x += 8) {
        this._rect(ctx, x, 3, 2, 19, '#d9c3a0');
      }
      // Rodapé de madeira
      this._rect(ctx, 0, 22, 32, 2, '#7a5236');
      this._rect(ctx, 0, 24, 32, 6, '#5c3c26');
      this._rect(ctx, 0, 30, 32, 2, '#362114');
      this._addTexture(scene, 'wall-front', canvas);
    }

    // Divisória interna 2.5D da Sala do Chefe (topo + fachada compacta)
    {
      const { canvas, ctx } = this._createCanvas(32, 32);
      this._rect(ctx, 0, 0, 32, 10, '#4f3322');
      this._rect(ctx, 0, 2, 32, 2, '#734d36');
      this._rect(ctx, 0, 10, 32, 14, '#d9c39e');
      this._rect(ctx, 0, 10, 32, 2, '#bda47d');
      this._rect(ctx, 0, 24, 32, 6, '#5c3c26');
      this._rect(ctx, 0, 30, 32, 2, '#331f13');
      this._addTexture(scene, 'wall-divider', canvas);
    }

    // Soleira da porta da Sala do Chefe
    {
      const { canvas, ctx } = this._createCanvas(32, 32);
      this._rect(ctx, 0, 0, 32, 32, '#c7965c');
      this._rect(ctx, 0, 10, 32, 12, '#8c5a34');
      this._rect(ctx, 0, 10, 32, 2, '#d4a24c');
      this._rect(ctx, 0, 20, 32, 2, '#5e3a1f');
      this._addTexture(scene, 'floor-doorway', canvas);
    }
  }

  static generateFurniture(scene) {
    // Mesa do Chefe (64x32) — mogno escuro, computador/documento, caneca dourada
    {
      const { canvas, ctx } = this._createCanvas(64, 32);
      // Sombra no chão
      this._rect(ctx, 2, 27, 60, 5, 'rgba(0,0,0,0.3)');
      // Corpo frontal da mesa
      this._rect(ctx, 2, 14, 60, 15, '#472617');
      this._rect(ctx, 4, 16, 56, 11, '#5e3320');
      // Detalhe dourado na frente
      this._rect(ctx, 24, 18, 16, 7, '#754229');
      this._rect(ctx, 26, 20, 12, 3, '#d4a24c');
      // Tampo superior
      this._rect(ctx, 0, 2, 64, 14, '#361b0f');
      this._rect(ctx, 2, 4, 60, 10, '#784026');
      this._rect(ctx, 2, 4, 60, 2, '#995736');
      // Mata-borrão verde escuro
      this._rect(ctx, 18, 6, 24, 7, '#1d543a');
      // Papel com texto
      this._rect(ctx, 22, 7, 10, 5, '#f7f0dc');
      this._rect(ctx, 24, 8, 6, 1, '#59534c');
      this._rect(ctx, 24, 10, 5, 1, '#59534c');
      // Caneca dourada
      this._rect(ctx, 48, 7, 5, 5, '#f4c542');
      this._rect(ctx, 49, 8, 3, 2, '#613418');
      // Monitor pequeno à esquerda
      this._rect(ctx, 5, 1, 10, 8, '#2b2d38');
      this._rect(ctx, 6, 2, 8, 6, '#56c2d6');
      this._rect(ctx, 8, 9, 4, 2, '#1f2129');
      this._addTexture(scene, 'desk-boss', canvas);
    }

    // Mesa de Entrega / Review Desk (64x32) — madeira nobre + feltro verde-esmeralda
    {
      const { canvas, ctx } = this._createCanvas(64, 32);
      this._rect(ctx, 2, 27, 60, 5, 'rgba(0,0,0,0.3)');
      this._rect(ctx, 2, 14, 60, 15, '#3b2517');
      this._rect(ctx, 4, 16, 56, 11, '#543522');
      this._rect(ctx, 0, 2, 64, 14, '#2e1b10');
      this._rect(ctx, 2, 4, 60, 10, '#6e472d');
      // Feltro verde-esmeralda central com moldura dourada
      this._rect(ctx, 7, 5, 50, 8, '#c79634');
      this._rect(ctx, 9, 6, 46, 6, '#226b47');
      this._addTexture(scene, 'desk-review', canvas);
    }

    // Mesas personalizadas por função (64x32) para cada um dos 9 especialistas
    const specialistProps = [
      'setup',
      'planning',
      'drafting',
      'code',
      'integration',
      'review',
      'validation',
      'revision',
      'publication',
    ];
    for (const role of specialistProps) {
      const { canvas, ctx } = this._createCanvas(64, 32);
      // Base da mesa de madeira clara
      this._rect(ctx, 2, 27, 60, 5, 'rgba(0,0,0,0.28)');
      this._rect(ctx, 3, 15, 58, 13, '#6e482b');
      this._rect(ctx, 5, 17, 54, 9, '#855836');
      this._rect(ctx, 18, 17, 28, 11, '#4f321c');
      this._rect(ctx, 1, 3, 62, 13, '#54351e');
      this._rect(ctx, 3, 5, 58, 9, '#b5804d');
      this._rect(ctx, 3, 5, 58, 2, '#cf9963');

      if (role === 'setup') {
        // Terminal de configuração + engrenagem/chave + manual LaTeX azul
        this._rect(ctx, 6, 1, 13, 9, '#2b303a');
        this._rect(ctx, 8, 3, 9, 5, '#1d3b53');
        this._rect(ctx, 9, 4, 5, 1, '#63e6be');
        this._rect(ctx, 9, 6, 7, 1, '#63e6be');
        // Engrenagem metálica
        this._rect(ctx, 26, 6, 6, 6, '#adb5bd');
        this._rect(ctx, 28, 8, 2, 2, '#495057');
        this._rect(ctx, 28, 5, 2, 8, '#ced4da');
        this._rect(ctx, 25, 8, 8, 2, '#ced4da');
        // Manual DNA azul
        this._rect(ctx, 41, 6, 13, 7, '#2b59c3');
        this._rect(ctx, 42, 7, 11, 5, '#4d7cff');
        this._rect(ctx, 44, 9, 7, 1, '#fff3bf');
      } else if (role === 'planning') {
        // Mapa/blueprint aberto com post-its coloridos e régua
        this._rect(ctx, 7, 5, 30, 8, '#e7f5ff');
        this._rect(ctx, 9, 6, 6, 4, '#ffd43b'); // post-it amarelo
        this._rect(ctx, 17, 7, 6, 4, '#ff8787'); // post-it rosa
        this._rect(ctx, 25, 6, 6, 4, '#66d9e8'); // post-it ciano
        this._rect(ctx, 33, 8, 2, 4, '#228be6');
        // Régua amarela + caneca
        this._rect(ctx, 41, 11, 16, 2, '#fcc419');
        this._rect(ctx, 48, 5, 5, 5, '#4dabf7');
        this._rect(ctx, 49, 6, 3, 2, '#3d2215');
      } else if (role === 'drafting') {
        // Máquina de escrever retrô + pilha de manuscritos + tinteiro/pena
        this._rect(ctx, 8, 4, 18, 9, '#2f3640');
        this._rect(ctx, 10, 2, 14, 4, '#f8f3e3'); // folha saindo
        this._rect(ctx, 12, 3, 10, 1, '#6c757d');
        this._rect(ctx, 10, 8, 14, 3, '#ced4da'); // teclas
        // Pilha de folhas escritas
        this._rect(ctx, 32, 6, 12, 7, '#f5eedc');
        this._rect(ctx, 34, 8, 8, 1, '#59534c');
        this._rect(ctx, 34, 10, 6, 1, '#59534c');
        // Tinteiro e pena branca
        this._rect(ctx, 49, 8, 5, 5, '#1c2541');
        this._rect(ctx, 51, 3, 2, 6, '#fff8e7');
      } else if (role === 'code') {
        // Dois monitores escuros com código verde/ciano + teclado + energético
        this._rect(ctx, 5, 0, 16, 10, '#212529');
        this._rect(ctx, 7, 2, 12, 6, '#0d1b2a');
        this._rect(ctx, 8, 3, 7, 1, '#51cf66');
        this._rect(ctx, 8, 5, 10, 1, '#4dabf7');
        this._rect(ctx, 8, 7, 5, 1, '#ffd43b');
        this._rect(ctx, 23, 0, 16, 10, '#212529');
        this._rect(ctx, 25, 2, 12, 6, '#0d1b2a');
        this._rect(ctx, 26, 3, 9, 1, '#66d9e8');
        this._rect(ctx, 26, 5, 6, 1, '#51cf66');
        // Teclado mecânico
        this._rect(ctx, 13, 11, 18, 2, '#dee2e6');
        // Lata de energético verde neon
        this._rect(ctx, 48, 6, 5, 7, '#20c997');
        this._rect(ctx, 49, 8, 3, 2, '#fff');
      } else if (role === 'integration') {
        // Prancheta de desenho TikZ com diagrama geométrico colorido + paleta
        this._rect(ctx, 8, 4, 24, 9, '#f8f9fa');
        this._rect(ctx, 11, 6, 4, 4, '#ff6b6b'); // nó vermelho
        this._rect(ctx, 24, 6, 4, 4, '#339af0'); // nó azul
        this._rect(ctx, 15, 8, 9, 1, '#212529'); // aresta
        this._rect(ctx, 18, 9, 4, 3, '#51cf66'); // nó verde
        // Paleta de cores / canetas
        this._rect(ctx, 38, 6, 14, 6, '#e9d8a6');
        this._rect(ctx, 40, 7, 2, 2, '#e63946');
        this._rect(ctx, 44, 7, 2, 2, '#457b9d');
        this._rect(ctx, 48, 7, 2, 2, '#2a9d8f');
      } else if (role === 'review') {
        // Manuscrito com marcações vermelhas + lupa grande + carimbo
        this._rect(ctx, 8, 5, 18, 8, '#f8f3e3');
        this._rect(ctx, 10, 7, 12, 1, '#d9480f'); // marcação vermelha
        this._rect(ctx, 10, 9, 9, 1, '#59534c');
        this._rect(ctx, 10, 11, 13, 1, '#e03131');
        // Lupa
        this._rect(ctx, 31, 4, 8, 8, '#495057');
        this._rect(ctx, 33, 6, 4, 4, '#a5f3fc');
        this._rect(ctx, 38, 10, 4, 3, '#343a40');
        // Carimbo vermelho
        this._rect(ctx, 48, 6, 7, 6, '#c92a2a');
        this._rect(ctx, 50, 4, 3, 3, '#8c5a34');
      } else if (role === 'validation') {
        // Checklist iluminado verde/vermelho + livro CrossRef + selo OK
        this._rect(ctx, 7, 5, 16, 8, '#ffffff');
        this._rect(ctx, 9, 6, 2, 2, '#2b8a3e');
        this._rect(ctx, 13, 7, 8, 1, '#495057');
        this._rect(ctx, 9, 9, 2, 2, '#2b8a3e');
        this._rect(ctx, 13, 10, 8, 1, '#495057');
        // Livro de referências bibliográficas
        this._rect(ctx, 29, 5, 13, 8, '#5f3dc4');
        this._rect(ctx, 30, 6, 11, 6, '#7950f2');
        this._rect(ctx, 32, 8, 7, 1, '#ffd43b');
        // Selo verde de aprovação
        this._rect(ctx, 48, 6, 7, 7, '#2f9e44');
        this._rect(ctx, 50, 8, 3, 3, '#d3f9d8');
      } else if (role === 'revision') {
        // Pilha de rascunhos + marca-texto amarelo + borracha/tesoura
        this._rect(ctx, 7, 5, 15, 8, '#fff9db');
        this._rect(ctx, 9, 7, 10, 2, '#ffe066'); // destaque amarelo
        this._rect(ctx, 9, 10, 11, 1, '#59534c');
        this._rect(ctx, 26, 6, 14, 7, '#f8f3e3');
        this._rect(ctx, 28, 8, 9, 1, '#364fc7');
        this._rect(ctx, 28, 10, 8, 1, '#364fc7');
        // Marca-texto amarelo + borracha rosa/azul
        this._rect(ctx, 44, 6, 11, 3, '#ffd43b');
        this._rect(ctx, 45, 10, 4, 3, '#ff8787');
        this._rect(ctx, 49, 10, 4, 3, '#4dabf7');
      } else if (role === 'publication') {
        // Prensa/encadernador + pilha de livros prontos + carimbo dourado
        this._rect(ctx, 7, 3, 18, 10, '#343a40');
        this._rect(ctx, 9, 5, 14, 6, '#2b59c3');
        this._rect(ctx, 11, 7, 10, 2, '#f4c542');
        // Pilha de livros encadernados prontos
        this._rect(ctx, 30, 8, 12, 4, '#c92a2a');
        this._rect(ctx, 31, 5, 12, 4, '#2b8a3e');
        this._rect(ctx, 30, 2, 12, 4, '#1c7ed6');
        // Selo dourado de publicação
        this._rect(ctx, 48, 6, 8, 7, '#f4c542');
        this._rect(ctx, 50, 8, 4, 3, '#fff9db');
      }

      this._addTexture(scene, `desk-${role}`, canvas);
    }

    // Alias retrocompatível
    {
      const { canvas, ctx } = this._createCanvas(64, 32);
      this._rect(ctx, 2, 27, 60, 5, 'rgba(0,0,0,0.28)');
      this._rect(ctx, 3, 15, 58, 13, '#6e482b');
      this._rect(ctx, 1, 3, 62, 13, '#54351e');
      this._rect(ctx, 3, 5, 58, 9, '#b5804d');
      this._addTexture(scene, 'desk-specialist', canvas);
    }

    // Cadeira (32x32)
    {
      const { canvas, ctx } = this._createCanvas(32, 32);
      this._rect(ctx, 8, 6, 16, 10, '#3d2516');
      this._rect(ctx, 10, 8, 12, 6, '#7a4b2a');
      this._rect(ctx, 9, 15, 14, 9, '#5c3720');
      this._rect(ctx, 11, 16, 10, 6, '#a63a3a'); // almofada
      this._rect(ctx, 9, 24, 3, 4, '#3d2516');
      this._rect(ctx, 20, 24, 3, 4, '#3d2516');
      this._addTexture(scene, 'chair', canvas);
    }

    // Prateleira/Estante de Arquivo da Sala do Chefe (96x48 — 3 tiles de largura)
    {
      const { canvas, ctx } = this._createCanvas(96, 48);
      // Moldura de madeira escura
      this._rect(ctx, 2, 2, 92, 44, '#361f12');
      this._rect(ctx, 4, 4, 88, 40, '#5e3822');
      // Topo com friso dourado
      this._rect(ctx, 2, 2, 92, 4, '#7d4d30');
      this._rect(ctx, 6, 3, 84, 1, '#d4a24c');
      // 3 nichos internos escuros para receber as lombadas dos livros arquivados
      for (let row = 0; row < 3; row++) {
        const y = 8 + row * 12;
        this._rect(ctx, 7, y, 82, 9, '#2b190f');
        // Prateleira inferior
        this._rect(ctx, 6, y + 9, 84, 3, '#734529');
      }
      this._addTexture(scene, 'bookshelf-empty', canvas);
    }

    // Estante decorativa do Lounge (64x48)
    {
      const { canvas, ctx } = this._createCanvas(64, 48);
      this._rect(ctx, 2, 2, 60, 44, '#3d2618');
      this._rect(ctx, 4, 4, 56, 40, '#69432b');
      const spineColors = ['#c94c4c', '#3b7a9e', '#4c9e64', '#d9a441', '#7d4c9e', '#c97b4c'];
      for (let row = 0; row < 3; row++) {
        const y = 8 + row * 12;
        this._rect(ctx, 7, y, 50, 9, '#2b1a10');
        // Alguns livros decorativos fixos
        for (let b = 0; b < 9; b++) {
          if ((b + row) % 4 === 0) continue;
          const bx = 9 + b * 5;
          const h = 6 + ((b + row) % 3);
          this._rect(ctx, bx, y + (9 - h), 4, h, spineColors[(b + row * 2) % spineColors.length]);
        }
        this._rect(ctx, 6, y + 9, 52, 3, '#7d5033');
      }
      this._addTexture(scene, 'bookshelf-decor', canvas);
    }

    // Planta em vaso (32x32)
    {
      const { canvas, ctx } = this._createCanvas(32, 32);
      this._rect(ctx, 8, 25, 16, 5, 'rgba(0,0,0,0.25)');
      // Vaso terracota
      this._rect(ctx, 10, 19, 12, 9, '#9e4c2e');
      this._rect(ctx, 9, 17, 14, 3, '#bf603d');
      this._rect(ctx, 11, 20, 3, 6, '#bd6342');
      // Folhagem 16-bit
      this._rect(ctx, 7, 9, 18, 9, '#236634');
      this._rect(ctx, 9, 5, 14, 10, '#328c47');
      this._rect(ctx, 11, 7, 5, 5, '#52b865');
      this._rect(ctx, 17, 8, 4, 4, '#47a85a');
      this._rect(ctx, 13, 3, 6, 4, '#52b865');
      this._addTexture(scene, 'plant', canvas);
    }

    // Luminária de pé (32x32)
    {
      const { canvas, ctx } = this._createCanvas(32, 32);
      this._rect(ctx, 11, 26, 10, 4, 'rgba(0,0,0,0.25)');
      // Base e haste
      this._rect(ctx, 12, 25, 8, 3, '#544636');
      this._rect(ctx, 15, 13, 2, 13, '#8c7456');
      // Cúpula luminosa
      this._rect(ctx, 9, 4, 14, 10, '#d49d3b');
      this._rect(ctx, 11, 5, 10, 8, '#fae08c');
      this._rect(ctx, 13, 7, 6, 4, '#fff8d6');
      this._addTexture(scene, 'lamp', canvas);
    }

    // Mesa de café do Lounge (32x32)
    {
      const { canvas, ctx } = this._createCanvas(32, 32);
      this._rect(ctx, 4, 24, 24, 5, 'rgba(0,0,0,0.25)');
      this._rect(ctx, 5, 15, 22, 10, '#694328');
      this._rect(ctx, 3, 8, 26, 9, '#9e6940');
      this._rect(ctx, 4, 9, 24, 6, '#b87f51');
      // Bule e xícara
      this._rect(ctx, 8, 7, 6, 6, '#404859');
      this._rect(ctx, 9, 8, 4, 3, '#6b7791');
      this._rect(ctx, 18, 9, 4, 4, '#f2efe6');
      this._addTexture(scene, 'coffee-table', canvas);
    }

    // Balcão da Cafeteria com máquina de espresso e croissants (96x32)
    {
      const { canvas, ctx } = this._createCanvas(96, 32);
      this._rect(ctx, 2, 27, 92, 5, 'rgba(0,0,0,0.3)');
      this._rect(ctx, 2, 14, 92, 14, '#54321e');
      this._rect(ctx, 4, 16, 88, 10, '#734529');
      this._rect(ctx, 8, 18, 22, 6, '#5c361f');
      this._rect(ctx, 37, 18, 22, 6, '#5c361f');
      this._rect(ctx, 66, 18, 22, 6, '#5c361f');
      this._rect(ctx, 0, 3, 96, 12, '#3d2415');
      this._rect(ctx, 2, 5, 92, 9, '#f0e2c8');
      this._rect(ctx, 2, 5, 92, 2, '#fff5e0');
      // Máquina de Espresso
      this._rect(ctx, 10, 0, 18, 12, '#2b2d38');
      this._rect(ctx, 12, 1, 14, 6, '#c92a2a');
      this._rect(ctx, 14, 2, 10, 2, '#ff8787');
      this._rect(ctx, 13, 7, 12, 4, '#adb5bd');
      this._rect(ctx, 17, 9, 4, 3, '#495057');
      // Xícaras
      this._rect(ctx, 36, 7, 6, 5, '#ffffff');
      this._rect(ctx, 37, 8, 4, 2, '#6f4e37');
      this._rect(ctx, 44, 7, 6, 5, '#ffffff');
      this._rect(ctx, 45, 8, 4, 2, '#6f4e37');
      // Bandeja de croissants
      this._rect(ctx, 60, 6, 24, 7, '#adb5bd');
      this._rect(ctx, 62, 7, 20, 5, '#dee2e6');
      this._rect(ctx, 64, 8, 5, 3, '#e09f3e');
      this._rect(ctx, 71, 8, 5, 3, '#d48c28');
      this._rect(ctx, 78, 8, 4, 3, '#e09f3e');
      this._addTexture(scene, 'coffee-counter', canvas);
    }
  }

  static generateIconsAndBook(scene) {
    // Livro brilhante para Mesa de Entrega (2 frames 32x32)
    {
      const { canvas, ctx } = this._createCanvas(64, 32);
      for (let frame = 0; frame < 2; frame++) {
        const ox = frame * 32;
        const bob = frame === 0 ? 0 : -1;
        // Sombra
        this._rect(ctx, ox + 7, 23, 18, 4, 'rgba(0,0,0,0.32)');
        // Capa azul-real com lombada dourada
        this._rect(ctx, ox + 6, 9 + bob, 20, 15, '#1b2b52');
        this._rect(ctx, ox + 7, 10 + bob, 18, 12, '#2d4d94');
        this._rect(ctx, ox + 7, 10 + bob, 3, 12, '#d4a238'); // lombada
        // Páginas creme
        this._rect(ctx, ox + 9, 21 + bob, 16, 2, '#f5ecd4');
        // Emblema dourado na capa
        this._rect(ctx, ox + 14, 13 + bob, 6, 6, '#f4c542');
        this._rect(ctx, ox + 16, 15 + bob, 2, 2, '#fff7cc');
        // Brilhos animados
        if (frame === 0) {
          this._rect(ctx, ox + 5, 6, 2, 2, '#fff6b8');
          this._rect(ctx, ox + 25, 11, 2, 2, '#ffe066');
        } else {
          this._rect(ctx, ox + 24, 5, 2, 2, '#fff6b8');
          this._rect(ctx, ox + 4, 14, 2, 2, '#ffe066');
          this._rect(ctx, ox + 16, 4, 2, 2, '#ffffff');
        }
      }
      this._addSpriteSheet(scene, 'book-glow', canvas, 32, 32);
      if (!scene.anims.exists('book-glow-anim')) {
        scene.anims.create({
          key: 'book-glow-anim',
          frames: scene.anims.generateFrameNumbers('book-glow', { start: 0, end: 1 }),
          frameRate: 3,
          repeat: -1,
        });
      }
    }

    // Ícone de alerta '!' (2 frames 32x32)
    {
      const { canvas, ctx } = this._createCanvas(64, 32);
      for (let frame = 0; frame < 2; frame++) {
        const ox = frame * 32;
        const bob = frame === 0 ? 0 : -2;
        // Balãozinho RPG
        this._rect(ctx, ox + 9, 5 + bob, 14, 16, '#1f140d');
        this._rect(ctx, ox + 10, 6 + bob, 12, 14, '#fff4cc');
        this._rect(ctx, ox + 14, 21 + bob, 4, 3, '#1f140d');
        this._rect(ctx, ox + 15, 20 + bob, 2, 3, '#fff4cc');
        // Exclamação vermelha/dourada
        this._rect(ctx, ox + 15, 8 + bob, 2, 7, '#d92b2b');
        this._rect(ctx, ox + 15, 16 + bob, 2, 2, '#d92b2b');
      }
      this._addSpriteSheet(scene, 'icon-alert', canvas, 32, 32);
      if (!scene.anims.exists('icon-alert-anim')) {
        scene.anims.create({
          key: 'icon-alert-anim',
          frames: scene.anims.generateFrameNumbers('icon-alert', { start: 0, end: 1 }),
          frameRate: 4,
          repeat: -1,
        });
      }
    }

    // Ícone de espera '...' (3 frames 32x32)
    {
      const { canvas, ctx } = this._createCanvas(96, 32);
      for (let frame = 0; frame < 3; frame++) {
        const ox = frame * 32;
        this._rect(ctx, ox + 6, 8, 20, 12, '#1c2436');
        this._rect(ctx, ox + 7, 9, 18, 10, '#f5f0e1');
        this._rect(ctx, ox + 14, 20, 4, 3, '#1c2436');
        this._rect(ctx, ox + 15, 19, 2, 3, '#f5f0e1');
        // Pontinhos animados
        for (let d = 0; d < 3; d++) {
          const active = d <= frame;
          const color = active ? '#2b3d63' : '#c2b9a5';
          const dy = d === frame ? -1 : 0;
          this._rect(ctx, ox + 10 + d * 5, 13 + dy, 2, 2, color);
        }
      }
      this._addSpriteSheet(scene, 'icon-wait', canvas, 32, 32);
      if (!scene.anims.exists('icon-wait-anim')) {
        scene.anims.create({
          key: 'icon-wait-anim',
          frames: scene.anims.generateFrameNumbers('icon-wait', { start: 0, end: 2 }),
          frameRate: 3,
          repeat: -1,
        });
      }
    }

    // Ícone de xícara de café fumegante para a Cafeteria (2 frames 32x32)
    {
      const { canvas, ctx } = this._createCanvas(64, 32);
      for (let frame = 0; frame < 2; frame++) {
        const ox = frame * 32;
        this._rect(ctx, ox + 7, 6, 18, 16, '#2b1b12');
        this._rect(ctx, ox + 8, 7, 16, 14, '#fff4e0');
        this._rect(ctx, ox + 11, 13, 8, 6, '#6f4e37');
        this._rect(ctx, ox + 12, 14, 6, 4, '#9c6644');
        this._rect(ctx, ox + 19, 14, 2, 3, '#6f4e37');
        const shift = frame === 0 ? 0 : 1;
        this._rect(ctx, ox + 13 + shift, 9, 1, 3, '#adb5bd');
        this._rect(ctx, ox + 16 - shift, 8, 1, 4, '#868e96');
      }
      this._addSpriteSheet(scene, 'icon-coffee', canvas, 32, 32);
      if (!scene.anims.exists('icon-coffee-anim')) {
        scene.anims.create({
          key: 'icon-coffee-anim',
          frames: scene.anims.generateFrameNumbers('icon-coffee', { start: 0, end: 1 }),
          frameRate: 3,
          repeat: -1,
        });
      }
    }
  }

  /**
   * Gera spritesheet 128x192 (4 cols x 6 rows de 32x32) para um personagem.
   * Row 0 (0..3): walk-down
   * Row 1 (4..7): walk-up
   * Row 2 (8..11): walk-left
   * Row 3 (12..15): walk-right
   * Row 4 (16..19): working (16..17), waiting (18..19)
   * Row 5 (20..23): waving (20..21), idle-down (22..23)
   */
  static generateCharacterSheet(scene, agent) {
    const { canvas, ctx } = this._createCanvas(128, 192);
    const p = { ...agent.palette, gender: agent.gender || 'M' };

    // Row 0: walk-down
    for (let f = 0; f < 4; f++) {
      this._drawCharFrame(ctx, f * 32, 0, p, 'down', f, 'walk');
    }
    // Row 1: walk-up
    for (let f = 0; f < 4; f++) {
      this._drawCharFrame(ctx, f * 32, 32, p, 'up', f, 'walk');
    }
    // Row 2: walk-left
    for (let f = 0; f < 4; f++) {
      this._drawCharFrame(ctx, f * 32, 64, p, 'left', f, 'walk');
    }
    // Row 3: walk-right
    for (let f = 0; f < 4; f++) {
      this._drawCharFrame(ctx, f * 32, 96, p, 'right', f, 'walk');
    }
    // Row 4: working (0,1) + waiting (2,3)
    this._drawCharFrame(ctx, 0, 128, p, 'down', 0, 'working');
    this._drawCharFrame(ctx, 32, 128, p, 'down', 1, 'working');
    this._drawCharFrame(ctx, 64, 128, p, 'down', 0, 'waiting');
    this._drawCharFrame(ctx, 96, 128, p, 'down', 1, 'waiting');

    // Row 5: waving (0,1) + idle-down (2,3)
    this._drawCharFrame(ctx, 0, 160, p, 'down', 0, 'waving');
    this._drawCharFrame(ctx, 32, 160, p, 'down', 1, 'waving');
    this._drawCharFrame(ctx, 64, 160, p, 'down', 0, 'idle');
    this._drawCharFrame(ctx, 96, 160, p, 'down', 1, 'idle');

    const key = `char-${agent.id}`;
    this._addSpriteSheet(scene, key, canvas, 32, 32);

    const animDefs = [
      { name: 'walk-down', start: 0, end: 3, rate: 8 },
      { name: 'walk-up', start: 4, end: 7, rate: 8 },
      { name: 'walk-left', start: 8, end: 11, rate: 8 },
      { name: 'walk-right', start: 12, end: 15, rate: 8 },
      { name: 'working', start: 16, end: 17, rate: 6 },
      { name: 'waiting', start: 18, end: 19, rate: 2 },
      { name: 'waving', start: 20, end: 21, rate: 5 },
      { name: 'idle-down', start: 22, end: 22, rate: 1 },
    ];

    for (const def of animDefs) {
      const animKey = `${agent.id}-${def.name}`;
      if (!scene.anims.exists(animKey)) {
        scene.anims.create({
          key: animKey,
          frames: scene.anims.generateFrameNumbers(key, {
            start: def.start,
            end: def.end,
          }),
          frameRate: def.rate,
          repeat: -1,
        });
      }
    }
  }

  static _drawCharFrame(ctx, ox, oy, p, dir, frame, mode) {
    const outline = '#1b1412';
    const isWalk = mode === 'walk';
    const step = isWalk ? (frame === 1 ? -1 : frame === 3 ? 1 : 0) : 0;
    const bob =
      isWalk && (frame === 1 || frame === 3)
        ? -1
        : mode === 'working' && frame === 1
          ? -1
          : 0;

    // Sombra no chão
    this._rect(ctx, ox + 9, oy + 26, 14, 4, 'rgba(0,0,0,0.32)');

    // Pernas / sapatos
    const leftLegY = oy + 22 + (step < 0 ? -1 : 0);
    const rightLegY = oy + 22 + (step > 0 ? -1 : 0);
    if (mode !== 'working') {
      this._rect(ctx, ox + 11, leftLegY, 4, 6, outline);
      this._rect(ctx, ox + 17, rightLegY, 4, 6, outline);
      this._rect(ctx, ox + 12, leftLegY, 2, 4, p.pants);
      this._rect(ctx, ox + 18, rightLegY, 2, 4, p.pants);
      this._rect(ctx, ox + 12, leftLegY + 4, 2, 2, '#2e2018');
      this._rect(ctx, ox + 18, rightLegY + 4, 2, 2, '#2e2018');
    } else {
      // Sentado
      this._rect(ctx, ox + 11, oy + 23, 10, 4, p.pants);
    }

    // Tronco / roupa
    const bodyY = oy + 14 + bob;
    this._rect(ctx, ox + 9, bodyY, 14, 9, outline);
    this._rect(ctx, ox + 10, bodyY + 1, 12, 7, p.shirt);
    this._rect(ctx, ox + 10, bodyY + 6, 12, 2, p.shirtShade);

    // Detalhe central (gravata / cachecol / botão)
    if (dir !== 'up') {
      this._rect(ctx, ox + 15, bodyY + 2, 2, 5, p.accent);
    }

    // Braços
    if (mode === 'waving') {
      // Braço esquerdo normal, braço direito levantado acenando!
      this._rect(ctx, ox + 7, bodyY + 1, 3, 6, outline);
      this._rect(ctx, ox + 8, bodyY + 2, 2, 4, p.shirtShade);
      const waveX = frame === 0 ? ox + 22 : ox + 23;
      const waveY = frame === 0 ? bodyY - 6 : bodyY - 8;
      this._rect(ctx, waveX, waveY, 4, 9, outline);
      this._rect(ctx, waveX + 1, waveY + 3, 2, 5, p.shirt);
      this._rect(ctx, waveX + 1, waveY + 1, 2, 2, p.skin);
    } else if (mode === 'working') {
      // Movimento expressivo trabalhando na mesa (mãos alternando + pequena faísca de foco)
      const handShift = frame === 0 ? -1 : 2;
      this._rect(ctx, ox + 7, bodyY + 3 + handShift, 4, 4, outline);
      this._rect(ctx, ox + 8, bodyY + 4 + handShift, 2, 2, p.skin);
      this._rect(ctx, ox + 21, bodyY + 5 - handShift, 4, 4, outline);
      this._rect(ctx, ox + 22, bodyY + 6 - handShift, 2, 2, p.skin);
      // Pequeno brilho de atividade flutuando ao lado da cabeça
      if (frame === 0) {
        this._rect(ctx, ox + 25, oy + 4, 2, 2, '#ffe066');
      } else {
        this._rect(ctx, ox + 5, oy + 5, 2, 2, '#74c0fc');
      }
    } else {
      const armL = step;
      const armR = -step;
      this._rect(ctx, ox + 7, bodyY + 1 + armL, 3, 6, outline);
      this._rect(ctx, ox + 8, bodyY + 2 + armL, 2, 3, p.shirtShade);
      this._rect(ctx, ox + 8, bodyY + 5 + armL, 2, 2, p.skin);

      this._rect(ctx, ox + 22, bodyY + 1 + armR, 3, 6, outline);
      this._rect(ctx, ox + 22, bodyY + 2 + armR, 2, 3, p.shirtShade);
      this._rect(ctx, ox + 22, bodyY + 5 + armR, 2, 2, p.skin);
    }

    // Cabeça (estilo chibi 16-bit SNES)
    const headY = oy + 4 + bob;
    this._rect(ctx, ox + 9, headY, 14, 11, outline);
    this._rect(ctx, ox + 10, headY + 1, 12, 9, p.skin);
    this._rect(ctx, ox + 10, headY + 8, 12, 2, p.skinShade);

    // Cabelo (com mechas laterais/longas para personagens femininas)
    this._rect(ctx, ox + 9, headY - 1, 14, 5, outline);
    this._rect(ctx, ox + 10, headY, 12, 4, p.hair);
    if (p.gender === 'F') {
      if (dir === 'up') {
        this._rect(ctx, ox + 8, headY + 1, 16, 12, outline);
        this._rect(ctx, ox + 9, headY + 1, 14, 11, p.hair);
      } else if (dir === 'left') {
        this._rect(ctx, ox + 15, headY + 1, 8, 11, p.hair);
        this._rect(ctx, ox + 11, headY + 5, 2, 2, '#181414');
      } else if (dir === 'right') {
        this._rect(ctx, ox + 9, headY + 1, 8, 11, p.hair);
        this._rect(ctx, ox + 19, headY + 5, 2, 2, '#181414');
      } else {
        // Frente (down) — cabelo longo emoldurando o rosto
        this._rect(ctx, ox + 8, headY + 2, 3, 10, p.hair);
        this._rect(ctx, ox + 21, headY + 2, 3, 10, p.hair);
        this._rect(ctx, ox + 12, headY + 5, 2, 2, '#181414');
        this._rect(ctx, ox + 18, headY + 5, 2, 2, '#181414');
        this._rect(ctx, ox + 11, headY + 7, 2, 1, p.skinShade);
        this._rect(ctx, ox + 19, headY + 7, 2, 1, p.skinShade);
      }
    } else if (dir === 'up') {
      // Costas da cabeça totalmente cobertas de cabelo
      this._rect(ctx, ox + 10, headY + 1, 12, 8, p.hair);
    } else if (dir === 'left') {
      this._rect(ctx, ox + 15, headY + 1, 7, 6, p.hair);
      // Olho voltado para a esquerda
      this._rect(ctx, ox + 11, headY + 5, 2, 2, '#181414');
    } else if (dir === 'right') {
      this._rect(ctx, ox + 10, headY + 1, 7, 6, p.hair);
      // Olho voltado para a direita
      this._rect(ctx, ox + 19, headY + 5, 2, 2, '#181414');
    } else {
      // Frente (down)
      this._rect(ctx, ox + 10, headY + 3, 2, 2, p.hair);
      this._rect(ctx, ox + 20, headY + 3, 2, 2, p.hair);
      // Olhos expressivos
      this._rect(ctx, ox + 12, headY + 5, 2, 2, '#181414');
      this._rect(ctx, ox + 18, headY + 5, 2, 2, '#181414');
      // Bochechas sutis
      this._rect(ctx, ox + 11, headY + 7, 2, 1, p.skinShade);
      this._rect(ctx, ox + 19, headY + 7, 2, 1, p.skinShade);
    }

    // Acessório distintivo por personagem
    this._drawAccessory(ctx, ox, headY, p, dir);
  }

  static _drawAccessory(ctx, ox, headY, p, dir) {
    switch (p.accessory) {
      case 'crown':
        // Pequena coroa dourada do Editor-Chefe
        this._rect(ctx, ox + 11, headY - 3, 10, 3, '#d49a1a');
        this._rect(ctx, ox + 11, headY - 4, 2, 2, '#ffe066');
        this._rect(ctx, ox + 15, headY - 5, 2, 3, '#ffe066');
        this._rect(ctx, ox + 19, headY - 4, 2, 2, '#ffe066');
        break;
      case 'glasses':
        if (dir === 'down') {
          this._rect(ctx, ox + 11, headY + 4, 4, 4, 'rgba(130, 220, 255, 0.45)');
          this._rect(ctx, ox + 17, headY + 4, 4, 4, 'rgba(130, 220, 255, 0.45)');
          this._rect(ctx, ox + 15, headY + 5, 2, 1, '#222222');
        }
        break;
      case 'cap':
        this._rect(ctx, ox + 9, headY - 2, 14, 3, p.accent);
        if (dir === 'down' || dir === 'right') {
          this._rect(ctx, ox + 13, headY, 10, 2, p.shirtShade);
        }
        break;
      case 'beret':
        this._rect(ctx, ox + 9, headY - 3, 13, 4, '#b8293d');
        this._rect(ctx, ox + 15, headY - 4, 2, 2, '#7d1927');
        break;
      case 'headset':
        this._rect(ctx, ox + 8, headY + 3, 2, 5, '#4fd1c5');
        this._rect(ctx, ox + 22, headY + 3, 2, 5, '#4fd1c5');
        this._rect(ctx, ox + 10, headY - 2, 12, 2, '#2d3748');
        break;
      case 'visor':
        if (dir !== 'up') {
          this._rect(ctx, ox + 10, headY + 4, 12, 2, '#f8e16c');
        }
        break;
      case 'bandana':
        this._rect(ctx, ox + 10, headY + 1, 12, 2, p.accent);
        break;
      default:
        break;
    }
  }
}
