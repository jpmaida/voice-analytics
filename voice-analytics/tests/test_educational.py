import unittest
from educational.engine import reviewed_metrics

class ReviewTests(unittest.TestCase):
    def setUp(self): self.r={'reference_tokens':['nas','vidas'],'duration_seconds':6}
    def test_pending(self): self.assertIsNone(reviewed_metrics(self.r,{'word-0':'correct'})['accuracy'])
    def test_complete(self):
        m=reviewed_metrics(self.r,{'word-0':'correct','word-1':'divergence'})
        self.assertEqual(m['accuracy'],.5); self.assertEqual(m['wcpm'],10)
    def test_uncertain(self): self.assertEqual(reviewed_metrics(self.r,{'word-0':'uncertain'})['unresolved'],2)

class TimingTests(unittest.TestCase):
    def setUp(self):
        self.aligned={'words':[dict(label='dudu',start=.1,end=.2,phone_indices=[],requires_review=True)]}
        self.transcription={'text':'Dudu','words':[dict(word=' Dudu',start=.5,end=1.)]}
        self.vad=[dict(start_seconds=.4,end_seconds=1.1)]
    def select(self):
        from educational.engine import select_words
        return select_words(self.aligned,self.transcription,2.,self.vad)[0]
    def test_fallback(self):
        w=self.select(); self.assertEqual(w['timing_source'],'asr'); self.assertEqual(w['start'],.5)
        self.assertEqual(w['phone_indices'],[])
    def test_no_speech(self):
        self.vad=[]; w=self.select(); self.assertIsNone(w['start']); self.assertEqual(w['timing_source'],'unavailable')
    def test_asr_mismatch(self):
        self.transcription['words'][0]['word']='outro'; self.assertIsNone(self.select()['start'])
    def test_mfa_mismatch(self):
        self.aligned['words'][0]['label']='outro'
        with self.assertRaises(ValueError): self.select()
    def test_invalid_interval(self):
        self.aligned['words'][0]['end']=3
        with self.assertRaises(ValueError): self.select()
    def test_mfa_preferred(self):
        self.aligned['words'][0].update(phone_indices=[0],requires_review=False)
        self.assertEqual(self.select()['timing_source'],'mfa')
