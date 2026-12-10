import io,json,hashlib
import streamlit as st
import soundfile as sf
from educational.engine import review_interval
from product.insights import observations
from ui.components import complete as is_complete, label as evaluation_label, progress,status

def render(db):
    evaluations=db.rows("evaluations")
    complete=lambda e:is_complete(db,e)
    label=lambda e:evaluation_label(db,e)
    st.title('Revisão da leitura')
    if not evaluations: st.info('Nenhuma avaliação disponível.'); st.stop()
    students=db.rows('students'); classes=db.rows('classes'); activities=db.rows('activities')
    f1,f2,f3=st.columns(3)
    c=f1.selectbox('Turma',[None]+classes,format_func=lambda x:x['name'] if x else 'Todas')
    ss=[x for x in students if not c or x['class_id']==c['id']]
    student=f2.selectbox('Aluno',[None]+ss,format_func=lambda x:x['name'] if x else 'Todos')
    activity=f3.selectbox('Atividade',[None]+activities,format_func=lambda x:x['title'] if x else 'Todas')
    state=st.radio('Situação',['Todas','A revisar','Concluídas'],horizontal=True)
    evaluations=[x for x in evaluations if x['student_id'] in {s['id'] for s in ss} and (not student or x['student_id']==student['id']) and (not activity or x['activity_id']==activity['id']) and (state=='Todas' or complete(x)==(state=='Concluídas'))]
    if not evaluations: st.info('Nenhuma avaliação neste filtro.'); return
    by_id={x['id']:x for x in evaluations}; eid_selected=st.selectbox('Avaliação',list(by_id),format_func=lambda x:label(by_id[x]),key='review-evaluation'); e=by_id[eid_selected]; st.caption(status(db,e)); eid=e['id']; r=json.loads(e['report']); d=json.loads(e['review']); raw=db.audio(eid)
    if hashlib.sha256(raw).hexdigest()!=r['audio_sha256']: st.error('Gravação incompatível.'); st.stop()
    st.write(r['reference']); st.audio(raw,format='audio/wav'); m=db.metrics(e); n,total=progress(db,e); st.progress(n/total,text=f'{n} de {total} itens confirmados')
    signal,sr=sf.read(io.BytesIO(raw),always_2d=True)
    def play(interval, source="mfa"):
        if interval:
            if source != 'mfa': st.caption('Localização aproximada. Confirme ouvindo a gravação completa.')
            buf=io.BytesIO(); sf.write(buf,signal[max(0,int(interval[0]*sr)):min(len(signal),int(interval[1]*sr)+1)],sr,format='WAV'); st.audio(buf.getvalue(),format='audio/wav'); st.caption(f'Trecho de {interval[1]-interval[0]:.2f} s')
        else: st.info('Trecho sem localização segura. Ouça a gravação completa acima.')
    flags={o['id']:o for o in r['occurrences']}; tokens=r['reference_tokens']; keys=[f'word-{i}' for i in range(len(tokens))]; keys=list(flags)+[k for k in keys if k not in flags]
    options={'pending':'A revisar','correct':'Sem divergência','divergence':'Divergência confirmada','uncertain':'Inconclusivo'}
    st.caption('Selecione uma palavra. ✓ confirmada · ! divergência · ⚑ conferir · ? inconclusiva · ○ pendente')
    selection=eid+'-selected'
    if selection not in st.session_state: st.session_state[selection]=keys[0]
    for start in range(0,len(tokens),6):
        for i,col in enumerate(st.columns(6),start):
            if i>=len(tokens): break
            wordkey=f'word-{i}'; state=d.get(wordkey,{}).get('status','pending'); symbol={'correct':'✓','divergence':'!','uncertain':'?','pending':'⚑' if wordkey in flags else '○'}[state]
            col.button(f'{symbol} {tokens[i]}',key=eid+'-btn-'+wordkey,type='primary' if st.session_state[selection]==wordkey else 'secondary',on_click=lambda k=wordkey:st.session_state.update({selection:k}),use_container_width=True)
    for extra in [x for x in keys if not x.startswith('word-')]:
        st.button('Possível palavra adicional · '+options[d.get(extra,{}).get('status','pending')],key=eid+extra,on_click=lambda k=extra:st.session_state.update({selection:k}))
    k=st.session_state[selection]
    st.subheader(flags[k]['expected'] or 'Possível palavra adicional' if k in flags else tokens[int(k.split('-')[1])])
    if k in flags:
        o=flags[k]; st.info('A leitura deste trecho merece conferência. A sinalização não comprova dificuldade.'); play(o['interval'], o.get('timing_source','mfa'))
    else:
        i=int(k.split('-')[1]); model=r['models']['large-v2']; op=next(x for x in model['operations'] if x['reference_index']==i); j=op['hypothesis_index']
        if j is not None:
            w=model['words'][j]; interval, source=review_interval([w],r['duration_seconds']); play(interval,source)
        else: play(None)
    old=d.get(k,{})
    def commit(status_value,observed=''):
        try:
            db.review(eid,{**d,k:{'status':status_value,'observed':observed}}); st.rerun()
        except ValueError as exc: st.error(str(exc))
    st.caption('Decisão atual: '+options[old.get('status','pending')])
    c1,c2,c3=st.columns(3)
    if c1.button('✓ Sem divergência',key=eid+k+'ok',use_container_width=True): commit('correct')
    if c2.button('Não consegui identificar',key=eid+k+'uncertain',use_container_width=True): commit('uncertain')
    if c3.button('Voltar para pendente',key=eid+k+'pending',use_container_width=True): commit('pending')
    with st.expander('Registrar divergência',expanded=old.get('status')=='divergence'):
        with st.form(eid+k+'divergence'):
            omitted=st.checkbox('Palavra omitida',value=old.get('observed')=='[omissão]')
            observed=st.text_input('O que foi lido? (obrigatório, exceto omissão)',value=old.get('observed','') if old.get('observed')!='[omissão]' else '')
            if st.form_submit_button('Confirmar divergência'): commit('divergence','[omissão]' if omitted else observed)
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