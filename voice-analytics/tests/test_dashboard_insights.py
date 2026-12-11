import unittest, tempfile, hashlib
from datetime import datetime, timezone
from product.auth import Principal
from product.store import Store
from product.dashboard_insights import confirmed, collective, vocabulary, activity_positions, overdue, categories

class DashboardTest(unittest.TestCase):
    def test_aggregations(self):
        with tempfile.TemporaryDirectory() as root:
            db=Store(root,Principal('test','one','Professor'))
            c=db.add('classes',name='A'); s=db.add('students',name='Ana',class_id=c); t=db.add('students',name='Bia',class_id=c)
            a=db.add('activities',title='Texto',text='prato prato',protocol='A')
            def add(audio, student, decisions):
                r=dict(schema_version='4.0',reference='prato prato',reference_tokens=['prato','prato'],audio_sha256=hashlib.sha256(audio).hexdigest(),duration_seconds=2,occurrences=[])
                eid=db.save(student,a,r,audio); db.review(eid,decisions); return eid
            ok={'status':'correct'}; err={'status':'divergence','observed':'pato'}
            add(b'a',s,{'word-0':err,'word-1':ok}); add(b'b',s,{'word-0':ok,'word-1':ok}); add(b'b',s,{'word-0':ok,'word-1':ok}); add(b'c',t,{'word-0':ok})
            rows=db.rows('evaluations'); done=confirmed(db,rows)
            self.assertEqual(len(done),2); self.assertEqual(collective(db,done)['accuracy'],[50,100]); self.assertEqual(vocabulary(done),[('prato','pato',1,4)])
            self.assertEqual(activity_positions(done,['prato','prato'])[1],[0,0]); self.assertEqual(sum(categories(done).values()),1)
            self.assertEqual(activity_positions(done[:1],['prato','prato'])[1],[1,0]); self.assertEqual(activity_positions(done,['outro'])[0],[])
            never,late=overdue(db.rows('students'),rows,30,datetime(2100,1,1,tzinfo=timezone.utc)); self.assertEqual(len(never),0); self.assertEqual(len(late),2)
            self.assertEqual(len(overdue(db.rows('students'),[],30)[0]),2)
