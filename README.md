# Internship Match Tool — Team 4 checkpoint prototype

This is a newly prepared, executed baseline artifact for COMP 365. It is not evidence of earlier team implementation or verified contributions by individual teammates. Assigned roles come from the pitch; completed contributions must be reviewed by the team. All 50 resume records are synthetic templates, and all 20 postings are mock vacancies. No real applicant or employer is represented. These compact resume fixtures do not establish realistic diversity or fulfill independent human review.

## Run locally
Requires Python 3.10+; uses only Python standard-library modules. No pip install, account, API key, external service, or model download is needed.

Unzip, open a terminal in the internship_match folder, and run:

    python matcher.py --resume-id R007
    python matcher.py --resume-id R007 --mode aliases
    python evaluate.py
    python -m unittest discover -p "test_*.py"

To use a resume that you have permission to process, save it as a UTF-8 text file:

    python matcher.py --resume-file my_resume.txt --mode aliases

The program accepts plain text, not PDF/DOCX. It prints a JSON response with three ranked mock postings, coverage scores, matched skills, and missing skills. For custom postings, use --postings your_postings.json; supply an array of objects with id, title, and text. Empty inputs return zero-coverage matches, not recommendations; users should reject empty or uninformative inputs.

## Included files
- matcher.py: literal skill matching and curated alias normalization.
- generate_data.py: deterministic synthetic fixture generator (seed 365); rerunning overwrites data files.
- evaluate.py: regenerates results/metrics.json and results/per_resume.csv.
- test_matcher.py: five tests, including a documented negation limitation.
- data/resumes.json: 50 distinct text records, five broad domains, 30 development and 20 test IDs.
- data/postings.json: 20 mock postings (four per domain).
- data/vocabulary.json: hand-defined demonstration vocabulary and aliases; NOT an O*NET or ESCO export.
- results/: actual executed output, sample rankings, chart, per-record diagnostics, and test log.

## Scoring and evaluation
Score = number of matching canonical skills / number of recognized posting skills. Higher coverage sorts first; ties sort by posting ID. Scores are not hiring probabilities. Literal mode uses canonical names; aliases mode recognizes listed alternative spellings. Neither mode uses embeddings or a learned model.

Skill precision/recall/F1 compare predicted skills with generator-authored expected skills. Micro scores pool counts over 20 test records. Domain-proxy precision@3 counts top-three postings with the same generator-assigned domain, then averages across resumes. This is NOT human-labeled relevance. Shared vocabulary, repeated templates, and generator labels make these optimistic diagnostics. The test split is disjoint by resume ID but NOT independent by author, template, or source. No tuning claim or generalization claim is made. Ten intentionally included time-management labels are outside the demonstration vocabulary.

Next: expand and review 50+ fuller consented or diverse synthetic resumes, import documented O*NET/ESCO resources, obtain permissioned postings, independently label relevance, separate sources/templates across splits, implement sentence embeddings, and conduct ten student usability sessions. The feedback's numerical target is represented by 50 synthetic records only; the intended realism and annotation quality remain to be confirmed.

## Dependencies and provenance
Runtime: Python standard library (argparse, csv, hashlib, json, pathlib, platform, random, re, unittest). No external model, API, or copied repository code. The report chart was produced with Matplotlib as a reporting dependency; it is not needed to run the matcher. No O*NET/ESCO data has been downloaded or incorporated. Proposed sources from the pitch: https://www.onetcenter.org/ and https://esco.ec.europa.eu/ . See the separately supplied assistance disclosure for tool-assistance details.

## Responsible interpretation
This educational tool prioritizes postings for review. It does not rank candidates, decide hiring eligibility, infer protected traits, or guarantee suitability. It misses unseen wording, does not understand negation or proficiency, and can score keyword stuffing highly. Do not publish personal resume data. No instructor-accessible repository or hosted app is claimed; submit this ZIP directly.
