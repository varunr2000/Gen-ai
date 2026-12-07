"""Build the results table.

Conflict type is compared automatically with the gold label. Conflicting-claim
correctness and explanation quality are judged by hand: the script creates
results/manual_scores.csv with blank columns. Fill them in (claim_correct = 1/0,
explanation_score = 1-5), run this script again, and results/results.md is the
table for the report.
"""
import csv
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GOLD, OUT, RES = ROOT / "gold", ROOT / "outputs", ROOT / "results"
MANUAL = RES / "manual_scores.csv"


def tokens(s: str) -> set:
    return {w for w in re.findall(r"[a-z]{4,}", s.lower())}


def overlap_hint(a: str, b: str) -> float:
    """Rough word overlap between predicted and gold claim. A hint to speed up
    manual checking, NOT a score."""
    ta, tb = tokens(a), tokens(b)
    return round(len(ta & tb) / len(ta | tb), 2) if ta | tb else 0.0


def main():
    RES.mkdir(exist_ok=True)
    gold = {}
    for f in GOLD.glob("*.json"):
        g = json.loads(f.read_text(encoding="utf-8"))
        gold[g["pair_id"]] = g

    manual = {}
    if MANUAL.exists():
        with open(MANUAL, newline="", encoding="utf-8") as fh:
            for r in csv.DictReader(fh):
                manual[(r["pair_id"], r["strategy"])] = r

    rows = []
    for f in sorted(OUT.glob("*.json")):
        rec = json.loads(f.read_text(encoding="utf-8"))
        g = gold[rec["pair_id"]]
        ans = rec["answer"] or {}
        m = manual.get((rec["pair_id"], rec["strategy"]), {})
        rows.append({
            "pair_id": rec["pair_id"],
            "strategy": rec["strategy"],
            "gold_type": g["conflict_type"],
            "pred_type": ans.get("conflict_type", ""),
            "type_correct": int(ans.get("conflict_type") == g["conflict_type"]),
            "claim_overlap_hint": overlap_hint(ans.get("conflicting_claim", ""), g["conflicting_claim"]),
            "claim_correct": m.get("claim_correct", ""),
            "explanation_score": m.get("explanation_score", ""),
            "pred_claim": ans.get("conflicting_claim", ""),
        })

    if not MANUAL.exists():
        with open(MANUAL, "w", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh)
            w.writerow(["pair_id", "strategy", "claim_correct", "explanation_score", "notes"])
            for r in rows:
                w.writerow([r["pair_id"], r["strategy"], "", "", ""])
        print(f"Created {MANUAL}. Fill in claim_correct (1/0) and explanation_score (1-5), then re-run.")

    with open(RES / "results.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    lines = ["| Pair | Strategy | Type correct | Claim correct | Expl. (1-5) |", "|---|---|---|---|---|"]
    for r in rows:
        tc = "yes" if r["type_correct"] else f"no ({r['pred_type']})"
        lines.append(f"| {r['pair_id']} | {r['strategy']} | {tc} | {r['claim_correct'] or '-'} | {r['explanation_score'] or '-'} |")
    (RES / "results.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
