"""Evaluate ranking on REAL internship postings (data/real) with the 24 synthetic test resumes.

  python scripts/evaluate_real.py            # writes results/real/metrics.json and per_resume.csv
  python scripts/evaluate_real.py --out DIR  # write somewhere else (for before/after comparisons)

Relevance uses the same rubric as the synthetic set (scripts/generate_data.py grade()), applied to the
field/sub-role label of each real posting in data/real/labels.csv:
  3 = posting is the resume's target sub-role, 2 = same field, 1 = adjacent or secondary field, 0 = other.
Labels are drafts until a team member fills in confirmed_by. Nothing here is tuned: the semantic threshold and
hybrid weight are the development-tuned values from results/cp3/metrics.json.

hybrid_title's weights were tuned on development resumes against these same 34 postings, so its numbers here
are optimistic; the company-split results in results/real/experiments.json (variant L) are the fair comparison.

Posting variants:
  raw    the ad as published (plain text)
  mask   company name replaced with "the company"           (im/postings.py mask_company)
  trim   benefits / pay / equal-opportunity / legal text removed (im/postings.py trim_boilerplate)
  clean  trim + mask (what the app does with pasted postings)
"""
import argparse, csv, itertools, json, math, statistics, sys, time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
from im import rank as R  # noqa: E402
from im import skills as S  # noqa: E402
from im.postings import mask_company, trim_boilerplate, clean_posting  # noqa: E402
from generate_data import grade  # noqa: E402  (the rubric used for the synthetic relevance labels)
from evaluate import bootstrap_ci, paired_diff  # noqa: E402

RESUMES = [r for r in json.loads((ROOT / "data/resumes.json").read_text()) if r["split"] == "test"]
SYNTH = json.loads((ROOT / "data/postings.json").read_text())
LABELS = {row["id"]: row for row in csv.DictReader(open(ROOT / "data/real/labels.csv", encoding="utf-8"))}
REAL = [{**p, "domain": LABELS[p["id"]]["domain"], "subrole": LABELS[p["id"]]["subrole"]}
        for p in json.loads((ROOT / "data/real/postings.json").read_text(encoding="utf-8"))]
T = json.loads((ROOT / "results/cp3/metrics.json").read_text())["tuned_on_development"]
PARAMS = {"semantic_threshold": T["semantic_threshold"], "hybrid_weight": T["hybrid_weight"]}
METHODS = ["keyword_literal", "keyword_alias", "tfidf", "sbert", "jobbert", "hybrid", "hybrid_no_semantic_skills", "hybrid_title"]
VARIANTS = {"raw": lambda p: p["text"], "mask": lambda p: mask_company(p["text"], p["company"]),
            "trim": lambda p: trim_boilerplate(p["text"], p["company"]),
            "clean": lambda p: clean_posting(p["text"], p["company"])}
# Off-domain resume from scripts/stress_test.py, used to check the app's weak-match cutoff on real postings.
OFF_DOMAIN = ("Nursing student. Completed clinical rotations in pediatrics and adult health. Certified in CPR and "
              "basic life support. Volunteered at a community health fair taking blood pressure readings.")


def metrics(grades, ranked):
    top = [grades[x["posting_id"]] for x in ranked[:3]]
    dcg = sum((2 ** v - 1) / math.log2(i + 2) for i, v in enumerate(top))
    ideal = sorted(grades.values(), reverse=True)[:3]
    idcg = sum((2 ** v - 1) / math.log2(i + 2) for i, v in enumerate(ideal))
    return {"p_at_3": sum(v >= 2 for v in top) / 3, "ndcg_at_3": dcg / idcg, "target_hit_at_1": float(top[0] == 3)}


def run(postings, method):
    rows = []
    for r in RESUMES:
        grades = {p["id"]: grade(r, p) for p in postings}
        ranked = R.rank(r["text"], postings, method, PARAMS)
        rows.append({"id": r["id"], "target": r["target_subrole"], **metrics(grades, ranked),
                     "top1_score": ranked[0]["score"], "top3": [x["posting_id"] for x in ranked[:3]]})
    return rows


def summary(rows):
    out = {k: round(statistics.mean(x[k] for x in rows), 3) for k in ("p_at_3", "ndcg_at_3", "target_hit_at_1")}
    out["ndcg_at_3_95ci"] = [round(v, 3) for v in bootstrap_ci(rows, "ndcg_at_3")]
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, default=ROOT / "results/real")
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    posts = {v: [{**p, "text": f(p)} for p in REAL] for v, f in VARIANTS.items()}

    per, ranking = {}, {}
    for v in ("raw", "clean"):
        for m in METHODS:
            per[(m, v)] = run(posts[v], m)
            ranking.setdefault(m, {})[v] = summary(per[(m, v)])
            print(f"{m:27s} {v:5s} {ranking[m][v]}")
    for v in ("mask", "trim"):
        per[("hybrid", v)] = run(posts[v], "hybrid")
        ranking["hybrid"][v] = summary(per[("hybrid", v)])
        print(f"{'hybrid':27s} {v:5s} {ranking['hybrid'][v]}")

    diffs = {"hybrid_clean_minus_hybrid_raw": paired_diff(per[("hybrid", "clean")], per[("hybrid", "raw")]),
             "hybrid_trim_minus_hybrid_raw": paired_diff(per[("hybrid", "trim")], per[("hybrid", "raw")]),
             "hybrid_mask_minus_hybrid_raw": paired_diff(per[("hybrid", "mask")], per[("hybrid", "raw")])}
    for b in METHODS:
        if b != "hybrid":
            diffs[f"hybrid_minus_{b}_clean"] = paired_diff(per[("hybrid", "clean")], per[(b, "clean")])

    # Weak-match cutoff check (app shows a warning when the top score is below its cutoff).
    calib = {}
    for m, v in itertools.product(("hybrid", "hybrid_title"), ("raw", "clean")):
        tops = sorted(x["top1_score"] for x in per[(m, v)])
        off = R.rank(OFF_DOMAIN, posts[v], m, PARAMS, 1)[0]["score"]
        calib[f"{m}_{v}"] = {"test_resume_top1_min": round(tops[0], 3), "test_resume_top1_median": round(statistics.median(tops), 3),
                    "test_resume_top1_max": round(tops[-1], 3), "off_domain_top1": round(off, 3),
                    "test_resumes_below_0.50": sum(t < 0.50 for t in tops)}

    # Sample + mine: where does the best target-sub-role real posting land among 36 synthetic + 34 real?
    mixed = SYNTH + posts["clean"]
    ranks = []
    for r in RESUMES:
        ids = [x["posting_id"] for x in R.rank(r["text"], mixed, "hybrid", PARAMS)]
        best = [i + 1 for i, pid in enumerate(ids) if pid.startswith("X")
                and next(p for p in REAL if p["id"] == pid)["subrole"] == r["target_subrole"]]
        ranks.append(best[0])
    mixed_pool = {"rank_of_best_target_real_posting": {"median": statistics.median(ranks), "min": min(ranks),
                                                       "max": max(ranks), "share_in_top3": round(sum(k <= 3 for k in ranks) / len(ranks), 3)},
                  "note": "3 synthetic target-sub-role postings exist in the pool, so rank 4 means only those beat it."}

    skills = {p["id"]: sorted(S.extract_keywords(p["text"], "aliases")) for p in posts["clean"]}
    result = {
        "dataset": {"real_postings": len(REAL), "test_resumes": len(RESUMES),
                    "postings_per_subrole": {s: sum(p["subrole"] == s for p in REAL) for s in sorted({p["subrole"] for p in REAL})},
                    "labels_confirmed": sum(bool(r["confirmed_by"].strip()) for r in LABELS.values()),
                    "retrieved": sorted({p["retrieved"] for p in REAL}),
                    "words_raw_median": statistics.median(len(p["text"].split()) for p in posts["raw"]),
                    "words_clean_median": statistics.median(len(p["text"].split()) for p in posts["clean"]),
                    "postings_with_no_recognized_skills": [pid for pid, k in skills.items() if not k]},
        "params_from_cp3_development": PARAMS,
        "ranking": ranking,
        "paired_bootstrap_ndcg_diff": diffs,
        "weak_match_calibration": calib,
        "sample_plus_mine_pool": mixed_pool,
        "posting_skills_clean": skills,
        "caveat": "Real postings, synthetic resumes. Relevance comes from the field/sub-role rubric applied to draft "
                  "posting labels, not from human judgments of each resume-posting pair. Small sample: 34 postings, "
                  "1 SOC posting.",
        "runtime_seconds": round(time.time() - t0, 1),
    }
    (a.out / "metrics.json").write_text(json.dumps(result, indent=1))
    with open(a.out / "per_resume.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["method", "variant", "resume_id", "target", "p_at_3", "ndcg_at_3", "target_hit_at_1", "top1_score", "top3"])
        for (m, v), rows in per.items():
            for x in rows:
                w.writerow([m, v, x["id"], x["target"], f"{x['p_at_3']:.3f}", f"{x['ndcg_at_3']:.3f}",
                            int(x["target_hit_at_1"]), f"{x['top1_score']:.3f}", " ".join(x["top3"])])
    print(json.dumps({k: result[k] for k in ("paired_bootstrap_ndcg_diff", "weak_match_calibration", "sample_plus_mine_pool")}, indent=1))
    print(f"{result['runtime_seconds']} s")


if __name__ == "__main__":
    main()
