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


# Student-added postings ("your own postings"), kept across reruns.
MIN_POSTING_WORDS = 30
NO_SKILLS_MSG = "We didn't recognize any skills in this posting, so its score will rely on text similarity only."
ss = st.session_state
ss.setdefault("my_postings", [])     # [{"id", "title", "text"}]
ss.setdefault("next_posting_no", 1)  # ids are never reused, so P003 stays P003 after P002 is removed
ss.setdefault("seen_files", set())   # uploaded file ids already processed
ss.setdefault("uploader_no", 0)      # bumping it resets the file uploader on "Clear all"
ss.setdefault("posting_msgs", [])    # (level, text) shown once after an add


def add_posting(title, text):
    """Validate and store one posting. Returns a list of (level, message)."""
    title, text = title.strip(), text.strip()
    label = f'"{title}"' if title else "This posting"
    if not title:
        return [("error", "Add a job title before adding the posting.")]
    n = len(text.split())
    if n < MIN_POSTING_WORDS:
        return [("error", f"{label} was not added: it has {n} words, and at least {MIN_POSTING_WORDS} are needed. "
                          "Paste the full ad, including responsibilities and qualifications.")]
    pid = f"P{ss.next_posting_no:03d}"
    ss.next_posting_no += 1
    ss.my_postings.append({"id": pid, "title": title, "text": text})
    msgs = [("success", f"Added {pid}: {title}")]
    if not S.extract_keywords(text, "aliases"):
        msgs.append(("warning", f"{pid}: {NO_SKILLS_MSG}"))
    return msgs


def on_paste_submit():
    msgs = add_posting(ss.paste_title, ss.paste_text)
    ss.posting_msgs = msgs
    if msgs[0][0] == "success":
        ss.paste_title, ss.paste_text = "", ""


def remove_posting(pid):
    ss.my_postings = [p for p in ss.my_postings if p["id"] != pid]
    ss.posting_msgs = []


def clear_postings():
    ss.my_postings, ss.posting_msgs, ss.seen_files = [], [], set()
    ss.next_posting_no = 1
    ss.uploader_no += 1


vocab = S.vocab()
params = tuned_params()
resumes = load_json("resumes.json")

st.title("Internship Match Tool")
st.caption("COMP 365 Team 4. Ranks internship postings for one resume and explains matched and missing skills. "
           "Scores are application guidance, not hiring predictions. Sample postings are synthetic examples.")

with st.sidebar:
    st.header("Settings")
    method = st.selectbox("Matching method", [m for m in LABELS if m in METHODS or m == "hybrid_no_semantic_skills"],
                          format_func=LABELS.get)
    top_k = st.slider("Postings to show", 1, 10, 3)
    st.markdown(f"Tuned on development resumes: semantic threshold **{params.get('semantic_threshold', 0.62)}**, "
                f"hybrid weight **{params.get('hybrid_weight', 0.5)}** on skill coverage.")
    st.markdown("Skill list: 71 skills from O\\*NET 30.0 Technology Skills, ESCO, and team curation.")
    with st.expander("Advanced: upload postings as JSON", expanded=False):
        up_postings = st.file_uploader("A .json list of postings, each with id, title, and text. "
                                       "Replaces the sample postings.", type=["json"])

base_postings = json.loads(up_postings.getvalue()) if up_postings else load_json("postings.json")

st.subheader("Your own postings (optional)")
st.markdown("Add internships you are considering. Copy the full ad from Handshake, LinkedIn, or a company site.")
paste_col, file_col = st.columns(2)
with paste_col:
    with st.form("paste_posting"):
        st.markdown("**Paste a job posting**")
        st.text_input("Job title", key="paste_title", placeholder="Data Analyst Intern")
        st.text_area("Posting text", key="paste_text", height=200,
                     placeholder="Paste the whole ad: about the role, responsibilities, qualifications...")
        st.form_submit_button("Add posting", on_click=on_paste_submit)
with file_col:
    files = st.file_uploader("Or upload posting files (.pdf, .docx, .txt). The file name becomes the job title.",
                             type=["pdf", "docx", "txt"], accept_multiple_files=True,
                             key=f"posting_files_{ss.uploader_no}")
    new_files = [f for f in files or [] if f.file_id not in ss.seen_files]
    if new_files:
        ss.posting_msgs = []
        for f in new_files:
            ss.seen_files.add(f.file_id)
            try:
                body = read_text(f.getvalue(), f.name)
            except Exception as e:  # corrupt or scanned file
                ss.posting_msgs.append(("error", f"Could not read {f.name}: {e}"))
                continue
            ss.posting_msgs += add_posting(Path(f.name).stem, body)

for level, msg in ss.posting_msgs:
    getattr(st, level)(msg)

if ss.my_postings:
    st.markdown(f"**Your postings ({len(ss.my_postings)})**")
    for p in ss.my_postings:
        c1, c2 = st.columns([6, 1])
        snippet = " ".join(p["text"].split())
        snippet = snippet[:80] + ("..." if len(snippet) > 80 else "")
        c1.markdown(f"**{p['id']}: {p['title']}**  \n{snippet}")
        c2.button("Remove", key=f"rm_{p['id']}", on_click=remove_posting, args=(p["id"],))
    st.button("Clear all", on_click=clear_postings)

source = st.radio("Rank against:", ["Sample postings + mine", "Only my postings"], horizontal=True)
my_ids = {p["id"] for p in ss.my_postings}
if source == "Only my postings":
    if not ss.my_postings:
        st.info("You have not added any postings yet. Paste or upload one above, or choose "
                "\"Sample postings + mine\".")
        st.stop()
    postings = list(ss.my_postings)
else:
    postings = base_postings + ss.my_postings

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
        mine = " (your posting)" if r["posting_id"] in my_ids else ""
        c1.markdown(f"**{i}. {r['title']}** ({r['posting_id']}){mine}")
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
