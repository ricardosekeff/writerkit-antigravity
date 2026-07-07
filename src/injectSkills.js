import fs from 'fs';
import path from 'path';
import os from 'os';
import chalk from 'chalk';
import { fileURLToPath } from 'url';

// Configuração necessária para usar __dirname em módulos ES (type: "module")
const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);

export function injectSkills() {
  console.log(chalk.blue(`\n📦 A iniciar a injeção de skills no Antigravity...`));

  // 1. Caminho de origem: a pasta 'skills' que está dentro do nosso pacote npm
  const sourceSkillsPath = path.join(__dirname, '..', 'skills');

  // 2. Caminho de destino: encontrar a pasta Home (os.homedir()) do utilizador 
  // Funciona em Windows (C:\Users\Nome), macOS (/Users/Nome) e Linux (/home/nome)
  const targetAntigravityPath = path.join(os.homedir(), '.gemini', 'antigravity', 'skills', 'writerkit');

  // Verifica se a pasta 'skills' existe no instalador para evitar erros
  if (!fs.existsSync(sourceSkillsPath)) {
    console.log(chalk.yellow(`   ⚠️ Aviso: A pasta 'skills' não foi encontrada no seu instalador original. A injeção foi ignorada.`));
    return;
  }

  // 3. Garante que a árvore de diretórios de destino existe. Se não existir, cria-a.
  if (!fs.existsSync(targetAntigravityPath)) {
    fs.mkdirSync(targetAntigravityPath, { recursive: true });
  }

  // 4. Copia os ficheiros de forma recursiva da origem para o destino
  try {
    // cpSync com recursive: true requer Node.js v16.7.0 ou superior
    fs.cpSync(sourceSkillsPath, targetAntigravityPath, { recursive: true });
    console.log(chalk.green(`   ✅ Skills injetadas com sucesso em: ${targetAntigravityPath}`));
  } catch (error) {
    console.error(chalk.red(`   ❌ Erro ao injetar as skills: ${error.message}`));
  }
}
