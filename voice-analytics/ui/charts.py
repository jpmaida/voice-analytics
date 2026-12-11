from i18n import tr
import plotly.graph_objects as go
import streamlit as st
from ui.formatters import date_label

def evolution(rows, title, values, percent=False):
    labels=[f"{date_label(e['created']).split(' às ')[0]} · {i+1}" for i,e in enumerate(rows)]
    fig=go.Figure(go.Scatter(x=labels,y=values,mode='lines+markers+text',text=[f'{v:.1f}'+('%' if percent else '') for v in values],textposition='top center',line=dict(color='#087ce5',width=3),customdata=[date_label(e['created']) for e in rows],hovertemplate='%{customdata}<br>%{y:.1f}<extra></extra>'))
    fig.update_layout(title=title,template='plotly_white',height=320,margin=dict(l=35,r=25,t=65,b=45),xaxis=dict(tickangle=0, title=tr('ui.avaliacoes_em_ordem_cronologica')),yaxis=dict(range=[0,105] if percent else [0,max(values+[1])*1.2],ticksuffix='%' if percent else ''),showlegend=False)
    st.plotly_chart(fig,use_container_width=True)
