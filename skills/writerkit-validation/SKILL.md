---
name: /writerkit-validation
description: Use to check LaTeX syntax, environment integrity, and run academic reference validation.
metadata:
  triggers: compile check, reference validation, LaTeX syntax, structural check
---

# Structural & Reference Validation

## When to Use This Skill
- Verifying LaTeX compilation readiness and syntax.
- Checking that all LaTeX environments are closed properly.
- Validating the authenticity of academic citations.

## How to Use It
1. **Read Metadata:** Load the project's metadata and reference styles from `./memory/memory.json` (Action: `READ_METADATA`).
2. **Check LaTeX Structure:** Run structural checks on the `.tex` files to verify that all environments (like `\begin` and `\end` tags) are balanced and closed.
3. **Run Reference Checker:** Invoke the bibliography reference validation script to check the validity of references in the BibTeX or text citations against the database (e.g. using `check_references` tool).
