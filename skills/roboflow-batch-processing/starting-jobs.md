# 3. Start the job

Cloud Jobs is the browser surface at `/{workspace}/cloud/jobs`; confirmed job
details use `/{workspace}/cloud/jobs?jobId={jobId}`. The MCP tool and CLI
names below remain unchanged.

### Billing for new jobs

Where per-call Batch billing has been enabled and the job qualifies, newly
admitted image and video jobs charge standard model calls at 0.50 times the
applicable Serverless model rate for either media type at required cutover.
These are launch multipliers, not fixed credit prices. The model
rate depends on the model and current pricing, and eligible volume discounts
and workspace credit conversion still apply. Worker compute time is not
charged on these per-call jobs. Custom Python and vision-language model (VLM)
usage keeps its ordinary duration charges without the Batch multiplier; a VLM
with frames but no duration uses the ordinary per-image fallback rate.

For a new per-call image or video job, the workspace must use credit billing,
the region must have pricing enabled and shard recovery for that media, and
the internally assigned priority must be low or medium. Worker-run model jobs
also need regional in-pod pricing enabled. At required regional cutover, hosted
model jobs need per-image Serverless billing and both media multipliers must
be 0.50. At that cutover an explicit `gcp-batch` backend or other unsupported
request gets HTTP 400; missing regional readiness gets HTTP 503. Before it,
a regional override can quote a different multiplier for a newly admitted
job: verify the actual quote. A null image or video quote means no eligible
per-call price for that media, not zero cost or guaranteed compute-time
fallback. Do not change the workspace's billing plan to force eligibility.
An accepted job keeps the billing policy stored at creation on
retry or resume, including a legacy compute-time policy or an earlier frozen
multiplier. The job metadata's billing summary reports usage, but does not
expose its frozen multiplier. If the stored policy cannot be verified, avoid
a definitive restart quote. Replayed hosted calls on an unfinished shard can
be charged again. For a cost estimate, use the `roboflow-plans-and-pricing`
skill to verify current rates and the workspace's applicable terms.

SAM3 gets the Batch multiplier only for eligible calls through the Batch model
inference route with that job's billing context. Calls routed through the
hosted SAM3 proxy retain full Serverless pricing and may be outside the job's
charge readout. Before recommending the Batch rate for SAM3, verify that
`BATCH_SERVERLESS_SAM3_ENABLED` is active for the job; it is off by default.
The Batch route accepts
`sam3_concept_segment` or `sam3_visual_segment`, at most 8 images per call and
16 concept prompts. Fine-tuned SAM3 models, images that only fit when
downscaled, and interactive prompts above 256 points go through the hosted
proxy at full price. Do not apply 0.50 to every SAM3 call.

### Browser estimate and launch decision

The browser requests a pricing quote only when per-image Serverless billing is
enabled and workspace, published Workflow and input readiness are present.
The quote can be absent, fail, or return null for images or videos. In those
cases there is no eligible firm estimate, no proof of free work and no
guaranteed compute-time fallback; registration makes the final decision.
Only a ready **total or range** for configured
model steps that each run directly on one named image input, without a
`$steps` dependency, supplies a firm minimum. Conditional, crop, nested and
other variable-call graphs, model fan-out, VLM, Custom Python and API
pass-through charges are approximate or excluded. Their quotes cannot supply
a minimum for blocking either launch action. A range's low end is the
minimum used for the check, not the eventual invoice.

Unknown image or video-frame count, an unavailable volume cursor or unresolved
model prices produce a per-input rate or an unavailable quote, not a known
job total. If no priced model result remains but separately billed usage is
present, the estimate is unavailable. Retry a transient read or check actual
terms before asserting affordability. An absent estimate is not zero cost;
the browser may allow submission, while registration makes the final billing
and eligibility decision.

The browser blocks a known launch only when the **unrounded** firm total or
range low exceeds remaining credits under an enforced cap. This check needs
credit-system usage, a finite cap and known cycle spend, and does not enforce
the cap for a custom Enterprise plan. An exact fit is allowed. Missing balance,
unlimited cap, custom Enterprise plan or advisory quote proves neither zero
cost nor available credits. `batch_processing_run` and
`batch_processing_staged_job_start` have no matching local quote gate: inspect
terms before asking for a paid launch, then let platform registration decide.

After a partial browser upload, **Start With Uploaded Files** is available
only when the uploaded membership and workspace identity are known. Retry an
unknown membership read before choosing it. **Try Again** retries eligible
uploads; definitively incompatible files are excluded, so this action may
only retry uploads and cannot register the original full selection. Remove
those files or start the eligible subset. For image jobs, compare the subset
and full-selection shortfalls only when both launch actions are viable and a
cap is enforced. They can differ. Reducing files may remove a known shortfall.
Add Credits appears only for a self-paid workspace when the job
creator also has billing purchase permission. For an organization-paid
workspace, ask an Organization administrator; otherwise ask a workspace
billing administrator. A retry skips definitively incompatible files; fix or
remove them before claiming the full selection will launch. If registration's
result is uncertain, inspect the
existing job and retry only that same idempotent registration. Retrying an
upload alone does not create another job, but starting a distinct successful
job or replaying unfinished work can incur charges.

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
Omitting `content_type` on a new staged start selects images. Omitting
`machine_type` selects CPU; omitted execution and compute backend settings
use the current platform defaults, which do not guarantee a metered route.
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
