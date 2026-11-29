#!/usr/bin/env python3
"""Reproducible three-library evaluation; never execute the analyzed C programs."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import shutil
import statistics
import subprocess
import time

from context import extract_candidates, _mask_comments_and_literals
from llm import chat_completion, load_env_file, validate_action
from run import run_eva, resolve_executable, render_annotation, build_prompt

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parent
UPSTREAM = REPO / 'codebases/frama-c-case-studies'


def save(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + '.tmp')
    temporary.write_text(json.dumps(value, indent=2) + '\n')
    temporary.replace(path)


def signature(diagnostic):
    return (diagnostic['file'], diagnostic['line'], diagnostic['message'])


def canonicalize(record, tree):
    unique = {}
    for item in record['diagnostics']:
        path = Path(item['file'])
        path = path if path.is_absolute() else tree / path
        try:
            item['file'] = str(path.resolve().relative_to(tree.resolve()))
        except ValueError:
            # Frama-C's symbolic FRAMAC_SHARE paths remain external.
            pass
        item['key'] = ':'.join(map(str, signature(item)))
        unique[signature(item)] = item
    record['diagnostics'] = sorted(unique.values(), key=signature)
    record['diagnostic_count'] = len(unique) if record['status'] == 'completed' else None
    return record


def reconcile(baseline, current):
    """Only completed results can provide evidence of resolution."""
    if current['status'] != 'completed':
        return {'resolved': None, 'remaining': None, 'new': None}
    before = {signature(d) for d in baseline['diagnostics']}
    after = {signature(d) for d in current['diagnostics']}
    return {'resolved': sorted(before - after), 'remaining': sorted(before & after),
            'new': sorted(after - before)}


def copy_tree(source, target):
    shutil.copytree(source, target, symlinks=True,
                    ignore=shutil.ignore_patterns('*.eva', '*.parse', '__pycache__'))


def analyze(executable, share, spec, tree, output, config, profile, label):
    sources = [share / name[1:] if name.startswith('@') else tree / name
               for name in spec['sources']]
    result = run_eva(executable, ['-eva', *spec['flags'], *profile], sources,
                     tree, output, config['timeout_seconds'], config['memory_mb'], label)
    canonicalize(result, tree)
    save(output / 'result.json', result)
    return result


def aggregate(runs):
    completed = [r for r in runs if r['status'] == 'completed']
    consistent = (len(completed) == len(runs) and
                  len({json.dumps([r['alarms'], r['diagnostics'], r['statements_reached']],
                                  sort_keys=True) for r in runs}) == 1)
    return {'runs': runs, 'all_completed': len(completed) == len(runs),
            'consistent': consistent,
            'representative': completed[0] if completed else None,
            'wall_seconds_median': statistics.median(r['wall_seconds'] for r in completed) if completed else None,
            'attempted_seconds': sum(r['wall_seconds'] for r in runs)}


def candidate_set(tree, diagnostic, llm_config):
    path = (tree / diagnostic['file']).resolve()
    if not path.is_relative_to(tree.resolve()) or not path.is_file() or path.suffix not in ('.c', '.h'):
        return path, []
    candidates = extract_candidates(path, diagnostic['line'],
                                    llm_config['context_radius_lines'], llm_config['maximum_conditions'])
    return path, candidates


def request_decision(job, config, env, system):
    index, diagnostic, path, candidates, history, directory = job
    directory.mkdir(parents=True)
    prompt = build_prompt(diagnostic, path, candidates, history,
                          config['allowed_unroll_amounts'], config.get('code_context_lines', 0))
    (directory / 'prompt-system.txt').write_text(system)
    (directory / 'prompt-user.txt').write_text(prompt)
    started = time.monotonic()
    decision = {'target': diagnostic, 'directory': str(directory), 'status': 'error'}
    try:
        raw, content, usage, elapsed = chat_completion(
            env['SOCLAAS_BASE_URL'], env['SOCLAAS_API_KEY'], config['model'], system, prompt,
            config['max_output_tokens'], config['reasoning_effort'], evidence_dir=directory)
        (directory / 'response.txt').write_text(content)
        action = validate_action(raw, {c.id: c for c in candidates}, set(config['allowed_unroll_amounts']))
        decision.update(action=action, status='valid')
    except Exception as error:
        # Do not persist credentials even if a provider echoes request data.
        decision['error'] = str(error).replace(env['SOCLAAS_API_KEY'], '[REDACTED]')
    decision['request_wall_seconds'] = time.monotonic() - started
    if (directory / 'api-metrics.json').exists():
        decision['api'] = json.loads((directory / 'api-metrics.json').read_text())
    save(directory / 'decision.json', decision)
    return decision


def materialize(snapshot, working, edits):
    for relative, instructions in edits.items():
        original = (snapshot / relative).read_text()
        updated = original
        # Inserting on the same physical line preserves source coordinates.
        for candidate, action in instructions:
            updated, _ = render_annotation(updated, candidate, action)
        if _mask_comments_and_literals(original).split() != _mask_comments_and_literals(updated).split():
            raise ValueError('Executable C token stream changed')
        (working / relative).write_text(updated)


def save_edits(working, edits, directory):
    """Retain included-file edits as well as directly compiled translation units."""
    for relative in edits:
        target = directory / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(working / relative, target)


def parse_candidate(executable, share, spec, working, output, config):
    sources = [share / name[1:] if name.startswith('@') else working / name
               for name in spec['sources']]
    record = run_eva(executable, [*spec['flags'], '-no-eva'], sources,
                     working, output, config['timeout_seconds'], config['memory_mb'], 'annotation-validation')
    record['parse_valid'] = record['exit_code'] == 0 and record['status'] != 'timeout'
    if record['parse_valid']:
        record['status'] = 'parsed'
    save(output / 'result.json', record)
    return record


def run_refinement(executable, share, spec, snapshot, directory, config, baseline, env):
    directory.mkdir(parents=True)
    working = directory / 'worktree'
    copy_tree(snapshot, working)
    llm = config['llm']
    system_file = config.get('system_prompt', 'system.txt')
    system = (ROOT / 'prompts' / system_file).read_text()
    current = baseline
    history, attempts, stopped, edits, applied = {}, {}, set(), {}, set()
    rounds, calls = [], 0
    total_start = time.monotonic()
    status = 'budget_exhausted'
    result = {}
    for number in range(1, llm['max_rounds'] + 1):
        active = []
        for diagnostic in current['diagnostics']:
            key = signature(diagnostic)
            path, candidates = candidate_set(snapshot, diagnostic, llm)
            if key not in stopped and candidates:
                active.append((attempts.get(key, 0), key, diagnostic, path, candidates))
        active.sort(key=lambda row: (row[0], row[1]))
        active = active[:min(llm['targets_per_round'], llm['max_calls'] - calls)]
        if not active:
            status = 'no_actionable_targets' if calls < llm['max_calls'] else 'call_budget_exhausted'
            break
        round_dir = directory / f'round-{number:02d}'
        jobs = []
        for index, (_, key, diagnostic, path, candidates) in enumerate(active, 1):
            attempts[key] = attempts.get(key, 0) + 1
            jobs.append((index, diagnostic, path, candidates, history.get(key, []),
                         round_dir / f'decision-{index:02d}'))
        call_start = time.monotonic()
        with ThreadPoolExecutor(max_workers=llm['parallel_calls']) as pool:
            decisions = list(pool.map(lambda job: request_decision(job, llm, env, system), jobs))
        calls += len(jobs)
        record = {'round': number, 'decisions': decisions,
                  'llm_batch_wall_seconds': time.monotonic() - call_start}
        new_edits = {name: list(items) for name, items in edits.items()}
        new_applied = set(applied)
        changes = 0
        for job, decision in zip(jobs, decisions):
            _, diagnostic, path, candidates, _, _ = job
            key = signature(diagnostic)
            history.setdefault(key, []).append(decision.copy())
            if decision['status'] != 'valid':
                stopped.add(key)
                continue
            action = decision['action']
            if action['action'] == 'stop':
                stopped.add(key)
                continue
            candidate = next(c for c in candidates if c.id == action['candidate_id'])
            _, directive = render_annotation(path.read_text(), candidate, action)
            identity = (diagnostic['file'], candidate.start_line, directive)
            if identity in new_applied:
                decision['application'] = 'duplicate'
                continue
            trial_edits = {name: list(items) for name, items in new_edits.items()}
            trial_edits.setdefault(diagnostic['file'], []).append((candidate, action))
            materialize(snapshot, working, trial_edits)
            save_edits(working, trial_edits, Path(decision['directory']) / 'proposed-sources')
            validation = parse_candidate(executable, share, spec, working,
                                         Path(decision['directory']) / 'validation', config)
            decision['validation_seconds'] = validation['wall_seconds']
            if not validation['parse_valid']:
                decision['application'] = 'rejected_by_parser'
                (working / diagnostic['file']).write_text((snapshot / diagnostic['file']).read_text())
                materialize(snapshot, working, new_edits)
                history[key][-1]['application'] = 'rejected_by_parser'
                stopped.add(key)
                continue
            new_applied.add(identity)
            new_edits = trial_edits
            decision.update(application='proposed', directive=directive, line=candidate.start_line)
            changes += 1
        if changes:
            materialize(snapshot, working, new_edits)
            save_edits(working, new_edits, round_dir / 'annotated-sources')
            outcome = analyze(executable, share, spec, working, round_dir / 'eva', config, [], f'llm-{number}')
            record['eva'] = outcome
            record['comparison_to_default'] = reconcile(baseline, outcome)
            if outcome['status'] == 'completed':
                current, edits, applied = outcome, new_edits, new_applied
                record['accepted'] = True
            else:
                # Failed batches are rejected, retaining the last valid result.
                for relative in new_edits:
                    (working / relative).write_text((snapshot / relative).read_text())
                materialize(snapshot, working, edits)
                record['accepted'] = False
            for decision in decisions:
                key = signature(decision['target'])
                history[key][-1]['round_status'] = outcome['status']
                history[key][-1]['target_present'] = (
                    any(signature(d) == key for d in outcome['diagnostics'])
                    if outcome['status'] == 'completed' else None)
                if not record['accepted'] and decision.get('application') == 'proposed':
                    stopped.add(key)
        else:
            record['accepted'] = False
        rounds.append(record)
        save(round_dir / 'round.json', record)
        print(f'  {directory.parent.name}/{directory.name} round {number}: calls={len(jobs)}, '
              f'changes={changes}, status={record.get("eva", {}).get("status", "no_changes")}, '
              f'last_valid_alarms={current["alarms"]}', flush=True)
        result = {'status': status, 'rounds': rounds, 'calls': calls, 'final_eva': current,
                  'comparison_to_default': reconcile(baseline, current)}
        save(directory / 'summary.json', result)
        if not current['diagnostics']:
            status = 'all_diagnostics_resolved'
            break
    elapsed = time.monotonic() - total_start
    usage = {}
    for round_record in rounds:
        for decision in round_record['decisions']:
            for key, value in decision.get('api', {}).get('usage', {}).items():
                if type(value) is int:
                    usage[key] = usage.get(key, 0) + value
    result.update(status=status, rounds=rounds, calls=calls, final_eva=current, usage=usage,
                  comparison_to_default=reconcile(baseline, current),
                  refinement_wall_seconds=elapsed,
                  refinement_eva_seconds=sum(r.get('eva', {}).get('wall_seconds', 0) for r in rounds),
                  failures=sum(r.get('eva', {}).get('status', 'completed') != 'completed' for r in rounds),
                  unsupported_targets=sum(not candidate_set(snapshot, d, llm)[1] for d in current['diagnostics']))
    save(directory / 'summary.json', result)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config', type=Path, default=ROOT / 'study.json')
    parser.add_argument('--output', type=Path, default=REPO / 'results/official-three-v1')
    parser.add_argument('--phase', choices=['fixed', 'llm', 'all', 'api-check'], default='all')
    parser.add_argument('--subject', action='append', dest='selected_subjects',
                        help='Run only this configured target (repeatable; useful for parallel jobs)')
    parser.add_argument('--probe-prompt', type=Path, help='Use a saved real prompt for the API calibration check')
    args = parser.parse_args()
    config = json.loads(args.config.read_text())
    if args.phase == 'api-check':
        path = ROOT / 'subjects/correlated_table.c'
        diagnostic = {'file': path.name, 'line': 11, 'message': 'assertion correlated_difference got status unknown.'}
        candidates = extract_candidates(path, 11)
        destination = REPO / 'results' / ('api-check-' + dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S'))
        env = {**load_env_file(REPO / 'soclaas.env'), **os.environ}
        if args.probe_prompt:
            destination.mkdir(parents=True)
            action, _, _, elapsed = chat_completion(env['SOCLAAS_BASE_URL'], env['SOCLAAS_API_KEY'],
                config['llm']['model'], (ROOT/'prompts/system.txt').read_text(), args.probe_prompt.read_text(),
                config['llm']['max_output_tokens'], config['llm']['reasoning_effort'], evidence_dir=destination)
            print(json.dumps({'action': action, 'seconds':elapsed, 'evidence':str(destination)}, indent=2))
            return
        result = request_decision((1, diagnostic, path, candidates, [], destination), config['llm'], env,
                                  (ROOT/'prompts/system.txt').read_text())
        print(json.dumps(result, indent=2))
        return
    output = args.output.resolve()
    executable, version = resolve_executable(None, config['version_prefix'])
    share = Path(subprocess.check_output([executable, '-print-share-path'], text=True).strip())
    revision = subprocess.check_output(['git', '-C', str(UPSTREAM), 'rev-parse', 'HEAD'], text=True).strip()
    if revision != config['upstream_revision']:
        raise SystemExit('Case-study revision does not match the pinned study configuration')
    output.mkdir(parents=True, exist_ok=True)
    if (output / 'config.json').exists():
        if json.loads((output / 'config.json').read_text()) != config:
            raise SystemExit('Refusing to change a frozen study configuration; use a new output directory')
    else:
        save(output / 'config.json', config)
        save(output / 'environment.json', {'created_utc': dt.datetime.now(dt.timezone.utc).isoformat(),
             'frama_c': version, 'upstream_revision': revision, 'platform': list(os.uname())})
        code = output / 'runner'
        code.mkdir()
        for path in ROOT.glob('*.py'):
            shutil.copyfile(path, code / path.name)
        shutil.copytree(ROOT / 'prompts', code / 'prompts')
    if args.phase in ('llm', 'all'):
        llm_code = output / 'runner-llm'
        if not llm_code.exists():
            llm_code.mkdir()
            for path in ROOT.glob('*.py'):
                shutil.copyfile(path, llm_code / path.name)
            shutil.copytree(ROOT/'prompts', llm_code/'prompts')
    selected = args.selected_subjects or list(config['subjects'])
    unknown = sorted(set(selected) - set(config['subjects']))
    if unknown:
        raise SystemExit(f'Unknown configured subjects: {", ".join(unknown)}')
    for name in selected:
        spec = config['subjects'][name]
        directory = output / name
        snapshot = directory / 'source'
        if not snapshot.exists():
            copy_tree(UPSTREAM / spec.get('source_tree', name), snapshot)
            save(directory / 'source-sha256.json', {str(p.relative_to(snapshot)): hashlib.sha256(p.read_bytes()).hexdigest()
                 for p in sorted(snapshot.rglob('*')) if p.is_file() and not p.is_symlink()})
        fixed = {}
        for profile, flags in config['fixed_profiles'].items():
            runs = []
            for repetition in range(1, config['timing_repetitions'] + 1):
                target = directory / 'fixed' / profile / f'repeat-{repetition:02d}'
                if (target / 'result.json').exists():
                    outcome = json.loads((target / 'result.json').read_text())
                    if outcome.get('status') == 'interrupted':
                        interrupted = target.with_name(f'{target.name}.interrupted-{time.time_ns()}')
                        target.rename(interrupted)
                        outcome = analyze(executable, share, spec, snapshot, target, config, flags, profile)
                        print(f'{name}/{profile}/{repetition}: {outcome["status"]}, '
                              f'alarms={outcome["alarms"]}, seconds={outcome["wall_seconds"]}', flush=True)
                elif args.phase == 'llm':
                    raise SystemExit(f'Missing baseline {target}; run --phase fixed first')
                else:
                    if target.exists():
                        interrupted = target.with_name(f'{target.name}.interrupted-{time.time_ns()}')
                        target.rename(interrupted)
                    outcome = analyze(executable, share, spec, snapshot, target, config, flags, profile)
                    print(f'{name}/{profile}/{repetition}: {outcome["status"]}, '
                          f'alarms={outcome["alarms"]}, seconds={outcome["wall_seconds"]}', flush=True)
                runs.append(outcome)
            fixed[profile] = aggregate(runs)
            save(directory / 'fixed' / profile / 'aggregate.json', fixed[profile])
        summary = {'subject': name, 'specification': spec, 'fixed': fixed, 'llm': []}
        if args.phase in ('llm', 'all'):
            baseline = fixed['default']['representative']
            if not fixed['default']['consistent']:
                summary['llm_status'] = 'blocked_by_incomplete_or_inconsistent_baseline'
            else:
                env = {**load_env_file(REPO / 'soclaas.env'), **os.environ}
                for repetition in range(1, config['llm_repetitions'] + 1):
                    destination = directory / f'llm-{repetition:02d}'
                    if (destination / 'summary.json').exists():
                        result = json.loads((destination / 'summary.json').read_text())
                        if 'refinement_wall_seconds' not in result:
                            raise SystemExit(f'Incomplete trajectory at {destination}; preserve it and choose a new output')
                    else:
                        result = run_refinement(executable, share, spec, snapshot, destination, config, baseline, env)
                    summary['llm'].append(result)
        save(directory / 'summary.json', summary)
    print(f'Study saved in {output}', flush=True)


if __name__ == '__main__':
    main()
