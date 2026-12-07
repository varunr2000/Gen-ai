"""Prompt templates for the three strategies.

The paper text is injected in exactly the same way for every strategy, so any
difference in the results comes from the prompt wording and not from the input.
"""

CONFLICT_TYPES = {
    "contradictory_results": "The studies report opposing findings for the same question.",
    "methodological_disagreement": "Differences in methods, data, or experimental setups lead to different conclusions.",
    "replication_failure": "A later study cannot reproduce a result reported by an earlier study.",
    "definition_scope_mismatch": "The apparent conflict may come from different definitions, populations, or conditions.",
    "effect_size_disagreement": "Both studies find an effect in the same direction but estimate very different magnitudes.",
    "outdated_information": "A claim from an earlier paper is challenged by more recent evidence.",
}

SYSTEM = (
    "You are a careful research assistant. You read short excerpts from two scientific "
    "papers and work out where they disagree. You only use the text you are given."
)

_TYPE_LIST = "\n".join(f"- {k}: {v}" for k, v in CONFLICT_TYPES.items())

_TASK = f"""Below is text from two papers, Paper A and Paper B. They study the same research question but do not reach the same conclusion.

Return ONLY a JSON object (no markdown, no extra text) with these keys:
- "conflicting_claim": the main claim on which the papers disagree (one sentence)
- "conflict_type": exactly one of the labels below
- "explanation": two to four sentences explaining the disagreement

Conflict types:
{_TYPE_LIST}"""

# Invented example (not one of the three assignment pairs) so it cannot leak any answer.
_EXAMPLE = """Here is a worked example.

[PAPER A]
We propose FastNet, a pruning method that removes 40% of weights from image classifiers and improves accuracy on ImageNet by 2 points over the dense baseline.

[PAPER B]
We re-run pruning methods against dense baselines trained for the same number of steps with tuned learning rates. Under this setup FastNet gives no accuracy gain over the dense model.

Output:
{"conflicting_claim": "Whether FastNet pruning improves ImageNet accuracy over a dense baseline.", "conflict_type": "replication_failure", "explanation": "Paper A reports a 2-point gain from pruning. Paper B repeats the comparison with a better-tuned dense baseline and finds no gain. The likely cause is that the original baseline was under-trained, so the improvement could not be reproduced."}

Now do the same for the real papers."""

_STRUCTURED = """Work through the comparison before you decide. Return ONE JSON object that has an "analysis" object first and the three final keys after it.

"analysis" must contain:
- "question_a" and "question_b": the question each paper asks
- "claim_a" and "claim_b": each paper's main finding, using only the given text
- "evidence_a" and "evidence_b": what each paper says supports its finding
- "setup_differences": differences in method, data, metric, definition or scope that could explain the gap (or "none visible in the text")

Then fill "conflicting_claim", "conflict_type" and "explanation" so they follow from your analysis."""


def _papers(text_a: str, text_b: str) -> str:
    return f"[PAPER A]\n{text_a.strip()}\n\n[PAPER B]\n{text_b.strip()}"


def build_prompt(strategy: str, text_a: str, text_b: str) -> str:
    papers = _papers(text_a, text_b)
    if strategy == "zero_shot":
        return f"{_TASK}\n\n{papers}"
    if strategy == "one_shot":
        return f"{_TASK}\n\n{_EXAMPLE}\n\n{papers}"
    if strategy == "structured":
        return f"{_TASK}\n\n{_STRUCTURED}\n\n{papers}"
    raise ValueError(f"unknown strategy: {strategy}")


STRATEGIES = ["zero_shot", "one_shot", "structured"]
