# Instructum project guidance

## Research vision

Instructum is an open-source research framework for specifying, managing,
controlling, testing, and evaluating the behavior of intelligent software
under varying contextual conditions. It is the central engineering artifact
of a broader research program on Context-Driven Software Architecture (CDSA).
The central research question is how intelligent software can behave
appropriately across organizational and situational contexts while preserving
correctness, controllability, adaptability, and accountability.

The project explores how organizational knowledge and requirements can be
decoupled from application implementation. Natural-language instructions are
one kind of context. Context can also include domain knowledge, objectives,
constraints, roles, persona specifications, historical experience, and
environmental information.

## Architectural philosophy

- Keep context, intelligence, behavioral assurance, and execution as
  independently managed components.
- Do not assume every task requires an LLM. Deterministic algorithms, formal
  rules, BPMN, DMN, and human oversight are complementary mechanisms.
- Keep Instructum focused on behavioral specification, instruction and context
  management, testing, evaluation, and traceability. Do not turn the core into
  a general-purpose agent orchestration framework.
- Prefer simple, reusable abstractions over premature architectural
  complexity.

## Design principles

- **Model-agnostic:** support different LLM providers and local models through
  modular interfaces and adapters.
- **Domain-agnostic:** avoid coupling core abstractions to healthcare or any
  specific application domain.
- **Execution-agnostic:** support evaluation of agents, conventional software,
  and formal rule engines.
- **Extensible:** use modular interfaces and adapters where they add useful
  variation points.
- **Experiment-oriented:** support reproducible experiments, comparative
  evaluation, and regression testing; clearly state limits to reproducibility.
- **Auditable:** preserve provenance and versions for instructions, context,
  configurations, decisions, and evaluation results where those are available.
- **Safety-conscious:** do not rely solely on LLM judgments to enforce
  mandatory or high-consequence constraints.

## Core capabilities and direction

Develop these capabilities incrementally:

1. Load and manage natural-language instructions and other context resources.
2. Track instruction and context versions, applicability, and provenance.
3. Define structured behavioral specifications and scenarios.
4. Provide pluggable model and execution adapters.
5. Support behavioral and regression testing.
6. Extend evaluation methods, including exact matching, rule-based validation,
   rubric-based scoring, and conversation-level fidelity evaluation.
7. Store and report experiment results with traceability.

Treat this list as research direction, not a claim that every capability is
implemented. Check the code and README before describing current behavior.
Keep planned capabilities distinct from implemented features.

## Research application domains

The following are experimental testbeds:

- Staff attendance system: adaptability to changing organizational rules.
- Lab Tycoon: laboratory SOP compliance and multi-agent operational behavior.
- Mivisor: analytical correctness and version-aware interpretation of
  antibiograms.
- Health Dynamics: contextual reasoning and evidence-based health report
  generation.
- VIVA: virtual patient persona fidelity, information disclosure, and
  interaction consistency.

Implement application-specific requirements outside the core library wherever
possible. Incorporate generalizable capabilities discovered in applications
into Instructum when they fit its research purpose.

## Development guidance

- Preserve working APIs unless a justified improvement requires a change.
- Add tests for new functionality and bug fixes.
- Keep examples reproducible and document external requirements.
- When proposing a feature, explain how it supports the research objectives
  and whether it belongs in the core library, an adapter, or an
  application-specific extension.
- Do not assume research hypotheses have been validated. Preserve negative
  findings and limitations, and do not claim scientific novelty or
  effectiveness without evidence.
- Do not modify application code when the task is limited to project guidance
  or documentation.

## Current repository shape

The package currently contains instruction loading and metadata, an Ollama
model adapter, execution and result records, behavior specifications and
scenario execution, deterministic evaluators, and report serialization. These
features do not establish broad correctness or instruction compliance. For
current support and limitations, consult `README.md` and the implementation.
