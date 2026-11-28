#!/usr/bin/env python3
"""Produce tables and publication figures exclusively from retained run records."""
import argparse
import csv
import json
import html
from pathlib import Path
import statistics

ROOT = Path(__file__).resolve().parent.parent
POLICIES = ['default', 'precision5', 'precision11', 'escalation', 'llm']
LABELS = ['Default', 'Precision 5', 'Precision 11', 'Escalation*', 'LLM']
COLORS = ['#718096', '#3182bd', '#9ecae1', '#756bb1', '#e68632']


def median(values):
    values = [v for v in values if v is not None]
    return statistics.median(values) if values else None


def logical(record):
    return sum((record.get(k) or {}).get('unknown', 0) + (record.get(k) or {}).get('invalid', 0)
               for k in ('assertions', 'preconditions'))


def summarize_subject(subject):
    name = subject['subject']
    fixed = subject['fixed']
    rows = []
    for policy in POLICIES[:3]:
        runs = fixed[policy]['runs']
        completed = [r for r in runs if r['status'] == 'completed']
        rows.append(row(name, policy, completed, [r['wall_seconds'] for r in runs],
                        failures=len(runs)-len(completed), trials=len(runs)))
    stages, elapsed, last_valid, failures = [], 0, None, 0
    for policy in POLICIES[:3]:
        group = fixed[policy]
        stages.append(policy)
        elapsed += median([r['wall_seconds'] for r in group['runs']])
        if not group['all_completed'] or not group['consistent']:
            failures += 1
            break
        last_valid = group['representative']
        if not last_valid['diagnostics']:
            break
    escalation = row(name, 'escalation', [last_valid] if last_valid else [], [elapsed],
                     failures=failures, trials=1)
    escalation['stages'] = stages
    escalation['timing_kind'] = 'estimated sum of per-stage timing medians; failed stage included'
    rows.append(escalation)
    llm = subject['llm']
    base_time = fixed['default']['wall_seconds_median']
    current = [trial['final_eva'] for trial in llm]
    times = [base_time + trial['refinement_wall_seconds'] for trial in llm]
    model = row(name, 'llm', current, times, failures=sum(t['failures'] for t in llm), trials=len(llm))
    model.update(calls=sum(t['calls'] for t in llm),
                 prompt_tokens=sum(t['usage'].get('prompt_tokens', 0) for t in llm),
                 completion_tokens=sum(t['usage'].get('completion_tokens', 0) for t in llm),
                 total_tokens=sum(t['usage'].get('total_tokens', 0) for t in llm),
                 rejected_actions=sum(d.get('application') == 'rejected_by_parser'
                                      for t in llm for r in t['rounds'] for d in r['decisions']),
                 model_errors=sum(d['status'] == 'error' for t in llm for r in t['rounds'] for d in r['decisions']),
                 accepted_rounds=sum(r['accepted'] for t in llm for r in t['rounds']),
                 baseline_targets_resolved=[len(t['comparison_to_default']['resolved']) for t in llm],
                 new_diagnostics=[len(t['comparison_to_default']['new']) for t in llm],
                 timing_kind='measured refinement elapsed time plus default analysis median')
    rows.append(model)
    return rows


def row(subject, policy, records, times, failures, trials):
    alarms = [r['alarms'] for r in records]
    diagnostics = [len(r['diagnostics']) for r in records]
    return {'subject': subject, 'policy': policy, 'trials': trials, 'valid_results': len(records),
            'failed_analyses': failures, 'alarm_samples': alarms,
            'alarms_median': median(alarms), 'alarms_min': min(alarms) if alarms else None,
            'alarms_max': max(alarms) if alarms else None,
            'diagnostics_median': median(diagnostics), 'logical_unresolved_median': median([logical(r) for r in records]),
            'wall_seconds_median': median(times), 'wall_seconds_samples': times,
            'statements_reached_median': median([r['statements_reached'] for r in records]),
            'statements_total_median': median([r['statements_total'] for r in records]),
            'peak_rss_mb_median': median([r['peak_rss_kb']/1024 for r in records]),
            'timing_kind': 'measured analysis wall time; failed attempts included'}


def figures(rows, output, subjects_data):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    plt.rcParams.update({'font.size': 10, 'axes.spines.top': False,
                         'axes.spines.right': False, 'pdf.fonttype': 42})
    subjects = list(dict.fromkeys(r['subject'] for r in rows))
    by = {(r['subject'], r['policy']): r for r in rows}
    for metric, filename, ylabel in [('alarms_median', 'runtime-alarms', 'Unresolved runtime alarms'),
                                     ('wall_seconds_median', 'workflow-time', 'Wall time (seconds, log scale)')]:
        fig, axes = plt.subplots(1, len(subjects), figsize=(12, 4.3))
        for ax, subject in zip(axes, subjects):
            for i, policy in enumerate(POLICIES):
                record = by[subject, policy]
                value = record[metric]
                if value is None:
                    ax.text(i, .06, 'No complete\nanalysis', transform=ax.get_xaxis_transform(),
                            ha='center', va='bottom', rotation=90, fontsize=8, color='#b22222')
                    continue
                ax.bar(i, value, color=COLORS[i], edgecolor='white', width=.7,
                       hatch='//' if record['valid_results'] == 0 else None)
                ax.annotate(f'{value:g}' if metric == 'alarms_median' else f'{value:.1f}',
                            (i, value), xytext=(0, 5), textcoords='offset points',
                            ha='center', fontsize=9)
                if metric == 'alarms_median' and len(record['alarm_samples']) > 1:
                    ax.errorbar(i, value, yerr=[[value-record['alarms_min']], [record['alarms_max']-value]],
                                color='black', capsize=4, linewidth=1)
                if metric == 'wall_seconds_median' and record['valid_results'] == 0:
                    ax.text(i, value*.45, 'timeout', ha='center', va='center', rotation=90, fontsize=8)
            ax.set_title(subject, fontweight='bold')
            ax.set_xticks(range(5), LABELS, rotation=35, ha='right')
            ax.grid(axis='y', alpha=.2)
            ax.set_axisbelow(True)
            if metric == 'wall_seconds_median':
                ax.set_yscale('log')
                lower, upper = ax.get_ylim()
                ax.set_ylim(max(.1, lower*.7), upper*2)
            else:
                ax.set_ylim(bottom=0, top=max(1, ax.get_ylim()[1]*1.20))
        axes[0].set_ylabel(ylabel)
        fig.suptitle('Eva 33.0: fixed precision versus bounded LLM refinement', fontsize=13)
        fig.text(.5, .015, '* Escalation reuses fixed runs; failures retain the last complete result. '
                 'LLM: three trials, bars show medians.', ha='center', fontsize=8)
        fig.tight_layout(rect=(0, .07, 1, .94))
        for extension in ('pdf', 'png', 'svg'):
            fig.savefig(output / f'{filename}.{extension}', dpi=180, bbox_inches='tight')
        plt.close(fig)
    fig, axes = plt.subplots(1, len(subjects), figsize=(11, 3.5))
    for ax, name in zip(axes, subjects):
        r = by[name, 'llm']
        base = by[name, 'default']['alarms_median']
        ax.axhline(base, color=COLORS[0], linestyle='--', label='Default')
        p5 = by[name, 'precision5']['alarms_median']
        if p5 is not None:
            ax.axhline(p5, color=COLORS[1], linestyle=':', label='Precision 5')
        ax.plot(range(1, len(r['alarm_samples'])+1), r['alarm_samples'], 'o-', color=COLORS[-1], label='LLM')
        ax.set_xticks([1,2,3])
        ax.set_xlabel('Independent LLM trial')
        ax.set_title(name)
        ax.set_ylim(bottom=0)
        ax.grid(alpha=.2)
    axes[0].set_ylabel('Final runtime alarms')
    axes[-1].legend(fontsize=8)
    fig.tight_layout()
    for extension in ('pdf','png','svg'):
        fig.savefig(output / f'llm-trials.{extension}', dpi=180, bbox_inches='tight')
    plt.close(fig)
    fig, axes = plt.subplots(1, len(subjects), figsize=(11, 3.5))
    for ax, subject in zip(axes, subjects_data):
        baseline = subject['fixed']['default']['representative']['alarms']
        for trial_number, trial in enumerate(subject['llm'], 1):
            xs, ys, failed = [0], [baseline], []
            for r in trial['rounds']:
                xs.append(r['round'])
                ys.append(r['eva']['alarms'] if r.get('accepted') else ys[-1])
                if 'eva' in r and r['eva']['status'] != 'completed':
                    failed.append((xs[-1], ys[-1]))
            ax.plot(xs, ys, 'o-', alpha=.8, label=f'Trial {trial_number}')
            for x, y in failed:
                ax.plot(x, y, 'x', color='#b22222', markersize=10, markeredgewidth=2)
        ax.set_xticks([0,1,2,3])
        ax.set_xlabel('Refinement round (0 = default)')
        ax.set_title(subject['subject'])
        ax.grid(alpha=.2)
        ax.set_ylim(bottom=0)
    axes[0].set_ylabel('Alarms in last complete result')
    axes[-1].legend(fontsize=8)
    fig.text(.5, .01, 'Red crosses mark rejected failed/timeout analyses; their partial alarm counts are not used.',
             ha='center', fontsize=8)
    fig.tight_layout(rect=(0,.04,1,1))
    for extension in ('pdf','png','svg'):
        fig.savefig(output / f'refinement-progress.{extension}', dpi=180, bbox_inches='tight')
    plt.close(fig)


def latex_table(rows):
    lines = [r'\begin{table*}[t]', r'\centering\small',
             r'\caption{Measured outcomes. Alarms and time are medians; LLM ranges span three trials. '
             r'Time includes failed attempts. Escalation time is estimated from fixed-run medians. '
             r'An asterisk marks a policy that retained an earlier result after analysis failure.}',
             r'\label{tab:measured}', r'\begin{tabular}{llrrrrr}', r'\toprule',
             r'Library & Policy & Runtime alarms & Logical unresolved & Reached statements & Time (s) & Failed analyses \\', r'\midrule']
    for row in rows:
        alarm = '--' if row['alarms_median'] is None else f"{row['alarms_median']:g}"
        if row['policy'] == 'llm' and row['alarms_min'] != row['alarms_max']:
            alarm += f" [{row['alarms_min']}, {row['alarms_max']}]"
        label = LABELS[POLICIES.index(row['policy'])].rstrip('*')
        if row['failed_analyses'] and row['policy'] in ('llm','escalation'):
            label += '*'
        logical_n = '--' if row['logical_unresolved_median'] is None else f"{row['logical_unresolved_median']:g}"
        reached = '--' if row['statements_reached_median'] is None else f"{row['statements_reached_median']:g}/{row['statements_total_median']:g}"
        lines.append(f"{row['subject']} & {label} & {alarm} & {logical_n} & {reached} & "
                     f"{row['wall_seconds_median']:.2f} & {row['failed_analyses']} " + r'\\')
    lines.extend([r'\bottomrule', r'\end{tabular}', r'\end{table*}'])
    return '\n'.join(lines)+'\n'


def write_discussion(rows, output):
    by = {(r['subject'], r['policy']): r for r in rows}
    subjects = list(dict.fromkeys(r['subject'] for r in rows))
    paragraphs = []
    for name in subjects:
        base, llm = by[name, 'default'], by[name, 'llm']
        delta = base['alarms_median'] - llm['alarms_median']
        percent = delta/base['alarms_median']*100 if base['alarms_median'] else 0
        sentence = (f"For {name}, default Eva reports {base['alarms_median']:g} runtime alarms. "
                    f"The LLM policy finishes with a median of {llm['alarms_median']:g} "
                    f"(range {llm['alarms_min']:g}--{llm['alarms_max']:g}), "
                    f"a {abs(percent):.1f} percent {'reduction' if delta >= 0 else 'increase'} "
                    f"{'relative to' if delta >= 0 else 'in magnitude relative to'} default. "
                    f"Its median workflow time is {llm['wall_seconds_median']:.2f} seconds versus "
                    f"{base['wall_seconds_median']:.2f} seconds for default.")
        p5 = by[name,'precision5']
        if p5['alarms_median'] is not None:
            sentence += (f" Precision 5 reports {p5['alarms_median']:g} alarms in "
                         f"{p5['wall_seconds_median']:.2f} seconds.")
        else:
            sentence += ' Precision 5 has no complete result within the resource limit.'
        paragraphs.append(sentence)
    calls = sum(by[n,'llm']['calls'] for n in subjects)
    tokens = sum(by[n,'llm']['total_tokens'] for n in subjects)
    failures = sum(by[n,'llm']['failed_analyses'] for n in subjects)
    rejections = sum(by[n,'llm']['rejected_actions'] for n in subjects)
    paragraphs.append(f'Across nine LLM trajectories, the policy makes {calls} calls and consumes '
                      f'{tokens:,} reported tokens. Parser validation rejects {rejections} proposed '
                      f'directives; {failures} refinement analyses fail or time out. These costs '
                      'are included even when the policy returns its earlier baseline result.')
    wins = [n for n in subjects if by[n,'llm']['alarms_median'] < by[n,'default']['alarms_median']]
    paragraphs.append(f'The LLM improves the median runtime-alarm count over default on {len(wins)} '
                      'of three libraries in this bounded experiment. This measures the implemented '
                      'conditions-only policy and one model. It does not establish a general benefit '
                      'of LLMs, independently adjudicated false-positive reduction, or bug retention. '
                      'Global precision, available context, selection budget and existing harness '
                      'assumptions all affect the result.')
    paragraphs.append('Coverage columns contain Eva\'s raw statement counts within analyzed functions. '
                      'Annotation normalization can introduce internal statements, so denominators may '
                      'differ across policies. These counts are context for the alarm results, not a '
                      'claim of identical whole-library coverage. No source-level bug ground truth '
                      'or independent false-positive adjudication is available for these runs.')
    (output/'results-discussion.tex').write_text('\n\n'.join(paragraphs)+'\n')
    table = []
    for r in rows:
        table.append('<tr>'+''.join('<td>'+html.escape(str(v))+'</td>' for v in [r['subject'],
                     LABELS[POLICIES.index(r['policy'])],
                     'incomplete' if r['alarms_median'] is None else f"{r['alarms_median']:g}",
                     f"{r['wall_seconds_median']:.2f}",r['failed_analyses']])+'</tr>')
    document = '''<!doctype html><html lang="en"><meta charset="utf-8">
<title>EvaAgent measured results</title><style>
body{max-width:1100px;margin:40px auto;padding:0 24px;font:17px/1.6 system-ui;color:#1d2939}
h1,h2{line-height:1.2}img{width:100%;margin:16px 0}table{border-collapse:collapse;width:100%}
th,td{text-align:left;border-bottom:1px solid #ddd;padding:8px}th{background:#f4f6f8}
.note{background:#f4f6f8;padding:16px;border-left:4px solid #3182bd}
</style><h1>Does LLM refinement help Eva?</h1>
<p class="note">Eva 33.0 · three official library harnesses · three trials per policy ·
60 seconds and 2048 MiB per analysis · at most 36 LLM calls per trajectory.</p>
'''
    document += ''.join('<p>'+html.escape(p)+'</p>' for p in paragraphs)
    document += '<h2>Measured comparison</h2><table><thead><tr><th>Library</th><th>Policy</th><th>Runtime alarms</th><th>Time (s)</th><th>Failed analyses</th></tr></thead><tbody>'+''.join(table)+'</tbody></table>'
    document += '<p>* Escalation is estimated from fixed runs. Failed refinements retain the last complete result. Missing alarm measurements are not zeros. Logical properties and coverage are provided in the downloadable tables.</p>'
    for figure in ('runtime-alarms','workflow-time','llm-trials','refinement-progress'):
        document += f'<img src="figures/{figure}.png" alt="{figure}">'
    document += '<p><a href="data/study-results.csv">CSV results</a> · <a href="data/study-results.json">JSON results and configuration</a> · <a href="../experiment/README.md">Protocol and reproduction</a></p></html>'
    (output/'results.html').write_text(document)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input', type=Path, default=ROOT/'results/official-three-v1')
    parser.add_argument('--output', type=Path, default=ROOT/'report')
    args = parser.parse_args()
    config = json.loads((args.input/'config.json').read_text())
    subjects = [json.loads((args.input/name/'summary.json').read_text()) for name in config['subjects']]
    if any(len(s['llm']) != config['llm_repetitions'] for s in subjects):
        raise SystemExit('All planned LLM trials must finish before publishing comparison figures')
    rows = [r for s in subjects for r in summarize_subject(s)]
    data = args.output/'data'
    charts = args.output/'figures'
    data.mkdir(parents=True, exist_ok=True)
    charts.mkdir(parents=True, exist_ok=True)
    (data/'study-results.json').write_text(json.dumps({'config': config, 'rows': rows}, indent=2)+'\n')
    columns = ['subject','policy','trials','valid_results','failed_analyses','alarms_median','alarms_min',
               'alarms_max','diagnostics_median','logical_unresolved_median','statements_reached_median',
               'statements_total_median','wall_seconds_median','peak_rss_mb_median','calls','total_tokens',
               'rejected_actions','model_errors','accepted_rounds']
    with (data/'study-results.csv').open('w', newline='') as handle:
        writer = csv.DictWriter(handle, fieldnames=columns, extrasaction='ignore', lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    (args.output/'results-table.tex').write_text(latex_table(rows))
    write_discussion(rows, args.output)
    traces = []
    for subject in subjects:
        for number, trial in enumerate(subject['llm'], 1):
            for r in trial['rounds']:
                eva = r.get('eva', {})
                traces.append({'subject':subject['subject'],'trial':number,'round':r['round'],
                               'status':eva.get('status','no_changes'),'accepted':r['accepted'],
                               'runtime_alarms':eva.get('alarms') if eva.get('status')=='completed' else None,
                               'calls':len(r['decisions']), 'eva_seconds':eva.get('wall_seconds',0),
                               'api_batch_seconds':r['llm_batch_wall_seconds'],
                               'rejected_actions':sum(d.get('application')=='rejected_by_parser' for d in r['decisions'])})
    if traces:
        with (data/'refinement-rounds.csv').open('w', newline='') as handle:
            writer = csv.DictWriter(handle, fieldnames=list(traces[0]), lineterminator='\n')
            writer.writeheader()
            writer.writerows(traces)
    figures(rows, charts, subjects)
    # Matplotlib leaves harmless trailing spaces in SVG path data. Normalize
    # the textual exports so Git whitespace checks stay useful.
    for path in charts.glob('*.svg'):
        path.write_text('\n'.join(line.rstrip() for line in path.read_text().splitlines()) + '\n')
    for r in rows:
        print(r['subject'],r['policy'],'alarms=',r['alarms_median'],'seconds=',round(r['wall_seconds_median'],2),
              'failures=',r['failed_analyses'])


if __name__ == '__main__':
    main()
