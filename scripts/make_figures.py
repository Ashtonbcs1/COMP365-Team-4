"""Black-and-white report figures from results/<stage>/metrics.json.
Run: python scripts/make_figures.py --stage cp2   (requires matplotlib; not needed to run the matcher)
"""
import argparse, json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
NAMES = {"keyword_literal": "Keyword (CP1 baseline)", "keyword_alias": "Keyword + aliases", "tfidf": "TF-IDF",
         "sbert": "Sentence-BERT", "jobbert": "JobBERT-v2", "hybrid": "Hybrid (skills + SBERT)", "hybrid_no_semantic_skills": "Hybrid, keyword skills (ablation)",
         "literal": "Literal keywords", "aliases": "Aliases", "aliases+negation": "Aliases + negation",
         "semantic": "Aliases + negation + SBERT"}


def hbars(ax, labels, values, title, xlabel, ci=None, highlight=0):
    y = range(len(labels))[::-1]
    for yi, v, i in zip(y, values, range(len(values))):
        base = i == highlight
        ax.barh(yi, v, height=0.55, color="white" if base else "0.55", edgecolor="black", linewidth=0.8,
                hatch="///" if base else None)
        if ci:
            ax.plot(ci[i], [yi, yi], color="black", linewidth=1)
        x = max(v, ci[i][1]) if ci else v
        ax.text(x + 0.02, yi, f"{v:.2f}", va="center", fontsize=8)
    ax.set_yticks(list(y))
    ax.set_yticklabels(labels, fontsize=8)
    ax.set_xlim(0, 1.15)
    ax.set_xlabel(xlabel, fontsize=8)
    ax.set_title(title, fontsize=9, loc="left")
    ax.tick_params(axis="x", labelsize=7)
    ax.grid(axis="x", color="0.85", linewidth=0.5)
    ax.set_axisbelow(True)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", choices=["cp2", "cp3"], default="cp3")
    a = ap.parse_args()
    m = json.loads((ROOT / "results" / a.stage / "metrics.json").read_text())
    ex, rk = m["skill_extraction_test"], m["ranking_test"]
    fig, axes = plt.subplots(1, 2, figsize=(7.4, 2.9), dpi=200)
    hbars(axes[0], [NAMES[k] for k in ex], [v["f1"] for v in ex.values()], "Skill extraction (test resumes)", "Micro F1")
    cis = [v.get("ndcg_at_3_95ci") for v in rk.values()]
    hbars(axes[1], [NAMES[k] for k in rk], [v["ndcg_at_3"] for v in rk.values()], "Posting ranking (test resumes)",
          "nDCG@3" + (" (lines = 95% bootstrap CI)" if all(cis) else ""), cis if all(cis) else None)
    fig.text(0.01, 0.01, "Hatched bar = baseline. Synthetic data: 24 test resumes x 36 postings.", fontsize=6.5)
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    out = ROOT / "results" / a.stage / f"{a.stage}_results.png"
    fig.savefig(out)
    print(out)


if __name__ == "__main__":
    main()
