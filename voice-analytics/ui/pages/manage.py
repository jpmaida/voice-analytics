import streamlit as st
from ui.components import choose

def action(fn,*args,**kwargs):
    try: fn(*args,**kwargs); st.rerun()
    except ValueError as exc: st.error(str(exc))

def render(db,table):
    titles={'classes':'Turmas','students':'Alunos','activities':'Atividades'}; st.title(titles[table]); classes=db.rows('classes')
    with st.expander('Novo cadastro',expanded=True):
        with st.form('create-'+table):
            if table=='activities':
                values=dict(title=st.text_input('Título'),text=st.text_area('Texto da leitura'),protocol=st.text_input('Grupo de atividades comparáveis',help='Mesmo nível, condições e protocolo.'))
            else:
                values=dict(name=st.text_input('Nome'))
                if table=='students':
                    c=st.selectbox('Turma',classes,format_func=lambda x:x['name']); values['class_id']=c['id'] if c else ''
            if st.form_submit_button('Cadastrar',type='primary'): action(db.add,table,**values)
    query=st.text_input('Pesquisar',key='search-'+table).casefold()
    for r in db.rows(table):
        name=r.get('name',r.get('title','')); rid=r['id']
        if query not in name.casefold(): continue
        with st.expander(name+(' · Arquivado' if r.get('archived') else '')):
            if table=='activities': st.write(r['text']); st.caption(r['protocol'])
            else:
                with st.form('edit-'+rid):
                    v={'name':st.text_input('Nome',value=name)}
                    if table=='students': v['class_id']=st.selectbox('Turma',classes,index=next(i for i,c in enumerate(classes) if c['id']==r['class_id']),format_func=lambda c:c['name'])['id']
                    if st.form_submit_button('Salvar alterações'): action(db.update,table,rid,**v)
            if r.get('archived'):
                if st.button('Restaurar',key='restore-'+rid): action(db.restore,table,rid)
            else:
                confirmed=st.checkbox('Confirmo a exclusão ou arquivamento se houver histórico.',key='confirm-'+rid)
                if st.button('Excluir',key='delete-'+rid,disabled=not confirmed): action(db.remove,table,rid)
