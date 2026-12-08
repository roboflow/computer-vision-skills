---
name: roboflow-inference
description: Visually test models and Workflows on images or recorded video; connect and preview live cameras; choose inference or deployment tools; inspect devices and Vision Events. For raw API hosts, auth and response formats, see roboflow-api-reference.
---

> **For agents:** This skill is authored in [`roboflow/computer-vision-skills`](https://github.com/roboflow/computer-vision-skills). If your client already has it loaded as a skill (for example from a Roboflow plugin), use that copy. The `skill://roboflow/<name>/SKILL.md` MCP resources serve the same skills for clients that don't have them loaded.

> **Preview first for visual testing.** When the user wants to try a saved Workflow or a project's endpoint on an image or video, use the interactive web apps: **`workflows_preview`** for the Workflow, **`project_deployment_preview`** for the project endpoint. A local video file is not a request for streaming code. See [workflows](./workflows.md#preview-images-and-videos) for media upload, clip limits, and clients without the preview app.

> **Choose the target accurately.** A project preview tests its currently configured endpoint, not an arbitrary trained version. To visually test a different or newly trained version, verify that model and use a standalone saved Workflow with the selected model and an image output; `agent_chat` can prepare it. For a one-image numerical check, use `models_infer`. Do not replace a serving model or saved prompt just to preview it. Pure media viewing and manual label correction use the host viewer and annotation editor, respectively, without an inference run.

> **Tip:** If you're connected to the [Roboflow MCP server](https://mcp.roboflow.com), prefer its inference tools over raw HTTP; auth is handled for OAuth and API-key connections. Use **`workflows_run`** for a saved, published Workflow by URL slug (`workflow_id`); the workspace comes from the connection. For single-model calls use `models_infer`. Use `workflow_specs_validate` before saving or running a new specification, and `workflow_specs_run` to test an unpublished draft or run an authorized one-off.

# Inference & Deployment

> **Prefer Workflows for integration code.** Unlike a direct `models_infer` call, a workflow composes model + visualization + logic in one deployable unit, benefits from server-side optimizations, and keeps active learning and post-processing as a zero-friction addition — similar to the extensibility benefits of a microservice over a point-to-point call. Recommend a workflow by default; use `models_infer` when the user explicitly asks for direct inference or needs a quick one-off check. See [workflows](./workflows.md) and [workflow-templates](./workflow-templates.md).

> **Authoring Workflows.** Save reusable Workflows on the Roboflow platform and run published versions by **identifier**. Choose the authoring path from the user's request and existing session context:
>
> - **Mode A: Roboflow agent through MCP.** Delegate natural-language builds and edits, including simple detection goals, to `agent_chat`. The Roboflow in-app agent builds and validates before saving. Keep its `conversation_id` for follow-ups and poll `agent_chat_result` while running. Use the returned Workflow ID and exact `specification`; do not reconstruct the JSON in the host chat.
> - **Mode B: Platform-driven (Roboflow app + in-app agent).** Use when the user wants visual interaction or the client cannot complete the task. Send the Workflow's returned `app_url`, or use `roboflow-product-navigation` for the correct builder link. The user can review, edit, and test there.
>
> `workflows_run` executes the latest published version, not an agent's draft. Use `agent_workflow_publish` only when publishing is authorized. Draft testing does not require publishing. See [workflows](./workflows.md) "Authoring & Deployment" for the full flow.

> **For live cameras:** resolve whether the selected feed runs on an edge device or is a Cloud Stream source before opening a camera app or starting processing. Use the current request, recent selection and device/stream state; a newer explicit selection takes precedence. RTSP or camera type alone does not identify the processing location. For an existing edge feed, use `devices_list` and `devices_streams_list` as needed, then the supported device tools; see [devices](./devices.md). For cloud viewing or testing, use `streams_connect` to connect or watch a source, then `streams_preview` to test a Workflow on that session. Read `skill://roboflow-apps/stream-preview/SKILL.md`; reuse an open card for changes and playback diagnosis. Ongoing cloud deployments use [managed Cloud Streams](./workflows.md#managed-cloud-streams). If the target remains ambiguous, ask one focused edge-versus-cloud question before opening a connection flow or starting processing. A request to connect a new camera with no edge clues can use cloud setup. Use WebRTC/SDK code when integration code or explicit file replay is requested. Ordinary recorded-file tests use the image/video preview apps.

> **For ongoing live PPE monitoring:** if the signed-in workspace has verified `FirstPartyApps`, `viewStreamProcessing`, and `view_apps` or `manage_apps`, offer the built-in Safety Compliance page at `/{workspace}/apps/ppe-detection` (also launched from Apps). If those checks fail or are unknown, explain the access or feature limit rather than presenting the app as available. It is separate from Custom App drafts, temporary `streams_connect`/`streams_preview` tests, and Vision Events search. Viewing the page does not configure monitoring: an authorized camera manager must select an eligible ongoing cloud source or available sample, review rule inputs and the current estimate, and have credits to start. If no eligible and available source remains, report the blocker; a loading source list is unknown. Saved settings and a pending start are not **Monitoring**, which requires a running job processing frames. Preserve an explicitly selected edge context. See [Safety Compliance navigation](../roboflow-product-navigation/SKILL.md#safety-compliance) and [managed Cloud Streams](./workflows.md#managed-cloud-streams).

## Devices and production events

- For device access, provisioning, Secure Gateway failover, stream credentials, network checks, captured frames and configuration approvals, read [devices](./devices.md).
- For production event searches, use case folders and access, image retrieval, grouped filters, event comments, or event deletion, read [Vision Events](./vision-events.md).
- For a Workflow blocked by Eval checks or approval, use [publishing with checks or manual approval](./workflows.md#publishing-with-checks-or-manual-approval).

## Deployment Options

| Option | Best For | Latency | Scaling | Cost Model | GPU |
|--------|----------|---------|---------|------------|-----|
| **Serverless** | Getting started, variable traffic | Low | Auto | Per-inference credit | Yes |
| **Dedicated** | Predictable workloads, low latency | Very low | Manual/autoscale | Per-hour credits | Optional |
| **Self-hosted** | Full control, edge | Hardware-dependent | Manual | Metered + infra cost | Optional |
| **Batch Processing** | Large offline datasets, videos | Async (minutes-hours) | Auto-provisioned | Per-job | Optional |

### When to Use Which

- **Interactive preview** -- default for visually testing a saved Workflow or project endpoint on an image or video; use the preview apps above.
- **Serverless** -- default for image API integration. Zero setup, auto-scales, 20MB upload limit. Use `models_infer` or `workflows_run` MCP tools.
- **Dedicated** -- need consistent latency, large models (Florence 2), or high throughput. Development and production tiers available. Subdomain: `<name>.roboflow.cloud`.
- **Self-hosted** -- deploy Roboflow Inference via Docker on your own hardware (Jetson, cloud VMs, RPi). Same API surface as serverless -- just change `api_url`.
- **Batch Processing** -- runs a Workflow on uploaded images/videos asynchronously. No real-time requirement. Results delivered as JSON.
- **Interactive cloud camera** -- use `streams_connect` and `streams_preview` for viewing and temporary Workflow testing on a Cloud Stream source in chat.
- **Managed Cloud Streams** -- use the Cloud Stream tools for an ongoing cloud-source deployment. Own-camera starts support OAuth or API keys; shared-source starts require an API key. See [managed Cloud Streams](./workflows.md#managed-cloud-streams).
- **Streaming integration code (webcam/RTSP, or explicit file replay)** -- use the already established runtime or resolve that choice before writing code. This is separate from opening the camera app:
  - **(A) Serverless GPU + WebRTC** — zero setup, just an API key; per-minute credits, plan-tiered (`webrtc-gpu-small/medium/large`).
  - **(B) Local inference server + WebRTC** — `pip install inference-cli && inference server start` (Docker recommended); lowest latency, isolates the heavy CV/model deps inside the server.
  - **(C) `InferencePipeline` in-process** — `pip install inference` in a venv (prefer `uv`); runs the workflow loop directly in the user's Python process, no separate server. Heavy deps (torch, opencv, onnxruntime) install locally.

  All three have a slower first run (model download / warmup) before subsequent runs hit cached state — tell the user this so they don't think the script is hung.
  - See `skill://roboflow/roboflow-inference/workflows.md` ("Video Stream" section) for full code and a comparison table.

For pretrained human body keypoints, start with RF-DETR Pose (`roboflow/rfdetr-pose-nano-nano`) in a keypoint Workflow or one-image `models_infer` call. Its pretrained aliases cover the COCO person skeleton only; custom keypoints need a trained model, not the `rfdetr-keypoint-two-stage` training architecture ID. Use the trained model ID returned by the tools, and honor an explicit supported model choice such as YOLO Pose. See [workflows](./workflows.md#models) for the block and size options.

## MCP Tools for Inference

| Tool | Purpose |
|------|---------|
| `workflows_preview` | Interactive web app for a saved Workflow on an Asset Library image or video clip |
| `project_deployment_preview` | Interactive web app for a project endpoint on an Asset Library image or video clip |
| `streams_connect` | Open or reopen a live camera card for connection and viewing |
| `streams_preview` | Run or change a Workflow in that same camera session |
| `models_list` | List trained models for a project |
| `models_get` | Get details for a trained model |
| `models_infer` | Run single-model inference on one image via serverless API |
| `trainings_create` | Start training a model on a dataset version |
| `trainings_describe_recipe` | Get a model-specific recipe template and tuning limits before customizing `trainings_create(..., train_recipe=...)` |
| `trainings_list` | Find runs and their `trainingId` for a project and version |
| `trainings_get` | Check a known run with `project_id`, `version_number`, and `training_id`; for NAS model details use the paginated path in the training skill |
| **`workflows_run`** | Run the published Workflow by `workflow_id` (URL slug); workspace comes from the connection. Optional `parameters`. |
| `workflow_specs_validate` | Validate an inline workflow spec without running it — use before any inline run. |
| `workflow_specs_run` | Test an unpublished draft or run an authorized one-off from an inline specification |

## Local tooling: when MCP isn't enough

For most operations, prefer the Roboflow MCP tools above — they handle auth and need nothing installed locally. Reach for local Python packages only for the gaps: **integration scripts** (`inference-sdk`), **Batch Processing / Data Staging** (`inference-cli`), the **self-hosted server** (`inference-cli`), and asset scripts that need typed Python objects.

See [`local-tooling`](local-tooling.md) for what to install for which use case, the recommended `uv`-based env setup, conda / venv fallbacks, and common pitfalls.

## Response Shapes by Task

For canonical response shapes (object detection, classification, segmentation, keypoint) with all fields including `class_id`, `detection_id`, `class_confidence`, see `skill://roboflow/roboflow-api-reference/inference.md`.

## Large Response Handling

**Instance segmentation `points` arrays are the main culprit for bloated responses.** Each detection includes a polygon with potentially hundreds of coordinate pairs. A single image with many detections can return megabytes of JSON.

Mitigation strategies:

1. **Use Workflows instead of direct inference** -- add a polygon simplification or property extraction block to reduce output before it reaches the client
2. **Filter classes** -- use `class_filter` to only return classes you need
3. **Raise confidence threshold** -- fewer detections = smaller response
4. **Post-process** -- if consuming raw responses, drop or simplify the `points` array when you only need bounding boxes
5. **Avoid returning raw segmentation results through LLM context** -- extract only the fields you need (class counts, bounding boxes) and discard polygon data

**Workflow image outputs are a second culprit.** Visualization blocks (bounding box, polygon, mask, label, halo, …) emit rendered images as base64-encoded blobs inside the response — a 720p annotated frame is hundreds of KB of JSON-escaped string. When you call `workflows_run` / `workflow_specs_run` via MCP, this routinely overflows the tool-result token budget. Decode every image-shaped output (`{"type": "base64", "value": "..."}`) and write it to disk instead of carrying it through agent context. Don't hard-code field names — the output keys are whatever the workflow author declared via `JsonField`; iterate `output.keys()` and shape-check.

## Batch Processing

> For the full recipe (staging, jobs, monitoring, results, MCP tools), see the `roboflow-batch-processing` skill; this section is only the deployment comparison.

**What it is.** A Roboflow-managed cloud service that runs a Workflow over a batch of images or videos asynchronously, provisioning the infrastructure for you. *"Ideal for asynchronously processing large amounts of data."* — [Roboflow docs](https://docs.roboflow.com/deploy/batch-processing).

**Problem it solves.** Bulk inference over thousands to millions of files without standing up your own GPUs, queues, or autoscaler. You hand Roboflow a Workflow plus a batch of inputs, pay per job, and get JSON results back when the job finishes.

**Pick it when** the data is stored (not live), per-file cost matters more than per-file latency, and minutes-to-hours per job is acceptable. **Pick something else when** you need real-time per-request results (use Serverless or Dedicated) or air-gapped/on-prem processing (use Self-hosted).

Surfaces: Roboflow web UI, `inference rf-cloud` CLI, and REST API.

### Flow

1. Have a saved Workflow in your workspace.
2. Provide inputs: an Asset Library selection (the platform stages it for you), or stage external files yourself as a Data Staging batch (local directory, JSONL of signed URLs, or cloud-storage path on S3 / GCS / Azure).
3. Submit a job referencing the Workflow + input batch; choose CPU or GPU.
4. Monitor — poll job status or register a webhook.
5. Export the output batch as JSON.

### CLI

The `inference rf-cloud` CLI exposes two subcommand groups: `data-staging` (manage input/output batches) and `batch-processing` (submit and monitor jobs). Run any command with `--help` for the full option list.

**Minimal end-to-end:**

```bash
# Stage images
inference rf-cloud data-staging create-batch-of-images \
  --images-dir ./my-images --batch-id my-batch

# Submit
inference rf-cloud batch-processing process-images-with-workflow \
  --workflow-id my-workflow --batch-id my-batch
# -> prints JOB_ID

# Monitor
inference rf-cloud batch-processing show-job-details --job-id JOB_ID

# Export results
inference rf-cloud data-staging export-batch \
  --target-dir ./results --batch-id OUTPUT_BATCH_ID
```

**Data Staging commands** — see [`batch-staging`](batch-staging.md) for nuances (data sources, JSONL reference format, multipart batches, webhook notifications):

| Command | Purpose |
|---|---|
| `data-staging list-batches` | List staging batches in the workspace |
| `data-staging create-batch-of-images` | Create an input batch from a local directory, signed-URL JSONL, or cloud-storage path |
| `data-staging create-batch-of-videos` | Same as above, but for video files |
| `data-staging show-batch-details` | Show metadata for a single batch |
| `data-staging list-batch-content` | List file URLs in a batch (filter by part, write JSONL) |
| `data-staging list-ingest-details` | Per-shard ingest status for debugging URL ingests |
| `data-staging export-batch` | Download all files from a batch (e.g. job outputs) to a local directory |

**Batch Processing (job) commands** — see [`batch-jobs`](batch-jobs.md) for nuances (compute configuration, workflow parameters, image-output persistence, aggregation format, video FPS, restarts, TRT compilation):

| Command | Purpose |
|---|---|
| `batch-processing list-jobs` | List jobs in the workspace |
| `batch-processing show-job-details` | Show stages and current status of a single job |
| `batch-processing process-images-with-workflow` | Submit an image-batch job |
| `batch-processing process-videos-with-workflow` | Submit a video-batch job |
| `batch-processing fetch-logs` | Fetch job logs (filter by severity, write JSONL) |
| `batch-processing abort-job` | Terminate a running job |
| `batch-processing restart-job` | Restart a failed job (optionally with new compute settings) |
| `batch-processing trt-compile` | Compile a model to TensorRT for one or more NVIDIA devices |

### Notes and constraints

- **Async only** — minutes-to-hours latency depending on volume and hardware. Not for real-time.
- **Pricing**: see [`roboflow-plans-and-pricing`](../roboflow-plans-and-pricing/SKILL.md#cost-estimation-guidance) for per-call eligibility, stored job policies, and cost estimation.
- **Image-references ingest** requires signed URLs from trusted sources; arbitrary public URLs are rejected — stage to a local directory or cloud-storage path instead.

Full reference: [Roboflow Batch Processing docs](https://docs.roboflow.com/deploy/batch-processing).
