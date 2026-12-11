import streamlit as st
from ui.components import complete,go

def menu(db):
    st.sidebar.title('📖 LêIA Sergipe'); st.sidebar.caption('Espaço pedagógico')
    pending=sum(not complete(db,e) for e in db.rows('evaluations'))
    for group,items in [('VISÃO GERAL',[('Início','🏠 Meu painel')]),('ORGANIZAÇÃO',[('Turmas','👥 Turmas'),('Alunos','🎓 Alunos'),('Atividades','📚 Atividades')]),('AVALIAÇÃO',[('Nova avaliação','🎙️ Nova avaliação'),('Revisar leitura',f'📝 Revisar leituras ({pending})')]),('ACOMPANHAMENTO',[('Minha turma','📊 Minha turma'),('Evolução do aluno','📈 Evolução do aluno'),('Análise das atividades','📚 Análise das atividades')])]:
        st.sidebar.caption(group)
        for page,title in items: st.sidebar.button(title,key='nav-'+page,use_container_width=True,type='primary' if st.session_state.page==page else 'secondary',on_click=go,args=(page,))
    st.sidebar.caption('Ambiente experimental · sem autenticação. Utilize apenas dados fictícios ou autorizados.')
