"""Summarize usability ratings saved by the app. Run: python usability/analyze_usability.py"""
import csv
import statistics as st
from pathlib import Path

f = Path(__file__).with_name("responses.csv")
rows = list(csv.DictReader(open(f))) if f.exists() else []
if not rows:
    raise SystemExit("No responses yet. Run the study described in PROTOCOL.md first.")
for k in ("usefulness", "clarity"):
    v = [int(r[k]) for r in rows]
    print(f"{k}: n={len(v)} mean={st.mean(v):.2f} median={st.median(v)}")
c = [int(r["clarity"]) for r in rows]
print("Pitch target (n >= 10 and mean clarity >= 4.0):", "MET" if len(c) >= 10 and st.mean(c) >= 4 else "NOT MET")
