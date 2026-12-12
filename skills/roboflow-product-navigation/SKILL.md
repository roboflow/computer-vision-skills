---
name: roboflow-product-navigation
description: Choose the Roboflow MCP app or website for manual image annotation, model/Workflow image and video previews, live cameras, uploads, training and deployments. Use for opening the right interface or finding a Roboflow page.
---

> **For agents:** This skill is authored in [`roboflow/computer-vision-skills`](https://github.com/roboflow/computer-vision-skills). If your client already has it loaded as a skill (for example from a Roboflow plugin), use that copy. The `skill://roboflow/<name>/SKILL.md` MCP resources serve the same skills for clients that don't have them loaded.

# Roboflow Interfaces and Web App Navigation

## Choose the interface from the task

Use an available MCP app when the person wants to interact in chat. They do not need to name the app or tool. Use website links when they ask for the website, the task is not supported by the app, or the current host cannot render it. A question about a feature does not itself request opening one.

| User intent | Interface | Preparation and boundary |
|---|---|---|
| Draw labels, fix boxes, review saved labels or Auto Label results | `annotation_editor_open` | Resolve real images and the intended project; blank and labeled images can share a selection. Read `skill://roboflow-apps/annotation-editor/SKILL.md`. |
| See what this project’s serving model detects on a photo or recorded clip | `project_deployment_preview` | Resolve one workspace image or video. It runs inference; it is not an annotation editor or a saved-model switch. Read `skill://roboflow-apps/model-preview/SKILL.md`. |
| See or test a saved Workflow’s visual outputs on a photo or recorded clip | `workflows_preview` | Resolve one workspace image or video, inputs and outputs. Read `skill://roboflow-apps/workflow-preview/SKILL.md`; respect execution costs and sinks. |
| Connect/watch a cloud phone, webcam or network camera; try a Workflow live on a Cloud Stream source | `streams_connect`, then `streams_preview` on that session | Reuse an open cloud camera card for Workflow changes or playback problems. Read `skill://roboflow-apps/stream-preview/SKILL.md`. |
| Inspect an existing edge device camera or feed | Edge device page and `devices_list`, `devices_streams_list` or `devices_streams_get` | Resolve the device and stream first. Use supported device operations; an edge feed is not a Cloud Stream preview source. See `skill://roboflow/roboflow-inference/devices.md`. |
| Find or view a published Custom App; create or edit a draft | Workspace Apps directory; Apps authoring tools when available | `view_apps` allows published-app viewing; `manage_apps` allows draft authoring. Read `skill://roboflow/roboflow-custom-apps/SKILL.md` for access, source, save and private preview guidance. |
| Add a workspace the user owns to an Organization | Signed-in Organization **Workspaces** page -> **Add Workspace** | Use the Organization ID and an eligible workspace ID, then confirm the membership and possible payer change before acting. This dashboard action has no MCP attach tool; see [features by page](./features-by-page.md). |
| Publish a Cloud App | Signed-in Apps builder, from the matching draft preview | Requires `publish_apps` and explicit user authorization. Agent and OAuth publish calls are disabled; see `skill://roboflow/roboflow-custom-apps/SKILL.md`. |
| Just view the original photo or recorded video | The host’s media viewer or the relevant Roboflow media page | Do not run paid inference, create labels or start a live stream merely to display media. |
| Run an ongoing camera deployment, capture a managed-device frame, or query existing Vision Events and event feedback | The matching Cloud Stream, device or Vision Events tools/pages | These are separate operations, not features implied by opening a camera preview. Recording a clip requires a separately supported recording path. |
| Report a product bug or send product feedback | `meta_feedback_send` when requested | Product feedback is separate from annotation edits or event feedback. |

Ask only for unresolved inputs. Reuse attachments, selected assets, project/model/Workflow references and open-session context. Never fabricate file references, images or batches to make an app open. Keep upload, asset association and batch bookkeeping behind the scenes, and report unavailable media or unsupported schemas honestly.

For an ambiguous request to preview, restart or record a "stream", "camera" or "feed", use the current selection, recent conversation and verified device/stream state to establish edge versus cloud. A newer explicit target takes precedence; RTSP or camera type alone does not decide where processing runs. Check plausible existing edge feeds with `devices_list` and `devices_streams_list` before opening a cloud connection flow. If the destination remains unclear, ask one focused question. Cloud Stream preview and source recording require a cloud source. Do not treat an edge feed's absence from the cloud source list as disconnection, or use `streams_connect` to reach an existing edge feed. Offer separate cloud setup only when the user wants it.

For a newly trained model that is not the project’s serving model, use the model/Workflow path described in `roboflow-inference`; do not silently replace the endpoint just to get a preview. Recorded-video previews are bounded clips, not a substitute for processing a whole video or collection.

Production base URL: `https://app.roboflow.com`. Preserve the app origin in the resolved project URL for other environments, such as staging.

## URL Hierarchy

```
Workspace -> Project -> Version -> Model
/{workspace} -> /{workspace}/{project} -> /{workspace}/{project}/{version} -> trained model
```

## Page Reference

### Workspace Level

For project creation, use `folders_list` to find a visible destination, then `projects_create(folder_id=...)` when a folder is intended or required. A folder-scoped key with one root defaults there; several roots require an explicit folder. Respect 403 access/root-placement refusals and 409 unusable-folder refusals. See `skill://roboflow/roboflow-data-management/project-folder-placement.md`.

| Page | URL Pattern | What's There |
|------|-------------|--------------|
| Workspace projects | `/{workspace}` | Project list, asset library tab, create new project |
| Home | `/{workspace}/home` | Dashboard, recent activity, quick actions |
| Asset Library | `/{workspace}?tab=asset-library` | Cross-project image library (tab on projects page) |
| Browse images | `/{workspace}/browse` | Browse all workspace images |
| Models | `/{workspace}/models` | All models in workspace |
| Workflows list | `/{workspace}/workflows` | All workflows in workspace, create/manage |
| Vision Events | `/{workspace}/vision-events` | Use cases and site/station leaderboards when workspace admins configure their metadata keys; counts and trends use the workspace lookback window. For MCP event searches, use `vision_events_query` (the leaderboard route requires a Firebase web session). |
| Deployments | `/{workspace}/deployments` | Dedicated deployments, batch processing, edge devices (tabs) |
| Edge Devices | `/{workspace}/deployment-manager/devices` | Edge device management |
| Custom Apps | `/{workspace}/apps`; draft preview at `/{workspace}/apps/preview/{appId}` | Published apps, drafts, builder and Cloud App publication according to `view_apps`, `manage_apps` and `publish_apps` |

#### Workspace Settings (`/{workspace}/settings/...`)

| Page | URL Pattern | What's There |
|------|-------------|--------------|
| Plan & Billing | `/{workspace}/settings/plan` | Plan, credit usage, invoices, payment method |
| Usage | `/{workspace}/settings/usage` | API call history, credit consumption |
| Team members | `/{workspace}/settings/members` | Invite, remove, change roles (RBAC) |
| API keys | `/{workspace}/settings/api` | Workspace API keys |
| Annotation insights | `/{workspace}/settings/insights` | Annotator productivity, agreement metrics |
| Workflow blocks | `/{workspace}/settings/workflow-blocks` | Custom workflow block management |
| Project settings | `/{workspace}/settings/project-settings` | Workspace-wide project settings |
| Third-party keys | `/{workspace}/settings/thirdpartykeys` | External service API keys |
| Data sources | `/{workspace}/settings/datasources` | Bucket mirror / cloud import config |
| Audit logs | `/{workspace}/settings/audit-logs` | Workspace activity audit trail (Enterprise) |

### Organization Level

| Page | URL Pattern | What's There |
|------|-------------|--------------|
| Organization workspaces | `https://app.roboflow.com/organizations/{organizationId}/workspaces` | Signed-in Organization admin dashboard: current workspace report and **Add Workspace**. Use the Organization ID, not a workspace slug. Dashboard availability is required; Invitations access is not required for this action. |

The Add Workspace list contains only unattached workspaces the signed-in Organization admin owns with **Manage Billing**. Hidden or inaccessible workspaces are excluded. An empty eligible list gives no authority to add another workspace. A missing or inaccessible Organization is an access problem, not an empty list; a hidden constituent workspace can also cause an export-control 403. Ask an Organization or workspace administrator to check access when the page or a workspace is denied.

Before adding, identify the Organization and exact workspace and get the user's confirmation: attaching changes shared Organization membership, records Organization history, and can change the workspace's billing payer. The user does not choose the payer in this action. An existing active, past_due, or trialing workspace subscription keeps the workspace as payer; otherwise the Organization pays. The successful attach response returns `payer`, but the Organization report does not. For a specific billing claim, check the returned payer and current subscription evidence; if the response is unavailable, use authorized current billing evidence. Do not infer a payer change from a report entry alone.

An already attached workspace produces a 409, including when it belongs to another Organization; missing billing setup or a subscription conflict can also produce 409, so read the error instead of assuming attachment. If the attach response is missing, malformed, or fails, the change may still have committed. Refresh the Organization workspaces report and the Add Workspace list before retrying. A report entry for the exact workspace ID confirms membership in that Organization; disappearance from the eligible list alone does not, because access can also change. A failed or unusable list response is not an empty list. If the report omits workspaces or access fails, ask an authorized admin to verify membership. Retry only after confirming the workspace is still eligible and unattached and resolving the reported error.

### Project Level

| Page | URL Pattern | What's There |
|------|-------------|--------------|
| Project (auto-redirect) | `/{workspace}/{project}` | Redirects to most relevant sub-page based on state |
| Upload | `/{workspace}/{project}/upload` | Drag-and-drop images/videos, import from cloud (S3/GCS/Azure) |
| Annotate | `/{workspace}/{project}/annotate` | Annotation board with batches and jobs |
| Image editor | `/{workspace}/{project}/images/{imageId}` | Open a resolved image directly for annotation and correction |
| Annotate batch | `/{workspace}/{project}/annotate/batch/{batchId}` | Annotate specific batch, create jobs, auto-label |
| Annotate job | `/{workspace}/{project}/annotate/job/{jobId}` | Work on specific annotation job |
| Images | `/{workspace}/{project}/images` | Grid view of all images, search, filter by tag/class/split |
| Browse | `/{workspace}/{project}/browse` | Dataset image browser |
| Explore | `/{workspace}/{project}/explore` | Visual dataset exploration |
| Dataset health | `/{workspace}/{project}/health` | Class balance, image sizes, annotation stats |
| Settings / Classes | `/{workspace}/{project}/settings` | Manage classes, project settings |
| Videos | `/{workspace}/{project}/videos` | Video management |
| Active Learning | `/{workspace}/{project}/active-learning` | Active learning configuration |
| Train | `/{workspace}/{project}/train` | Start training, model architecture selection |
| Models and comparison | `/{workspace}/{project}/models?version={versionId}` | Open Compare for the selected evaluated version and Add Model for a cross-version candidate; the Models page initially opens Fine-tuned. A specific non-NAS evaluation needs its model drilldown with the exact public model ID in `openModelEval` and its selected `modelEvalId` (paid plans); see [features by page](./features-by-page.md) for legacy model paths |
| Deploy | `/{workspace}/{project}/deploy` | API snippet, SDK code, deployment options |
| Overview | `/{workspace}/{project}/overview` | Project overview (public projects) |

### Version Level

| Page | URL Pattern | What's There |
|------|-------------|--------------|
| Generate version | `/{workspace}/{project}/generate` | Train/test split, preprocessing, augmentation config |
| Version list / detail | `/{workspace}/{project}/versions` | All versions, version summary |
| Version detail | `/{workspace}/{project}/{version}` | Version summary, image counts per split |
| Training | `/{workspace}/{project}/{version}/train` | Start training on this version |
| Training results | `/{workspace}/{project}/{version}/train/results` | mAP, precision, recall, confusion matrix |
| Export | `/{workspace}/{project}/{version}/export` | Download in various formats (COCO, YOLO, VOC, etc.) |
| Version images | `/{workspace}/{project}/{version}/images` | Browse images in this version |

### Workflows

| Page | URL Pattern | What's There |
|------|-------------|--------------|
| Workflows list | `/{workspace}/workflows` | All workflows, create new |
| Workflow editor | `/{workspace}/workflows/{workflow-id}` | Visual block editor, JSON editor, preview, test |

### Universe (separate domain)

| Page | URL Pattern | What's There |
|------|-------------|--------------|
| Universe home | `universe.roboflow.com` | Search datasets/models, trending projects |
| Dataset page | `universe.roboflow.com/{user}/{project}` | Overview, images, classes, download, fork |
| Model page | `universe.roboflow.com/{user}/{project}/model` | Try model, API snippet, deploy |
| Dataset browse | `universe.roboflow.com/{user}/{project}/browse` | Explore images with annotations |

### Other Pages

| Page | URL Pattern | What's There |
|------|-------------|--------------|
| Account settings | `/settings/account` | Profile, email, password, API keys |
| Roboflow Rapid | `/{workspace}/rapid/{rapidDataId}` | Guided flow: upload, auto-label, train, deploy |

## API Keys

- Workspace API key: `/{workspace}/settings/api`
- Personal API key: `/settings/account` -> API Keys tab
- Both are needed for different SDK/API operations

## Project Types

When creating a project, choose one (cannot be changed later):

| Type | Use Case |
|------|----------|
| Object Detection | Locate objects with bounding boxes |
| Instance Segmentation | Pixel-level object boundaries |
| Semantic Segmentation | Pixel-level class regions |
| Keypoint Detection | Object pose/skeleton |
| Single-Label Classification | One label per image |
| Multi-Label Classification | Multiple labels per image |

## Related Pages

- `skill://roboflow/roboflow-product-navigation/features-by-page.md` — intent-to-URL lookup table ("I want to do X → go here")
