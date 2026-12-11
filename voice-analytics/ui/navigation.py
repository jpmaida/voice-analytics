from i18n import tr, language_selector
import streamlit as st
from ui.components import complete,go

def menu(db):
    st.sidebar.title('📖 LêIA Sergipe'); st.sidebar.caption(tr('ui.espaco_pedagogico')); language_selector()
    pending=sum(not complete(db,e) for e in db.rows('evaluations'))
    for group,items in [('VISÃO GERAL',[('Início',tr('ui.meu_painel.77d2a1e4'))]),('ORGANIZAÇÃO',[('Turmas',tr('ui.turmas.50344c51')),('Alunos',tr('ui.alunos.3f078d38')),('Atividades',tr('ui.atividades.4972e793'))]),('AVALIAÇÃO',[('Nova avaliação',tr('ui.nova_avaliacao.358e4b16')),('Revisar leitura',tr('ui.revisar_leituras_0', pending))]),('ACOMPANHAMENTO',[('Minha turma',tr('ui.minha_turma.9475a8b5')),('Evolução do aluno',tr('ui.evolucao_do_aluno.0184769e')),('Análise das atividades',tr('ui.analise_das_atividades.d74fdbbd'))])]:
        st.sidebar.caption(tr(group))
        for page,title in items: st.sidebar.button(title,key='nav-'+page,use_container_width=True,type='primary' if st.session_state.page==page else 'secondary',on_click=go,args=(page,))
    st.sidebar.caption(tr('ui.ambiente_experimental_sem_autenticacao_utilize_apenas_d'))
