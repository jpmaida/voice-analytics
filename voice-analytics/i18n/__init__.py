"""Session-local language selection. Stored evidence is never translated."""
import os
from .translator import DEFAULT_LANGUAGE, SUPPORTED_LANGUAGES, translate, source_keys

LANGUAGE_KEY = 'leia_language'

def initialize():
    import streamlit as st
    default = os.getenv('LEIA_DEFAULT_LANGUAGE', DEFAULT_LANGUAGE)
    if default not in SUPPORTED_LANGUAGES:
        default = DEFAULT_LANGUAGE
    if st.session_state.get(LANGUAGE_KEY) not in SUPPORTED_LANGUAGES:
        st.session_state[LANGUAGE_KEY] = default

def get_language():
    import streamlit as st
    return st.session_state.get(LANGUAGE_KEY, DEFAULT_LANGUAGE)

def tr(key, *args):
    return translate(key, get_language(), *args)

def language_selector():
    import streamlit as st
    # Fixed multilingual label keeps the selector's widget identity stable
    # on Streamlit versions where a translated label changes the widget ID.
    st.sidebar.selectbox('Idioma / Language / Idioma', list(SUPPORTED_LANGUAGES),
                         format_func=SUPPORTED_LANGUAGES.get, key=LANGUAGE_KEY)

def error_message(exc):
    message = str(exc)
    if message in source_keys():
        return tr(message)
    return tr('Não foi possível concluir a operação.')

def observed_label(value):
    # Only the internal omission marker is translated, never actual words.
    return tr('[omissão]') if value == '[omissão]' else value
