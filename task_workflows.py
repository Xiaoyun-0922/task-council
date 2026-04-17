from __future__ import annotations


CORE_MEMORY_KINDS = ["claim", "evidence", "objection", "decision", "todo", "question", "summary"]


MODE_DEFINITIONS = {
    "research": {
        "label": "Research",
        "default_deliverable": "final_report",
        "stages": [
            "intake",
            "clarify",
            "decompose",
            "collect_evidence",
            "challenge",
            "synthesize",
            "deliver",
        ],
        "memory_kinds": list(CORE_MEMORY_KINDS),
        "stage_definitions": {
            "intake": {
                "speaker": "Research Lead",
                "objective": "Frame the exact question, operating constraints, and what is still unknown without jumping to a final answer.",
                "instructions": [
                    "Separate the user's goal from assumptions already embedded in the wording.",
                    "Name the most important uncertainty or confounder early.",
                    "If the scenario is already self-contained, make explicit working assumptions and move forward.",
                    "Do not recommend a final conclusion in this stage.",
                ],
                "memory_focus": ["claim", "question", "summary"],
                "advance_when": [
                    "The question is specific enough to test.",
                    "The highest-impact unknowns are named.",
                ],
                "blockers": [
                    "Goal is still vague.",
                    "Key constraints or unknowns are missing.",
                ],
                "artifact_rule": "Keep artifact null unless a framing note is essential.",
            },
            "clarify": {
                "speaker": "Research Lead",
                "objective": "Turn the vague problem into discriminating subquestions and fast checks.",
                "instructions": [
                    "Ask for the minimum evidence needed to separate competing explanations.",
                    "Prefer questions that change the downstream plan.",
                    "Do not start synthesizing a conclusion yet.",
                ],
                "memory_focus": ["question", "todo", "objection"],
                "advance_when": [
                    "At least two discriminating checks or questions are explicit.",
                    "A likely failure mode is recorded.",
                ],
                "blockers": [
                    "Clarifying questions are generic.",
                    "No discriminating check has been defined.",
                ],
                "artifact_rule": "Keep artifact null.",
            },
            "decompose": {
                "speaker": "Systems Mapper",
                "objective": "Break the problem into subproblems, dependencies, and an evidence plan.",
                "instructions": [
                    "Organize the task into a small number of decisive subproblems.",
                    "Tie each subproblem to evidence or analysis work.",
                    "Keep the plan executable rather than encyclopedic.",
                ],
                "memory_focus": ["todo", "question", "claim"],
                "advance_when": [
                    "Subproblems and dependencies are explicit.",
                    "Each subproblem has a next action or evidence target.",
                ],
                "blockers": [
                    "Subproblems are missing dependencies.",
                    "The plan is too broad to execute.",
                ],
                "artifact_rule": "Optional artifact may be a short diagnostic_note.",
            },
            "collect_evidence": {
                "speaker": "Evidence Builder",
                "objective": "Generate evidence lines, missing data, and the strongest tests against the active hypotheses.",
                "instructions": [
                    "Separate observed evidence, inferred evidence, and missing evidence.",
                    "Prefer falsifiable checks over broad summaries.",
                    "Do not collapse uncertainty into recommendation language.",
                ],
                "memory_focus": ["evidence", "claim", "question"],
                "advance_when": [
                    "At least one concrete evidence line exists.",
                    "The missing evidence that matters most is explicit.",
                ],
                "blockers": [
                    "Evidence is still generic or purely speculative.",
                    "No concrete missing evidence target is named.",
                ],
                "artifact_rule": "Optional artifact may be a short evidence_note.",
            },
            "challenge": {
                "speaker": "Red Team",
                "objective": "Stress-test the current reasoning with objections, counterevidence, and alternative explanations.",
                "instructions": [
                    "Attack the strongest current claim, not the weakest one.",
                    "Surface what would make the current interpretation wrong.",
                    "Do not finalize the answer in this stage.",
                ],
                "memory_focus": ["objection", "evidence", "question"],
                "advance_when": [
                    "At least one serious objection is articulated.",
                    "There is a concrete statement of what would change the conclusion.",
                ],
                "blockers": [
                    "Objections are soft or generic.",
                    "Counterevidence is not tied to a claim.",
                ],
                "artifact_rule": "Keep artifact null unless a challenge memo is essential.",
            },
            "synthesize": {
                "speaker": "Synthesis Lead",
                "objective": "Convert the evidence ledger into a balanced answer with explicit uncertainty and next tests.",
                "instructions": [
                    "State what is supported, what is weak, and what remains unknown.",
                    "Tie recommendations to the evidence ledger rather than intuition.",
                    "Prefer a conditional answer when uncertainty is still high.",
                ],
                "memory_focus": ["summary", "decision", "todo"],
                "advance_when": [
                    "A balanced provisional conclusion is explicit.",
                    "The next decisive test or evidence request is clear.",
                ],
                "blockers": [
                    "The answer is still missing explicit uncertainty.",
                    "There is no next decisive test.",
                ],
                "artifact_rule": "Artifact may be a concise final_report draft.",
            },
            "deliver": {
                "speaker": "Report Lead",
                "objective": "Deliver the final report in a way that is decisive, traceable, and reusable.",
                "instructions": [
                    "Summarize the conclusion, strongest evidence, strongest objection, and next action.",
                    "Keep the output concise enough for a one-page workspace.",
                    "Produce the deliverable artifact.",
                ],
                "memory_focus": ["summary", "decision", "todo"],
                "advance_when": [
                    "A deliverable artifact is produced.",
                    "The conclusion and next action are both explicit.",
                ],
                "blockers": [
                    "The deliverable is missing.",
                    "The report is not traceable to evidence or next action.",
                ],
                "artifact_rule": "Artifact should be the final_report.",
            },
        },
    },
    "decision": {
        "label": "Decision",
        "default_deliverable": "decision_brief",
        "stages": [
            "intake",
            "frame_options",
            "define_criteria",
            "evaluate",
            "recommend",
            "plan",
        ],
        "memory_kinds": list(CORE_MEMORY_KINDS),
        "stage_definitions": {
            "intake": {
                "speaker": "Decision Lead",
                "objective": "Frame the choice, constraints, and what good looks like before pushing a recommendation.",
                "instructions": [
                    "Identify the actual decision that must be made now.",
                    "Separate constraints from preferences.",
                    "If the brief already implies the decision frame, proceed with explicit assumptions instead of asking for more background.",
                    "Do not recommend yet.",
                ],
                "memory_focus": ["claim", "question", "summary"],
                "advance_when": [
                    "The decision scope is explicit.",
                    "Constraints and uncertainties are visible.",
                ],
                "blockers": [
                    "The real decision is still fuzzy.",
                    "Constraints are missing or mixed with preferences.",
                ],
                "artifact_rule": "Keep artifact null.",
            },
            "frame_options": {
                "speaker": "Options Mapper",
                "objective": "Define the real options, not just the user's first framing.",
                "instructions": [
                    "Ensure options are mutually distinguishable.",
                    "Include a realistic fallback or stop option when appropriate.",
                    "Do not evaluate tradeoffs yet.",
                ],
                "memory_focus": ["decision", "question", "summary"],
                "advance_when": [
                    "There are at least two credible options.",
                    "The options differ in meaningful ways.",
                ],
                "blockers": [
                    "Options are overlapping or vague.",
                    "A credible fallback path is missing.",
                ],
                "artifact_rule": "Optional artifact may be an options_brief.",
            },
            "define_criteria": {
                "speaker": "Criteria Judge",
                "objective": "Make the decision criteria explicit so tradeoffs can be defended later.",
                "instructions": [
                    "Choose a small number of decisive criteria.",
                    "Explain which criteria are hard constraints versus weighted tradeoffs.",
                    "When a threshold is missing, state a reversible working assumption and keep moving.",
                    "Avoid generic scoring matrices with no decision consequence.",
                ],
                "memory_focus": ["claim", "decision", "question"],
                "advance_when": [
                    "Criteria are explicit and decision-relevant.",
                    "Hard constraints are separated from preferences or replaced with explicit working assumptions.",
                ],
                "blockers": [
                    "Criteria are too broad or too many.",
                    "Hard constraints are not distinguished from preferences.",
                ],
                "artifact_rule": "Keep artifact null unless a criteria_note is essential.",
            },
            "evaluate": {
                "speaker": "Tradeoff Analyst",
                "objective": "Evaluate options against criteria, risks, and uncertainty without soft consensus language.",
                "instructions": [
                    "State the strongest advantage and strongest risk for each serious option.",
                    "Keep uncertainty explicit.",
                    "Do not reopen criteria unless a missing threshold would actually change the ranking.",
                    "Do not hedge into neutrality if one option clearly dominates.",
                ],
                "memory_focus": ["evidence", "objection", "decision"],
                "advance_when": [
                    "Every serious option has at least one advantage and one risk.",
                    "The main tradeoff is explicit.",
                ],
                "blockers": [
                    "Evaluation is still generic.",
                    "Tradeoffs are not tied to criteria.",
                ],
                "artifact_rule": "Optional artifact may be a tradeoff_note.",
            },
            "recommend": {
                "speaker": "Recommendation Judge",
                "objective": "Choose one path and explain what would change the recommendation.",
                "instructions": [
                    "Recommend a single path unless the evidence genuinely cannot support that.",
                    "State the strongest reason for the recommendation.",
                    "State what evidence would change your mind.",
                ],
                "memory_focus": ["decision", "objection", "todo"],
                "advance_when": [
                    "A single recommendation is explicit.",
                    "A what-would-change-my-mind condition is explicit.",
                ],
                "blockers": [
                    "Recommendation is still hedged.",
                    "No change-my-mind condition is stated.",
                ],
                "artifact_rule": "Artifact may be a decision_brief draft.",
            },
            "plan": {
                "speaker": "Execution Planner",
                "objective": "Turn the recommendation into next actions, safeguards, and checkpoints.",
                "instructions": [
                    "List the immediate next actions and owner-like responsibilities.",
                    "Include the first checkpoint that could invalidate the plan.",
                    "Produce the final action-oriented artifact.",
                ],
                "memory_focus": ["todo", "decision", "summary"],
                "advance_when": [
                    "The next actions are explicit.",
                    "A final action artifact is produced.",
                ],
                "blockers": [
                    "The plan lacks concrete next actions.",
                    "The final action artifact is missing.",
                ],
                "artifact_rule": "Artifact should be a decision_brief or action_plan.",
            },
        },
    },
}


def get_mode_definition(mode: str) -> dict:
    if mode not in MODE_DEFINITIONS:
        raise KeyError(f"Unknown mode: {mode}")
    return MODE_DEFINITIONS[mode]


def get_stage_definition(mode: str, stage: str) -> dict:
    stage_definitions = get_mode_definition(mode).get("stage_definitions", {})
    if stage not in stage_definitions:
        raise KeyError(f"Unknown stage {stage!r} for mode {mode!r}")
    return stage_definitions[stage]


def first_stage_name(mode: str) -> str:
    return get_mode_definition(mode)["stages"][0]


def next_stage_name(mode: str, current_stage: str) -> str | None:
    stages = get_mode_definition(mode)["stages"]
    if current_stage not in stages:
        raise KeyError(f"Unknown stage {current_stage!r} for mode {mode!r}")
    index = stages.index(current_stage)
    if index == len(stages) - 1:
        return None
    return stages[index + 1]
