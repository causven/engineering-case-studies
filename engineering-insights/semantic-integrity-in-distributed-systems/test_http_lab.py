import unittest
from http_lab import observe

class HTTPTests(unittest.TestCase):
    def test_normal(self):
        r = observe('normal')
        self.assertEqual((r['http'], r['actual']), (200, 90))
    def test_false_success(self):
        r = observe('false-success')
        self.assertEqual((r['http'], r['actual']), (200, 100))
    def test_disconnect_ambiguity(self):
        a, b = map(observe, ('disconnect-before', 'disconnect-after'))
        self.assertEqual((a['http'], b['http']), (None, None))
        self.assertEqual((a['actual'], b['actual']), (100, 90))

if __name__ == '__main__':
    unittest.main(verbosity=2)
