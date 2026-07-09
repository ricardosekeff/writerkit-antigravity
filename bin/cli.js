#!/usr/bin/env node

import fs from 'fs';
import path from 'path';
import chalk from 'chalk';
import { runInteractiveMenu } from '../src/interactiveMenu.js';
import { injectSkills } from '../src/injectSkills.js';
import { checkEnvironment } from '../src/checkEnvironment.js';
import { processTemplate } from '../src/templateProcessor.js';

async function main() {
  const folderName = process.argv[2];

  if (!folderName) {
    console.error(chalk.red('Erro: Por favor, forneça o nome da pasta do projeto!'));
    console.log(chalk.cyan('Exemplo de uso: npx create-writerkit nome-da-pasta'));
    process.exit(1);
  }

  const projectPath = path.join(process.cwd(), folderName);

  if (fs.existsSync(projectPath)) {
    console.error(chalk.red(`Erro: A pasta "${folderName}" já existe neste diretório.`));
    process.exit(1);
  }

  // 1. CHAMA O MENU INTERATIVO
  const userConfig = await runInteractiveMenu();

  if (!userConfig.acceptsStructure) {
    console.log(chalk.yellow('\nOperação cancelada pelo utilizador. O WriterKit requer a sua estrutura de pastas para funcionar.'));
    process.exit(0);
  }

  console.log(chalk.blue(`\n[Construindo] Estruturando projeto em ./${folderName}...\n`));
  fs.mkdirSync(projectPath);

  // 2. CRIA A ESTRUTURA DE PASTAS
  const folders = ['chapters', 'codes', 'images', 'configs', 'fonts', 'templates', 'output', 'memory'];
  folders.forEach(folder => {
    fs.mkdirSync(path.join(projectPath, folder));
  });
  console.log(chalk.green(`   [OK] Árvore de diretórios gerada.`));

  // Cria o main.tex padrão do WriterKit
  const mainTexContent = `\\documentclass{article}\n\\usepackage[utf8]{inputenc}\n\n\\title{Ainda Não Definido}\n\\author{Autor}\n\n\\begin{document}\n\n\\maketitle\n\n% Ficheiro mestre gerado pelo WriterKit\n\\end{document}`;
  fs.writeFileSync(path.join(projectPath, 'main.tex'), mainTexContent);

  // Variável para armazenar o DNA do template (agora com a propriedade guidelines vazia por padrão)
  let extractedDNA = {
    commands: [],
    environments: [],
    colors: [],
    guidelines: [],
    listingsConfig: "N/A"
  };

  // SE O UTILIZADOR TEM UM TEMPLATE, ACIONA O PROCESSADOR AQUI
  if (userConfig.hasLatexTemplate && userConfig.templatePath) {
    const dnaResult = processTemplate(userConfig.templatePath, projectPath);
    if (dnaResult) {
      extractedDNA = dnaResult;
    }
  }

  // --- INÍCIO DA CRIAÇÃO DA MEMÓRIA ---

  // Constrói o histórico inicial do log de decisões
  const initialDecisionLog = [
    {
      timestamp: new Date().toISOString(),
      phase: "Initial Setup",
      notes: "Projeto estruturado e template analisado via assistente npx."
    }
  ];

  // SE EXISTIREM REGRAS NO TEMPLATE, INJETA ELAS NO LOG PARA A IA LER
  if (extractedDNA.guidelines && extractedDNA.guidelines.length > 0) {
    extractedDNA.guidelines.forEach(rule => {
      initialDecisionLog.push({
        timestamp: new Date().toISOString(),
        phase: "Template Guidelines",
        status: "MANDATORY RULE",
        notes: `Orientação extraída dos ficheiros do template: ${rule}`
      });
    });
  }

  // 3. INJETA OS DADOS DO MENU E O DNA DIRETAMENTE NA MEMÓRIA DA IA
  const memoryJsonContent = JSON.stringify({
    project: {
      title: userConfig.bookTitle,
      type: userConfig.bookType,
      tone: userConfig.writingTone,
      language: "pt-BR",
      code_language: userConfig.hasCode ? userConfig.codeLanguage : "Nenhum",
      bibliography_types: userConfig.bibliographyTypes,
      writing_density: userConfig.writingDensity,
      status: "Configurado via npx",
      latex_template: userConfig.hasLatexTemplate ? `Template importado de: ${userConfig.templatePath}` : "Padrão do sistema"
    },
    template_dna: {
      allowed_commands: extractedDNA.commands,
      allowed_environments: extractedDNA.environments,
      official_colors: extractedDNA.colors
    },
    latex_config: {
      listings_literate: userConfig.hasCode ? "Pendente mapeamento para " + userConfig.codeLanguage : "N/A",
      listings_setup: extractedDNA.listingsConfig
    },
    chapters: [],
    decision_log: initialDecisionLog // Agora usa a array dinâmica que criámos!
  }, null, 2);

  fs.writeFileSync(path.join(projectPath, 'memory', 'memory.json'), memoryJsonContent);
  console.log(chalk.green(`   [OK] Ficheiro memory.json populado com o DNA e as Regras do seu template.`));
  
  // --- FIM DA CRIAÇÃO DA MEMÓRIA ---

  // 4. CHAMA OS DEMAIS SCRIPTS (Skills e Python)
  injectSkills();
  checkEnvironment(projectPath);

  console.log(chalk.blue(`\n[Pronto] Tudo pronto, ${userConfig.bookTitle} configurado!`));
  console.log(chalk.yellow(`   Próximos passos:`));
  console.log(chalk.white(`   cd ${folderName}`));
  console.log(chalk.gray(`   Abra o Gemini CLI e peça para iniciar o projeto!\n`));
}

// Executa a função principal
main();
