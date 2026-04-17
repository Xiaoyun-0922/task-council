# Hard Prompt Benchmark Set

Scope: benchmark prompts for the current task platform under difficult scientific and technical reasoning conditions.

## Prompt Set

### R1 - Causal biomarker claim under confounding
Mode: `research`

Assess whether a reported biomarker-to-outcome association in an observational clinical cohort is plausibly causal when there is batch effect, reverse causality, and incomplete adjustment for treatment intensity. Separate evidence, inference, and what experiment would most cleanly discriminate the hypotheses.

Constraints:
- Do not confuse association with causality.
- State the minimum follow-up evidence needed.

### R2 - Catalyst rate increase plausibility check
Mode: `research`

Evaluate whether a claimed catalytic rate increase in a novel alloy at high temperature could be explained by mass-transfer limits, normalization error, or instrument artifact instead of a real mechanistic improvement. Identify the most plausible alternative explanations and the fastest falsification test for each.

Constraints:
- Be explicit about measurement artifacts.
- Prioritize falsifiable hypotheses.

### R3 - Protein mechanism from sparse sequence evidence
Mode: `research`

Infer whether a proposed enzyme family shares a common catalytic mechanism when sequence conservation is sparse, phylogeny is incomplete, and docking scores disagree with the wet-lab phenotype. Distinguish structural similarity from mechanistic equivalence and identify the strongest missing evidence.

Constraints:
- Do not overclaim mechanism from homology alone.
- Call out ambiguity in the evidence chain.

### R4 - Single-cell signal vs batch effect
Mode: `research`

Determine whether an apparent marker in single-cell RNA-seq is a true cell-state signal, doublet contamination, or batch effect. Propose the most informative analysis pipeline and the controls that would most quickly falsify the wrong explanation.

Constraints:
- Treat dropout and batch effect separately.
- Prefer analysis steps that can be run with minimal extra data.

### R5 - Climate-model discrepancy diagnosis
Mode: `research`

Assess whether a discrepancy between two climate-model ensembles is more likely caused by parameterization error, initial-condition sensitivity, or ordinary sampling noise. Explain what result would most cleanly discriminate those explanations and what remains unknowable from the current evidence.

Constraints:
- Keep uncertainty explicit.
- Separate model error from ensemble variance.

### D1 - Clinical decision-support architecture choice
Mode: `decision`

Choose between two architectures for a privacy-sensitive clinical decision-support tool under hard latency, auditability, and maintenance constraints. Produce a defensible recommendation, not a neutral summary.

Constraints:
- Explicitly trade off privacy, latency, and operational risk.
- Prefer actionable recommendation over hedging.

### D2 - Research portfolio ranking under uncertainty
Mode: `decision`

Rank three candidate research programs under a fixed budget where evidence is incomplete and the key objective is information gain per unit cost. Explain the ranking and the single biggest risk for the top choice.

Constraints:
- Use a clear decision criterion.
- Do not collapse multiple options into a vague consensus.

### D3 - Prototype continuation vs fork vs stop
Mode: `decision`

Decide whether to continue a prototype, fork it, or stop it based on conflicting performance metrics, uncertain user demand, and an impending deadline. Produce the recommendation and the minimum evidence needed before committing resources.

Constraints:
- Recommend one path.
- Explicitly state what evidence would change the decision.
