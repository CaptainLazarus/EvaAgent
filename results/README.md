# Experiment evidence

The reported paired runs and pilot are in
[`report-run-evidence.zip`](report-run-evidence.zip), along with the saved
positive-control record. The archive contains analyzer logs, source snapshots,
prompts, model responses, and other run records. Extract it from the repository
root to restore the recorded paths.

Generated run directories are ignored by Git. The study script writes the paired
results to:

- `official-three-deadline-v1/` for the bounded-code prompt and shared default
  baselines;
- `official-three-deadline-conditions-only-v1/` for the matched control arm.

Each run stores its configuration, source hashes, analyzer commands and logs,
prompt/response records, validation decisions, and final diagnostic sets. The
processed paired results committed with the paper are in
`report/prompt-comparison/`.

Other exploratory runs are grouped under the local ignored `archive/` directory.
Preserve failures and timeouts as such. Missing results are not zero alarms.
Check new raw transcripts for credentials before publishing them.
