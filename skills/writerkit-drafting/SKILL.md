---
name: /writerkit-drafting
description: Use when drafting the raw textual and conceptual content for a book chapter in LaTeX.
metadata:
  triggers: chapter drafting, conceptual content, raw text generation, writing placeholders
---

# Chapter Drafting

## When to Use This Skill
- Writing initial conceptual content for a book chapter.
- Drafting text sections based on the planning outline.
- Inserting code or image placeholders.

## How to Use It
1. **Read Metadata:** Retrieve the project goals, tone, language, and guidelines from `./memory/memory.json` (Action: `READ_METADATA`).
2. **Draft Conceptual Content:** Write the chapter content in LaTeX, ensuring you adhere to the professor/didactic tone and scientific rigor defined in the setup phase.
3. **Insert Placeholders:** Use `\INPUTCODE{id}` and `\INPUTIMG{id}` placeholders for code snippets and images to be integrated later.
