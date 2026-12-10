import io,json,hashlib,os
import streamlit as st
import soundfile as sf
import pandas as pd
from product.auth import current_principal
from product.store import Store
from product.pipeline import analyze
from product.insights import patterns, observations
from educational.engine import review_interval

from dotenv import load_dotenv

load_dotenv()

st.set_page_config(page_title='Leia | Espaço do professor',page_icon='📖',layout='wide')
try: db=Store(os.getenv('LEIA_DATA_DIR','.leia-data'),current_principal())
except RuntimeError as exc: st.error(str(exc)); st.stop()
st.sidebar.title('📖 Leia')
st.sidebar.caption('Acompanhamento da leitura')
page=st.sidebar.radio('Meu espaço',['Início','Turmas e alunos','Atividades','Nova avaliação','Revisar leitura','Acompanhamento'])
st.sidebar.warning('Ambiente local experimental. Use apenas dados fictícios ou amostras autorizadas. Sem autenticação.')
classes=db.rows('classes'); students=db.rows('students'); activities=db.rows('activities'); evaluations=db.rows('evaluations')
def choose(label,rows,field='name',key=None):
    if not rows: st.info('Cadastre os dados necessários primeiro.'); st.stop()
    return st.selectbox(label,rows,format_func=lambda r:r[field],key=key)
def add(table,**values):
    try: db.add(table,**values); st.rerun()
    except ValueError as exc: st.error(str(exc))
def label(e):
    return f"{next((s['name'] for s in students if s['id']==e['student_id']),'Aluno')} — {next((a['title'] for a in activities if a['id']==e['activity_id']),'Atividade')} — {e['created'][:16]}"
def complete(e):
    m=db.metrics(e); return m['unresolved']==0 and m['extra_pending']==0
if page=='Início':
    st.title('Olá, professor!'); st.write('Organize suas atividades e acompanhe a aprendizagem da leitura.')
    for c,l,v in zip(st.columns(4),['Turmas','Alunos','Avaliações','A revisar'],[len(classes),len(students),len(evaluations),sum(not complete(e) for e in evaluations)]): c.metric(l,v)
    st.subheader('Minhas turmas')
    for c in classes:
        ids={s['id'] for s in students if s['class_id']==c['id']}; es=[e for e in evaluations if e['student_id'] in ids]
        with st.container(border=True): st.markdown('**'+c['name']+'**'); st.write(f'{len(ids)} alunos · {sum(not complete(e) for e in es)} avaliações a revisar')
    st.info('Comece cadastrando uma turma, uma atividade e uma gravação de leitura.')
elif page=='Turmas e alunos':
    st.title('Minhas turmas')
    with st.form('class'):
        name=st.text_input('Nome da turma'); submitted=st.form_submit_button('Cadastrar turma')
        if submitted: add('classes',name=name)
    c=choose('Turma',classes)
    with st.form('student'):
        name=st.text_input('Identificação fictícia do aluno'); submitted=st.form_submit_button('Cadastrar aluno')
        if submitted: add('students',name=name,class_id=c['id'])
    for s in students:
        if s['class_id']==c['id']: st.write(s['name'])
elif page=='Atividades':
    st.title('Atividades de leitura')
    with st.form('activity'):
        title=st.text_input('Título'); text=st.text_area('Texto que será lido'); protocol=st.text_input('Grupo de comparação (mesmo nível, condições e protocolo)',help='Use o mesmo identificador somente para atividades comparáveis.'); submitted=st.form_submit_button('Salvar atividade')
        if submitted: add('activities',title=title,text=text,protocol=protocol)
    for a in activities:
        with st.expander(a['title']): st.write(a['text']); st.caption('Grupo: '+a['protocol'])
elif page=='Nova avaliação':
    st.title('Nova avaliação de leitura'); c=choose('Turma',classes); s=choose('Aluno',[s for s in students if s['class_id']==c['id']]); a=choose('Atividade',activities,'title'); st.write(a['text'])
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
elif page=='Revisar leitura':
    st.title('Revisão da leitura')
    if not evaluations: st.info('Nenhuma avaliação disponível.'); st.stop()
    e=st.selectbox('Avaliação',evaluations,format_func=label); eid=e['id']; r=json.loads(e['report']); d=json.loads(e['review']); raw=db.audio(eid)
    if hashlib.sha256(raw).hexdigest()!=r['audio_sha256']: st.error('Gravação incompatível.'); st.stop()
    st.write(r['reference']); st.audio(raw,format='audio/wav'); m=db.metrics(e); st.progress((m['correct']+m['incorrect'])/len(r['reference_tokens']),text=f"{m['correct']+m['incorrect']} palavras revisadas")
    signal,sr=sf.read(io.BytesIO(raw),always_2d=True)
    def play(interval, source="mfa"):
        if interval:
            if source != 'mfa': st.caption('Localização aproximada. Confirme ouvindo a gravação completa.')
            buf=io.BytesIO(); sf.write(buf,signal[max(0,int(interval[0]*sr)):min(len(signal),int(interval[1]*sr)+1)],sr,format='WAV'); st.audio(buf.getvalue(),format='audio/wav'); st.caption(f'Trecho de {interval[1]-interval[0]:.2f} s')
        else: st.info('Trecho sem localização segura. Ouça a gravação completa acima.')
    flags={o['id']:o for o in r['occurrences']}; tokens=r['reference_tokens']; keys=[f'word-{i}' for i in range(len(tokens))]; keys=list(flags)+[k for k in keys if k not in flags]
    options={'pending':'A revisar','correct':'Sem divergência','divergence':'Divergência confirmada','uncertain':'Inconclusivo'}
    k=st.selectbox('Palavra ou ocorrência para revisar',keys,format_func=lambda k: ('⚑ ' if k in flags else '')+(flags[k]['expected'] or 'Possível palavra adicional' if k in flags else tokens[int(k.split('-')[1])])+ ' — '+options[d.get(k,{}).get('status','pending')],key=eid+'selection')
    if k in flags:
        o=flags[k]; st.info('A leitura deste trecho merece conferência. A sinalização não comprova dificuldade.'); play(o['interval'], o.get('timing_source','mfa'))
    else:
        i=int(k.split('-')[1]); model=r['models']['large-v2']; op=next(x for x in model['operations'] if x['reference_index']==i); j=op['hypothesis_index']
        if j is not None:
            w=model['words'][j]; interval, source=review_interval([w],r['duration_seconds']); play(interval,source)
        else: play(None)
    old=d.get(k,{})
    with st.form(eid+k):
        status=st.radio('Sua avaliação',list(options),format_func=options.get,index=list(options).index(old.get('status','pending'))); observed=st.text_input('O que foi lido? (se divergente; use [omissão] quando aplicável)',value=old.get('observed','')); save=st.form_submit_button('Salvar revisão')
        if save:
            d[k]={'status':status,'observed':observed};
            try: db.review(eid,d); st.rerun()
            except ValueError as exc: st.error(str(exc))
    with st.form(eid+'bulk'):
        confirmed=st.checkbox('Ouvi a leitura completa e confirmei as palavras restantes sem sinalização.')
        if st.form_submit_button('Confirmar restantes') and confirmed:
            for i in range(len(tokens)):
                k=f'word-{i}'
                if k not in flags and d.get(k,{}).get('status','pending')=='pending': d[k]={'status':'correct','observed':''}
            db.review(eid,d); st.rerun()
    st.subheader('Síntese da atividade'); m=db.metrics(e); st.write(f"{m['correct']} palavras corretas · {m['incorrect']} divergências · {m['unresolved']} pendentes")
    if complete(e): st.metric('Precisão confirmada',f"{m['accuracy']:.1%}"); st.metric('Palavras corretas/min (gravação completa)',f"{m['wcpm']:.1f}")
    else: st.info('Conclua a revisão para obter os indicadores confirmados.')
    if r.get('pauses_partial'): st.caption('Análise de pausas parcial: alguns trechos não puderam ser localizados com segurança.')
    for p in r['pauses']: st.write(f"Pausa após {p['after']}: {p['seconds']:.2f} s — "+('compatível com a pontuação' if p['punctuation_compatible'] else 'contexto a conferir'))
    st.caption('Não avalia compreensão, hesitações ou autocorreções. Não constitui diagnóstico.')
    lines=['Relatório de leitura',label(e),f"Corretas: {m['correct']}; divergentes: {m['incorrect']}; pendentes: {m['unresolved']}; palavras adicionais a revisar: {m['extra_pending']}"]
    if complete(e): lines += [f"Precisão: {m['accuracy']:.1%}",f"Palavras corretas/min (gravação completa): {m['wcpm']:.1f}"]
    lines += [f'{w} → {h}: {cat}' for cat,w,h in observations(e)]
    st.download_button('Baixar síntese pedagógica','\n'.join(lines),file_name='relatorio-leitura.txt')
else:
    st.title('Acompanhamento da aprendizagem'); c=choose('Turma',classes); ss=[s for s in students if s['class_id']==c['id']]; ids={s['id'] for s in ss}; es=[e for e in evaluations if e['student_id'] in ids]; st.write(f'{len(ss)} alunos · {len(es)} avaliações · {sum(not complete(e) for e in es)} pendentes')
    st.subheader('Pontos de atenção da turma'); groups={}
    for e in es:
        for cat,_,_ in observations(e): groups.setdefault(cat,set()).add(e['student_id'])
    for cat,who in groups.items(): st.write(f'{cat}: {len(who)} de {len({e["student_id"] for e in es})} alunos com avaliação registrada')
    if not groups: st.info('Nenhuma divergência confirmada registrada. Isso não comprova ausência de dificuldades.')
    s=choose('Acompanhar aluno',ss); own=[e for e in es if e['student_id']==s['id']]; protocols={a['id']:a['protocol'] for a in activities}; choices=sorted({protocols[e['activity_id']] for e in own})
    if choices:
        protocol=st.selectbox('Grupo de atividades comparáveis',choices); rows=[{'Data':e['created'],'Precisão (%)':100*db.metrics(e)['accuracy'],'Palavras corretas/min':db.metrics(e)['wcpm']} for e in own if complete(e) and protocols[e['activity_id']]==protocol]
        if rows: st.line_chart(pd.DataFrame(rows).set_index('Data'),y='Precisão (%)'); st.line_chart(pd.DataFrame(rows).set_index('Data'),y='Palavras corretas/min')
        else: st.info('Ainda não há avaliações concluídas neste grupo.')
    st.subheader('Possíveis padrões recorrentes')
    for p in patterns(own):
        with st.container(border=True):
            st.write(f"**{p['category']}** — {p['activities']} avaliações distintas"); st.write('; '.join(f'{w} → {h}' for _,w,h in p['examples'])); st.write('Sugestão: '+p['suggestion']); st.caption('Reavalie em atividades comparáveis. Sugestão exploratória, sujeita à avaliação pedagógica.')
    if not patterns(own): st.info('Ainda não há evidências revisadas suficientes para sinalizar recorrência.')
