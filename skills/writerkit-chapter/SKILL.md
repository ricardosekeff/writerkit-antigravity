---
name: /writerkit-chapter
description: Orchestrates the end-to-end workflow for producing a book chapter, sequentially invoking individual skills.
metadata:
  triggers: chapter production, chapter orchestration, book writing pipeline, writerkit chapter
---

# Chapter Orchestrator (writerkit-chapter)

Este workflow orquestra o fluxo ponta-a-ponta para a produção de um capítulo, invocando sequencialmente as skills individuais.

## Etapas do Workflow
1. **Planning** (`/writerkit-planning`): Define chapter objectives, outline sections, identify code examples.
2. **Drafting** (`/writerkit-drafting`): Use chapter template, write conceptual content, add placeholders.
3. **Code Development** (`/writerkit-code`): Implement and test code examples externally (mapping accents).
4. **Integration** (`/writerkit-integration`): Insert validated code into chapter, add explanations.
5. **Review** (`/writerkit-review`): Self-review using the production checklist.
6. **Validation** (`/writerkit-validation`): Run validation scripts (including the Reference Checker).
7. **Revision** (`/writerkit-revision`): Address issues and improve clarity.
8. **Publication** (`/writerkit-publication`): Finalize and publish chapter.

*Nota: Todas as decisões e transições de estado devem ser registradas no `decision_log` da memória.*
