import unittest
from matcher import extract, rank
class MatcherTests(unittest.TestCase):
    def test_word_boundaries(self):
        self.assertNotIn('java',extract('JavaScript'))
        self.assertNotIn('sql',extract('NoSQL'))
    def test_alias_normalization(self):
        self.assertIn('sql',extract('Structured Query Language','aliases'))
        self.assertNotIn('sql',extract('Structured Query Language','literal'))
    def test_empty(self):
        self.assertEqual(extract(''),set())
        self.assertEqual(rank('',[]),[])
    def test_explanations(self):
        row=rank('Python',[{'id':'a','title':'Example','text':'Python and SQL'}])[0]
        self.assertEqual(row['score'],.5)
        self.assertEqual(row['missing_skills'],['sql'])
    def test_known_negation_limit(self):
        # Documents a limitation, not desired production behavior.
        self.assertIn('python',extract('No experience with Python'))
if __name__=='__main__':unittest.main()
