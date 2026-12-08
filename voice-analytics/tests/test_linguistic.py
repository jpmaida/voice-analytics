import unittest
import numpy as np
from linguistic.text_metrics import evaluate
from linguistic.word_features import associate

class Tests(unittest.TestCase):
    def test_metrics(self):
        for ref,hyp,wer in [('O rato','O lato',.5),('a b','a',.5),('a','a a',1),('Olá!','olá',0),('a','',1),('','a',None)]:
            self.assertEqual(evaluate(ref,hyp)['wer']['rate'],wer)
        self.assertEqual(evaluate('rato','lato')['cer']['rate'],.25)
    def test_features(self):
        a=dict(frame_times=np.array([0,.01,.02]),formant_times=np.array([0,.01,.02]),mfcc=np.ones((13,3)),formants=np.ones((3,3)),formant_valid=np.ones((3,3),bool),formant_speech_candidate=np.ones(3,bool))
        r=associate([dict(index=0,word='a',start=0,end=.02)],a,.03)['words'][0]
        self.assertEqual(r['spectral_frame_indices'],[0,1])
        self.assertEqual(r['formant_medians_hz'],[1,1,1])

if __name__=='__main__': unittest.main()
