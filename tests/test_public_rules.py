import csv
import runpy
import tempfile
import unittest
from pathlib import Path

from source.scripts import export_harbor_tasks as export


def packet(root):
    app = root / 'environment/app'
    return {p.relative_to(app): p.read_bytes() for p in app.rglob('*') if p.is_file()}


class PublicRulesTest(unittest.TestCase):
    def test_curbside_cannot_split_a_job_between_outcomes(self):
        task = export.DEFAULT_OUTPUT_DIR / 'curbside_delivery_slot_coordination'
        app = task / 'environment/app'
        checker = runpy.run_path(str(task / 'tests/evaluate_solution.py'))
        jobs = checker['load_data'](app)['jobs']
        with tempfile.TemporaryDirectory() as tmp:
            solution = Path(tmp) / 'solution.csv'
            rows = [['unserved', job, '', '', 1] for job in jobs]
            for split in (False, True):
                if split:
                    rows[0][-1] = 0.5
                    rows.append(rows[0])
                with solution.open('w', newline='') as out:
                    csv.writer(out).writerows([checker['COLUMNS'], *rows])
                self.assertEqual(checker['evaluate'](solution, app)['feasible'], not split)

    def test_single_step_packets_match_export_and_verifier(self):
        tasks = sorted(export.DEFAULT_OUTPUT_DIR.glob('*/instruction.md'))
        self.assertEqual(len(tasks), 99)
        self.assertEqual({p.parent.name for p in tasks},
                         {n for n in export.discover_tasks(None) if not export.multi_step_config(n)})
        with tempfile.TemporaryDirectory() as tmp:
            for instruction in tasks:
                task = instruction.parent
                with self.subTest(task=task.name):
                    dest = Path(tmp) / task.name
                    export.copy_public_env(task.name, dest)
                    export.write_tests(task.name, dest)
                    export.write_public_rules(dest)
                    self.assertTrue(packet(dest) == packet(task), 'public inputs or templates differ')
                    if task.name == 'sterile_processing_robust_schedule':
                        export.write_solution(task.name, dest)
                        self.assertEqual((dest / 'solution/case_seed.csv').read_bytes(),
                                         (task / 'solution/case_seed.csv').read_bytes())
                    brief = 'environment/app/PROBLEM_STATEMENT.md'
                    for file in ['tests/test.sh', 'tests/evaluate_solution.py', 'tests/reference_metrics.json']:
                        self.assertTrue((dest / file).read_bytes() == (task / file).read_bytes(), file)
                    public = (task / brief).read_text().split('```python public-validator\n')[1].split('\n```')[0]
                    self.assertEqual(public, (task / 'tests/evaluate_solution.py').read_text().rstrip())
                    compile(public, task.name, 'exec')
