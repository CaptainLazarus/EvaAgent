# Generated experiment results

Raw runs are ignored by Git because they contain large analyzer logs, source
snapshots, and model transcripts. The deadline-study script writes the paired
results to:

- `official-three-deadline-v1/` for the bounded-code prompt and shared default
  baselines;
- `official-three-deadline-conditions-only-v1/` for the matched control arm.

Each run stores its configuration, source hashes, analyzer commands and logs,
prompt/response records, validation decisions, and final diagnostic sets. The
processed paired results committed with the paper are in
`report/prompt-comparison/`.

Earlier pilots, incomplete high-precision runs, and smoke checks are grouped
under the local ignored `archive/` directory. They are not included in the
paper's paired comparison. Preserve their failures and timeouts as such;
missing results are not zero alarms. Do not publish raw model transcripts
without first checking them for credentials.
