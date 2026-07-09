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
3. **Run Reference Checker (MANDATORY GATE):** You MUST invoke the bibliography reference validation script using the `check_references` tool against the chapter's `.bib` file. If any references return `FALHA_NA_VERIFICACAO`, or if this check is skipped, the chapter validation status MUST be recorded as `FAILED` in `./memory/memory.json` and the workflow halted. Never mark a chapter as ready for publication without a 100% successful validation run.
4. **Validate Constraints:** Check that the chapter's page count/length is compliant with the `writing_density` limits and that all citations are strictly restricted to the allowed `bibliography_types` defined in `./memory/memory.json`. Mark as `FAILED` if these constraints are violated.
