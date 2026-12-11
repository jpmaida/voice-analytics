from i18n import tr
import streamlit as st
import json
from ui.formatters import date_label

def choose(label, rows, field='name', key=None):
    if not rows: st.info(tr('ui.nenhum_registro_disponivel_cadastre_os_dados_necessario')); st.stop()
    return st.selectbox(label,rows,format_func=lambda r:r[field],key=key)
def active(rows): return [r for r in rows if not r.get('archived')]
def complete(db,e):
    m=db.metrics(e); return not m['unresolved'] and not m['extra_pending']
def progress(db,e):
    m=db.metrics(e); r=json.loads(e['report']); total=len(r['reference_tokens'])+sum(o['kind']=='insertion' for o in r['occurrences']); return (total-m['unresolved']-m['extra_pending'],total)
def status(db,e):
    n,t=progress(db,e); return tr('ui.concluida') if n==t else tr('ui.em_revisao') if n or json.loads(e['review']) else tr('ui.pendente_de_revisao')
def label(db,e):
    return f"{db.get('students',e['student_id'])['name']} · {db.get('activities',e['activity_id'])['title']} · {date_label(e['created'])} · {status(db,e)}"
def metrics(items):
    for c,(name,value) in zip(st.columns(len(items)),items): c.metric(name,value)
def go(page): st.session_state.page=page
