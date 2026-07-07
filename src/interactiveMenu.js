import inquirer from 'inquirer';
import chalk from 'chalk';
import fs from 'fs';
import path from 'path';

export async function runInteractiveMenu() {
  console.log(chalk.cyan('\nBem-vindo ao assistente de configuração do WriterKit! 🚀'));
  console.log(chalk.gray('Vamos configurar os parâmetros iniciais da sua obra.\n'));

  const answers = await inquirer.prompt([
    {
      type: 'input',
      name: 'bookTitle',
      message: 'Qual é o nome do livro/projeto?',
      default: 'Meu Livro Tecnico',
      validate: input => input.trim() !== '' ? true : 'O nome do livro não pode ser vazio.'
    },
    {
      type: 'select',
      name: 'bookType',
      message: 'Qual é o tipo desta obra?',
      choices: [
        'Livro-texto (Didático)',
        'Manual Técnico / Documentação',
        'Tese / Dissertação Acadêmica',
        'Monografia / TCC',
        'Artigo Científico Extenso'
      ]
    },
    {
      type: 'select',
      name: 'writingTone',
      message: 'Qual será o tom principal da escrita?',
      choices: [
        'Científico Rigoroso (Foco em formalismo matemático e teórico)',
        'Acadêmico Padrão (Linguagem formal, foco em citações e pesquisa)',
        'Técnico / Pragmático (Direto ao ponto, focado no mercado e execução)',
        'Didático / Acessível (Linguagem amigável, analogias, passo a passo)'
      ]
    },
    {
      type: 'confirm',
      name: 'hasLatexTemplate',
      message: 'Você já possui um template LaTeX próprio (arquivos .cls, .sty, estrutura de pastas)?',
      default: false
    },
    {
      type: 'input',
      name: 'templatePath',
      message: 'Qual é o caminho (diretório absoluto ou relativo) onde o seu template está localizado?',
      // Esta pergunta só aparece se o usuário confirmou que tem um template
      when: (answers) => answers.hasLatexTemplate,
      validate: (input) => {
        const resolvedPath = path.resolve(input);
        if (fs.existsSync(resolvedPath) && fs.statSync(resolvedPath).isDirectory()) {
          return true;
        }
        return 'Diretório não encontrado. Por favor, insira um caminho válido.';
      }
    },
    {
      type: 'confirm',
      name: 'acceptsStructure',
      message: 'O WriterKit gerará as pastas bases (chapters/, codes/, etc). Podemos prosseguir?',
      default: true
    },
    {
      type: 'confirm',
      name: 'hasCode',
      message: 'O livro terá exemplos de código-fonte (algoritmos, scripts)?',
      default: true
    },
    {
      type: 'select',
      name: 'codeLanguage',
      message: 'Qual será a linguagem de programação principal?',
      when: (answers) => answers.hasCode,
      choices: [
        'Python',
        'JavaScript',
        'TypeScript',
        'Java',
        'C / C++',
        'C#',
        'Rust',
        'Go',
        'Dart',
        'Node.js (Ecossistema)',
        'React (Ecossistema)',
        'SQL / Banco de Dados',
        'Outra / Múltiplas'
      ]
    }
  ]);

  return answers;
}
