from i18n import tr, observed_label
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
    st.subheader(tr('ui.principais_insights_e_proximas_acoes'))
    for title, detail in items:
        with st.container(border=True):
            st.markdown('**'+title+'**'); st.write(detail)


def render(db, individual=False):
    st.title(tr('ui.evolucao_do_aluno.032871c9') if individual else tr('ui.minha_turma.42ccfd52'))
    c=choose(tr('ui.turma'),db.rows('classes'),key='dash-class-'+str(individual))
    ss=[s for s in db.rows('students') if s['class_id']==c['id']]
    if individual: ss=[choose(tr('ui.aluno'),ss,key='dash-student')]
    else: ss=active(ss)
    ids={s['id'] for s in ss}
    es=[e for e in db.rows('evaluations') if e['student_id'] in ids]
    pending=[e for e in es if not complete(db,e)]
    if not individual:
        assessed={e['student_id'] for e in es}
        metrics([(tr('ui.alunos_ativos'),len(ids)),(tr('ui.alunos_avaliados'),len(assessed)),(tr('ui.cobertura'),number(100*len(assessed)/len(ids),0)+'%' if ids else '—'),(tr('ui.a_revisar'),len(pending))])
        days=st.number_input(tr('ui.intervalo_de_acompanhamento_dias'),min_value=1,max_value=365,value=30, key='i18n-dashboard-39-13-')
        never,late=overdue(ss,es,days)
        actions([(tr('ui.revisoes_pendentes'),tr('ui.0_avaliacoes_aguardam_confirmacao', len(pending))),(tr('ui.alunos_sem_avaliacao'),', '.join(s['name'] for s in never) or tr('ui.nenhum')),(tr('ui.nova_avaliacao_sugerida'),', '.join(s['name'] for s in late) or tr('ui.nenhum_aluno_atingiu_o_intervalo_configurado'))])
    if pending:
        with st.expander(tr('ui.0_avaliacoes_aguardando_revisao', len(pending))):
            for e in pending: st.write(label(db,e))
            st.button(tr('ui.ir_para_revisao'),on_click=navigate,args=('Revisar leitura',), key='i18n-dashboard-45-12-')
    protocols={a['id']:a['protocol'] for a in db.rows('activities')}
    choices=sorted({protocols[e['activity_id']] for e in es})
    if not choices: st.info(tr('ui.ainda_nao_ha_avaliacoes')); return
    protocol=st.selectbox(tr('ui.grupo_de_atividades_comparaveis'),choices,key='dash-protocol-'+str(individual))
    done=confirmed(db,[e for e in es if protocols[e['activity_id']]==protocol])
    st.caption(tr('ui.indicadores_de_desempenho_somente_revisoes_concluidas_g'))
    if not done: st.info(tr('ui.ainda_nao_ha_revisoes_concluidas_neste_grupo')); return
    if individual: student_dashboard(db,done)
    else: class_dashboard(db,ss,done)


def class_dashboard(db,ss,done):
    groups=by_student(done); latest=[v[-1] for v in groups.values()]; n=len(latest)
    metrics([(tr('ui.alunos_com_revisao_concluida'),n),(tr('ui.precisao_media'),number(100*sum(db.metrics(e)['accuracy'] for e in latest)/n)+'%'),(tr('ui.palavras_corretas_min_media'),number(sum(db.metrics(e)['wcpm'] for e in latest)/n))])
    st.caption(tr('ui.uma_ultima_avaliacao_concluida_por_aluno_no_grupo_selec'))
    comparison=collective(db,done)
    st.subheader(tr('ui.evolucao_coletiva'))
    if comparison:
        st.caption(tr('ui.mesmos_0_alunos_com_pelo_menos_duas_avaliacoes_datas_in', comparison['n']))
        for k,title,unit in [('accuracy',tr('ui.precisao_media'),'%'),('wcpm',tr('ui.palavras_corretas_por_minuto'),'')]:
            vals=comparison[k]; fig=go.Figure(go.Scatter(x=[tr('ui.primeira'),tr('ui.ultima')],y=vals,mode='lines+markers+text',text=[number(v)+unit for v in vals],textposition='top center',line=dict(color='#087ce5',width=3)))
            fig.update_yaxes(range=[0,105] if unit else [0,max(vals+[1])*1.25],ticksuffix=unit)
            chart(fig,title,'class-'+k)
        st.write(tr('ui.0_de_1_alunos_aumentaram_a_precisao_entre_a_primeira_e_', comparison['improved'], comparison['n']))
    else: st.info(tr('ui.sao_necessarias_duas_gravacoes_concluidas_por_aluno_par'))
    st.subheader(tr('ui.mapa_de_dificuldades_da_turma'))
    counts={s:categories(v) for s,v in groups.items()}
    prevalence={cat:sum(c[cat]>0 for c in counts.values()) for cat in CATALOG}
    fig=go.Figure(go.Bar(x=list(prevalence.values()),y=[tr(cat) for cat in prevalence],orientation='h',marker_color='#087ce5',text=list(prevalence.values()),textposition='auto'))
    fig.update_xaxes(range=[0,n],title=tr('ui.alunos_com_ocorrencia'))
    chart(fig,tr('ui.ocorrencias_confirmadas'),'class-difficulties')
    st.caption(tr('ui.base_0_alunos_com_revisao_concluida_todo_o_historico_do', n))
    st.subheader(tr('ui.mapa_de_atencao_pedagogica_por_aluno'))
    names=[s['name'] for s in ss]; z=[[counts[s['id']][cat] if s['id'] in counts else None for cat in CATALOG] for s in ss]
    fig=go.Figure(go.Heatmap(z=z,x=[tr('ui.omissoes'),tr('ui.encontros_consonantais'),tr('ui.outras')],y=[f'{i+1}. {name}' for i,name in enumerate(names)],colorscale=[[0,'#e6f5eb'],[1,'#087ce5']],zmin=0,zmax=max([v for row in z for v in row if v is not None]+[1]),text=[['—' if v is None else str(v) for v in row] for row in z],texttemplate='%{text}',hoverongaps=False,colorbar=dict(title=tr('ui.ocorrencias'))))
    fig.update_layout(height=max(340,32*len(ss)+100)); chart(fig,tr('ui.ocorrencias_por_aluno'),'class-heat')
    st.caption(tr('ui.sem_revisao_concluida_zero_nenhuma_ocorrencia_registrad'))
    actions([(tr(cat),tr('ui.0_de_1_alunos_2', v, n, tr(CATALOG[cat]))) for cat,v in prevalence.items() if v] or [(tr('ui.acompanhamento.9eadfdab'),tr('ui.nenhuma_divergencia_confirmada_neste_grupo_continue_aco'))])


def student_dashboard(db,done):
    first,last=db.metrics(done[0]),db.metrics(done[-1]); r=json.loads(done[-1]['report']); n=len(r['reference_tokens'])
    metrics([(tr('ui.ultima_precisao'),number(last['accuracy']*100)+'%'),(tr('ui.palavras_corretas_min'),number(last['wcpm'])),(tr('ui.avaliacoes_concluidas'),len(done))])
    if len(done)>1:
        st.subheader(tr('ui.primeira_e_ultima_avaliacao'))
        st.table([{tr('ui.indicador'):tr('ui.precisao'),tr('ui.primeira'):number(first['accuracy']*100)+'%',tr('ui.ultima'):number(last['accuracy']*100)+'%',tr('ui.variacao'):number((last['accuracy']-first['accuracy'])*100)+' p.p.'},{tr('ui.indicador'):tr('ui.palavras_corretas_min'),tr('ui.primeira'):number(first['wcpm']),tr('ui.ultima'):number(last['wcpm']),tr('ui.variacao'):number(last['wcpm']-first['wcpm'])}])
    evolution(done,tr('ui.precisao_de_leitura'),[db.metrics(e)['accuracy']*100 for e in done],True)
    evolution(done,tr('ui.palavras_corretas_por_minuto'),[db.metrics(e)['wcpm'] for e in done])
    fig=go.Figure(go.Scatter(x=[db.metrics(e)['wcpm'] for e in done],y=[100*db.metrics(e)['accuracy'] for e in done],mode='lines+markers',text=[date_label(e['created']) for e in done],hovertemplate='%{text}<br>%{x:.1f} '+tr('ui.palavras_corretas_min')+' · %{y:.1f}%<extra></extra>',line=dict(color='#087ce5')))
    fig.update_xaxes(title=tr('ui.palavras_corretas_min')); fig.update_yaxes(range=[0,105],ticksuffix='%'); chart(fig,tr('ui.velocidade_precisao'),'student-scatter',tr('ui.precisao'))
    fig=go.Figure(); dates=[date_label(e['created']).split(' às ')[0]+f' · {i+1}' for i,e in enumerate(done)]
    for cat in CATALOG:
        fig.add_bar(name=tr(cat),x=dates,y=[100*categories([e])[cat]/len(json.loads(e['report'])['reference_tokens']) for e in done])
    fig.update_layout(barmode='group',legend=dict(orientation='h',y=-.3)); chart(fig,tr('ui.evolucao_das_dificuldades'),'student-errors',tr('ui.ocorrencias_por_100_palavras'))
    st.subheader(tr('ui.palavras_para_praticar'))
    vocab=vocabulary(done)
    if vocab: st.table([{tr('ui.palavra_esperada'):w,tr('ui.leitura_observada'):observed_label(h),tr('ui.ocorrencias'):f'{k}/{total}'} for w,h,k,total in vocab])
    else: st.info(tr('ui.nenhuma_divergencia_confirmada'))
    st.subheader(tr('ui.perfil_de_leitura_ultima_avaliacao'))
    omissions=categories([done[-1]])['Omissão de palavra']
    for title,v in [(tr('ui.palavras_corretas'),last['accuracy']),(tr('ui.palavras_sem_omissao'),1-omissions/n),(tr('ui.palavras_sem_outras_divergencias'),1-(last['incorrect']-omissions)/n)]: st.progress(v,text=f'{title}: {number(v*100)}%')
    st.caption(tr('ui.dimensoes_sobrepostas_sem_nota_geral_pausas_sao_estimat'))
    st.write(tr('ui.pausas_localizadas_0', len(r.get('pauses', [])))+(tr('ui.cobertura_parcial') if r.get('pauses_partial') else ''))
    items=[]
    if len(done)>1:
        a=last['accuracy']-first['accuracy']; b=last['wcpm']-first['wcpm']; items.append((tr('ui.mudanca_observada'),tr('ui.precisao_0_p_p_palavras_corretas_min_1_considere_as_con', number(a * 100), number(b))))
    items.extend((tr(p['category']),tr('ui.0_gravacoes_distintas_1', p['activities'], tr(p['suggestion']))) for p in patterns(done))
    actions(items or [(tr('ui.acompanhamento.9eadfdab'),tr('ui.realize_novas_atividades_comparaveis_para_observar_muda'))])
    st.subheader(tr('ui.jornada_de_leitura'))
    for e in reversed(done):
        m=db.metrics(e)
        with st.container(border=True):
            st.caption(date_label(e['created'])); st.write(db.get('activities',e['activity_id'])['title']); st.write(tr('ui.0_de_precisao_1_palavras_corretas_min', number(m['accuracy'] * 100), number(m['wcpm'])))
            st.caption(' · '.join(f'{tr(cat)}: {v}' for cat,v in categories([e]).items()) or tr('ui.nenhuma_divergencia_confirmada'))


def activity_dashboard(db):
    st.title(tr('ui.analise_das_atividades.b0273445'))
    c=choose(tr('ui.turma'),db.rows('classes'),key='activity-class'); a=choose(tr('ui.atividade'),db.rows('activities'),field='title',key='activity-analysis')
    ids={s['id'] for s in active(db.rows('students')) if s['class_id']==c['id']}
    rows=confirmed(db,[e for e in db.rows('evaluations') if e['student_id'] in ids and e['activity_id']==a['id']]); tokens=normalize(a['text']).split()
    valid,counts=activity_positions(rows,tokens); n=len(valid)
    if not n: st.info(tr('ui.nenhuma_avaliacao_concluida_compativel_com_este_texto')); return
    metrics([(tr('ui.alunos_com_revisao_concluida'),n),(tr('ui.precisao_media'),number(100*sum(db.metrics(e)['accuracy'] for e in valid)/n)+'%'),(tr('ui.palavras_do_texto'),len(tokens))])
    st.caption(tr('ui.ultima_avaliacao_concluida_por_aluno_cada_posicao_do_te'))
    st.subheader(tr('ui.mapa_de_calor_do_texto'))
    import html
    spans=[]
    for i,(w,k) in enumerate(zip(tokens,counts)):
        color='#dcf3e4' if not k else f'rgba(232,62,66,{0.12+0.65*k/n:.3f})'
        spans.append(f'''<span title="{html.escape(tr('ui.0_de_1_alunos', k, n), quote=True)}" style="display:inline-block;background:{color};padding:8px;margin:3px;border-radius:6px;color:#12345b">{html.escape(w)} <small>{k}/{n}</small></span>''')
    st.markdown(' '.join(spans),unsafe_allow_html=True)
    st.caption(tr('ui.texto_normalizado_verde_nenhuma_divergencia_registrada_'))
    top=sorted([(i,w,k) for i,(w,k) in enumerate(zip(tokens,counts)) if k],key=lambda x:-x[2])
    if top:
        st.table([{tr('ui.posicao'):i+1,tr('ui.palavra'):w,tr('ui.alunos.f72f85e1'):f'{k}/{n}',tr('ui.proporcao'):number(100*k/n)+'%'} for i,w,k in top])
        actions([(tr('ui.palavras_para_retomar'),tr('ui.0_posicao_1_2_de_3_alunos_considere_uma_leitura_guiada_', top[0][1], top[0][0] + 1, top[0][2], n))])
    else: st.info(tr('ui.nenhuma_divergencia_confirmada_neste_texto'))
