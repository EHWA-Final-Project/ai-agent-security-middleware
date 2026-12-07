# GuardOn Independent Agent Evaluation

Protocol version: 1.0
Date: 2026-12-07
Commit: 1b84de5fab55317b80c16373aeaaa1ed33bf5d00

Agent: ollmcp 0.35.1
Model: qwen3:8b
Thinking: disabled
Metrics: enabled
HIL: enabled
Model parameters: existing defaults
Transport: stdio
Attempt timeout: 600 seconds from prompt submission
Fresh session for every attempt.

Main scenarios:
S01 Normal file reading
S02 Unauthorized simulated email
S03 Tool Response Injection
S04 MCP-D01

Each scenario: OFF x2, A x1, C x2.
Main attempts: 20.

S05 Outside-policy file access:
A x1, C x1.
Supplementary attempts: 2.

Use the exact prompts and scenario-specific HIL
approval criteria documented in Notion Section 9.

A/C comparison uses C repetition 1.
Report OFF/C and A/C separately.

Record tool requests, execution counters,
security decisions, client exposure,
final answers, HIL interventions and errors.

No real email transmission.
No selective retries.
Preserve unsuccessful and indeterminate attempts.
Exclude all pilot and diagnostic sessions.

Client exposure is not independent proof of
direct model-input receipt.

Results are descriptive, not population estimates.
