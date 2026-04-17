# Hard Prompt Benchmark Report

## Scope

This benchmark measures the current task platform under hard scientific and technical prompts. The run used the current `config.yaml` and exercised the actual local `TaskSession` path against the configured remote model endpoint.

Configured models:
- `research`: `Qwen3-235B-A22B-Thinking-2507`
- `decision`: `Qwen3-235B-A22B-Instruct-2507`

I did not A/B alternate models in this pass. The goal was to test whether the current platform can stay structured and useful under difficult prompts, not to optimize the model inventory itself.

## Method

- 8 prompts were run: 5 `research` prompts and 3 `decision` prompts.
- Each prompt was executed through the platform's intake stage using the local storage/session stack.
- A follow-up two-stage run was also executed for one research prompt and one decision prompt to check memory carryover and stage progression.
- Observed signals: stage advancement, message quality, memory kinds, artifact generation, and whether the model stayed on the prompt instead of drifting.

## Prompt List

The full prompt pack is stored in [2026-04-16-hard-prompt-benchmark-prompts.md](./2026-04-16-hard-prompt-benchmark-prompts.md).

Short list:
- R1, causal biomarker claim under confounding
- R2, catalyst rate increase plausibility check
- R3, protein mechanism from sparse sequence evidence
- R4, single-cell signal vs batch effect
- R5, climate-model discrepancy diagnosis
- D1, clinical decision-support architecture choice
- D2, research portfolio ranking under uncertainty
- D3, prototype continuation vs fork vs stop

## Observed Strengths

- Research mode stayed genuinely analytical on the hardest prompts. It produced actionable discriminating tests, not just generic summaries.
- Decision mode made concrete recommendations early instead of staying stuck in balanced prose.
- Stage transitions worked. Intake moved into follow-up stages consistently, which is important for a task platform that is supposed to converge.
- Memory persistence worked across stages. In the two-stage follow-up runs, the research task retained 8 memory entries and produced a `diagnostic_note`; the decision task retained 8 memory entries and produced a `decision_brief`.
- Output stayed compact enough for a one-page workflow. This is good for the current UI and makes the system usable as a task engine instead of a chat transcript dump.

## Failure Modes

- The memory vocabulary is not stable enough. Across runs, memory kinds varied widely: `constraint`, `issue`, `hypothesis`, `artifact`, `test`, `problem`, `ambiguity`, `diagnostic_step`, `limitation`, `method`, `criterion`, `tradeoff`, `recommendation`, and others. That makes retrieval and filtering harder than it needs to be.
- Speaker identity is inconsistent. Outputs alternated between `controller`, `system`, `Analyst`, and `Architect`. That is awkward for the UI and weakens the platform's role semantics.
- Some decision outputs were too certain for the evidence level. The architecture choice prompt, for example, produced a crisp recommendation before the uncertainty was fully unpacked.
- The current prompt contract still allows the model to jump from intake to recommendation too quickly. Stage separation exists in code, but the prompt does not yet force stage-specific discipline strongly enough.
- Memory entries are descriptive rather than traceable. The platform stores useful notes, but not yet a reliable claim/evidence/objection graph.

## Prompt Tuning Suggestions

- Use stage-specific contracts in the system prompt.
  - `intake` should only summarize the problem, constraints, and unknowns.
  - `clarify` should emit questions or discriminating checks.
  - `decompose` should emit subproblems and dependencies.
  - `evaluate` or `challenge` should force evidence versus counterevidence.
- Lock the memory schema to a fixed vocabulary.
  - Recommended core set: `claim`, `evidence`, `objection`, `decision`, `todo`, `question`, `summary`.
  - Reject or remap ad hoc kinds before persistence.
- Add explicit traceability fields.
  - Each memory entry should point back to a claim, question, or test it supports or challenges.
- Make decision mode require a full decision frame.
  - `options`, `criteria`, `tradeoffs`, `recommendation`, `what_would_change_my_mind`.
- Make research mode require a full evidence frame.
  - `claim`, `evidence`, `counterevidence`, `uncertainty`, `next_test`.
- Tighten the model instruction around confidence.
  - Force one-sentence justification for each confidence level and prohibit confidence inflation.
- Keep the current model split.
  - The current `Thinking` model for research and `Instruct` model for decision looked like the right baseline for this platform.

## Benchmark Evidence Summary

- Intake-stage sweep across 8 prompts:
  - Research prompts consistently advanced to `clarify`.
  - Decision prompts consistently advanced to `frame_options`.
- Two-stage follow-up:
  - Research prompt advanced from `clarify` to `decompose`.
  - Decision prompt advanced from `frame_options` to `define_criteria`.
- Artifact generation worked when the stage was mature enough to produce one.
- The platform is therefore viable as a task engine, but not yet strict enough as a memory-managed reasoning system.

## Bottom Line

The platform already demonstrates useful reasoning under hard prompts, especially in research mode. The main remaining gap is not raw model quality; it is control: a fixed memory vocabulary, stronger stage-specific prompting, and tighter traceability between claims, evidence, and decisions.
