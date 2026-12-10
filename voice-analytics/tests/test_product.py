import unittest,tempfile,json,hashlib
from product.auth import Principal
from product.store import Store
from product.insights import patterns
class TestProduct(unittest.TestCase):
    def test_workflow(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Principal('test','one','Professor'); db=Store(tmp,p); c=db.add('classes',name='A'); s=db.add('students',name='001',class_id=c); a=db.add('activities',title='Leitura',text='prato',protocol='A'); audio=b'test'; r=dict(schema_version='4.0',reference='prato',reference_tokens=['prato'],audio_sha256=hashlib.sha256(audio).hexdigest(),duration_seconds=2,occurrences=[])
            ids=[db.save(s,a,r,audio)]
            audio2=b'test2'; ids.append(db.save(s,a,{**r,'audio_sha256':hashlib.sha256(audio2).hexdigest()},audio2))
            self.assertIsNone(db.metrics(db.get('evaluations',ids[0]))['accuracy'])
            for i in ids: db.review(i,{'word-0':{'status':'divergence','observed':'pato'}})
            self.assertEqual(db.metrics(db.get('evaluations',ids[0]))['accuracy'],0)
            self.assertEqual(len(patterns(db.rows('evaluations'))),1)
            other=Store(tmp,Principal('test','two','Other')); self.assertEqual(other.rows('evaluations'),[])
            with self.assertRaises(ValueError): other.audio(ids[0])
            with self.assertRaises(ValueError): other.add('students',name='x',class_id=c)
    def test_no_unreviewed_pattern(self):
        self.assertEqual(patterns([]),[])
