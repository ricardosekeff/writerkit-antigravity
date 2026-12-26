# Como funciona o WriterKit (Não-Visual e Visual)

O **WriterKit** é um ecossistema de produção de livros técnicos e científicos em **LaTeX** guiado por **11 agentes especialistas** (*skills*), memória estruturada (`memory.json`) e portões de qualidade determinísticos.

Ele pode ser utilizado de **duas formas**, que compartilham exatamente o mesmo núcleo de regras, estrutura de pastas, schema de memória e guardrails:

1. **Versão Não-Visual (CLI):** `npx create-writerkit <pasta-do-projeto>` — cria o projeto LaTeX local e injeta o ecossistema de *skills*, *workflows* e *scripts* no Antigravity (CLI ou IDE) para condução pelo chat/terminal.
2. **Versão Visual (Editora 16-bit no navegador):** `npx create-writerkit --visual` ou `writerkit-visual` — executa o mesmo protocolo WriterKit em um escritório interativo estilo *Zelda: A Link to the Past* (Phaser 3 + FastAPI/WebSocket), orquestrando os agentes via **Antigravity SDK**, **Antigravity CLI (`agy`)**, **Ollama (IA local)** ou **Modo Demo**.

---

## 1. Arquitetura Compartilhada (Núcleo Único)

As duas versões obedecem à mesma espinha dorsal de arquivos e regras:

```mermaid
flowchart TD
    Core["Núcleo WriterKit"]
    Skills["11 Skills Oficiais (skills/writerkit-*/SKILL.md)"]
    Schema["Schema Único de Memória (memory/memory.schema.json)"]
    Checklist["Checklist Editorial 5 Blocos (standards/checklists.md)"]
    RefCheck["Validador de Referências (scripts/reference_checker.py)"]
    DNA["Extração de DNA LaTeX (.cls, .sty, .tex, lstset)"]

    Core --> Skills
    Core --> Schema
    Core --> Checklist
    Core --> RefCheck
    Core --> DNA

    CLI["WriterKit Não-Visual (bin/cli.js)"] --> Core
    Visual["WriterKit Visual (visual-app/backend/orchestrator.py)"] --> Core
```

### Estrutura obrigatória de qualquer projeto gerado

Tanto na versão CLI quanto na Visual (onde cada livro fica salvo em `workspace/<Nome do Livro>/`), o projeto segue rigorosamente estas **8 pastas** e arquivos raiz:

```text
<Nome do Livro>/
├── main.tex           # Orquestrador LaTeX fiel ao template (sem logs)
├── references.bib     # Base BibTeX verificada pelo reference_checker.py
├── chapters/          # Capítulos puros em LaTeX (sem \documentclass ou \begin/end{document})
├── codes/             # Scripts/snippets de código validados
├── images/            # Figuras, PNG/SVG e diagramas TikZ
├── configs/           # Apenas .cls, .sty e auxiliares de estilo do template (ex.: colors.tex)
├── fonts/             # Fontes customizadas do template
├── templates/         # Cópia isolada (somente leitura) do template informado pelo autor
├── output/            # PDF final compilado (main.pdf)
└── memory/
    └── memory.json    # Estado completo do livro (validado contra memory.schema.json)
```

---

## 2. Fluxo Editorial Completo (Fases I e II)

O ciclo de produção é dividido em **2 grandes fases**, com um **Portão Obrigatório de Aprovação do Autor** entre elas e um **Loop de Auto-Correção** (até 3 ciclos) antes da publicação:

```mermaid
flowchart TD
    Start(["Pedido do Autor"]) --> F1_Init["Fase I.0: Inicialização (writerkit-init)<br/>Cria 8 pastas + memory.json"]
    F1_Init --> F1_Setup["Fase I.1: Setup e DNA do Template (writerkit-setup)<br/>Template existente (templates/ + configs/) ou criado do zero"]
    F1_Setup --> F1_Plan["Fase I.2: Planejamento da Ementa (writerkit-planning)<br/>Respeita nº de capítulos, densidade e bibliografia"]
    F1_Plan --> Gate{"Portão de Aprovação do Autor"}

    Gate -- "Pergunta / Dúvida" --> Dialogue["Chefe responde sem iniciar produção"] --> Gate
    Gate -- "Pede Ajuste" --> F1_Plan
    Gate -- "Aprovação Explícita" --> F2_Draft

    F2_Draft["Fase II.1: Redação (writerkit-drafting)<br/>Escreve capítulos com ambientes do template + placeholders"] --> F2_Code["Fase II.2: Código (writerkit-code)<br/>Implementa todos os INPUTCODE + literate de acentos"]
    F2_Code --> F2_Int["Fase II.3: Integração (writerkit-integration)<br/>Substitui 100% dos placeholders + TikZ + references.bib"]
    F2_Int --> F2_Rev["Fase II.4: Revisão (writerkit-review)<br/>Aplica os 5 blocos de standards/checklists.md"]
    F2_Rev --> F2_Val["Fase II.5: Validação (writerkit-validation)<br/>Portões determinísticos + reference_checker.py"]

    F2_Val -- "FALHOU (ciclo <= 3)" --> F2_Fix["Fase II.6: Refinamento (writerkit-revision)<br/>Corrige erros reais e sincroniza disco/texto"]
    F2_Fix --> F2_Val

    F2_Val -- "100% APROVADO" --> F2_Pub["Fase II.7: Publicação (writerkit-publication)<br/>Gera main.tex fiel ao template + compila PDF + .zip"]
    F2_Val -- "Limite 3 ciclos com pendências" --> F2_PubWarn["Publicação com alerta de pendências<br/>(status: Needs Attention no memory.json)"]
```

---

## 3. Versão Não-Visual (CLI)

Na versão CLI ([`bin/cli.js`](../bin/cli.js)):

1. **Entrevista Interativa ([`src/interactiveMenu.js`](../src/interactiveMenu.js)):** coleta título, tipo de obra, tom, idioma, linguagem de código, tipos/norma bibliográfica, densidade, estilo visual e template LaTeX.
2. **Processamento do Template ([`src/templateProcessor.js`](../src/templateProcessor.js)):** clona o template para `templates/`, extrai o **DNA LaTeX** (comandos, ambientes, cores, comentários de documentação, `% REGRA:` e blocos `\lstset{...}` balanceados) e grava tudo em `memory/memory.json`.
3. **Injeção no Antigravity ([`src/injectSkills.js`](../src/injectSkills.js)):** instala as 11 *skills*, `workflow/orchestrator.md`, `standards/checklists.md`, `scripts/reference_checker.py` e `memory/memory.schema.json` nos diretórios `~/.gemini/antigravity-*` (substituindo `{{TARGET_DIR}}` e `{{HOMEDIR}}`).
4. **Execução:** o autor abre a pasta do projeto no Antigravity (CLI ou IDE) e aciona `/writerkit-init` — o agente Antigravity carrega progressivamente cada *skill* e grava os arquivos no projeto.

---

## 4. Versão Visual (`writerkit-visual`)

Na versão visual ([`visual-app/start.js`](../visual-app/start.js), [`visual-app/backend/server.py`](../visual-app/backend/server.py), [`visual-app/backend/orchestrator.py`](../visual-app/backend/orchestrator.py) e [`visual-app/backend/book_store.py`](../visual-app/backend/book_store.py)), o backend em Python assume a orquestração dos 10 personagens (Chefe + 9 especialistas) e transmite cada movimento, pensamento, diálogo e entrega em tempo real via **WebSocket** para o escritório 16-bit no navegador:

```mermaid
sequenceDiagram
    actor Autor as Autor (Navegador 16-bit)
    participant HUD as Frontend Phaser 3 + HUD
    participant WS as FastAPI + EventBus (/ws)
    participant Orch as WriterKitOrchestrator
    participant LLM as Provedor (SDK / agy / Ollama)
    participant Store as BookStore (workspace/<Livro>/)

    Autor->>HUD: Preenche formulário Fase I + Template
    HUD->>WS: USER_COMMAND (config + template)
    WS->>Orch: run_book_workflow()
    Orch->>Store: init_project_workspace("<Nome do Livro>") + isola template em templates/ e configs/
    Orch->>LLM: Aciona Setup e Planning (streaming de pensamentos)
    Orch-->>HUD: BOSS_ASK_USER (Chefe acena para aprovação)
    Autor->>HUD: Pergunta, pede ajuste ou aprova
    HUD->>WS: USER_REPLY

    loop Fase II (Drafting -> Code -> Integration -> Review -> Validation <-> Revision)
        Orch->>LLM: Invoca especialista com SKILL.md + DNA + capítulo-modelo do template
        LLM-->>Orch: Edita arquivos no disco (SDK/agy) ou responde em texto (Ollama)
        Orch->>Store: Sincroniza por arquivo (_sync_chapters_after_agent) + roda portões determinísticos
        Orch-->>HUD: AGENT_MESSAGE / AGENT_THOUGHT (personagens caminham e conversam)
    end

    Orch->>Store: Compila main.tex (TEXINPUTS -> configs/ e templates/) + gera PDF e .zip
    Orch-->>HUD: BOOK_READY (livro aparece na mesa do Chefe para download, feedback ou arquivamento)
```

### Diferenciais importantes da Versão Visual

- **Agnóstica ao provedor (mesmo rigor em todos):** funciona identicamente com **Antigravity SDK**, **Antigravity CLI (`agy`)** e **Ollama** — o sincronizador `_sync_chapters_after_agent` detecta via `mtime_ns` o que foi gravado diretamente em disco e o que veio em texto, mantendo tudo sincronizado sem nunca gravar logs Markdown dentro de `main.tex` ou `chapters/*.tex`.
- **Resiliência a limite de cota (`RESOURCE_EXHAUSTED` / HTTP 429):** quando o provedor atinge o limite de taxa, todos os agentes vão para a **Cafeteria** com relógio analógico mostrando o tempo exato de retorno extraído do erro e retomam automaticamente ao fim da pausa.
- **Ciclo pós-entrega na mesa do Chefe:** enquanto o livro estiver sobre a mesa do Chefe, é possível baixá-lo (`.zip` com fontes LaTeX + `output/main.pdf`), enviar novos comentários de revisão (`handle_book_feedback`, que reexecuta Review → Revision → Validation → Publication) ou **arquivá-lo na estante** (modo somente leitura).

---

## 5. Os 7 Portões e Guardrails Determinísticos (Iguais nas Duas Versões)

Antes de qualquer livro ser marcado como `Approved` / `Published`, o sistema verifica automaticamente **7 portões objetivos**:

| Portão | O que verifica |
| :--- | :--- |
| **1. Estrutura LaTeX** | Ambientes `\begin`/`\end` balanceados; zero `\INPUTCODE`/`\INPUTIMG` pendentes; zero `\documentclass`/`\begin{document}`/`\end{document}` dentro de `chapters/*.tex`; zero logs/Markdown infiltrados. |
| **2. Referências Cruzadas** | Todo `\ref{...}` / `\eqref{...}` possui `\label{...}` correspondente e todo `\cite{...}` existe em `references.bib`. |
| **3. Reference Checker** | Executa [`scripts/reference_checker.py`](../scripts/reference_checker.py) contra CrossRef/arXiv/URLs reais; qualquer `FALHA_NA_VERIFICACAO` reprova a validação. |
| **4. Restrição `bibliography_types`** | Impede, por exemplo, entradas `@online`/`@misc` se o autor permitiu apenas `Livros` e `Artigos Científicos`. |
| **5. Restrição `code_language`** | Se definido como `"Nenhum"`, bloqueia qualquer bloco `\begin{lstlisting}`/`coding`; se há código, exige `literate` para acentuação. |
| **6. Densidade (`writing_density`)** | Impede capítulos vazios ou triviais em obras configuradas como `Denso` ou `Muito Denso`. |
| **7. Template + `memory.schema.json`** | Verifica uso real dos ambientes pedagógicos do template nos capítulos, fidelidade do `main.tex` à classe do template e conformidade estrita do `memory.json` com [`memory/memory.schema.json`](../memory/memory.schema.json) (`additionalProperties: false`). |
