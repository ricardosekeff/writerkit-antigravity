import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';
import chalk from 'chalk';
import os from 'os';

// Descobre o caminho absoluto do próprio pacote do NPM
const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);

export function injectSkills() {
  console.log(chalk.blue(`\n⚙️  Injetando skills e workflows no Antigravity...`));

  // Aponta para a pasta 'skills' verdadeira na estrutura do pacote
  const sourceSkillsPath = path.join(__dirname, '../skills');
  
  // Diretório de destino no computador do usuário
  const homeDir = os.homedir();
  const destSkillsPath = path.join(homeDir, '.gemini', 'antigravity', 'skills', 'writerkit');

  try {
    // Verificação de segurança
    if (!fs.existsSync(sourceSkillsPath)) {
      console.warn(chalk.yellow(`   ⚠️  Aviso: Diretório 'skills' não encontrado no pacote baixado.`));
      console.warn(chalk.gray(`      (Caminho procurado: ${sourceSkillsPath})`));
      return;
    }

    // Cria a pasta de destino caso não exista
    if (!fs.existsSync(destSkillsPath)) {
      fs.mkdirSync(destSkillsPath, { recursive: true });
    }

    // Copia de forma recursiva e imprime o progresso
    fs.cpSync(sourceSkillsPath, destSkillsPath, { 
      recursive: true,
      filter: (src, dest) => {
        // Calcula o caminho relativo para exibir uma mensagem mais limpa no terminal
        const relativePath = path.relative(sourceSkillsPath, src);
        
        // Evita imprimir a própria pasta raiz
        if (relativePath) {
          const isDirectory = fs.statSync(src).isDirectory();
          if (isDirectory) {
            console.log(chalk.cyan(`      📂 Estruturando: ${relativePath}`));
          } else {
            console.log(chalk.gray(`      📄 Instalando: ${relativePath}`));
          }
        }
        
        // Retorna true para autorizar a cópia do arquivo/diretório
        return true; 
      }
    });

    console.log(chalk.green(`   ✅ Processo de injeção concluído com sucesso!`));
    
  } catch (error) {
    console.error(chalk.red(`   ❌ Erro crítico ao injetar skills: ${error.message}`));
  }
}
