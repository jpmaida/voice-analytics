import unittest
from linguistic.forced_alignment import summarize

class TestAlignment(unittest.TestCase):
    def test_intervals(self):
        data={'tiers':{'words':{'entries':[[0,.5,''],[.5,1,'nas']]},'phones':{'entries':[[0,.5,'sil'],[.5,.6,'n'],[.6,.8,'a'],[.8,1,'s']]}}}
        r=summarize(data,'nas',1)
        self.assertEqual(r['words'][0]['phone_indices'],[1,2,3]); self.assertFalse(r['requires_review'])
        self.assertTrue(summarize(data,'as',1)['requires_review'])
    def test_invalid(self):
        with self.assertRaises(ValueError): summarize({'tiers':{'words':{'entries':[[0,2,'nas']]}}},'nas',1)
