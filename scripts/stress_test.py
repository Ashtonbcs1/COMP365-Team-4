"""Robustness (red-team) checks on hand-written edge cases. Writes results/cp3/stress_tests.json.
Run: python scripts/stress_test.py
"""
import json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from im import skills as S  # noqa: E402
from im import rank as R  # noqa: E402

POSTINGS = json.loads((ROOT / "data/postings.json").read_text())
T = json.loads((ROOT / "results/cp3/metrics.json").read_text())["tuned_on_development"]
PARAMS = {"semantic_threshold": T["semantic_threshold"], "hybrid_weight": T["hybrid_weight"]}
TEST_TOP = []
for r in json.loads((ROOT / "data/resumes.json").read_text()):
    if r["split"] == "test":
        TEST_TOP.append(R.rank(r["text"], POSTINGS, "hybrid", PARAMS, 1)[0]["score"])

CASES = {
    "negation": "Computer science student. No hands-on experience with Python, Java, or SQL yet; planning to learn them. "
                "Built a personal website with HTML and CSS.",
    "keyword_stuffing": "Python Java SQL REST API Docker Git AWS Linux unit testing OOP Node.js Python Java SQL Docker AWS.",
    "off_domain": "Nursing student. Completed clinical rotations in pediatrics and adult health. Certified in CPR and "
                  "basic life support. Volunteered at a community health fair taking blood pressure readings.",
    "typos": "Built a web app with Reactt and Javscript, styled it with CSS, and deployed a Pyhton back end.",
    "paraphrase_only": "Packaged the service into portable containers, wrote automated tests for each function, and "
                       "tracked code changes with branches and pull requests. Exposed HTTP endpoints for a campus app.",
}


def main():
    out = {"hybrid_top1_score_on_test_resumes": {"min": round(min(TEST_TOP), 3), "max": round(max(TEST_TOP), 3)}}
    for name, text in CASES.items():
        row = {"input": text,
               "skills_literal": sorted(S.extract_keywords(text, "literal")),
               "skills_aliases_negation": sorted(S.extract_keywords(text, "aliases", negation=True)),
               "skills_semantic": sorted(S.extract_semantic(text, PARAMS["semantic_threshold"])),
               "skills_semantic_at_0.55": sorted(S.extract_semantic(text, 0.55))}
        for m in ("keyword_literal", "keyword_alias", "sbert", "hybrid"):
            top = R.rank(text, POSTINGS, m, PARAMS, 3)
            row[m] = [(x["posting_id"], x["title"], round(x["score"], 3)) for x in top]
        out[name] = row
    (ROOT / "results/cp3/stress_tests.json").write_text(json.dumps(out, indent=1))
    for k, v in out.items():
        if k.startswith("hybrid_top1"):
            print(k, v)
            continue
        print(f"\n== {k}\n literal={v['skills_literal']}\n alias+neg={v['skills_aliases_negation']}\n "
              f"semantic={v['skills_semantic']} | @0.55={v['skills_semantic_at_0.55']}")
        for m in ("keyword_literal", "hybrid"):
            print(f" {m}: {v[m]}")


if __name__ == "__main__":
    main()
