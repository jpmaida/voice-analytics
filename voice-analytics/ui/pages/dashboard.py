import json
import streamlit as st
import plotly.graph_objects as go
from ui.components import choose, active, complete, metrics, label, go as navigate
from ui.formatters import number, date_label
from ui.charts import evolution
from product.insights import CATALOG, patterns
from product.dashboard_insights import (confirmed, by_student, categories, collective,
    overdue, vocabulary, activity_positions, ordered)
from linguistic.normalization import normalize


def chart(fig, title, key, ytitle=None):
    fig.update_layout(title=title, template='plotly_white', height=fig.layout.height or 340,
        margin=dict(l=40,r=25,t=65,b=55), xaxis=dict(tickangle=0),
        yaxis_title=ytitle, font=dict(color='#12345b'))
    st.plotly_chart(fig, use_container_width=True, key=key)


def actions(items):
    st.subheader('Principais insights e próximas ações')
    for title, detail in items:
        with st.container(border=True):
            st.markdown('**'+title+'**'); st.write(detail)


def render(db, individual=False):
    st.title('Evolução do aluno' if individual else 'Minha turma')
    c=choose('Turma',db.rows('classes'),key='dash-class-'+str(individual))
    ss=[s for s in db.rows('students') if s['class_id']==c['id']]
    if individual: ss=[choose('Aluno',ss,key='dash-student')]
    else: ss=active(ss)
    ids={s['id'] for s in ss}
    es=[e for e in db.rows('evaluations') if e['student_id'] in ids]
    pending=[e for e in es if not complete(db,e)]
    if not individual:
        assessed={e['student_id'] for e in es}
        metrics([('Alunos ativos',len(ids)),('Alunos avaliados',len(assessed)),('Cobertura',number(100*len(assessed)/len(ids),0)+'%' if ids else '—'),('A revisar',len(pending))])
        days=st.number_input('Intervalo de acompanhamento (dias)',min_value=1,max_value=365,value=30)
        never,late=overdue(ss,es,days)
        actions([('Revisões pendentes',f'{len(pending)} avaliações aguardam confirmação.'),('Alunos sem avaliação',', '.join(s['name'] for s in never) or 'Nenhum.'),('Nova avaliação sugerida',', '.join(s['name'] for s in late) or 'Nenhum aluno atingiu o intervalo configurado.')])
    if pending:
        with st.expander(f'{len(pending)} avaliações aguardando revisão'):
            for e in pending: st.write(label(db,e))
            st.button('Ir para revisão',on_click=navigate,args=('Revisar leitura',))
    protocols={a['id']:a['protocol'] for a in db.rows('activities')}
    choices=sorted({protocols[e['activity_id']] for e in es})
    if not choices: st.info('Ainda não há avaliações.'); return
    protocol=st.selectbox('Grupo de atividades comparáveis',choices,key='dash-protocol-'+str(individual))
    done=confirmed(db,[e for e in es if protocols[e['activity_id']]==protocol])
    st.caption('Indicadores de desempenho: somente revisões concluídas, gravações distintas por aluno e grupo comparável. Velocidade sobre a gravação completa.')
    if not done: st.info('Ainda não há revisões concluídas neste grupo.'); return
    if individual: student_dashboard(db,done)
    else: class_dashboard(db,ss,done)


def class_dashboard(db,ss,done):
    groups=by_student(done); latest=[v[-1] for v in groups.values()]; n=len(latest)
    metrics([('Alunos com revisão concluída',n),('Precisão média',number(100*sum(db.metrics(e)['accuracy'] for e in latest)/n)+'%'),('Palavras corretas/min (média)',number(sum(db.metrics(e)['wcpm'] for e in latest)/n))])
    st.caption('Uma última avaliação concluída por aluno no grupo selecionado.')
    comparison=collective(db,done)
    st.subheader('Evolução coletiva')
    if comparison:
        st.caption(f"Mesmos {comparison['n']} alunos com pelo menos duas avaliações. Datas individuais podem variar.")
        for k,title,unit in [('accuracy','Precisão média','%'),('wcpm','Palavras corretas por minuto','')]:
            vals=comparison[k]; fig=go.Figure(go.Scatter(x=['Primeira','Última'],y=vals,mode='lines+markers+text',text=[number(v)+unit for v in vals],textposition='top center',line=dict(color='#087ce5',width=3)))
            fig.update_yaxes(range=[0,105] if unit else [0,max(vals+[1])*1.25],ticksuffix=unit)
            chart(fig,title,'class-'+k)
        st.write(f"{comparison['improved']} de {comparison['n']} alunos aumentaram a precisão entre a primeira e a última avaliação comparável.")
    else: st.info('São necessárias duas gravações concluídas por aluno para comparar a evolução.')
    st.subheader('Mapa de dificuldades da turma')
    counts={s:categories(v) for s,v in groups.items()}
    prevalence={cat:sum(c[cat]>0 for c in counts.values()) for cat in CATALOG}
    fig=go.Figure(go.Bar(x=list(prevalence.values()),y=list(prevalence),orientation='h',marker_color='#087ce5',text=list(prevalence.values()),textposition='auto'))
    fig.update_xaxes(range=[0,n],title='Alunos com ocorrência')
    chart(fig,'Ocorrências confirmadas','class-difficulties')
    st.caption(f'Base: {n} alunos com revisão concluída. Todo o histórico do grupo; categorias podem se sobrepor.')
    st.subheader('Mapa de atenção pedagógica por aluno')
    names=[s['name'] for s in ss]; z=[[counts[s['id']][cat] if s['id'] in counts else None for cat in CATALOG] for s in ss]
    fig=go.Figure(go.Heatmap(z=z,x=['Omissões','Encontros consonantais*','Outras'],y=[f'{i+1}. {name}' for i,name in enumerate(names)],colorscale=[[0,'#e6f5eb'],[1,'#087ce5']],zmin=0,zmax=max([v for row in z for v in row if v is not None]+[1]),text=[['—' if v is None else str(v) for v in row] for row in z],texttemplate='%{text}',hoverongaps=False,colorbar=dict(title='Ocorrências')))
    fig.update_layout(height=max(340,32*len(ss)+100)); chart(fig,'Ocorrências por aluno','class-heat')
    st.caption('— = sem revisão concluída. Zero = nenhuma ocorrência registrada. Contagens dependem da exposição aos textos; não são níveis de gravidade. *Possível redução identificada por comparação textual.')
    actions([(cat,f'{v} de {n} alunos. {CATALOG[cat]}') for cat,v in prevalence.items() if v] or [('Acompanhamento','Nenhuma divergência confirmada neste grupo; continue acompanhando a leitura.')])


def student_dashboard(db,done):
    first,last=db.metrics(done[0]),db.metrics(done[-1]); r=json.loads(done[-1]['report']); n=len(r['reference_tokens'])
    metrics([('Última precisão',number(last['accuracy']*100)+'%'),('Palavras corretas/min',number(last['wcpm'])),('Avaliações concluídas',len(done))])
    if len(done)>1:
        st.subheader('Primeira e última avaliação')
        st.table([{'Indicador':'Precisão','Primeira':number(first['accuracy']*100)+'%','Última':number(last['accuracy']*100)+'%','Variação':number((last['accuracy']-first['accuracy'])*100)+' p.p.'},{'Indicador':'Palavras corretas/min','Primeira':number(first['wcpm']),'Última':number(last['wcpm']),'Variação':number(last['wcpm']-first['wcpm'])}])
    evolution(done,'Precisão de leitura',[db.metrics(e)['accuracy']*100 for e in done],True)
    evolution(done,'Palavras corretas por minuto',[db.metrics(e)['wcpm'] for e in done])
    fig=go.Figure(go.Scatter(x=[db.metrics(e)['wcpm'] for e in done],y=[100*db.metrics(e)['accuracy'] for e in done],mode='lines+markers',text=[date_label(e['created']) for e in done],hovertemplate='%{text}<br>%{x:.1f} palavras/min · %{y:.1f}%<extra></extra>',line=dict(color='#087ce5')))
    fig.update_xaxes(title='Palavras corretas/min'); fig.update_yaxes(range=[0,105],ticksuffix='%'); chart(fig,'Velocidade × precisão','student-scatter','Precisão')
    fig=go.Figure(); dates=[date_label(e['created']).split(' às ')[0]+f' · {i+1}' for i,e in enumerate(done)]
    for cat in CATALOG:
        fig.add_bar(name=cat,x=dates,y=[100*categories([e])[cat]/len(json.loads(e['report'])['reference_tokens']) for e in done])
    fig.update_layout(barmode='group',legend=dict(orientation='h',y=-.3)); chart(fig,'Evolução das dificuldades','student-errors','Ocorrências por 100 palavras')
    st.subheader('Palavras para praticar')
    vocab=vocabulary(done)
    if vocab: st.table([{'Palavra esperada':w,'Leitura observada':h,'Ocorrências':f'{k}/{total}'} for w,h,k,total in vocab])
    else: st.info('Nenhuma divergência confirmada.')
    st.subheader('Perfil de leitura — última avaliação')
    omissions=categories([done[-1]])['Omissão de palavra']
    for title,v in [('Palavras corretas',last['accuracy']),('Palavras sem omissão',1-omissions/n),('Palavras sem outras divergências',1-(last['incorrect']-omissions)/n)]: st.progress(v,text=f'{title}: {number(v*100)}%')
    st.caption('Dimensões sobrepostas, sem nota geral. Pausas são estimativas automáticas, não erros confirmados.')
    st.write(f"Pausas localizadas: {len(r.get('pauses',[]))}"+(' (cobertura parcial)' if r.get('pauses_partial') else ''))
    items=[]
    if len(done)>1:
        a=last['accuracy']-first['accuracy']; b=last['wcpm']-first['wcpm']; items.append(('Mudança observada',f'Precisão: {number(a*100)} p.p.; palavras corretas/min: {number(b)}. Considere as condições da leitura e o texto antes de interpretar a mudança.'))
    items.extend((p['category'],f"{p['activities']} gravações distintas. {p['suggestion']}") for p in patterns(done))
    actions(items or [('Acompanhamento','Realize novas atividades comparáveis para observar mudanças.')])
    st.subheader('Jornada de leitura')
    for e in reversed(done):
        m=db.metrics(e)
        with st.container(border=True):
            st.caption(date_label(e['created'])); st.write(db.get('activities',e['activity_id'])['title']); st.write(f"{number(m['accuracy']*100)}% de precisão · {number(m['wcpm'])} palavras corretas/min")
            st.caption(' · '.join(f'{cat}: {v}' for cat,v in categories([e]).items()) or 'Nenhuma divergência confirmada.')


def activity_dashboard(db):
    st.title('Análise das atividades')
    c=choose('Turma',db.rows('classes'),key='activity-class'); a=choose('Atividade',db.rows('activities'),field='title',key='activity-analysis')
    ids={s['id'] for s in active(db.rows('students')) if s['class_id']==c['id']}
    rows=confirmed(db,[e for e in db.rows('evaluations') if e['student_id'] in ids and e['activity_id']==a['id']]); tokens=normalize(a['text']).split()
    valid,counts=activity_positions(rows,tokens); n=len(valid)
    if not n: st.info('Nenhuma avaliação concluída compatível com este texto.'); return
    metrics([('Alunos com revisão concluída',n),('Precisão média',number(100*sum(db.metrics(e)['accuracy'] for e in valid)/n)+'%'),('Palavras do texto',len(tokens))])
    st.caption('Última avaliação concluída por aluno. Cada posição do texto é analisada separadamente.')
    st.subheader('Mapa de calor do texto')
    import html
    spans=[]
    for i,(w,k) in enumerate(zip(tokens,counts)):
        color='#dcf3e4' if not k else f'rgba(232,62,66,{0.12+0.65*k/n:.3f})'
        spans.append(f'<span title="{k} de {n} alunos" style="display:inline-block;background:{color};padding:8px;margin:3px;border-radius:6px;color:#12345b">{html.escape(w)} <small>{k}/{n}</small></span>')
    st.markdown(' '.join(spans),unsafe_allow_html=True)
    st.caption('Texto normalizado. Verde: nenhuma divergência registrada; vermelho mais intenso: maior proporção de alunos com divergência.')
    top=sorted([(i,w,k) for i,(w,k) in enumerate(zip(tokens,counts)) if k],key=lambda x:-x[2])
    if top:
        st.table([{'Posição':i+1,'Palavra':w,'Alunos':f'{k}/{n}','Proporção':number(100*k/n)+'%'} for i,w,k in top])
        actions([('Palavras para retomar',f'{top[0][1]} (posição {top[0][0]+1}): {top[0][2]} de {n} alunos. Considere uma leitura guiada do trecho.')])
    else: st.info('Nenhuma divergência confirmada neste texto.')
