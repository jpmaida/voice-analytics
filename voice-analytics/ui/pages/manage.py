from i18n import tr, error_message
import streamlit as st
from ui.components import choose

def action(fn,*args,**kwargs):
    try: fn(*args,**kwargs); st.rerun()
    except ValueError as exc: st.error(error_message(exc))

def render(db,table):
    titles={'classes':tr('ui.turmas.af53209f'),'students':tr('ui.alunos.f72f85e1'),'activities':tr('ui.atividades.42dd7536')}; st.title(titles[table]); classes=db.rows('classes')
    with st.expander(tr('ui.novo_cadastro'),expanded=True):
        with st.form('create-'+table):
            if table=='activities':
                values=dict(title=st.text_input(tr('ui.titulo'), key='i18n-manage-13-34-'+table),text=st.text_area(tr('ui.texto_da_leitura'), key='i18n-manage-13-64-'+table),protocol=st.text_input(tr('ui.grupo_de_atividades_comparaveis'),help=tr('ui.mesmo_nivel_condicoes_e_protocolo'), key='i18n-manage-13-106-'+table))
            else:
                values=dict(name=st.text_input(tr('ui.nome'), key='i18n-manage-15-33-'+table))
                if table=='students':
                    c=st.selectbox(tr('ui.turma'),classes,format_func=lambda x:x['name'], key='i18n-manage-17-22-'+table); values['class_id']=c['id'] if c else ''
            if st.form_submit_button(tr('ui.cadastrar'),type='primary'): action(db.add,table,**values)
    query=st.text_input(tr('ui.pesquisar'),key='search-'+table).casefold()
    for r in db.rows(table):
        name=r.get('name',r.get('title','')); rid=r['id']
        if query not in name.casefold(): continue
        with st.expander(name+(tr('ui.arquivado') if r.get('archived') else '')):
            if table=='activities': st.write(r['text']); st.caption(r['protocol'])
            else:
                with st.form('edit-'+rid):
                    v={'name':st.text_input(tr('ui.nome'),value=name, key='i18n-manage-27-30-'+rid)}
                    if table=='students': v['class_id']=st.selectbox(tr('ui.turma'),classes,index=next(i for i,c in enumerate(classes) if c['id']==r['class_id']),format_func=lambda c:c['name'], key='i18n-manage-28-56-'+rid)['id']
                    if st.form_submit_button(tr('ui.salvar_alteracoes')): action(db.update,table,rid,**v)
            if r.get('archived'):
                if st.button(tr('ui.restaurar'),key='restore-'+rid): action(db.restore,table,rid)
            else:
                confirmed=st.checkbox(tr('ui.confirmo_a_exclusao_ou_arquivamento_se_houver_historico'),key='confirm-'+rid)
                if st.button(tr('ui.excluir'),key='delete-'+rid,disabled=not confirmed): action(db.remove,table,rid)
