"""Run every prompting strategy on every pair and save the JSON answers.

    python src/run_prompts.py              # calls the model
    python src/run_prompts.py --dry-run    # only writes the prompts to prompts/
"""
import argparse
import json
import os
import re
from pathlib import Path

from fetch_abstracts import load_pairs
from prompts import CONFLICT_TYPES, STRATEGIES, SYSTEM, build_prompt

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs"
PROMPTS = ROOT / "prompts"


def call_groq(prompt: str, model: str) -> str:
    """Groq's OpenAI-compatible endpoint. Reads GROQ_API_KEY (never hard-code it)."""
    import urllib.request

    body = json.dumps({
        "model": model,
        "temperature": 0,
        "max_tokens": 1500,
        "messages": [
            {"role": "system", "content": SYSTEM},
            {"role": "user", "content": prompt},
        ],
    }).encode()
    req = urllib.request.Request(
        "https://api.groq.com/openai/v1/chat/completions",
        data=body,
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {os.environ['GROQ_API_KEY']}",
            "User-Agent": "assignment1-prompting/1.0",
        },
    )
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.loads(r.read())["choices"][0]["message"]["content"] or ""


def call_anthropic(prompt: str, model: str) -> str:
    import anthropic

    client = anthropic.Anthropic()  # reads ANTHROPIC_API_KEY
    resp = client.messages.create(
        model=model,
        max_tokens=1500,
        temperature=0,
        system=SYSTEM,
        messages=[{"role": "user", "content": prompt}],
    )
    return "".join(b.text for b in resp.content if b.type == "text")


def call_llm(prompt: str, model: str) -> str:
    if os.environ.get("GROQ_API_KEY"):
        return call_groq(prompt, model)
    return call_anthropic(prompt, model)


def parse_json(raw: str):
    start, end = raw.find("{"), raw.rfind("}")
    if start == -1 or end == -1:
        return None
    try:
        return json.loads(raw[start : end + 1])
    except json.JSONDecodeError:
        return None


def checks(obj) -> dict:
    """Format checks only; whether the answer is *right* is judged in evaluate.py."""
    if obj is None:
        return {"valid_json": False}
    expl = str(obj.get("explanation", ""))
    n_sent = len([s for s in re.split(r"(?<=[.!?])\s+", expl.strip()) if s])
    return {
        "valid_json": True,
        "has_keys": all(k in obj for k in ("conflicting_claim", "conflict_type", "explanation")),
        "valid_type": obj.get("conflict_type") in CONFLICT_TYPES,
        "explanation_sentences": n_sent,
        "sentences_ok": 2 <= n_sent <= 4,
    }


def main():
    ap = argparse.ArgumentParser()
    default_model = "openai/gpt-oss-120b" if os.environ.get("GROQ_API_KEY") else "claude-sonnet-5-5"
    ap.add_argument("--model", default=os.environ.get("MODEL", default_model))
    ap.add_argument("--strategies", nargs="+", default=STRATEGIES)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    OUT.mkdir(exist_ok=True)
    PROMPTS.mkdir(exist_ok=True)

    for pair in load_pairs():
        pid = pair["gold"]["pair_id"]
        for strat in args.strategies:
            prompt = build_prompt(strat, pair["text_a"], pair["text_b"])
            (PROMPTS / f"{pid}__{strat}.txt").write_text(prompt, encoding="utf-8")
            if args.dry_run:
                print(f"[dry-run] {pid} / {strat}: prompt saved ({len(prompt)} chars)")
                continue
            raw = call_llm(prompt, args.model)
            obj = parse_json(raw)
            record = {
                "pair_id": pid,
                "strategy": strat,
                "model": args.model,
                "answer": obj,
                "format_checks": checks(obj),
                "raw": raw,
            }
            (OUT / f"{pid}__{strat}.json").write_text(
                json.dumps(record, indent=2, ensure_ascii=False), encoding="utf-8"
            )
            print(f"{pid} / {strat}: {record['format_checks']}")


if __name__ == "__main__":
    main()
