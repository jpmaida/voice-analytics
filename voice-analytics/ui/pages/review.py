from i18n import tr, error_message, observed_label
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
    st.title(tr('ui.revisao_da_leitura'))
    if not evaluations: st.info(tr('ui.nenhuma_avaliacao_disponivel')); st.stop()
    students=db.rows('students'); classes=db.rows('classes'); activities=db.rows('activities')
    f1,f2,f3=st.columns(3)
    c=f1.selectbox(tr('ui.turma'),[None]+classes,format_func=lambda x:x['name'] if x else tr('ui.todas'), key='i18n-review-16-6-')
    ss=[x for x in students if not c or x['class_id']==c['id']]
    student=f2.selectbox(tr('ui.aluno'),[None]+ss,format_func=lambda x:x['name'] if x else tr('ui.todos'), key='i18n-review-18-12-')
    activity=f3.selectbox(tr('ui.atividade'),[None]+activities,format_func=lambda x:x['title'] if x else tr('ui.todas'), key='i18n-review-19-13-')
    state=st.radio(tr('ui.situacao'),['all','pending','completed'],format_func=lambda v: tr({'all':'Todas','pending':'A revisar','completed':'Concluídas'}[v]),key='review-filter-status',horizontal=True)
    evaluations=[x for x in evaluations if x['student_id'] in {s['id'] for s in ss} and (not student or x['student_id']==student['id']) and (not activity or x['activity_id']==activity['id']) and (state=='all' or complete(x)==(state=='completed'))]
    if not evaluations: st.info(tr('ui.nenhuma_avaliacao_neste_filtro')); return
    by_id={x['id']:x for x in evaluations}; eid_selected=st.selectbox(tr('ui.avaliacao.b83b6158'),list(by_id),format_func=lambda x:label(by_id[x]),key='review-evaluation'); e=by_id[eid_selected]; st.caption(status(db,e)); eid=e['id']; r=json.loads(e['report']); d=json.loads(e['review']); raw=db.audio(eid)
    if hashlib.sha256(raw).hexdigest()!=r['audio_sha256']: st.error(tr('ui.gravacao_incompativel')); st.stop()
    st.write(r['reference']); st.audio(raw,format='audio/wav'); m=db.metrics(e); n,total=progress(db,e); st.progress(n/total,text=tr('ui.0_de_1_itens_confirmados', n, total))
    signal,sr=sf.read(io.BytesIO(raw),always_2d=True)
    def play(interval, source="mfa"):
        if interval:
            if source != 'mfa': st.caption(tr('ui.localizacao_aproximada_confirme_ouvindo_a_gravacao_comp'))
            buf=io.BytesIO(); sf.write(buf,signal[max(0,int(interval[0]*sr)):min(len(signal),int(interval[1]*sr)+1)],sr,format='WAV'); st.audio(buf.getvalue(),format='audio/wav'); st.caption(tr('ui.trecho_de_0_2f_s', interval[1] - interval[0]))
        else: st.info(tr('ui.trecho_sem_localizacao_segura_ouca_a_gravacao_completa_'))
    flags={o['id']:o for o in r['occurrences']}; tokens=r['reference_tokens']; keys=[f'word-{i}' for i in range(len(tokens))]; keys=list(flags)+[k for k in keys if k not in flags]
    options={'pending':tr('ui.a_revisar'),'correct':tr('ui.sem_divergencia.01c47cb0'),'divergence':tr('ui.divergencia_confirmada'),'uncertain':tr('ui.inconclusivo')}
    st.caption(tr('ui.selecione_uma_palavra_confirmada_divergencia_conferir_i'))
    selection=eid+'-selected'
    if selection not in st.session_state: st.session_state[selection]=keys[0]
    for start in range(0,len(tokens),6):
        for i,col in enumerate(st.columns(6),start):
            if i>=len(tokens): break
            wordkey=f'word-{i}'; state=d.get(wordkey,{}).get('status','pending'); symbol={'correct':'✓','divergence':'!','uncertain':'?','pending':'⚑' if wordkey in flags else '○'}[state]
            col.button(f'{symbol} {tokens[i]}',key=eid+'-btn-'+wordkey,type='primary' if st.session_state[selection]==wordkey else 'secondary',on_click=lambda k=wordkey:st.session_state.update({selection:k}),use_container_width=True)
    for extra in [x for x in keys if not x.startswith('word-')]:
        st.button(tr('ui.possivel_palavra_adicional.d8fbec8a')+options[d.get(extra,{}).get('status','pending')],key=eid+extra,on_click=lambda k=extra:st.session_state.update({selection:k}))
    k=st.session_state[selection]
    st.subheader(flags[k]['expected'] or tr('ui.possivel_palavra_adicional.81ba9d0c') if k in flags else tokens[int(k.split('-')[1])])
    if k in flags:
        o=flags[k]; st.info(tr('ui.a_leitura_deste_trecho_merece_conferencia_a_sinalizacao')); play(o['interval'], o.get('timing_source','mfa'))
    else:
        i=int(k.split('-')[1]); model=r['models']['large-v2']; op=next(x for x in model['operations'] if x['reference_index']==i); j=op['hypothesis_index']
        if j is not None:
            w=model['words'][j]; interval, source=review_interval([w],r['duration_seconds']); play(interval,source)
        else: play(None)
    old=d.get(k,{})
    def commit(status_value,observed=''):
        try:
            db.review(eid,{**d,k:{'status':status_value,'observed':observed}}); st.rerun()
        except ValueError as exc: st.error(error_message(exc))
    st.caption(tr('ui.decisao_atual')+options[old.get('status','pending')])
    c1,c2,c3=st.columns(3)
    if c1.button(tr('ui.sem_divergencia.b9eaced0'),key=eid+k+'ok',use_container_width=True): commit('correct')
    if c2.button(tr('ui.nao_consegui_identificar'),key=eid+k+'uncertain',use_container_width=True): commit('uncertain')
    if c3.button(tr('ui.voltar_para_pendente'),key=eid+k+'pending',use_container_width=True): commit('pending')
    with st.expander(tr('ui.registrar_divergencia'),expanded=old.get('status')=='divergence'):
        with st.form(eid+k+'divergence'):
            omitted=st.checkbox(tr('ui.palavra_omitida'),value=old.get('observed')=='[omissão]', key='i18n-review-65-20-'+eid+k)
            observed=st.text_input(tr('ui.o_que_foi_lido_obrigatorio_exceto_omissao'),value=old.get('observed','') if old.get('observed')!='[omissão]' else '', key='i18n-review-66-21-'+eid+k)
            if st.form_submit_button(tr('ui.confirmar_divergencia')): commit('divergence','[omissão]' if omitted else observed)
    with st.form(eid+'bulk'):
        confirmed=st.checkbox(tr('ui.ouvi_a_leitura_completa_e_confirmei_as_palavras_restant'), key='i18n-review-69-18-'+eid)
        if st.form_submit_button(tr('ui.confirmar_restantes')) and confirmed:
            for i in range(len(tokens)):
                k=f'word-{i}'
                if k not in flags and d.get(k,{}).get('status','pending')=='pending': d[k]={'status':'correct','observed':''}
            db.review(eid,d); st.rerun()
    st.subheader(tr('ui.sintese_da_atividade')); m=db.metrics(e); st.write(tr('ui.0_palavras_corretas_1_divergencias_2_pendentes', m['correct'], m['incorrect'], m['unresolved']))
    if complete(e): st.metric(tr('ui.precisao_confirmada'),f"{m['accuracy']:.1%}"); st.metric(tr('ui.palavras_corretas_min_gravacao_completa'),f"{m['wcpm']:.1f}")
    else: st.info(tr('ui.conclua_a_revisao_para_obter_os_indicadores_confirmados'))
    if r.get('pauses_partial'): st.caption(tr('ui.analise_de_pausas_parcial_alguns_trechos_nao_puderam_se'))
    for p in r['pauses']: st.write(tr('ui.pausa_apos_0_1_2f_s', p['after'], p['seconds'])+(tr('ui.compativel_com_a_pontuacao') if p['punctuation_compatible'] else tr('ui.contexto_a_conferir')))
    st.caption(tr('ui.nao_avalia_compreensao_hesitacoes_ou_autocorrecoes_nao_'))
    lines=[tr('ui.relatorio_de_leitura'),label(e),tr('ui.corretas_0_divergentes_1_pendentes_2_palavras_adicionai', m['correct'], m['incorrect'], m['unresolved'], m['extra_pending'])]
    if complete(e): lines += [tr('ui.precisao_0_1', m['accuracy']),tr('ui.palavras_corretas_min_gravacao_completa_0_1f', m['wcpm'])]
    lines += [f'{w} → {observed_label(h)}: {tr(cat)}' for cat,w,h in observations(e)]
    st.download_button(tr('ui.baixar_sintese_pedagogica'),'\n'.join(lines),file_name='relatorio-leitura.txt', key='i18n-review-84-4-'+eid)