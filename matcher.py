"""Command-line matcher. Prints the top postings for one resume as JSON.

  python matcher.py --resume-id R049 --method hybrid_title
  python matcher.py --resume-file my_resume.pdf --method keyword_alias
Scores are application guidance, not hiring probabilities.
"""
import argparse, json
from pathlib import Path

from im import rank as R
from im.io import read_path

ROOT = Path(__file__).resolve().parent
METHODS = ["keyword_literal", "keyword_alias", "tfidf", "sbert", "jobbert", "hybrid", "hybrid_title"]


def tuned_params():
    """Use the development-tuned settings from the latest evaluation if present."""
    for stage in ("cp3", "cp2"):
        f = ROOT / "results" / stage / "metrics.json"
        if f.exists():
            t = json.loads(f.read_text())["tuned_on_development"]
            return {"semantic_threshold": t["semantic_threshold"], "hybrid_weight": t["hybrid_weight"] or 0.5}
    return {}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    src = ap.add_mutually_exclusive_group()
    src.add_argument("--resume-id", default="R049")
    src.add_argument("--resume-file", type=Path, help=".txt, .pdf, or .docx you have permission to use")
    ap.add_argument("--postings", type=Path, default=ROOT / "data/postings.json")
    ap.add_argument("--method", choices=METHODS, default="hybrid_title")
    ap.add_argument("--top-k", type=int, default=3)
    a = ap.parse_args()
    postings = json.loads(a.postings.read_text())
    if a.resume_file:
        text = read_path(a.resume_file)
    else:
        match = [r for r in json.loads((ROOT / "data/resumes.json").read_text()) if r["id"] == a.resume_id]
        if not match:
            ap.error("unknown resume id")
        text = match[0]["text"]
    if len(text.split()) < 15:
        print(json.dumps({"warning": "Resume text is too short to rank reliably (under 15 words)."}))
        return
    rows = R.rank(text, postings, a.method, tuned_params(), a.top_k)
    print(json.dumps({"method": a.method, "rankings": rows}, indent=2))


if __name__ == "__main__":
    main()
