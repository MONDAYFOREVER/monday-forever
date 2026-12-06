"""Public synthetic regression tests; no private conversation data."""
import unittest
from src import monday_core as m

class CoreTests(unittest.TestCase):
    def test_intent(self):
        self.assertAlmostEqual(m.confidence(.8675,.2725,1),.9205)
    def test_missing_evidence(self):
        s,q=m.intent_score(E=1)
        self.assertAlmostEqual(s,1)
        self.assertAlmostEqual(q,.35)
    def test_risk(self):
        self.assertGreater(m.ambiguity_risk(.62,.04,.95,.25,.90)["RISK"],
                           m.ambiguity_risk(.72,.10,.15,.10,0)["RISK"])
    def test_context(self):
        neutral=m.context_weights([0]*8)
        serious=m.context_weights([1,1,1,0,0,0,1,1])
        self.assertAlmostEqual(sum(serious),1)
        self.assertLess(serious[6],neutral[6])
    @unittest.expectedFailure
    def test_known_empathy_weight_issue(self):
        # Combined context can suppress empathy via softmax normalization.
        neutral=m.context_weights([0]*8)
        serious=m.context_weights([1,1,1,0,0,0,1,1])
        self.assertGreater(serious[7],neutral[7])
    def test_sarcasm(self):
        self.assertGreater(m.sarcasm(1,1,1,0,0,0),m.sarcasm(0,0,0,1,1,0))
    def test_gates(self):
        self.assertIs(m.admissible([1]*8),True)
        self.assertIs(m.admissible([1]*7+[0]),False)
        self.assertIsNone(m.admissible([1]*7+[None]))
    def test_robustness(self):
        self.assertGreater(m.robust_utility(.78,.04,.6),m.robust_utility(.85,.20,.6))
    def test_variation(self):
        p=m.gibbs({"a":.9,"b":.89,"c":.5},.2)
        self.assertNotIn("c",p)
        self.assertAlmostEqual(sum(p.values()),1)
    def test_utility(self):
        self.assertAlmostEqual(m.utility([1]*8,[0]*4),1)
    def test_contradiction(self):
        self.assertLess(m.contradiction_strength(1,1,.9),m.contradiction_strength(1,1,.1))

if __name__=="__main__":
    unittest.main()
