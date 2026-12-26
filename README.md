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
* `--visual`: inicia diretamente o **Visual WriterKit** (editora interativa 16-bit no navegador em `http://localhost:8765`).
* `--target <dir>`: define um diretório de destino específico para injeção de skills, workflows e scripts.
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

O repositório inclui também o **Visual WriterKit** (`visual-app/`), uma aplicação local em `localhost` que representa visualmente os 10 agentes do WriterKit trabalhando em uma editora de livros com estética pixel-art top-down 16-bit (*The Legend of Zelda: A Link to the Past*). Para um guia didático completo com diagramas da arquitetura não-visual e visual, consulte [`docs/COMO_FUNCIONA.md`](docs/COMO_FUNCIONA.md).

### Capturas de Tela

**Tema Escritório (Editora 16-bit + Formulário Fase I WriterKit + Cafeteria):**

![Visual WriterKit — Tema Escritório](docs/images/visual-office.png)

**Tema Super-Heróis (troca em tempo real mantendo o mesmo cenário):**

![Visual WriterKit — Tema Super-Heróis](docs/images/visual-heroes.png)

### Principais Recursos do Visual WriterKit

* **Frontend 100% JavaScript no navegador (`visual-app/frontend`):** construído com **Phaser 3**, **EasyStar.js** (pathfinding A*) e **Vite**.
* **4 Modos de Execução com Paridade Total:** **Antigravity SDK** (`google-antigravity`), **Antigravity CLI (`agy`)**, **Ollama (IA local)** e **Modo Demo/Simulação** — todos compartilhando o mesmo protocolo, portões determinísticos, guardrails e sincronização híbrida por arquivo (disco + texto).
* **Duas temáticas de personagens intercambiáveis em tempo real:** seletor no topo para alternar entre **🏢 Escritório** (executivos da editora) e **🦸 Super-Heróis**, mantendo o cenário intacto. Os 10 personagens seguem proporção 50/50 (5 homens e 5 mulheres), com nomes brasileiros sorteados aleatoriamente a cada carregamento, spritesheets de 4 direções (frente, costas, perfil esquerdo e direito), caminhada animada e 3 quadros trabalhando em mesas personalizadas.
* **Movimentação sincronizada e regra de espera:** cada agente trabalha na própria mesa (ficando imóvel quando ocioso), caminha até a mesa do colega para trocar informações e aguarda caso o destinatário esteja ausente, sem condições de corrida.
* **Modo Chefe Preguiçoso:** toggle no topo (`😴 Chefe Preguiçoso`) em que o Chefe não sai da sua sala — ele chama os agentes com um balão em formato de grito com várias pontas, e o agente vai até a sala do Chefe para receber instruções.
* **Lateral Esquerda dedicada + Modais de Inspeção Integral:**
  * Formulário completo da **Fase I** do WriterKit (título, tipo, tom, escolha entre **criar template do zero com pré-visualização e aprovação** ou **enviar arquivos/diretório de template existente**, idioma, padrão bibliográfico, exemplos de código, fontes bibliográficas, densidade e quantidade exata de capítulos).
  * **Apresentação integral sem cortes + Modal de Inspeção:** quando o Chefe apresenta ementário, capítulos, templates, imagens ou PDF, o conteúdo é exibido integralmente formatado em Markdown e pode ser inspecionado em modal dedicado.
  * **Leitor de mensagens em Markdown** ao passar o mouse sobre qualquer personagem ou balão, e **streaming de pensamentos e ferramentas ao vivo** (`response.thoughts`, `tool_calls`, `agy` stream-json e Ollama `thinking`).
  * **Diálogo interativo no Portão de Aprovação:** o Chefe responde perguntas e aciona revisões na ementa antes de avançar para a produção (nunca assume aprovação diante de uma pergunta).
* **Estrutura WriterKit estrita e Fidelidade ao Template:**
  * Cada livro é salvo em sua própria pasta `workspace/<Nome do Livro>/` seguindo rigorosamente as 8 pastas oficiais (`chapters/`, `codes/`, `images/`, `configs/`, `fonts/`, `templates/`, `output/`, `memory/`).
  * O template informado pelo usuário permanece isolado em `templates/` (somente leitura) com apenas `.cls`/`.sty`/auxiliares ativos em `configs/`, sem misturar capítulos de exemplo do template com os do projeto e sem jamais incorporar logs de saída em `main.tex` ou `chapters/*.tex`.
* **7 Portões Determinísticos + Plano Atômico (`validation` ↔ `revision`, até 3 ciclos):**
  * Valida automaticamente: estrutura LaTeX (`\begin`/`\end`, zero `\INPUTCODE`/`\INPUTIMG`, zero `\documentclass`/`\begin/end{document}` em capítulos), referências cruzadas (`\ref`/`\label` e `\cite`), `scripts/reference_checker.py`, restrição de `bibliography_types`, `code_language`, `writing_density`, aderência aos ambientes pedagógicos do template e conformidade estrita com `memory/memory.schema.json`.
  * Em caso de falha, o Validador gera um **Plano Atômico de Correção (`FIX-01`, `FIX-02`, ...)** direto e pontual para o Refinamento executar item por item.
* **Proteção contra Rate-Limit (5 min) + Cafeteria automática:**
  * Controle preventivo de janela deslizante de 5 minutos com intervalos aleatórios (*jitter*) entre requisições dos agentes.
  * Em caso de `RESOURCE_EXHAUSTED` / `HTTP 429`, toda a equipe vai para a **Cafeteria** enquanto um **relógio analógico** mostra a hora real e o tempo exato de retorno informado pelo provedor.
* **Compilação PDF Real (`Makefile` / TeX local), Modal Simulador de Livro e Relatório de Auditoria:**
  * Compila `main.tex` usando o `Makefile` do template (se existir) ou a ferramenta LaTeX instalada na máquina (`latexmk`, `pdflatex`, `xelatex`, `lualatex`); caso não exista ambiente TeX instalado, solicita claramente a instalação ao usuário.
  * Antes de arquivar, o usuário pode **📖 Folhear o Livro (PDF)** online em um **modal simulador de livro aberto**, baixar o `.zip` ou enviar comentários de revisão.
  * Ao aprovar e arquivar na **Prateleira** (somente leitura), gera automaticamente o **📋 Relatório de Auditoria completo (`output/audit_report.md`)** com a linha do tempo de todos os agentes desde o planejamento até a entrega final.

### Como Executar o Visual WriterKit Localmente

Via `npx` / instalação global (o ambiente Python em `~/.writerkit/visual-venv` é preparado automaticamente na primeira execução):

```bash
export GEMINI_API_KEY="sua_chave_aqui"   # opcional (Modo Demo funciona sem chave)
npx create-writerkit --visual            # Acesse http://localhost:8765
# ou, se instalado globalmente (npm install -g create-writerkit):
writerkit-visual
```

A partir do repositório local (desenvolvimento):

```bash
cd visual-app/frontend && npm install && npm run build && cd ../..
npm run visual        # Acesse http://localhost:8765
npm run visual:dev    # Hot-reload em http://localhost:5173
```

## Histórico de Versões (Changelog)

* **v1.3.0**:
  * **Editora 16-bit no Navegador (`npx create-writerkit --visual` / `writerkit-visual`):** visualização completa dos 10 agentes (Phaser 3 + FastAPI + WebSocket) com suporte a **Antigravity SDK**, **Antigravity CLI (`agy`)**, **Ollama (IA local)** e **Modo Demo**, pathfinding A*, modo **Chefe Preguiçoso** com balão de grito e temáticas **Escritório** / **Super-Heróis** com spritesheets de 4 direções.
  * **Paridade 100% com o WriterKit CLI:** projetos isolados em `workspace/<Nome do Livro>/` com as 8 pastas oficiais, isolamento total de templates (`templates/` + `configs/`), extração de DNA (`\lstset` balanceado e doc-comments), fidelidade total ao template no `main.tex` sem logs infiltrados, e 7 portões determinísticos (`memory.schema.json`, `bibliography_types`, `writing_density`, `code_language`, referências cruzadas, template e `reference_checker.py`).
  * **Harness Agêntico, Inspeção, Leitura PDF e Auditoria:** plano de correção atômico (`FIX-01..N`) do Validador para o Refinamento (até 3 ciclos), controle preventivo de requisições a cada 5 minutos com *jitter* aleatório + pausa na **Cafeteria**, apresentação integral com **Modal de Inspeção**, compilação PDF via `Makefile` do template ou TeX local com **Modal Simulador de Livro Aberto**, e geração automática do **Relatório de Auditoria (`output/audit_report.md`)** ao aprovar e arquivar.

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
* `--visual`: launches **Visual WriterKit** directly (16-bit interactive editorial office in your browser at `http://localhost:8765`).
* `--target <dir>`: specifies a custom target directory for injecting skills, workflows, and scripts.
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

This repository also ships **Visual WriterKit** (`visual-app/`), a local `localhost` application that visualizes all 10 WriterKit agents working inside a 16-bit top-down pixel-art publishing house (*The Legend of Zelda: A Link to the Past* style). For a full didactic architecture walkthrough with Mermaid diagrams, see [`docs/COMO_FUNCIONA.md`](docs/COMO_FUNCIONA.md).

### Screenshots

**Office Theme (16-bit Editorial Office + Stage I WriterKit Setup Form + Cafeteria):**

![Visual WriterKit — Office Theme](docs/images/visual-office.png)

**Super-Heroes Theme (live-switched on the same office scenery):**

![Visual WriterKit — Super-Heroes Theme](docs/images/visual-heroes.png)

### Key Features

* **100% JavaScript Browser Frontend (`visual-app/frontend`):** powered by **Phaser 3**, **EasyStar.js** (A* pathfinding), and **Vite**.
* **4 Execution Modes with Full Parity:** **Antigravity SDK** (`google-antigravity`), **Antigravity CLI (`agy`)**, **Ollama (Local AI)**, and **Demo/Simulation Mode** — all running the exact same WriterKit protocol, deterministic gates, guardrails, and per-file hybrid disk/text sync.
* **Two live-switchable character themes:** top-bar selector to switch between **🏢 Office** (publishing executives) and **🦸 Super-Heroes** without changing the office scenery. Balanced 50/50 cast (5 men, 5 women) with randomized Brazilian Portuguese names per load, 4-direction spritesheets (front, back, left, right), walking animations, and 3-frame working animations on custom role-specific desks.
* **Synchronized movement & waiting rule:** agents animate while working, stay completely still when idle, walk to colleagues' desks to exchange information, wait when a recipient is away, and prevent race conditions/deadlocks.
* **Lazy Boss toggle (`😴 Chefe Preguiçoso`):** when enabled, the Boss stays seated and summons agents with a spiky comic-style shout balloon so they walk to the Boss's office.
* **Dedicated Left Sidebar + Full Inspection Modals:**
  * Complete WriterKit Stage I configuration form (title, book type, writing tone, **create template from scratch with live preview & approval** vs **upload existing template files/directory**, language, bibliography standard, code examples, allowed bibliography types, density, and exact chapter count).
  * **Full unclipped presentation + Inspection Modal:** whenever the Boss presents a syllabus, chapters, templates, images, or PDFs, the full formatted Markdown is rendered and can be inspected in a dedicated modal.
  * Full **Markdown message reader** on character/bubble hover and **live thought & tool-call streaming** (`response.thoughts`, `tool_calls`, `agy` stream-json, and Ollama `thinking`).
  * **Interactive Approval Gate dialogue:** the Boss answers questions and triggers syllabus revisions before proceeding to production (never assumes approval when the user asks a question).
* **Strict WriterKit Structure & Template Fidelity:**
  * Each book is stored in its own `workspace/<Book Title>/` directory strictly following the 8 official WriterKit folders (`chapters/`, `codes/`, `images/`, `configs/`, `fonts/`, `templates/`, `output/`, `memory/`).
  * User templates stay isolated in `templates/` (read-only) with only active `.cls`/`.sty`/style helpers in `configs/`, never mixing template sample chapters with project files and never injecting output logs into `main.tex` or `chapters/*.tex`.
* **7 Deterministic Gates + Atomic Correction Plan (`validation` ↔ `revision`, up to 3 cycles):**
  * Automatically checks LaTeX structure (`\begin`/`\end`, zero leftover `\INPUTCODE`/`\INPUTIMG`, zero `\documentclass`/`\begin/end{document}` in chapters), cross-references (`\ref`/`\label` & `\cite`), `scripts/reference_checker.py`, `bibliography_types`, `code_language`, `writing_density`, template pedagogical environment usage, and strict `memory/memory.schema.json` compliance.
  * When validation fails, the Validator produces a numbered **Atomic Correction Plan (`FIX-01`, `FIX-02`, ...)** for Revision to execute item by item.
* **5-Minute Rate-Limit Pacing + Automatic Cafeteria Break:**
  * Sliding 5-minute request window with random jitter between consecutive agent calls prevents bursting API quotas.
  * On `RESOURCE_EXHAUSTED` / `HTTP 429`, the whole team walks to the **Cafeteria** while a real-time **analog clock** displays current time and the exact provider retry countdown.
* **Real LaTeX PDF Compilation (`Makefile` / local TeX), Open-Book PDF Modal & Audit Report:**
  * Compiles `main.tex` via the template's `Makefile` (when present) or the local TeX engine (`latexmk`, `pdflatex`, `xelatex`, `lualatex`); if no TeX environment is installed, prompts the user clearly to install one.
  * Before archiving, users can **📖 Read the compiled PDF** inline inside an **open-book simulator modal**, download the `.zip`, or submit review comments.
  * Upon final approval & archiving to the read-only **Bookshelf**, automatically generates a complete chronological **📋 Audit Report (`output/audit_report.md`)** detailing every agent's actions from planning to final delivery.

### Running Visual WriterKit Locally

Via `npx` / global install (the Python environment at `~/.writerkit/visual-venv` is automatically bootstrapped on first run):

```bash
export GEMINI_API_KEY="your_api_key_here"   # optional (Demo Mode works without a key)
npx create-writerkit --visual               # Open http://localhost:8765
# or, when installed globally (npm install -g create-writerkit):
writerkit-visual
```

From the local repository (development):

```bash
cd visual-app/frontend && npm install && npm run build && cd ../..
npm run visual        # Open http://localhost:8765
npm run visual:dev    # Hot reload at http://localhost:5173
```

## Changelog

* **v1.3.0**:
  * **16-bit Browser Editorial Office (`npx create-writerkit --visual` / `writerkit-visual`):** full 10-agent visualization (Phaser 3 + FastAPI + WebSocket) supporting **Antigravity SDK**, **Antigravity CLI (`agy`)**, **Ollama (Local AI)**, and **Demo Mode**, with A* pathfinding, **Lazy Boss** shout-balloon mode, and live-switchable **Office** / **Super-Heroes** 4-direction spritesheets.
  * **100% Parity with Non-Visual WriterKit:** isolated `workspace/<Book Title>/` project folders with all 8 official directories, strict template isolation (`templates/` + `configs/`), balanced `\lstset` & doc-comment DNA extraction, faithful template-based `main.tex` with zero embedded logs, and 7 deterministic gates (`memory.schema.json`, `bibliography_types`, `writing_density`, `code_language`, cross-references, template compliance, and `reference_checker.py`).
  * **Agentic Harness, Inspection, Book-Simulator PDF & Audit Report:** numbered atomic correction plans (`FIX-01..N`) from Validator to Revision (up to 3 cycles), preventive 5-minute rate-limit pacing with random jitter + **Cafeteria** coffee breaks, full-content **Inspection Modal**, `Makefile`/local-TeX PDF compilation with **Open-Book PDF Simulator Modal**, and automatic chronological **Audit Report (`output/audit_report.md`)** upon archiving.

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
