import { execSync } from 'child_process';
import path from 'path';
import chalk from 'chalk';

export function checkEnvironment(projectPath) {
  console.log(chalk.blue(`\n🐍 A verificar as dependências do sistema...`));

  try {
    // Tenta executar o comando python3
    let pythonCmd = 'python3';
    
    try {
      execSync(`${pythonCmd} --version`, { stdio: 'ignore' });
    } catch (err) {
      // Fallback para 'python' caso no Windows esteja mapeado apenas como python
      pythonCmd = 'python';
      execSync(`${pythonCmd} --version`, { stdio: 'ignore' });
    }

    const pythonVersion = execSync(`${pythonCmd} --version`).toString().trim();
    console.log(chalk.green(`   ✅ Python detetado: ${pythonVersion}`));

    // Caminho para o novo ambiente virtual dentro do projeto do livro
    const venvPath = path.join(projectPath, 'venv');
    console.log(chalk.blue(`   📦 A preparar o ambiente virtual em ./venv...`));
    
    // Cria o ambiente virtual
    execSync(`${pythonCmd} -m venv "${venvPath}"`);
    console.log(chalk.green(`   ✅ Ambiente virtual criado com sucesso.`));

  } catch (error) {
    // Se falhar, avisa o utilizador, mas não impede a criação do projeto
    console.log(chalk.yellow(`   ⚠️ Aviso: O Python 3 não foi detetado no seu sistema.`));
    console.log(chalk.yellow(`      A validação de referências (reference_checker.py) requer o Python para funcionar.`));
  }
}
