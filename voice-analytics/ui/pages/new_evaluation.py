from i18n import tr
import streamlit as st
from ui.components import choose,active
from product.pipeline import analyze

def render(db):
    classes=db.rows('classes'); students=active(db.rows('students')); activities=active(db.rows('activities')); st.title(tr('ui.nova_avaliacao_de_leitura')); c=choose(tr('ui.turma'),classes,key='new-class'); s=choose(tr('ui.aluno'),[s for s in students if s['class_id']==c['id']],key='new-student'); a=choose(tr('ui.atividade'),activities,'title',key='new-activity'); st.write(a['text'])
    method=st.radio(tr('ui.como_deseja_fornecer_a_leitura'),['upload','record'],format_func=lambda v: tr('Enviar WAV' if v=='upload' else 'Gravar agora'),key='reading-method',horizontal=True)
    f=st.file_uploader(tr('ui.gravacao'),type=['wav'], key='i18n-new_evaluation-8-6-') if method=='upload' else st.audio_input(tr('ui.gravar_leitura'), key='i18n-new_evaluation-8-75-')
    if f and st.button(tr('ui.analisar_leitura'),type='primary', key='i18n-new_evaluation-9-13-'):
        try:
            with st.spinner(tr('ui.analisando_a_leitura_isso_pode_levar_alguns_minutos')):
                raw=f.getvalue()
                r=analyze(raw,a['text'])
                db.save(s['id'],a['id'],r,raw)
            st.success(tr('ui.avaliacao_salva_acesse_revisar_leitura'))
        except Exception: st.error(tr('ui.nao_foi_possivel_analisar_esta_gravacao_confira_a_quali'))
