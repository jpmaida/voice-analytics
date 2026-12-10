import sqlite3, json, uuid, hashlib
from pathlib import Path
from contextlib import contextmanager
from datetime import datetime, timezone
from educational.engine import reviewed_metrics
from linguistic.normalization import normalize

class Store:
    def __init__(self, root, principal):
        self.root=Path(root).resolve(); self.root.mkdir(parents=True,exist_ok=True,mode=0o700)
        self.owner=principal.owner
        with self.db() as c:
            c.executescript('''CREATE TABLE IF NOT EXISTS classes(id TEXT PRIMARY KEY, owner TEXT NOT NULL, name TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS students(id TEXT PRIMARY KEY, owner TEXT NOT NULL, class_id TEXT NOT NULL REFERENCES classes(id), name TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS activities(id TEXT PRIMARY KEY, owner TEXT NOT NULL, title TEXT NOT NULL, text TEXT NOT NULL, protocol TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS evaluations(id TEXT PRIMARY KEY, owner TEXT NOT NULL, student_id TEXT NOT NULL REFERENCES students(id), activity_id TEXT NOT NULL REFERENCES activities(id), created TEXT NOT NULL, report TEXT NOT NULL, review TEXT NOT NULL DEFAULT '{}');''')
            for table in ('students','activities'):
                if 'archived' not in {r[1] for r in c.execute(f'PRAGMA table_info({table})')}:
                    c.execute(f'ALTER TABLE {table} ADD COLUMN archived INTEGER NOT NULL DEFAULT 0')
    def update(self, table, id, **values):
        fields={'classes':{'name'},'students':{'name','class_id'}}
        if table not in fields or not values or not set(values)<=fields[table]: raise ValueError('Campos inválidos')
        if any(not isinstance(v,str) or not v.strip() for v in values.values()): raise ValueError('Preencha todos os campos')
        with self.db() as c:
            c.execute('BEGIN IMMEDIATE')
            row=c.execute(f'SELECT * FROM {table} WHERE id=? AND owner=?',(id,self.owner)).fetchone()
            if not row: raise ValueError('Registro inválido')
            if 'class_id' in values:
                if not c.execute('SELECT 1 FROM classes WHERE id=? AND owner=?',(values['class_id'],self.owner)).fetchone(): raise ValueError('Turma inválida')
                if values['class_id']!=row['class_id'] and c.execute('SELECT 1 FROM evaluations WHERE student_id=?',(id,)).fetchone(): raise ValueError('Aluno com histórico: transferência indisponível nesta versão para preservar a turma original.')
            c.execute(f'UPDATE {table} SET '+','.join(k+'=?' for k in values)+' WHERE id=? AND owner=?',(*[v.strip() for v in values.values()],id,self.owner))
    def remove(self, table, id):
        if table not in ('classes','students','activities'): raise ValueError('Registro inválido')
        with self.db() as c:
            c.execute('BEGIN IMMEDIATE')
            if not c.execute(f'SELECT 1 FROM {table} WHERE id=? AND owner=?',(id,self.owner)).fetchone(): raise ValueError('Registro inválido')
            if table=='classes' and c.execute('SELECT 1 FROM students WHERE class_id=?',(id,)).fetchone(): raise ValueError('Turma possui alunos vinculados, inclusive arquivados.')
            if table!='classes':
                fk={'students':'student_id','activities':'activity_id'}[table]
                if c.execute(f'SELECT 1 FROM evaluations WHERE {fk}=?',(id,)).fetchone():
                    c.execute(f'UPDATE {table} SET archived=1 WHERE id=? AND owner=?',(id,self.owner)); return 'archived'
            c.execute(f'DELETE FROM {table} WHERE id=? AND owner=?',(id,self.owner)); return 'deleted'
    def restore(self, table, id):
        if table not in ('students','activities'): raise ValueError('Registro inválido')
        with self.db() as c:
            c.execute(f'UPDATE {table} SET archived=0 WHERE id=? AND owner=?',(id,self.owner))
    @contextmanager
    def db(self):
        c=sqlite3.connect(self.root/'leia.sqlite3'); c.row_factory=sqlite3.Row; c.execute('PRAGMA foreign_keys=ON')
        try:
            with c: yield c
        finally: c.close()
    def rows(self, table):
        if table not in ('classes','students','activities','evaluations'): raise ValueError('Invalid table')
        with self.db() as c: return [dict(r) for r in c.execute(f'SELECT * FROM {table} WHERE owner=? ORDER BY rowid',(self.owner,))]
    def get(self, table, id):
        return next((r for r in self.rows(table) if r['id']==id),None)
    def add(self, table, **values):
        fields={'classes':('name',),'students':('class_id','name'),'activities':('title','text','protocol')}
        if table not in fields or set(values)!=set(fields[table]): raise ValueError('Campos inválidos')
        if any(not str(v).strip() for v in values.values()): raise ValueError('Preencha todos os campos')
        if table=='students' and not self.get('classes',values['class_id']): raise ValueError('Turma inválida')
        if table=='activities' and not normalize(values['text']): raise ValueError('Texto vazio')
        id=uuid.uuid4().hex; keys=fields[table]
        with self.db() as c: c.execute(f'INSERT INTO {table}(id,owner,{",".join(keys)}) VALUES ({",".join("?" for _ in range(len(keys)+2))})',(id,self.owner,*(values[k].strip() for k in keys)))
        return id
    def save(self, student, activity, report, audio):
        a=self.get('activities',activity)
        if not a or a.get('archived') or not self.get('students',student) or self.get('students',student).get('archived'): raise ValueError('Aluno ou atividade inválida')
        if report['schema_version']!='4.0' or normalize(a['text'])!=normalize(report['reference']) or hashlib.sha256(audio).hexdigest()!=report['audio_sha256']: raise ValueError('Evidências incompatíveis')
        id=uuid.uuid4().hex; folder=self.root/id; folder.mkdir(mode=0o700); (folder/'audio.wav').write_bytes(audio)
        with self.db() as c: c.execute('INSERT INTO evaluations VALUES (?,?,?,?,?,?,?)',(id,self.owner,student,activity,datetime.now(timezone.utc).isoformat(),json.dumps(report,allow_nan=False),'{}'))
        return id
    def audio(self,id):
        if not self.get('evaluations',id): raise ValueError('Avaliação inválida')
        return (self.root/id/'audio.wav').read_bytes()
    def review(self,id,decisions):
        e=self.get('evaluations',id)
        if not e: raise ValueError('Avaliação inválida')
        r=json.loads(e['report']); valid={f'word-{i}' for i in range(len(r['reference_tokens']))}|{o['id'] for o in r['occurrences']}
        if any(k not in valid or v.get('status') not in ('pending','correct','divergence','uncertain') or (v['status']=='divergence' and not v.get('observed','').strip()) for k,v in decisions.items()): raise ValueError('Revisão inválida: descreva a leitura observada (ou omissão).')
        with self.db() as c: c.execute('UPDATE evaluations SET review=? WHERE id=? AND owner=?',(json.dumps(decisions,ensure_ascii=False),id,self.owner))
    @staticmethod
    def metrics(e):
        r=json.loads(e['report']); d=json.loads(e['review']); m=reviewed_metrics(r,{k:v['status'] for k,v in d.items()})
        m['extra_pending']=sum(d.get(o['id'],{}).get('status') not in ('correct','divergence') for o in r['occurrences'] if o['kind']=='insertion')
        return m
