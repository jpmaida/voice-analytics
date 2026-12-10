import unittest,tempfile,hashlib,os
from unittest.mock import patch
from product.store import Store
from product.auth import Principal
from ui.formatters import date_label

class Product51(unittest.TestCase):
    def test_timezone(self):
        with patch.dict(os.environ,{'LEIA_TIMEZONE':'America/Maceio'}):
            self.assertEqual(date_label('2026-12-10T11:54:00+00:00'),'10/12/2026 às 08:54')
    def test_crud_and_history(self):
        with tempfile.TemporaryDirectory() as tmp:
            db=Store(tmp,Principal('test','a','A')); c=db.add('classes',name='A'); s=db.add('students',name='Aluno',class_id=c); a=db.add('activities',title='A',text='oi',protocol='A')
            db.update('classes',c,name='B'); self.assertEqual(db.get('classes',c)['name'],'B')
            with self.assertRaises(ValueError): db.remove('classes',c)
            other=Store(tmp,Principal('test','b','B'))
            with self.assertRaises(ValueError): other.update('students',s,name='X')
            raw=b'a'; e=db.save(s,a,dict(schema_version='4.0',reference='oi',reference_tokens=['oi'],audio_sha256=hashlib.sha256(raw).hexdigest(),duration_seconds=2,occurrences=[]),raw)
            self.assertEqual(db.remove('students',s),'archived'); self.assertEqual(db.remove('activities',a),'archived'); self.assertEqual(db.audio(e),raw)
            db.restore('students',s); self.assertEqual(db.get('students',s)['archived'],0)
            db.review(e,{'word-0':{'status':'correct','observed':''}}); self.assertEqual(db.metrics(db.get('evaluations',e))['accuracy'],1)
            with self.assertRaises(ValueError): db.review(e,{'word-0':{'status':'divergence','observed':''}})
            self.assertEqual(db.metrics(db.get('evaluations',e))['accuracy'],1)
            empty=db.add('classes',name='Empty'); self.assertEqual(db.remove('classes',empty),'deleted')
