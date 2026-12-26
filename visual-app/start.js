#!/usr/bin/env node

import { spawn, spawnSync } from 'child_process';
import fs from 'fs';
import os from 'os';
import path from 'path';
import { fileURLToPath } from 'url';
import chalk from 'chalk';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);

const backendDir = path.join(__dirname, 'backend');
const frontendDir = path.join(__dirname, 'frontend');
const frontendDist = path.join(frontendDir, 'dist');
const requirementsFile = path.join(backendDir, 'requirements.txt');
const isDev = process.argv.includes('--dev');
const port = process.env.WRITERKIT_PORT || '8765';

const userHomeRoot = path.join(os.homedir(), '.writerkit');
const cachedVenvDir = path.join(userHomeRoot, 'visual-venv');
const defaultWorkspaceDir = path.join(userHomeRoot, 'workspace');

function venvPythonPath(venvDir) {
  return process.platform === 'win32'
    ? path.join(venvDir, 'Scripts', 'python.exe')
    : path.join(venvDir, 'bin', 'python');
}

function findSystemPython() {
  for (const cmd of process.platform === 'win32' ? ['python', 'python3'] : ['python3', 'python']) {
    const res = spawnSync(cmd, ['--version'], { stdio: 'ignore' });
    if (res.status === 0) return cmd;
  }
  return null;
}

function ensurePythonEnvironment() {
  // 1. Ambiente de desenvolvimento local (repositório)
  const localVenvPy = venvPythonPath(path.join(backendDir, '.venv'));
  if (fs.existsSync(localVenvPy)) {
    return { pythonBin: localVenvPy, isLocalDev: true };
  }

  // 2. Cache persistente do usuário (~/.writerkit/visual-venv) — ideal para npx / npm -g
  const cachedPy = venvPythonPath(cachedVenvDir);
  if (fs.existsSync(cachedPy)) {
    return { pythonBin: cachedPy, isLocalDev: false };
  }

  const sysPy = findSystemPython();
  if (!sysPy) {
    console.error(chalk.red('[ERRO] Python 3.10+ não encontrado no sistema. Instale Python 3 para executar o Visual WriterKit.'));
    process.exit(1);
  }

  console.log(chalk.yellow(`[SETUP] Primeira execução detectada — preparando ambiente Python em ${cachedVenvDir}...`));
  fs.mkdirSync(userHomeRoot, { recursive: true });

  const createVenv = spawnSync(sysPy, ['-m', 'venv', cachedVenvDir], { stdio: 'inherit' });
  if (createVenv.status !== 0 || !fs.existsSync(cachedPy)) {
    console.error(chalk.red('[ERRO] Falha ao criar ambiente virtual Python (venv). No Ubuntu/Debian, instale: sudo apt install python3-venv'));
    process.exit(1);
  }

  console.log(chalk.blue('[SETUP] Instalando dependências do backend (FastAPI, Uvicorn, fpdf2, google-antigravity)...'));
  const pipInstall = spawnSync(cachedPy, ['-m', 'pip', 'install', '-r', requirementsFile], {
    stdio: 'inherit',
  });
  if (pipInstall.status !== 0) {
    console.error(chalk.red('[ERRO] Falha ao instalar dependências Python do backend.'));
    process.exit(1);
  }

  console.log(chalk.green('[OK] Ambiente Python pronto!\n'));
  return { pythonBin: cachedPy, isLocalDev: false };
}

const { pythonBin, isLocalDev } = ensurePythonEnvironment();
const workspaceDir = process.env.WRITERKIT_WORKSPACE_DIR || (isLocalDev ? path.join(backendDir, 'workspace') : defaultWorkspaceDir);
const children = [];

function shutdown() {
  for (const child of children) {
    if (!child.killed) {
      child.kill('SIGTERM');
    }
  }
  process.exit(0);
}

process.on('SIGINT', shutdown);
process.on('SIGTERM', shutdown);

console.log(chalk.cyan('\n============================================================'));
console.log(chalk.cyan('  Visual WriterKit — Editora 16-bit (Localhost)'));
console.log(chalk.cyan('============================================================\n'));

if (!isDev && !fs.existsSync(frontendDist)) {
  console.log(chalk.yellow('[AVISO] Frontend ainda não compilado. Execute: cd visual-app/frontend && npm run build'));
  console.log(chalk.yellow('        Ou rode com --dev para usar o servidor Vite de desenvolvimento.\n'));
}

console.log(chalk.gray(`[WORKSPACE] Livros e prateleira salvos em: ${workspaceDir}`));
console.log(chalk.blue(`[BACKEND] Iniciando FastAPI + Antigravity SDK em http://localhost:${port}...`));
const backend = spawn(
  pythonBin,
  ['-m', 'uvicorn', 'server:app', '--host', '127.0.0.1', '--port', port],
  {
    cwd: backendDir,
    stdio: 'inherit',
    env: {
      ...process.env,
      WRITERKIT_PORT: port,
      WRITERKIT_WORKSPACE_DIR: workspaceDir,
    },
  },
);
children.push(backend);

backend.on('exit', (code) => {
  if (code !== null && code !== 0) {
    console.error(chalk.red(`[BACKEND] Encerrado com código ${code}.`));
    shutdown();
  }
});

if (isDev) {
  console.log(chalk.blue('[FRONTEND] Iniciando Vite dev server em http://localhost:5173...'));
  const npmCmd = process.platform === 'win32' ? 'npm.cmd' : 'npm';
  const frontend = spawn(npmCmd, ['run', 'dev'], {
    cwd: frontendDir,
    stdio: 'inherit',
  });
  children.push(frontend);
  console.log(chalk.green('\n[PRONTO] Abra no navegador: http://localhost:5173\n'));
} else {
  console.log(chalk.green(`\n[PRONTO] Abra no navegador: http://localhost:${port}\n`));
}
