import { execSync } from 'child_process';
import path from 'path';
import chalk from 'chalk';

export function checkEnvironment(projectPath) {
  console.log(chalk.blue(`\n[PYTHON] Verificando as dependências do sistema...`));

  let pythonCmd = 'python3';
  let pythonDetected = false;

  try {
    execSync(`${pythonCmd} --version`, { stdio: 'ignore' });
    pythonDetected = true;
  } catch (err) {
    try {
      pythonCmd = 'python';
      execSync(`${pythonCmd} --version`, { stdio: 'ignore' });
      pythonDetected = true;
    } catch (err2) {
      console.log(chalk.yellow(`   [AVISO] O Python 3 não foi detectado no seu sistema.`));
      console.log(chalk.yellow(`           A validação de referências (reference_checker.py) requer o Python para funcionar.`));
      return;
    }
  }

  try {
    const pythonVersion = execSync(`${pythonCmd} --version`).toString().trim();
    console.log(chalk.green(`   [OK] Python detectado: ${pythonVersion}`));

    // Caminho para o novo ambiente virtual dentro do projeto do livro
    const venvPath = path.join(projectPath, 'venv');
    console.log(chalk.blue(`   [VENV] Preparando o ambiente virtual em ./venv...`));
    
    // Cria o ambiente virtual
    execSync(`${pythonCmd} -m venv "${venvPath}"`);
    console.log(chalk.green(`   [OK] Ambiente virtual criado com sucesso.`));

  } catch (error) {
    console.log(chalk.yellow(`   [AVISO] Falha ao criar o ambiente virtual (venv).`));
    console.log(chalk.yellow(`           Certifique-se de ter o módulo venv instalado (ex: 'sudo apt install python3-venv' no Ubuntu/Debian).`));
  }
}
