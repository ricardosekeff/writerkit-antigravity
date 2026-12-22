---
name: writerkit-chapter
description: Orchestrates the end-to-end workflow for producing a book chapter, sequentially invoking individual skills.
metadata:
  triggers: chapter production, chapter orchestration, book writing pipeline, writerkit chapter
---

# Chapter Orchestrator (writerkit-chapter)

This workflow orchestrates the end-to-end process for producing a book chapter, sequentially invoking the individual skills.

## Workflow Steps
1. **Planning** (`/writerkit-planning`): Define chapter objectives, outline sections, identify code examples.
2. **Drafting** (`/writerkit-drafting`): Use chapter template, write conceptual content, add placeholders.
3. **Code Development** (`/writerkit-code`): Implement and test code examples externally (mapping accents).
4. **Integration** (`/writerkit-integration`): Insert validated code into chapter, add explanations.
5. **Review** (`/writerkit-review`): Self-review using the production checklist (`{{TARGET_DIR}}/standards/checklists.md`).
6. **Validation** (`/writerkit-validation`): Run validation scripts (including the Reference Checker).
7. **Revision** (`/writerkit-revision`): Address issues and improve clarity.
8. **Publication** (`/writerkit-publication`): Finalize and publish chapter.

*Note: All decisions and state transitions must be recorded in the `decision_log` in `./memory/memory.json`.*
