import { describe, it, after } from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import {
  getAntigravityPaths,
  injectSkills,
  replacePlaceholders
} from '../src/injectSkills.js';

const tempDirs = [];

function createTempDir(prefix = 'writerkit-inject-') {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), prefix));
  tempDirs.push(dir);
  return dir;
}

function collectFiles(dirPath, predicate) {
  const found = [];
  if (!fs.existsSync(dirPath)) return found;
  for (const entry of fs.readdirSync(dirPath, { withFileTypes: true })) {
    const fullPath = path.join(dirPath, entry.name);
    if (entry.isDirectory()) {
      found.push(...collectFiles(fullPath, predicate));
    } else if (entry.isFile() && predicate(fullPath, entry.name)) {
      found.push(fullPath);
    }
  }
  return found;
}

after(() => {
  for (const dir of tempDirs) {
    fs.rmSync(dir, { recursive: true, force: true });
  }
});

describe('getAntigravityPaths', () => {
  it('retorna o caminho padrão antigravity-ide quando .gemini não existe', () => {
    const fakeHome = createTempDir('writerkit-home-empty-');
    const paths = getAntigravityPaths(fakeHome);

    assert.deepEqual(paths, [path.join(fakeHome, '.gemini', 'antigravity-ide')]);
  });

  it('retorna o diretório existente quando há um único diretório antigravity*', () => {
    const fakeHome = createTempDir('writerkit-home-single-');
    const cliDir = path.join(fakeHome, '.gemini', 'antigravity-cli');
    fs.mkdirSync(cliDir, { recursive: true });

    const paths = getAntigravityPaths(fakeHome);
    assert.deepEqual(paths, [cliDir]);
  });

  it('retorna múltiplos diretórios antigravity* em ordem determinística, ignorando outros itens', () => {
    const fakeHome = createTempDir('writerkit-home-multi-');
    const geminiDir = path.join(fakeHome, '.gemini');

    // Cria fora de ordem alfabética e adiciona itens não elegíveis
    fs.mkdirSync(path.join(geminiDir, 'antigravity-ide'), { recursive: true });
    fs.mkdirSync(path.join(geminiDir, 'antigravity'), { recursive: true });
    fs.mkdirSync(path.join(geminiDir, 'antigravity-cli'), { recursive: true });
    fs.mkdirSync(path.join(geminiDir, 'other-tool'), { recursive: true });
    fs.writeFileSync(path.join(geminiDir, 'antigravity-file'), 'nao e diretorio', 'utf8');

    const paths = getAntigravityPaths(fakeHome);
    assert.deepEqual(paths, [
      path.join(geminiDir, 'antigravity'),
      path.join(geminiDir, 'antigravity-cli'),
      path.join(geminiDir, 'antigravity-ide')
    ]);
  });
});

describe('injectSkills', () => {
  function assertInjectedEcosystem(targetPath) {
    const expectedDirs = ['skills', 'workflow', 'scripts', 'standards', 'memory'];
    for (const dirName of expectedDirs) {
      const fullDir = path.join(targetPath, dirName);
      assert.ok(
        fs.existsSync(fullDir) && fs.statSync(fullDir).isDirectory(),
        `Diretório "${dirName}" deve existir em ${targetPath}`
      );
    }

    // Garante arquivos essenciais injetados
    assert.ok(fs.existsSync(path.join(targetPath, 'scripts', 'reference_checker.py')));
    assert.ok(fs.existsSync(path.join(targetPath, 'standards', 'checklists.md')));
    assert.ok(fs.existsSync(path.join(targetPath, 'memory', 'memory.schema.json')));
    assert.ok(fs.existsSync(path.join(targetPath, 'workflow', 'orchestrator.md')));

    // Garante ausência de arquivos duplicados obsoletos dentro de skills/
    const obsoletePaths = [
      path.join(targetPath, 'skills', 'writerkit-init', 'memory', 'schema.md'),
      path.join(targetPath, 'skills', 'writerkit-init', 'resources', 'checklists.md'),
      path.join(targetPath, 'skills', 'writerkit-init', 'scripts', 'reference_checker.py'),
      path.join(targetPath, 'skills', 'writerkit-validation', 'scripts', 'reference_checker.py')
    ];
    for (const obsoletePath of obsoletePaths) {
      assert.equal(
        fs.existsSync(obsoletePath),
        false,
        `Arquivo duplicado obsoleto não deve existir: ${obsoletePath}`
      );
    }

    const duplicateScriptsInSkills = collectFiles(
      path.join(targetPath, 'skills'),
      (_fullPath, name) => name === 'reference_checker.py' || name === 'orchestrator.md' || name === 'checklists.md' || name === 'schema.md'
    );
    assert.deepEqual(
      duplicateScriptsInSkills,
      [],
      'Não devem existir cópias duplicadas obsoletas de scripts/workflows/standards/schema dentro de skills/'
    );

    const normalizedTarget = targetPath.replace(/\\/g, '/');

    // Verifica substituição completa de {{TARGET_DIR}} e {{HOMEDIR}} em todos os tools.json e .md
    const checkedFiles = [
      ...collectFiles(path.join(targetPath, 'skills'), (_p, name) => name === 'tools.json' || name.endsWith('.md')),
      ...collectFiles(path.join(targetPath, 'workflow'), (_p, name) => name === 'tools.json' || name.endsWith('.md'))
    ];
    assert.ok(checkedFiles.length > 0, 'Deve haver arquivos tools.json e .md injetados');

    for (const filePath of checkedFiles) {
      const content = fs.readFileSync(filePath, 'utf8');
      assert.equal(
        content.includes('{{TARGET_DIR}}'),
        false,
        `Placeholder {{TARGET_DIR}} não substituído em ${filePath}`
      );
      assert.equal(
        content.includes('{{HOMEDIR}}'),
        false,
        `Placeholder {{HOMEDIR}} não substituído em ${filePath}`
      );
    }

    // Confirma que os arquivos-chave contêm o caminho real injetado
    const initTools = fs.readFileSync(
      path.join(targetPath, 'skills', 'writerkit-init', 'resources', 'tools.json'),
      'utf8'
    );
    const valTools = fs.readFileSync(
      path.join(targetPath, 'skills', 'writerkit-validation', 'resources', 'tools.json'),
      'utf8'
    );
    const initSkill = fs.readFileSync(
      path.join(targetPath, 'skills', 'writerkit-init', 'SKILL.md'),
      'utf8'
    );
    const orchestrator = fs.readFileSync(
      path.join(targetPath, 'workflow', 'orchestrator.md'),
      'utf8'
    );

    assert.ok(initTools.includes(`${normalizedTarget}/scripts/reference_checker.py`));
    assert.ok(valTools.includes(`${normalizedTarget}/scripts/reference_checker.py`));
    assert.ok(initSkill.includes(`${normalizedTarget}/workflow/orchestrator.md`));
    assert.ok(orchestrator.includes(`${normalizedTarget}/standards/checklists.md`));
  }

  it('injeta os 5 diretórios e substitui placeholders com injectSkills({ homeDir })', () => {
    const fakeHome = createTempDir('writerkit-inject-home-');
    const cliDir = path.join(fakeHome, '.gemini', 'antigravity-cli');
    const ideDir = path.join(fakeHome, '.gemini', 'antigravity-ide');
    fs.mkdirSync(cliDir, { recursive: true });
    fs.mkdirSync(ideDir, { recursive: true });

    const targets = injectSkills({ homeDir: fakeHome });

    assert.deepEqual(targets, [cliDir, ideDir]);
    assertInjectedEcosystem(cliDir);
    assertInjectedEcosystem(ideDir);
  });

  it('injeta os 5 diretórios e substitui placeholders com injectSkills({ targetDir })', () => {
    const customTarget = path.join(createTempDir('writerkit-inject-target-'), 'custom-antigravity');

    const targets = injectSkills({ targetDir: customTarget });

    assert.deepEqual(targets, [customTarget]);
    assertInjectedEcosystem(customTarget);
  });

  it('replacePlaceholders substitui {{HOMEDIR}} e {{TARGET_DIR}} em tools.json e arquivos .md', () => {
    const dir = createTempDir('writerkit-placeholders-');
    const fakeHome = '/tmp/fake-home';
    const fakeTarget = '/tmp/fake-home/.gemini/antigravity-ide';

    const toolsPath = path.join(dir, 'tools.json');
    const mdPath = path.join(dir, 'SKILL.md');
    fs.writeFileSync(toolsPath, '{"cmd": "{{HOMEDIR}}/bin && {{TARGET_DIR}}/scripts/check.py"}', 'utf8');
    fs.writeFileSync(mdPath, 'Home: {{HOMEDIR}}\nTarget: {{TARGET_DIR}}\n', 'utf8');

    replacePlaceholders(dir, fakeTarget, fakeHome);

    assert.equal(
      fs.readFileSync(toolsPath, 'utf8'),
      '{"cmd": "/tmp/fake-home/bin && /tmp/fake-home/.gemini/antigravity-ide/scripts/check.py"}'
    );
    assert.equal(
      fs.readFileSync(mdPath, 'utf8'),
      'Home: /tmp/fake-home\nTarget: /tmp/fake-home/.gemini/antigravity-ide\n'
    );
  });
});
