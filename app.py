"""Internship Match Tool - Streamlit interface.
Run from this folder:  streamlit run app.py
"""
import csv
import datetime as dt
import json
from collections import Counter
from pathlib import Path

import streamlit as st

from im import rank as R
from im import skills as S
from im.io import read_text
from matcher import METHODS, tuned_params

ROOT = Path(__file__).resolve().parent
RESPONSES = ROOT / "usability" / "responses.csv"
WEAK_MATCH = 0.50  # hybrid top scores on all 24 test resumes were >= 0.69; an off-domain resume scored 0.34
LABELS = {"hybrid": "Hybrid: skills + Sentence-BERT (recommended)", "keyword_alias": "Keyword + aliases",
          "keyword_literal": "Keyword only (baseline)", "sbert": "Sentence-BERT only", "jobbert": "JobBERT-v2 only",
          "tfidf": "TF-IDF only", "hybrid_no_semantic_skills": "Hybrid without semantic skills (ablation)"}

st.set_page_config(page_title="Internship Match Tool", layout="wide")


@st.cache_data
def load_json(name):
    return json.loads((ROOT / "data" / name).read_text())


@st.cache_resource
def warm_models():
    S.model()  # download/load once per session
    return True


def save_response(row):
    RESPONSES.parent.mkdir(exist_ok=True)
    new = not RESPONSES.exists()
    with open(RESPONSES, "a", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(row))
        if new:
            w.writeheader()
        w.writerow(row)


vocab = S.vocab()
params = tuned_params()
resumes = load_json("resumes.json")

st.title("Internship Match Tool")
st.caption("COMP 365 Team 4. Ranks internship postings for one resume and explains matched and missing skills. "
           "Scores are application guidance, not hiring predictions. Postings are synthetic examples.")

with st.sidebar:
    st.header("Settings")
    method = st.selectbox("Matching method", [m for m in LABELS if m in METHODS or m == "hybrid_no_semantic_skills"],
                          format_func=LABELS.get)
    top_k = st.slider("Postings to show", 1, 10, 3)
    up_postings = st.file_uploader("Optional: your own postings (.json list with id, title, text)", type=["json"])
    st.markdown(f"Tuned on development resumes: semantic threshold **{params.get('semantic_threshold', 0.62)}**, "
                f"hybrid weight **{params.get('hybrid_weight', 0.5)}** on skill coverage.")
    st.markdown("Skill list: 71 skills from O\\*NET 30.0 Technology Skills, ESCO, and team curation.")

postings = json.loads(up_postings.getvalue()) if up_postings else load_json("postings.json")

st.subheader("1. Add a resume")
tab_up, tab_paste, tab_sample = st.tabs(["Upload file", "Paste text", "Use a sample"])
text = ""
with tab_up:
    f = st.file_uploader("Resume (.pdf, .docx, or .txt). Only upload resumes you have permission to use.",
                         type=["pdf", "docx", "txt"])
    if f:
        text = read_text(f.getvalue(), f.name)
with tab_paste:
    pasted = st.text_area("Resume text", height=180)
    if pasted.strip():
        text = pasted
with tab_sample:
    pick = st.selectbox("Synthetic test resume", [""] + [r["id"] for r in resumes if r["split"] == "test"])
    if pick:
        text = next(r["text"] for r in resumes if r["id"] == pick)
        st.code(text, language=None)

if not text.strip():
    st.info("Upload, paste, or pick a resume to see matches.")
    st.stop()
if len(text.split()) < 15:
    st.warning("This resume is too short to rank reliably (under 15 words). Add projects, coursework, or skills.")
    st.stop()

with st.spinner("Matching (the first run loads the language model)..."):
    warm_models()
    rows = R.rank(text, postings, method, params)
    evidence = S.extract_semantic(text, params.get("semantic_threshold", 0.62))

st.subheader("2. Best matches")
if method == "hybrid" and rows[0]["score"] < WEAK_MATCH:
    st.warning("Weak match: no posting is a strong fit for this resume. The resume may be outside the fields these "
               "postings cover, or skills may be written in wording the tool does not recognize. Treat these results "
               "with caution.")

name = lambda k: vocab[k]["label"]  # noqa: E731
for i, r in enumerate(rows[:top_k], 1):
    with st.container(border=True):
        c1, c2 = st.columns([3, 1])
        c1.markdown(f"**{i}. {r['title']}** ({r['posting_id']})")
        c2.metric("Match score", f"{r['score']:.2f}")
        if "skill_coverage" in r:
            st.caption(f"Score = {params.get('hybrid_weight', 0.5):.1f} x skill coverage ({r['skill_coverage']:.2f}) + "
                       f"{1 - params.get('hybrid_weight', 0.5):.1f} x text similarity ({r['semantic_similarity']:.2f})")
        a, b = st.columns(2)
        a.markdown("**Skills you have**")
        a.markdown("\n".join(f"- {name(k)}" for k in r["matched_skills"]) or "_none recognized_")
        b.markdown("**Skills the posting wants that we did not find**")
        b.markdown("\n".join(f"- {name(k)}" for k in r["missing_skills"]) or "_none_")
        with st.expander("Why? Evidence from your resume"):
            for k in r["matched_skills"]:
                ev = evidence.get(k, ["(found by keyword)"])[0]
                st.markdown(f"- **{name(k)}**: {ev}")
        p = next((x for x in postings if x["id"] == r["posting_id"]), None)
        if p:
            with st.expander("Posting text"):
                st.text(p["text"])

st.subheader("3. What to learn next")
gaps = Counter(k for r in rows[:top_k] for k in r["missing_skills"])
top_domains = {x["domain"] for x in postings if x["id"] in {r["posting_id"] for r in rows[:top_k]} and "domain" in x}
if gaps:
    for k, n in gaps.most_common(5):
        hot = sorted({t for d in top_domains for t in vocab[k].get("onet_hot_technology_by_domain", {}).get(d, [])})
        note = f" O\\*NET 30.0 lists it as a hot technology for {', '.join(hot)}." if hot else ""
        st.markdown(f"- **{name(k)}**: missing from {n} of your top {top_k} postings.{note}")
else:
    st.markdown("No missing skills in your top postings.")

st.subheader("4. Rate these results (usability study)")
with st.form("rating"):
    tester = st.text_input("Tester code (for example T01; do not enter your name)")
    useful = st.radio("How useful were the matches?", [1, 2, 3, 4, 5], index=None, horizontal=True)
    clear = st.radio("How clear were the explanations?", [1, 2, 3, 4, 5], index=None, horizontal=True)
    comment = st.text_area("What was confusing or missing? (optional)")
    if st.form_submit_button("Submit rating"):
        if useful is None or clear is None:
            st.error("Please choose both ratings.")
        else:
            save_response({"timestamp": dt.datetime.now().isoformat(timespec="seconds"), "tester": tester.strip()[:10],
                           "method": method, "top_posting": rows[0]["posting_id"], "usefulness": useful,
                           "clarity": clear, "comment": comment.replace("\n", " ")[:500]})
            st.success("Thanks. Your rating was saved.")
