---
name: roboflow-batch-processing
description: Use for Cloud Jobs (Batch Processing) over many images or videos — Asset Library jobs or staged external files with the inference-cli, plus monitoring, results, billing estimates and routing imports to datasources.
---

> **For agents:** This skill is authored in [`roboflow/computer-vision-skills`](https://github.com/roboflow/computer-vision-skills). If your client already has it loaded as a skill (for example from a Roboflow plugin), use that copy. The `skill://roboflow/<name>/SKILL.md` MCP resources serve the same skills for clients that don't have them loaded.

# Batch Processing

Cloud Jobs is the current product page: `https://app.roboflow.com/{workspace}/cloud/jobs`.
For a confirmed job use `?jobId={jobId}` on that path. The stable
`batch_processing_*` MCP names and `inference rf-cloud batch-processing` CLI
commands still operate Batch Processing jobs. Opening the page or calling
`batch_processing_guide` does not start a paid job. See the navigation skill
for deep-link access, create handoffs and legacy redirects.

For discovery, show the Cloud Jobs list without opening a creation draft or
submitting a job. A vague request to run a Workflow over many images is not
launch intent: use `workflows_list` and `workflows_get` to verify one deployed
Workflow, the actual input selection and the intended outputs, and ask when
any of these is unclear. A create handoff opens only a draft.
In the in-app agent module, use `open` with `view:'list'` for discovery. For a
reviewed Asset Library launch, `create` requires the exact opaque
`workflows[].id` from `listWorkspaceWorkflows` after `getWorkflowSpec`, a
plain-language `displayName`, and a stable `requestId`. Choose exactly one of
nonempty unique `imageIds`, a reviewed structured `query`, or `allImages:true`
for an explicitly requested whole library. Omitted `machineType` uses CPU.
The MCP Asset Library tool instead accepts a published Workflow slug or ID,
uses `idempotency_key`, `image_ids`/`query`/`all_images`, and also defaults to
CPU. Do not copy a URL slug into the in-app `workflowId`.

Before `batch_processing_asset_library_job_create`, `batch_processing_run`
or `batch_processing_staged_job_start` registers a job, show the user the selected
inputs, verified Workflow, intended output destination and applicable credit
estimate or its uncertainty, then get authorization. The operation can create
a staging batch, a durable paid job and saved results; a datasource import can
also change the shared Asset Library. Do not treat an unavailable quote as
proof of available credits. Ask before transferring external files or changing
shared settings.

If an API Cloud Job launch returns `targetUrl`, use that value exactly as
returned, without adding a hostname or rebuilding it from `jobId`.
`launchState: queued` means the launch is queued; `preparing` means its task is
still running; `registered` means registration succeeded. None means the
Workflow has completed. Report `status: launch_failed` as a launch failure
without claiming any inputs were processed or retrying without the user's
direction. For the other states, follow the response instruction to end the
turn and wait for the Background Tasks terminal event. A `taskId` or link
alone is not proof of completion.
If the API returns `selection_restricted`, offer a reviewed explicit image
selection; it is not evidence of a missing permission. For `not_found`,
rediscover visible Workflow and image IDs. For `invalid_request`, correct the
selection or Workflow with the user; use a new request ID only for a materially
different launch. For `usage_blocked` or `environment_unavailable`, explain
the block and wait for it to be resolved. None of these states created a job.

Run a Roboflow Workflow over a very large set of images or videos on
Roboflow's autoscaling compute. Every job processes a temporary Data Staging
batch; the two input paths differ only in **who fills that batch**:

- **Asset Library job** — the files are already in Roboflow. You hand the
  platform a selection and it selects and stages them for you.
- **Staged job** — the files are outside Roboflow (local disk, cloud bucket,
  references file), so you stage them yourself with the inference-cli: only
  your machine and credentials can reach them. Nothing is imported into the
  workspace, and staged data expires after ~7 days.

## Which path? Three questions

1. **Are the files already in Roboflow (Asset Library)?** Call
   `batch_processing_asset_library_job_create` with a stable idempotency key
   and exactly one selection: `image_ids`, `query`, or `all_images=true` only
   for an explicit whole-library request. The
   platform performs access checks, selects the files, stages them, verifies
   Workflow compatibility, bills, and registers the durable job. Poll the
   returned `taskId` with `batch_processing_asset_library_task_get` until the
   task is terminal; then monitor its `jobId` with `batch_processing_job_get`.
2. **Files outside Roboflow, and you only want the outputs?** Stage them
   yourself and drive the run with `batch_processing_guide` +
   `batch_processing_run` as described below (the classic ETL shape: nothing
   lands in the workspace). Staging and result export must run on the machine
   that can access the files.
3. **Files outside Roboflow that you want INSIDE it** (labeling, curation,
   training)? That is an import, not a batch processing job: mirror the
   bucket with a datasource (`connect_cloud_storage`, see the `cloud-storage`
   skill). Once mirrored, the files are Asset Library images, so if you also
   want bulk predictions, run an Asset Library job over them (the classic ELT
   shape: load first, then transform).

"Datasource" and "bucket mirror" are one thing: a datasource is the
user-facing name for a bucket-mirror config, the importer that fills the
Asset Library. An On Sync automation can run a Workflow after the mirror. On a
datasource covered by On Upload screening, new images and changed-pixel
overwrites are held until the screening Workflow allows or redacts them;
mirror completion alone does not make them available Sources. Changed-pixel
overwrites detach the prior Source from the bucket path, which can remain
without a Source after rejection. The On Sync batch job waits for eligible
new-image verdicts and search indexing, and can fail if none are admitted. It
does not wait for held overwrites. Inspect that job separately from the mirror
run. Use `datasource_job_get(config_id, job_id)` to read
`counters.INGEST_FILE.meta.imageHeldForScreening` and
`counters.INGEST_FILE.meta.imageScreeningSkipped`; these count held images and
previously held object versions, respectively, not available Sources.

In pipeline terms: a staged job is the T of an ETL flow (no load ever
happens), and an Asset Library job is the T of an ELT flow — the load
already happened, via uploads or a datasource mirror.

For Cost Benchmark comparisons that include Cloud Jobs, only successfully
settled targets with a positive cost per 1,000 inferences can be cheapest;
fewer than two eligible targets means no cheapest recommendation. Failed or
zero-cost results cannot win. The per-1,000 and per-hour comparison rates use
the steady measurement window, while full-run credits consumed include
warm-up. Treat per-hour capacity crossover as advisory, not a numeric
threshold from mock results; see the plans-and-pricing skill.

## Prerequisites

- The workspace needs the batch-processing feature. Gated calls fail with a
  402 "Batch processing is not enabled for this workspace. Upgrade your plan
  or contact sales at https://roboflow.com/sales."
- Jobs use the workspace's applicable billing terms. A new per-call job requires
  a credit-based workspace with available credits; check the workspace's terms
  before estimating or starting a paid run.
- The Workflow must already exist in the workspace (`workflows_list`,
  `workflows_create`). Jobs reference it by `workflow_id`; there is no
  inline-spec option.
- API key: the inference-cli reads `ROBOFLOW_API_KEY` from the environment.
  A key stored by `roboflow login` (`~/.config/roboflow/config.json`) is not
  picked up by the inference-cli. Provision and set the key locally; never
  put a private key in a URL, command argument or chat.

## Where each step runs, and why

Two steps are inference-cli only, because the MCP server can neither read nor
write the user's disk:

- **Staging** runs on the machine that can reach the files (local disk) or
  with the user's cloud credentials (bucket sources).
- **Exporting results** (`export-batch`) downloads into a local directory.

Everything in between needs only an API key, so it works either way: the MCP
tools (`batch_processing_run`, `batch_processing_staged_job_start`,
`batch_processing_job_get`, `batch_processing_jobs_list`,
`batch_processing_job_logs`, `batch_processing_job_abort`,
`batch_processing_job_restart`, `batch_processing_job_recovery_get`, plus the
`batch_processing_asset_library_*` and `batch_processing_staging_*`
families) or the equivalent CLI commands. Prefer the MCP tools when the host has no shell or the user has
no local `inference-cli`; prefer the CLI when the user is already in a
terminal. The full command set for both content types is in sections 1-5.

The `batch_processing_guide` MCP tool routes a request: it settles the batch
id, picks the staging source, and returns ordered command templates. With
omitted arguments, these can contain `<dir>`, `<workflow-id>` or other
placeholders. Verify source paths, Workflow, batch arguments and output
destination before execution. The guide is read-only; returned commands do
not authorize file transfer or a paid launch.

## The master tool for staged batches: `batch_processing_run`

Prefer `batch_processing_run(batch_id, workflow_id, ...)` to
drive the flow over a staging batch you name (for Asset Library selections,
use `batch_processing_asset_library_job_create` instead). Each call reads
current state, advances what it can, and returns immediately with a status.
Omitting `content_type` on a new run selects images; set `videos` for video
batches. On resume, omit it to use the stored definition.

The statuses are:

- `staging_required` — no batch yet; the response contains CLI command
  templates and cloud-credential guidance. Verify missing arguments and get
  transfer authorization before running them, then call again.
- `ingest_in_progress` — files still registering.
- `ingest_failed` — ingest failed or returned an unknown shard state; no paid
  job was started.
- `running` — the job was started or is still working; includes stage progress.
- `completed` — includes the export batch id and the first result files with
  signed download URLs.
- `failed` — includes logs and a restart hint. Before diagnosing this attempt,
  compare the logs with the current job metadata as described in section 4.

Use the returned `taskId` from an Asset Library creation receipt for
`batch_processing_asset_library_task_get`; only a terminal successful task's
`jobId` identifies a registered job. Use a staged start response's `jobId` or
the run response's `jobId` as the `job_id` argument for monitoring. Link to
Cloud Jobs only after `batch_processing_job_get` confirms the job exists and
the ID matches the page's lowercase letter, digit or hyphen rule (1–20
characters). An empty selection,
unknown ingest state, unavailable quote, 400/402/403/503 refusal, or missing
job is not success. Explain the reported reason, inspect the selection,
permissions, regional readiness or billing terms as appropriate, and retry
only the same idempotent launch when registration is uncertain. A new job ID
or replay of unfinished work can charge again.

**The server never waits on your behalf.** For `ingest_in_progress`, wait its
`retryAfterSeconds`, then call again with the same `batch_id` and Workflow;
there is no registered `jobId` yet. For `running`, wait its
`retryAfterSeconds`, then pass the returned `jobId` as `job_id` with the same
`batch_id` and Workflow. Omit optional creation
settings, including execution backend, compute backend, and shard size, on a
read-only resume: the paid job's stored definition is authoritative. If you
explicitly supply a setting that conflicts with the stored definition, the
tool returns a conflict. The server holds no state between calls.

The job is started under an id derived from (workspace, batch, workflow), so
retrying after a lost response re-registers the same job instead of paying for
a second run. (The platform checks credits before that idempotency comparison,
so a retry can still see a 429 first.) A 409 means that id already exists with
different batch/Workflow identity or conflicts with an optional setting you
explicitly supplied. Inspect the job, omit optional settings to monitor it as
stored, or pass a new explicit `job_id` for a separate run.

Calling `batch_processing_run` again with the returned `jobId` as `job_id` monitors or
advances the same job; it does not authorize a paid restart of a failed run.
Review recovery state and use `batch_processing_job_restart` for that decision.
For a new recoverable job, `batch_processing_run` also accepts
`hardware_policy` (`auto`, `cpu`, or `gpu`) and `replay_policy` (`safe-only` or
`allow-replay`). If the user explicitly authorizes repeating unfinished shard
effects and charges for the first run, pass `replay_policy="allow-replay"` and
`allow_replay_consent=true`. Omit these optional creation settings when
monitoring a job already registered.

For the advanced knobs (`max_runtime_seconds`, `max_parallel_tasks`,
`max_image_failure_rate`, `image_outputs_to_save`) use
`batch_processing_staged_job_start` directly.

## Webhooks

Roboflow will POST job and ingest notifications to a URL you control. There is
no MCP-side relay: pass `notifications_url` to `batch_processing_staged_job_start`, or
`--notifications-url` on the CLI commands, pointing at your own receiver. The
POST carries an `Authorization` header with your publishable key.

Caveat: local **video** staging does not support `--notifications-url` (the CLI
prints a warning and drops it), and a small local **image** batch (32 files or
fewer stages as a simple batch) ignores it too. Sharded local image,
cloud-storage and references-file ingests all support it.

If you have no receiver, just poll `batch_processing_job_get` (or
`batch_processing_run`, which reports progress on each call).

## 1. Install the CLI

```bash
pip install inference-cli
# For s3:// gs:// az:// sources:
pip install 'inference-cli[cloud-storage]'
```

Every `inference rf-cloud` command below authenticates via `ROBOFLOW_API_KEY`
from the environment, or `--api-key=<key>` on the command itself.

Cloud credentials are picked up from the standard env chains on the machine
running the CLI: AWS via the default credential chain (`AWS_PROFILE` honored;
R2/MinIO work via `AWS_ENDPOINT_URL`, with `AWS_REGION` applied alongside it),
GCS via `GOOGLE_APPLICATION_CREDENTIALS`, Azure via
`AZURE_STORAGE_ACCOUNT_NAME` plus `AZURE_STORAGE_ACCOUNT_KEY` or
`AZURE_STORAGE_SAS_TOKEN`. For S3/GCS the CLI generates presigned URLs (24h
expiry); for Azure it appends your SAS token, so those URLs stay valid as long
as the token does. Either way the URLs are handed to Roboflow and bucket
secrets never leave the machine.

## 2. Stage a batch

Batch ids: lowercase letters, digits, `-` or `_`. Staged batches expire
after ~7 days.

```bash
# Local images (>32 images are packed into tar shards automatically)
inference rf-cloud data-staging create-batch-of-images \
  --batch-id my-batch --images-dir ./images

# Local videos (uploaded one by one via signed URLs)
inference rf-cloud data-staging create-batch-of-videos \
  --batch-id my-batch --videos-dir ./videos

# Cloud bucket (S3/GCS/Azure; glob over object paths).
# Videos work exactly the same way: create-batch-of-videos.
inference rf-cloud data-staging create-batch-of-images \
  --batch-id my-batch --data-source cloud-storage \
  --bucket-path 's3://my-bucket/images/**/*.jpg'

inference rf-cloud data-staging create-batch-of-videos \
  --batch-id my-batch --data-source cloud-storage \
  --bucket-path 's3://my-bucket/videos/**/*.mp4'

# References file: JSONL lines of {"name": ..., "url": "https://..."}
inference rf-cloud data-staging create-batch-of-images \
  --batch-id my-batch --data-source references-file --references refs.jsonl
```

Each staged image is limited to **20 MiB (20971520 bytes)**. Check individual
image file sizes before staging, including files named by cloud paths or
reference URLs. An oversized direct image upload returns HTTP 413; an oversized
image in a sharded, cloud-storage, or references ingest can instead appear as
an ingest failure. If staging fails, run `inference rf-cloud data-staging
list-ingest-details --batch-id my-batch` and inspect the source files or URLs
for images over the limit. `batch_processing_staging_batch_get(batch_id="my-batch")`
also reports `ingest.failed` and `ingest.statusCounts`; fix or resize the
oversized images and stage again before starting a paid job.

Images vs videos is a choice you make, not something inferred from the path:
`create-batch-of-images` and `create-batch-of-videos` both accept every data
source. Pick the one matching the content.

Sharded, cloud-storage, and references ingests are asynchronous. Wait until
the batch is fully ingested before starting a job:

```bash
inference rf-cloud data-staging show-batch-details --batch-id my-batch
inference rf-cloud data-staging list-ingest-details --batch-id my-batch
```

or the `batch_processing_staging_batch_get` MCP tool, which returns the file
count plus an `ingest` block with `pending` and `failed` flags. Do not start a
job while `pending` is true or `failed` is true: the job costs credits and
would run over incomplete input.

Practical limits: up to 20,000 image references per ingest request
(auto-chunked; video references cap at 5,000 per request and are not chunked),
~1,000 videos per batch suggested, image formats jpg/png/webp/bmp/jp2,
video formats mp4/mov/avi/mkv/flv/wmv/m4v. `batch_processing_staging_batches_list`
shows every staged batch in the workspace (inputs and job results).

## 3. Start the job

Before starting a paid job, read [Start the job](starting-jobs.md) for execution options, consent, and exact request examples.

## 4. Monitor

Read [Monitor and recover](monitoring-and-recovery.md) for status, pagination, current-attempt diagnosis, and safe recovery. Monitoring an existing job does not start another run.

## 5. Download results

Results land in Data Staging as platform-generated batches:
`<job-id>-processing` (raw per-shard outputs) and `<job-id>-export`
(packaged, downloadable archives).

Downloading writes to disk, so this step is CLI only:

```bash
inference rf-cloud data-staging export-batch \
  --batch-id my-job-export --target-dir ./results
```

It is resumable; add `--override-existing` to re-pull content already
exported, and `--part-name <part>` to fetch one part of a multipart batch.

The MCP tool `batch_processing_staging_batch_files_list(batch_id="<job-id>-export")`
lists the same files with signed `downloadURL`s (~24h expiry) so a host with no
shell can still fetch them. Export batches are multipart: the tool selects the
part automatically when there is exactly one, and otherwise asks you to pass
`part_name` (the parts are in `batch_processing_staging_batch_get`). Archives
(`.tar` / `.tar.gz`) must be unpacked after download, and listings are capped
at 10,000 entries per call — past that scale keep paginating with
`nextPageToken` and per-part `part_name` listings, or pull everything with the
resumable `export-batch`.

Do this within 7 days: staged inputs and results expire.
