# Roboflow Platform REST API Reference

> **Tip:** If you're connected to the [Roboflow MCP server](https://mcp.roboflow.com), prefer its tools (`projects_*`, `versions_*`, `images_*`, `annotations_save`, `trainings_create`, …) where available — they handle auth and typed responses for you. The Organization API below requires its own bearer key; ordinary workspace MCP credentials do not authenticate it.

Base URL: `https://api.roboflow.com`

Workspace endpoints accept the workspace API key as the `api_key` query parameter shown in the examples below, or as an `Authorization: Bearer` header. Prefer the header where the route supports it, as the Cloud Streams section does, because it keeps the key out of URLs. The Organization API uses its own separate bearer credential in the `Authorization` header.

API keys can be managed programmatically for supported workspaces via the API Key Management endpoints; see [api-key-management.md](api-key-management.md). Users can also find theirs at **Workspace Settings > API Keys** in the Roboflow dashboard (`app.roboflow.com/{workspace}/settings/api`).

## Projects

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/{workspace}` | List all projects in workspace |
| GET | `/{workspace}/{project}` | Get project details |
| POST | `/{workspace}/projects` | Create a new project |

### Create Project

```bash
curl -X POST "https://api.roboflow.com/my-workspace/projects?api_key=KEY" \
  -H "Content-Type: application/json" \
  -d '{"name": "My Project", "type": "object-detection", "annotation": "my-annotation-group"}'
```

Required body fields: `name`, `type`, `annotation` (annotation group identifier).

Projects with the same `annotation` value share annotations on the images they have in common, and that includes projects in the Trash. Use a value no other project has unless shared annotations are intended.

Project types: `object-detection`, `single-label-classification`, `multi-label-classification`, `instance-segmentation`, `semantic-segmentation`

## Image Upload

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/{workspace}/{project}/upload` | Upload image to project |

### Upload via Image URL

```bash
curl -X POST "https://api.roboflow.com/my-workspace/my-project/upload?\
api_key=KEY&\
name=photo.jpg&\
split=train&\
image=https%3A%2F%2Fexample.com%2Fphoto.jpg"
```

### Upload via File (multipart)

```bash
curl -X POST "https://api.roboflow.com/my-workspace/my-project/upload?api_key=KEY" \
  -F "name=image.jpg" \
  -F "split=train" \
  -F "file=@image.jpg" \
  -F 'metadata={"camera_id":"cam001","temperature":72.5}'
```

### Upload Parameters

| Param | Type | Required | Description |
|-------|------|----------|-------------|
| `api_key` | string | yes | Workspace API key |
| `name` | string | no | Filename |
| `split` | string | no | `train`, `valid`, or `test` (default: `train`) |
| `image` | string | no | URL-encoded image URL (alternative to file upload) |
| `batch` | string | no | Custom batch name |
| `tag` | string | no | Tag(s) to apply (repeat param for multiple) |
| `metadata` | string | no | JSON-stringified key-value metadata |

### Upload via Python SDK

```python
import roboflow

rf = roboflow.Roboflow(api_key="KEY")
project = rf.workspace("my-workspace").project("my-project")

project.upload(
    image_path="image.jpg",
    split="train",
    metadata={"camera_id": "cam001", "temperature": 72.5}
)
```

See [Uploading Data](../roboflow-data-management/uploading-data.md) for project image import limits and duplicate handling.

## Versions

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/{workspace}/{project}/{version}` | Get version details |
| POST | `/{workspace}/{project}/generate` | Generate a new dataset version |
| GET | `/{workspace}/{project}/{version}/{format}` | Check or request a dataset export; `workspace` is the dataset owner's workspace |

### Export a Public Dataset Version

For a public project owned by another workspace, use MCP `versions_export(project_id="<owner-workspace>/<public-project>", version_number=1, export_format="coco")`, or the GET route above with the owner's workspace and project. The calling credential needs `version:export` scope; `version:read` alone is insufficient. The API can return `202` while the export is being prepared or `200` with a download link when ready.

Foreign exports are limited per **calling workspace**, across all its API keys and OAuth tokens. Each distinct project/version/format target counts once per window. Checking an already admitted target again in the same window does not count again; exports of the calling workspace's own projects do not count. The daily window allows 100 distinct targets. During the calling workspace's first 30 days, a seven-day window also limits free and trial workspaces to 20 targets and paid workspaces to 100. Each window starts at its first admitted export. A configured `usage.limit.foreignExportsPerDay` above 100 raises the daily cap and exempts the workspace from the weekly cap. If workspace age or usage cannot be read, the weekly cap is skipped; the daily cap still applies.

When a cap rejects a new target, the route returns `429` with `error.code` of `foreign_export_daily_limit_exceeded` or `foreign_export_weekly_limit_exceeded`. The `Retry-After` response header gives the seconds until the blocking window resets; wait before retrying that target. A rejected export uses no allowance in either window.

For `GET /{workspace}/{project}/{version}/{format}` exports, foreign-export limits do not count projects owned by the `roboflow-100`, `rf100-vl`, `rf100-vl-fsod`, `rf20-vl`, or `rf20-vl-fsod` workspaces against the calling workspace's daily or weekly allowance. Other public projects owned by another workspace can still count. The same exemption applies when using MCP `versions_export(project_id, version_number, export_format)`.

### Generate Version

Creates a new version with preprocessing and augmentation applied.

```bash
curl -X POST "https://api.roboflow.com/my-workspace/my-project/generate?api_key=KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "preprocessing": { "auto-orient": true, "resize": { "width": 640, "height": 640 } },
    "augmentation": { "flip": { "horizontal": true } }
  }'
```

## Training

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/{workspace}/{project}/{version}/train` | Start training on a version |

### Start Training

```bash
curl -X POST "https://api.roboflow.com/my-workspace/my-project/1/train?api_key=KEY"
```

For a starting `checkpoint`, including one in a multi-stage training's `stages`, the checkpoint must be public or owned by the credential's workspace. An OAuth access token also requires the signed-in member to have `train_model` permission in the training workspace and `get_weights` permission for private starting weights. A raw API key can use public checkpoints or private ones from its own workspace. If access is refused, the API returns HTTP 403 with code `checkpoint_access_denied` and `details.checkpoint`; training does not start. Resolve access or ask the user to choose another checkpoint before trying again.

Training status is included in the version GET response (`GET /{workspace}/{project}/{version}`) under the `version.train` field. There is no separate training-status endpoint.

## Models

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/{workspace}/{project}/{version}` | Get model/version info (includes metrics if trained) |
| GET | `/{workspace}/{project}/models` | List models for a project |
| GET | `/models/{workspace}/{project}/{version}` | Get model by workspace/project/version |

The version response includes model performance metrics (`map`, `precision`, `recall`) when a trained model exists.

## Workflows

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/{workspace}/workflows` | List workflows in workspace |
| GET | `/{workspace}/workflows/{workflowUrl}` | Get a specific workflow |
| POST | `/{workspace}/createWorkflow` | Create a new workflow |
| POST | `/{workspace}/updateWorkflow` | Update a workflow |

## Workspace metrics

Use `GET /{workspace}/metrics/catalog` to check the available metrics, dimensions and filters. Send `queries` with `metric`, optional `groupBy` and `filters`, and the chosen `startDate` and `endDate` to `POST /{workspace}/metrics/query`. Use `workspace-stats:read`. Queries require access across the workspace. An OAuth member also needs View Stats and access to every folder.

- `inference.frames` counts Workflow and direct inference frames. `trainings.runs` counts successful runs.
- `people.firstVisits` counts new visitors in the interval. `people.firstVisitsBefore` counts those who arrived earlier.
- `people.activeBuilders` and `projects.active` count distinct people or projects in each group. Summing daily values can count the same entity twice.

Check the period, filters and returned groups. A refused or incomplete read cannot establish zero activity. Use billing records for charges.

## Organization API

The public Organization API at `https://api.roboflow.com/organizations` uses an **Organization API key** in `Authorization: Bearer <key>`. This key is separate from workspace and personal API keys and from MCP credentials. Do not send it as `?api_key=`, in a request body, or through the workspace MCP `api_keys_*` tools. An Organization admin creates the key in the Organization dashboard; its full `rf_org_...` value is shown only at creation. An Organization can have at most two active keys.

The Organization must have both the **Organization Dashboard** and **Invitations** features enabled by a platform admin. Otherwise every Organization API route returns `403`. A missing, invalid, or revoked bearer key returns `401`. A key is bound to one Organization: a different `organizationId` in the path returns `404`. The API limits each key to 60 requests per minute; a `429` response includes `Retry-After`.

| Method | Endpoint | Request | Response |
|--------|----------|---------|----------|
| GET | `/organizations` | Bearer key only | `{ "id": "...", "name": "..." }` for the key's Organization; use `id` in the paths below |
| POST | `/organizations/{organizationId}/invitations` | JSON `{ "email": "person@example.com", "credits": 4 }` | `{ "invitation": { ... }, "created": true/false, "emailSent": true/false }`; `201` for a new invitation, `200` when a pending one is reused |
| GET | `/organizations/{organizationId}/invitations?status=pending&cursor=...` | Optional `status` (`pending`, `accepted`, or `expired`) and `cursor` | `{ "invitations": [ ... ], "nextCursor": "..." or null }` |
| GET | `/organizations/{organizationId}/workspaces` | Bearer key only | `{ "workspaces": [{ "id": "...", "name": "...", "url": "...", "credits": 4, "attachedAt": "..." }] }` |

Invitations are listed newest first, up to 100 per page. Follow `nextCursor` until it is `null`; pass each cursor back unchanged with the same status filter. An invitation summary includes `id`, `email`, monthly `credits`, `status`, `createdAt`, `createdByEmail`, `emailSentAt`, `expiresAt`, `acceptedAt`, and `workspaceId`. `expired` is determined at read time. The workspace list reports monthly included credits, including monthly equivalents for annual plans; fields may be `null` when unavailable.

The email is normalized to lowercase. `credits` must be a positive integer within the Organization's `maxCreditsPerWorkspace` limit, which defaults to the free Core plan's included credits when unset. A new invitation expires after 14 days. Repeating a request for an email with an unexpired pending invitation returns that invitation rather than creating another; its existing credits are retained even if the repeat request specifies a different amount. If its email was already sent, the repeat sends no new email. If delivery failed or was never completed, the repeat may send a new link for the same invitation. Check both `created` and `emailSent` before reporting that a new invitation was created or delivered. The invited person must accept the email link to create the workspace.

## Cloud Streams: stream groups and multi-camera jobs

For when to use these and how to follow a job afterwards, see [managed Cloud Streams](../roboflow-inference/workflows.md#several-cameras-and-stream-groups). Send a workspace API key or OAuth token as `Authorization: Bearer $ROBOFLOW_API_KEY`; do not put it in the URL. The group management routes accept either, but both job starts accept an OAuth access token only if it has no folder limit and carries all of `video-inference-job:create`, `workflow:read` and `model:infer`. An OAuth token acts for its member, who must also hold the workspace permission: `viewStreamProcessing` to read groups, `manageSourceVideo` to change them or start a job. Every group route needs the workspace's Multi-Camera Streams feature (403 otherwise, as for a member without the permission).

| Method | Endpoint | Scope | Body → response |
|--------|----------|-------|-----------------|
| GET | `/{workspace}/video-sources/v1/groups` | `video-inference-job:read` | → `{groups: [StreamGroup]}`, oldest first |
| POST | `/{workspace}/video-sources/v1/groups` | `video-inference-job:create` | `{name, sourceIds}` → StreamGroup |
| GET | `/{workspace}/video-sources/v1/groups/{groupId}` | `video-inference-job:read` | → StreamGroup |
| PATCH | `/{workspace}/video-sources/v1/groups/{groupId}` | `video-inference-job:create` | `{name}` → StreamGroup |
| DELETE | `/{workspace}/video-sources/v1/groups/{groupId}` | `video-inference-job:create` | → `{id, deleted: true}` |
| POST | `/{workspace}/video-sources/v1/groups/{groupId}/sources` | `video-inference-job:create` | `{sourceIds}` → StreamGroup plus `added` |
| POST | `/{workspace}/video-sources/v1/groups/{groupId}/sources/remove` | `video-inference-job:create` | `{sourceIds}` → StreamGroup plus `removed` |
| POST | `/{workspace}/video-sources/v1/groups/{groupId}/jobs` | as a job start | job start body without `additionalSourceIds` → job |
| POST | `/{workspace}/video-sources/v1/{sourceId}/jobs` | as a job start | job start body, optionally with `additionalSourceIds` → `{job: {id, ...}}` (201 or 200 on replay). Read `response.job.id` from the parsed JSON. [HTTP API](https://docs.roboflow.com/deployment/roboflow-cloud/cloud-streaming/quickstart.md#http-api) |

A StreamGroup is `{id, name, sourceIds, created_at, updated_at}`. `name` is trimmed to 1-80 characters. A create, add or remove body lists 1-16 distinct `sourceIds`, cameras of the workspace that the caller can see; temporary browser or phone sessions are refused, and more than 16 is a 400. Removing every camera leaves an empty group. A group accepts uploaded-file sources, but a multi-camera job needs live cameras (URL, connector or RTMP) and refuses them. Additions go after the existing cameras, an add that would take a group past 16 is a 409, and a workspace holds at most 100 groups (409). Reads leave out deleted cameras and cameras in folders the caller cannot see. A folder-scoped key can read groups but not change them.

Both job starts require an `Idempotency-Key` header and take exactly one of `workflowUrl`, `workflowSpecification` or `modelId`, plus the usual optional fields. On a source, `additionalSourceIds` lists 1-15 more cameras, distinct and different from `sourceId`. `batchWaitMs` (integer 1-1000) and `moveCameras` (boolean) are accepted only alongside it. On a group, all of the group's cameras that still exist (deleted ones are dropped), in its order, become `sourceId` and `additionalSourceIds`, never fewer, and a group left with one source of any kind starts an ordinary one-source job; sending `additionalSourceIds` too is a 400. Every camera must be one the caller may start a job on.

| Response | Cause |
|----------|-------|
| 400 | Multi-camera jobs are not available in this environment; a start with more than one camera that is not in stream mode, is a preview or Workflow test, sets `autoSize`, or sets `replaceDeployments`; an uploaded-file source or temporary session among several cameras; a group with no remaining camera; `batchWaitMs` or `moveCameras` on a source start without `additionalSourceIds`; a group that resolves to one camera ignores both instead |
| 404 | Unknown group or camera; a folder-scoped key or folder-limited OAuth token changing a group; or, on a job start, a credential that lacks the required scopes, member permission or camera access (including a folder-limited OAuth token) |
| 409 | `code` `CAMERAS_NEED_MOVE` (resend with `moveCameras: true` once the user agrees), `CAMERAS_MOVING` (start again shortly) or `CAMERA_IN_PREVIEW` (start again once that camera's preview or recording ends). A 409 with no `code` is not fixed by `moveCameras`: relay its message to the user instead of retrying. One cause is a camera that cannot be moved (the job holding it reads several cameras, is a preview, belongs to another workspace or runs an inline Workflow). Another is two RTMP or public-stream cameras, which never move, publishing to different cells |

Read, list and stop the job with `GET /{workspace}/video-jobs/v1/{jobId}`, `GET /{workspace}/video-jobs/v1` and `POST /{workspace}/video-jobs/v1/{jobId}/cancel`. `POST /{workspace}/video-jobs/v1/{jobId}/watch` with `sourceIds` (cameras of that job) previews those cameras, and `POST /{workspace}/video-jobs/v1/{jobId}/results/subscribe` returns a short-lived grant when the feed is ready. Never print, log or share the subscription response, `eventsUrl` or `accessToken`, including in debug and error output. To confirm delivery, show only the sequence number (`seq`) from a WebSocket `result` message.

## Common Patterns

### Full Pipeline: Upload, Version, Train

```python
import roboflow

rf = roboflow.Roboflow(api_key="KEY")
project = rf.workspace("ws").project("proj")

# 1. Upload images
project.upload(image_path="img1.jpg", split="train")

# 2. Generate version
version = project.generate_version(
    preprocessing={"auto-orient": True, "resize": {"width": 640, "height": 640}},
    augmentation={"flip": {"horizontal": True}}
)

# 3. Train
version.train()
```

### CLI Upload (bulk)

```bash
pip install roboflow
roboflow import -w my-workspace -p my-project /path/to/images/
```

## API Key Management

See [api-key-management.md](api-key-management.md) for creating and managing API keys via REST, MCP tools, and the Python CLI — including scoped keys, key rotation, and the publishable key.

## Error Responses

Media restricted to workspace auth groups is filtered from image searches for callers outside those groups. A direct image read such as `GET /{workspace}/{project}/images/{image}` can return 404 for restricted media, indistinguishable from a missing image; do not infer that the image does not exist. Project-wide exports, including version archives, can return 403 when the project contains media the caller cannot see. Request access through the workspace administrator rather than trying a different API key. The media-restriction mutation route uses an app session and is not an MCP tool.

| Status | Meaning |
|--------|---------|
| 401 | Missing or invalid `api_key` |
| 403 | Not authorized for this resource |
| 404 | Project/version not found |
| 409 | Duplicate image (skipped) |
| 413 | Image exceeds size limits |
| 422 | Validation error (missing/invalid required fields) |
| 423 | Folder usage paused |
