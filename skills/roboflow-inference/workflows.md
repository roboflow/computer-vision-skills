# Workflows

> **Visual testing:** use `workflows_preview` for a saved Workflow or `project_deployment_preview` for a project endpoint on an image or video. Start with [Preview images and videos](#preview-images-and-videos), including for local video files.

> **Tip:** If you're connected to the [Roboflow MCP server](https://mcp.roboflow.com), prefer **`workflows_run`** for a saved, published Workflow by URL slug (`workflow_id`); workspace comes from the OAuth or API-key connection. Use `workflow_specs_run` to test an unpublished draft or run an authorized one-off. See "Authoring & Deployment" below.

## What Are Workflows

Composable, multi-step computer vision pipelines built in a visual editor. Chain models, logic, visualization, and integrations into a single deployable unit.

**Why Workflows over direct inference:**
- Chain multiple models (detect -> crop -> classify)
- Add post-processing (counting, filtering, tracking)
- Visualize results (bounding boxes, labels, masks)
- Integrate external services (notifications, storage)
- Single deploy for the entire pipeline

### Compare many models or saved Workflows in an Eval

For an existing ready Eval and a large set of candidates, use
`workflow_evals_model_comparison_estimate` before running inference. Its `candidates`
argument selects one project (`{"kind":"project","project":"<slug or id>"}`), exact
inference model IDs (`{"kind":"modelIds","modelIds":["<project>/3"]}`), or saved
Workflow IDs (`{"kind":"workflows","workflowIds":["<workflow id>"]}`). Project
selection can set `includeNas`; the two explicit lists accept at most 400 distinct IDs.
The comparison prepares the model Workflows or saved Workflow bindings and scores the
eligible candidates in one background Eval Run. Use saved Workflow IDs, not URL slugs.

Review the estimate's candidate and skipped counts, evaluated Case count,
`inferenceCount`, and `cost` with the user. `cost.totalCredits: null` or
`cost.inferenceEstimateComplete: false` means inference cost is not fully priced; reuse
may lower it. Get explicit cost approval before
`workflow_evals_model_comparison_start`. Pass the same `eval_id`, `candidates`, and
optional `case_selection`, `execution_reuse`, and `inference_server` values used for
the estimate, plus one UUIDv4 `idempotency_key`. Keep that key when retrying an
uncertain start; do not submit a second comparison with a new key.

Poll `workflow_evals_model_comparison_get(eval_id, comparison_id)` through its
terminal state. Show `skippedCandidateCount` and `skippedCandidates` with their
reasons; a skipped model or Workflow was not scored. `leaders` are provisional
while `isFinal` is false or results are unavailable. After completion, page through
`workflow_evals_model_comparison_rank(eval_id, comparison_id, check_id?, order_by?,
offset?, limit?)` for the full ranking (at most 50 per page), choosing the scored
check that matches the user's goal or ordering by latency. Report a final winner
only from final, available results. See
[`workflow-from-eval/search.md`](skill://roboflow/workflow-from-eval/search.md)
for the Eval decision flow.

### Instant comparisons in the app

In the Roboflow app, compare model candidates or Workflow edits on the same ten labeled images from a project. The app scores their predictions against those labels so you can inspect the ranking and individual images before choosing a candidate. Each candidate runs inference and uses Workflow credits; the comparison disables Workflow sinks so preview runs do not send outputs to external destinations. Results stay in the session unless you choose to keep the comparison as an Eval. Treat this as a quick check on ten images, then validate a choice on more representative cases when needed.

In the Workflow editor, compare unsaved edits with the last saved version, or a saved draft with the published version. The comparison is offered when a version uses a trained model with labeled project images. Saving a draft does not publish it. These are browser-session app flows, not MCP tools; use the app editor for instant comparisons. For larger comparisons inside an existing Eval, see [`workflow-from-eval/search.md`](skill://roboflow/workflow-from-eval/search.md).

## Key Concepts

| Concept | Description |
|---------|-------------|
| **Block** | A processing step -- model, logic, visualization, or integration |
| **Input** | Entry point (image/params). Every workflow needs at least one image input |
| **Output** | Data returned -- predictions, visualized images, computed values |
| **Connection** | Implicit via selector strings: `$steps.step_name.output_name` |
| **Branch** | Parallel paths that execute independently |

## Block Reference

Use `workflow_blocks_list` to get the live catalog. Below are the ~30 most common blocks grouped by category.

> **Two block identifiers.** The "Workflow `type`" column below is the value you put in the `type` field of a workflow JSON spec (e.g. `roboflow_core/sam3@v3`). `workflow_blocks_list` also returns each block's long `manifest` key (e.g. `roboflow_workflows__core_steps__models__foundation__segment_anything3__v3__BlockManifest`). `workflow_blocks_get_schema` accepts either one. Prefer the versioned `type`: unversioned aliases such as `OpenAI` resolve to the oldest block version that declares them. If an MCP server older than roboflow-mcp#218 answers "Block not found" for a `type`, pass the `manifest` key instead.

### Models

| Block | Workflow `type` | What it does                                                                                                                                                    |
|-------|--------------|-----------------------------------------------------------------------------------------------------------------------------------------------------------------|
| Object Detection | `roboflow_core/roboflow_object_detection_model@v2` | Run trained detection model. Inputs: `images`, `model_id`                                                                                                       |
| Instance Segmentation | `roboflow_core/roboflow_instance_segmentation_model@v2` | Detect + pixel masks. Inputs: `images`, `model_id`                                                                                                              |
| Classification | `roboflow_core/roboflow_classification_model@v2` | Single-label classify. Inputs: `images`, `model_id`                                                                                                             |
| Multi-Label Classification | `roboflow_core/roboflow_multi_label_classification_model@v1` | Multi-label classify. Inputs: `images`, `model_id`                                                                                                              |
| Keypoint Detection | `roboflow_core/roboflow_keypoint_detection_model@v2` | Detect keypoints/poses. Inputs: `images`, `model_id`                                                                                                            |
| SAM3 | `roboflow_core/sam3@v3` | Zero-shot segmentation from text prompts. Set `class_names: ["..."]`. Default `output_format: "rle"` - compact and modern, `output_format: "polygons"` - legacy |
| Florence 2 | `roboflow_core/florence_2@v1` | Multi-task VLM (caption, detect, OCR). Inputs: `images`, `model_id`                                                                                             |
| OCR | `roboflow_core/ocr_model@v1` | Extract text from images. Inputs: `images`                                                                                                                      |
| YOLO World | `roboflow_core/yolo_world_model@v1` | Open-vocab detection. Inputs: `images`, `class_list`                                                                                                            |

**Human pose model choice.** For an ordinary pretrained COCO person skeleton, choose RF-DETR Pose in the keypoint detection block and set its `model_id` to `roboflow/rfdetr-pose-nano-nano` initially. Other supported pretrained IDs use `roboflow/rfdetr-pose-<detector>-<head>`, with each size in `nano`, `small`, `medium`, or `large`; increase either size when measured accuracy warrants the latency. These models predict human body keypoints, not detailed hands, face landmarks, animal poses, or a custom skeleton. For a custom skeleton, train `rfdetr-keypoint-two-stage` when available and unlocked, then use the resulting trained model ID in this block. That architecture ID itself is not an inference ID. Honor an explicit supported model choice, including YOLO Pose.

**SAM 3 prompt limit:** Each `roboflow_core/sam3@v3` step accepts at most 16 `class_names` prompts. Count prompts per step before using a Workflow in an Auto Label pipeline; pipeline creation rejects a longer step before any job runs. Label fewer classes at a time or choose another model. This is separate from hosted `autolabel_start` with `model_type='foundational'`: the `sam3-rle` and `sam3-polygon` catalog entries allow up to 50 classes. Check their current `maxClasses` with `autolabel_models_list`; that catalog limit does not raise the Workflow step limit.

### Visualization

| Block | Workflow `type` | What it does |
|-------|--------------|--------------|
| Bounding Box | `roboflow_core/bounding_box_visualization@v1` | Draw boxes on detections. Inputs: `image`, `predictions` |
| Label | `roboflow_core/label_visualization@v1` | Draw text labels on detections. Inputs: `image`, `predictions` |
| Mask | `roboflow_core/mask_visualization@v1` | Overlay segmentation masks. Inputs: `image`, `predictions` |
| Polygon | `roboflow_core/polygon_visualization@v1` | Draw polygon outlines. Inputs: `image`, `predictions` |
| Halo | `roboflow_core/halo_visualization@v1` | Glow effect around detections. Inputs: `image`, `predictions` |
| Corner | `roboflow_core/corner_visualization@v1` | Corner markers on boxes. Inputs: `image`, `predictions` |
| Blur | `roboflow_core/blur_visualization@v1` | Blur detected regions. Inputs: `image`, `predictions` |
| Pixelate | `roboflow_core/pixelate_visualization@v1` | Pixelate detected regions. Inputs: `image`, `predictions` |

### Transformation

| Block | Workflow `type` | What it does |
|-------|--------------|--------------|
| Dynamic Crop | `roboflow_core/dynamic_crop@v1` | Crop image to each detection. Inputs: `image`, `predictions` |
| Absolute Static Crop | `roboflow_core/absolute_static_crop@v1` | Crop fixed region. Inputs: `image`, coordinates |
| Perspective Correction | `roboflow_core/perspective_correction@v1` | Warp to bird's-eye view. Inputs: `image`, `predictions` |
| Detections Filter | `roboflow_core/detections_filter@v1` | Filter detections by class/confidence/area. Inputs: `predictions` |
| Detection Offset | `roboflow_core/detection_offset@v1` | Shift/resize detection boxes. Inputs: `predictions` |

### Analytics (Video)

| Block | Workflow `type` | What it does |
|-------|--------------|--------------|
| Byte Tracker | `roboflow_core/byte_tracker@v3` | Track objects across frames. Inputs: `detections` |
| Line Counter | `roboflow_core/line_counter@v2` | Count objects crossing a line. Inputs: `tracked_detections`, `line` |
| Time in Zone | `roboflow_core/time_in_zone@v1` | Measure time objects spend in a zone. Inputs: `tracked_detections`, `zone` |
| Line Counter Viz | `roboflow_core/line_counter_visualization@v1` | Visualize the counting line. Inputs: `image`, `count` |

**Video analytics pattern:** Model -> Byte Tracker -> Analytics block. Always insert a tracker between model and counter/zone.

### Logic & Data

| Block | Workflow `type` | What it does |
|-------|--------------|--------------|
| Property Definition | `roboflow_core/property_definition@v1` | Compute values (count, extract). Use `SequenceLength` to count detections |
| Expression | `roboflow_core/expression@v1` | Switch/case logic with comparators. Outputs conditional values |
| ContinueIf | `roboflow_core/continue_if@v1` | Gate: stop branch if condition is false |
| Detections Consensus | `roboflow_core/detections_consensus@v1` | Merge overlapping detections from multiple models |
| Detections Stitch | `roboflow_core/detections_stitch@v1` | Reassemble cropped detections back to original coordinates |
| Dimension Collapse | `roboflow_core/dimension_collapse@v1` | Flatten batch dimension from crops back to single image |

### Output & Integration

| Block | Workflow `type` | What it does |
|-------|--------------|--------------|
| Dataset Upload | `roboflow_core/roboflow_dataset_upload@v2` | Upload image+predictions to a Roboflow project |
| Slack Notification | `roboflow_core/slack_notification@v1` | Send alert to Slack channel |
| JSON Parser | `roboflow_core/json_parser@v1` | Parse raw JSON string into structured data |

## Block Configuration

Key parameters on model blocks:

| Parameter | What it does |
|-----------|-------------|
| `class_filter` | Restrict returned classes |
| `confidence` | Min confidence threshold |
| `iou_threshold` | NMS overlap threshold |
| `max_detections` | Cap on returned predictions |

## How Blocks Connect

No explicit edges. Connections are selector strings in step input properties:
- `$inputs.{name}` -- workflow input
- `$steps.{step_name}.{output}` -- step output
- `$steps.{step_name}.*` -- all outputs (used in workflow outputs)

Step names: derive from block type, strip `roboflow_core/` and `@vX`, lowercase with underscores.

## Authoring & Deployment

### Two ways to author reusable Workflows

Choose the authoring path from the user's request and existing session context. Save reusable Workflows on the platform, retaining the document ID for updates and the URL slug for execution. Inline specifications also let you test a draft without publishing it.

#### Mode A: Agent-driven (MCP, in-session)

**Use when:** the user asks the agent to build or edit a Workflow and MCP tools can complete the task.

**How:** call `agent_chat` for natural-language builds and edits, including simple goals such as "detect cups". Pass the user's goal, model choices and the existing Workflow ID when editing. The Roboflow in-app agent uses its shared build/edit tools and validates before saving. Retain `conversation_id` for clarifications and follow-ups; poll a returned `run_id` with `agent_chat_result` rather than resending the request.

Use the returned Workflow ID and exact `specification`. Edits are drafts; previewing them does not require publication. If no Workflow is returned, relay the agent's question or failure instead of inventing a graph or claiming success. Reserve raw create/update tools for explicit definitions supplied by the user or an existing integration, validating those definitions first.

Publish with `agent_workflow_publish` only when the user has authorized making an edit live. Report separately whether the Workflow was saved, tested and published.

#### Mode B: Platform-driven (Roboflow app + in-app agent)

**Use when:** the user wants visual interaction or the client cannot complete the task. Complexity alone is a reason to use `agent_chat`, not to require a manual handoff.

**How:** explain what needs visual review or what the client could not complete, then send the returned `app_url` for an existing Workflow. For a new Workflow, use `roboflow-product-navigation` to find the builder link. The user can build or edit manually or with the in-app agent, test in the preview, and share the Workflow URL for subsequent execution. Testing a draft does not require publishing.

### Editing branched Workflows through MCP

When editing an existing Workflow definition directly, call `workflows_get` with
`draft=true` and keep its `workflow.branchSave` receipt with the snapshot used for
the edit. For a specific named branch, use the Workflow document ID with
`workflow_branches_list`, then use `workflow_branch_get` for its snapshot and receipt.
Pass that exact receipt as `branch_save` to `workflows_update` or
`workflow_versions_save`. On a head conflict, read the draft again and reconcile
the change before retrying; do not silently overwrite another edit. Preview a named branch with
`workflow_branch_merge_preview` before calling
`workflow_branch_merge(workflow_id=..., branch_id=..., expected_head_version_id=...,
expected_main_head_version_id=..., message=...)`. Pass the branch and Main heads
from that same preview. Use the optional `message` to describe the merge in the
user's words. The API trims it, treats a blank message as absent, and rejects a
message over 2000 characters. Its first line (up to 120 characters) titles the
merged Main version; without a message, the branch name is used.

If either head changes, preview again and reconcile before retrying. A merge
conflict leaves Main unchanged. If the preview reports `status="nothing_to_merge"`, stop the
normal merge even if `changes.merge` lists canvas layout changes: a normal merge
would return `NOTHING_TO_MERGE`, and layout-only edits stay on the branch rather
than changing Main. If the user explicitly wants Main replaced with the branch's
complete document, including its layout, use `overwrite_main=true` with the
previewed heads; this can also discard Main's other changes. Merging changes Main
but does not publish. A receipt for Main already saves Main.

### Publishing with checks or manual approval

A saved draft is not a published version. If `workflows_update` or an agent publish
is refused because deploy gates are configured, use the Workflow document ID:

1. Read `workflow_deploy_gates_list`. Reuse the user's selected saved version;
   save a new definition with `workflow_versions_save` only when needed, keeping
   the returned `version.id`.
2. For Eval gates, call `workflow_version_deploy_gates_run` only when the user has
   authorized its metered execution. Reuse each operation's returned
   `idempotencyKey` only to retry that same save or check start after a lost response.
3. For manual approval, read `workflow_version_approval_get` and have an eligible
   person decide in the Roboflow app. A manual-only gate needs no Eval run.
4. Poll `workflow_version_deploy_gates_get`; stop and report a failed gate. A pending
   check is not a pass. Publish
   with `workflow_version_deploy` only when `publishable` is true and publishing is
   authorized. Do not remove gates to get around a failed check or missing approval.

The tools enforce the caller's scopes and platform permissions. For exact gate
configuration and permission requirements, read `workflow_deploy_gates_openapi_get`.
Publishing can stage Workflow pins on production devices for another approval;
check each device's `devices_get_config.configProposal` before saying it changed
live configuration. See [devices](./devices.md).

When reporting whether a Workflow improved across Workflow Eval Runs, use
`workflow_evals_runs_list(eval_id, limit?, cursor?)` to read the saved Run summaries.
Matching non-null `datasetSnapshotFingerprint` values establish the same Cases and ground
truth; matching non-null `compiledSpecFingerprint` values establish the same checks.
Require both matches before comparing scores, and check that the scored Case selection
and runtime conditions are comparable. Null fingerprints do not establish comparability,
including when both Runs have null values. Present incomparable results separately.

### Diagnosing an incomplete Eval Run

Before retrying an Eval Run, read `workflow_evals_runs_get(eval_id, run_id)`, list
its Executions with `workflow_evals_executions_list(eval_id, run_id)`, and read each
affected one with `workflow_evals_executions_get(eval_id, run_id, execution_id)`.
In `summary.caseOutcomes`, `failed` and `failureReasons` describe runtime or
scoring failures. A completed Case with a failed quality Check is still
`completed`; review its result instead of retrying it. Report `skipped` and
`cancelled` separately. Run outcome counts are per Execution and Case, while
`summary.inputReadinessSkippedCases` counts distinct Cases excluded before
execution and is separate from `caseOutcomes.skipped`.

If `executionsWithoutCaseBreakdown` is nonzero, inspect those older Execution
summaries: the Run's reason and skip totals omit them. `failureReasons.unknown`
has no recognized stored reason; `browser_reported_*` comes from browser
capture, not a server diagnosis. Retry operational failures with
`workflow_evals_runs_retry_failed` only when the Run says `retry.allowed` and
has `retryableFailed` Cases; read the Run and Executions again afterward.

An Eval setup, preview, or Run start refused with 403 and
`error.details.reason='model_unavailable'` saved or ran nothing. Read
`error.details.models` for affected steps, provider, model, reason, and offered
`recovery` codes; `omittedModelCount` signals more affected steps. Follow the
offered remedy: use or add a provider key, choose an available model, or
upgrade only if `upgrade_plan` is offered. Ask before changing the user's model
choice. Do not retry the same request unchanged. Credit and billing refusals
are separate from model access.

### Running a saved workflow

Whichever mode authored it, these calls run the latest **published** version. They do not execute unpublished `agent_chat` edits:

- **MCP:** `workflows_run` with `workflow_id` (and optional `parameters`). The workspace comes from the OAuth or API-key connection; there is no separate workspace argument.
- **SDK:** `client.run_workflow(workspace_name=..., workflow_id=..., images=..., parameters=...)`.

**`workflow_id` is the workflow URL slug, not the document ID.** `workflows_create` / `workflows_get` return both — only the slug is recognised at run time. Find it in the `url` field of those responses, or in the browser address bar at `https://app.roboflow.com/<workspace-slug>/workflows/<workflow-slug>`.

**`workspace_name` (SDK only)** is your workspace URL slug — the path segment immediately after `app.roboflow.com/` when you're signed into the dashboard. If you only have an API key and need the slug programmatically, see [Finding your workspace slug](#finding-your-workspace-slug) below.

### Test an Eval on existing outputs

Use `workflow_evals_test(spec, cases, binding_set?)` to score a draft or saved Eval Spec
on 1–25 examples before saving it or starting a paid Eval Run. Each Case has
`groundTruth` from the user or an approved Eval Case and `output` already obtained
from `workflows_run`, `workflow_specs_run`, or `models_infer`. Pass the full Workflow
response, its `outputs` list, or the model result unchanged. Never turn a model's
prediction into ground truth. An empty detection list is a deliberate negative
example; a missing ground-truth field skips the example. Include `latencyMs` only
when measured.

If the Spec declares outputs, pass a `binding_set` that maps those output IDs to
paths in the supplied result; a saved Eval's BindingSet works unchanged. For example,
`{"outputs":{"detections":{"value":{"kind":"path","path":"$[0].predictions"}}}}`
binds a detection output to its predictions list. Scoring saves nothing and runs
no inference. Obtaining a new output can use credits. Inspect outcomes per example
and check; `unevaluable` is a binding or input problem, not a low score. Use the
reported path, `availableFields`, and `suggestedPath` to repair it with
`workflow_evals_bindings_suggest` and `workflow_evals_bindings_validate`, then test
again before a paid Run. This quick check does not replace a Run over the full suite.

### Finding your workspace slug

If you only have an API key — no dashboard access in front of you — hit the root REST endpoint to resolve the workspace it belongs to:

```bash
curl -s "https://api.roboflow.com/?api_key=YOUR_API_KEY"
```

The response includes a `workspace` field whose `url` (slug) is what you pass as `workspace_name` in the SDK and what appears in `app.roboflow.com/<workspace-slug>/...`. Useful for: SDK scripts started from just a key, verifying which workspace a key belongs to, and CI environments where no human ever opens the dashboard.

### Inline specs: draft tests and one-off runs

`workflow_specs_run` (MCP) and `client.run_workflow(specification=...)` (SDK) execute an inline specification without saving or publishing that definition. Use this to test the draft returned by `agent_chat`, for an authorized one-off, or for programmatic generation where saving is impractical. **Validate first** with `workflow_specs_validate`. Execution can still incur inference costs and run any side-effecting blocks in the specification; testing must stay within the user's authorization. For a reusable published Workflow, call `workflows_run` by URL slug.

### Preview images and videos

For requests such as "try this Workflow on my local video" or "show what this project's endpoint finds," prefer the interactive preview web app over SDK code or a WebRTC session:

| Target | Tool | Target argument |
|---|---|---|
| Saved Workflow | `workflows_preview` | `workflow_id` |
| Project endpoint | `project_deployment_preview` | `project_id` |

`workflows_preview` resolves the latest saved draft when one exists, otherwise the published configuration. It does not take an arbitrary inline specification or a named branch/version selector. Each video job pins the resolved specification; rerunning resolves current saved state again. Do not publish a draft just to preview it. For an explicitly requested trained model/version that differs from the project endpoint, use a standalone saved Workflow with that model and a visualization output; do not change the endpoint.

- Supply exactly one Asset Library image `source_id` or video `video_id`. Find existing media with `images_workspace_search` (`media_types: ["video"]` for videos). A preview call does not upload a local file.
- For local or attached media, follow [data management](../roboflow-data-management/SKILL.md) to import only the selected file. An inference preview needs a workspace asset, not a new annotation project: `media_upload` plus `media_upload_finalize` can resolve an image `sourceId`, and `video_upload` can resolve a raw MP4/MOV without project association. The client must transfer bytes using the returned URL and required headers, then poll video ingestion until `uploaded` or `failed`. Use the final `videoId`, which can change after deduplication. Use project upload tools when project membership is also intended. If the client cannot transfer the file, use the web uploader; never invent an attachment URL or file ID.
- Video previews run a clip of at most 60 seconds (`trim_start_ms`, `trim_duration_ms`). The app handles video job polling, cancellation, and playback. A Workflow preview requires exactly one image input, and video playback needs an image output; relay a platform refusal instead of claiming it ran. A clip preview does not complete a request for a full video or a batch; use `roboflow-batch-processing` for offline bulk processing when that is the requested outcome.
- Read the tool's preview guidance before execution: `skill://roboflow-apps/workflow-preview/SKILL.md` or `skill://roboflow-apps/model-preview/SKILL.md`. Preview runs spend credits. Workflow sinks run by default; use `disable_sinks` when the user wants a preview without external actions. Do not change a project's saved endpoint model merely to preview it; the project preview can create its base endpoint if it has never had one.
- Check the tools exposed by the current connection. If the relevant preview tool is unavailable, or the client cannot display the app, use the appropriate Roboflow UI link from `roboflow-product-navigation`. Do not treat a missing preview tool or the image-only `workflows_run` API as a reason to start WebRTC. Use the SDK when the user asks for integration code, and WebRTC for requested streaming integration code or explicit file replay.

### Managed Cloud Streams

When a user wants an ongoing camera deployment, first resolve the selected
source and processing location. For an existing edge feed, inspect it with
`devices_list` and `devices_streams_list` as needed and follow [device guidance](./devices.md);
do not infer a cloud source from an RTSP URL. If edge and cloud remain plausible,
ask which destination the user means before starting a deployment. For a cloud
source, check that the Cloud Stream tools are available. Use
`cloud_streams_sources_list` for an own camera or
`cloud_streams_shared_sources_list` for an accessible shared source, and use
`cloud_streams_jobs_list` or `cloud_streams_job_get` to inspect jobs. Cloud Stream preview and source
recording require a cloud source; an edge feed's absence from this list does not
mean the device feed is disconnected. Shared sources can run a saved Workflow
through a separate API-key tool, but cannot be recorded or run a direct model
job. If a source or job list fails, lacks its `sources` or `jobs` array, or
does not identify the selected entry, retry or report identity or job state
as unknown; an unusable read is not an empty list. If no usable cloud source
remains, explain the restriction and offer supported camera setup only if wanted.

To add a camera that Roboflow pulls from an address or connected provider, check
`video_pull_capabilities` for supported URL schemes and providers. Use
`video_pull_create(name, provider={connectionId, cameraId, resolution?})` for a
provider camera; omit `accept_terms`. For a URL camera, supply `url` and
`accept_terms=true` after the user confirms they may connect it. Supply either
`provider` or `url`, never both; provider cameras do not take URL credentials.
Reuse an `idempotency_key` only for the same create request, and poll
`video_pull_get(source_id)` for the connection test. Keep camera URLs and
credentials out of chat when possible.

For a time-windowed deployment, follow the scheduled-processing procedure below
before creating any job, including a replacement. With authorization for the
paid run and any Workflow side effects, use
`cloud_streams_job_create(source_id, idempotency_key, workflow_url=...)` with the
published Workflow URL slug (its `url` field), or pass an inline
`workflow_specification`. For a trained workspace model, pass `model_id` instead
(`project_url/version` or `workspace_url/model_url`). Supply exactly one of
`workflow_url`, `workflow_specification`, and `model_id`. Use a stable
`idempotency_key` of 8–128 characters from letters, digits, `.`, `_`, `:` and
`-` for the same request. Use `cloud_streams_job_cancel` to stop a job, then poll
its status. With `replace_deployments` omitted or false, the new job runs beside
existing jobs; when true, identify the camera's current deployments and explain
that they will be stopped after the new job starts. With `recovery_policy`
omitted, entitled live cameras usually default to persistent recovery, while
files, temporary sessions, folder-scoped keys or workspaces without recovery
can produce a finite job. Inspect the returned job's `recoveryPolicy` and
`state` before promising persistence or scheduling it. After an uncertain create
response or missing `job.id`, inspect `cloud_streams_jobs_list()` for the job and retry only the
same request with its original idempotency key if needed; do not make a second
job with a new key.

Use the selected own `sources[].id` as `source_id` for
`cloud_streams_job_create`; a shared source's ID comes from
`cloud_streams_shared_sources_list` and uses `cloud_streams_shared_job_create`
with a saved Workflow URL. The create response contains
`job.id`; use that ID with `cloud_streams_job_get(job_id)` and in a source-page
`?job={encodedJobId}` link. This selects an existing job. A source-page
`?run=1&runModel={encodedModelId}` link only opens model setup; it does not
start or save a job. URL-encode each ID. A signed-in user must be able to manage
the source, and the model must appear in the loaded picker for that link to
preselect it; the page will not overwrite an existing selection.

With `model_id`, the platform checks access to the model's project and generates
a Workflow for this job; it does not save an editable Workflow. Omitted
`include_default_visualizations` defaults to true and
draws task-appropriate predictions when a visualization is available. Pass
`include_default_visualizations=false` with `model_id` for JSON results only:
the job has no drawn video output (`imageOutput` is null). Some model task types
such as oriented detection and text-image pairs have no default visualization;
they can return predictions without annotated video. Inspect the returned
`job.imageOutput` and top-level `warnings` before promising annotated video;
`imageOutput=null` means results only. Do not pass `image_output` with `model_id`, since the generated
Workflow chooses the output. A folder-scoped API key can use only models whose
projects are in its granted folders. If the user needs to edit or reuse the
pipeline, save an editable Workflow and deploy it by `workflow_url`. For an
existing model stream, the stream page's **Save as Workflow** creates a copy
without changing the running job. Before recommending that action, check that
the actor is a signed-in member with `manage_workflows`, access to the stream
and model project, and permission to use the generated blocks in this workspace.
An unsupported task, absent runnable Workflow block, missing SAM 3 class names,
or workspace-disabled generated block is a deterministic refusal before a job
starts. Explain the reason and offer a permitted model or saved Workflow; do not
retry the same request unchanged. A transient failure instead needs a fresh
status check before retrying with the same idempotency key.

The web stream model picker suggests finished workspace models attached to
projects the signed-in member can access. It excludes unsupported task types,
hidden model versions, and NAS parent version records. For each NAS group it
also hides baseline children, even if starred or highest scoring. It shows the
stored recommended child only if non-baseline, plus non-baseline children
favorited by this member; otherwise it shows the first non-baseline child. A
baseline-only group offers none. Suggestions sort by most recent stream use,
then creation time, then name; order and picker presence do not establish model
quality. A readable, runnable hidden NAS child may still work with an explicit
`model_id` through MCP, even though the web picker will not preselect it. For a
quality choice, use child metrics and measured latency from [NAS results](../roboflow-training-and-evaluation/nas-results.md).
Call a child hardware-recommended only when the run exposes the matching
`recommendedByHardware` entry; if absent, say the mapping is unavailable and
discuss measured accuracy/latency tradeoffs. If model loading fails, ask the
member to reload models; saved Workflows may still be selectable if their
catalog loaded. This does not establish that no eligible model exists. An empty or
failed picker does not prove that no target can run: check a known explicit
readable model ID with `models_get(model_id)` or a paginated
`models_list(project_id, group?, version_number?)`, then check its task and
generated-block support; use the exact returned model URL or child `modelId`
in the connected workspace. The platform's start refusal is authoritative.
Only offer a saved Workflow in the web picker after `/query/workflow/list`
succeeds for a signed-in member with `manage_workflows` and returns an
accessible active non-base choice. A failed catalog read is not an empty
catalog. For an MCP launch, page `workflows_list(limit, offset)` and inspect
the selected candidate with `workflows_get(workflow_id)`; verify source write
access, Workflow read access, its published `url` and usable saved
configuration before starting it. If neither target is verified,
report that no runnable target has been verified, without claiming none exists.
Offer model setup or training only if the user wants to create a new target.

For automatic GPU sizing, set `auto_size=true` and omit `processor_size` and
`tier='cpu'`. The server estimates GPU memory from the Workflow tree and can
grow a sized job after a GPU memory error. A folder-scoped API key cannot use
`auto_size=true`; use manual sizing with `auto_size` omitted or false. Omitted
or false also keeps manual sizing for other keys. If the job reports
`sizeNote: "unsized_cell"`, that cell has no size catalog and cannot resize
the job automatically.

An own-workspace cloud camera can start a persistent job with OAuth or an API key, subject to its permissions. Shared-source starts require an API-key connection and `cloud_streams_shared_job_create` with a saved Workflow; they do not accept `model_id` or an inline specification. Its omitted `recovery_policy` defaults to `always`; inspect the returned job before scheduling. Do not ask users to paste a key into chat. For a temporary cloud camera test, use `streams_connect` and `streams_preview` instead of leaving a persistent deployment running.

For scheduled processing, prepare the requested schedule and confirm that
`cloud_streams_job_schedule_set` is available before creating a job. Prefer
setting the schedule on an existing authorized job for the selected source,
including a shared-source job in the connected workspace. Use
`cloud_streams_jobs_list()` to find `jobs[].id`, then `cloud_streams_job_get(job_id)`
for the selected job. Match `job.sourceId` to the selected own or shared source
ID, inspect its current `job.schedule`, and require `recoveryPolicy='always'`,
`desiredState='enabled'`, `cancelRequested=false`, and an active public `state`
(`queued`, `claimed`, `running`, `waiting` or `blocked`; backend queued variants
appear as `queued`). A one-run, cancelled or stopped job cannot be scheduled.
If no listed job qualifies, say no existing job is schedulable. If the list or selected
job read is refused, unanswered or lacks needed fields, retry or report unknown
eligibility rather than treating it as empty. Before setting or clearing an
existing schedule, identify the source, current and proposed windows, ongoing
charges and Workflow sink effects; obtain authorization for changing this
shared processing. `schedule=null` clears the windows and resumes continuous
processing, so use it only when that effect is authorized.

Creation cannot attach a schedule or pause initial processing. If no job
qualifies, explain that a new persistent job may process frames, incur charges
and execute Workflow sinks outside the requested windows until the schedule
attaches. Identify the source, selected Workflow or model, and other jobs that
`replace_deployments=true` would stop; obtain authorization for those effects
before creation. For an own camera, use `cloud_streams_job_create` with its
`source_id`, a stable `idempotency_key`, `recovery_policy='always'`, and exactly
one selected `workflow_url`, `workflow_specification` or `model_id`. A
folder-scoped API key cannot start a recovering job; report that refusal and
use an authorized member or workspace-wide key if available. For a shared
source, an API-key connection can use `cloud_streams_shared_job_create` with
the shared `source_id`, saved `workflow_url`, `idempotency_key` and
`recovery_policy='always'`; this tool has no model or inline-specification
option. The new job, execution credentials, charges and results belong to the
connected workspace. If creation is uncertain or lacks a usable `job.id`,
inspect `cloud_streams_jobs_list()` and retry only the same request with its
original key if needed; never create a second job with a new key.

Take `job.id` from the confirmed create or matching list result, verify it is
still eligible, then call `cloud_streams_job_schedule_set(job_id, schedule)`
promptly. Read `cloud_streams_job_get(job_id)` afterward to verify the attached
schedule and current state. After a failed or uncertain schedule-set response,
read the job before cleanup: the schedule may be saved despite the lost answer.
Keep a newly created job when the requested schedule is confirmed. If the
requested attachment is confirmed absent on that new job, cancel it and poll
`cloud_streams_job_get(job_id)` until stopped. If the read remains unanswered
or cannot establish whether the schedule attached, report the schedule and
processing state as unresolved; do not cancel based on that uncertainty. Report
incomplete cleanup if stopping cannot be verified. Never cancel an existing job
as cleanup for an uncertain schedule change, or cancel a confirmed scheduled
new job just because the write response was lost.

A schedule has an IANA `timezone` and 1–14 weekly `windows`, each with `days` (Sunday = 0
through Saturday = 6), `start`, and `end` in 24-hour `HH:mm` format. For example,
`{"timezone":"America/Chicago","windows":[{"days":[1,2,3,4,5],"start":"08:00","end":"18:00"}]}`
processes on weekdays. An end at or before its start falls on the next day;
`00:00` to `00:00` covers the whole day. Pass `schedule=null` to the same tool
to clear it only when continuous processing is authorized. Use
`cloud_streams_job_get(job_id)` to inspect the job: outside its
windows it is `waiting` with `waitingReason='schedule'`, without a processor or
processing charges. It resumes at the next window, and a Restart keeps its
schedule.


To save a camera's own footage to the workspace Asset Library, use the source recording tools when available. This captures raw video without a Workflow job. Choose an own camera from `cloud_streams_sources_list()` using its returned `sources[].id`; a failed list, missing `sources` array or ambiguous ID does not prove no camera exists. Call `cloud_stream_recordings_list(source_id)` and inspect `available`, `unavailableReason` and the `recordings` array. An unanswered first read, missing boolean `available`, absent `unavailableReason` or unusable `recordings` array leaves availability or concurrency unknown: retry or report uncertainty before starting or offering setup. If list is refused or `available=false`, explain the access restriction or specific `unavailableReason` and do not start. Connector cameras with a serving connector, URL cameras whose connection test passed, and RTMP/DJI sources in a recording-enabled cell may qualify. Uploaded files, temporary browser cameras, shared cameras and sources without a recorder cannot be recorded. If no owned recordable camera qualifies, report the restriction and offer supported camera setup only if wanted. List availability excludes concurrent limits. API keys need workspace-wide access; start and cancel require `video-inference-job:create` plus `image:create`, while list and get require `video-inference-job:read`. List and get retain non-idempotent destructive annotations: either may expire a recording, remove staged video or queue a missing or failed save task. Before asking to record, identify the selected source and duration and explain that starting creates a workspace Asset Library video and uses a camera recording lease and shared recording capacity.

Call `cloud_stream_recording_start(source_id, duration_seconds)` for a whole number of seconds from 1 through 900. Only one unfinished recording can run for a source and two for a workspace. Start has no idempotency key: after a timeout, uncertain response or missing `recording.id`, list that source and reconcile recent recording IDs and states before trying again. A bounded or unanswered list may leave the start unresolved; do not repeat it then. A `recording_in_progress` refusal calls for inspecting that source's recordings; for `recording_limit`, inspect recordings on other owned cameras too. Use the `recording.id` returned by start or a matching list entry as `recording_id` in `cloud_stream_recording_get(source_id, recording_id)` to poll through `queued`, `starting`, `recording` and `saving` until `completed`, `failed` or `cancelled`; camera startup and file saving add time after the requested duration. If get fails or lacks `recording.state`, retry or report the last known state as unconfirmed. Report `recording.failureReason` on failure and `recording.result.truncated` if the file ended early. `cloud_stream_recording_cancel(source_id, recording_id)` discards unfinished footage; a finished or already-saving recording is returned unchanged.

On `completed`, `recording.result.videoAssetId` is the provisional Video ID handed to Asset Library ingestion; it is not proof of a usable video. If `recording.result` is missing, retry get or report ingestion as unverified. Use the returned `recording.result.filename` to verify ingestion with `images_workspace_search(query='filename:"<stem>"', media_types=["video"], fields=["id","filename"])` when the extension-free stem contains only letters, digits, periods, underscores or hyphens. Match the distinctive stem in the returned filename (the library may render `.mp4` as `-mp4`). Follow any `continuationToken` in a targeted search before declaring no match. If no safe filename query is possible, paginate the video search with the same fields, passing each `continuationToken` as `continuation_token` until none remains; stop and report incomplete verification if a token repeats or a page fails. The unfiltered first page defaults to only 50 results and cannot prove absence. If a response lacks a usable `results` list or the identifying fields, treat it as unresolved. Match by the returned filename or provisional `videoAssetId` when possible; if deduplication changed the ID and no filename can identify it, report that the recording cannot be verified rather than choosing the newest video. If a search has no match, ingestion may still be pending: retry later or report that it is unverified, not permanently failed. `images_workspace_search` requires `image:read`. If the caller lacks it or search fails, state that ingestion cannot be verified through MCP; ask a member with Asset Library access to check, or report the uncertainty. Screening can delay availability and deduplication can change the final video ID, so use the ID from the verified search result for downstream preview or analysis. After ingestion is verified and with Asset Library access (`search_workspace_images` in the web app), navigate to `/{workspace}/asset-library?mediaType=video`; when available, add safely URL-encoded `queryText=filename:"<stem>"` together with `startingIndex=0` and `browseQuery=true` (the source page link uses those parameters). The source page may show its Asset Library link even after search failure, an unreadable count, ten minutes, or no searchable filename. Its presence does not verify ingestion. If MCP search cannot answer, ask a member with access to verify the video in the app; do not open the direct video-filtered link or promise playback until the video is found. See [data management](../roboflow-data-management/uploading-data.md#recording-a-cloud-camera) for project import.

To switch a camera to a new Workflow, set `replace_deployments=true` only when the
user explicitly wants to replace its other deployments. The new job is created
first; older deployments on the camera are then stopped and may briefly run and
bill alongside it. The job does not inherit the previous job's inputs. Check the
replacement result's `replacedJobIds`, `stillRunningJobIds`,
`otherDeploymentJobIds` and `replacementIncomplete`, then poll affected jobs.
Retrying the same request with its original idempotency key can complete an
interrupted replacement; do not reuse that key for a changed request.

### Deploy

| Method | How |
|--------|-----|
| **Serverless API** | `workflows_run` MCP tool or `client.run_workflow()` SDK |
| **Dedicated** | Point at `<name>.roboflow.cloud` endpoint |
| **Self-hosted** | `inference server start`, use `api_url="http://localhost:9001"` |
| **Interactive image/video preview** | `workflows_preview` or `project_deployment_preview`; see "Preview images and videos" above. |
| **Managed Cloud Streams** | `cloud_streams_sources_list` and `cloud_streams_job_create` for an ongoing workspace camera deployment; see "Managed Cloud Streams" above. |
| **Interactive live camera preview** | `streams_connect`, then `streams_preview` on the same session; read `skill://roboflow-apps/stream-preview/SKILL.md`. |
| **Streaming integration code or explicit file replay** | WebRTC via `inference_sdk.webrtc` on serverless GPU or a local server; `InferencePipeline` is the in-process alternative. |

### SDK Code

```python
import base64
from pathlib import Path
from inference_sdk import InferenceHTTPClient

client = InferenceHTTPClient(
    api_url="https://serverless.roboflow.com",
    api_key="API_KEY",
)

result = client.run_workflow(
    workspace_name="my-workspace",          # URL slug; resolve from an API key alone via `curl https://api.roboflow.com/?api_key=...` (see "Finding your workspace slug")
    workflow_id="my-workflow",               # workflow URL slug, NOT the document id
    images={"image": "path/to/image.jpg"},   # local path, base64, or https:// URL — http:// is rejected
    parameters={                             # see "Runtime parameters" below
        "classes": ["cat", "dog"],
        "confidence": 0.35,
    },
)

# `result` is a list with one entry per input image. Each entry is a dict
# keyed by the workflow's output names — whatever the author declared via
# `JsonField` in the spec. Don't hard-code names; read `output.keys()`.
output = result[0]

# Image-shaped outputs come back as base64-encoded blobs and can be hundreds
# of KB each. Decode and write to disk rather than carrying them in memory
# or through agent context.
for name, value in output.items():
    if isinstance(value, dict) and value.get("type") == "base64":
        Path(f"{name}.jpg").write_bytes(base64.b64decode(value["value"]))
```

**Runtime parameters.** The `parameters` dict at run time must match the `WorkflowParameter` declarations inside the workflow spec — same names, same types, and (for selectors) kinds the consuming block accepts. Anything not declared in the spec is ignored; a wrong type fails at runtime. If you didn't author the workflow, fetch its definition with `workflows_get` and read the `inputs` block to see what parameters it exposes.

**Image input constraint.** URL inputs must be `https://` — plain `http://` is rejected with a `RuntimeInputError`. Local paths and base64 strings work without that restriction.

### Video Stream (Webcam / RTSP) — WebRTC

For requested streaming integration code (webcam, RTSP, or a file explicitly replayed as a live stream), use the **WebRTC API** in `inference_sdk.webrtc`. It opens a peer connection to either the serverless GPU fleet or a local `inference server`, streams frames up, and returns annotated frames + workflow data over the data channel.

> **Choose by intent:** live camera viewing/testing belongs in `streams_connect` and `streams_preview`; recorded clips belong in the image/video preview apps above. Use this section for integration code or explicit file replay. `workflows_run` accepts images. For a requested live-stream integration, **WebRTC (Variants A or B below) is the default** because it isolates the heavy CV/model dependencies inside an inference server. `InferencePipeline` (Variant C) is the alternative for in-process Python embedding.

> **For streaming code, use the deployment choice already established with the user; otherwise ask which variant they want.** There are three: **(A)** serverless WebRTC, **(B)** local-server WebRTC, **(C)** in-process `InferencePipeline`. Surface a brief 1-line summary of each from the comparison table below — don't silently pick one. Variants A and B differ only in `api_url` and a few `StreamConfig` fields; Variant C is structurally different (in-process Python, no network).

> **Tell the user: first run is slower than subsequent runs** for any of these — there's a model load / warmup step before the first frame is processed. Subsequent runs reuse cached state. Useful to mention so they don't think the script is hung when nothing happens for a few seconds.

#### Variant A — Serverless GPU (hosted)

Best for: zero infra setup, bursty/occasional use, getting started.

```python
import cv2
from inference_sdk import InferenceHTTPClient
from inference_sdk.webrtc import WebcamSource, StreamConfig, VideoMetadata

client = InferenceHTTPClient.init(
    api_url="https://serverless.roboflow.com",
    api_key="YOUR_API_KEY",
)

source = WebcamSource(resolution=(1280, 720))  # or RTSPSource / FileSource

config = StreamConfig(
    stream_output=["annotated_image"],          # frames returned to client
    data_output=["active_count", "new_instances", "event_log", "complete_events"],  # workflow outputs over datachannel
    processing_timeout=3600,                    # seconds; session ends after this
    requested_plan="webrtc-gpu-medium",         # webrtc-gpu-small | webrtc-gpu-medium | webrtc-gpu-large
    requested_region="us",                      # us | eu | ap
)

session = client.webrtc.stream(
    source=source,
    workflow="my-workflow-id",
    workspace="my-workspace",
    image_input="image",                        # name of the image input on the workflow
    config=config,
)

@session.on_frame
def show_frame(frame, metadata: VideoMetadata):
    cv2.imshow("Workflow Output", frame)
    if cv2.waitKey(1) & 0xFF == ord("q"):
        session.close()

@session.on_data()
def on_data(data: dict, metadata: VideoMetadata):
    print(f"Frame {metadata.frame_id}: {data}")

session.run()  # blocks until the session closes
```

Pick `data_output` to match the **workflow output names** the user's workflow exposes (e.g. counts, event logs, tracking ids). Look these up via `workflows_get` if unsure.

#### Variant B — Local inference server

Best for: predictable latency on local GPU/CPU.

Prereqs — start the inference server first:

```bash
pip install inference-cli
inference server start     # serves inference server on http://localhost:9001
```

Then the same script with two changes: `api_url` points at localhost, and `StreamConfig` drops `requested_plan` / `requested_region` (those are serverless-only).

```python
import cv2
from inference_sdk import InferenceHTTPClient
from inference_sdk.webrtc import WebcamSource, StreamConfig, VideoMetadata

client = InferenceHTTPClient.init(
    api_url="http://localhost:9001",
    api_key="YOUR_API_KEY",
)

source = WebcamSource(resolution=(1280, 720))

config = StreamConfig(
    stream_output=["annotated_image"],
    data_output=["active_count", "new_instances", "event_log", "complete_events"],
    processing_timeout=3600,
)

session = client.webrtc.stream(
    source=source,
    workflow="my-workflow-id",
    workspace="my-workspace",
    image_input="image",
    config=config,
)

@session.on_frame
def show_frame(frame, metadata: VideoMetadata):
    cv2.imshow("Workflow Output", frame)
    if cv2.waitKey(1) & 0xFF == ord("q"):
        session.close()

@session.on_data()
def on_data(data: dict, metadata: VideoMetadata):
    print(f"Frame {metadata.frame_id}: {data}")

session.run()
```

#### Variant C — `InferencePipeline` (in-process Python)

Best for: embedding the workflow loop directly in your own Python application, single-host setups where standing up a separate inference server (Variant B) is overkill, or environments where you can't expose an HTTP/WebRTC port. The pipeline runs **in-process** — predictions are delivered to a callback in your script, not over a network channel.

Trade-off: requires installing the full `inference` Python package locally, which pulls in heavy CV/model dependencies (torch, opencv, onnxruntime, model files, etc.). On GPU especially, this is the most fragile install of the three options. If you can run the inference server (Variant B), prefer that — same model deps, but isolated. Reach for `InferencePipeline` only when in-process execution is a hard requirement and the user has confirmed they're OK installing the `inference` package locally.

**Setup — prefer `uv` for the venv, and pin Python to 3.12:**

```bash
# Preferred: uv is much faster and keeps deps in an isolated venv.
# Pin Python to 3.12 — newer versions (3.13+) often lack onnxruntime wheels,
# so `uv pip install inference` will fail on a default-Python (3.13+) venv.
uv venv --python 3.12
uv pip install inference                  # CPU; or `inference-gpu` for CUDA

# Without uv, fall back to stdlib venv (slower, but works):
# python3.12 -m venv .venv && .venv/bin/pip install inference
```

> **First run is slower than subsequent runs** — `inference` downloads model weights and warms up the ONNX runtime on first invocation. Tell the user this so they don't think the script is hung. Subsequent runs reuse cached weights.

```python
import cv2
from inference import InferencePipeline


def on_prediction(result, video_frame):
    # `result` is a dict of workflow outputs — pull whatever your workflow exposes.
    if (annotated := result.get("annotated_image")) is not None:
        cv2.imshow("Workflow Output", annotated.numpy_image)
        cv2.waitKey(1)
    if (count := result.get("active_count")) is not None:
        print(f"active_count = {count}")


pipeline = InferencePipeline.init_with_workflow(
    api_key="YOUR_API_KEY",
    workspace_name="my-workspace",
    workflow_id="my-workflow-id",
    video_reference=0,                # 0 = default webcam; can be RTSP URL or file path
    image_input_name="image",         # name of the workflow's image input (default "image")
    on_prediction=on_prediction,
)

pipeline.start()
pipeline.join()                       # blocks until video source ends or pipeline terminates
```

#### Choosing among the three

| | Serverless WebRTC (A) | Local WebRTC (B) | InferencePipeline (C) |
|---|---|---|---|
| Setup | None — just an API key | `pip install inference-cli && inference server start` | `pip install inference` (heavy deps: torch, opencv, …) |
| Cost | Per-minute credits (plan-tiered) | Metered credits + your hardware | Metered credits + your hardware |
| Latency | Network + GPU; depends on `requested_region` | Local — usually lowest | Local — equivalent to Variant B |
| GPU | `webrtc-gpu-small/medium/large` | Whatever you have (CPU works for light models) | Whatever you have |
| Process model | Separate session, frames over WebRTC | Separate server, frames over WebRTC | In-process: workflow runs in your Python script |
| Best for | Demos, bursty workloads, no local GPU | Edge, on-prem, sustained workloads | Single-host scripts, embedding in your own Python app, no HTTP/WebRTC port available |
| First run | Slower than subsequent — session handshake + model load on the assigned worker | Slower than subsequent — Docker image pull (if cold) and model load on first call | Slower than subsequent — model download + ONNX warmup |

**How to present this to the user:** when the streaming deployment choice is not already established, surface all three with a one-line summary of each (use the "Best for" row), then let the user pick; the right answer depends on whether they have Docker, want zero local install, or want the script to be self-contained.

## When to Use Workflows vs Direct Inference

**Recommend Workflows** for integration code, production apps, multi-step pipelines, video, post-processing, and active learning. Workflows compose model + logic + visualization in one call, benefit from server-side optimizations, and keep active learning and other blocks as a zero-friction addition without changing your API surface.
**Use `models_infer`** for quick checks or when the user explicitly prefers direct inference.

## MCP Tools

| Tool | Purpose |
|------|---------|
| `workflows_list` | List all workflows in the workspace |
| `workflows_get` | Get a workflow's definition |
| **`workflows_run`** | Run the published Workflow by `workflow_id` (URL slug); workspace comes from the connection. Optional `parameters`. |
| `workflow_blocks_list` | List available block types (filterable by category) — inspect explicit definitions |
| `workflow_blocks_get_schema` | Full schema for a block (properties, required fields) — inspect explicit definitions |
| `workflow_specs_validate` | Validate an inline workflow spec without running it — validate user-supplied or programmatic definitions |
| `workflow_specs_run` | Test an unpublished draft or run an authorized one-off from an inline specification |
