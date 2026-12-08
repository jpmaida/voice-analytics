import unittest
from linguistic.g2p import parse_ipa
from linguistic.phonological_comparison import compare


class FakeEngine:
    def convert(self, word):
        return {'word': word, 'units': list(word), 'status': 'ok'}


class TestG2P(unittest.TestCase):
    def test_units(self):
        self.assertEqual(parse_ipa('dʒ|ˈa|s'), ['dʒ', 'a', 's'])
    def test_deletion(self):
        row = compare('Nas', 'As', FakeEngine())['word_comparison'][0]
        self.assertEqual(row['candidate_sound_differences'][0]['reference'], 'n')
        self.assertEqual(row['candidate_sound_differences'][0]['operation'], 'deletion')
    def test_whole_word(self):
        self.assertIsNone(compare('nas', '', FakeEngine())['word_comparison'][0]['unit_alignment'])
    def test_no_reference(self):
        self.assertIsNone(compare(None, 'as', FakeEngine())['expected_words'])
