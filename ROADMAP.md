# Roadmap

Task Council is already usable as a task-oriented reasoning workbench, but the long-term goal is to make it substantially better than a drifting chat UI.

## Near Term

### 1. Stronger memory management

- move from category-based memory lists toward claim-evidence-objection graphs
- add better retrieval for stage-specific memory selection
- improve memory compression across long tasks

### 2. Better task convergence

- tighten completion criteria for late-stage research delivery
- improve decision-mode convergence under incomplete information
- add explicit retry and escalation rules for malformed model output

### 3. Benchmark maturity

- expand the hard-prompt suite
- add stage-targeted benchmark passes for `challenge` and `recommend`
- add comparative scoring for usefulness, uncertainty handling, and final recommendation quality

## Mid Term

### 4. Workbench upgrades

- add richer task summaries and artifact navigation
- expose benchmark reports inside the UI
- support side-by-side prompt or model comparisons from the workbench

### 5. Better workflow templates

- add templates beyond `research` and `decision`
- support more structured intake forms for specific task types
- let users pin reusable workflow presets

### 6. Operational quality

- improve CI coverage
- add more regression tests for frontend behavior
- document deployment and local packaging paths

## Longer Term

### 7. Memory-native reasoning product

- unify stage state, memory graph, benchmark scoring, and artifact lineage
- make the workbench feel like a serious research and decision instrument, not a chat wrapper
- support reproducible reasoning traces that can be audited and reused later

## Non-Goals For Now

- generic social chat features
- consumer-style chatbot polish disconnected from task progression
- committing local data or benchmark outputs to the repository by default
