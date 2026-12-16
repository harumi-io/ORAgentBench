import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


class ScoringTest(unittest.TestCase):
    def test_grade(self):
        tasks = Path(__file__).resolve().parents[1] / 'harbor_tasks'
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for task, sign in [('aerospace_composite_autoclave_scheduling', 1), ('evtol_vertiport_recovery', -1)]:
                tests = tasks / task / 'tests'
                # Feed synthetic evaluator output to the packaged scoring stage.
                code = (tests / 'test.sh').read_text().split("python - <<'PY'\n")[1].split('\nPY\n')[0]
                code = code.replace('/logs/verifier/', '').replace('/tests/', '')
                ref = json.loads((tests / 'reference_metrics.json').read_text())
                ref['reference_objective'] = sign * 100
                for feasible, cost, bound, expected in [
                    (True, 99, None, 2), (True, 100.1, None, 1.976), (True, 105, None, 0.8),
                    (True, 110, None, 0), (False, 99, None, 0), (True, 101, 90, 0.9), (True, 100, 100, 2),
                ]:
                    ref['best_bound'] = None if bound is None else sign * bound
                    (root / 'reference_metrics.json').write_text(json.dumps(ref))
                    (root / 'evaluation.json').write_text(json.dumps({'feasible': feasible, 'objective': sign * cost}))
                    subprocess.run([sys.executable, '-c', code], cwd=root, check=True)
                    score = json.loads((root / 'reward.json').read_text())['quality']
                    self.assertAlmostEqual(score, expected)
                    self.assertEqual(score > 0.8, expected > 0.8)
