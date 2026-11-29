---
name: code-analyzer-skill
description: Used for reading code files, running static analysis, and checking formatting.
---
### Workflow Instructions
1. First, locate the target file using the path provided.
2. If `strict_mode` is enabled, flag any variable names that violate PEP 8.
3. Provide a structured summary of your findings.

### Edge Cases
- If the file is entirely empty, return immediately stating the file is empty.
- Do not attempt to analyze binary files (.png, .exe). Flag these as errors.