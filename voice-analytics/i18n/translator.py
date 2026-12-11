"""Static catalogs; no Streamlit dependency or global mutable locale."""
import json
import logging
from functools import lru_cache
from pathlib import Path

DEFAULT_LANGUAGE = 'pt-BR'
SUPPORTED_LANGUAGES = {'pt-BR': 'Português (Brasil)', 'en-US': 'English', 'es-ES': 'Español'}
ROOT = Path(__file__).parent
logger = logging.getLogger(__name__)

@lru_cache(maxsize=1)
def source_keys():
    return json.loads((ROOT / 'source_keys.json').read_text(encoding='utf-8'))

@lru_cache(maxsize=3)
def catalog(language):
    if language not in SUPPORTED_LANGUAGES:
        language = DEFAULT_LANGUAGE
    return json.loads((ROOT / 'locales' / f'{language}.json').read_text(encoding='utf-8'))

def translate(key, language=DEFAULT_LANGUAGE, *args):
    """Accept stable catalog keys or known Portuguese source messages."""
    key = source_keys().get(key, key)
    message = catalog(language).get(key)
    if message is None:
        logger.warning('Missing translation: %s (%s)', key, language)
        message = catalog(DEFAULT_LANGUAGE).get(key, key)
    return message.format(*args) if args else message
