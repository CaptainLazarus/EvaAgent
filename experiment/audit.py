#!/usr/bin/env python3
"""Check evidence integrity before producing the final comparison."""
import argparse
import hashlib
import json
from pathlib import Path

from llm import load_env_file

ROOT = Path(__file__).resolve().parent.parent


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input', type=Path, default=ROOT/'results/official-three-v1')
    args = parser.parse_args()
    root = args.input
    config = json.loads((root/'config.json').read_text())
    fixed_count = trial_count = calls = 0
    models = set()
    for name in config['subjects']:
        directory = root/name
        manifest = json.loads((directory/'source-sha256.json').read_text())
        for relative, digest in manifest.items():
            assert hashlib.sha256((directory/'source'/relative).read_bytes()).hexdigest() == digest, relative
        subject = json.loads((directory/'summary.json').read_text())
        assert subject['fixed']['default']['consistent'], name
        for group in subject['fixed'].values():
            assert len(group['runs']) == config['timing_repetitions']
            for record in group['runs']:
                fixed_count += 1
                if record['status'] == 'completed':
                    assert record['exit_code'] == 0 and record['alarms'] is not None
                    assert record['statements_reached'] is not None
        assert len(subject['llm']) == config['llm_repetitions'], f'{name}: incomplete trajectories'
        for trial in subject['llm']:
            trial_count += 1
            assert len(trial['rounds']) <= config['llm']['max_rounds']
            assert trial['calls'] == sum(len(r['decisions']) for r in trial['rounds'])
            assert trial['calls'] <= config['llm']['max_calls']
            calls += trial['calls']
            last = subject['fixed']['default']['representative']
            usage = {}
            for record in trial['rounds']:
                assert len(record['decisions']) <= config['llm']['targets_per_round']
                if record['accepted']:
                    assert record['eva']['status'] == 'completed'
                    last = record['eva']
                if record.get('eva', {}).get('status') in ('failed','timeout','incomplete'):
                    assert not record['accepted']
                    assert record['comparison_to_default']['resolved'] is None
                for decision in record['decisions']:
                    if 'api' in decision:
                        models.add(decision['api']['returned_model'] or 'unreported')
                        for key, value in decision['api']['usage'].items():
                            if type(value) is int:
                                usage[key] = usage.get(key, 0) + value
            assert trial['final_eva'] == last, f'{name}: final outcome is not the last complete result'
            assert trial['usage'] == usage, f'{name}: usage mismatch'
            assert trial['refinement_wall_seconds'] >= trial['refinement_eva_seconds']
    key = load_env_file(ROOT/'soclaas.env').get('SOCLAAS_API_KEY', '').encode()
    if key:
        for path in root.rglob('*'):
            if path.is_file() and not path.is_symlink():
                assert key not in path.read_bytes(), f'Credential present in evidence file: {path}'
    print(json.dumps({'integrity':'passed','fixed_runs':fixed_count,'llm_trials':trial_count,
                      'api_calls':calls,'returned_models':sorted(models),
                      'source_hashes':'unchanged','credential_scan':'passed'},indent=2))


if __name__ == '__main__':
    main()
