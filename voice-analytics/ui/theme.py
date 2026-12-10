import streamlit as st

def apply():
    st.markdown('''<style>
    [data-testid="stSidebar"] {background:#073b7a;}
    [data-testid="stSidebar"] p, [data-testid="stSidebar"] h1, [data-testid="stSidebar"] h2, [data-testid="stSidebar"] h3 {color:white;}
    [data-testid="stSidebar"] button {background:#124b89;color:white;border:1px solid #4979a8;text-align:left;}
    [data-testid="stSidebar"] button[kind="primary"] {background:#087ce5;border-left:5px solid #ffd524;}
    [data-testid="stMetric"] {background:white;border:1px solid #dce6f1;border-radius:14px;padding:18px;}
    h1,h2,h3 {color:#073b7a;} .block-container {padding-top:2rem;max-width:1400px;}
    </style>''',unsafe_allow_html=True)
