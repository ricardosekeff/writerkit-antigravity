import { exec } from 'child_process';
import util from 'util';
import fs from 'fs';
import path from 'path';
import chalk from 'chalk';

// Permite usar chamadas de terminal de forma assíncrona (Promises)
const execAsync = util.promisify(exec);

export async function runMultiAgentPipeline(projectPath, chapterTopic) {
  console.log(chalk.blue(`\n[PLAY] Iniciando a orquestração multi-agente para: "${chapterTopic}"...`));

  // 1. CARREGAR A MEMÓRIA DO PROJETO
  const memoryPath = path.join(projectPath, 'memory', 'memory.json');
  let memory;
  try {
    const memoryData = fs.readFileSync(memoryPath, 'utf8');
    memory = JSON.parse(memoryData);
    console.log(chalk.gray(`   [INFO] Memória carregada. Status atual: ${memory.project.status}`));
  } catch (error) {
    console.error(chalk.red(`   [ERRO] Ao ler memory.json. O orquestrador foi abortado.`));
    return;
  }

  try {
    console.log(chalk.yellow(`   [PROCESSANDO] O Agente Redator e o Agente Pesquisador estão trabalhando em paralelo...\n`));

    // 2. DISPARAR OS AGENTES EM PARALELO
    // OBS: Substitua os comandos "echo" pelos comandos reais do Gemini CLI e do seu Python no futuro.
    const draftingCommand = `echo "Texto gerado via Gemini CLI para o tópico: ${chapterTopic}"`;
    const researchCommand = `python3 ${path.join(projectPath, 'venv', 'bin', 'python')} -c "print('Validação de referências concluída com sucesso.')"`;

    const draftingTask = execAsync(draftingCommand);
    const researchTask = execAsync(researchCommand);

    // O código pausa aqui e aguarda ambos finalizarem
    const [draftResult, researchResult] = await Promise.all([draftingTask, researchTask]);

    console.log(chalk.green(`   [OK] Ambos os agentes concluíram suas tarefas!`));
    console.log(chalk.cyan(`\n--- Output do Agente Pesquisador ---`));
    console.log(researchResult.stdout.trim());

    // 3. ATUALIZAR A MEMÓRIA COM OS RESULTADOS
    // Registramos a decisão e a ação no log cronológico para que a IA tenha contexto futuro
    const timestamp = new Date().toISOString();
    
    memory.decision_log.push({
      timestamp: timestamp,
      phase: "Drafting & Research (Paralelo)",
      topic: chapterTopic,
      status: "SUCCESS",
      notes: "O Agente Redator e Pesquisador concluíram a execução sem conflitos."
    });

    // Atualiza os capítulos na memória
    memory.chapters.push({
      title: chapterTopic,
      status: "Drafted",
      validation: "Approved"
    });

    // 4. SALVAR A MEMÓRIA ATUALIZADA
    fs.writeFileSync(memoryPath, JSON.stringify(memory, null, 2));
    console.log(chalk.green(`   [SALVO] memory.json atualizado com o histórico da operação.`));

  } catch (error) {
    console.error(chalk.red(`\n   [ERRO] Ocorreu um erro crítico em um dos agentes: ${error.message}`));
    
    // Em caso de erro, também registramos na memória para o loop de autocorreção agir depois
    memory.decision_log.push({
      timestamp: new Date().toISOString(),
      phase: "Drafting & Research",
      topic: chapterTopic,
      status: "FAILED",
      error_log: error.message
    });
    fs.writeFileSync(memoryPath, JSON.stringify(memory, null, 2));
  }
}
