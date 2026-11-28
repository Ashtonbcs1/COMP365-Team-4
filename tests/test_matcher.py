"""Unit tests. Run from the repo root:  python -m unittest discover -s tests"""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from im import skills as S  # noqa: E402
from im import rank as R  # noqa: E402

POSTINGS = json.loads((ROOT / "data/postings.json").read_text())


class KeywordTests(unittest.TestCase):
    def test_literal_finds_canonical_names(self):
        self.assertEqual(set(S.extract_keywords("Built tools in Python and SQL.", "literal")), {"python", "sql"})

    def test_alias_mode_finds_onet_names(self):
        found = S.extract_keywords("Used The MathWorks MATLAB and Microsoft Excel.", "aliases")
        self.assertTrue({"matlab", "excel"} <= set(found))

    def test_single_letter_skills_do_not_fire_inside_cpp_or_rd(self):
        self.assertEqual(set(S.extract_keywords("Wrote C++ code for an R&D lab.", "literal")), {"c++"})

    def test_js_alias_does_not_fire_inside_nodejs(self):
        self.assertNotIn("javascript", S.extract_keywords("Wrote a server in Node.js.", "aliases"))

    def test_negation_filter_drops_unheld_skill(self):
        text = "Built dashboards in Tableau. No hands-on experience with Python yet."
        self.assertIn("python", S.extract_keywords(text, "aliases"))
        self.assertNotIn("python", S.extract_keywords(text, "aliases", negation=True))

    def test_coverage_score_is_fraction_of_posting_skills(self):
        rows = R.rank("Python, Java, SQL, Git, Docker, AWS, Linux, REST API, unit testing, OOP, Node.js",
                      POSTINGS, "keyword_alias")
        self.assertEqual(rows[0]["score"], 1.0)
        self.assertEqual(rows[0]["missing_skills"], [])


class SemanticTests(unittest.TestCase):
    def test_paraphrase_recovered_semantically(self):
        found = S.extract_semantic("Packaged the service into portable containers for the class demo.", 0.55)
        self.assertIn("docker", found)

    def test_rankings_return_every_posting_sorted(self):
        rows = R.rank("Front-end projects in React, TypeScript and CSS.", POSTINGS, "sbert")
        self.assertEqual(len(rows), len(POSTINGS))
        self.assertEqual([r["score"] for r in rows], sorted((r["score"] for r in rows), reverse=True))


if __name__ == "__main__":
    unittest.main()
