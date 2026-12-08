"""Word-isolated IPA candidates, not observed or canonical phonemes."""
import shutil
import subprocess
import unicodedata
from functools import lru_cache


def parse_ipa(raw):
    tokens = []
    for part in raw.strip().split('|'):
        part = unicodedata.normalize('NFC', part.replace('ˈ', '').replace('ˌ', '').strip())
        if part:
            if any(c.isspace() for c in part):
                raise ValueError(f'Unexpected IPA token: {part!r}')
            tokens.append(part)
    if not tokens:
        raise ValueError('Empty IPA output')
    return tokens


class G2P:
    def __init__(self, executable='espeak-ng'):
        self.executable = shutil.which(executable)
        if not self.executable:
            raise RuntimeError(f'{executable} not installed')
        self.version = subprocess.check_output([self.executable, '--version'], text=True, timeout=10).strip()

    @lru_cache(maxsize=4096)
    def convert(self, word):

        if not word or not all(c.isalpha() for c in word):
            return {
                'word': word,
                'status': 'unsupported_token',
                'ipa': None,
                'units': None
            }

        result = subprocess.run(
            [
                self.executable,
                '-q',
                '-v', 'pt-br',
                '--ipa=1',
                '--sep=|',
                word
            ],
            encoding='utf-8',
            capture_output=True,
            check=True,
            timeout=15
        )

        raw = result.stdout.strip()

        try:
            units = parse_ipa(raw)

        except ValueError as exc:
            raise ValueError(
                f"G2P conversion failed for word={word!r}. "
                f"stdout={result.stdout!r}, "
                f"stderr={result.stderr!r}"
            ) from exc

        return {
            'word': word,
            'status': 'ok',
            'ipa': raw.replace('|', ''),
            'units': units
        }

