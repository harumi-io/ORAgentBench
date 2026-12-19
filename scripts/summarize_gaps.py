"""Compare single-step objectives to the same reference, per measured attempt."""
import argparse
import json
from pathlib import Path
from statistics import mean


def historical(row):
    # Clipped quality alone cannot recover an objective gap.
    loss = None
    if row['feasibility']:
        task = row['problem_path'].split('/')[-1]
        metrics = Path(__file__).resolve().parents[1] / 'harbor_tasks' / task / 'tests/reference_metrics.json'
        ref = json.loads(metrics.read_text())
        target = ref['reference_objective']
        if row.get('checker_reference_objective') != target or row.get('checker_agent_objective') is None:
            raise ValueError(f'{task}: missing objective or different reference; cannot rescore')
        delta = row['checker_agent_objective'] - target
        if ref['objective_sense'] == 'maximize':
            delta = -delta
        loss = round(delta / max(abs(target), 1e-8), 12)
    return row['feasibility'], loss, row['correct']


def attempts(path):
    if path.is_dir():
        for file in path.rglob('reward_details.json'):
            row = json.loads(file.read_text())
            if 'v2_pass' in row:
                yield row['feasibility'], row['relative_loss'], row['v2_pass']
    else:
        with path.open() as rows:
            for row in map(json.loads, rows):
                if row.get('infra_failure'):
                    continue
                if 'v2_pass' in row:
                    yield row['feasibility'], row.get('relative_loss'), row['v2_pass']
                elif 'problem_path' in row:
                    yield historical(row)
                elif not row['feasibility']:
                    yield 0, None, False
                else:
                    raise ValueError('Missing relative loss and original objectives; cannot rescore')


def summarize(rows):
    if not rows:
        raise ValueError('No scored single-step attempts')
    losses = [loss for _, loss, _ in rows if loss is not None]
    return {
        'attempts': len(rows),
        'feasibility_rate': mean(bool(feasible) for feasible, _, _ in rows),
        'measured_objectives': len(losses),
        'mean_relative_loss': mean(losses) if losses else None,
        'within_1pct_rate': sum(g < 0.01 for g in losses) / len(rows),
        'within_5pct_rate': sum(g < 0.05 for g in losses) / len(rows),
        'legacy_pass_rate': mean(bool(passed) for _, _, passed in rows),
    }


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('path', type=Path, help='V3 verifier log tree or runs.jsonl for one study arm')
    print(json.dumps(summarize(list(attempts(parser.parse_args().path))), indent=2))
