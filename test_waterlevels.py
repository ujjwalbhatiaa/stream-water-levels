import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from waterlevels import read_csv, summarize


class WaterLevelsTests(unittest.TestCase):
    def test_irregular_samples_are_weighted_by_duration(self):
        result = summarize([(0, 10), (2, 30)], 0, 10, 10, 30)
        self.assertAlmostEqual(result['mean_level_cm'], 26)
        self.assertEqual(result['seconds_at_or_above_threshold'], 8)
        self.assertEqual(result['coverage_fraction'], 1)

    def test_stale_values_leave_gaps(self):
        result = summarize([(0, 10), (9, 30)], 0, 20, 4, 20)
        self.assertEqual(result['missing_seconds'], 12)
        self.assertEqual(result['mean_level_cm'], 20)
        self.assertEqual(result['seconds_at_or_above_threshold'], 4)

    def test_window_clips_both_sides(self):
        result = summarize([(0, 4), (7, 10), (13, 500)], 5, 10, 20, 5)
        self.assertEqual(result['covered_seconds'], 5)
        self.assertAlmostEqual(result['mean_level_cm'], 7.6)

    def test_no_coverage(self):
        result = summarize([(-10, 50), (7, 70)], 0, 7, 1, 10)
        self.assertEqual(result['coverage_fraction'], 0)
        self.assertIsNone(result['mean_level_cm'])

    def test_invalid_data(self):
        for rows in [[(0, float('nan'))], [(0, -1)], [(0, 1), (0, 2)], [(1, 2), (0, 2)]]:
            with self.subTest(rows=rows), self.assertRaises(ValueError):
                summarize(rows, 0, 9, 3, 1)
        with self.assertRaises(ValueError):
            summarize([], 2, 2, 3, 1)

    def test_csv_validation(self):
        self.assertEqual(read_csv('second,level_cm\n1,10.5\n'), [(1, 10.5)])
        for text in ('t,level\n1,3\n', 'second,level_cm\n1\n', 'second,level_cm\n1,3,4\n'):
            with self.subTest(text=text), self.assertRaises(ValueError):
                read_csv(text)

    def test_cli(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / 'demo.csv'
            p.write_text('second,level_cm\n0,5\n10,20\n', encoding='utf-8')
            run = subprocess.run([sys.executable, str(Path(__file__).with_name('waterlevels.py')),
                                  str(p), '--start', '0', '--stop', '25', '--max-age', '10',
                                  '--threshold', '15'], text=True, capture_output=True, check=True)
            result = json.loads(run.stdout)
            self.assertEqual(result['seconds_at_or_above_threshold'], 10)
            self.assertEqual(result['missing_seconds'], 5)
