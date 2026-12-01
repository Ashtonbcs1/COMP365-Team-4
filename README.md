# Internship Match Tool (COMP 365, Team 4)

Ranks internship postings for one student resume, explains which skills matched and which are missing,
and compares six matching methods against the Checkpoint 1 keyword baseline.

> All bundled resumes and postings are synthetic. No real applicant or employer is represented. Scores are
> application guidance, not hiring predictions. Relevance labels come from a fixed rubric, not human raters.

## Quick start

```
pip install -r requirements.txt          # Python 3.10+; tested on 3.13, CPU only
streamlit run app.py                     # web app: add your own postings, upload/paste a resume, see top matches
python matcher.py --resume-id R008       # command line, hybrid method, JSON output
python matcher.py --resume-file my_resume.pdf --method keyword_alias
python -m unittest discover -s tests     # 8 tests
python scripts/evaluate.py --stage cp3   # reproduces results/cp3/metrics.json (about 2 minutes)
```
The first run downloads two models from Hugging Face (about 90 MB and 440 MB).

To rank real internships, use **Your own postings (optional)** at the top of the app: paste a job title and the
full ad (copied from Handshake, LinkedIn, or a company site), or upload one or more .pdf/.docx/.txt posting files
(the file name becomes the title). Postings need at least 30 words. Each gets an id (P001, P002, ...) and is
marked "(your posting)" in the results. Choose **Rank against: Sample postings + mine** or **Only my postings**.
Added postings last for the browser session only and are not saved to disk.

## What is in the box

| Path | What it does |
|---|---|
| `app.py` | Streamlit app: paste or upload your own postings (.pdf/.docx/.txt) to rank alongside or instead of the samples; resume by upload (.pdf/.docx/.txt), pasted text, or a sample; top matches; evidence; what to learn next; 1-5 rating form. JSON posting upload is under "Advanced" in the sidebar |
| `matcher.py` | Command-line ranking for one resume |
| `im/skills.py` | Skill extraction: literal keywords, aliases, negation filter, Sentence-BERT semantic matching |
| `im/rank.py` | Six ranking methods (see below) |
| `im/io.py` | Reads .txt, .pdf (pypdf), .docx (python-docx) |
| `scripts/skill_spec.py` | Hand-written skill list, aliases, and held-out paraphrases |
| `scripts/build_vocabulary.py` | Builds `data/vocabulary.json` from the spec + O*NET 30.0 + ESCO API |
| `scripts/generate_data.py` | Builds 60 resumes, 36 postings, and relevance labels (seed 365) |
| `scripts/evaluate.py` | Skill P/R/F1 and ranking P@3, nDCG@3, Hit@1, bootstrap CIs, ablation, error list |
| `scripts/stress_test.py` | Red-team cases: negation, keyword stuffing, off-domain resume, typos, paraphrase-only |
| `scripts/make_figures.py` | Black-and-white report figure; app screenshot |
| `usability/` | Study protocol and analysis script for the 10-student rating study (not yet run) |
| `results/cp1`, `results/cp2`, `results/cp3` | Saved outputs at each checkpoint |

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

## Known limitations

* Synthetic data written by one generator; the domains are cleanly separated, which flatters every method.
  Results must be confirmed on real, consented resumes and real postings with human relevance ratings.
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
