# Internship Match Tool (COMP 365, Team 4)

Ranks internship postings for one student resume, explains which skills matched and which are missing,
and compares six matching methods against the Checkpoint 1 keyword baseline.

> All bundled resumes and the 36 sample postings are synthetic; no real applicant is represented. A separate
> test set of 34 real, publicly posted internship ads (`data/real/`) is used for evaluation only. Scores are
> application guidance, not hiring predictions. Relevance labels come from a fixed rubric, not human raters.

## Quick start

```
pip install -r requirements.txt          # Python 3.10+; tested on 3.13, CPU only
streamlit run app.py                     # web app: add your own postings, upload/paste a resume, see top matches
python matcher.py --resume-id R008       # command line, hybrid_title method (default), JSON output
python matcher.py --resume-file my_resume.pdf --method keyword_alias
python -m unittest discover -s tests     # 12 tests
python scripts/evaluate.py --stage cp3   # reproduces results/cp3/metrics.json (about 2 minutes)
python scripts/evaluate_synthetic_extra.py   # synthetic results for hybrid_title -> results/synthetic_extra/
python scripts/evaluate_real.py          # real-postings test set -> results/real/metrics.json (about 8 minutes)
python scripts/experiments_real.py      # accuracy experiments, company-split -> results/real/experiments.json
python scripts/experiments_real.py --no-objective   # same with resume Objective lines removed
```
The first run downloads two models from Hugging Face (about 90 MB and 440 MB).

To rank real internships, use **Your own postings (optional)** at the top of the app: paste a job title and the
full ad (copied from Handshake, LinkedIn, or a company site), or upload one or more .pdf/.docx/.txt posting files
(the file name becomes the title). Postings need at least 30 words. Each gets an id (P001, P002, ...) and is
marked "(your posting)" in the results. Before matching, the app removes benefits, pay, equal-opportunity and
legal text and, if a company name is entered, hides it so it is not read as a skill (see `im/postings.py`).
Under each added posting, the skills found are listed; untick any that are not real requirements (for example
a product name) and the ranking ignores them. Choose **Rank against: Sample postings + mine** or **Only my postings**.
Added postings last for the browser session only and are not saved to disk.

After a resume is added, results appear in two tabs. **Matches** is the ranked list for the method chosen in the
sidebar. **Compare models** (for demos) has two sections:
* **This resume, every model**: the current resume ranked against the current posting set by all seven methods,
  with each model's top 3 (scores in small gray text, since each model scores on its own scale). For a sample
  resume, a column shows whether each model's top pick is in the resume's target role or field, using the
  labels in `data/postings.json` and `data/real/labels.csv`.
* **How each model performed overall**: nDCG@3 with 95% confidence intervals for real (34) or synthetic (36)
  postings, read from `results/real/metrics.json`, `results/cp3/metrics.json`, and
  `results/synthetic_extra/metrics.json` (methods added after Checkpoint 3, same protocol), plus a table with P@3 and
  target-at-rank-1, and an expander with the company-split fair test from `results/real/experiments*.json`.
  Nothing is hard-coded; if a results file is missing the tab says so.

## What is in the box

| Path | What it does |
|---|---|
| `app.py` | Streamlit app: paste or upload your own postings (.pdf/.docx/.txt) to rank alongside or instead of the samples; resume by upload (.pdf/.docx/.txt), pasted text, or a sample; Matches tab (top matches, evidence, what to learn next, 1-5 rating form); Compare models tab (every model's top 3 for this resume, saved overall results). JSON posting upload is under "Advanced" in the sidebar |
| `matcher.py` | Command-line ranking for one resume |
| `im/skills.py` | Skill extraction: literal keywords, aliases, negation filter, Sentence-BERT semantic matching |
| `im/rank.py` | Ranking methods (see below) and the resume headline used by `hybrid_title` |
| `im/postings.py` | Cleans real job ads: drops boilerplate sections and lines, masks the company name, extracts requirement sections |
| `im/io.py` | Reads .txt, .pdf (pypdf), .docx (python-docx) |
| `scripts/skill_spec.py` | Hand-written skill list, aliases, and held-out paraphrases |
| `scripts/build_vocabulary.py` | Builds `data/vocabulary.json` from the spec + O*NET 30.0 + ESCO API |
| `scripts/generate_data.py` | Builds 60 resumes, 36 postings, and relevance labels (seed 365) |
| `scripts/fetch_real_postings.py` | Downloads the real postings listed in `data/real/labels.csv` (Greenhouse public job-board API); keeps saved copies of closed ads |
| `scripts/evaluate_real.py` | Ranking on the real postings, raw vs cleaned text, weak-match cutoff check |
| `scripts/experiments_real.py` | Accuracy experiments with tuning and testing split by company and by resume split |
| `scripts/evaluate_synthetic_extra.py` | Synthetic-set results for methods added after Checkpoint 3 (`hybrid_title`), same protocol as `evaluate.py` |
| `scripts/evaluate.py` | Skill P/R/F1 and ranking P@3, nDCG@3, Hit@1, bootstrap CIs, ablation, error list |
| `scripts/stress_test.py` | Red-team cases: negation, keyword stuffing, off-domain resume, typos, paraphrase-only |
| `scripts/make_figures.py` | Black-and-white report figure; app screenshot |
| `usability/` | Study protocol and analysis script for the 10-student rating study (not yet run) |
| `results/cp1`, `results/cp2`, `results/cp3` | Saved outputs at each checkpoint |
| `results/real` | Real-postings test set results |

## Data

* **Skill vocabulary (71 skills, 208 aliases).** 46 skills are tied to exact O*NET 30.0 Technology Skills
  names (for example "Dassault Systemes SolidWorks"); 20 concept skills add labels from ESCO (for example
  "utilise machine learning"); the rest are team-curated. Raw O*NET files and ESCO API responses are cached
  in `data/sources/`. O*NET is CC BY 4.0 (onetcenter.org). ESCO is published by the European Commission.
* **60 synthetic resumes** across 6 fields (software, data, cybersecurity, business, mechanical,
  electrical) and 12 target sub-roles: 36 development, 24 test. Test resumes use separate sentence
  templates and separate paraphrases, so tuning on development never sees test wording.
  Skill mentions use canonical names (194), aliases (203), or paraphrases outside the vocabulary (39).
  18 resumes include a skill the student says they do not have; 12 include a cross-field project.
* **36 synthetic postings** (3 per sub-role), each listing 5 required and 1 preferred skill.
* **34 real internship postings** (`data/real/`, retrieved 2026-12-01) from 13 companies' public job boards
  (Greenhouse Job Board API), 2-3 per sub-role. No SOC (monitoring/incident response) internship was found, so the
  one SOC-labeled posting is a policy/risk security role. Field and sub-role labels in `data/real/labels.csv` are
  drafts until a team member fills in `confirmed_by`. Ads were checked for personal contact details (none; only
  company role inboxes). Ad text belongs to the employers and is kept for course evaluation only.
* **Relevance rubric** (`data/relevance.json`): 3 = posting is the student's target sub-role, 2 = same field,
  1 = adjacent or secondary field, 0 = other. A posting counts as relevant for P@3 when grade >= 2.

## Methods

| Method | Score |
|---|---|
| `keyword_literal` (CP1 baseline) | share of posting skills found by exact skill name |
| `keyword_alias` | same, with aliases and a negation filter ("no experience with X") |
| `tfidf` | TF-IDF cosine similarity, word 1-2 grams |
| `sbert` | Sentence-BERT `all-MiniLM-L6-v2` cosine similarity of mean clause embeddings |
| `jobbert` | Same with `TechWolf/JobBERT-v2` |
| `hybrid_title` (default in the app and CLI) | 0.1 x skill coverage (requirement sections) + 0.5 x Sentence-BERT + 0.4 x JobBERT-v2 similarity of posting title and resume headline (objective + education lines); weights tuned on development resumes x real postings |
| `hybrid` | 0.2 x skill coverage + 0.8 x Sentence-BERT similarity (weight tuned on development) |
| `hybrid_no_semantic_skills` | ablation: hybrid with keyword-only skill coverage |

Semantic skill extraction masks keyword hits, slides 6-word windows over the rest of the text, and gives
each window to its single closest skill if cosine >= 0.70 (threshold tuned on development F1).

## Results on the 24 test resumes (results/cp3/metrics.json)

| Method | P@3 | nDCG@3 (95% CI) | Target at rank 1 |
|---|---|---|---|
| Keyword, literal (baseline) | 0.92 | 0.86 (0.81-0.90) | 0.83 |
| Keyword + aliases + negation | 0.99 | 0.93 (0.88-0.98) | 0.92 |
| TF-IDF | 0.93 | 0.82 (0.75-0.89) | 0.83 |
| Sentence-BERT | 0.89 | 0.81 (0.72-0.89) | 0.75 |
| JobBERT-v2 | 0.93 | 0.87 (0.79-0.93) | 0.79 |
| **Hybrid** | **1.00** | **0.98 (0.94-1.00)** | **0.96** |

Hybrid minus keyword+aliases: +0.043 nDCG@3, paired bootstrap 95% CI 0.016 to 0.079 (6 wins, 18 ties, 0 losses).

Skill extraction (micro F1): literal 0.77, aliases 0.93, aliases + negation 0.95, + semantic 0.95.
Negation filter removes all 6 false positives from "no experience with X" sentences.
At the tuned threshold the semantic layer recovers 1 of 15 paraphrase-only skills; at 0.55 it recovers 7 of 15
with F1 0.956, but that threshold was not chosen by development data, so it is reported only as sensitivity.

## Results on 34 real postings (results/real/metrics.json)

Same 24 test resumes and rubric; postings are real ads. "Cleaned" = boilerplate removed and company name masked,
as the app does. Nothing was re-tuned.

| Method | nDCG@3 raw | nDCG@3 cleaned (95% CI) | P@3 cleaned | Target at rank 1 cleaned |
|---|---|---|---|---|
| Keyword, literal (baseline) | 0.56 | 0.56 (0.47-0.65) | 0.61 | 0.50 |
| Keyword + aliases + negation | 0.57 | 0.57 (0.47-0.67) | 0.57 | 0.46 |
| TF-IDF | 0.69 | 0.65 (0.55-0.75) | 0.71 | 0.58 |
| Sentence-BERT | 0.60 | 0.59 (0.49-0.70) | 0.68 | 0.50 |
| JobBERT-v2 | 0.63 | 0.52 (0.43-0.61) | 0.62 | 0.38 |
| Hybrid | 0.62 | 0.66 (0.57-0.75) | 0.69 | 0.58 |
| **Hybrid + title (`hybrid_title`)**\* | **0.78** | **0.79 (0.71-0.86)** | **0.97** | **0.71** |

\* Weights were tuned on development resumes against these same 34 postings, so this row is optimistic; the
company-split experiments below are the fair comparison.

* Every method drops sharply from the synthetic set (hybrid 0.98 to 0.62-0.66; `hybrid_title` 0.89 to 0.78-0.79): the synthetic results overstate
  real-world accuracy.
* Cleaning helps the hybrid: +0.040 nDCG@3, paired bootstrap 95% CI 0.002 to 0.078 (12 wins, 9 ties, 3 losses).
  The gain comes from removing boilerplate (+0.046); masking the company name alone is not significant (+0.011).
  Cleaning lowers JobBERT used alone (0.63 to 0.52); the app cleans postings because both hybrids gain from it.
* On cleaned postings the hybrid beats keyword + aliases (+0.090, CI 0.038 to 0.148) but ties TF-IDF (+0.011).
* Weak-match cutoffs still separate cases on real postings: hybrid top scores for test resumes were
  0.69-0.83 (cutoff 0.50), `hybrid_title` 0.59-0.78 (cutoff 0.45); the off-domain
  (nursing) resume scored 0.30 and 0.27.
* Tried and rejected: scoring postings with no recognized skills on text similarity alone, instead of counting
  skill coverage as 0. It lowered hybrid nDCG@3 on real postings (0.66 to 0.58) because skill-free postings then
  outranked postings whose skills were only partly matched; synthetic results were unchanged. Not adopted.
* Skill-vocabulary errors seen in real ads: company and product names read as skills (Figma, FigJam); a shared
  Anduril company paragraph adds "networking" to all 5 Anduril ads; "R/C" (radio control) matches R and C.
  6 of 34 ads have 0-1 recognized skills (3 have none); legal, compliance, and iOS skills are outside the
  71-skill list.

### Accuracy experiments (results/real/experiments.json)

Postings split by company into two halves; blend weights tuned with the 36 development resumes on one half and
tested with the 24 test resumes on the other half, then swapped (48 test values). Change in nDCG@3 against the
current hybrid, paired bootstrap 95% CI. "No objective" removes every resume's Objective line, because the
synthetic objectives name the target role that the relevance labels are built from.

| Variant | With objective | No objective |
|---|---|---|
| Current hybrid, weight re-tuned on real data | -0.036 (-0.070 to -0.008) | -0.021 |
| Skills from requirement sections only | -0.034 (about the same as re-tuning; no ranking gain) | -0.031 |
| Match resume sentences to closest ad sentences | -0.062 (-0.129 to 0.005) | -0.066 |
| + TF-IDF | +0.011 (-0.043 to 0.068) | -0.002 |
| Pretrained cross-encoder (ms-marco MiniLM) alone | -0.260 (-0.343 to -0.176) | -0.382 |
| **+ JobBERT title vs resume headline (`hybrid_title`, variant L)** | **+0.162 (0.111 to 0.217)** | **+0.083 (0.027 to 0.140)** |
| All features, rescaled per resume (variant K) | +0.190 (0.130 to 0.255) | +0.111 (0.051 to 0.177) |

* Variant L's test nDCG@3 is 0.866 with objectives and 0.785 without (current hybrid: 0.705 and 0.702).
* Only the job-title signal helps. Its gain halves without objectives and is still significant, but synthetic
  resumes state their field cleanly; it must be confirmed on real resumes.
* `hybrid_title` is worse on the synthetic test set (nDCG@3 0.89 vs 0.98; P@3 1.00 for both),
  but it is the app's default because the app is meant for real postings; `hybrid` remains selectable.
* Variant K scores a little higher but rescales scores per resume (the top posting always scores 1.0), which
  would break the weak-match warning; L keeps absolute scores. `hybrid_title` weak-match cutoff: 0.45 (test
  resume top scores 0.59-0.78 on real postings; off-domain 0.27; keyword stuffing 0.38).
* Re-tuning the existing weight on real data made results worse on held-out companies, a sign of how little
  tuning 17 postings per half supports.
* Reading skills from requirement sections removes the Anduril "networking" error and other intro/product
  mentions without changing rankings; `hybrid_title` uses it. Short lines count as headings only if they look
  like one (colon, Title Case, ALL CAPS, or a known heading), so bullet lists pasted without bullets are kept. Students can also untick wrong skills in the app.

## Known limitations

* Synthetic data written by one generator; the domains are cleanly separated, which flatters every method.
  The real-postings set confirms this (see above), but it still uses synthetic resumes and rubric labels; results
  must be confirmed on real, consented resumes with human relevance ratings.
* The ablation shows the hybrid's gain comes from blending keyword coverage with Sentence-BERT similarity,
  not from semantic skill extraction.
* Keyword methods reward keyword stuffing (a list of skill names scores 1.0); the hybrid does not (0.37).
* Misspellings ("Pyhton") are missed by keywords. Proficiency level is ignored.
* Usability study (10 testers, clarity >= 4/5) has not been run; the app and protocol are ready.

## Provenance and AI assistance
Built for COMP 365 (AI-use mode: Green). Code was written with help from Claude (Anthropic), an AI assistant;
see the team's separate AI assistance disclosure. Libraries: sentence-transformers, PyTorch, scikit-learn,
NumPy, pypdf, python-docx, Streamlit, Matplotlib. Models: sentence-transformers/all-MiniLM-L6-v2 (Apache 2.0),
TechWolf/JobBERT-v2 (MIT). References: Reimers and Gurevych (2019) Sentence-BERT; O*NET 30.0; ESCO.
