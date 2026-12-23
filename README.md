# create-writerkit

[![npm version](https://img.shields.io/npm/v/create-writerkit.svg)](https://www.npmjs.com/package/create-writerkit)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

# Versão em Português

O create-writerkit é uma ferramenta de linha de comando (CLI) desenvolvida para inicializar, estruturar e gerenciar projetos de livros técnicos e científicos escritos em LaTeX.

A ferramenta prepara um ambiente profissional completo, estruturando pastas padronizadas, analisando automaticamente templates LaTeX customizados para extrair regras e estilos (o DNA do template), injetando habilidades (skills) de inteligência artificial no assistente Antigravity (Gemini), e preparando um ambiente virtual Python para verificação automatizada de referências e compilações.

## Instalação

Como o create-writerkit foi desenhado para ser um inicializador de projetos (estilo create-react-app), a forma recomendada de utilizá-lo é diretamente via npx, sem necessidade de instalação global permanente:

```bash
npx create-writerkit nome-do-seu-projeto
```

Caso prefira instalar globalmente no sistema, utilize o gerenciador de pacotes npm:

```bash
npm install -g create-writerkit
```

E execute o comando da seguinte forma:

```bash
create-writerkit nome-do-seu-projeto
```

### Opções da CLI

* `create-writerkit .`: inicializa o projeto diretamente no diretório atual.
* `--target <dir>`: define um diretório de destino específico para criação do projeto.
* `--help`: exibe as instruções de uso e opções disponíveis.
* `--version`: exibe a versão instalada do `create-writerkit`.

## Como Usar (Menu Interativo)

Ao executar o comando, o assistente iniciará um questionário interativo no terminal para configurar o escopo do projeto.

```
Bem-vindo ao assistente de configuração do WriterKit!
Configuração dos parâmetros iniciais do projeto.
```

### Perguntas do Assistente:

1. Nome do livro ou projeto: define o título do livro (por exemplo, Algoritmos e Estruturas de Dados).
2. Tipo de obra: escolha entre as opções disponíveis:
   * Livro Texto (Didático)
   * Manual Técnico / Documentação
   * Tese / Dissertação Acadêmica
   * Monografia / TCC
   * Artigo Científico Extenso
3. Tom principal da escrita: define a personalidade do texto gerado ou revisado pela inteligência artificial:
   * Científico Rigoroso (foco em formalismo matemático e teórico)
   * Acadêmico Padrão (linguagem formal, citações e pesquisa)
   * Técnico / Pragmático (direto ao ponto, focado no mercado)
   * Didático / Acessível (linguagem amigável, analogias e passo a passo)
4. Template LaTeX próprio: selecione se você possui um template existente (arquivos .cls, .sty, etc.). Caso selecione Sim, o assistente solicitará o caminho do diretório onde o template está armazenado para copiar e analisar o código automaticamente.
5. Confirmação de Estrutura: autorização para criar a estrutura padrão de diretórios.
6. Exemplos de Código: define se o livro conterá blocos de código e a linguagem de programação principal (por exemplo, Python, TypeScript, Rust, C++, etc.).
7. Fontes Bibliográficas: selecione quais tipos de referências serão adicionadas (checkboxes: Livros, Artigos Científicos, Revistas, Sites).
8. Densidade de Escrita dos Capítulos: selecione o nível de profundidade e o tamanho estimado de cada capítulo (Muito superficial, Superficial, Denso, Muito Denso).


## Estrutura de Diretórios Gerada

Abaixo está a estrutura de diretórios gerada no projeto:

```text
meu-livro/
├── chapters/          # Arquivos .tex contendo os capítulos divididos
├── codes/             # Códigos fonte de exemplo estruturados por capítulo
├── images/            # Imagens (PNG, SVG) e diagramas TikZ
├── configs/           # Arquivos de estilo (.sty) e classe (.cls)
├── fonts/             # Fontes personalizadas utilizadas no documento
├── templates/         # Arquivos originais do template LaTeX importado
├── output/            # Estrutura compilável final e PDFs de saída
├── memory/
│   └── memory.json    # Arquivo de estado e controle de metadados
├── venv/              # Ambiente virtual Python isolado
└── main.tex           # Arquivo mestre de compilação LaTeX
```

### O Arquivo memory.json

Este arquivo é o núcleo de integração entre o projeto LaTeX e as inteligências artificiais de escrita (como o Antigravity ou Gemini). Ele armazena as seguintes informações:

* Metadados da obra: título, tom de escrita, idioma e linguagem de programação.
* DNA do Template: comandos e ambientes LaTeX permitidos, cores institucionais identificadas nos arquivos .cls ou .sty e configurações do pacote listings.
* Log de Decisões: histórico cronológico de alterações, revisões e decisões tomadas no projeto, permitindo que a inteligência artificial mantenha consistência histórica.

## Análise Automática de Templates (DNA Extraction)

Ao fornecer o caminho para um template LaTeX existente durante o assistente, o CLI lê os arquivos .cls, .sty e .tex buscando por:

* Comandos customizados: mapeamento de newcommand, renewcommand e def.
* Ambientes: definições de newenvironment.
* Cores do tema: definições de definecolor.
* Configurações de listings: parametrização do pacote lstset.

### Injeção de Regras e Diretrizes via Comentários

Você pode instruir a inteligência artificial diretamente a partir de comentários nos seus arquivos LaTeX de template. O processador analisa linhas com palavras-chave específicas e as insere automaticamente como regras obrigatórias de estilo na memória do projeto.

Use os seguintes formatos no seu template:

```latex
% REGRA: Use sempre a macro \codebox{} para destacar trechos de terminal.
% ATENÇÃO: Nunca compile imagens fora do ambiente TikZ oficial.
% IMPORTANTE: Todas as listagens de código devem ter legenda e label descritivo.
```

## Integração com o Antigravity (Gemini CLI)

Ao finalizar a execução, o create-writerkit detecta automaticamente todos os diretórios `~/.gemini/antigravity*` existentes no ambiente e instala as habilidades (skills) essenciais em `<antigravity-dir>/skills/writerkit-*`:

1. `writerkit-init`: orquestra as etapas de inicialização e as regras de estruturação.
2. `writerkit-setup`: realiza o alinhamento de pilares editoriais e extração de DNA de templates.
3. `writerkit-planning`: cria roteiros didáticos e planejamentos de conteúdo para novos capítulos.
4. `writerkit-chapter`: orquestra o fluxo de produção de um capítulo.
5. `writerkit-drafting`: gera conteúdo conceitual preliminar em LaTeX.
6. `writerkit-code`: desenvolve e valida algoritmos no padrão da memória.
7. `writerkit-integration`: consolida texto, código e diagramas TikZ.
8. `writerkit-review`: realiza análises crítica e pedagógica.
9. `writerkit-validation`: faz a verificação técnica de estrutura e referências bibliográficas.
10. `writerkit-revision`: refatora o conteúdo com base nos feedbacks recebidos.
11. `writerkit-publication`: prepara o arquivo final pronto para compilação.

### Ambiente Virtual Python (venv)

O CLI cria automaticamente a pasta venv no ambiente local. Esse ambiente isolado é preparado para rodar ferramentas auxiliares integradas com as habilidades de inteligência artificial, como scripts de validação de referências bibliográficas (reference_checker.py), garantindo que nenhuma dependência quebre no sistema global.

## Visual WriterKit — Editora 16-bit no Navegador

O repositório inclui também o **Visual WriterKit** (`visual-app/`), uma aplicação local em `localhost` que representa visualmente os 10 agentes do WriterKit trabalhando em uma editora de livros com estética pixel-art top-down 16-bit (*The Legend of Zelda: A Link to the Past*).

### Principais Recursos do Visual WriterKit

* **Frontend 100% JavaScript no navegador (`visual-app/frontend`):** construído com **Phaser 3**, **EasyStar.js** (pathfinding A*) e **Vite**.
* **Duas temáticas de personagens intercambiáveis em tempo real:** seletor no topo para alternar entre **🏢 Escritório** (executivos da editora) e **🦸 Super-Heróis**, mantendo o cenário intacto. Os 10 personagens seguem proporção 50/50 (5 homens e 5 mulheres), com nomes brasileiros sorteados aleatoriamente a cada carregamento, spritesheets de 4 direções (frente, costas, perfil esquerdo e direito), caminhada animada e 3 quadros trabalhando em mesas personalizadas.
* **Movimentação sincronizada e regra de espera:** cada agente trabalha na própria mesa (ficando imóvel quando ocioso), caminha até a mesa do colega para trocar informações e aguarda caso o destinatário esteja ausente, sem condições de corrida.
* **Modo Chefe Preguiçoso:** toggle no topo (`😴 Chefe Preguiçoso`) em que o Chefe não sai da sua sala — ele chama os agentes com um balão em formato de grito com várias pontas, e o agente vai até a sala do Chefe para receber instruções.
* **Lateral Esquerda dedicada (Setup Completo + Markdown + Pensamentos ao Vivo):**
  * Formulário completo da **Fase I** do WriterKit (título, tipo, tom, escolha entre **criar template do zero com pré-visualização e aprovação** ou **enviar arquivos/diretório de template existente**, idioma, padrão bibliográfico, exemplos de código, fontes bibliográficas, densidade e quantidade exata de capítulos).
  * **Leitor de mensagens em Markdown** ao passar o mouse sobre qualquer personagem ou balão (balões sobre a cabeça exibem prévia compacta com reticências).
  * **Streaming de pensamentos e ferramentas ao vivo** (`response.thoughts` e `response.tool_calls` do Antigravity SDK).
  * **Diálogo interativo no Portão de Aprovação:** o Chefe responde perguntas e aciona revisões na ementa antes de avançar para a produção.
* **Loop de auto-correção (`validation` ↔ `revision`, até 3 ciclos):** validação estrutural determinística de ambientes LaTeX (`\begin`/`\end` e placeholders) combinada com a execução real do `reference_checker.py`.
* **Cafeteria automática em `RESOURCE_EXHAUSTED` (HTTP 429):** ao atingir limite de cota/rate-limit no Antigravity (via exceção ou log do SDK), toda a equipe vai para a **Cafeteria** tomar café com movimentação aleatória enquanto um **relógio de ponteiros analógico** exibe a hora real e o tempo exato de retorno informado pelo provedor (ou *Indeterminado* quando não informado).
* **Ciclo completo do livro e PDF automático:** após todos os agentes finalizarem, o livro aparece sobre a mesa de entrega na sala do Chefe para download (`.zip` contendo fontes LaTeX + `main.pdf` compilado via `latexmk`/`pdflatex` ou gerado automaticamente via `fpdf2`), aceita comentários de revisão e pode ser arquivado definitivamente na **Prateleira** (somente leitura).
* **Backend Python (`visual-app/backend`):** FastAPI + WebSocket + **Google Antigravity SDK (`google-antigravity`)** com suporte a **Modo Real (SDK)** e **Modo Demo/Simulação**.

### Como Executar o Visual WriterKit Localmente

```bash
# 1. Instalar dependências do frontend e gerar o build
cd visual-app/frontend && npm install && npm run build && cd ../..

# 2. Preparar o ambiente Python do backend
python3 -m venv visual-app/backend/.venv
visual-app/backend/.venv/bin/pip install -r visual-app/backend/requirements.txt

# 3. (Opcional para Modo Antigravity SDK) Exportar sua chave Gemini
export GEMINI_API_KEY="sua_chave_aqui"

# 4. Iniciar o Visual WriterKit em localhost
npm run visual        # Acesse http://localhost:8765
# ou modo desenvolvimento com hot-reload:
npm run visual:dev    # Acesse http://localhost:5173
```

## Histórico de Versões (Changelog)

* **visual-writerkit (em desenvolvimento)**:
  * **Editora 16-bit no Navegador (Phaser 3 + FastAPI + Antigravity SDK):** visualização completa dos 10 agentes com pathfinding A*, fila de espera anti-corrida, controle de velocidade (`0.5x`–`3x`), modo **Chefe Preguiçoso** com balão de grito e temáticas **Escritório** / **Super-Heróis** com spritesheets de 4 direções e mesas personalizadas.
  * **Fase I Completa + Pré-visualização de Template + Diálogo:** formulário completo na lateral esquerda com upload/diretório de template existente ou criação de template do zero com pré-visualização e aprovação, respeito exato à quantidade de capítulos solicitada e diálogo livre com o Chefe antes da aprovação.
  * **Harness Agêntico Avançado:** streaming de pensamentos (`response.thoughts`) e `tool_calls` ao vivo, loop de auto-correção (`validation` ↔ `revision`, limite de 3 ciclos), geração garantida de `main.pdf` no pacote `.zip`, prateleira de arquivo somente leitura e pausa automática na **Cafeteria** com relógio analógico em erros `RESOURCE_EXHAUSTED` / `HTTP 429`.

* **v1.2.0**:
  * **Opções de CLI e Flexibilidade de Destino**: Suporte às flags `--help`, `--version`, `--target <dir>`, inicialização no diretório atual usando `.`, validação de nomes de pasta, preenchimento automático de `\title{...}` no `main.tex` e padronização PT-BR.
  * **Detecção Multi-diretórios e Portabilidade de Skills**: Detecção automática de todos os diretórios `~/.gemini/antigravity*`, injeção unificada dos 5 recursos canônicos (`skills/`, `workflow/`, `scripts/`, `standards/`, `memory/`), substituição de `{{TARGET_DIR}}` e `{{HOMEDIR}}`, deduplicação de arquivos e proteção contra sobrescrita de `memory.json`.
  * **Validação de Referências e DNA LaTeX Aprimorados**: Parser BibTeX com suporte a chaves aninhadas, verificação de similaridade de títulos na CrossRef (com suporte direto a DOI e `timeout`), validação HTTP para `@online`/`@misc`, e extração balanceada de `\lstset{...}` preservando o conteúdo real.
  * **Schema Unificado, Empacotamento e Testes**: Criação de `memory/memory.schema.json`, definição explícita de `files`, `engines` (`>=18.0.0`), `.gitignore`, remoção de código morto e suíte de testes automatizados (Node.js + Python).

* **v1.1.7**:
  * **Novas Perguntas de Configuração**: Adicionadas opções para escolher os tipos de bibliografias (checkboxes) e a densidade/tamanho estimado dos capítulos no menu interativo da CLI. Essas informações são salvas em `memory.json` e direcionam as habilidades de planejamento, escrita e validação dos capítulos.
  * **Orquestração em Duas Etapas**: Atualização da habilidade `writerkit-init` para executar a inicialização e o planejamento geral da ementa (TOC) na primeira etapa, aguardar a aprovação obrigatória do usuário (Portão de Aprovação), e só então iniciar a produção individual de cada capítulo baseada nas fases do `workflow/orchestrator.md`.
  * **Portabilidade de Caminhos**: Reconfiguração dos caminhos absolutos locais do desenvolvedor (`/home/sekeff/...`) nos arquivos de habilidades (`tools.json` e `SKILL.md`) por placeholders dinâmicos (`{{HOMEDIR}}` e `~`), que agora são resolvidos em tempo de injeção das habilidades no diretório do assistente.
  * **Execução Independente do Reference Checker**: O script `reference_checker.py` foi reescrito para permitir execução direta via terminal (CLI) e integrado como portão de bloqueio na validação da IA caso encontre problemas em citações.
  * **Identidade Visual e Remoção de Emojis**: Inserção de cabeçalho tridimensional em blocos ASCII art para o console da CLI e remoção completa de emojis de todas as saídas de console do programa.

## Sugestões de Melhoria e Feedback

Este projeto é mantido por Ricardo Sekeff. Caso encontre falhas, tenha ideias de novas funcionalidades ou queira sugerir melhorias no processo de injeção e análise de templates LaTeX, envie uma mensagem para o endereço:

[ricardosekeff@gmail.com](mailto:ricardosekeff@gmail.com)

O seu feedback é muito importante para tornar o fluxo de escrita acadêmica com inteligência artificial mais robusto.

---

# English Version

create-writerkit is a command-line interface (CLI) tool designed to initialize, structure, and manage technical and scientific book projects written in LaTeX.

The tool configures a complete, professional authoring environment by generating standardized folder trees, automatically parsing custom LaTeX templates to extract styles and rules (template DNA), injecting specialized AI skills into your Antigravity (Gemini) assistant, and setting up an isolated Python virtual environment for automated reference validation and compilation tasks.

## Installation

Since create-writerkit is designed to be a project bootstrapper (similar to create-react-app), the recommended way to use it is directly via npx, without installing it globally:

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

### CLI Options

* `create-writerkit .`: initializes the project directly in the current directory.
* `--target <dir>`: specifies a custom target directory for project creation.
* `--help`: displays usage instructions and available options.
* `--version`: displays the installed `create-writerkit` version.

## Usage (Interactive Wizard)

When you run the command, an interactive setup wizard will guide you through configuring your book parameters in your terminal.

```
Welcome to the WriterKit setup wizard!
Configure the initial parameters of your project.
```

### Setup Wizard Questions:

1. Book or Project Name: set your book title (for example, Algorithms and Data Structures).
2. Book Type: choose from the available options:
   * Textbook (Didactic)
   * Technical Manual / Documentation
   * Thesis / Dissertation
   * Graduation Project / Thesis (TCC)
   * Extended Scientific Paper
3. Writing Tone: establishes the personality of the AI-generated or AI-reviewed text:
   * Rigorous Scientific (focused on mathematical and theoretical formalism)
   * Standard Academic (formal language, heavy focus on research and citations)
   * Technical / Pragmatic (straight to the point, industry and execution-focused)
   * Didactic / Accessible (friendly language, analogies and step-by-step approach)
4. Custom LaTeX Template: select if you have your own LaTeX template files (.cls, .sty, etc.). If you select Yes, you will be asked to provide the path to your template folder so the CLI can scan it.
5. Structure Confirmation: confirm the generation of the default WriterKit directory tree.
6. Code Examples: indicate if your book contains code blocks, and choose the primary programming language (for example, Python, TypeScript, Rust, C++, etc.).
7. Bibliography Sources: select which reference types you plan to include (checkboxes: Books, Scientific Papers, Magazines, Websites).
8. Chapter Writing Density: select the target depth and size for your chapters (Very shallow, Shallow, Dense, Very Dense).


## Directory Structure Generated

Below is the directory structure generated in the project:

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
│   └── memory.json    # State and metadata configuration file
├── venv/              # Isolated Python virtual environment
└── main.tex           # LaTeX compilation master file
```

### The memory.json File

This file serves as the bridge between your LaTeX source files and writing assistants (such as Antigravity or Gemini). It keeps track of:

* Project Metadata: title, writing tone, language, and primary programming language.
* Template DNA: allowed custom LaTeX commands, environments, official color tokens extracted from .cls or .sty files, and listings configuration.
* Decision Log: a chronological history of editorial decisions and project steps, allowing the AI to understand past context.

## Automated Template Parsing (DNA Extraction)

When providing a custom LaTeX template path, the CLI scans the .cls, .sty, and .tex files to extract:

* Custom Commands: definitions of newcommand, renewcommand and def.
* Environments: definitions of newenvironment.
* Theme Colors: color tokens created via definecolor.
* Listings Configurations: code block customizations defined in lstset.

### Writing AI Instructions via Code Comments

You can write instructions for the AI directly inside your LaTeX template files. The parser checks for comments starting with specific keywords and records them as mandatory guidelines in the project memory.

Use these formats in your template:

```latex
% REGRA: Always use the \codebox{} macro to highlight console commands.
% ATENÇÃO: Never compile vector images outside the official TikZ environment.
% IMPORTANTE: All code listings must have a caption and a label.
```

## Antigravity (Gemini CLI) Integration

Upon successful setup, create-writerkit automatically detects all `~/.gemini/antigravity*` directories in your environment and installs essential AI skills directly into `<antigravity-dir>/skills/writerkit-*`:

1. `writerkit-init`: orchestrates project creation steps and folder structures.
2. `writerkit-setup`: aligns editorial standards and extracts LaTeX template DNA.
3. `writerkit-planning`: creates pedagogical chapter outlines and content planning.
4. `writerkit-chapter`: orchestrates the production workflow of a chapter.
5. `writerkit-drafting`: generates initial conceptual content in LaTeX.
6. `writerkit-code`: develops and validates code blocks following memory standards.
7. `writerkit-integration`: consolidates text, code, and TikZ diagrams.
8. `writerkit-review`: performs critical pedagogical and technical peer-review.
9. `writerkit-validation`: runs structural validation and reference validation.
10. `writerkit-revision`: refactors content based on received feedback.
11. `writerkit-publication`: finalizes the chapter and makes it ready for compilation.

### Python Virtual Environment (venv)

The CLI configures a local venv folder. This isolated environment is ready to execute assistant scripts, such as a bibliography verification script (reference_checker.py), ensuring that system-wide dependencies are not affected.

## Visual WriterKit — 16-bit Editorial Office in the Browser

This repository also ships **Visual WriterKit** (`visual-app/`), a local `localhost` application that visualizes all 10 WriterKit agents working inside a 16-bit top-down pixel-art publishing house (*The Legend of Zelda: A Link to the Past* style).

### Key Features

* **100% JavaScript Browser Frontend (`visual-app/frontend`):** powered by **Phaser 3**, **EasyStar.js** (A* pathfinding), and **Vite**.
* **Two live-switchable character themes:** top-bar selector to switch between **🏢 Office** (publishing executives) and **🦸 Super-Heroes** without changing the office scenery. Balanced 50/50 cast (5 men, 5 women) with randomized Brazilian Portuguese names per load, 4-direction spritesheets (front, back, left, right), walking animations, and 3-frame working animations on custom role-specific desks.
* **Synchronized movement & waiting rule:** agents animate while working, stay completely still when idle, walk to colleagues' desks to exchange information, wait when a recipient is away, and prevent race conditions/deadlocks.
* **Lazy Boss toggle (`😴 Chefe Preguiçoso`):** when enabled, the Boss stays seated and summons agents with a spiky comic-style shout balloon so they walk to the Boss's office.
* **Dedicated Left Sidebar (Full Stage I Setup + Markdown + Live Thoughts):**
  * Complete WriterKit Stage I configuration form (title, book type, writing tone, **create template from scratch with live preview & approval** vs **upload existing template files/directory**, language, bibliography standard, code examples, allowed bibliography types, density, and exact chapter count).
  * Full **Markdown message reader** on character/bubble hover (compact ellipsis previews over sprites).
  * **Live thought & tool-call streaming** (`response.thoughts` / `response.tool_calls` from the Antigravity SDK).
  * **Interactive Approval Gate dialogue:** the Boss answers questions and triggers syllabus revisions before proceeding to production.
* **Self-Correction Loop (`validation` ↔ `revision`, up to 3 cycles):** deterministic LaTeX `\begin`/`\end` & placeholder checks paired with `reference_checker.py`.
* **Automatic Cafeteria Break on `RESOURCE_EXHAUSTED` (HTTP 429):** sends the whole team to the **Cafeteria** with random wandering while a real-time **analog clock** displays current time and the exact provider retry countdown (or *Indeterminate* when unspecified).
* **Full Book Lifecycle & Automatic PDF:** book appears on the Boss's delivery desk only after all agents finish, downloads as `.zip` with LaTeX sources + `main.pdf` (`latexmk`/`pdflatex` or automatic `fpdf2` fallback), supports review feedback loops, and archives permanently (read-only) to the **Bookshelf**.
* **Python Backend (`visual-app/backend`):** FastAPI + WebSocket + **Google Antigravity SDK (`google-antigravity`)** supporting both **Real SDK Mode** and **Demo/Simulation Mode**.

### Running Visual WriterKit Locally

```bash
# 1. Install frontend dependencies and build
cd visual-app/frontend && npm install && npm run build && cd ../..

# 2. Set up the backend Python virtual environment
python3 -m venv visual-app/backend/.venv
visual-app/backend/.venv/bin/pip install -r visual-app/backend/requirements.txt

# 3. (Optional for Antigravity SDK Mode) Export your Gemini API key
export GEMINI_API_KEY="your_api_key_here"

# 4. Launch Visual WriterKit on localhost
npm run visual        # Open http://localhost:8765
# or dev mode with Vite hot reload:
npm run visual:dev    # Open http://localhost:5173
```

## Changelog

* **visual-writerkit (in development)**:
  * **16-bit Browser Editorial Office (Phaser 3 + FastAPI + Antigravity SDK):** full 10-agent visualization with A* pathfinding, race-free desk waiting, adjustable speed (`0.5x`–`3x`), **Lazy Boss** shout-balloon mode, and switchable **Office** / **Super-Heroes** 4-direction spritesheets with custom desks.
  * **Complete Stage I + Template Preview + Dialogue:** left-sidebar configuration form supporting existing template upload/directory or from-scratch template creation with preview & approval, exact chapter count enforcement, and conversational approval gates.
  * **Advanced Agentic Harness:** live `response.thoughts` & `tool_calls` streaming, 3-cycle self-correction loop (`validation` ↔ `revision`), guaranteed `main.pdf` generation in `.zip` packages, read-only archive bookshelf, and automatic **Cafeteria** break with analog clock on `RESOURCE_EXHAUSTED` / `HTTP 429`.

* **v1.2.0**:
  * **CLI Options & Target Flexibility**: Added support for `--help`, `--version`, `--target <dir>`, initializing directly in the current directory with `.`, folder name validation, automatic `\title{...}` population in `main.tex`, and PT-BR consistency.
  * **Multi-directory Skill Injection & Portability**: Automatic detection of all `~/.gemini/antigravity*` directories, unified injection of all 5 canonical directories (`skills/`, `workflow/`, `scripts/`, `standards/`, `memory/`), `{{TARGET_DIR}}` and `{{HOMEDIR}}` placeholder resolution, file deduplication, and protection against overwriting `memory.json`.
  * **Enhanced Reference Checker & LaTeX DNA Extraction**: Nested-brace BibTeX parser, CrossRef title similarity matching (with direct DOI support and timeouts), HTTP validation for `@online`/`@misc`, and balanced-brace `\lstset{...}` extraction preserving real configuration content.
  * **Unified Schema, Packaging & Automated Tests**: Added `memory/memory.schema.json`, npm `files` allowlist, Node.js engine requirement (`>=18.0.0`), `.gitignore`, dead-code cleanup, and automated test suites (Node.js + Python).

* **v1.1.7**:
  * **New Configuration Questions**: Added choices for bibliography types (checkboxes) and chapter writing density (select menu) in the interactive CLI. This metadata is saved to `memory.json` and directs chapter planning, drafting, and validation skills.
  * **Two-Stage Orchestration Flow**: Updated the `writerkit-init` skill to execute book initialization and general outline (TOC) planning in the first stage, wait for mandatory user approval (Approval Gate), and only then launch the individual chapter production based on the phases of `workflow/orchestrator.md`.
  * **Path Portability**: Reconfigured developer-specific absolute paths (`/home/sekeff/...`) in skills' configurations (`tools.json` and `SKILL.md`) to dynamic placeholders (`{{HOMEDIR}}` and `~`), which are resolved during the installation of the skills into the assistant's directory.
  * **Standalone Reference Checker**: Rewrote `reference_checker.py` to allow direct execution via command line (CLI) and integrated it as a blocking check in validation.
  * **Branding and Emoji Cleanup**: Added a sleek 3D block-shadow ASCII art header to the CLI and removed all emojis from console outputs.

## Suggestions & Feedback

This project is maintained by Ricardo Sekeff. If you encounter bugs, have feature requests, or want to suggest improvements to the template parser and skill integration, please reach out via email:

[ricardosekeff@gmail.com](mailto:ricardosekeff@gmail.com)

Your suggestions are highly valuable to build a better, AI-assisted academic writing workflow.
