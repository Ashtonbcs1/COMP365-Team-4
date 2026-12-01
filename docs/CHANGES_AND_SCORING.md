# Internship Match Tool: what changed and how a match score is computed

COMP 365, Team 4. This document records the changes made after Checkpoint 3 and explains, step by step, how
the app turns a resume and a posting into a match score. Numbers come from `results/real/metrics.json`,
`results/real/experiments.json`, `results/real/experiments_no_objective.json` and `results/cp3/metrics.json`.

## 1. Summary

- Students can now rank **their own postings** (paste or upload), not only our 36 synthetic samples.
- We built a **real test set of 34 internship postings** from 11 companies. It showed that our synthetic results
  were optimistic: the original hybrid fell from nDCG@3 0.98 (synthetic) to 0.66 (real).
- A new default method, **Hybrid + job title** (`hybrid_title`), reaches **0.79** on real postings (0.87 when
  tuned and tested on different companies). On synthetic postings it scores 0.89, lower than the original 0.98,
  so the original hybrid stays available in the app.
- Several ideas were tested properly and **rejected**; they are listed in section 5 so the presentation can say
  what did not work as well as what did.

## 2. What changed

### App (`app.py`)

| Change | Details |
|---|---|
| "Your own postings (optional)" section | Above "1. Add a resume". Paste form (Job title, Company (optional), Posting text) or upload .pdf/.docx/.txt files (file name becomes the title). Postings get ids P001, P002, ... and are kept for the browser session only. |
| Posting list | Each added posting shows its title, first 80 characters, a Remove button, and the skills found. Unticking a skill makes the ranking ignore it (for example a product name such as FigJam). "Clear all" empties the list. |
| Rank against | Radio choice: "Sample postings + mine" (default) or "Only my postings". The second shows an info message and stops if no postings were added. |
| Validation | Postings under 30 words are rejected with a message. A posting with no recognized skills shows: "We didn't recognize any skills in this posting, so its score will rely on text similarity only." |
| Match cards | "(your posting)" after the title of student-added postings; a line showing how the score was computed; a note if no skills were found. |
| Default method | "Hybrid + job-title match (recommended)". The original hybrid is still in the menu. |
| Weak-match warning | Per method: 0.50 for the original hybrid, 0.45 for hybrid + title. |
| JSON upload | Moved into a collapsed sidebar expander, "Advanced: upload postings as JSON". |

### Matching code

| File | Change |
|---|---|
| `im/postings.py` (new) | Cleans real job ads: removes benefits, pay, equal-opportunity, legal and recruiting-scam text; replaces the company name with "the company"; extracts the requirement sections (Responsibilities, Qualifications, Requirements, Nice to have, ...). |
| `im/rank.py` | New method `hybrid_title`; `resume_headline()` finds the student's goal and education lines; postings can carry `ignore_skills`; skills can be read from requirement sections only. The original methods are unchanged, and all synthetic results reproduce exactly. |
| `matcher.py` | Command-line default is now `hybrid_title`. |

### Data, scripts, results

| Path | What it is |
|---|---|
| `data/real/labels.csv` | 34 real postings with field and sub-role labels (drafts: a teammate should confirm them and fill in `confirmed_by`). |
| `data/real/postings.json` | Text of the 34 postings, retrieved 2026-12-01 from public Greenhouse job boards. Checked for personal contact details (none). |
| `scripts/fetch_real_postings.py` | Re-downloads the postings; keeps saved copies of ads that have closed. |
| `scripts/evaluate_real.py` | All methods on the real postings, raw vs cleaned text, weak-match check. |
| `scripts/experiments_real.py` | Accuracy experiments with tuning and testing on different companies. |
| `scripts/evaluate_synthetic_extra.py` | Synthetic-set results for `hybrid_title`, same protocol as `evaluate.py`; written to `results/synthetic_extra/`. |
| `results/real/` | Outputs of the two scripts above. |
| `tests/test_matcher.py` | 13 tests (was 8): posting cleanup, company masking, ignored skills, resume headline, pasted lists without bullets. |

### Bugs found and fixed while testing with real ads and a real resume

- A resume's "PROFESSIONAL SUMMARY" section and a goal sentence that wraps across lines ("Seeking a Summer 2027
  Data Science internship") were not read, so the job-title comparison only saw "B.S. Computer Science".
- Job ads pasted from a web page lose their bullet symbols; short list items were mistaken for headings and the
  rest of the requirements list was skipped (one ad showed only Python and SQL instead of six skills).
- "Additional Compensation" and similar pay headings were not recognized as boilerplate.

## 3. How a match score is computed (default method: Hybrid + job title)

**Match score = 0.1 x skill coverage + 0.5 x text similarity + 0.4 x title similarity**

Each part is between 0 and 1, so the score is too. The three weights were chosen by testing every combination
in steps of 0.1 on the 36 development resumes against the real postings. The test resumes were never used.

### Step 0: clean the posting

Benefits, pay ranges, equal-opportunity statements, legal notices and recruiting-scam warnings are removed. If
the student typed the company name, it is replaced with "the company".

### Step 1: skill coverage (weight 0.1)

1. **Resume skills.** The resume is searched for the 71 skills in our list and their 208 other names
   ("spreadsheets" counts as Excel). Clauses such as "no experience with Python yet" are ignored. A Sentence-BERT
   pass adds skills described in other words when the similarity is high enough (threshold tuned on development
   data).
2. **Posting skills.** The same list is searched, but only in the job's requirement sections (tasks,
   qualifications, nice-to-haves). The company intro and product descriptions are skipped. Skills the student
   unticked are removed.
3. **Coverage** = (posting skills the resume has) / (all posting skills). If the posting has no recognized
   skills, coverage is 0.

The weight is small because the 71-skill list misses many real requirements (legal, compliance, iOS), and
because an ad that names only one skill can give 1/1 = 100% coverage.

### Step 2: text similarity (weight 0.5)

Sentence-BERT (`all-MiniLM-L6-v2`) turns each clause of the resume and of the cleaned posting into a list of
numbers that captures its meaning. Each document's clause vectors are averaged into one vector, and the score is
the cosine similarity of the two vectors: 1 means the same meaning, 0 means unrelated. In practice, scores bunch
up: a back-end resume scores 0.74 against a back-end ad but still 0.71 against a mechanical engineering ad,
because resumes and job ads share a lot of career vocabulary. Only fully off-field text (the nursing resume)
drops to about 0.4. That is why text similarity alone ranks poorly and the other two parts matter.

### Step 3: title similarity (weight 0.4)

1. **Resume headline.** The tool collects goal sentences ("Seeking a back-end internship", "Interested in data
   science roles"), then the Summary/Objective/Profile section and the education lines (degree, major,
   coursework). The name, email and phone header is skipped. Up to 60 words are kept.
2. **JobBERT-v2**, a model trained on millions of job titles, turns the headline and the posting's job title into
   vectors. The score is their cosine similarity.

This is the signal that improved real-posting accuracy the most: a job title says what the role is, even when
the ad around it is long and full of company text.

### Worked example

Synthetic test resume R008 (a back-end software student; headline: "Interested in server-side development roles
for summer. B.S. Software Engineering ... Coursework: Operating Systems, Software Engineering, Web
Programming.") against Neuralink's real posting "Software Engineer Intern, Infrastructure":

| Part | Value | Why |
|---|---|---|
| Skill coverage | 0.286 | The posting asks for 7 skills (AWS, C, C++, Docker, Linux, networking, Python); the resume has 2 (AWS, Linux). |
| Text similarity | 0.739 | Both describe server-side software work. |
| Title similarity | 0.572 | "Software Engineer Intern, Infrastructure" vs "server-side development ... Software Engineering". |
| **Score** | **0.1 x 0.286 + 0.5 x 0.739 + 0.4 x 0.572 = 0.63** | Ranked #2 of 34 real postings. |

The original hybrid gives the same pair 0.2 x 0.286 + 0.8 x 0.739 = **0.65**, a higher number, but ranks it
only #6; its top three for this resume are all security postings.

### What a score means

- It is **not a percentage** and not a probability of being hired.
- For the default method, the best match for a test resume usually scores **0.59-0.78** on real postings.
  About 0.6-0.8 is a strong match.
- Below **0.45** the app shows a weak-match warning. An off-field resume (nursing student) scores 0.27-0.29;
  a keyword-stuffed list of skill names scores 0.38.
- Compare scores only within the same method, and trust the order more than the exact number.

## 4. Why different methods give different scores

Each method measures something different, so the same resume and posting get very different numbers:

| Method | Score formula | R008 vs Neuralink Infrastructure | Typical best score (24 test resumes, real postings) |
|---|---|---|---|
| Keyword only (baseline) | share of the posting's skills found by exact name | 0.14 (#10) | 0.75 |
| Keyword + aliases | same, with other names and the negation filter | 0.29 (#6) | 1.00 |
| TF-IDF | cosine of word-frequency vectors, rare words weigh more | 0.05 (#12) | 0.11 |
| Sentence-BERT | cosine of meaning vectors | 0.74 (#8) | 0.78 |
| JobBERT-v2 | same with a job-title model | 0.82 (#8) | 0.85 |
| Hybrid (original) | 0.2 x skill coverage + 0.8 x Sentence-BERT | 0.65 (#6) | 0.74 |
| **Hybrid + job title** | 0.1 x skills + 0.5 x Sentence-BERT + 0.4 x title | **0.63 (#2)** | 0.65 |

Why the ranges differ:
- **Keyword methods** are fractions of a short skill list, so a resume easily covers all of a posting's 1-3
  recognized skills: 1.00 is common and says little.
- **TF-IDF** only counts exact shared words; long, differently worded documents share few rare words, so its
  scores are tiny even for good matches.
- **Sentence-BERT and JobBERT** place everything in a shared "meaning space" where even unrelated career
  documents are fairly close, so scores bunch up between about 0.7 and 0.9 and the differences are small
  (JobBERT gives R008 0.75 even for a mechanical engineering ad).
- **The hybrids** average parts with different ranges, so their scores sit in between.

## 5. Results

### Ranking accuracy (nDCG@3: are the top three picks good and in the right order; 1.0 = perfect)

| Method | Synthetic postings (36) | Real postings (34, cleaned) |
|---|---|---|
| Keyword only (baseline) | 0.86 | 0.56 |
| Keyword + aliases | 0.93 | 0.57 |
| TF-IDF | 0.82 | 0.65 |
| Sentence-BERT | 0.81 | 0.59 |
| JobBERT-v2 | 0.87 | 0.52 |
| Hybrid (original) | **0.98** | 0.66 |
| Hybrid + job title | 0.89 | **0.79** (95% CI 0.71-0.86) |

On real postings, Hybrid + job title puts a posting from the student's field in 97% of top-3 slots (P@3 0.97)
and the exact target role first 71% of the time.

The real-postings weights were tuned on these same 34 postings (with development resumes), so 0.79 is slightly
optimistic. The fair test tunes on one half of the companies and tests on the other half: **0.866 vs 0.705** for
the original hybrid, a gain of +0.16 (95% CI 0.11 to 0.22). Synthetic resumes have an "Objective" line naming the
target role; with it removed, the scores are **0.785 vs 0.702** (+0.08, CI 0.03 to 0.14). That is the more
realistic estimate.

### What else we tried (change in nDCG@3 vs the original hybrid, tested on held-out companies)

| Idea | Result | Kept? |
|---|---|---|
| Clean postings (remove boilerplate, hide company name) | +0.04 (CI 0.002 to 0.078) on the full real set | Yes |
| Read posting skills only from requirement sections | No ranking change; removes false skills from company intros | Yes (for explanations) |
| Add job title vs resume headline | +0.16 (+0.08 without objectives) | Yes, new default |
| Re-tune the original hybrid's weight on real data | -0.04 (CI -0.07 to -0.01) | No |
| Match each resume sentence to the closest ad sentence | -0.06, not significant | No |
| Add TF-IDF to the blend | +0.01, not significant | No |
| Pretrained cross-encoder (ms-marco MiniLM) | -0.26 | No |
| Score postings with no recognized skills on meaning alone | Real hybrid 0.66 to 0.58 | No |

## 6. Known issues and open items

- **Labels need a teammate's check.** `data/real/labels.csv` has draft labels; three are flagged: X003 (iOS,
  labeled frontend), X013 (security policy role, labeled SOC), X020 (supply chain ad that reads partly technical).
- **Resumes are still synthetic.** The job-title gain must be confirmed on real, consented resumes.
- **Eligibility is not checked:** degree level, graduation date and work authorization are ignored.
- **Small skill denominators:** an ad with one recognized skill can give 100% coverage (R008's top real result
  is a Cloud Security posting that names only AWS). The low 0.1 weight limits the effect.
- **Skill list gaps:** legal, compliance and iOS skills are missing; product names that are also skills (Figma,
  FigJam) can still appear, which students can untick.

## 7. Reproduce

```
python -m unittest discover -s tests          # 13 tests
python scripts/evaluate.py --stage cp3        # synthetic results (unchanged)
python scripts/evaluate_synthetic_extra.py   # synthetic results for hybrid_title
python scripts/evaluate_real.py               # real postings -> results/real/metrics.json
python scripts/experiments_real.py            # company-split experiments
python scripts/experiments_real.py --no-objective
```
