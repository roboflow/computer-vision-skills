# Roboflow: Feature Lookup by Intent

> **Source-of-truth note:** This page ships with the Roboflow plugin. If your client has the plugin loaded, prefer the local skill (`roboflow:roboflow-product-navigation`) over fetching `skill://roboflow/roboflow-product-navigation/features-by-page.md` via `ReadMcpResourceTool` — the MCP resources are a fallback for non-plugin clients and may lag the source repo.

"I want to do X" -> go here / use this tool.

Base URL: `https://app.roboflow.com`

## Workspace Navigation

For signed-in desktop core app users, the workspace name opens the workspace switcher and the rail's Activity bell opens the activity tray. `NavbarController.tsx::workspaceMenuItems` puts permitted **Settings**, **Usage & Plan**, and **Invite Members** links in the account menu's **Workspace** section. The Settings gear beside the workspace name is another entry point: click opens the first permitted workspace settings page, and hover shows permitted shortcuts and Switch Workspace. Settings has no fixed `/settings` destination: bare `/settings` redirects to personal Account Settings at `/settings/account`. Usage & Plan opens Usage when allowed, otherwise Plan when allowed. Missing rows or the whole Workspace section can reflect permissions; they do not prove a workspace or route is gone. Use the explicit workspace URL for a known destination when access allows it.

The **Invite Members** row only opens `/{ws}/settings/members` when `view_workspace_settings` permits it. Sending an invitation also requires `invite_user` and an invite-enabled workspace. If the invite control is absent, ask a member with invite permission; if SSO replaces invitations, use the workspace's SSO sign-in or provisioning path or ask its admin. An individual legacy workspace cannot invite: use a team workspace. Opening the page alone does not send an invite.

An SSO tenant rail hides the Organization tab; select an available organization through the workspace switcher. Self-serve SSO without tenant branding keeps the ordinary rail. Universe keeps its separate **Workspace Settings** account-menu flyout, and mobile has its own settings list; the desktop core app sectioned menu does not describe those layouts. In desktop core app Help, **Documentation** and **What's New** are direct account-menu links; **Contact Us** opens a flyout. Universe and mobile Help layouts differ.

Use the selected workspace's URL slug. If several workspaces or organizations fit, ask which one. A hidden or refused destination may reflect access or feature availability; check the selected workspace or ask its admin instead of treating the route as gone. If Data shows an empty state, report that no workspace media is visible there; do not infer that a project dataset is empty. If no organization is selectable in the switcher, report that instead of guessing a link.

| Intent | Web URL | Availability |
|--------|---------|--------------|
| Open workspace Projects | `/{ws}/projects` | Requires project access; project datasets and their image grids are separate from workspace media. |
| Open workspace Data (Asset Library media) | `/{ws}/asset-library` | Requires `search_workspace_images`; Asset Library remains the name for media and related jobs. |
| Open API deployments | `/{ws}/deployments?tab=overview` | Cloud API row appears with full deployments navigation access. |
| Open Streams | `/{ws}/deployments?tab=cloud-streaming` | Requires Cloud Streams availability; stream-read access without full deployments access shows this row alone. |
| Open Batch Processing | `/{ws}/deployments?tab=batch` | Batch Processing row requires full deployments navigation access. |
| Open Devices | `/{ws}/deployment-manager/devices` | Edge device page; the rail may first open the Edge deployments tab. |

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
| Batch processing | `/{ws}/deployments?tab=batch` | Workspace Batch Processing destination; depends on deployment access. |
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
| Invite team member | `/{ws}/settings/members` -> Invite only if shown | Account-menu Invite Members grants page navigation with `view_workspace_settings`; sending requires `invite_user` and enabled invites. For SSO use its sign-in/provisioning path or ask an admin; for an individual legacy workspace use a team workspace. |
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
