#!/usr/bin/env python3
"""Summarize a matched conditions-only vs bounded-code prompt study."""

import argparse
from collections import Counter
import csv
import json
from pathlib import Path


def load_arm(root: Path, name: str) -> dict:
    path = root / name / "summary.json"
    if not path.exists():
        return {}
    summary = json.loads(path.read_text())
    baseline = summary["fixed"]["default"].get("representative") or {}
    trajectory = next(iter(summary.get("llm", [])), {})
    final = trajectory.get("final_eva") or {}
    comparison = trajectory.get("comparison_to_default") or {}
    rounds = trajectory.get("rounds") or []
    decisions = [decision for round_data in rounds
                 for decision in round_data.get("decisions", [])]
    invalid = sum(decision.get("status") != "valid" for decision in decisions)
    action_counts = Counter((decision.get("action") or {}).get("action", "invalid")
                            for decision in decisions)
    applications = [decision.get("application", "none") for decision in decisions]
    api_usage = trajectory.get("usage") or {}
    return {
        "baseline_status": baseline.get("status"),
        "baseline_alarms": baseline.get("alarms"),
        "baseline_seconds": baseline.get("wall_seconds"),
        "final_status": final.get("status"),
        "final_alarms": final.get("alarms"),
        "resolved": len(comparison.get("resolved") or []),
        "new": len(comparison.get("new") or []),
        "calls": trajectory.get("calls", 0),
        "invalid_decisions": invalid,
        "applied_directives": applications.count("proposed"),
        "duplicate_directives": applications.count("duplicate"),
        "parser_rejections": applications.count("rejected_by_parser"),
        "workflow_seconds": trajectory.get("refinement_wall_seconds"),
        "total_tokens": api_usage.get("total_tokens", 0),
        "action_counts": dict(action_counts),
    }


def load_decisions(root: Path, name: str) -> list[dict]:
    path = root / name / "summary.json"
    if not path.exists():
        return []
    trajectory = next(iter(json.loads(path.read_text()).get("llm", [])), {})
    return [decision for round_data in trajectory.get("rounds", [])
            for decision in round_data.get("decisions", [])]


def action_signature(decision: dict) -> tuple:
    action = decision.get("action") or {}
    return tuple((key, action.get(key)) for key in
                 ("action", "candidate_id", "expression", "amount", "variable", "threshold"))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--code-block", type=Path, required=True)
    parser.add_argument("--conditions-only", type=Path, required=True)
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--positive-control", type=Path,
                        default=Path(__file__).resolve().parents[1] /
                        "report/prompt-comparison/positive-control.json")
    args = parser.parse_args()
    config = json.loads(args.config.read_text())
    rows = []
    for name, spec in config["subjects"].items():
        project = "jsmn" if name.startswith("jsmn-") else (
            "libmodbus" if name.startswith("libmodbus-") else "mini-gmp")
        block = load_arm(args.code_block, name)
        conditions = load_arm(args.conditions_only, name)
        rows.append({"target": name, "project": project,
                     **{f"block_{key}": value for key, value in block.items()},
                     **{f"conditions_{key}": value for key, value in conditions.items()}})

    args.output.mkdir(parents=True, exist_ok=True)
    fields = list(rows[0])
    with (args.output / "prompt-comparison.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)

    paired = [row for row in rows
              if row.get("block_final_status") == "completed"
              and row.get("conditions_final_status") == "completed"]
    outcome_counts = {}
    for arm in ("block", "conditions"):
        outcome_counts[arm] = {
            "improved_targets": sum(row[f"{arm}_final_alarms"] < row[f"{arm}_baseline_alarms"]
                                    for row in paired),
            "unchanged_targets": sum(row[f"{arm}_final_alarms"] == row[f"{arm}_baseline_alarms"]
                                     for row in paired),
            "worse_targets": sum(row[f"{arm}_final_alarms"] > row[f"{arm}_baseline_alarms"]
                                 for row in paired),
            "resolved_diagnostics": sum(row[f"{arm}_resolved"] for row in paired),
            "new_diagnostics": sum(row[f"{arm}_new"] for row in paired),
            "calls": sum(row[f"{arm}_calls"] for row in rows),
            "invalid_decisions": sum(row[f"{arm}_invalid_decisions"] for row in rows),
            "applied_directives": sum(row[f"{arm}_applied_directives"] for row in rows),
            "duplicate_directives": sum(row[f"{arm}_duplicate_directives"] for row in rows),
            "parser_rejections": sum(row[f"{arm}_parser_rejections"] for row in rows),
            "workflow_seconds": round(sum(row[f"{arm}_workflow_seconds"] or 0 for row in rows), 3),
            "total_tokens": sum(row[f"{arm}_total_tokens"] for row in rows),
            "action_counts": dict(sum((Counter(row.get(f"{arm}_action_counts", {}))
                                       for row in rows), Counter())),
        }

    paired_calls = []
    status_pairs = Counter()
    for name in config["subjects"]:
        block_decisions = load_decisions(args.code_block, name)
        condition_decisions = load_decisions(args.conditions_only, name)
        for block, conditions in zip(block_decisions, condition_decisions):
            block_target = block.get("target") or {}
            conditions_target = conditions.get("target") or {}
            same_target = tuple(block_target.get(key) for key in ("file", "line", "message")) == \
                          tuple(conditions_target.get(key) for key in ("file", "line", "message"))
            same_valid_action = (block.get("status") == conditions.get("status") == "valid"
                                 and action_signature(block) == action_signature(conditions))
            status_pairs[(block.get("status"), conditions.get("status"))] += 1
            paired_calls.append({"same_target": same_target,
                                 "both_valid": block.get("status") == conditions.get("status") == "valid",
                                 "same_action": same_valid_action})
    both_valid = [call for call in paired_calls if call["both_valid"]]
    paired_choice_comparison = {
        "paired_calls": len(paired_calls),
        "same_warning_target": sum(call["same_target"] for call in paired_calls),
        "both_responses_valid": len(both_valid),
        "same_valid_action": sum(call["same_action"] for call in both_valid),
        "different_valid_action": sum(not call["same_action"] for call in both_valid),
        "status_pairs": {f"{left}|{right}": count
                         for (left, right), count in sorted(status_pairs.items())},
    }
    positive = json.loads(args.positive_control.read_text())

    project_rows = []
    for project in ("jsmn", "mini-gmp", "libmodbus"):
        subset = [row for row in paired if row["project"] == project]
        project_rows.append({
            "project": project,
            "targets": len(subset),
            "baseline_alarms_sum": sum(row["block_baseline_alarms"] for row in subset),
            "conditions_alarms_sum": sum(row["conditions_final_alarms"] for row in subset),
            "code_block_alarms_sum": sum(row["block_final_alarms"] for row in subset),
        })

    report = {
        "study_id": config["study_id"],
        "configured_targets": len(rows),
        "paired_completed_targets": len(paired),
        "unpaired_targets": [row["target"] for row in rows if row not in paired],
        "paired_outcomes": outcome_counts,
        "paired_choice_comparison": paired_choice_comparison,
        "positive_control": {
            "baseline_unknown_assertions": positive["baseline"]["assertions"]["unknown"],
            "refined_valid_assertions": positive["refined"]["assertions"]["valid"],
            "resolved_diagnostics": len(positive["diagnostics_resolved"]),
            "new_diagnostics": len(positive["diagnostics_new"]),
            "runtime_alarms_before": positive["baseline"]["alarms"],
            "runtime_alarms_after": positive["refined"]["alarms"],
        },
        "project_totals": project_rows,
        "paired_alarm_set_equal_to_baseline": {
            "code_block": all(row["block_resolved"] == 0 and row["block_new"] == 0
                               for row in paired),
            "conditions_only": all(row["conditions_resolved"] == 0 and row["conditions_new"] == 0
                                   for row in paired),
        },
    }
    (args.output / "prompt-comparison.json").write_text(json.dumps(report, indent=2) + "\n")

    with (args.output / "prompt-comparison-table.tex").open("w") as stream:
        stream.write("\\begin{table}[t]\n\\centering\\small\n")
        stream.write("\\caption{Alarm totals across completed target harnesses. Each project total sums alarms across its harnesses; one target-level baseline timed out and is excluded.}\n")
        stream.write("\\label{tab:prompt-context}\n\\begin{tabular}{lrrrr}\n\\toprule\n")
        stream.write("Project & Targets & Default & Conditions only & Code block \\\\\n\\midrule\n")
        for item in project_rows:
            stream.write(f"{item['project']} & {item['targets']} & {item['baseline_alarms_sum']} & "
                         f"{item['conditions_alarms_sum']} & {item['code_block_alarms_sum']} \\\\\n")
        totals = {key: sum(item[key] for item in project_rows)
                  for key in ("targets", "baseline_alarms_sum", "conditions_alarms_sum", "code_block_alarms_sum")}
        stream.write(f"Total & {totals['targets']} & {totals['baseline_alarms_sum']} & "
                     f"{totals['conditions_alarms_sum']} & {totals['code_block_alarms_sum']} \\\\\n")
        stream.write("\\bottomrule\n\\end{tabular}\n\\end{table}\n")

    with (args.output / "prompt-decision-table.tex").open("w") as stream:
        stream.write("\\begin{table}[t]\n\\centering\\small\n")
        stream.write("\\caption{Exhaustive, non-overlapping outcomes for all model calls in each prompt setting.}\n")
        stream.write("\\label{tab:decision-outcomes}\n\\begin{tabular}{p{0.62\\columnwidth}rr}\n\\toprule\n")
        stream.write("Outcome & Conditions only & Code block \\\\\n\\midrule\n")
        categories = (
            ("Failed response or action validation", "invalid_decisions"),
            ("Rejected by Eva annotation parser", "parser_rejections"),
            ("Duplicate directive", "duplicate_directives"),
            ("Unique directive applied", "applied_directives"),
        )
        for label, key in categories:
            stream.write(f"{label} & {outcome_counts['conditions'][key]} & "
                         f"{outcome_counts['block'][key]} \\\\\n")
        stream.write(f"Stop & {outcome_counts['conditions']['action_counts'].get('stop', 0)} & "
                     f"{outcome_counts['block']['action_counts'].get('stop', 0)} \\\\\n")
        stream.write(f"Total calls & {outcome_counts['conditions']['calls']} & "
                     f"{outcome_counts['block']['calls']} \\\\\n")
        stream.write("\\bottomrule\n\\end{tabular}\n\\end{table}\n")

    with (args.output / "prompt-action-table.tex").open("w") as stream:
        stream.write("\\begin{table*}[t]\n\\centering\\small\n")
        stream.write("\\caption{Action choices among valid responses. Counts include duplicate directives and proposals rejected by Eva's annotation parser.}\n")
        stream.write("\\label{tab:actions}\n\\begin{tabular}{lrrrrrr}\n\\toprule\n")
        stream.write("Prompt & Split & Dynamic & Cases & Unroll & Widen & Stop \\\\\n\\midrule\n")
        for arm, label in (("conditions", "Conditions only"), ("block", "Code block")):
            counts = outcome_counts[arm]["action_counts"]
            stream.write(f"{label} & {counts.get('split', 0)} & "
                         f"{counts.get('dynamic_split', 0)} & "
                         f"{counts.get('split_cases', 0)} & "
                         f"{counts.get('loop_unroll', 0)} & "
                         f"{counts.get('widen_hint', 0)} & {counts.get('stop', 0)} \\\\\n")
        stream.write("\\bottomrule\n\\end{tabular}\n\\end{table*}\n")

    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
