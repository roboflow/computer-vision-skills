# 3. Start the job

### Billing for new jobs

Where per-call Batch billing has been enabled and the job qualifies, newly
admitted image and video jobs at the current cutover charge standard model
calls at 0.50 times the applicable Serverless model rate for either media
type. This is a launch multiplier, not a fixed credit price. The model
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

Before requesting authorization for a paid run, identify the Workflow and
input selection, the temporary Data Staging batch (created by the platform for
an Asset Library job or supplied by the user for a staged job), the durable
job and result export it will create, potential metered inference and Workflow
external effects, and the chosen execution and replay policies. Starting the
job does not change the orchestrator's SAM3 flag or workspace billing settings.

### SAM3 routing, results, and charges

Starting a Batch job with `batch_processing_run` or
`batch_processing_staged_job_start` does not select the SAM3 inference route.
The worker sends SAM3 through `POST /inferenceproxy/batch-model-inference`
only when the orchestrator's `BATCH_SERVERLESS_SAM3_ENABLED` flag is on; it is
off by default. The Batch rate applies to SAM3 only when that route receives
the job's Batch billing context. The MCP job tools do not expose a switch for
this flag or a `perImageResults` argument, so do not promise a Batch SAM3 rate
just because the job was accepted.

For discounted segmentation, a concept call must use
`task="sam3_concept_segment"`, a `sam3/<model>` other than
`sam3/sam3_interactive`, and 1–16 prompts. A concept prompt of type `visual`
needs boxes; if `box_labels` is supplied, it must have one label per box. An
interactive visual call must use `task="sam3_visual_segment"` with
`model_id="sam3/sam3_interactive"`; it accepts at most 256 prompt entries and
256 points in each entry. Both tasks allow at most eight images per call. An
omitted task or `task="model"` is the ordinary model request, not a SAM3
routing choice. Inputs rejected by these rules are not discounted merely
because the image count fits; correct invalid inputs and verify the route.

For supported concept or interactive segmentation, fine-tuned SAM3, images
that need downscaling to fit, and interactive prompts with more than 256 points
use the hosted SAM3 proxy at the full Serverless rate. The same fallback
applies when the flag is off. These charges are outside the job's charge
readout: do not infer total SAM3 spend from it. The `sam3_video` Workflow block
is a different video task, not a concept or interactive per-image fallback;
use verified video pricing or state that this Batch per-image estimate cannot
price it. Verify live rates and workspace terms, and use the workspace's Credit
Usage page for overall usage.

The app's pre-run Batch estimate checks admission and prices configured runs
in the published Workflow. It does not check the SAM3 flag or actual call
route, so it cannot establish a discounted SAM3 rate or total SAM3 spend.
Verify the flag and route before recommending a Batch total. If they are
unknown, show separate Batch and full-Serverless fallback scenarios, with the
assumptions for each. If no calls qualify for the proxy, do not recommend the
app's Batch figure as the total.

Each image sent through the batch proxy is metered separately. With the
worker's `perImageResults=true`, its response has one ordered entry per image:
`{ results: [{ prediction } | { error: { status, retryable } }] }`. Successful
predictions remain available to the worker and their images stay charged when
a sibling fails; the worker can resend only failed images. An empty prediction
is still a successful, metered response; report that it contains no usable
segmentation result rather than calling it an unbilled failure. If every image
fails, the call fails as a whole. Older calls without `perImageResults` fail as a whole when any
image fails, so a failed call does not prove that no image was charged. The
proxy retries only HTTP 429, 500, 502, 503, and 504 within its retry budget.
If per-image errors are available, inspect each `error.status` and
`error.retryable`. A nonretryable 4xx calls for input or eligibility correction,
not an automatic resend. A 429/5xx or unknown failure may justify a bounded
retry of failed images only after checking saved results and repeated-charge
risk. Never resend successful siblings or suggest a whole-job retry for one
failed image. MCP job tools expose job and recovery summaries, not the proxy's
per-image entries; do not infer individual successes from those summaries.
If the per-image response is missing entries or cannot be interpreted, report
which images succeeded as unknown and do not select retry inputs by guesswork.
For an all-failed, legacy, missing-result, unusable, or otherwise unclear
response, read
`batch_processing_job_get(job_id)` and every page of
`batch_processing_job_recovery_get(job_id, cursor?)` before suggesting a
whole-job retry. Explain possible repeat charges and get the user's consent
for a paid restart as described in [Monitor and recover](monitoring-and-recovery.md).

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
