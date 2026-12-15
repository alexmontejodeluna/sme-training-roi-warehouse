"""Alejandro Montejo de Luna · Comprobaciones independientes del ejercicio."""
import unittest
from itertools import product

from transferencia.auditar import audit, build, read_cases


class Transfer(unittest.TestCase):
    def setUp(self):
        self.rows = read_cases()

    def test_denominators(self):
        a = audit(self.rows)
        self.assertEqual((a['n'], a['first'], a['observed'], a['passed']), (30, 27, 20, 18))
        self.assertEqual(a['first'] * a['observed'], a['passed'] * a['n'])
        self.assertEqual(a['cells'], {'11': 17, '10': 2, '01': 1, '00': 0, '1?': 8, '0?': 2})

    def test_all_completions(self):
        a = audit(self.rows)
        missing = [r for r in self.rows if r['dia_7'] == '']
        counts = []
        for pattern in product((0, 1), repeat=len(missing)):
            fill = dict(zip([r['caso'] for r in missing], pattern))
            count = sum(int(r['dia_7']) if r['dia_7'] else fill[r['caso']] for r in self.rows)
            counts.append(count)
            self.assertEqual(count * 100 >= 80 * len(self.rows), sum(pattern) >= a['needed'])
        self.assertEqual(len(counts), 1024)
        self.assertEqual((min(counts), max(counts)), (a['passed'], a['maximum']))
        self.assertEqual((a['target'], a['needed']), (24, 6))

    def test_no_follow_up(self):
        a = audit([dict(r, dia_7='') for r in self.rows])
        self.assertEqual((a['observed'], a['passed'], a['maximum']), (0, 0, 30))

    def test_rounding_and_boundaries(self):
        self.assertEqual(audit(self.rows, 81)['target'], 25)
        self.assertEqual(audit(self.rows, 60)['needed'], 0)
        self.assertGreater(audit(self.rows, 94)['needed'], 10)

    def test_bad_rows(self):
        for rows in ([], self.rows + self.rows[:1], [dict(self.rows[0], dia_7='9')],
                     [dict(self.rows[0], con_apoyo='')], [dict(self.rows[0], caso='')]):
            with self.assertRaises(ValueError):
                audit(rows)

    def test_artifacts_match(self):
        for path, text in build().items():
            self.assertEqual(path.read_text(encoding='utf-8'), text)
