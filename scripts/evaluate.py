"""Evaluate skill extraction and posting ranking.

  python scripts/evaluate.py --stage cp2   # methods available at Checkpoint 2
  python scripts/evaluate.py --stage cp3   # adds JobBERT, tuned hybrid, bootstrap CIs, error list

Tuning (semantic threshold, hybrid weight) uses development resumes only; all reported numbers are on the
24 held-out test resumes unless a file says "dev".
"""
import argparse, csv, json, math, platform, random, sys, time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from im import skills as S  # noqa: E402
from im import rank as R  # noqa: E402

RESUMES = json.loads((ROOT / "data/resumes.json").read_text())
POSTINGS = json.loads((ROOT / "data/postings.json").read_text())
REL = json.loads((ROOT / "data/relevance.json").read_text())
DEV = [r for r in RESUMES if r["split"] == "development"]
TEST = [r for r in RESUMES if r["split"] == "test"]


# ---------------- skill extraction ----------------
def extract(r, how, thr=None, cache={}):
    key = (r["id"], how, thr)
    if key not in cache:
        if how == "literal":
            cache[key] = set(S.extract_keywords(r["text"], "literal"))
        elif how == "aliases":
            cache[key] = set(S.extract_keywords(r["text"], "aliases"))
        elif how == "aliases+negation":
            cache[key] = set(S.extract_keywords(r["text"], "aliases", negation=True))
        elif how == "semantic":
            cache[key] = set(S.extract_semantic(r["text"], thr))
    return cache[key]


def prf(records, how, thr=None):
    tp = fp = fn = neg_fp = 0
    form_hit, form_all = {}, {}
    for r in records:
        pred, gold = extract(r, how, thr), set(r["expected_skills"])
        tp += len(pred & gold); fp += len(pred - gold); fn += len(gold - pred)
        neg_fp += len(pred & set(r["negated_skills"]))
        # Each gold skill is classed by its EASIEST mention: literal > alias > paraphrase-only.
        for k in gold:
            forms = {m["form"] for m in r["mentions"] if m["skill"] == k}
            c = "literal" if "literal" in forms else ("alias" if "alias" in forms else "paraphrase_only")
            form_all[c] = form_all.get(c, 0) + 1
            form_hit[c] = form_hit.get(c, 0) + (k in pred)
    p = tp / (tp + fp) if tp + fp else 0.0
    rc = tp / (tp + fn) if tp + fn else 0.0
    f = 2 * p * rc / (p + rc) if p + rc else 0.0
    return {"tp": tp, "fp": fp, "fn": fn, "precision": p, "recall": rc, "f1": f, "negated_skill_false_positives": neg_fp,
            "recall_by_form": {k: form_hit[k] / form_all[k] for k in sorted(form_all)}, "skills_by_form": form_all}


def tune_threshold():
    grid = [round(0.40 + 0.02 * i, 2) for i in range(21)]  # 0.40 ... 0.80
    scores = {t: prf(DEV, "semantic", t)["f1"] for t in grid}
    best = max(grid, key=lambda t: (round(scores[t], 4), -t))  # most permissive threshold among ties
    return best, scores


# ---------------- ranking ----------------
def ranking_metrics(resume, ranked):
    g = REL[resume["id"]]
    top = [g[x["posting_id"]] for x in ranked[:3]]
    dcg = sum((2 ** v - 1) / math.log2(i + 2) for i, v in enumerate(top))
    ideal = sorted(g.values(), reverse=True)[:3]
    idcg = sum((2 ** v - 1) / math.log2(i + 2) for i, v in enumerate(ideal))
    return {"p_at_3": sum(v >= 2 for v in top) / 3, "ndcg_at_3": dcg / idcg, "target_hit_at_1": float(top[0] == 3)}


def run_method(records, method, params):
    out = []
    for r in records:
        ranked = R.rank(r["text"], POSTINGS, method, params)
        out.append({"id": r["id"], **ranking_metrics(r, ranked), "top3": [x["posting_id"] for x in ranked[:3]]})
    return out


def mean(rows, k):
    return sum(x[k] for x in rows) / len(rows)


def bootstrap_ci(rows, k, n=2000, seed=365):
    rng = random.Random(seed)
    vals = [x[k] for x in rows]
    ms = sorted(sum(rng.choice(vals) for _ in vals) / len(vals) for _ in range(n))
    return [ms[int(0.025 * n)], ms[int(0.975 * n) - 1]]


def paired_diff(a_rows, b_rows, n=2000, seed=365):
    """Mean nDCG@3 difference (a - b) over the same resumes, with a paired bootstrap 95% CI."""
    rng = random.Random(seed)
    d = [x["ndcg_at_3"] - y["ndcg_at_3"] for x, y in zip(a_rows, b_rows)]
    ms = sorted(sum(rng.choice(d) for _ in d) / len(d) for _ in range(n))
    return {"mean": sum(d) / len(d), "ci95": [ms[int(0.025 * n)], ms[int(0.975 * n) - 1]],
            "wins": sum(v > 1e-9 for v in d), "ties": sum(abs(v) <= 1e-9 for v in d), "losses": sum(v < -1e-9 for v in d)}


def by_domain(rows):
    dom = {r["id"]: r["domain"] for r in RESUMES}
    out = {}
    for x in rows:
        out.setdefault(dom[x["id"]], []).append(x["ndcg_at_3"])
    return {k: round(sum(v) / len(v), 3) for k, v in out.items()}


def errors(rows):
    """Test resumes where the hybrid's top result is not the student's target sub-role."""
    info = {r["id"]: r for r in RESUMES}
    post = {p["id"]: p for p in POSTINGS}
    out = []
    for x in rows:
        if x["target_hit_at_1"] < 1 or x["p_at_3"] < 1:
            r = info[x["id"]]
            out.append({"resume": x["id"], "target": r["target_subrole"], "secondary_domain": r["secondary_domain"],
                        "top3": [(p, post[p]["subrole"], REL[x["id"]][p]) for p in x["top3"]]})
    return out


def tune_hybrid(thr):
    grid = [round(0.1 * i, 1) for i in range(11)]
    scores = {w: mean(run_method(DEV, "hybrid", {"semantic_threshold": thr, "hybrid_weight": w}), "ndcg_at_3") for w in grid}
    best = max(grid, key=lambda w: (scores[w], -abs(w - 0.5)))
    return best, scores


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", choices=["cp2", "cp3"], default="cp3")
    a = ap.parse_args()
    out = ROOT / "results" / a.stage
    out.mkdir(parents=True, exist_ok=True)
    t0 = time.time()

    thr, thr_scores = tune_threshold()
    extraction = {how: prf(TEST, how, thr if how == "semantic" else None)
                  for how in ["literal", "aliases", "aliases+negation", "semantic"]}

    methods = ["keyword_literal", "keyword_alias", "tfidf", "sbert"]
    params = {"semantic_threshold": thr, "hybrid_weight": 0.5}
    hybrid_scores = None
    if a.stage == "cp3":
        w, hybrid_scores = tune_hybrid(thr)
        params["hybrid_weight"] = w
        methods += ["jobbert", "hybrid", "hybrid_no_semantic_skills"]

    per_resume, ranking = {}, {}
    for m in methods:
        rows = run_method(TEST, m, params)
        per_resume[m] = rows
        ranking[m] = {k: mean(rows, k) for k in ["p_at_3", "ndcg_at_3", "target_hit_at_1"]}
        if a.stage == "cp3":
            ranking[m]["ndcg_at_3_95ci"] = bootstrap_ci(rows, "ndcg_at_3")
            ranking[m]["p_at_3_95ci"] = bootstrap_ci(rows, "p_at_3")

    extra = {}
    if a.stage == "cp3":
        extra["paired_bootstrap_ndcg_diff"] = {
            f"hybrid_minus_{b}": paired_diff(per_resume["hybrid"], per_resume[b]) for b in methods if b != "hybrid"}
        extra["ndcg_by_domain"] = {m: by_domain(per_resume[m]) for m in methods}
        extra["hybrid_errors"] = errors(per_resume["hybrid"])
        extra["semantic_threshold_sensitivity_test"] = {
            str(t): {k: round(v, 3) for k, v in prf(TEST, "semantic", t).items() if k in ("precision", "recall", "f1")}
                    | {"paraphrase_only_recall": round(prf(TEST, "semantic", t)["recall_by_form"]["paraphrase_only"], 3)}
            for t in (0.50, 0.55, 0.60, thr)}

    result = {
        "stage": a.stage,
        "dataset": {"resumes": len(RESUMES), "development": len(DEV), "test": len(TEST), "postings": len(POSTINGS),
                    "vocabulary_skills": len(S.vocab())},
        "tuned_on_development": {"semantic_threshold": thr, "semantic_threshold_dev_f1": thr_scores,
                                 "hybrid_weight": params["hybrid_weight"] if a.stage == "cp3" else None,
                                 "hybrid_weight_dev_ndcg": hybrid_scores},
        "skill_extraction_test": extraction,
        "ranking_test": ranking,
        **extra,
        "environment": {"python": platform.python_version(), "sbert_model": S.MODEL_NAME,
                        "jobbert_model": R.JOBBERT if a.stage == "cp3" else None, "runtime_seconds": round(time.time() - t0, 1)},
        "caveat": "Synthetic resumes/postings written by one generator; relevance from a target-role rubric, not human raters. "
                  "Test resumes use separate sentence pools and paraphrases from development resumes.",
    }
    (out / "metrics.json").write_text(json.dumps(result, indent=1))
    with open(out / "per_resume.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["method", "resume_id", "p_at_3", "ndcg_at_3", "target_hit_at_1", "top3"])
        for m, rows in per_resume.items():
            for x in rows:
                w.writerow([m, x["id"], f"{x['p_at_3']:.3f}", f"{x['ndcg_at_3']:.3f}", int(x["target_hit_at_1"]), " ".join(x["top3"])])
    print(json.dumps({"threshold": thr, "hybrid_weight": params["hybrid_weight"],
                      "extraction_f1": {k: round(v["f1"], 3) for k, v in extraction.items()},
                      "recall_by_form": {k: {f: round(x, 2) for f, x in v["recall_by_form"].items()} for k, v in extraction.items()},
                      "neg_fp": {k: v["negated_skill_false_positives"] for k, v in extraction.items()},
                      "ranking": {m: {k: (round(v, 3) if isinstance(v, float) else [round(c, 3) for c in v]) for k, v in r.items()} for m, r in ranking.items()},
                      "seconds": result["environment"]["runtime_seconds"]}, indent=1))


if __name__ == "__main__":
    main()
