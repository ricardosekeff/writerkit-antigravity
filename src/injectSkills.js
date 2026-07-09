import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';
import chalk from 'chalk';
import os from 'os';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);

// Função agnóstica para descobrir o diretório ativo do Antigravity
function getAntigravityPath() {
  const geminiDir = path.join(os.homedir(), '.gemini');
  const defaultPath = path.join(geminiDir, 'antigravity-ide');

  if (fs.existsSync(geminiDir)) {
    const contents = fs.readdirSync(geminiDir, { withFileTypes: true });
    
    // Filtra todas as pastas que começam com 'antigravity'
    const antigravityDirs = contents
      .filter(dirent => dirent.isDirectory() && dirent.name.startsWith('antigravity'))
      .map(dirent => dirent.name);

    if (antigravityDirs.length > 0) {
      // Prioridade 1: Estrutura nova do IDE
      if (antigravityDirs.includes('antigravity-ide')) {
        return path.join(geminiDir, 'antigravity-ide');
      }
      // Prioridade 2: Qualquer outra versão legada encontrada (ex: antigravity)
      return path.join(geminiDir, antigravityDirs[0]);
    }
  }
  
  // Se a pasta .gemini não existir ou estiver vazia, retorna o padrão moderno
  return defaultPath;
}

export function injectSkills() {
  console.log(chalk.blue(`\n[SETUP] Injetando ecossistema no Antigravity...`));

  const targetPath = getAntigravityPath();
  console.log(chalk.gray(`   [DETECTOR] Diretório alvo detetado: ${targetPath}`));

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
        filter: (src, dest) => {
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

  // Substitui {{HOMEDIR}} nos arquivos tools.json instalados
  try {
    replacePlaceholders(targetPath);
  } catch (error) {
    console.error(chalk.red(`   [ERRO] Ao substituir placeholders: ${error.message}`));
  }
}

function replacePlaceholders(dirPath) {
  if (!fs.existsSync(dirPath)) return;
  const contents = fs.readdirSync(dirPath, { withFileTypes: true });
  for (const dirent of contents) {
    const fullPath = path.join(dirPath, dirent.name);
    if (dirent.isDirectory()) {
      replacePlaceholders(fullPath);
    } else if (dirent.isFile() && dirent.name === 'tools.json') {
      let content = fs.readFileSync(fullPath, 'utf8');
      if (content.includes('{{HOMEDIR}}')) {
        const normalizedHome = os.homedir().replace(/\\/g, '/');
        content = content.replace(/\{\{HOMEDIR\}\}/g, normalizedHome);
        fs.writeFileSync(fullPath, content, 'utf8');
        console.log(chalk.green(`      [PORTABILIDADE] Placeholder {{HOMEDIR}} substituído em ${path.relative(os.homedir(), fullPath)}`));
      }
    }
  }
}

