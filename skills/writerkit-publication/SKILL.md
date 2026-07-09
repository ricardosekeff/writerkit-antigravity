---
name: /writerkit-publication
description: Use to finalize the chapter and update the global book index for compilation on TexPage.
metadata:
  triggers: finalize chapter, book publication, global index update, compile ready
---

# Chapter Publication

## When to Use This Skill
- Preparing a completed, revised chapter for production.
- Compiling the final LaTeX output files.
- Updating the global book indices.

## How to Use It
1. **Generate Final LaTeX:** Ensure the LaTeX code for the chapter is clean, complete, and placed in the target output structure.
2. **Finalize Chapter State:** Mark the chapter as completed and update the global index in the project memory (Action: `FINALIZE_CHAPTER`).
