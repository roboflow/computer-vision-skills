# 3. Start the job

### Billing for new jobs

Where per-call Batch billing has been enabled and the job qualifies, newly
admitted image and video jobs charge standard model calls at 0.50 times the
applicable Serverless model rate for image jobs and 0.45 times that rate for
video jobs. These are launch multipliers, not fixed credit prices. The model
rate depends on the model and current pricing, and eligible volume discounts
and workspace credit conversion still apply. Worker compute time is not
charged on these per-call jobs. Custom Python and vision-language model (VLM)
usage keeps its ordinary duration charges without the Batch multiplier; a VLM
with frames but no duration uses the ordinary per-image fallback rate.

Per-call admission is conditional on the region's pricing and shard recovery
rollout, job configuration, and a credit-based workspace. A request that is
incompatible with per-call billing can fail with HTTP 400; missing regional
readiness can fail with HTTP 503. Do not assume an unaccepted job will fall
back to worker-compute billing or change a workspace's billing plan to make it
eligible. An accepted job keeps the billing policy stored at creation on
retry or resume, including a legacy compute-time policy or an earlier frozen
multiplier. The job metadata's billing summary reports usage, but does not
expose its frozen multiplier. If the stored policy cannot be verified, avoid
a definitive restart quote. Replayed hosted calls on an unfinished shard can
be charged again. For a cost estimate, use the `roboflow-plans-and-pricing`
skill to verify current rates and the workspace's applicable terms.

CLI, images:

```bash
inference rf-cloud batch-processing process-images-with-workflow \
  --batch-id my-batch --workflow-id my-workflow --machine-type gpu
```

CLI, videos:

```bash
inference rf-cloud batch-processing process-videos-with-workflow \
  --batch-id my-batch --workflow-id my-workflow --machine-type gpu \
  --max-video-fps 5
```

Shared optional flags: `--workers-per-machine 1|2|4|8`,
`--aggregation-format jsonl|csv`, `--save-image-outputs`,
`--image-outputs-to-save <name>`, `--image-input-name <name>`,
`--workflow-params params.json`, `--max-runtime-seconds <n>`,
`--max-parallel-tasks <n>`, `--job-id <id>`, `--job-name <name>`,
`--notifications-url <url>`, `--part-name <part>`.

Images only: `--max-image-failure-rate 0.0-1.0` (the server rejects it on
video jobs). Videos only: `--max-video-fps <n>`.

MCP equivalent:

```
batch_processing_staged_job_start(
  job_id="my-stable-job-id",           # required; reuse for retries
  batch_id="my-batch", workflow_id="my-workflow",
  content_type="images",            # or "videos"
  machine_type="gpu",               # cpu|gpu, optional
  workers_per_machine=4,            # 1, 2, 4 or 8, optional
  aggregation_format="jsonl",       # or "csv"
  save_image_outputs=True,          # persist crops/visualizations
)
```

For videos, set `content_type="videos"` and optionally `max_video_fps=5`
(prediction subsampling). The tool rejects `max_video_fps` on image jobs and
`max_image_failure_rate` on video jobs, matching the platform.

For a new recoverable job, `batch_processing_staged_job_start` also accepts
`hardware_policy` and `replay_policy` with the same choices as
`batch_processing_run`. Set `allow_replay_consent=true` with `allow-replay`
only after explicit user consent for that first run. This consent does not
authorize replay on a later restart.

### Status and result access

Use `batch_processing_job_get(job_id)` to read a job's status and its stages'
`outputBatches` in the connected workspace; this requires
`batch-processing:read`. If job metadata is denied, ask for the authorized
scope and workspace access. A member with **View Cloud Jobs**
(`batch_processing_view_job`) can see status in the Cloud Jobs browser without
being able to download results: the browser hides download actions without
**Download Cloud Job Data** (`batch_processing_download_data`). Its session
routes for batch expiry, multipart parts, and signed file listings require
both permissions for reserved `<job-id>-processing`, `<job-id>-export`, and
`<job-id>-export-<8 hex>` output IDs. After job-read authorization, a batch
verified as a non-multipart user upload keeps read access even if its ID has
one of those suffixes. Batch IDs may contain lowercase letters, digits, `-`,
or `_`, up to 64 characters; use the exact stage output ID. See [Download results](SKILL.md#5-download-results)
for the separate inference-cli and MCP credential requirements. A refused
result read leaves the result count unknown; request authorized access rather
than retrying with another workspace or a guessed job ID.

### Choosing cpu vs gpu (`machine_type`)

Default compute is CPU. Decide with two quick checks before starting a paid
job over the whole batch:

1. **Test-run the Workflow on one representative image** (`workflows_run` MCP
   tool, or the hosted API) and measure the wall time. Run it twice and time
   the second call (the first may cold-start). If a single image takes more
   than about a second of model time, CPU workers will crawl through a large
   batch: take `gpu`.
2. **Inspect the Workflow spec** (`workflows_get`): count the model steps and
   note their sizes. One small fine-tuned detector/classifier: `cpu` is
   usually enough. Several models chained, or any large
   foundation model (SAM family, CLIP, OCR, VLM blocks): `gpu`.

Videos multiply per-frame work with `--max-video-fps`, so lean `gpu` there
too. `workers_per_machine` (1/2/4/8) then scales throughput on one machine:
more workers means better utilization but a higher OOM risk.

Same job_id plus an identical definition is idempotent; a divergent one is
rejected with a 409. The tool checks that ingest is complete before the paid
registration call. For a multipart input, pass `part_name`; it is also
supported by `batch_processing_run`. Both tools default to the current
`inference-models` backend; use `inference_backend="old-inference"` only for a
known compatibility requirement.

### Execution choices for new staged jobs

The API accepts `inferenceBackend="serverless"`,
`computeBackend="auto"|"gcp-batch"|"kubernetes"`, and integer
`shardSize` from 1 through 500 in a new job definition. The companion MCP
contract calls the corresponding arguments `inference_backend`,
`compute_backend`, and `shard_size` on `batch_processing_run` and
`batch_processing_staged_job_start`. Check each argument in the active tool
schema before supplying it; a catalog without that argument cannot apply the
choice. Do not pass an unsupported argument or imply it was applied.

- `inference_backend="serverless"` runs hosted inference. It requires
  `machine_type="cpu"` and availability of shard recovery for that media type
  in the region (or admission under the applicable per-call pricing rollout).
  A GPU selection is rejected. The existing `inference-models` default and
  `old-inference` compatibility choice remain available.
- `compute_backend="auto"` lets the platform route the job;
  `"gcp-batch"` selects GCP Batch; `"kubernetes"` pins Kubernetes compute.
  Explicit gcp-batch or kubernetes pinning is region gated; auto selection is not. Kubernetes requires shard
  recovery for the media type and `workers_per_machine=1`; the MCP's usual
  four-worker default does not satisfy that constraint. Kubernetes GPU jobs
  additionally require the region's separate GPU enablement. Confirm regional
  availability before selecting it; US rollout does not imply EU support.
- `shard_size` controls the processing shard size, not the number of files
  staged. Supply an integer from 1 through 500 only when creating a job.

Choose these options before the paid registration call. Once a job exists,
omit them when polling with `batch_processing_run(job_id=...)`; changing an
explicit creation choice requires a separate new job, not a monitoring call.
