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
  console.log(chalk.blue(`\n⚙️  A injetar ecossistema no Antigravity...`));

  const targetPath = getAntigravityPath();
  console.log(chalk.gray(`   🔍 Diretório alvo detetado: ${targetPath}`));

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
        console.warn(chalk.yellow(`   ⚠️  Aviso: Diretório '${resource.name}' não encontrado no pacote do NPM.`));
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
              console.log(chalk.cyan(`      📂 Estruturando: ${resource.name}/${relativePath}`));
            } else {
              console.log(chalk.gray(`      📄 Instalando: ${resource.name}/${relativePath}`));
            }
          }
          return true;
        }
      });
      
      console.log(chalk.green(`   ✅ ${resource.name} injetados com sucesso!`));

    } catch (error) {
      console.error(chalk.red(`   ❌ Erro ao injetar ${resource.name}: ${error.message}`));
    }
  });
}
