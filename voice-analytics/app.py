import io,json,html
import streamlit as st
import soundfile as sf
import plotly.graph_objects as go
from educational.engine import reviewed_metrics
import hashlib

st.set_page_config(page_title='Leia | Teacher Playground',page_icon='📖',layout='wide')
st.title('📖 Leia — Inteligência educacional')
st.caption('Teacher Playground • MVP 4.0 • ambiente experimental local')
with st.sidebar:
    st.header('Atividade')
    f=st.file_uploader('Relatório educacional JSON',type=['json'])
    audio=st.file_uploader('Áudio original WAV',type=['wav'])
    st.info('Use amostras autorizadas e anonimizadas. Não há autenticação ou armazenamento seguro neste MVP.')
if not f: st.info('Carregue educational_report.json para iniciar.'); st.stop()
try:
    raw=f.getvalue(); r=json.loads(raw); assert r['schema_version']=='4.0'
except Exception:
    st.error('Relatório inválido ou versão incompatível.'); st.stop()
key=hashlib.sha256(raw).hexdigest()
if st.session_state.get('report_key')!=key:
    st.session_state.report_key=key; st.session_state.decisions={}
d=st.session_state.decisions
signal=sr=None
if audio:
    if hashlib.sha256(audio.getvalue()).hexdigest()!=r['audio_sha256']: st.error('O áudio não corresponde ao relatório.')
    else:
        try: signal,sr=sf.read(io.BytesIO(audio.getvalue()),always_2d=True)
        except Exception: st.error('Não foi possível ler o WAV.')
def play(interval=None):
    if signal is None: st.caption('Carregue o WAV original correspondente para ouvir.'); return
    s=signal if interval is None else signal[max(0,int(interval[0]*sr)):min(len(signal),int(interval[1]*sr)+1)]
    if len(s):
        buf=io.BytesIO(); sf.write(buf,s,sr,format='WAV',subtype='PCM_16'); st.audio(buf.getvalue(),format='audio/wav')
labels={'pending':'Aguardando revisão','correct':'Leitura correta','divergence':'Divergência confirmada','uncertain':'Inconclusivo'}
metrics=reviewed_metrics(r,d)
with st.container(border=True):
    st.markdown('### Texto da atividade'); st.write(r['reference']); play()
a,b,c,e=st.columns(4); a.metric('Palavras esperadas',len(r['reference_tokens'])); b.metric('Gravação',f"{r['duration_seconds']:.2f} s"); c.metric('Ocorrências candidatas',len(r['occurrences'])); e.metric('Palavras revisadas',metrics['correct']+metrics['incorrect'])
tabs=st.tabs(['Visão geral','Leitura','Fluência','Revisão','Relatório'])
with tabs[0]:
    st.subheader('Concordância textual dos modelos')
    for name,m in r['models'].items():
        st.write(name); st.progress(m['agreement'],text=f"{m['agreement']:.1%} de correspondências")
    st.warning('Concordância do ASR não é precisão confirmada do leitor.')
    st.write(r['difficulty_patterns'])
with tabs[1]:
    name=st.selectbox('Modelo',list(r['models'])); m=r['models'][name]; st.write(m['text'])
    st.dataframe(m['operations'],hide_index=True,use_container_width=True)
    if m['words']:
        i=st.selectbox('Ouvir palavra reconhecida',range(len(m['words'])),format_func=lambda i:f"{i+1}. {m['words'][i]['label']}")
        w=m['words'][i]; play([max(0,w['start']-.2),min(r['duration_seconds'],w['end']+.2)])
with tabs[2]:
    base=st.radio('Base temporal',['Intervalo estimado da leitura','Gravação completa'],horizontal=True)
    for name,m in r['models'].items():
        st.write(name); x,y=st.columns(2); prefix='recording_' if base=='Gravação completa' else ''
        for col,label,k in [(x,'Palavras reconhecidas/min','recognized_wpm' if not prefix else 'recording_wpm'),(y,'Correspondências/min',prefix+'matched_wpm')]:
            v=m[k]; col.metric(label,f'{v:.1f}' if v is not None else 'Não avaliado')
    fig=go.Figure(); ws=r['models']['large-v2']['words']
    for w in ws: fig.add_trace(go.Bar(x=[w['end']-w['start']],base=[w['start']],y=['Leitura'],orientation='h',name=w['label'],hovertemplate=w['label']+'<extra></extra>'))
    fig.update_layout(barmode='overlay',xaxis_title='Tempo (s)',height=250); st.plotly_chart(fig,use_container_width=True)
    for p in r['pauses']: st.write(f"Após **{p['after']}**: {p['seconds']*1000:.0f} ms — "+('compatível com pontuação' if p['punctuation_compatible'] else 'contexto a revisar'))
    st.caption('Estimativas exploratórias; não equivalem a uma avaliação padronizada de fluência.')
    st.write(r['behavior_limit']); st.write(r['behavior_candidates'] or 'Nenhuma repetição adjacente encontrada na transcrição (não prova ausência).')
with tabs[3]:
    st.subheader('Ocorrências para revisão')
    for o in r['occurrences']:
        with st.container(border=True):
            st.write('Esperado:',o['expected'] or 'Inserção candidata'); st.write(o['hypotheses'])
            if o['interval']: play(o['interval'])
            else: st.caption('Sem localização confiável; ouça a gravação completa.')
            if o['kind']=='insertion':
                st.caption('Inserção: confirmar ocorrência, não conta como palavra esperada.')
            opts=list(labels); d[o['id']]=st.radio('Revisão',opts,index=opts.index(d.get(o['id'],'pending')),format_func=labels.get,key=key+o['id'])
            with st.expander('Evidência técnica G2P'): st.json(o['sound_candidates'])
    with st.expander('Revisar todas as demais palavras (necessário para precisão confirmada)'):
        flagged={o['id'] for o in r['occurrences']}
        for i,t in enumerate(r['reference_tokens']):
            k=f'word-{i}'
            if k in flagged: continue
            st.write(f'{i+1}. {t}')
            opts=list(labels); d[k]=st.radio('Revisão',opts,index=opts.index(d.get(k,'pending')),format_func=labels.get,key=key+k)
with tabs[4]:
    metrics=reviewed_metrics(r,d); st.subheader('Síntese da revisão')
    st.write(f"Corretas confirmadas: {metrics['correct']} | Divergências confirmadas: {metrics['incorrect']} | Pendentes/inconclusivas: {metrics['unresolved']}")
    st.metric('Precisão confirmada',f"{metrics['accuracy']:.1%}" if metrics['accuracy'] is not None else 'Pendente')
    st.metric('Palavras corretas/min (gravação completa)',f"{metrics['wcpm']:.1f}" if metrics['wcpm'] is not None else 'Pendente')
    st.write('Revise as evidências antes de registrar dificuldades. Observe recorrência em outras atividades.')
    st.download_button('Exportar relatório com revisão',json.dumps({**r,'review':d,'reviewed_metrics':metrics},ensure_ascii=False,indent=2),file_name='educational_review.json',mime='application/json')
    st.caption('Revisões mantidas apenas na sessão; exporte antes de fechar.')
