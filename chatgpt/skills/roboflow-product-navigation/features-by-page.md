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
| Open a Cloud Stream camera's Run panel and recordings | `/{ws}/cloud-streaming/streams/{sourceId}` | Use a source ID from `cloud_streams_sources_list`, not a job ID; see the guidance below. |
| Batch processing | `/{ws}/deployments?tab=batch` | -- |
| Monitor Vision Events by use case, site or station | `/{ws}/vision-events` | Site/station boards appear when admins configure their metadata keys. Counts cover the workspace lookback; trends compare its recent and earlier halves. MCP event search: `vision_events_query` with a use case ID. The leaderboard route requires a Firebase web session. |
| Upload custom model weights | `/{ws}/{proj}/deploy` -> Upload | Python SDK: `version.deploy(model_type, path)` |

The standalone Cloud Stream camera Run panel offers ready Workflow templates
(Blur Faces, Count Common Objects, Detect Vehicles, Detect Fire) and top-model
starters (RF-DETR, YOLO26, SAM 3). **Run on This Camera** saves a new Workflow
only with `manageSourceVideo` on a non-withdrawn source, `manage_workflows`, and
a source that is not an uploaded video. SourceDetail starts it only after its
matching interface, readable outputs, required inputs, and any required price
estimate are ready. It may remain saved without a job. Inspect Workflows and
source jobs after an uncertain start before selecting the card again; each
SourceDetail selection can save another Workflow. The Solutions picker reuses a
saved starter on retry while it remains mounted, and an in-form SourceDetail
start retry keeps its idempotency key. A failed Workflow list is an error to
reload, not evidence of an empty workspace. Successfully empty Workflow and
model lists show both starter groups; a Workflow browser search with no saved
match can show templates.

Without the run action, a ready card opens its Workflow template picker. Time
in Zone and Line Counting need a zone or line drawn first: when available, the
agent guides setup; otherwise Time in Zone opens its template for manual setup
and Line Counting opens `video-line-counter-tutorial`. Opening either page has
not started processing. Uploaded-video cards open templates.

The header Recordings control is on a standalone camera page, not an uploaded
video, temporary browser session, or embedded agent panel. Its count includes
completed recordings. Failed and cancelled attempts appear under **Not Saved**
only while a record panel is available; with no completed recording and no record
action, the button can disappear. Recommend **Open in Workspace Data** as usable
only after checking a completed result with `result.videoAssetId`,
`search_workspace_images` permission, and an indexed library asset. The UI can
offer a Data search link without index confirmation after ten minutes, when
the filename cannot be searched, or when its check fails. It may instead show
**Adding to Data** during ingestion or **Saved to Data** without a link. Verify
the result and indexing before reporting usable footage. If the browser list
or link is unavailable, `cloud_stream_recordings_list(source_id)` and
`cloud_stream_recording_get(source_id, recording_id)` can inspect it. Tell the
user before these fallback reads that they may fail an expired recording,
delete its staged video, and queue a missing or failed Asset Library save task.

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
| Invite team member | Account menu -> **Invite Members**, or `/{ws}/settings/members` -> Invite | -- |
| Open workspace settings or usage | Account menu -> **Settings** or **Usage & Plan** (the workspace name only switches workspaces) | -- |
| Manage access tags for restricted media | `/{ws}/settings/members` -> **Access Groups** (needs `manage_access_tags`) | -- |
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
