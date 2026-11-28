"""Ranking methods. Every method scores ALL postings for one resume; higher is better.

keyword_literal  CP1 baseline: share of the posting's skills (canonical names only) found in the resume.
keyword_alias    Same coverage idea, but recognizes O*NET/ESCO/team aliases and ignores negated clauses.
tfidf            TF-IDF cosine similarity of the full texts (word unigrams + bigrams).
sbert            Sentence-BERT (all-MiniLM-L6-v2) cosine similarity of mean-pooled clause embeddings.
jobbert          Same as sbert but with TechWolf/JobBERT-v2, a model tuned on job-title text.
hybrid           w * semantic skill coverage + (1 - w) * sbert similarity; w and the semantic threshold are
                 tuned on development resumes only.
hybrid_no_semantic_skills  Ablation of hybrid: identical blend, but skill coverage uses keywords only.
"""
from functools import lru_cache

import numpy as np

from im import skills as S

JOBBERT = "TechWolf/JobBERT-v2"
DEFAULTS = {"semantic_threshold": 0.62, "hybrid_weight": 0.5}


def posting_skills(posting, mode="aliases"):
    return set(S.extract_keywords(posting["text"], mode))


def coverage_rows(resume_skills, postings, mode):
    rows = []
    for p in postings:
        req = posting_skills(p, mode)
        hit = resume_skills & req
        rows.append({"posting_id": p["id"], "title": p["title"],
                     "score": len(hit) / len(req) if req else 0.0,
                     "matched_skills": sorted(hit), "missing_skills": sorted(req - resume_skills)})
    return rows


def embed_doc(text, model_name=S.MODEL_NAME):
    cl = S.clauses(text) or [text]
    e = S.model(model_name).encode(cl, normalize_embeddings=True)
    v = e.mean(axis=0)
    return v / (np.linalg.norm(v) or 1.0)


@lru_cache(maxsize=4)
def _posting_matrix(posting_texts, model_name):
    return np.vstack([embed_doc(t, model_name) for t in posting_texts])


@lru_cache(maxsize=2)
def _tfidf(posting_texts):
    from sklearn.feature_extraction.text import TfidfVectorizer
    vec = TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True, stop_words="english", min_df=1)
    mat = vec.fit_transform(posting_texts)
    return vec, mat


def similarity(text, postings, kind):
    texts = tuple(p["text"] for p in postings)
    if kind == "tfidf":
        vec, mat = _tfidf(texts)
        q = vec.transform([text])
        return (mat @ q.T).toarray().ravel()
    name = S.MODEL_NAME if kind == "sbert" else JOBBERT
    return _posting_matrix(texts, name) @ embed_doc(text, name)


def rank(text, postings, method="hybrid", params=None, top_k=None):
    """Return postings sorted best-first with score and explanation fields."""
    params = {**DEFAULTS, **(params or {})}
    if method == "keyword_literal":
        rows = coverage_rows(set(S.extract_keywords(text, "literal")), postings, "literal")
    elif method == "keyword_alias":
        rows = coverage_rows(set(S.extract_keywords(text, "aliases", negation=True)), postings, "aliases")
    elif method in {"tfidf", "sbert", "jobbert"}:
        sims = similarity(text, postings, method)
        found = set(S.extract_keywords(text, "aliases", negation=True))
        rows = coverage_rows(found, postings, "aliases")  # explanations only; score is the similarity
        for r, s in zip(rows, sims):
            r["score"] = float(s)
    elif method in {"hybrid", "hybrid_no_semantic_skills"}:
        if method == "hybrid":
            found = set(S.extract_semantic(text, params["semantic_threshold"]))
        else:  # ablation: same blend, but skills come from keywords only
            found = set(S.extract_keywords(text, "aliases", negation=True))
        rows = coverage_rows(found, postings, "aliases")
        sims = similarity(text, postings, "sbert")
        w = params["hybrid_weight"]
        for r, s in zip(rows, sims):
            r["skill_coverage"] = r["score"]
            r["semantic_similarity"] = float(s)
            r["score"] = w * r["score"] + (1 - w) * float(s)
    else:
        raise ValueError(f"unknown method {method}")
    rows.sort(key=lambda r: (-r["score"], r["posting_id"]))
    return rows[:top_k] if top_k else rows
