"""Identity boundary. Local mode is NOT authentication; OIDC fails closed until MVP 6."""
import os
from dataclasses import dataclass

@dataclass(frozen=True)
class Principal:
    issuer: str
    subject: str
    name: str

    @property
    def owner(self):
        import json
        return json.dumps([self.issuer,self.subject],separators=(',',':'))

def current_principal():
    if os.getenv('LEIA_AUTH_MODE','local') != 'local':
        raise RuntimeError('Autenticação institucional ainda não habilitada nesta versão.')
    return Principal('local-development','demo-teacher','Professor')
