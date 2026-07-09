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
1. **Read Metadata & Constraints:** Retrieve project goals, tone, language, `writing_density` limits, and `bibliography_types` from `./memory/memory.json` (Action: `READ_METADATA`).
2. **Draft Conceptual Content:** Write the chapter content in LaTeX, ensuring you adhere to the professor/didactic tone and scientific rigor. **Strictly adhere to the target writing density** (e.g., pacing content to fit within a maximum of 3 or 5 pages, or providing comprehensive details for a minimum of 25 pages as specified). **Only reference and cite materials matching the allowed `bibliography_types`** (e.g., books, scientific papers, magazines, sites).
3. **Insert Placeholders:** Use `\INPUTCODE{id}` and `\INPUTIMG{id}` placeholders for code snippets and images to be integrated later.
