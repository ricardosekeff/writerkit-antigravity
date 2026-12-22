import { describe, it, after } from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import {
  extractBalancedBlocks,
  extractLatexDNA,
  processTemplate
} from '../src/templateProcessor.js';

const tempDirs = [];

function createTempDir(prefix = 'writerkit-tp-') {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), prefix));
  tempDirs.push(dir);
  return dir;
}

after(() => {
  for (const dir of tempDirs) {
    fs.rmSync(dir, { recursive: true, force: true });
  }
});

describe('extractBalancedBlocks', () => {
  it('extrai \\lstset com chaves aninhadas (literate)', () => {
    const tex = `
\\usepackage{listings}
\\lstset{
  basicstyle=\\ttfamily\\small,
  literate={á}{{\\'a}}1 {é}{{\\'e}}1 {ç}{{\\c{c}}}1,
  breaklines=true
}
`;
    const blocks = extractBalancedBlocks(tex, 'lstset');
    assert.equal(blocks.length, 1);
    assert.match(blocks[0], /literate=\{á\}\{\{\\'a\}\}1/);
    assert.match(blocks[0], /\{ç\}\{\{\\c\{c\}\}\}1/);
    assert.match(blocks[0], /breaklines=true/);
  });

  it('ignora chaves escapadas \\{ e \\} dentro do bloco', () => {
    const tex = `
\\lstset{
  morecomment=[s]{\\{}{\\}},
  frame=single
}
`;
    const blocks = extractBalancedBlocks(tex, '\\lstset');
    assert.equal(blocks.length, 1);
    assert.match(blocks[0], /morecomment=\[s\]\{\\\{\}\{\\\}\}/);
    assert.match(blocks[0], /frame=single/);
  });

  it('ignora comentários % fora e dentro do bloco (inclusive chaves desbalanceadas em comentários)', () => {
    const tex = `
% \\lstset{comentario_externo=true}
\\lstset{
  language=Python, % chave solta no comentário }
  % outra linha com { aberta
  numbers=left
}
`;
    const blocks = extractBalancedBlocks(tex, 'lstset');
    assert.equal(blocks.length, 1);
    assert.match(blocks[0], /language=Python/);
    assert.match(blocks[0], /numbers=left/);
    assert.doesNotMatch(blocks[0], /comentario_externo/);
  });

  it('não confunde prefixo de outra macro (ex: \\lstsetfoo)', () => {
    const tex = `
\\lstsetfoo{ignored=true}
\\lstset{real=true}
`;
    const blocks = extractBalancedBlocks(tex, 'lstset');
    assert.equal(blocks.length, 1);
    assert.equal(blocks[0].trim(), 'real=true');
  });
});

describe('extractLatexDNA', () => {
  it('extrai commands, environments, colors, guidelines e listingsConfig de .cls, .sty e .tex', () => {
    const templateDir = createTempDir('writerkit-dna-');
    const subDir = path.join(templateDir, 'configs');
    fs.mkdirSync(subDir, { recursive: true });

    fs.writeFileSync(
      path.join(templateDir, 'custom.cls'),
      `
% REGRA: Use sempre a fonte padrão definida nesta classe.
% ATENÇÃO: Não alterar as margens oficiais.
% Comando para destacar termos técnicos importantes no texto
\\newcommand{\\termo}[1]{\\textbf{#1}}
\\renewcommand{\\chaptername}{Capítulo}
\\def\\versaoLivro{1.0}
\\newenvironment{caixadica}{\\begin{quote}}{\\end{quote}}
\\definecolor{azulOficial}{RGB}{0,51,102}
`,
      'utf8'
    );

    fs.writeFileSync(
      path.join(subDir, 'code.sty'),
      `
% NOTA: Configuração oficial de código-fonte.
\\lstset{
  basicstyle=\\ttfamily,
  literate={á}{{\\'a}}1 {ã}{{\\~a}}1,
  showstringspaces=false
}
`,
      'utf8'
    );

    fs.writeFileSync(
      path.join(templateDir, 'main.tex'),
      `
\\documentclass{custom}
\\begin{document}
\\termo{LaTeX}
\\end{document}
`,
      'utf8'
    );

    const dna = extractLatexDNA(templateDir);

    assert.ok(dna.commands.includes('\\termo'));
    assert.ok(dna.commands.includes('\\chaptername'));
    assert.ok(dna.commands.includes('\\versaoLivro'));
    assert.deepEqual(dna.environments, ['caixadica']);
    assert.deepEqual(dna.colors, ['azulOficial']);

    assert.ok(
      dna.guidelines.some((g) => g.includes('REGRA: Use sempre a fonte padrão definida nesta classe.')),
      'Deve extrair diretriz % REGRA:'
    );
    assert.ok(
      dna.guidelines.some((g) => g.includes('ATENÇÃO: Não alterar as margens oficiais.')),
      'Deve extrair diretriz % ATENÇÃO:'
    );
    assert.ok(
      dna.guidelines.some((g) => g.includes('Referente a \\termo:') && g.includes('destacar termos técnicos')),
      'Deve extrair docstring imediatamente acima de \\newcommand'
    );

    assert.match(dna.listingsConfig, /basicstyle=\\ttfamily/);
    assert.match(dna.listingsConfig, /literate=\{á\}\{\{\\'a\}\}1 \{ã\}\{\{\\~a\}\}1/);
    assert.match(dna.listingsConfig, /showstringspaces=false/);
  });
});

describe('processTemplate', () => {
  it('copia o template para templates/ e mescla arquivos em projectPath retornando o DNA', () => {
    const templateDir = createTempDir('writerkit-src-tpl-');
    const projectDir = createTempDir('writerkit-proj-');

    fs.mkdirSync(path.join(projectDir, 'templates'), { recursive: true });
    fs.writeFileSync(path.join(projectDir, 'main.tex'), '% main padrao antigo\n', 'utf8');

    fs.mkdirSync(path.join(templateDir, 'styles'), { recursive: true });
    fs.writeFileSync(
      path.join(templateDir, 'main.tex'),
      '\\documentclass{book}\n% main do template\n',
      'utf8'
    );
    fs.writeFileSync(
      path.join(templateDir, 'styles', 'theme.sty'),
      '\\definecolor{corTema}{HTML}{112233}\n\\newcommand{\\destaque}[1]{\\emph{#1}}\n',
      'utf8'
    );

    const dna = processTemplate(templateDir, projectDir);

    assert.ok(dna, 'processTemplate deve retornar objeto DNA');
    assert.ok(dna.commands.includes('\\destaque'));
    assert.ok(dna.colors.includes('corTema'));

    // Verifica cópia em projectPath/templates/
    assert.equal(
      fs.readFileSync(path.join(projectDir, 'templates', 'main.tex'), 'utf8'),
      '\\documentclass{book}\n% main do template\n'
    );
    assert.ok(fs.existsSync(path.join(projectDir, 'templates', 'styles', 'theme.sty')));

    // Verifica merge na raiz de projectPath (incluindo sobrescrita do main.tex)
    assert.equal(
      fs.readFileSync(path.join(projectDir, 'main.tex'), 'utf8'),
      '\\documentclass{book}\n% main do template\n'
    );
    assert.ok(fs.existsSync(path.join(projectDir, 'styles', 'theme.sty')));
  });
});
