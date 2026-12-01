"""Unit tests. Run from the repo root:  python -m unittest discover -s tests"""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from im import skills as S  # noqa: E402
from im import rank as R  # noqa: E402
from im.postings import mask_company, requirement_text, trim_boilerplate  # noqa: E402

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


class HeadlineTests(unittest.TestCase):
    def test_headline_reads_summary_section_and_wrapped_goal(self):
        resume = ("JANE DOE\n555-123-4567 | jane@example.com\nPROFESSIONAL SUMMARY\n"
                  "Statistics student who builds dashboards. Seeking a Summer 2027\nData Science internship.\n"
                  "EDUCATION\nState University\nB.S. Statistics\nSKILLS\nPython, SQL")
        head = R.resume_headline(resume)
        self.assertTrue(head.startswith("Seeking a Summer 2027 Data Science internship."))
        self.assertIn("B.S. Statistics", head)
        self.assertNotIn("jane@example.com", head)
        self.assertNotIn("Python", head)


class PostingCleanupTests(unittest.TestCase):
    def test_ignored_skill_is_not_required(self):
        p = {"id": "P001", "title": "Intern", "text": "Work on FigJam features in TypeScript and React."}
        self.assertIn("figma", R.posting_skills(p))
        self.assertNotIn("figma", R.posting_skills({**p, "ignore_skills": ["figma"]}))

    def test_requirement_text_drops_company_intro(self):
        ad = ("Acme builds autonomy, computer vision, and networking products for customers.\n"
              "What you'll do\n- Write firmware in C for microcontrollers on our flight hardware.\n"
              "- Test boards in the lab and debug with oscilloscopes and logic analyzers.\n"
              "Base Hourly Pay\n$30 USD")
        out = requirement_text(ad)
        self.assertIn("firmware in C", out)
        # Pasted from a web page, bullets are lost: short list items must not be read as headings.
        pasted = ("Qualifications:\nQuantitative background and analytical ability\n"
                  "Strong working knowledge of Python, SQL, Excel, and PowerPoint for reporting work\n"
                  "Additional Compensation:\nPay within the posted range depends on location.")
        self.assertTrue({"python", "sql", "excel", "powerpoint"} <= set(S.extract_keywords(requirement_text(pasted), "aliases")))
        self.assertNotIn("posted range", trim_boilerplate("Build reporting tools with the analytics team. " * 3 + "\n" + pasted))
        self.assertNotIn("networking", out)
        self.assertNotIn("$30", out)

    def test_mask_company_stops_company_name_becoming_a_skill(self):
        text = "Figma is hiring. Required: Python and SQL."
        self.assertIn("figma", S.extract_keywords(text, "aliases"))
        self.assertNotIn("figma", S.extract_keywords(mask_company(text, "Figma"), "aliases"))

    def test_trim_drops_boilerplate_and_keeps_requirements(self):
        ad = ("What you'll do\n- Build data pipelines in Python and SQL for the finance team.\n"
              "- Write tests and document your work for other engineers on the team.\n"
              "Requirements\n- Coursework in statistics, databases, and programming fundamentals.\n"
              "Benefits\n- Medical, dental, and vision coverage.\n- Free lunch on Fridays.\n"
              "We are an equal opportunity employer and value diversity at our company.")
        out = trim_boilerplate(ad)
        self.assertIn("Python and SQL", out)
        self.assertIn("statistics", out)
        self.assertNotIn("Free lunch", out)
        self.assertNotIn("equal opportunity", out)


if __name__ == "__main__":
    unittest.main()
