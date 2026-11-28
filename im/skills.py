"""Skill extraction: literal keywords, alias keywords, negation filter, and Sentence-BERT semantic matching."""
import json
import re
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VOCAB_PATH = ROOT / "data" / "vocabulary.json"

# Clause-level cues that a skill is NOT held ("no experience with Java yet").
NEGATION = re.compile(r"\b(no (hands-on )?experience|not yet|have not|haven't|never used|unfamiliar with|"
                      r"no exposure|plan to learn|hope to learn|not familiar)\b", re.I)


@lru_cache(maxsize=1)
def vocab():
    return json.loads(VOCAB_PATH.read_text())


def _pattern(term, case):
    # (?<![\w.]) stops "js" matching inside "Node.js"; single letters also refuse "C++", "C#", "R&D".
    tail = r"(?![\w+#&])" if len(term) == 1 else r"(?!\w)"
    return re.compile(r"(?<![\w.])" + re.escape(term) + tail, 0 if case else re.I)


@lru_cache(maxsize=2)
def _patterns(mode):
    out = {}
    for key, v in vocab().items():
        terms = [(v["label"], v["case_sensitive"])]
        if mode != "literal":
            terms += [(a, v["case_sensitive"] or a in v["case_sensitive_aliases"]) for a in v["aliases"]]
        out[key] = [_pattern(t, c) for t, c in terms]
    return out


def clauses(text):
    """Split text into clauses on sentence punctuation, semicolons, and line breaks."""
    parts = re.split(r"(?<=[.!?;:])\s+|\n+", text)
    return [p.strip() for p in parts if p.strip()]


def extract_keywords(text, mode="literal", negation=False):
    """Return {skill: [evidence clause, ...]} using literal labels or labels + aliases."""
    if mode not in {"literal", "aliases"}:
        raise ValueError("mode must be 'literal' or 'aliases'")
    found = {}
    for cl in clauses(text):
        if negation and NEGATION.search(cl):
            continue
        for key, pats in _patterns(mode).items():
            if any(p.search(cl) for p in pats):
                found.setdefault(key, []).append(cl)
    return found


# ---------------- semantic (Sentence-BERT) extraction ----------------
MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"


@lru_cache(maxsize=2)
def model(name=MODEL_NAME):
    from sentence_transformers import SentenceTransformer
    return SentenceTransformer(name, device="cpu")


@lru_cache(maxsize=1)
def _skill_descriptor_matrix():
    """One embedding per descriptor string (label, aliases, ESCO title); remembers owning skill."""
    keys, texts = [], []
    for key, v in vocab().items():
        descs = {v["label"]} | set(v["aliases"])
        if v["esco"]:
            descs.add(v["esco"]["title"])
        for d in descs:
            if len(d) > 2:  # very short acronyms embed poorly; the keyword pass already covers them
                keys.append(key)
                texts.append(d)
    emb = model().encode(texts, normalize_embeddings=True, batch_size=64)
    return keys, emb


def windows(text, size=8, stride=4):
    """Clauses plus overlapping word windows so a short paraphrase inside a long sentence is not diluted."""
    out = []
    for cl in clauses(text):
        out.append(cl)
        w = cl.split()
        if len(w) > size:
            out += [" ".join(w[i:i + size]) for i in range(0, len(w) - size + 1, stride)]
    return out


def mask_keywords(text):
    """Blank out every alias/label match so the semantic pass only looks at wording keywords missed."""
    for pats in _patterns("aliases").values():
        for p in pats:
            text = p.sub(" ", text)
    return text


def semantic_scores(text, negation=True):
    """Return {skill: (best cosine, window)} where the skill is the single best match for that window.

    Keyword matches are masked first, and each window votes only for its top skill, so a sentence about
    Splunk does not also count as SIEM and a long sentence does not spread credit across many skills.
    """
    import numpy as np
    wins = [w for w in windows(mask_keywords(text), size=6, stride=3)
            if len(w.split()) >= 2 and not (negation and NEGATION.search(w))]
    if not wins:
        return {}
    keys, demb = _skill_descriptor_matrix()
    wemb = model().encode(wins, normalize_embeddings=True, batch_size=64)
    sims = wemb @ demb.T  # windows x descriptors
    best = {}
    for i, w in enumerate(wins):
        j = int(np.argmax(sims[i]))
        key, s = keys[j], float(sims[i, j])
        if key not in best or s > best[key][0]:
            best[key] = (s, w)
    return best


def extract_semantic(text, threshold, negation=True):
    """Alias keywords plus any skill whose best window clears the cosine threshold."""
    found = {k: v for k, v in extract_keywords(text, "aliases", negation).items()}
    for key, (s, win) in semantic_scores(text, negation).items():
        if s >= threshold and key not in found:
            found[key] = [f"semantic match {s:.2f}: \"{win}\""]
    return found
