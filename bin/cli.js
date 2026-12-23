#!/usr/bin/env node

import fs from 'fs';
import path from 'path';
import { spawn } from 'child_process';
import { fileURLToPath } from 'url';
import chalk from 'chalk';
import { runInteractiveMenu } from '../src/interactiveMenu.js';
import { injectSkills } from '../src/injectSkills.js';
import { checkEnvironment } from '../src/checkEnvironment.js';
import { processTemplate } from '../src/templateProcessor.js';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);

function getPackageVersion() {
  const pkgPath = path.join(__dirname, '../package.json');
  const pkg = JSON.parse(fs.readFileSync(pkgPath, 'utf8'));
  return pkg.version;
}

function printHelp() {
  console.log(`
Uso: create-writerkit <pasta-do-projeto> [opções]

Argumentos:
  <pasta-do-projeto>     Nome da pasta do projeto (use "." para o diretório atual)

Opções:
  -h, --help             Exibe esta mensagem de ajuda e sai
  -v, --version          Exibe a versão do CLI e sai
  --visual               Inicia o Visual WriterKit (editora interativa 16-bit no navegador)
  --target <dir>         Define o diretório alvo para injeção de skills, workflows e scripts

Exemplos:
  npx create-writerkit meu-livro
  npx create-writerkit .
  npx create-writerkit meu-livro --target ~/.gemini/antigravity-ide
  npx create-writerkit --visual
`);
}

function parseArgs(argv) {
  let folderName = null;
  let targetDir = undefined;
  let showHelp = false;
  let showVersion = false;
  let launchVisual = false;

  for (let i = 0; i < argv.length; i++) {
    const arg = argv[i];

    if (arg === '-h' || arg === '--help') {
      showHelp = true;
    } else if (arg === '-v' || arg === '--version') {
      showVersion = true;
    } else if (arg === '--visual') {
      launchVisual = true;
    } else if (arg === '--target') {
      const next = argv[i + 1];
      if (!next || next.startsWith('-')) {
        return { error: 'A opção "--target" requer um caminho de diretório.' };
      }
      targetDir = next;
      i++;
    } else if (arg.startsWith('--target=')) {
      const value = arg.slice('--target='.length).trim();
      if (!value) {
        return { error: 'A opção "--target" requer um caminho de diretório.' };
      }
      targetDir = value;
    } else if (arg.startsWith('-')) {
      return { error: `Opção desconhecida: "${arg}". Use --help para ver as opções disponíveis.` };
    } else {
      if (folderName !== null) {
        return { error: `Argumento inesperado: "${arg}". Informe apenas o nome da pasta do projeto.` };
      }
      folderName = arg;
    }
  }

  return { folderName, targetDir, showHelp, showVersion, launchVisual, error: null };
}

function validateFolderName(folderName) {
  if (!folderName || !folderName.trim()) {
    return 'O nome da pasta do projeto não pode ser vazio.';
  }

  const trimmed = folderName.trim();

  if (trimmed === '.' || trimmed === './') {
    return null;
  }

  if (/[<>:"|?*\x00-\x1f\\/]/.test(trimmed)) {
    return `Nome de pasta inválido: "${folderName}". Remova caracteres proibidos (< > : " | ? * \\ /).`;
  }

  if (trimmed === '..') {
    return `Nome de pasta inválido: "${folderName}". Use um nome de pasta válido ou "." para o diretório atual.`;
  }

  return null;
}

function escapeLatex(text) {
  return String(text).replace(/[&%$#_{}]/g, '\\$&');
}

async function main() {
  const parsed = parseArgs(process.argv.slice(2));

  if (parsed.error) {
    console.error(chalk.red(`Erro: ${parsed.error}`));
    process.exit(1);
  }

  if (parsed.showHelp) {
    printHelp();
    process.exit(0);
  }

  if (parsed.showVersion) {
    console.log(getPackageVersion());
    process.exit(0);
  }

  if (parsed.launchVisual) {
    const visualStarter = path.join(__dirname, '../visual-app/start.js');
    const child = spawn(process.execPath, [visualStarter], { stdio: 'inherit' });
    child.on('exit', (code, signal) => {
      if (signal) process.kill(process.pid, signal);
      process.exit(code ?? 0);
    });
    return;
  }

  if (parsed.folderName === null) {
    console.error(chalk.red('Erro: Por favor, forneça o nome da pasta do projeto!'));
    console.log(chalk.cyan('Exemplo de uso: npx create-writerkit nome-da-pasta'));
    console.log(chalk.gray('Use --help para ver todas as opções disponíveis.'));
    process.exit(1);
  }

  const folderError = validateFolderName(parsed.folderName);
  if (folderError) {
    console.error(chalk.red(`Erro: ${folderError}`));
    process.exit(1);
  }

  const folderName = parsed.folderName.trim();
  const isCurrentDir = folderName === '.' || folderName === './';
  const projectPath = isCurrentDir ? process.cwd() : path.resolve(process.cwd(), folderName);

  if (!isCurrentDir && fs.existsSync(projectPath)) {
    console.error(chalk.red(`Erro: A pasta "${folderName}" já existe neste diretório.`));
    process.exit(1);
  }

  // 1. CHAMA O MENU INTERATIVO
  const userConfig = await runInteractiveMenu();

  if (!userConfig.acceptsStructure) {
    console.log(chalk.yellow('\nOperação cancelada pelo usuário. O WriterKit requer a sua estrutura de pastas para funcionar.'));
    process.exit(0);
  }

  const displayTarget = isCurrentDir ? 'diretório atual (.)' : `./${folderName}`;
  console.log(chalk.blue(`\n[Construindo] Estruturando projeto em ${displayTarget}...\n`));
  fs.mkdirSync(projectPath, { recursive: true });

  // 2. CRIA A ESTRUTURA DE PASTAS
  const folders = ['chapters', 'codes', 'images', 'configs', 'fonts', 'templates', 'output', 'memory'];
  folders.forEach(folder => {
    fs.mkdirSync(path.join(projectPath, folder), { recursive: true });
  });
  console.log(chalk.green(`   [OK] Árvore de diretórios gerada.`));

  // Cria o main.tex padrão do WriterKit caso ainda não exista
  const mainTexPath = path.join(projectPath, 'main.tex');
  if (!fs.existsSync(mainTexPath)) {
    const escapedTitle = escapeLatex(userConfig.bookTitle);
    const mainTexContent = `\\documentclass{article}\n\\usepackage[utf8]{inputenc}\n\n\\title{${escapedTitle}}\n\\author{Autor}\n\n\\begin{document}\n\n\\maketitle\n\n% Arquivo mestre gerado pelo WriterKit\n\\end{document}\n`;
    fs.writeFileSync(mainTexPath, mainTexContent, 'utf8');
  }

  // Variável para armazenar o DNA do template (agora com a propriedade guidelines vazia por padrão)
  let extractedDNA = {
    commands: [],
    environments: [],
    colors: [],
    guidelines: [],
    listingsConfig: "N/A"
  };

  // SE O USUÁRIO TEM UM TEMPLATE, ACIONA O PROCESSADOR AQUI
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
        notes: `Orientação extraída dos arquivos do template: ${rule}`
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
      bibliography_standard: "Pendente",
      writing_density: userConfig.writingDensity,
      visual_style: "TikZ / Padrão do template",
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
    decision_log: initialDecisionLog // Agora usa a array dinâmica que criamos!
  }, null, 2);

  fs.writeFileSync(path.join(projectPath, 'memory', 'memory.json'), memoryJsonContent, 'utf8');
  console.log(chalk.green(`   [OK] Arquivo memory.json populado com o DNA e as Regras do seu template.`));

  // --- FIM DA CRIAÇÃO DA MEMÓRIA ---

  // 4. CHAMA OS DEMAIS SCRIPTS (Skills e Python)
  injectSkills({ targetDir: parsed.targetDir });
  checkEnvironment(projectPath);

  console.log(chalk.blue(`\n[Pronto] Tudo pronto, ${userConfig.bookTitle} configurado!`));
  console.log(chalk.yellow(`   Próximos passos:`));
  if (!isCurrentDir) {
    console.log(chalk.white(`   cd ${folderName}`));
  }
  console.log(chalk.gray(`   Abra o Gemini CLI e peça para iniciar o projeto!\n`));
}

// Executa a função principal
main();
