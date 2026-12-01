"""Synthetic-set results for methods added after Checkpoint 3 (currently hybrid_title).

  python scripts/evaluate_synthetic_extra.py      # writes results/synthetic_extra/metrics.json (about 1 minute)

Same 24 synthetic test resumes, 36 synthetic postings, relevance labels, metrics, and bootstrap settings as
scripts/evaluate.py (its functions are reused), so the numbers sit beside results/cp3/metrics.json, which is
left unchanged as the Checkpoint 3 record.
"""
import json, sys, time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
import evaluate as E  # noqa: E402
from matcher import tuned_params  # noqa: E402

METHODS = ["hybrid_title"]


def main():
    t0 = time.time()
    params = tuned_params()
    ranking = {}
    for m in METHODS:
        rows = E.run_method(E.TEST, m, params)
        ranking[m] = {k: E.mean(rows, k) for k in ("p_at_3", "ndcg_at_3", "target_hit_at_1")}
        ranking[m]["ndcg_at_3_95ci"] = E.bootstrap_ci(rows, "ndcg_at_3")
        ranking[m]["p_at_3_95ci"] = E.bootstrap_ci(rows, "p_at_3")
        print(m, {k: (round(v, 3) if isinstance(v, float) else [round(c, 3) for c in v]) for k, v in ranking[m].items()})
    out = ROOT / "results/synthetic_extra"
    out.mkdir(parents=True, exist_ok=True)
    (out / "metrics.json").write_text(json.dumps({
        "dataset": {"test_resumes": len(E.TEST), "postings": len(E.POSTINGS)},
        "params": params, "ranking_test": ranking, "runtime_seconds": round(time.time() - t0, 1),
        "note": "Same protocol as results/cp3/metrics.json (scripts/evaluate.py); methods added after Checkpoint 3."},
        indent=1))
    print(f"wrote {out.relative_to(ROOT)}/metrics.json")


if __name__ == "__main__":
    main()
