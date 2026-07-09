import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';
import chalk from 'chalk';
import os from 'os';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);

export function injectSkills() {
  console.log(chalk.blue(`\n⚙️  A injetar ecossistema no Antigravity...`));

  const homeDir = os.homedir();

  // Mapeamento de todas as pastas que precisam ir para o Antigravity
  const resourcesToInject = [
    {
      name: 'Skills',
      src: path.join(__dirname, '../skills'),
      dest: path.join(homeDir, '.gemini', 'antigravity', 'skills')
    },
    {
      name: 'Workflows',
      src: path.join(__dirname, '../workflow'),
      dest: path.join(homeDir, '.gemini', 'antigravity', 'workflow')
    },
    {
      name: 'Scripts',
      src: path.join(__dirname, '../scripts'), // Mapeia uma pasta scripts na raiz, se existir
      dest: path.join(homeDir, '.gemini', 'antigravity', 'scripts')
    }
  ];

  resourcesToInject.forEach(resource => {
    try {
      // Se a pasta não existir no pacote baixado, avisa discretamente e pula
      if (!fs.existsSync(resource.src)) {
        console.warn(chalk.yellow(`   ⚠️  Aviso: Diretório '${resource.name}' não encontrado no pacote do NPM.`));
        return; 
      }

      // Cria a pasta de destino no computador do utilizador
      if (!fs.existsSync(resource.dest)) {
        fs.mkdirSync(resource.dest, { recursive: true });
      }

      // Copia os ficheiros e imprime o progresso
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
