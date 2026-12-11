from i18n import tr
import streamlit as st
from ui.components import active,complete,metrics,go

def render(db):
    st.title(tr('ui.ola_professor')); st.write(tr('ui.acompanhe_o_desenvolvimento_da_leitura_dos_seus_alunos'))
    es=db.rows('evaluations'); metrics([(tr('ui.turmas.af53209f'),len(db.rows('classes'))),(tr('ui.alunos_ativos'),len(active(db.rows('students')))),(tr('ui.avaliacoes'),len(es)),(tr('ui.a_revisar'),sum(not complete(db,e) for e in es))])
    st.subheader(tr('ui.o_que_deseja_fazer_hoje'))
    for c,(p,l) in zip(st.columns(3),[('Nova avaliação',tr('ui.avaliar_uma_leitura')),('Revisar leitura',tr('ui.revisar_avaliacoes')),('Minha turma',tr('ui.acompanhar_turma'))]): c.button(l,on_click=go,args=(p,),use_container_width=True, key='i18n-home-8-162-'+str(p))
