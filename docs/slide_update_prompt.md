# Prompt: update the Internship Match Tool slide deck

You are updating an existing PowerPoint deck for a university course presentation (COMP 365, Team 4) about the
"Internship Match Tool", an app that ranks internship postings for a student's resume. The project changed after
the deck was written. Update the deck so every claim and number matches the project as it is now.

## Rules

- Keep the deck's existing design: same theme, fonts, colors, small orange section label above each title,
  card and table styles, and the "Plain English:" caption style. New slides must look like the existing ones.
- Use only the numbers in this prompt. Do not round them differently, invent new ones, or add numbers that are
  not here. Scores are on a 0-1 scale; never present them as percentages.
- Write in plain English for a classroom audience. Explain any metric the first time it appears.
- Every slide has speaker notes written as natural spoken sentences. Update the notes along with the slide, in
  the same conversational style, and keep each slide's notes to roughly 30-45 seconds of speaking.
- Keep the flow: each slide's notes end with a sentence that leads into the next slide.
- Leave slides not mentioned below unchanged (for example a title slide or team slide).

## What changed in the project (context for you)

1. **Students can add their own postings.** A new "Your own postings (optional)" section lets a student paste a
   job ad (title, optional company, full text) or upload .pdf/.docx/.txt posting files, then rank against
   "Sample postings + mine" or "Only my postings". Each posting lists the skills found; the student can untick a
   wrong one (for example a product name), and the ranking ignores it.
2. **A real test set.** 34 real internship postings from 11 companies' public job boards (Anduril, Astranis,
   Coinbase, Figure AI, Lucid Motors, Lyft, Neuralink, Pinterest, Robinhood, Stripe, Tanium), covering all 12
   roles. Resumes are still the 24 synthetic test resumes. Relevance uses the same 0-3 rubric.
3. **Posting cleanup.** Before matching, the app removes benefits, pay, equal-opportunity and legal text, hides
   the company name if given, and reads required skills only from the job's requirement sections. Cleanup
   improved the hybrid by +0.04 nDCG@3 on real postings.
4. **New default method: "Hybrid + job title".** Score = 0.1 x skill coverage + 0.5 x Sentence-BERT meaning
   similarity + 0.4 x JobBERT-v2 similarity between the posting's job title and the student's goal and
   education lines. The original hybrid (0.2 x skill coverage + 0.8 x Sentence-BERT) is still in the app.
5. **Key finding: synthetic results overstate real accuracy.** On real postings the original hybrid falls from
   0.98 to 0.66 nDCG@3. The new method reaches 0.79.
6. **Ideas tested and dropped** (each measured on held-out companies): re-tuning the old weights on real data
   (worse), a pretrained cross-encoder model (much worse, -0.26), matching resume sentences to ad sentences (no
   gain), adding TF-IDF (no gain), and scoring postings with no recognized skills on meaning alone (worse,
   0.66 to 0.58).
7. Bug fixes found by testing with real ads and a real resume: resume summaries under headings like "PROFESSIONAL
   SUMMARY" are now read; pasted bullet lists without bullet symbols are no longer mistaken for headings.

## Slide-by-slide changes

### Slide "From resume to ranked matches" (label: HOW IT WORKS)

Change the four-step flow to five cards:

1. **Resume + postings**: "Resume as PDF, DOCX, or pasted text. Postings: our samples, or paste/upload your own."
2. **Clean the posting**: "Remove benefits, pay, and legal text; hide the company name; keep the requirements."
3. **Skill extraction**: "O\*NET/ESCO skill list + aliases + negation filter" (unchanged).
4. **Score every posting**: "0.1 x skill match + 0.5 x meaning match + 0.4 x job title vs. your goal"
5. **Top postings** (highlighted card): "Matched and missing skills, plus a weak-match warning."

Speaker notes:
"It comes down to five steps. First, a student adds a resume, and can also paste or upload real job postings
they're interested in. Second, we clean each posting: job ads are full of benefits, pay, and legal text, so we
strip that out and keep the requirements. Third, we pull out skills using a skill list, the other names each
skill goes by, and a filter that ignores phrases like 'no experience with.' Fourth, we score every posting. And
fifth, we show the best matches with matched and missing skills. Step four is where the AI comes in, so let's
look at what we compared."

### Slide "The AI we compared, in plain English" (label: THE AI WE COMPARED)

Keep the five rows, with two edits:

- Rename the current "Hybrid / OURS" row to **"Hybrid (original)"**, remove the OURS badge from it, keep
  "20% skill match + 80% Sentence-BERT meaning match", and change "Why we tried it" to "Best on our synthetic
  data."
- Add a sixth row, highlighted with the OURS badge: **"Hybrid + job title"**. What it is: "10% skill match + 50%
  meaning match + 40% job-title match (JobBERT-v2 compares the posting's title with the student's goal and
  degree)." Why we tried it: "Best on real postings; the job title says what the role really is."
- Add a small footnote: "Also tried and dropped: a pretrained cross-encoder model, which ranked much worse."

Speaker notes:
"Here are the approaches we tested. Keyword match, our baseline, checks whether an exact word like 'Python'
appears. TF-IDF compares the words two documents share. Sentence-BERT is an AI model that places every resume
and posting on a map, where similar meanings sit close together. JobBERT-v2 is a similar model trained on job
titles. Our original hybrid blended skill match with meaning match. Our final version adds one more signal: how
well the job title fits what the student says they want and what they study. All of these depend on a good
skill list."

### Slide "What a 'skill' is and where our list comes from" (label: OUR SKILL LIST)

Keep the slide. Add one line under "Together:":
"In job ads, we read skills only from the requirements sections, and students can remove a wrong one, like a
company's product name."

Add one sentence to the notes before the last line: "For job ads, we only read skills from the requirements, so
a company's product name in the 'About us' paragraph doesn't count as a skill."

### Slide "The data we tested on" (label: DATA)

Change to four stat cards:

- **60**: "synthetic resumes in 6 fields (36 dev / 24 test)"
- **36**: "mock postings for 12 roles"
- **34** (new): "real internship postings from 11 companies"
- **0-3**: "relevance score: 3 target role, 2 same field, 1 nearby field, 0 other"

Change the footer from "All resumes and postings are synthetic." to: "Resumes are synthetic. 34 postings are
real public job ads, used for testing only."

Speaker notes:
"We didn't have permission to use real resumes, and privacy matters, so we created synthetic ones: 60 resumes
across six fields, 36 for development and 24 held back for testing. We also wrote 36 mock postings. But
synthetic postings are too clean, so we collected 34 real internship ads from 11 companies' public job boards,
covering all 12 roles. Each resume and posting pair gets a relevance score from 0 to 3, where 3 means it's the
student's target role. That's enough setup. Let's see it running."

### Demo slide (the slide after DATA)

If the deck has a demo slide, change its notes to show the new flow: paste a real job posting into "Your own
postings", pick sample resume R008, and point out the "(your posting)" label and the score breakdown under the
match. If there is no demo slide, skip this.

### Slide "The hybrid ranks best: 0.98 vs 0.86 for the keyword baseline" (label: RESULTS: RANKING)

Keep the chart and numbers; they are correct for synthetic data. Change the label to **"RESULTS: SYNTHETIC
POSTINGS"**. Change the title to: **"On synthetic postings, the hybrid ranks best: 0.98 vs 0.86"**. Keep
"Why it wins" and the "Plain English" caption.

Change the last line of the notes to: "But these are postings we wrote ourselves. The real test is real job ads."

### NEW slide after it: "Real postings are harder" (label: RESULTS: REAL POSTINGS)

Title: **"On real job ads, adding the job title lifts accuracy from 0.66 to 0.79"**

Horizontal dot or bar chart in the same style as the synthetic results chart. nDCG@3 on 34 real postings, 24
test resumes (95% confidence interval in brackets where given):

| Method | nDCG@3 |
|---|---|
| Keyword only (baseline) | 0.56 (0.47-0.65) |
| Keyword + aliases | 0.57 (0.47-0.67) |
| Sentence-BERT | 0.59 (0.49-0.70) |
| JobBERT-v2 | 0.52 (0.43-0.61) |
| TF-IDF | 0.65 (0.55-0.75) |
| Hybrid (original) | 0.66 (0.57-0.75) |
| **Hybrid + job title (ours)** | **0.79 (0.71-0.86)** (highlight) |

Side panel, "What this means":
- "97% of the top-3 picks are in the student's field (P@3 0.97)."
- "Fair test, tuned and tested on different companies: 0.87 vs 0.70 for the original hybrid."
- "Synthetic scores were too optimistic: the original hybrid fell from 0.98 to 0.66."

Caption: "Plain English: the job title tells you what a role really is, even when the ad is long and full of
company text."

Speaker notes:
"Synthetic postings are clean, so we tested on 34 real internship ads. Every method dropped. Our original hybrid
went from 0.98 to 0.66, which tells us the synthetic numbers were too optimistic. The fix that worked was adding
the job title: comparing the posting's title with the student's goal and degree lifted the score to 0.79, and 97
percent of the top three picks were in the student's field. To make sure we weren't fooling ourselves, we also
tuned on some companies and tested on others, and it still scored 0.87, versus 0.70 for the original. So which
number should a student trust? That depends on the method."

### NEW slide: "Same resume, same posting, different scores" (label: MATCH SCORES)

Title: **"A match score only means something next to its method"**

Table: one synthetic test resume (R008, a back-end software student) against one real posting (Neuralink,
"Software Engineer Intern, Infrastructure"). Rank is among all 34 real postings.

| Method | Score | Rank of this posting |
|---|---|---|
| Keyword only | 0.14 | #10 |
| Keyword + aliases | 0.29 | #6 |
| TF-IDF | 0.05 | #12 |
| Sentence-BERT | 0.74 | #8 |
| JobBERT-v2 | 0.82 | #8 |
| Hybrid (original) | 0.65 | #6 |
| **Hybrid + job title** | **0.63** | **#2** (highlight) |

Side panel, "Why scores differ":
- "Each method measures something different: share of skills, shared words, or closeness in meaning."
- "Typical best score for a test resume: keyword + aliases 1.00, TF-IDF 0.11, Sentence-BERT 0.78, JobBERT 0.85,
  hybrid + title 0.65."
- "Higher isn't better: our method gives this posting a lower number but ranks it #2 instead of #6."

Caption: "Plain English: a match score is not a percentage. Compare postings using the same method, and trust
the order more than the number."

Speaker notes:
"Here's something that surprised us. We took one resume and one real posting and scored it with every method.
The numbers range from 0.05 to 0.82. Keyword matching gives 0.14, TF-IDF 0.05, JobBERT 0.82. None of these is a
percentage, and they can't be compared across methods. What matters is the ranking. Our method gives this
posting a lower number than the original hybrid, but ranks it second instead of sixth, which is where it
belongs for a back-end student. For our method, a top score around 0.6 to 0.8 is a strong match. Ranking is
only half the job, though. The skills have to be right too."

### Slide "Skill F1 0.95, beating our 0.70 target" (label: RESULTS: SKILLS)

No changes.

### Slide "We tried to break it" (label: STRESS TESTS)

Keep the table. Two edits:
- In the keyword-stuffing row, change "0.37, below every real test resume (0.69-0.84)" to "0.37 (hybrid+title:
  0.38), below every test resume".
- In the off-field row, change the Hybrid cell to "Top score 0.34 (hybrid+title: 0.29) -> weak-match warning".

Add one sentence to the notes after the nursing-student sentence: "Our new method keeps both protections: a
keyword-stuffed list scores 0.38, and the nursing resume 0.29, both below its warning line of 0.45."

### Slide "What we know, and what we don't" (label: LIMITATIONS AND RESPONSIBLE AI)

Replace the Limitations list with:
- "Resumes are synthetic; postings are now real (34 ads)"
- "Relevance from a rubric, not human ratings"
- "Small test set: 24 resumes, 34 real postings"
- "Job-title match helps less when a resume has no objective (0.79 instead of 0.87 on held-out companies)"
- "Doesn't check eligibility (degree level, graduation date)"
- "Misses typos like 'Pyhton'"

Responsible AI: keep all bullets, and add "Shows matched and missing skills, so the score can be checked".

Change "Next steps" to: "real, consented resumes + human relevance ratings; run the 10-student usability
study; grow the real posting set."

Speaker notes:
"We want to be upfront about our limits. Our postings are now real, but our resumes are still synthetic, and
relevance comes from a rubric, not real people. The job-title signal works best when a resume states a goal;
without one, its advantage is smaller. And the tool doesn't check eligibility, like whether a role needs a
graduate student. On responsible AI: the tool gives guidance, not hiring decisions. It stores no resumes, shows
which skills matched so you can check its work, warns when matches are weak, and resists keyword stuffing. We
built it with help from Claude, an AI assistant, and disclosed that under the course's AI policy. Next: real,
consented resumes, human ratings, and our usability study. None of this would exist without the whole team."

## Final check

Before finishing, list each slide you changed and confirm that every number on it appears in this prompt.
