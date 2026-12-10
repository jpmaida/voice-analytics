import streamlit as st
from ui.components import active,complete,metrics,go

def render(db):
    st.title('Olá, professor!'); st.write('Acompanhe o desenvolvimento da leitura dos seus alunos.')
    es=db.rows('evaluations'); metrics([('Turmas',len(db.rows('classes'))),('Alunos ativos',len(active(db.rows('students')))),('Avaliações',len(es)),('A revisar',sum(not complete(db,e) for e in es))])
    st.subheader('O que deseja fazer hoje?')
    for c,(p,l) in zip(st.columns(3),[('Nova avaliação','Avaliar uma leitura'),('Revisar leitura','Revisar avaliações'),('Minha turma','Acompanhar turma')]): c.button(l,on_click=go,args=(p,),use_container_width=True)
