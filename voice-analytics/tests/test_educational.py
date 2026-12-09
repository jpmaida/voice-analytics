import unittest
from educational.engine import reviewed_metrics

class ReviewTests(unittest.TestCase):
    def setUp(self): self.r={'reference_tokens':['nas','vidas'],'duration_seconds':6}
    def test_pending(self): self.assertIsNone(reviewed_metrics(self.r,{'word-0':'correct'})['accuracy'])
    def test_complete(self):
        m=reviewed_metrics(self.r,{'word-0':'correct','word-1':'divergence'})
        self.assertEqual(m['accuracy'],.5); self.assertEqual(m['wcpm'],10)
    def test_uncertain(self): self.assertEqual(reviewed_metrics(self.r,{'word-0':'uncertain'})['unresolved'],2)
