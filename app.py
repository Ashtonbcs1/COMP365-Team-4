"""Internship Match Tool - Streamlit interface.
Run from this folder:  streamlit run app.py
"""
import csv
import datetime as dt
import html
import json
from collections import Counter
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

from im import rank as R
from im import skills as S
from im.io import read_text
from im.postings import clean_posting
from matcher import METHODS, tuned_params

ROOT = Path(__file__).resolve().parent
RESPONSES = ROOT / "usability" / "responses.csv"
# Top score below which no posting is a good fit. hybrid: test resumes scored >= 0.69 (synthetic) and >= 0.64 (real
# postings); an off-domain resume 0.29-0.34. hybrid_title: test resumes >= 0.59, off-domain 0.27-0.29, keyword
# stuffing 0.38 (results/real/metrics.json weak_match_calibration).
WEAK_MATCH = {"hybrid": 0.50, "hybrid_title": 0.45}
LABELS = {"hybrid_title": "Hybrid + job-title match (recommended)",
          "hybrid": "Hybrid: skills + Sentence-BERT (best on synthetic postings)",
          "keyword_alias": "Keyword + aliases",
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
ss.setdefault("my_postings", [])     # [{"id", "title", "text", "original"}]; "text" is the cleaned ad
ss.setdefault("next_posting_no", 1)  # ids are never reused, so P003 stays P003 after P002 is removed
ss.setdefault("seen_files", set())   # uploaded file ids already processed
ss.setdefault("uploader_no", 0)      # bumping it resets the file uploader on "Clear all"
ss.setdefault("posting_msgs", [])    # (level, text) shown once after an add


def add_posting(title, text, company=""):
    """Validate, clean, and store one posting. Returns a list of (level, message).
    Cleaning (im/postings.py) drops benefits/pay/legal boilerplate and masks the company name; on 34 real
    postings this raised hybrid nDCG@3 by 0.04 (results/real/metrics.json)."""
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
    cleaned = clean_posting(text, company)
    ss.my_postings.append({"id": pid, "title": title, "text": cleaned, "original": text})
    msgs = [("success", f"Added {pid}: {title}")]
    if not S.extract_keywords(cleaned, "aliases"):
        msgs.append(("warning", f"{pid}: {NO_SKILLS_MSG}"))
    return msgs


def on_paste_submit():
    msgs = add_posting(ss.paste_title, ss.paste_text, ss.paste_company)
    ss.posting_msgs = msgs
    if msgs[0][0] == "success":
        ss.paste_title, ss.paste_company, ss.paste_text = "", "", ""


def remove_posting(pid):
    ss.my_postings = [p for p in ss.my_postings if p["id"] != pid]
    ss.posting_msgs = []


def set_ignored(pid, found):
    """Skills the student unticked are ignored by the ranker for that posting (im/rank.py posting_skills)."""
    kept = set(ss[f"skills_{pid}"])
    for p in ss.my_postings:
        if p["id"] == pid:
            p["ignore_skills"] = sorted(set(found) - kept)


def clear_postings():
    ss.my_postings, ss.posting_msgs, ss.seen_files = [], [], set()
    for k in [k for k in ss if str(k).startswith("skills_")]:  # ids restart at P001, so drop old skill choices
        del ss[k]
    ss.next_posting_no = 1
    ss.uploader_no += 1


# ---------------- "Compare models" tab ----------------
# Every method the app can run, in the order shown (baseline first); the ablation is left out.
COMPARE = {"keyword_literal": "Keyword only (baseline)", "keyword_alias": "Keyword + aliases", "tfidf": "TF-IDF",
           "sbert": "Sentence-BERT", "jobbert": "JobBERT-v2", "hybrid": "Hybrid (original)",
           "hybrid_title": "Hybrid + job title (default)"}
BASELINE, DEFAULT_METHOD = "keyword_literal", "hybrid_title"
ACCENT, MUTED = "#e76624", "#8a8a8a"  # one highlight + gray (checked for contrast on light and dark surfaces)


@st.cache_data(show_spinner=False)
def compare_all(resume_text, posting_key, params_json):
    """Top 3 (id, title, score) for every method. Cached on the resume text and the postings' ids/titles/texts."""
    posts = [{"id": i, "title": t, "text": x, "ignore_skills": list(ig)} for i, t, x, ig in posting_key]
    prm = json.loads(params_json)
    return {m: [(r["posting_id"], r["title"], r["score"]) for r in R.rank(resume_text, posts, m, prm, 3)]
            for m in COMPARE}


@st.cache_data
def load_results(rel_path):
    f = ROOT / rel_path
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else None


@st.cache_data
def field_labels():
    """posting id -> (field, sub-role) for the sample postings and the labeled real postings."""
    out = {p["id"]: (p["domain"], p["subrole"]) for p in load_json("postings.json")}
    f = ROOT / "data/real/labels.csv"
    if f.exists():
        out.update({r["id"]: (r["domain"], r["subrole"]) for r in csv.DictReader(open(f, encoding="utf-8"))})
    return out


def top_pick_check(resume, pid, mine):
    if pid in mine:
        return "n/a (your posting)"
    lab = field_labels().get(pid)
    if not lab:
        return "n/a (unlabeled)"
    if lab[1] == resume["target_subrole"]:
        return "Yes, target role"
    return "Yes, same field" if lab[0] == resume["domain"] else "No"


def overall_rows(source):
    """(method, ndcg, ci, p@3, hit@1) from the saved results files; None if the file is missing."""
    if source == "real":
        m = load_results("results/real/metrics.json")
        get = (lambda k: m["ranking"].get(k, {}).get("clean")) if m else None
    else:  # Checkpoint 3 results, plus methods added later (scripts/evaluate_synthetic_extra.py, same protocol)
        m = load_results("results/cp3/metrics.json")
        extra = (load_results("results/synthetic_extra/metrics.json") or {}).get("ranking_test", {})
        get = (lambda k: m["ranking_test"].get(k) or extra.get(k)) if m else None
    if not m:
        return None
    rows = []
    for k, label in COMPARE.items():
        v = get(k)
        if v:
            rows.append({"key": k, "Method": label, "ndcg": v["ndcg_at_3"], "ci": v.get("ndcg_at_3_95ci"),
                         "p3": v["p_at_3"], "hit1": v["target_hit_at_1"]})
    return rows


def ndcg_chart(rows):
    best = max(rows, key=lambda r: r["ndcg"])["key"]
    df = pd.DataFrame([{"Method": r["Method"], "nDCG@3": round(r["ndcg"], 2),
                        "low": (r["ci"] or [r["ndcg"]] * 2)[0], "high": (r["ci"] or [r["ndcg"]] * 2)[1],
                        "best": r["key"] == best,
                        "95% CI": "{:.2f} to {:.2f}".format(*r["ci"]) if r["ci"] else "not saved"} for r in rows])
    order = list(df["Method"])  # baseline first = top row
    lo = max(0.0, min(df["low"].min(), df["nDCG@3"].min()) - 0.05)
    xs = alt.Scale(domain=[lo, 1.0], zero=False)
    x = alt.X("nDCG@3:Q", scale=xs, title="nDCG@3 (1.0 = perfect)")
    y = alt.Y("Method:N", sort=order, title=None)
    color = alt.condition("datum.best", alt.value(ACCENT), alt.value(MUTED))
    theme = getattr(getattr(st.context, "theme", None), "type", None)
    text_ink = "#fafafa" if theme == "dark" else "#31333f"
    tip = ["Method", "nDCG@3", "95% CI"]
    base = alt.Chart(df)
    ci = base.mark_rule(strokeWidth=3).encode(x=alt.X("low:Q", scale=xs), x2="high:Q", y=y, color=color)
    dots = base.mark_circle(size=260, opacity=1).encode(x=x, y=y, color=color, tooltip=tip)
    hit = base.mark_circle(size=900, opacity=0).encode(x=x, y=y, tooltip=tip)  # larger hover target
    def labels(is_best):
        return base.transform_filter(f"datum.best == {str(is_best).lower()}").mark_text(
            align="center", dy=-20, fontSize=20, color=text_ink, fontWeight="bold" if is_best else "normal").encode(
            x=x, y=y, text=alt.Text("nDCG@3:Q", format=".2f"))
    return ((ci + dots + hit + labels(False) + labels(True)).properties(height=62 * len(df))
            .configure_axis(labelFontSize=18, titleFontSize=16, labelLimit=320, grid=True, gridOpacity=0.15)
            .configure_view(strokeWidth=0))


def render_compare(text, postings, mine):
    st.subheader("This resume, every model")
    key = tuple((p["id"], p["title"], p["text"], tuple(p.get("ignore_skills", ()))) for p in postings)
    with st.spinner("Ranking with all 7 models..."):
        warm_models()
        tops = compare_all(text, key, json.dumps(params, sort_keys=True))
    st.caption("Each model scores on its own scale (TF-IDF scores are small, Sentence-BERT scores bunch near 0.8), "
               "so compare which postings each model picks, not the numbers.")
    sample = next((r for r in resumes if r["text"] == text), None)
    head = ["Model", "#1", "#2", "#3"] + (["Top pick in target field?"] if sample else [])
    cell = 'style="padding:8px 10px;border-bottom:1px solid rgba(128,128,128,0.25);vertical-align:top"'
    out = ['<table style="width:100%;border-collapse:collapse;font-size:1.0rem"><tr>'
           + "".join(f'<th {cell} align="left">{h}</th>' for h in head) + "</tr>"]
    for m, label in COMPARE.items():
        row_style = f"background:rgba(231,102,36,0.12);border-left:4px solid {ACCENT}" if m == DEFAULT_METHOD else ""
        name = f"<b>{label}</b>" if m in (BASELINE, DEFAULT_METHOD) else label
        cells = [name]
        for pid, title, score in tops[m]:
            t = html.escape(title if len(title) <= 48 else title[:46] + "...")
            tag = " (yours)" if pid in mine else ""
            cells.append(f'{t} <span style="opacity:0.75">({html.escape(pid)}{tag})</span><br>'
                         f'<span style="color:{MUTED};font-size:0.8rem">score {score:.2f}</span>')
        if sample:
            cells.append(top_pick_check(sample, tops[m][0][0], mine))
        out.append(f'<tr style="{row_style}">' + "".join(f"<td {cell}>{c}</td>" for c in cells) + "</tr>")
    st.markdown("".join(out) + "</table>", unsafe_allow_html=True)
    if sample:
        st.caption(f"{sample['id']} is a synthetic test resume whose target role is {sample['target_subrole']} "
                   f"({sample['domain']}). Field labels: data/postings.json and data/real/labels.csv.")

    st.subheader("How each model performed overall")
    choice = st.radio("Postings", ["Real postings", "Synthetic postings"], horizontal=True,
                      key="compare_source", label_visibility="collapsed")
    source = "real" if choice.startswith("Real") else "synthetic"
    rows = overall_rows(source)
    if not rows:
        f = "results/real/metrics.json" if source == "real" else "results/cp3/metrics.json"
        st.info(f"No saved results found ({f}). Run the evaluation script to create it.")
    else:
        st.altair_chart(ndcg_chart(rows), width="stretch", theme="streamlit")
        missing = [label for k, label in COMPARE.items() if k not in {r["key"] for r in rows}]
        if missing:
            st.caption(f"No saved results yet for: {', '.join(missing)}. "
                       "Run scripts/evaluate_synthetic_extra.py to add them.")
        st.dataframe(pd.DataFrame([{"Method": r["Method"], "nDCG@3": f"{r['ndcg']:.2f}",
                                    "95% CI": "{:.2f}-{:.2f}".format(*r["ci"]) if r["ci"] else "",
                                    "P@3": f"{r['p3']:.2f}", "Target role ranked first": f"{r['hit1']:.0%}"}
                                   for r in rows]), hide_index=True, width="stretch")
        st.markdown("- **nDCG@3:** are the top 3 picks good, and in the right order? (1.0 = perfect)\n"
                    "- **P@3:** share of the top 3 picks that are in the student's field.\n"
                    "- **95% CI (confidence interval):** the range the score would likely fall in if we tested on a "
                    "different set of resumes, since we only had a limited number to test. A narrower range means a "
                    "more certain result; when two models' ranges overlap a lot, the gap between them may be "
                    "chance.")
        syn, real = overall_rows("synthetic"), overall_rows("real")
        h_syn = next((r["ndcg"] for r in syn or [] if r["key"] == "hybrid"), None)
        h_real = next((r["ndcg"] for r in real or [] if r["key"] == "hybrid"), None)
        if h_syn is not None and h_real is not None:
            st.markdown(f"- Synthetic results were optimistic: the original hybrid fell from {h_syn:.2f} to "
                        f"{h_real:.2f} on real postings.")
        if source == "real":
            st.caption("Real postings are scored after the app's cleanup (boilerplate removed, company name hidden).")

    with st.expander("Fair test (tuned and tested on different companies)", expanded=False):
        runs = [("Resumes as written", "results/real/experiments.json"),
                ("Objective line removed", "results/real/experiments_no_objective.json")]
        table = []
        for label, f in runs:
            e = load_results(f)
            if not e:
                continue
            v = e["variants"]
            base = next((x for k, x in v.items() if k.startswith("V0")), None)
            new = next((x for k, x in v.items() if k.startswith("L ")), None)
            if base and new and "test_minus_V0" in new:
                d = new["test_minus_V0"]
                table.append({"Resumes": label, "Hybrid (original)": f"{base['test_ndcg3']:.2f}",
                              "Hybrid + job title": f"{new['test_ndcg3']:.2f}",
                              "Difference (95% CI)": f"{d['mean']:+.2f} ({d['ci95'][0]:+.2f} to {d['ci95'][1]:+.2f})",
                              "Wins / ties / losses": f"{d['wins']} / {d['ties']} / {d['losses']}"})
        if table:
            st.dataframe(pd.DataFrame(table), hide_index=True, width="stretch")
            st.caption("nDCG@3 on held-out data: weights were tuned with development resumes on one half of the "
                       "companies and tested with test resumes on the other half, then swapped. Synthetic resumes "
                       "name their target role in an Objective line, so the second row is the more realistic one. "
                       "The 95% CI is the range the difference would likely fall in with a different set of test "
                       "resumes; if the whole range is above zero, the improvement is unlikely to be chance.")
        else:
            st.info("No saved experiment results found (results/real/experiments*.json).")


vocab = S.vocab()
params = tuned_params()
resumes = load_json("resumes.json")

st.title("Internship Match Tool")
st.caption("COMP 365 Team 4. Ranks internship postings for one resume and explains matched and missing skills. "
           "Scores are application guidance, not hiring predictions. Sample postings are synthetic examples.")

with st.sidebar:
    st.header("Settings")
    method = st.selectbox("Matching method", [m for m in LABELS if m in METHODS or m == "hybrid_no_semantic_skills"],
                          format_func=LABELS.get,
                          help="Used on the Matches tab. The Compare models tab runs every model.")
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
        st.text_input("Company (optional)", key="paste_company", placeholder="Acme Corp",
                      help="Hidden from the matcher so a company name is not mistaken for a skill "
                           "(for example, Figma the company vs. Figma the design tool).")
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
        snippet = " ".join(p.get("original", p["text"]).split())
        snippet = snippet[:80] + ("..." if len(snippet) > 80 else "")
        c1.markdown(f"**{p['id']}: {p['title']}**  \n{snippet}")
        c2.button("Remove", key=f"rm_{p['id']}", on_click=remove_posting, args=(p["id"],))
        found = sorted(S.extract_keywords(p["text"], "aliases"))
        if found:
            key = f"skills_{p['id']}"
            if key not in ss:
                ss[key] = [k for k in found if k not in p.get("ignore_skills", [])]
            c1.multiselect("Skills we found in this posting. Remove any that are not real requirements "
                           "(for example a company or product name).", found, key=key,
                           format_func=lambda k: vocab[k]["label"], on_change=set_ignored, args=(p["id"], found))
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

tab_matches, tab_compare = st.tabs(["Matches", "Compare models"])
with tab_matches:
    st.subheader("2. Best matches")
    if method in WEAK_MATCH and rows[0]["score"] < WEAK_MATCH[method]:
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
            if "title_similarity" in r:
                tw = R.DEFAULTS["title_weights"]
                st.caption(f"Score = {tw['skill_coverage']:.1f} x skill coverage ({r['skill_coverage']:.2f}) + "
                           f"{tw['text_similarity']:.1f} x text similarity ({r['semantic_similarity']:.2f}) + "
                           f"{tw['title_similarity']:.1f} x job title vs. your education/objective "
                           f"({r['title_similarity']:.2f})")
            elif "skill_coverage" in r:
                st.caption(f"Score = {params.get('hybrid_weight', 0.5):.1f} x skill coverage ({r['skill_coverage']:.2f}) + "
                           f"{1 - params.get('hybrid_weight', 0.5):.1f} x text similarity ({r['semantic_similarity']:.2f})")
            if "skill_coverage" in r:
                if not (r["matched_skills"] or r["missing_skills"]):
                    st.caption("No skills from our list were found in this posting, so skill coverage counts as 0 and "
                               "the score comes from text similarity only.")
            if mine and (r["matched_skills"] or r["missing_skills"]):
                st.caption("Skills are read from the posting text. If one looks wrong (for example a company or product "
                           "name), remove it under \"Your postings\" above.")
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
                    if "original" in p:
                        st.caption("Text used for matching: benefits, pay, and legal notices removed; company name "
                                   "hidden if you entered it.")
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

with tab_compare:
    render_compare(text, postings, my_ids)
