import unicodedata


def normalize(text):
    text = unicodedata.normalize('NFC', text).lower()
    return ' '.join(''.join(c if c.isalnum() or c.isspace() else ' ' for c in text).split())
