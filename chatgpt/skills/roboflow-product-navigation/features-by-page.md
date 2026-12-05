# Roboflow: Feature Lookup by Intent

> **Source-of-truth note:** This page ships with the Roboflow plugin. If your client has the plugin loaded, prefer the local skill (`roboflow:roboflow-product-navigation`) over fetching `skill://roboflow/roboflow-product-navigation/features-by-page.md` via `ReadMcpResourceTool` — the MCP resources are a fallback for non-plugin clients and may lag the source repo.

"I want to do X" -> go here / use this tool.

Base URL: `https://app.roboflow.com`

## Upload Data

| Intent | Web URL | Alternatives |
|--------|---------|-------------|
| Upload images/videos from your computer (local files) | `/{ws}/{proj}/upload` | Python SDK: `project.upload(path)`. MCP: prefer `image_upload_files` with host-provided files (images, or MP4/MOV for video-only projects). Fallback: `image_upload` + client ZIP/PUT, or `video_upload` + raw video PUT. Poll `image_upload_status` for ZIPs, then `video_upload_status` for every returned video ID; inspect warnings for skipped media. |
| Import from S3/GCS/Azure | `/{ws}/{proj}/upload` -> Cloud Import tab | Python SDK with cloud URLs |
| Import images from cloud storage (S3 / GCS bucket mirror) | `/{ws}/settings/datasources` | MCP: `connect_cloud_storage`; see `skill://roboflow/roboflow-cloud-storage/SKILL.md` |
| Import from Universe | `/{ws}/{proj}/upload` -> Universe tab | MCP: `universe_search` then fork |
| Upload pre-annotated data | `/{ws}/{proj}/upload` (drag folder with annotations) | Python SDK: `project.upload(path)` auto-detects annotations, MCP: prefer `image_upload_files` with images and annotations (or one ZIP); use `image_upload` + client ZIP/PUT when the host does not supply the files in the `files` input |

## Annotate

| Intent | Web URL | Alternatives |
|--------|---------|-------------|
| Draw bounding boxes | `/{ws}/{proj}/annotate` | -- |
| Draw polygons/masks | `/{ws}/{proj}/annotate` (select polygon/mask tool) | -- |
| Annotate keypoints | `/{ws}/{proj}/annotate` (keypoint project) | -- |
| Use AI auto-label | `/{ws}/{proj}/annotate/batch/{batchId}/autoLabel` | MCP: `annotations_save` with model predictions |
| Use Label Assist (model-assisted) | `/{ws}/{proj}/annotate` -> toggle Label Assist | -- |
| Use Smart Polygon (SAM) | `/{ws}/{proj}/annotate` -> Smart Polygon tool | -- |
| Assign labeling to team | `/{ws}/{proj}/annotate/batch/{batchId}/createJob` | MCP: `annotation_jobs_create` |
| Review annotation batches | `/{ws}/{proj}/annotate` | MCP: `annotation_batches_list`, `annotation_batches_get` |
| Check annotator productivity | `/{ws}/settings/insights` | -- |

## Manage Dataset

| Intent | Web URL | Alternatives |
|--------|---------|-------------|
| Search images | `/{ws}/{proj}/images` -> search bar | MCP: `images_search` (semantic), `images_workspace_search` (RoboQL) |
| Filter by class/tag/split | `/{ws}/{proj}/images` -> filter panel | MCP: `images_workspace_search`, e.g. `project:<slug> split:valid` |
| Add tags to images | `/{ws}/{proj}/images` -> select images -> Tag | -- |
| Manage classes | `/{ws}/{proj}/settings` | -- |
| Delete images | `/{ws}/{proj}/images` -> select -> Delete | -- |
| Check class balance / dataset health | `/{ws}/{proj}/health` | MCP: `projects_health` |
| Merge projects | `/{ws}/merge` | -- |
| Make project public/private | `/{ws}/{proj}/sharing` | -- |

## Generate Dataset Version

| Intent | Web URL | Alternatives |
|--------|---------|-------------|
| Create version with preprocessing | `/{ws}/{proj}/generate` | MCP: `versions_generate` |
| Add augmentations | `/{ws}/{proj}/generate` -> Augmentation step | MCP: `versions_generate` (augmentation params) |
| Set train/test split | `/{ws}/{proj}/generate` -> first step | MCP: `versions_generate` |
| View version details | `/{ws}/{proj}/{version}` | MCP: `versions_get` |
| Export/download version | `/{ws}/{proj}/{version}/export` | MCP: `versions_export`, Python SDK: `version.download(format)` |

## Train Models

| Intent | Web URL | Alternatives |
|--------|---------|-------------|
| Train a model | `/{ws}/{proj}/train` | MCP: `trainings_create` |
| Choose model architecture | `/{ws}/{proj}/train` -> architecture step | MCP: `trainings_create` (model param) |
| Train from checkpoint | `/{ws}/{proj}/train` -> checkpoint step | MCP: `trainings_create` |
| Train specific version | `/{ws}/{proj}/{version}/train` | MCP: `trainings_create` |
| Check training status | `/{ws}/{proj}/{version}` (shows progress bar) | MCP: `trainings_get` with project, version, and `training_id`; use `trainings_list` to find the run |
| View training results (mAP, etc.) | `/{ws}/{proj}/{version}/train/results` | MCP: `models_get` |
| Compare evaluated models or Add Model from another version | `/{ws}/{proj}/models?version={versionId}` -> Compare | Compare needs `list_versions` and Model Evaluation access; Add Model also needs training access. The link selects a version, not a specific evaluation. MCP: `model_evals_compare`; see `skill://roboflow/roboflow-training-and-evaluation/model-diagnosis.md` |
| View one non-NAS evaluation (recommendations, per-class, confusion matrix, vector explorer) | `/{ws}/{proj}/models/{modelPath}?openModelEval={encodedPublicModelId}&modelEvalId={evaluationId}` | Prefer `model_evals_get(eval_id=evaluationId).app_url` when `app_url_kind=selected_evaluation` points to this Models drilldown. Otherwise use the exact public `modelId` for `openModelEval`: `{ws}/{modelSlug}` for a registered model or `{proj}/{version}` for a legacy version model. Use `{modelSlug}` or `{proj}/{version}` respectively for `modelPath`; preserve the selected evaluation ID. For a NAS child, Compare can select it only if a fresh comparison returns the requested `evaluationId` as its latest completed result and its row is eligible under the chosen metric. View Model opens `/{ws}/{proj}/nas-runs/{trainingVersionId}/model/{modelSlug}` with `trainingId` when known; obtain these from the child's model or training record, since the target version can differ. It does not pin a full evaluation. Read an excluded or older NAS result through MCP by `eval_id`. MCP: `model_evals_list` then `model_evals_get_*` |
| Cancel training | `/{ws}/{proj}/{version}` -> Cancel button | -- |
| Use Roboflow Instant (auto-train) | Triggers on batch approval | -- |

## Deploy & Inference

| Intent | Web URL | Alternatives |
|--------|---------|-------------|
| Get API snippet for model | `/{ws}/{proj}/deploy` | -- |
| Run inference on image | `/{ws}/{proj}/deploy` -> Try tab | MCP: `models_infer` |
| Set up dedicated deployment | `/{ws}/deployments?tab=dedicated` | API |
| View edge devices and their camera feeds | `/{ws}/deployment-manager/devices` | MCP: `devices_list`, then `devices_streams_list` for the selected device; Cloud Stream preview and recording require a separate cloud source. |
| Manage Cloud Streams or open an own camera | `/{ws}/deployments?tab=cloud-streaming`; known source: `/{ws}/cloud-streaming/streams/{encodedSourceId}` | MCP: `cloud_streams_sources_list` gives the own source ID. Resolve ambiguous edge versus cloud selection using recent intent and verified device state; absence from the cloud list does not disconnect an edge feed. Never send an edge feed to `streams_connect`. See [managed Cloud Streams](skill://roboflow/roboflow-inference/workflows.md#managed-cloud-streams). |
| Record an own cloud camera's raw video | `/{ws}/cloud-streaming/streams/{encodedSourceId}`; ingested result: `/{ws}/asset-library?mediaType=video` | MCP: `cloud_stream_recordings_list(source_id)`, inspect `available` and `unavailableReason`, then `cloud_stream_recording_start(source_id, duration_seconds)` and `cloud_stream_recording_get(source_id, recording_id)`. No Workflow job is made. An unanswered first list leaves availability unknown; retry or report it. Exclude uploads, temporary browser cameras, shared cameras and sources without recorders. For `recording_in_progress` or `recording_limit`, inspect existing recordings. After an uncertain start, list before another. List/get are annotated destructive and non-idempotent: they may expire recordings, remove staged video or queue a save task. `completed` precedes ingestion; verify library availability before promising playback. With library access, safely encode `queryText=filename:"<stem>"` from the returned filename when available, with `startingIndex=0` and `browseQuery=true`. See [recording guidance](skill://roboflow/roboflow-inference/workflows.md#managed-cloud-streams). |
| Run or edit a model directly on a cloud camera | `/{ws}/cloud-streaming/streams/{encodedSourceId}?run=1&runModel={encodedModelId}`; existing job: `?job={jobId}` | MCP: `cloud_streams_sources_list`, `models_list(project_id, ...)`, `cloud_streams_job_create(source_id, idempotency_key, model_id=..., include_default_visualizations=..., replace_deployments=...)`, then `cloud_streams_job_get(job_id)`. The setup link opens for a signed-in member with `manageSourceVideo` and preselects only when that model is in the loaded picker with no competing selection; URL-encode both IDs. A generated model Workflow is unsaved; JSON-only output has no drawn video. Inspect warnings and confirm paid ongoing work or replacement effects. **Save as Workflow** makes a separate copy only for a signed-in member with `manage_workflows`, source and model-project access, and an allowed block. See [model-stream guidance](skill://roboflow/roboflow-inference/workflows.md#managed-cloud-streams). |
| Schedule an own cloud-camera job | `/{ws}/cloud-streaming/streams/{encodedSourceId}?job={jobId}` | MCP: `cloud_streams_jobs_list` or `cloud_streams_job_get`, then `cloud_streams_job_schedule_set(job_id, schedule)` only for an active `recoveryPolicy='always'`, `desiredState='enabled'`, `cancelRequested=false` job. If none qualifies, say no existing job is schedulable; obtain authorization before creating a persistent job that can process before schedule attachment. On a lost attachment response, read the job first. Keep a confirmed schedule; otherwise cancel a newly created job, poll its stop state and report incomplete cleanup. See [scheduled processing](skill://roboflow/roboflow-inference/workflows.md#managed-cloud-streams). |
| Open an ingested cloud-camera recording | `/{ws}/asset-library?mediaType=video` | Requires Asset Library access (`search_workspace_images`). Narrow with safely encoded `queryText=filename:"<stem>"`, `startingIndex=0`, and `browseQuery=true` when the recording returned a safe filename. `result.videoAssetId` is a pending handoff ID; confirm ingestion by targeted filename search or complete pagination before using a final video ID. Without `image:read`, report that MCP search cannot verify it. |
| Batch processing | `/{ws}/deployments?tab=batch` | -- |
| Monitor Vision Events by use case, site or station | `/{ws}/vision-events` | Site/station boards appear when admins configure their metadata keys. Counts cover the workspace lookback; trends compare its recent and earlier halves. MCP event search: `vision_events_query` with a use case ID. The leaderboard route requires a Firebase web session. |
| Upload custom model weights | `/{ws}/{proj}/deploy` -> Upload | Python SDK: `version.deploy(model_type, path)` |

## Workflows

| Intent | Web URL | Alternatives |
|--------|---------|-------------|
| Create workflow | `/{ws}/workflows` -> Create | -- |
| Edit workflow (visual) | `/{ws}/workflows/{id}` | -- |
| Edit workflow JSON | `/{ws}/workflows/{id}` -> JSON tab | MCP: `workflow_specs_validate` |
| Test workflow | `/{ws}/workflows/{id}` -> Preview/Test | MCP: `workflows_run` (published version) |
| Deploy workflow | `/{ws}/workflows/{id}` -> Deploy | Inference SDK, REST API |
| List available blocks | `/{ws}/workflows/{id}` -> block palette | MCP resource: `roboflow://workflows/blocks` |

## Custom Apps

| Intent | Web URL | Alternatives |
|--------|---------|-------------|
| Find or view a published Custom App | `/{ws}/apps`; published app at `/{ws}/apps/run/{appId}` | `view_apps` grants published-app viewing. MCP: `apps_list`, `apps_read` when available; see `skill://roboflow/roboflow-custom-apps/SKILL.md` |
| Create or edit a Custom App draft | `/{ws}/apps` -> builder | `manage_apps` grants draft authoring. MCP: `apps_read_source`, `apps_read_contract`, `apps_create`, `apps_write_files` when available; see `skill://roboflow/roboflow-custom-apps/SKILL.md` |
| Prepare a private draft preview | `/{ws}/apps/preview/{appId}` | `manage_apps` grants draft previews. MCP: `apps_preview` when available; see `skill://roboflow/roboflow-custom-apps/SKILL.md` |
| Publish a Cloud App | `/{ws}/apps/preview/{appId}` -> Publish | Requires `publish_apps` and a matching ready preview; Agent and OAuth publish calls are disabled. See `skill://roboflow/roboflow-custom-apps/SKILL.md` |

## Universe (Pretrained Models & Datasets)

| Intent | Web URL | Alternatives |
|--------|---------|-------------|
| Search for datasets | `universe.roboflow.com` -> search | MCP: `universe_search` |
| Search for models | `universe.roboflow.com` -> search (filter: has model) | MCP: `universe_search` |
| Read an exact public project or version link | `universe.roboflow.com/{user}/{proj}` (optionally `/dataset/{version}` or `/model/{version}`) | MCP: `projects_get(project_id="{user}/{proj}")`; for a named version, `versions_get(project_id="{user}/{proj}", version_number={version})`. Report an unavailable exact link; do not substitute a search result. |
| Fork dataset to workspace | `universe.roboflow.com/{user}/{proj}` -> Fork | -- |
| Try a pretrained model | `universe.roboflow.com/{user}/{proj}/model` | MCP: `models_infer` with universe model ID |
| Download dataset | `universe.roboflow.com/{user}/{proj}` -> Download | Python SDK: `rf.universe(user, proj).version(v).download(fmt)` |

## Team & Workspace Management

For a new project, use `folders_list` to choose a visible destination and `projects_create(folder_id=...)` when needed. A scoped key with one root defaults there; several roots require an explicit folder. A 403 can mean denied folder or root placement; a 409 means an unusable folder. See `skill://roboflow/roboflow-data-management/project-folder-placement.md` for the full flow and annotation-group check.

| Intent | Web URL | Alternatives |
|--------|---------|-------------|
| Invite team member | `/{ws}/settings/members` -> Invite | -- |
| Change member role | `/{ws}/settings/members` -> click member | -- |
| Create project folders | `/{ws}` -> Folders section | MCP: `folders_list` lists visible folders; it does not create one |
| Set folder permissions | `/{ws}` -> Folder -> Settings | -- |
| View/change plan | `/{ws}/settings/plan` | -- |
| Check credit usage | `/{ws}/settings/usage` | -- |
| Purchase credits | `/{ws}/settings/plan` -> Buy Credits | -- |
| Update payment method | `/{ws}/settings/plan` -> Payment tab | -- |
| Get workspace API key | `/{ws}/settings/api` | -- |
| Get personal API key | `/settings/account` -> API Keys | -- |
| Configure SSO | `/{ws}/settings/plan` (Enterprise) | -- |
| View audit logs | `/{ws}/settings/audit-logs` (Enterprise) | -- |

For plans, credits, and cost estimation, see `skill://roboflow/roboflow-plans-and-pricing/SKILL.md`.
