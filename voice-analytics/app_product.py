from i18n import initialize, error_message
import os
import streamlit as st
from dotenv import load_dotenv
from product.auth import current_principal
from product.store import Store
from ui.theme import apply
from ui.navigation import menu
from ui.pages import home,manage,new_evaluation,review,dashboard

load_dotenv()
st.set_page_config(page_title='LêIA Sergipe',page_icon='📖',layout='wide')
initialize()
apply()
try: db=Store(os.getenv('LEIA_DATA_DIR','.leia-data'),current_principal())
except RuntimeError as exc: st.error(error_message(exc)); st.stop()
st.session_state.setdefault('page','Início')
menu(db)
page=st.session_state.page
if page=='Início': home.render(db)
elif page in ('Turmas','Alunos','Atividades'): manage.render(db,{'Turmas':'classes','Alunos':'students','Atividades':'activities'}[page])
elif page=='Nova avaliação': new_evaluation.render(db)
elif page=='Revisar leitura': review.render(db)
elif page=='Análise das atividades': dashboard.activity_dashboard(db)
else: dashboard.render(db,page=='Evolução do aluno')
