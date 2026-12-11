import ast
import os
import unittest
from pathlib import Path
from string import Formatter
from types import SimpleNamespace
from unittest.mock import patch
from i18n import initialize, get_language, observed_label, error_message, tr
from i18n.translator import catalog, source_keys, translate, SUPPORTED_LANGUAGES

class InternationalizationTests(unittest.TestCase):
    def test_catalog_integrity(self):
        base = catalog('pt-BR')
        self.assertEqual(set(source_keys().values()), set(base))
        for lang in SUPPORTED_LANGUAGES:
            other = catalog(lang)
            self.assertEqual(set(base), set(other))
            for key, value in base.items():
                fields = lambda s: sorted((f, spec, conv or '') for _,f,spec,conv in Formatter().parse(s) if f is not None)
                self.assertEqual(fields(value), fields(other[key]), (lang,key))
                self.assertTrue(other[key].strip())

    def test_static_ui_keys(self):
        root = Path(__file__).resolve().parents[1]
        for path in [root/'app_product.py', *root.glob('ui/**/*.py')]:
            tree = ast.parse(path.read_text(encoding='utf-8'), feature_version=(3,11))
            for n in ast.walk(tree):
                if isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id=='tr' and n.args and isinstance(n.args[0],ast.Constant):
                    key=n.args[0].value
                    self.assertIn(source_keys().get(key,key),catalog('pt-BR'),(path,key))

    def test_translations_and_fallback(self):
        self.assertEqual(translate('Minha turma','en-US'),'My class')
        self.assertEqual(translate('Minha turma','es-ES'),'Mi clase')
        self.assertEqual(translate('Minha turma','unknown'),'Minha turma')
        self.assertEqual(translate('{0} de {1} itens confirmados','en-US',3,5),'3 of 5 items confirmed')
        self.assertEqual(translate('Precisão: {0:.1%}','es-ES',.864),'Precisión: 86.4%')

    def test_session_and_evidence(self):
        fake=SimpleNamespace(session_state={'page':'Minha turma'})
        with patch.dict('sys.modules',{'streamlit':fake}), patch.dict(os.environ,{'LEIA_DEFAULT_LANGUAGE':'en-US'}):
            initialize(); self.assertEqual(get_language(),'en-US')
            self.assertEqual(observed_label('[omissão]'),'[omission]')
            self.assertEqual(observed_label('prato'),'prato')
            self.assertEqual(error_message(ValueError('Campos inválidos')),'Invalid fields')
            fake.session_state['leia_language']='es-ES'; initialize()
            self.assertEqual(tr('Minha turma'),'Mi clase')
            self.assertEqual(fake.session_state['page'],'Minha turma')
            self.assertEqual(observed_label('pato'),'pato')

    def test_invalid_default(self):
        fake=SimpleNamespace(session_state={})
        with patch.dict('sys.modules',{'streamlit':fake}), patch.dict(os.environ,{'LEIA_DEFAULT_LANGUAGE':'invalid'}):
            initialize(); self.assertEqual(get_language(),'pt-BR')
