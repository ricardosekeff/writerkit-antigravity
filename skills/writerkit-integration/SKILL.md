---
name: /writerkit-integration
description: Use to integrate code snippets, TikZ diagrams, and images into the chapter text, replacing placeholders.
metadata:
  triggers: content integration, TikZ diagrams, code embedding, cross-references
---

# Content Integration

## When to Use This Skill
- Inserting final validated code snippets into the LaTeX chapter files.
- Generating TikZ diagrams and illustrations.
- Setting up and validating cross-references between text, code, and figures.

## How to Use It
1. **Read Chapter Data:** Fetch the current chapter data and plans from `./memory/memory.json` (Action: `READ_CHAPTER_DATA`).
2. **Replace Placeholders:** Replace the `\INPUTCODE{id}` and `\INPUTIMG{id}` placeholders with the actual validated code files and images.
3. **Generate TikZ Diagrams:** Create TikZ diagrams following the `visual_style` guidelines.
4. **Ensure Cross-References:** Verify that all cross-references (`\ref`, `\label`, `\cite`) are functional and correct.
