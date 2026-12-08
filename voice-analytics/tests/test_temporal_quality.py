import unittest
from linguistic.temporal_quality import speech_intervals, quality
from compare_models import tokens

class TemporalTests(unittest.TestCase):
    def test_union(self):
        intervals=speech_intervals([dict(start_seconds=1,end_seconds=2),dict(start_seconds=1.5,end_seconds=3)],4)
        self.assertEqual(intervals,[(1,3)])
        self.assertAlmostEqual(quality(0,4,intervals)['speech_overlap_ratio'],.5)
    def test_gap(self):
        q=quality(0,4,[(0,1),(2,4)])
        self.assertIn('internal_non_speech_overlap',q['flags'])
        self.assertAlmostEqual(q['speech_overlap_ratio'],.75)
    def test_empty(self):
        self.assertEqual(quality(0,1,[])['speech_overlap_ratio'],0)
    def test_tokens(self):
        self.assertEqual(tokens([dict(index=3,word=' Olá!')]),[('olá',3)])
