"""Ranking methods. Every method scores ALL postings for one resume; higher is better.

keyword_literal  CP1 baseline: share of the posting's skills (canonical names only) found in the resume.
keyword_alias    Same coverage idea, but recognizes O*NET/ESCO/team aliases and ignores negated clauses.
tfidf            TF-IDF cosine similarity of the full texts (word unigrams + bigrams).
sbert            Sentence-BERT (all-MiniLM-L6-v2) cosine similarity of mean-pooled clause embeddings.
jobbert          Same as sbert but with TechWolf/JobBERT-v2, a model tuned on job-title text.
hybrid           w * semantic skill coverage + (1 - w) * sbert similarity; w and the semantic threshold are
                 tuned on development resumes only.
hybrid_no_semantic_skills  Ablation of hybrid: identical blend, but skill coverage uses keywords only.
hybrid_title     0.1 * skill coverage (posting skills from requirement sections only) + 0.5 * sbert similarity
                 + 0.4 * JobBERT-v2 similarity between the posting title and the resume headline (objective and
                 education lines). Weights tuned on development resumes x 34 real postings
                 (scripts/experiments_real.py, variant L); built for real job ads.
"""
import re
from functools import lru_cache

import numpy as np

from im import skills as S
from im.postings import requirement_text

JOBBERT = "TechWolf/JobBERT-v2"
DEFAULTS = {"semantic_threshold": 0.62, "hybrid_weight": 0.5,
            "title_weights": {"skill_coverage": 0.1, "text_similarity": 0.5, "title_similarity": 0.4}}


HEADLINE_LINE = re.compile(r"^\s*(objective|summary|profile|seeking|career goal|education)\b|"
                           r"\b(B\.?S\.?|B\.?A\.?|B\.?Eng|Bachelor|Master|M\.?S\.?|major|minor)\b", re.I)


# Section headings on their own line ("PROFESSIONAL SUMMARY", "Objective", "Education:").
KEEP_SECTION = re.compile(r"^((professional|career) )?(summary|objective|profile)$|^about me$|^education$", re.I)
GOAL = re.compile(r"(?<![^\s.:])[^.:\n]*\b(seeking|interested in|looking for|aspiring)\b[^.]*\.?", re.I)  # may wrap lines


def _section_heading(line):
    s = line.strip().rstrip(":").strip()
    return 0 < len(s.split()) <= 4 and (s.isupper() or line.strip().endswith(":") or KEEP_SECTION.match(s))


def resume_headline(text, max_words=60):
    """What the student wants and studies, for comparing with job titles: goal sentences ("Seeking a data
    science internship") first, then summary/objective and education sections or lines. Skips the name/contact
    header real resumes start with. Falls back to the first words of the text."""
    goals = [" ".join(g.group(0).split()) for g in GOAL.finditer(text)]
    picked, inside = [], False
    for ln in text.splitlines():
        if _section_heading(ln):
            inside = bool(KEEP_SECTION.match(ln.strip().rstrip(":").strip()))
            continue
        if inside or HEADLINE_LINE.search(ln):
            body = re.sub(r"^\s*[A-Za-z ]{3,20}:\s*", "", ln).strip()
            if body and not any(body in g or g in body for g in goals):
                picked.append(body)
    goals = [re.sub(r"^\s*[A-Za-z ]{3,20}:\s*", "", g) for g in goals]
    words = (" ".join(goals + picked) if goals or picked else text).split()
    return " ".join(words[:max_words])


def posting_skills(posting, mode="aliases", sections=False):
    # sections=True reads skills from requirement sections only, so company intros and product blurbs are skipped.
    # "ignore_skills": skills a student marked as not real requirements (for example a company or product name).
    text = requirement_text(posting["text"]) if sections else posting["text"]
    return set(S.extract_keywords(text, mode)) - set(posting.get("ignore_skills", ()))


def coverage_rows(resume_skills, postings, mode, sections=False):
    rows = []
    for p in postings:
        req = posting_skills(p, mode, sections)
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


@lru_cache(maxsize=4)
def _title_matrix(titles):
    return S.model(JOBBERT).encode(list(titles), normalize_embeddings=True)


def title_similarity(text, postings):
    """JobBERT-v2 cosine between each posting title and the resume headline."""
    head = S.model(JOBBERT).encode([resume_headline(text)], normalize_embeddings=True)[0]
    return _title_matrix(tuple(p["title"] for p in postings)) @ head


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
    elif method == "hybrid_title":
        tw = params["title_weights"]
        rows = coverage_rows(set(S.extract_semantic(text, params["semantic_threshold"])), postings, "aliases",
                             sections=True)
        for r, s, t in zip(rows, similarity(text, postings, "sbert"), title_similarity(text, postings)):
            r["skill_coverage"], r["semantic_similarity"], r["title_similarity"] = r["score"], float(s), float(t)
            r["score"] = (tw["skill_coverage"] * r["score"] + tw["text_similarity"] * float(s)
                          + tw["title_similarity"] * float(t))
    else:
        raise ValueError(f"unknown method {method}")
    rows.sort(key=lambda r: (-r["score"], r["posting_id"]))
    return rows[:top_k] if top_k else rows
