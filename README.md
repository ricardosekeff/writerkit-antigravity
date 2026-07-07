# create-writerkit 🚀

[![npm version](https://img.shields.io/npm/v/create-writerkit.svg)](https://www.npmjs.com/package/create-writerkit)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

---

> **[PT-BR]** Este documento está estruturado em duas partes: primeiro em **Português**, seguido pela versão em **Inglês**.
>
> **[EN]** This document is structured in two parts: first in **Portuguese**, followed by the **English** version.

---

# 🇧🇷 Versão em Português

O **`create-writerkit`** é uma ferramenta de linha de comando (CLI) desenvolvida para inicializar, estruturar e gerenciar projetos de livros técnicos e científicos escritos em **LaTeX**. 

Ele prepara um ambiente profissional completo, estruturando pastas padronizadas, analisando automaticamente templates LaTeX customizados para extrair regras e estilos (o "DNA" do template), injetando habilidades (*skills*) de inteligência artificial no assistente **Antigravity (Gemini)**, e preparando um ambiente virtual **Python** para verificação automatizada de referências e compilações.

---

## 🛠️ Instalação

Como o `create-writerkit` foi desenhado para ser um inicializador de projetos (estilo `create-react-app`), a forma recomendada de utilizá-lo é diretamente via **npx**, sem necessidade de instalação global permanente:

```bash
npx create-writerkit nome-do-seu-projeto
```

Se preferir instalar globalmente na sua máquina, utilize o gerenciador de pacotes npm:

```bash
npm install -g create-writerkit
```

E depois execute usando:

```bash
create-writerkit nome-do-seu-projeto
```

---

## 💡 Como Usar (Menu Interativo)

Ao rodar o comando, o assistente iniciará um questionário interativo no seu terminal para configurar o escopo da sua obra.

```
Bem-vindo ao assistente de configuração do WriterKit! 🚀
Vamos configurar os parâmetros iniciais da sua obra.
```

### Perguntas do Assistente:
1. **Nome do livro/projeto**: Defina o título do seu livro (Ex: *Algoritmos e Estruturas de Dados*).
2. **Tipo de obra**: Escolha entre:
   - Livro-texto (Didático)
   - Manual Técnico / Documentação
   - Tese / Dissertação Acadêmica
   - Monografia / TCC
   - Artigo Científico Extenso
3. **Tom principal da escrita**: Define a personalidade do texto gerado/revisado pela IA:
   - *Científico Rigoroso* (Foco em formalismo matemático e teórico)
   - *Acadêmico Padrão* (Linguagem formal, citações e pesquisa)
   - *Técnico / Pragmático* (Direto ao ponto, focado no mercado)
   - *Didático / Acessível* (Linguagem amigável, analogias, passo a passo)
4. **Template LaTeX próprio**: Selecione se você possui um template existente (arquivos `.cls`, `.sty`, etc.).
   - Caso selecione **Sim**, o assistente solicitará o caminho do diretório onde o template está armazenado. Ele copiará e analisará automaticamente o código LaTeX.
5. **Confirmação de Estrutura**: Autorização para criar a estrutura padrão de diretórios do WriterKit.
6. **Exemplos de Código**: Perguntará se o livro conterá blocos de código e qual a linguagem de programação principal (Ex: *Python*, *TypeScript*, *Rust*, *C++*, etc.).

---

## 📁 Estrutura de Diretórios Gerada

Abaixo está o canteiro de obras estruturado pelo CLI dentro da pasta do seu projeto:

```text
meu-livro/
├── chapters/          # Arquivos .tex contendo os capítulos divididos
├── codes/             # Códigos-fonte de exemplo estruturados por capítulo
├── images/            # Imagens (PNG, SVG) e diagramas TikZ
├── configs/           # Arquivos de estilo (.sty) e classe (.cls)
├── fonts/             # Fontes personalizadas utilizadas no documento
├── templates/         # Arquivos originais do template LaTeX importado
├── output/            # Estrutura compilável final e PDFs de saída
├── memory/
│   └── memory.json    # O "Cérebro" do projeto (DNA do template e metadados)
├── venv/              # Ambiente virtual Python isolado
└── main.tex           # Arquivo mestre de compilação LaTeX
```

### 🧠 O Arquivo `memory.json`
Este arquivo é o núcleo de integração entre seu projeto LaTeX e as IAs de escrita (como o Antigravity/Gemini). Ele armazena:
- **Metadados da obra**: Título, tom de escrita, idioma e linguagem de programação.
- **DNA do Template**: Comandos e ambientes LaTeX permitidos, cores institucionais identificadas nos arquivos `.cls`/`.sty` e configurações do pacote `listings`.
- **Log de Decisões**: Histórico cronológico de alterações, revisões e decisões tomadas no projeto, permitindo que a IA mantenha consistência histórica.

---

## 🧬 Análise Automática de Templates (DNA Extraction)

Se você fornecer o caminho para um template LaTeX existente durante o assistente, o CLI irá ler os arquivos `.cls`, `.sty` e `.tex` buscando por:
* **Comandos customizados**: Mapeamento de `\newcommand`, `\renewcommand` e `\def`.
* **Ambientes**: Definições de `\newenvironment`.
* **Cores do tema**: Definições de `\definecolor`.
* **Configurações de listings**: Parametrização do pacote `\lstset`.

### Injeção de Regras e Diretrizes via Comentários
Você pode instruir a IA diretamente a partir de comentários nos seus arquivos LaTeX de template! O processador analisa linhas com palavras-chave específicas e as insere automaticamente como regras obrigatórias de estilo na memória do projeto.

Use os seguintes formatos no seu template:
```latex
% REGRA: Use sempre a macro \codebox{} para destacar trechos de terminal.
% ATENÇÃO: Nunca compile imagens fora do ambiente TikZ oficial.
% IMPORTANTE: Todas as listagens de código devem ter legenda e label descritivo.
```

---

## 🤖 Integração com o Antigravity (Gemini CLI)

Ao finalizar a execução, o `create-writerkit` instala automaticamente três habilidades (*skills*) essenciais no diretório do seu assistente Gemini local (`~/.gemini/antigravity/skills/writerkit/`):

1. **`writerkit-init`**: Orquestra as etapas de inicialização e as regras de estruturação.
2. **`writerkit-setup`**: Realiza o alinhamento de pilares editoriais e extração de DNA de templates.
3. **`writerkit-planning`**: Cria roteiros didáticos e planejamentos de conteúdo para novos capítulos.

### 🐍 Ambiente Virtual Python (`venv`)
O CLI cria automaticamente uma pasta `venv/` local. Esse ambiente isolado é preparado para rodar ferramentas auxiliares integradas com as habilidades de IA, como scripts de validação de referências bibliográficas (`reference_checker.py`), garantindo que nenhuma dependência quebre no sistema global.

---

## 📮 Sugestões de Melhoria e Feedback

Este projeto é mantido por **Ricardo Sekeff**. Se você encontrou bugs, tem ideias de novas funcionalidades ou gostaria de sugerir melhorias no processo de injeção e análise de templates LaTeX, por favor envie um e-mail para:

📧 **[ricardosekeff@gmail.com](mailto:ricardosekeff@gmail.com)**

Seu feedback é muito importante para tornar o fluxo de escrita acadêmica com IA mais robusto!

---
---

# 🇺🇸 English Version

**`create-writerkit`** is a command-line interface (CLI) tool designed to initialize, structure, and manage technical and scientific book projects written in **LaTeX**. 

It configures a complete, professional authoring environment by generating standardized folder trees, automatically parsing custom LaTeX templates to extract styles and rules (template "DNA"), injecting specialized AI skills into your **Antigravity (Gemini)** assistant, and setting up an isolated **Python** virtual environment for automated reference validation and compilation tasks.

---

## 🛠️ Installation

Since `create-writerkit` is designed to be a project bootstrapper (like `create-react-app`), the recommended way to use it is directly via **npx** without installing it globally:

```bash
npx create-writerkit your-project-name
```

If you prefer to install it globally on your machine, run the following npm command:

```bash
npm install -g create-writerkit
```

Then, run it anytime using:

```bash
create-writerkit your-project-name
```

---

## 💡 Usage (Interactive Wizard)

When you run the command, an interactive setup wizard will guide you through configuring your book's parameters in your terminal.

```
Welcome to the WriterKit setup wizard! 🚀
Let's configure the initial parameters of your project.
```

### Setup Wizard Questions:
1. **Book/Project Name**: Set your book title (e.g., *Algorithms and Data Structures*).
2. **Book Type**: Choose from:
   - Textbook (Didactic)
   - Technical Manual / Documentation
   - Thesis / Dissertation
   - Graduation Project / Thesis (TCC)
   - Extended Scientific Paper
3. **Writing Tone**: Establishes the personality of the AI-generated or AI-reviewed text:
   - *Rigorous Scientific* (Focused on mathematical and theoretical formalism)
   - *Standard Academic* (Formal language, heavy focus on research and citations)
   - *Technical / Pragmatic* (Straight to the point, industry and execution-focused)
   - *Didactic / Accessible* (Friendly language, analogies, step-by-step approach)
4. **Custom LaTeX Template**: Select if you have your own LaTeX template files (`.cls`, `.sty`, etc.).
   - If **Yes**, you will be asked to provide the path to your template folder. The CLI will copy and scan it.
5. **Structure Confirmation**: Confirm the generation of the default WriterKit directory tree.
6. **Code Examples**: Indicate if your book contains code blocks, and choose the primary programming language (e.g., *Python*, *TypeScript*, *Rust*, *C++*, etc.).

---

## 📁 Directory Structure Generated

Below is the directory scheme created by the CLI in your project folder:

```text
my-book/
├── chapters/          # .tex files containing divided chapters
├── codes/             # Source code snippets organized by chapter
├── images/            # Images (PNG, SVG) and TikZ diagrams
├── configs/           # Class files (.cls) and style sheets (.sty)
├── fonts/             # Custom fonts used in the document
├── templates/         # Copy of your original imported LaTeX templates
├── output/            # Final compilable outputs and generated PDFs
├── memory/
│   └── memory.json    # Project "Brain" (Template DNA and book metadata)
├── venv/              # Isolated Python virtual environment
└── main.tex           # LaTeX compilation master file
```

### 🧠 The `memory.json` File
This file serves as the bridge between your LaTeX source files and writing assistants (like Antigravity/Gemini). It keeps track of:
- **Project Metadata**: Title, writing tone, language, and primary programming language.
- **Template DNA**: Allowed custom LaTeX commands, environments, official color tokens extracted from `.cls`/`.sty` files, and `listings` configuration.
- **Decision Log**: A chronological history of editorial decisions and project steps, allowing the AI to understand past context.

---

## 🧬 Automated Template Parsing (DNA Extraction)

When providing a custom LaTeX template path, the CLI scans the `.cls`, `.sty`, and `.tex` files to extract:
* **Custom Commands**: Definitions of `\newcommand`, `\renewcommand`, and `\def`.
* **Environments**: Definitions of `\newenvironment`.
* **Theme Colors**: Color tokens created via `\definecolor`.
* **Listings Configurations**: Code block customizations defined in `\lstset`.

### Writing AI Instructions via Code Comments
You can write instructions for the AI directly inside your LaTeX template files! The parser checks for comments starting with specific keywords and records them as mandatory guidelines in the project memory.

Use these formats in your template:
```latex
% REGRA: Always use the \codebox{} macro to highlight console commands.
% ATENÇÃO: Never compile vector images outside the official TikZ environment.
% IMPORTANTE: All code listings must have a caption and a label.
```

---

## 🤖 Antigravity (Gemini CLI) Integration

Upon successful setup, `create-writerkit` automatically installs three essential AI skills directly to your local Gemini assistant directory (`~/.gemini/antigravity/skills/writerkit/`):

1. **`writerkit-init`**: Orchestrates project creation steps and folder structures.
2. **`writerkit-setup`**: Aligns editorial standards and extracts LaTeX template DNA.
3. **`writerkit-planning`**: Creates pedagogical chapter outlines and content planning.

### 🐍 Python Virtual Environment (`venv`)
The CLI configures a local `venv/` folder. This isolated python environment is ready to execute assistant scripts, such as a bibliography verification script (`reference_checker.py`), ensuring that system-wide dependencies are not affected.

---

## 📮 Suggestions & Feedback

This project is maintained by **Ricardo Sekeff**. If you encounter bugs, have feature requests, or want to suggest improvements to the template parser and skill integration, please reach out via email:

📧 **[ricardosekeff@gmail.com](mailto:ricardosekeff@gmail.com)**

Your suggestions are highly valuable to build a better, AI-assisted academic writing workflow!
