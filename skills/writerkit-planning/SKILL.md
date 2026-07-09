---
name: /writerkit-planning
description: Use when the user asks to plan, structure, or define the learning objectives and pedagogical outline for a new technical book chapter.
metadata:
  triggers: chapter planning, learning objectives, pedagogical outline, book structure, chapter scope
---

# Planning Chapter

## When to Use This Skill
- Defining the scope of a new chapter.
- Creating a pedagogical outline (H1, H2, H3).
- Identifying where code examples and diagrams should be placed.

## How to Use It
1. **Review Book Metadata & Constraints:** Load project goals, `writing_density` constraints, and allowed `bibliography_types` from `./memory/memory.json` (Action: `READ_METADATA`).
2. **Generate Outline:** Create a detailed structure (conceptual sections, code snippets, TikZ illustrations) that strictly adheres to the chapter density rules (e.g., if density is 'Superficial', structure sections to fit within 5 pages; if 'Muito Denso', plan extensive subsections spanning at least 25 pages). Outline where citations of the allowed `bibliography_types` (e.g., books, papers, sites) will be placed.
3. **Set Learning Objectives:** Define what the student/reader should master by the end of the chapter.
4. **Save Plan:** Record the approved outline in the project memory (Action: `WRITE_CHAPTER_PLAN`).
