import csv
import json
import runpy
import tempfile
import unittest
from pathlib import Path

from source.scripts import export_harbor_tasks as export


def packet(root):
    app = root / 'environment/app'
    return {p.relative_to(app): p.read_bytes() for p in app.rglob('*') if p.is_file()}


class PublicRulesTest(unittest.TestCase):
    def test_declared_csv_columns_match_submission_templates(self):
        for template in export.DEFAULT_OUTPUT_DIR.glob('*/environment/app/submissions/solution_template.csv'):
            config = template.parents[1] / 'data/config.json'
            if not config.exists():
                continue
            data = json.loads(config.read_text())
            columns = data.get('solution_columns', data.get('solution_schema'))
            if columns is None:
                continue
            with self.subTest(task=template.parents[3].name), template.open(newline='') as stream:
                if isinstance(columns, dict):
                    columns = columns['columns']
                elif isinstance(columns, str):
                    columns = columns.split(',')
                self.assertEqual(columns, next(csv.reader(stream)))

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

    def test_tower_service_value_at_latency_threshold(self):
        task = export.DEFAULT_OUTPUT_DIR / 'cell_tower_coverage_expansion'
        value = runpy.run_path(str(task / 'tests/evaluate_solution.py'))['area_value']
        area = dict(population=10, resident_value=2, enterprise_devices=3,
                    device_value=5, critical_facility=1)
        link = dict(signal_score=5, demand_mbps=10, latency_ms=12)
        cfg = dict(signal_value_multiplier=0.004)
        self.assertAlmostEqual(value(area, link, cfg), 985.2)
        link['latency_ms'] = 13
        self.assertAlmostEqual(value(area, link, cfg), 977.0)

    def test_single_step_packets_match_export_and_keep_grader_private(self):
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
                    export.write_grading_note(dest)
                    self.assertTrue(packet(dest) == packet(task), 'public inputs or templates differ')
                    if task.name == 'sterile_processing_robust_schedule':
                        export.write_solution(task.name, dest)
                        self.assertEqual((dest / 'solution/case_seed.csv').read_bytes(),
                                         (task / 'solution/case_seed.csv').read_bytes())
                    brief = 'environment/app/PROBLEM_STATEMENT.md'
                    for file in ['tests/test.sh', 'tests/evaluate_solution.py', 'tests/reference_metrics.json']:
                        self.assertTrue((dest / file).read_bytes() == (task / file).read_bytes(), file)
                    reference = json.loads((task / 'tests/reference_metrics.json').read_text())
                    text = (task / brief).read_text()
                    self.assertEqual(text.count('## Submission grading'), 1)
                    self.assertIn(reference['objective_sense'].capitalize() + ' the stated objective', text)
                    self.assertIn('less than 5% loss', text)
                    files = packet(task)
                    files[instruction] = instruction.read_bytes()
                    for path, content in files.items():
                        self.assertIn(path.suffix, {'.csv', '.json', '.md'}, path)
                        self.assertNotIn(path.name, {'reference_metrics.json', 'case_seed.csv'})
                        for marker in (b'public-validator', b'public validator', b'```python',
                                       b'evaluate_solution.py', b'def evaluate(', b'def validate_and_score('):
                            self.assertFalse(marker in content.lower(), (path, marker))
