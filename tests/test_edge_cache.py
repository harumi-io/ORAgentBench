import csv
import runpy
import tempfile
import unittest
from pathlib import Path


class CachePlacementTest(unittest.TestCase):
    def test_unsupported_zero_is_equivalent_to_omission(self):
        task = Path(__file__).resolve().parents[1] / 'harbor_tasks/edge_cache_content_placement'
        app = task / 'environment/app'
        checker = runpy.run_path(str(task / 'tests/evaluate_solution.py'))
        data = checker['load_data'](app)
        site, content = next(
            (s, c) for s, site in data['sites'].items() for c, item in data['contents'].items()
            if int(item['freshness_tier']) > int(site['max_freshness_tier_supported'])
        )
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'solution.csv'

            def evaluate(value):
                with path.open('w', newline='') as stream:
                    writer = csv.writer(stream)
                    writer.writerow(checker['COLUMNS'])
                    if value is not None:
                        writer.writerow(['cache', site, content, '', value])
                return checker['evaluate'](path, app)

            self.assertEqual(evaluate(0), evaluate(None))
            self.assertTrue(any('freshness' in e for e in evaluate(1)['errors']))
            self.assertTrue(any('binary' in e for e in evaluate(0.5)['errors']))
