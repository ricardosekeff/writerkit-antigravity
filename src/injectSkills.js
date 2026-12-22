import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';
import chalk from 'chalk';
import os from 'os';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);

// Função agnóstica para descobrir todos os diretórios ativos do Antigravity
export function getAntigravityPaths(homeDir = os.homedir()) {
  const geminiDir = path.join(homeDir, '.gemini');
  const defaultPath = path.join(geminiDir, 'antigravity-ide');

  if (fs.existsSync(geminiDir)) {
    const contents = fs.readdirSync(geminiDir, { withFileTypes: true });

    // Filtra todas as pastas que começam com 'antigravity' em ordem determinística
    const antigravityDirs = contents
      .filter(dirent => dirent.isDirectory() && dirent.name.startsWith('antigravity'))
      .map(dirent => dirent.name)
      .sort()
      .map(dirName => path.join(geminiDir, dirName));

    if (antigravityDirs.length > 0) {
      return antigravityDirs;
    }
  }

  // Se a pasta .gemini não existir ou não contiver diretórios antigravity*, retorna o padrão moderno
  return [defaultPath];
}

export function injectSkills(options = {}) {
  const { targetDir, homeDir = os.homedir() } = options;
  console.log(chalk.blue(`\n[SETUP] Injetando ecossistema no Antigravity...`));

  const targetPaths = targetDir ? [targetDir] : getAntigravityPaths(homeDir);

  for (const targetPath of targetPaths) {
    console.log(chalk.gray(`   [DETECTOR] Diretório alvo detectado: ${targetPath}`));

    const resourcesToInject = [
      {
        name: 'Skills',
        src: path.join(__dirname, '../skills'),
        dest: path.join(targetPath, 'skills')
      },
      {
        name: 'Workflows',
        src: path.join(__dirname, '../workflow'),
        dest: path.join(targetPath, 'workflow')
      },
      {
        name: 'Scripts',
        src: path.join(__dirname, '../scripts'),
        dest: path.join(targetPath, 'scripts')
      },
      {
        name: 'Standards',
        src: path.join(__dirname, '../standards'),
        dest: path.join(targetPath, 'standards')
      },
      {
        name: 'Memory',
        src: path.join(__dirname, '../memory'),
        dest: path.join(targetPath, 'memory')
      }
    ];

    resourcesToInject.forEach(resource => {
      try {
        if (!fs.existsSync(resource.src)) {
          console.warn(chalk.yellow(`   [AVISO] Diretório '${resource.name}' não encontrado no pacote do NPM.`));
          return;
        }

        if (!fs.existsSync(resource.dest)) {
          fs.mkdirSync(resource.dest, { recursive: true });
        }

        fs.cpSync(resource.src, resource.dest, {
          recursive: true,
          filter: (src) => {
            const base = path.basename(src);
            if (base === '__pycache__' || base.endsWith('.pyc')) {
              return false;
            }
            const relativePath = path.relative(resource.src, src);
            if (relativePath) {
              const isDirectory = fs.statSync(src).isDirectory();
              if (isDirectory) {
                console.log(chalk.cyan(`      [Pasta] Estruturando: ${resource.name}/${relativePath}`));
              } else {
                console.log(chalk.gray(`      [Arquivo] Instalando: ${resource.name}/${relativePath}`));
              }
            }
            return true;
          }
        });

        console.log(chalk.green(`   [OK] ${resource.name} injetados com sucesso!`));
      } catch (error) {
        console.error(chalk.red(`   [ERRO] Ao injetar ${resource.name}: ${error.message}`));
      }
    });

    // Substitui {{HOMEDIR}} e {{TARGET_DIR}} nos arquivos tools.json e SKILL.md das pastas injetadas
    const placeholderDirs = [
      path.join(targetPath, 'skills'),
      path.join(targetPath, 'workflow')
    ];

    for (const dir of placeholderDirs) {
      try {
        replacePlaceholders(dir, targetPath, homeDir);
      } catch (error) {
        console.error(chalk.red(`   [ERRO] Ao substituir placeholders em ${dir}: ${error.message}`));
      }
    }
  }

  return targetPaths;
}

export function replacePlaceholders(dirPath, targetPath, homeDir = os.homedir()) {
  if (!fs.existsSync(dirPath)) return;
  const normalizedHome = homeDir.replace(/\\/g, '/');
  const normalizedTarget = (targetPath || dirPath).replace(/\\/g, '/');
  const contents = fs.readdirSync(dirPath, { withFileTypes: true });

  for (const dirent of contents) {
    const fullPath = path.join(dirPath, dirent.name);
    if (dirent.isDirectory()) {
      replacePlaceholders(fullPath, targetPath, homeDir);
    } else if (dirent.isFile() && (dirent.name === 'tools.json' || dirent.name.endsWith('.md'))) {
      let content = fs.readFileSync(fullPath, 'utf8');
      if (content.includes('{{HOMEDIR}}') || content.includes('{{TARGET_DIR}}')) {
        content = content
          .replace(/\{\{HOMEDIR\}\}/g, normalizedHome)
          .replace(/\{\{TARGET_DIR\}\}/g, normalizedTarget);
        fs.writeFileSync(fullPath, content, 'utf8');
        const displayPath = path.relative(targetPath || homeDir, fullPath);
        console.log(chalk.green(`      [PORTABILIDADE] Placeholders substituídos em ${displayPath}`));
      }
    }
  }
}

