# Módulo de Memória e Estado (`memory.json`)

O arquivo `memory.json` mantém o estado oficial, as diretrizes editoriais, o DNA do template LaTeX e o histórico de decisões do projeto. Ele deve ser mantido e atualizado continuamente pelas *skills* e scripts do WriterKit em conformidade com o JSON Schema oficial definido em [`memory.schema.json`](./memory.schema.json).

---

## 1. `project` (Metadados do Projeto)

Objeto com as configurações globais e diretrizes editoriais da obra:

* **`title`** (`string`): Título oficial da obra.
* **`type`** (`string`): Tipo ou categoria da obra (ex.: Livro Técnico, Apostila, Monografia, Artigo).
* **`tone`** (`string`): Tom e personalidade editorial do texto (ex.: Formal, Didático, Acadêmico, Crítico).
* **`language`** (`string`): Idioma principal da obra (ex.: `pt-BR`, `en-US`).
* **`code_language`** (`string`): Linguagem de programação principal dos exemplos de código (ou `"Nenhum"` quando não houver código).
* **`bibliography_types`** (`string[]`): Lista de tipos de fontes bibliográficas permitidas nas citações (ex.: Livros, Artigos Científicos, Documentação Oficial).
* **`bibliography_standard`** (`string`): Norma bibliográfica adotada para citações e referências (ex.: ABNT, IEEE, APA).
* **`writing_density`** (`string`): Densidade e extensão alvo de cada capítulo (ex.: Muito Superficial, Superficial, Denso, Muito Denso).
* **`visual_style`** (`string`): Padrão visual para imagens, figuras e diagramas (ex.: TikZ minimalista, paleta monocromática).
* **`status`** (`string`): Estado atual do projeto no fluxo editorial (ex.: `Ready for Setup`, `Configurado via npx`, `Em Produção`).
* **`latex_template`** (`string`): Identificação ou referência ao template LaTeX (`.tex`, `.cls`, `.sty`) utilizado.

---

## 2. `template_dna` (DNA do Template LaTeX)

Objeto que registra os elementos estruturais extraídos do template LaTeX para garantir consistência visual e semântica:

* **`allowed_commands`** (`string[]`): Comandos LaTeX personalizados permitidos pelo template.
* **`allowed_environments`** (`string[]`): Ambientes LaTeX (`\begin{...}...\end{...}`) permitidos pelo template.
* **`official_colors`** (`string[]`): Cores oficiais definidas pelo template.

---

## 3. `latex_config` (Configuração Técnica de LaTeX)

Objeto com diretivas específicas para formatação de código-fonte e caracteres especiais em LaTeX:

* **`listings_literate`** (`string`): Mapeamento `literate` do pacote `listings` para suporte adequado a caracteres acentuados e especiais em listagens de código.
* **`listings_setup`** (`string`): Configuração do pacote `listings` (`\lstset{...}`) extraída do template ou definida para o projeto.

---

## 4. `chapters` (Controle de Capítulos)

Lista (`array`) de objetos que acompanham o planejamento, a escrita e a validação de cada capítulo. Cada item possui os seguintes campos:

* **`number`** (`integer | string`, opcional): Número ou identificador sequencial do capítulo (ex.: `1`, `2`, `"A"`).
* **`title`** (`string`, obrigatório): Título ou tópico do capítulo.
* **`status`** (`string`, obrigatório): Estado atual no pipeline (ex.: `Planned`, `Drafting`, `Drafted`, `Reviewed`, `Completed`).
* **`validation`** (`string`, opcional): Resultado da validação técnica e bibliográfica (ex.: `Pending`, `Approved`, `FAILED`).
* **`outline`** (`array | string | object`, opcional): Estrutura detalhada planejada para o capítulo (seções, subseções, trechos de código e diagramas).

---

## 5. `decision_log` (Histórico de Decisões)

Lista (`array`) cronológica de eventos, regras obrigatórias do template, transições de fase e logs de erro. Cada item possui os seguintes campos:

* **`timestamp`** (`string`, formato ISO 8601, obrigatório): Data e hora em que o evento foi registrado.
* **`phase`** (`string`, obrigatório): Fase do pipeline ou origem do registro (ex.: `Initial Setup`, `Template Guidelines`, `Drafting & Research`).
* **`status`** (`string`, opcional): Classificação ou resultado do evento (ex.: `SUCCESS`, `FAILED`, `MANDATORY RULE`).
* **`notes`** (`string`, opcional): Descrição detalhada da decisão tomada ou diretriz registrada.
* **`topic`** (`string`, opcional): Tópico ou capítulo específico relacionado ao evento.
* **`error_log`** (`string`, opcional): Detalhes do erro capturado em caso de falha para subsidiar rotinas de autocorreção.

---

## Validação

A estrutura formal completa está especificada em [`memory.schema.json`](./memory.schema.json) (JSON Schema Draft 2020-12) e serve como referência única para o template inicial em `skills/writerkit-init/memory/memory.json`, para a CLI (`bin/cli.js`) e para todas as *skills* do projeto.
