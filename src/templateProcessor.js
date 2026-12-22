import fs from 'fs';
import path from 'path';
import chalk from 'chalk';

// Função auxiliar para extrair blocos com chaves balanceadas de macros LaTeX (ex: \lstset{...})
export function extractBalancedBlocks(content, macroName) {
  const normalizedMacro = macroName.startsWith('\\') ? macroName : `\\${macroName}`;
  const blocks = [];
  let i = 0;

  while (i < content.length) {
    const ch = content[i];

    // Ignora comentários '%' até o fim da linha
    if (ch === '%') {
      while (i < content.length && content[i] !== '\n') {
        i++;
      }
      continue;
    }

    if (ch === '\\') {
      if (content.startsWith(normalizedMacro, i)) {
        let j = i + normalizedMacro.length;
        // Garante que não é prefixo de outra macro (ex: \lstsetfoo)
        if (j < content.length && !/[a-zA-Z]/.test(content[j])) {
          while (j < content.length && /\s/.test(content[j])) {
            j++;
          }

          if (j < content.length && content[j] === '{') {
            const blockStart = j + 1;
            let depth = 1;
            j++;

            while (j < content.length && depth > 0) {
              const innerCh = content[j];

              // Ignora sequências escapadas (\{, \}, \%, \\, etc.)
              if (innerCh === '\\') {
                j += 2;
                continue;
              }

              // Ignora comentários '%' até o fim da linha
              if (innerCh === '%') {
                while (j < content.length && content[j] !== '\n') {
                  j++;
                }
                continue;
              }

              if (innerCh === '{') {
                depth++;
              } else if (innerCh === '}') {
                depth--;
                if (depth === 0) {
                  blocks.push(content.slice(blockStart, j));
                  break;
                }
              }

              j++;
            }

            i = j + 1;
            continue;
          }
        }
      }

      // Avança sequências escapadas como \%, \{, \}, \\
      if (i + 1 < content.length && !/[a-zA-Z]/.test(content[i + 1])) {
        i += 2;
        continue;
      }
    }

    i++;
  }

  return blocks;
}

// Função auxiliar para extrair definições LaTeX
export function extractLatexDNA(folderPath) {
  const dna = {
    commands: new Set(),
    environments: new Set(),
    colors: new Set(),
    listingsConfig: "",
    guidelines: new Set() // NOVA PROPRIEDADE: Guarda as regras e anotações
  };

  function walkDir(currentDir) {
    const files = fs.readdirSync(currentDir);
    for (const file of files) {
      const fullPath = path.join(currentDir, file);
      
      if (fs.statSync(fullPath).isDirectory()) {
        walkDir(fullPath);
      } else if (fullPath.endsWith('.cls') || fullPath.endsWith('.sty') || fullPath.endsWith('.tex')) {
        const content = fs.readFileSync(fullPath, 'utf8');
        let match;

        // 1. Extrai Regras e Anotações Gerais (Comentários com palavras-chave)
        const generalRuleRegex = /^[ \t]*%[ \t]*(REGRA|USO|ATEN[ÇC][ÃA]O|NOTA|IMPORTANTE):\s*(.*)$/gmi;
        while ((match = generalRuleRegex.exec(content)) !== null) {
          dna.guidelines.add(`${match[1].toUpperCase()}: ${match[2].trim()}`);
        }

        // 2. Extrai Comentários diretamente acima de definições (\newcommand, \definecolor, etc)
        const docRegex = /((?:^[ \t]*%.*\r?\n)+)[ \t]*\\(?:newcommand|renewcommand|def|newenvironment|definecolor)\[?\{?\\([a-zA-Z0-9_]+)/gm;
        while ((match = docRegex.exec(content)) !== null) {
          const cleanDoc = match[1].replace(/^[ \t]*%/gm, '').replace(/\r?\n/g, ' ').trim();
          const commandName = match[2];
          if (cleanDoc.length > 5) {
            dna.guidelines.add(`Referente a \\${commandName}: ${cleanDoc}`);
          }
        }

        // 3. Extrai \newcommand ou \renewcommand
        const cmdRegex = /\\(?:re)?newcommand(?:\[\d+\])?(?:\[.*?\])?\{\\([a-zA-Z0-9_]+)\}/g;
        while ((match = cmdRegex.exec(content)) !== null) dna.commands.add(`\\${match[1]}`);

        // 4. Extrai \def
        const defRegex = /\\def\\([a-zA-Z0-9_]+)/g;
        while ((match = defRegex.exec(content)) !== null) dna.commands.add(`\\${match[1]}`);

        // 5. Extrai \newenvironment
        const envRegex = /\\newenvironment\{([a-zA-Z0-9_]+)\}/g;
        while ((match = envRegex.exec(content)) !== null) dna.environments.add(match[1]);

        // 6. Extrai \definecolor
        const colorRegex = /\\definecolor\{([a-zA-Z0-9_]+)\}/g;
        while ((match = colorRegex.exec(content)) !== null) dna.colors.add(match[1]);

        // 7. Extrai configurações de \lstset com chaves balanceadas
        const lstsetBlocks = extractBalancedBlocks(content, 'lstset');
        for (const block of lstsetBlocks) {
          const trimmedBlock = block.trim();
          if (trimmedBlock) {
            dna.listingsConfig += trimmedBlock + '\n';
          }
        }
      }
    }
  }

  walkDir(folderPath);

  return {
    commands: Array.from(dna.commands),
    environments: Array.from(dna.environments),
    colors: Array.from(dna.colors),
    guidelines: Array.from(dna.guidelines),
    listingsConfig: dna.listingsConfig.trim() || "Nenhuma configuração de listings detectada."
  };
}

export function processTemplate(templateSource, projectPath) {
  console.log(chalk.blue(`\n[TEMPLATE] Processando e analisando o template fornecido...`));
  
  const resolvedSource = path.resolve(templateSource);
  const templateDestFolder = path.join(projectPath, 'templates');
  
  try {
    const templateMainTex = path.join(resolvedSource, 'main.tex');
    const projectMainTex = path.join(projectPath, 'main.tex');
    const templateHasMainTex = fs.existsSync(templateMainTex);
    const projectHadMainTex = fs.existsSync(projectMainTex);

    fs.cpSync(resolvedSource, templateDestFolder, { recursive: true });
    fs.cpSync(resolvedSource, projectPath, { recursive: true, force: true });
    console.log(chalk.green(`   [OK] Estrutura de diretórios do template clonada com sucesso.`));

    if (templateHasMainTex) {
      if (projectHadMainTex) {
        console.log(chalk.yellow(`   [AVISO] O template contém um arquivo main.tex que substituiu o main.tex padrão do projeto.`));
      } else {
        console.log(chalk.yellow(`   [AVISO] O template contém um arquivo main.tex próprio, que foi copiado para a raiz do projeto.`));
      }
    }

    console.log(chalk.blue(`   [DNA] Analisando arquivos .cls, .sty e .tex...`));
    const templateDNA = extractLatexDNA(resolvedSource);
    
    console.log(chalk.green(`   [OK] DNA do template extraído:`));
    console.log(chalk.gray(`      - Comandos mapeados: ${templateDNA.commands.length}`));
    console.log(chalk.gray(`      - Diretrizes/anotações encontradas: ${templateDNA.guidelines.length}`));

    return templateDNA;
    
  } catch (error) {
    console.error(chalk.red(`   [ERRO] Ao processar o template: ${error.message}`));
    return null;
  }
}
