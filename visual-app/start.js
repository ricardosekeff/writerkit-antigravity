#!/usr/bin/env node

import { spawn } from 'child_process';
import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';
import chalk from 'chalk';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);

const backendDir = path.join(__dirname, 'backend');
const frontendDir = path.join(__dirname, 'frontend');
const frontendDist = path.join(frontendDir, 'dist');
const isDev = process.argv.includes('--dev');
const port = process.env.WRITERKIT_PORT || '8765';

function resolvePython() {
  const venvUnix = path.join(backendDir, '.venv', 'bin', 'python');
  const venvWin = path.join(backendDir, '.venv', 'Scripts', 'python.exe');
  if (fs.existsSync(venvUnix)) return venvUnix;
  if (fs.existsSync(venvWin)) return venvWin;
  return process.platform === 'win32' ? 'python' : 'python3';
}

const pythonBin = resolvePython();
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

console.log(chalk.blue(`[BACKEND] Iniciando FastAPI + Antigravity SDK em http://localhost:${port}...`));
const backend = spawn(
  pythonBin,
  ['-m', 'uvicorn', 'server:app', '--host', '127.0.0.1', '--port', port],
  {
    cwd: backendDir,
    stdio: 'inherit',
    env: { ...process.env, WRITERKIT_PORT: port }
  }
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
    stdio: 'inherit'
  });
  children.push(frontend);
  console.log(chalk.green('\n[PRONTO] Abra no navegador: http://localhost:5173\n'));
} else {
  console.log(chalk.green(`\n[PRONTO] Abra no navegador: http://localhost:${port}\n`));
}
