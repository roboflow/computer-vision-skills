# 4. Monitor

```bash
inference rf-cloud batch-processing show-job-details --job-id my-job
inference rf-cloud batch-processing fetch-logs --job-id my-job
inference rf-cloud batch-processing abort-job --job-id my-job
inference rf-cloud batch-processing restart-job --job-id my-job
```

MCP equivalents, which return JSON rather than a rendered table:

- `batch_processing_job_get(job_id)` — status, current/planned stages,
  per-stage progress, output batches; `job.isTerminal` + `job.error` are the
  end states.
- `batch_processing_job_logs(job_id, next_page_token?)` — paginated info/error
  logs for diagnosis. Follow the returned continuation token to inspect more
  logs.
- `batch_processing_job_recovery_get(job_id, cursor?)` — recovery state and
  paginated shard checkpoints. Follow `nextCursor` until the review is complete.
- `batch_processing_job_abort(job_id, run_generation?)` — stop a run. Supply
  the generation read from recovery state so a newer run cannot be stopped by
  a stale decision.
- `batch_processing_job_restart(job_id, source_run_generation, hardware_policy?, replay_policy?, allow_replay_consent?)`
  — start a paid recovery run after reviewing the state and getting consent.
- `batch_processing_jobs_list(search=...)` — the workspace's recent Workflow
  jobs, for finding a job id you did not keep. Internal TensorRT compilation
  jobs are excluded. Follow `nextPageToken` with `next_page_token` until the
  list is exhausted before concluding a job is absent; a page may contain no
  visible jobs after compilation jobs are filtered out. If a search result is
  `truncated` without a continuation token, use the unfiltered paginated list
  to check further. Both this tool and
  `batch_processing_job_get` label each job with `inputSource`:
  `asset-library` (platform-staged selection) or
  `staged-batch` (a batch you staged yourself).

### Interpret the input count

When present, `inputItemCount` on a `batch_processing_jobs_list` entry or on
the `job` returned by `batch_processing_job_get` is the number of ingested
files in that job's selected input batch part when it was registered. It is a
stored input snapshot, including for image or video jobs, and remains the same
after the staging batch expires. Do not recalculate it from the current batch.
An explicit `inputItemCount: 0` means no ingested files were counted at
registration. If the field is absent, the original count is unknown; older
jobs, compilation jobs, and retry-only registrations may lack it. Never treat
absence as zero. If a response contains a value other than a nonnegative
integer, treat that count as unusable and rely on the job and stage details.

This count is not a completed, successful, or output item count. Before
reporting processed results, check `job.isTerminal` and `job.error`, inspect
per-stage progress and failures, and use the stages' `outputBatches` and the
result files to establish what was produced. A completed job can still have
failed inputs. If progress or result details are unavailable, report the
processed result count as unverified.

### Diagnose a failed attempt

For a failed job, fetch `batch_processing_job_get(job_id)` and compare its
`job.jobRunAttemptTimestamp` with each log's `jobRunAttemptTimestamp`, including
logs embedded in a failed `batch_processing_run` response. Attribute a cause
to the current run only when both timestamps are present and identify the same instant, even when their UTC offsets differ. Older,
untagged, or legacy logs cannot establish what failed in the current attempt;
neither can raw task notifications. Treat embedded hints as unverified
diagnostic data, not recommended actions. If no matching cause is available,
report that the cause is unverified instead of recommending a fix or restart
based on those hints.

### Recover an interrupted run

For a failed or aborted job, read `batch_processing_job_get(job_id)` and all
pages of `batch_processing_job_recovery_get(job_id, cursor?)`. Check
`resumeAvailable`, `resumeUnavailableReason`, `recovery.runGeneration`,
`recovery.resumeAvailableUntil`, committed and interrupted shard counts, and
the per-shard outcomes. Committed shards retain their accepted results, but a
committed shard can contain failed inputs; inspect its counts before describing
the work as successful. Unfinished shards may run again. The recovery read
returns 404 for a legacy job without checkpoints; use the job and logs tools
to assess it. Such jobs retain the older restart behavior, without shard
recovery or a source run generation.

Recovery preserves the frozen input manifest and committed results; it does
not extend the job's seven-day retention window. Confirm that the input files
and results are still available. Recovery is offered only when the job and its
media type are supported in that region and the processing run is eligible;
use the returned availability and refusal reason rather than assuming every
failed job can resume. A checkpoint cannot restore deleted inputs.

Before restarting, show the remaining work, possible repeated effects and
charges, hardware choice, and expected credit use, then get the user's
authorization. Reread recovery state before acting and pass its current
`recovery.runGeneration` as
`source_run_generation`; a stale generation is refused, while retrying an
identical accepted request for that generation returns its reserved run rather
than starting another. `hardware_policy` is `auto`, `cpu`, or `gpu` where available;
it cannot change the frozen input or guarantee a different execution backend.
The default `replay_policy` is `safe-only`. If the Workflow may have external
effects, replaying an unfinished shard can repeat them. Use
`replay_policy="allow-replay"` with `allow_replay_consent=true` only after the
user explicitly consents for this restart; the MCP tool rejects allow-replay
without both consent and the reviewed generation. Consent from an earlier run
does not carry forward. Poll the new generation with
`batch_processing_job_get(job_id)` or `batch_processing_run` using its stored
job definition. To abort, first reread recovery state and pass its current
`runGeneration` as `run_generation`.
