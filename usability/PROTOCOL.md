# Usability study protocol (Pitch Aim 3: at least 10 student testers, mean clarity >= 4/5)

Owner: Ashton Bell (interface and usability), with Samaii Hartley (evaluation).
Status: ready to run. No sessions have been run yet, so no ratings are reported.

## Who
At least 10 NC A&T students from at least 3 majors. Volunteers only. No names, student IDs, or real resumes are stored.

## Setup (about 10 minutes per tester)
1. Run `streamlit run app.py` on a team laptop. Give each tester a code (T01, T02, ...).
2. Tester picks a synthetic sample resume from the "Use a sample" tab that is closest to their major.
   (Testers may paste their own resume text, but it is never saved. Only the ratings below are saved.)
3. Tester reads the top 3 matches, opens "Why? Evidence from your resume", and reads "What to learn next".
4. Tester answers in section 4 of the app: usefulness 1-5, clarity 1-5, and an optional comment.
   Ratings are appended to `usability/responses.csv` (timestamp, tester code, method, top posting, ratings, comment).
5. Facilitator asks the two think-aloud questions below and writes short notes (no names).

## Think-aloud questions
- "In your own words, why is the first posting ranked first?"
- "Is there a skill listed as missing that you actually have? How did you describe it?"

## Analysis
`python usability/analyze_usability.py` prints n, mean and median usefulness and clarity, and whether the
pitch target (mean clarity >= 4.0 with n >= 10) is met. Report actual values even if below target.
