---
name: /writerkit-code
description: Use when the user asks to develop, validate, or insert programming code and algorithms into the LaTeX book project.
metadata:
  triggers: code development, algorithm writing, listings configuration, code formatting, syntax highlighting
---

# Code Development

## When to Use This Skill
- Writing or refactoring source code snippets for the book.
- Embedding code blocks using `listings` or `algorithm` environments.
- Configuring syntax highlighting and code formatting options.

## How to Use It
1. **Follow Style Guidelines:** Read the code style configuration from `./memory/memory.json` (Action: `READ_CODE_STYLE`).
2. **Develop & Validate Code:** Write clean, compilable code in the target programming language.
3. **Accented Characters Mapping (Critical Requirement):** Map Latin accented characters in the `listings` or `algorithm` environments using `literate` dictionary (e.g. `literate={(á}{{\'a}}1 {é}{{\'e}}1 ...}`) to avoid compilation/rendering issues (blank spaces) on TexPage.
