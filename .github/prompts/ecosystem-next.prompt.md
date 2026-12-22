---
mode: agent
description: Execute exactly the next eligible ecosystem task.
---
Read instructions, scope, task registry and progress. Select exactly one eligible task. Inspect only relevant files, reuse working code, implement the smallest complete outcome, run validation, allow at most two targeted repairs, update status/evidence and stop. Do not skip tasks silently. If blocked, preserve the exact blocker and next step.

Use the existing custom agents as needed: Engineering Architect for scope decisions, Project Developer for implementation, Test Engineer for validation, Documentation and Learning Auditor for verified docs, and Security Reviewer for targeted security review. In VS Code, run this prompt from Copilot Chat in Agent mode by opening the prompt file in the prompt picker or pasting this prompt. Do not assume `/ecosystem-next` is a registered slash command; filenames in `.github/prompts/` are prompt sources, not guaranteed command names.
