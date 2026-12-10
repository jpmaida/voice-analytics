import streamlit as st
from ui.components import choose,active,complete,metrics,label,go
from ui.formatters import number,local_date,date_label
from ui.charts import evolution
from product.insights import observations,patterns,CATALOG

def render(db,individual=False):
    st.title('Evolução do aluno' if individual else 'Acompanhamento da turma')
    c=choose('Turma',db.rows('classes')); ss=[s for s in db.rows('students') if s['class_id']==c['id']]; es=[e for e in db.rows('evaluations') if e['student_id'] in {s['id'] for s in ss}]
    if individual:
        s=choose('Aluno',ss); es=[e for e in es if e['student_id']==s['id']]
    else:
        ids={s['id'] for s in active(ss)}; assessed={e['student_id'] for e in es}&ids
        metrics([('Alunos ativos',len(ids)),('Alunos avaliados',len(assessed)),('Cobertura',number(100*len(assessed)/len(ids),0)+'%' if ids else '—'),('A revisar',sum(not complete(db,e) for e in es))]); st.progress(len(assessed)/len(ids) if ids else 0,text='Cobertura dos alunos ativos')
    pending=[e for e in es if not complete(db,e)]
    if pending:
        with st.expander(f'{len(pending)} avaliações aguardando revisão'):
            for e in pending: st.write(label(db,e))
            st.button('Ir para revisão',on_click=go,args=('Revisar leitura',))
    protocols={a['id']:a['protocol'] for a in db.rows('activities')}; choices=sorted({protocols[e['activity_id']] for e in es})
    if not choices: st.info('Ainda não há avaliações.'); return
    protocol=st.selectbox('Grupo de atividades comparáveis',choices); es=[e for e in es if protocols[e['activity_id']]==protocol]; done=sorted([e for e in es if complete(db,e)],key=lambda e:local_date(e['created']))
    if not done: st.info('Ainda não há revisões concluídas neste grupo.'); return
    if individual:
        m=db.metrics(done[-1]); metrics([('Última precisão',number(m['accuracy']*100)+'%'),('Palavras corretas/min',number(m['wcpm'])),('Avaliações concluídas',len(done))]); evolution(done,'Precisão de leitura',[db.metrics(e)['accuracy']*100 for e in done],True); evolution(done,'Palavras corretas por minuto',[db.metrics(e)['wcpm'] for e in done]); st.caption('Velocidade calculada sobre a gravação completa.');
        for p in patterns(done):
            with st.container(border=True): st.subheader(p['category']); st.write(p['suggestion']); st.caption(f"{p['activities']} gravações distintas. Sugestão exploratória.")
    else:
        base={e['student_id'] for e in done}; groups={}
        for e in done:
            for cat,_,_ in observations(e): groups.setdefault(cat,set()).add(e['student_id'])
        st.subheader('Pontos de atenção confirmados'); st.caption(f'Base: {len(base)} alunos com revisão concluída neste grupo. Categorias podem se sobrepor.')
        for cat,who in groups.items():
            with st.container(border=True): st.write(f'{cat} · {len(who)} alunos'); st.progress(len(who)/len(base)); st.write(CATALOG[cat])
        if not groups: st.info('Nenhuma divergência confirmada neste grupo. Isso não comprova ausência de dificuldades.')
    st.subheader('Histórico de avaliações concluídas')
    for e in reversed(done):
        m=db.metrics(e); st.write(f"{label(db,e)} · {number(m['accuracy']*100)}% · {number(m['wcpm'])} palavras corretas/min")
