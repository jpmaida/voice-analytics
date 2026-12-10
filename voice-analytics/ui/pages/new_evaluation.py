import streamlit as st
from ui.components import choose,active
from product.pipeline import analyze

def render(db):
    classes=db.rows('classes'); students=active(db.rows('students')); activities=active(db.rows('activities')); st.title('Nova avaliação de leitura'); c=choose('Turma',classes); s=choose('Aluno',[s for s in students if s['class_id']==c['id']]); a=choose('Atividade',activities,'title'); st.write(a['text'])
    method=st.radio('Como deseja fornecer a leitura?',['Enviar WAV','Gravar agora'],horizontal=True)
    f=st.file_uploader('Gravação',type=['wav']) if method=='Enviar WAV' else st.audio_input('Gravar leitura')
    if f and st.button('Analisar leitura',type='primary'):
        try:
            with st.spinner('Analisando a leitura. Isso pode levar alguns minutos...'):
                raw=f.getvalue()
                r=analyze(raw,a['text'])
                db.save(s['id'],a['id'],r,raw)
            st.success('Avaliação salva. Acesse Revisar leitura.')
        except Exception: st.error('Não foi possível analisar esta gravação. Confira a qualidade do áudio ou solicite suporte técnico. Nenhuma avaliação concluída foi registrada.')
