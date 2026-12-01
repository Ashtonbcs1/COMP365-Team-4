"""Accuracy experiments on the real postings, with tuning and testing kept apart.

  python scripts/experiments_real.py                  # writes results/real/experiments.json (about 10 minutes)
  python scripts/experiments_real.py --no-objective   # same with every resume's "Objective:" line removed
                                                      # -> results/real/experiments_no_objective.json

Protocol (no test data is used for tuning):
  * Real postings are split BY COMPANY into two folds, so the same employer's wording never appears on both sides.
  * Blend weights are tuned on the 36 DEVELOPMENT resumes ranking fold-1 postings, then scored on the 24 TEST
    resumes ranking fold-2 postings; then the folds swap. Each test resume is scored twice (once per fold),
    giving 48 nDCG@3 values per variant.
  * Relevance: the same rubric as everywhere else (scripts/generate_data.py grade()) on data/real/labels.csv.
  * Posting text is cleaned first (im/postings.py clean_posting), as the app does.

Features (one value per resume-posting pair):
  cov        skill coverage, posting skills read from the whole ad        (current hybrid)
  cov_sec    skill coverage, posting skills read from requirement sections only (im/postings.py requirement_text)
  sbert      Sentence-BERT cosine, mean of clause embeddings, whole ad    (current hybrid)
  sbert_sec  same, requirement sections only
  maxsim     each resume clause matched to its closest ad clause (requirement sections), averaged
  title_jb   JobBERT-v2 cosine between posting title and the resume headline (im/rank.py resume_headline:
             objective/summary and education lines)
  title_sb   Sentence-BERT cosine between posting title and the resume headline
  tfidf      TF-IDF cosine (fit on the fold's postings, requirement sections)
  ce         cross-encoder/ms-marco-MiniLM-L6-v2 relevance score (resume vs requirement sections), pretrained
Blends use per-resume min-max normalized features and weights on a 0.1 grid that sum to 1, except "(raw)"
variants, which blend unscaled features so the score keeps an absolute meaning (needed for the weak-match warning).
"""
import argparse, csv, itertools, json, math, random, re, statistics, sys, time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
from im import rank as R  # noqa: E402
from im import skills as S  # noqa: E402
from im.postings import clean_posting, requirement_text  # noqa: E402
from generate_data import grade  # noqa: E402

CE_MODEL = "cross-encoder/ms-marco-MiniLM-L6-v2"
RESUMES = json.loads((ROOT / "data/resumes.json").read_text())
DEV = [r for r in RESUMES if r["split"] == "development"]
TEST = [r for r in RESUMES if r["split"] == "test"]
LABELS = {row["id"]: row for row in csv.DictReader(open(ROOT / "data/real/labels.csv", encoding="utf-8"))}
POSTS = []
for p in json.loads((ROOT / "data/real/postings.json").read_text(encoding="utf-8")):
    clean = clean_posting(p["text"], p["company"])
    POSTS.append({**p, "domain": LABELS[p["id"]]["domain"], "subrole": LABELS[p["id"]]["subrole"],
                  "clean": clean, "sec": requirement_text(clean)})
FOLD1 = {"Lucid Motors", "Lyft", "Neuralink", "Stripe", "Figure AI"}
FOLDS = [[i for i, p in enumerate(POSTS) if p["company"] in FOLD1],
         [i for i, p in enumerate(POSTS) if p["company"] not in FOLD1]]
T = json.loads((ROOT / "results/cp3/metrics.json").read_text())["tuned_on_development"]
THR, W0 = T["semantic_threshold"], T["hybrid_weight"]


def unit(m):
    return m / np.maximum(np.linalg.norm(m, axis=1, keepdims=True), 1e-9)


def features():
    """Return {name: array [n_resumes, n_postings]} for all resumes (dev + test) and all real postings."""
    t0 = time.time()
    res = DEV + TEST
    F = {}
    rs = [set(S.extract_semantic(r["text"], THR)) for r in res]
    for name, field in (("cov", "clean"), ("cov_sec", "sec")):
        ps = [set(S.extract_keywords(p[field], "aliases")) for p in POSTS]
        F[name] = np.array([[len(a & b) / len(b) if b else 0.0 for b in ps] for a in rs])
    for name, field in (("sbert", "clean"), ("sbert_sec", "sec")):
        P = np.vstack([R.embed_doc(p[field]) for p in POSTS])
        F[name] = np.vstack([R.embed_doc(r["text"]) for r in res]) @ P.T
    sb = S.model()
    pc = [S.clauses(p["sec"]) or [p["sec"]] for p in POSTS]
    pe = [unit(sb.encode(c, normalize_embeddings=True)) for c in pc]
    F["maxsim"] = np.zeros((len(res), len(POSTS)))
    for i, r in enumerate(res):
        re_ = sb.encode(S.clauses(r["text"]) or [r["text"]], normalize_embeddings=True)
        for j, e in enumerate(pe):
            F["maxsim"][i, j] = (re_ @ e.T).max(axis=1).mean()
    titles = [p["title"] for p in POSTS]
    objs = [R.resume_headline(r["text"]) for r in res]
    for name, model in (("title_jb", S.model(R.JOBBERT)), ("title_sb", sb)):
        F[name] = model.encode(objs, normalize_embeddings=True) @ model.encode(titles, normalize_embeddings=True).T
    from sentence_transformers import CrossEncoder
    ce = CrossEncoder(CE_MODEL, device="cpu")
    pairs = [(r["text"], p["sec"]) for r in res for p in POSTS]
    F["ce"] = (1 / (1 + np.exp(-ce.predict(pairs, batch_size=32)))).reshape(len(res), len(POSTS))
    print(f"features computed in {time.time() - t0:.0f} s")
    return F


def tfidf(rows, cols):
    from sklearn.feature_extraction.text import TfidfVectorizer
    vec = TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True, stop_words="english")
    mat = vec.fit_transform([POSTS[j]["sec"] for j in cols])
    q = vec.transform([r["text"] for r in rows])
    return (q @ mat.T).toarray()


def ndcg3(scores, grades):
    """scores, grades: [n_resumes, n_postings]. Returns nDCG@3 per resume."""
    out = []
    for s, g in zip(scores, grades):
        top = g[np.lexsort((np.arange(len(s)), -s))[:3]]
        dcg = sum((2 ** v - 1) / math.log2(i + 2) for i, v in enumerate(top))
        ideal = sorted(g, reverse=True)[:3]
        idcg = sum((2 ** v - 1) / math.log2(i + 2) for i, v in enumerate(ideal))
        out.append(dcg / idcg)
    return np.array(out)


def norm(m):
    lo, hi = m.min(axis=1, keepdims=True), m.max(axis=1, keepdims=True)
    return (m - lo) / np.maximum(hi - lo, 1e-9)


def grid(k, step=0.1):
    n = round(1 / step)
    for c in itertools.combinations(range(n + k - 1), k - 1):  # stars and bars
        parts = np.diff([-1, *c, n + k - 1]) - 1
        yield parts / n


def block(F, rows_idx, cols, rows):
    out = {k: v[np.ix_(rows_idx, cols)] for k, v in F.items()}
    out["tfidf"] = tfidf(rows, cols)
    return out


VARIANTS = {
    "V0 current hybrid (0.2 cov + 0.8 sbert, not re-tuned)": None,
    "A current features, weight re-tuned on real dev fold": ["cov", "sbert"],
    "B requirement-section skills": ["cov_sec", "sbert"],
    "C + requirement-section text similarity": ["cov_sec", "sbert_sec"],
    "D clause max-sim instead of mean": ["cov_sec", "maxsim"],
    "E D + title (JobBERT)": ["cov_sec", "maxsim", "title_jb"],
    "F D + title (Sentence-BERT)": ["cov_sec", "maxsim", "title_sb"],
    "G D + TF-IDF": ["cov_sec", "maxsim", "tfidf"],
    "H D + title (JobBERT) + TF-IDF": ["cov_sec", "maxsim", "title_jb", "tfidf"],
    "I cross-encoder alone": ["ce"],
    "J H + cross-encoder": ["cov_sec", "maxsim", "title_jb", "tfidf", "ce"],
    "K all features": ["cov_sec", "sbert_sec", "maxsim", "title_jb", "title_sb", "tfidf", "ce"],
    "L cov_sec + sbert + title (JobBERT) (raw)": ["cov_sec", "sbert", "title_jb"],
    "M cov_sec + maxsim + title (JobBERT) (raw)": ["cov_sec", "maxsim", "title_jb"],
}


def paired(a, b, n=2000, seed=365):
    rng = random.Random(seed)
    d = list(a - b)
    ms = sorted(sum(rng.choice(d) for _ in d) / len(d) for _ in range(n))
    return {"mean": round(float(np.mean(d)), 3), "ci95": [round(ms[int(0.025 * n)], 3), round(ms[int(0.975 * n) - 1], 3)],
            "wins": int(sum(x > 1e-9 for x in d)), "ties": int(sum(abs(x) <= 1e-9 for x in d)), "losses": int(sum(x < -1e-9 for x in d))}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-objective", action="store_true",
                    help="drop the Objective line (synthetic resumes state the target role there, and the labels "
                         "come from that role; many real resumes have no objective)")
    a = ap.parse_args()
    if a.no_objective:
        for r in DEV + TEST:
            r["text"] = re.sub(r"(?im)^(objective|summary|goal|career goal|seeking):.*\n?", "", r["text"])
    t0 = time.time()
    F = features()
    dev_idx, test_idx = list(range(len(DEV))), list(range(len(DEV), len(DEV) + len(TEST)))
    results, per = {}, {}
    for name, feats in VARIANTS.items():
        test_scores, dev_scores, weights = [], [], []
        for tune_fold, test_fold in ((0, 1), (1, 0)):
            dcols, tcols = FOLDS[tune_fold], FOLDS[test_fold]
            Dg = np.array([[grade(r, POSTS[j]) for j in dcols] for r in DEV])
            Tg = np.array([[grade(r, POSTS[j]) for j in tcols] for r in TEST])
            Db, Tb = block(F, dev_idx, dcols, DEV), block(F, test_idx, tcols, TEST)
            if feats is None:  # the shipped formula, raw features, fixed weight
                ds = ndcg3(W0 * Db["cov"] + (1 - W0) * Db["sbert"], Dg).mean()
                ts = ndcg3(W0 * Tb["cov"] + (1 - W0) * Tb["sbert"], Tg)
                w = [W0, 1 - W0]
            else:
                scale = (lambda m: m) if name.endswith("(raw)") else norm
                Dn, Tn = [scale(Db[f]) for f in feats], [scale(Tb[f]) for f in feats]
                best = max(grid(len(feats)), key=lambda w: (round(ndcg3(sum(a * m for a, m in zip(w, Dn)), Dg).mean(), 6),
                                                            -float(np.abs(w - 1 / len(w)).sum())))
                w = [round(float(x), 1) for x in best]
                ds = ndcg3(sum(a * m for a, m in zip(best, Dn)), Dg).mean()
                ts = ndcg3(sum(a * m for a, m in zip(best, Tn)), Tg)
            dev_scores.append(float(ds)); test_scores.append(ts); weights.append(w)
        per[name] = np.concatenate(test_scores)
        results[name] = {"features": feats or ["cov", "sbert"], "weights_per_fold": weights,
                         "dev_ndcg3_in_sample": round(statistics.mean(dev_scores), 3),
                         "test_ndcg3": round(float(per[name].mean()), 3)}
        print(f"{name:58s} dev {results[name]['dev_ndcg3_in_sample']:.3f}  test {results[name]['test_ndcg3']:.3f}  w={weights}")
    base = per["V0 current hybrid (0.2 cov + 0.8 sbert, not re-tuned)"]
    for name in VARIANTS:
        if not name.startswith("V0"):
            results[name]["test_minus_V0"] = paired(per[name], base)
    out = {"protocol": __doc__.split("Features")[0].strip(), "folds": [sorted({POSTS[j]["company"] for j in f}) for f in FOLDS],
           "cross_encoder": CE_MODEL, "objective_line_removed": a.no_objective, "variants": results, "runtime_seconds": round(time.time() - t0, 1),
           "caveat": "48 test values (24 synthetic test resumes x 2 folds of ~17 real postings). Picking the best of "
                     "12 variants by test score overstates its gain; prefer variants that also lead on dev."}
    (ROOT / "results/real").mkdir(parents=True, exist_ok=True)
    (ROOT / "results/real" / ("experiments_no_objective.json" if a.no_objective else "experiments.json")).write_text(json.dumps(out, indent=1))
    print(json.dumps({k: v.get("test_minus_V0") for k, v in results.items()}, indent=0))


if __name__ == "__main__":
    main()
