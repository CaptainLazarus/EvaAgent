# Generated experiment results

`experiment/run.py` creates one timestamped directory here per invocation.
Generated runs are ignored by Git because they may contain large logs, source
snapshots, and API transcripts. This README is tracked so the expected layout
is explicit.

Each run contains:

- `summary.json`: configuration, source hashes, fixed-policy aggregates,
  deterministic escalation, LLM targets, actions, usage, and outcomes;
- `fixed/<profile>/repeat-XX/`: raw Eva stdout, stderr, source snapshots, and
  one result record per timing repetition;
- `llm/round-XX/`: prompts, responses, validated actions, annotated snapshots,
  and the Eva rerun for that refinement round.

Missing values and missing runs are not zeros. Preserve failures and timeouts
as outcomes, and publish selected raw result directories with the final
artifact after checking that they contain no credentials or restricted source.

## Official three-library study

`official-three-v1/` contains the frozen `config.json`, environment metadata,
provider model metadata, runner snapshots and one directory per library. Each
library retains the complete original case-study tree, source hashes, all fixed
runs, and three `llm-XX/` trajectories. LLM trajectories retain every prompt,
raw response, usage record, parser validation, proposed included-source edits,
per-round analysis and last complete result. Failed batches remain in evidence
and contribute cost even though their edits are rolled back.

Generated comparison tables and charts live outside this ignored directory in
`report/data/`, `report/figures/` and `report/results.html`. The preliminary
`pilot-official-v1/`, `api-check-*`, and `annotation-smoke-v1/` directories are
integration checks and are excluded from main-study statistics.
