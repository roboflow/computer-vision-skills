# Roboflow Platform REST API Reference

> **Tip:** If you're connected to the [Roboflow MCP server](https://mcp.roboflow.com), prefer its tools (`projects_*`, `versions_*`, `images_*`, `annotations_save`, `trainings_create`, …) where available — they handle auth and typed responses for you. The Organization API below requires its own bearer key; ordinary workspace MCP credentials do not authenticate it.

Base URL: `https://api.roboflow.com`

The workspace endpoints below use `?api_key=YOUR_KEY` as a query parameter. The Organization API uses a separate bearer credential in the `Authorization` header.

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

Use workspace metrics for operational counts, not invoices, credit reconciliation, or a list of people. First read the catalog before choosing a metric's `groupBy` dimensions or `filters`. If the companion MCP tools are available, call `workspace_metrics_catalog()` and then `workspace_metrics_query(queries, start_date?, end_date?)`. On a server without those tools, use the scoped REST routes below with the connected workspace credential. These reads create or change no resources or shared settings.

| Method | Endpoint | Request and access |
|--------|----------|--------------------|
| GET | `/{workspace}/metrics/catalog` | Returns `{ "metrics": [{ "name", "description", "unit", "dimensions", "filters" }] }`. Needs `workspace-stats:read` and a credential bound to this workspace. |
| POST | `/{workspace}/metrics/query` | JSON `{ "queries": [{ "metric", "groupBy"?, "filters"? }], "startDate"?, "endDate"? }`. Needs `workspace-stats:read` and whole-workspace access. An OAuth member must currently have **View Stats** and access to every folder. |

Both REST routes share the platform limit of 50 requests per five minutes and 500 per 12 hours per credential and client IP. The catalog has no member View Stats or whole-folder check; the query does. A folder-scoped API key or OAuth token cannot read a partial workspace result. A `403` means access was refused, not zero usage: ask a workspace administrator for the appropriate scope, View Stats permission, or whole-workspace folder access, then retry with authorized access. Do not switch identities to work around the refusal. A `429` calls for waiting before another request. If the workspace URL has changed, a `404` can reflect a stale slug; verify the current workspace URL and retry the read there after confirming it is the same workspace, rather than reporting no metrics. For a `502`, `503`, `504`, or unreadable response, report that the count is unavailable and retry the read later; do not present it as zero.

The six catalog entries are:

| Metric | Counts | Allowed `groupBy` | Allowed `filters` |
|--------|--------|-------------------|-------------------|
| `inference.frames` | Frames from each Workflow run and direct model call once | `day`, `month`, `resourceId`, `type`, `serviceName`, `deploymentId`, `insideWorkflow` | `resourceId`, `type`, `serviceName`, `deploymentId`, `insideWorkflow` |
| `trainings.runs` | Successful training runs, once per run; a start alone is insufficient | `day`, `month` | None |
| `people.firstVisits` | People whose first workspace visit is within the range, on that first day | `day`, `month` | None |
| `people.firstVisitsBefore` | People whose first workspace visit predates the range | None | None |
| `people.activeBuilders` | Distinct people per group who uploaded, labeled, created an annotation job or project, or trained | `day`, `month` | None |
| `projects.active` | Distinct project IDs per group named by eligible labeling, annotation-job or training events | `day`, `month` | None |

Pass one to ten queries. Each `groupBy` has at most three distinct dimensions; never combine `day` and `month`. Use only dimensions and filters listed for that metric, and use `type: "workflow"` or `"model"` and a Boolean `insideWorkflow` when filtering inference. Dates are real UTC `YYYY-MM-DD` days, inclusive, from 2020-01-01 through today plus one UTC day; the range is at most 366 days with `startDate` on or before `endDate`. With both dates omitted, it is the 30 UTC days ending today. With `endDate` omitted it defaults to today; with `startDate` omitted it defaults to 29 days before the chosen end date. A malformed request returns `400`; fix the date, query, or catalog rule instead of repeating it. A too-large response also returns `400`: use fewer dimensions, an allowed filter, or a shorter range. If one inference day itself exceeds the read cap, the `400` names that day; filters and grouping cannot reduce the source read, so query a range without that day or report it unavailable. Do not treat any refusal as a partial or zero result.

The response has resolved `startDate` and `endDate` and a `results` entry for each input query **in input order**. Each entry contains `metric`, `unit`, `groupBy`, and `rows`; each row has `value` and exactly the selected dimensions (plus `workflow` when grouped by `resourceId`). Rows sort by time, then descending value. A query without `groupBy` returns one `{ "value": 0 }` row when nothing qualifies. A grouped query omits zero-value groups entirely, so `rows: []` means no observed eligible group for that query and range. It does not prove that a person, project, model, or Workflow had no activity.

For example, after reading the catalog, ask for last 30 days of frames by resource with `{ "queries": [{ "metric": "inference.frames", "groupBy": ["resourceId", "type"] }] }` and omit both dates. Read `results[0].rows` in returned order and quote its `unit: "frames"` and resolved dates. A saved Workflow row's `workflow.url` can lead to its page as described below; a model row needs inventory resolution. An empty `rows` array reports no observed eligible resource group, while a `403` or `400` provides no count at all.

For `inference.frames`, the ordinary total counts the same frames as legacy `usage.query`. Model calls made **inside** a Workflow repeat that Workflow's frames. The ordinary ungrouped total and ordinary resource breakdown exclude those repeated model rows. They appear only when the query groups by `insideWorkflow` or filters `insideWorkflow: true`; never sum those model rows into the ordinary total. A `resourceId: null` group counts reports that named no Workflow or model. With `resourceId` grouping, `workflow: { "name", "url" }` is present for a matching saved Workflow in this workspace; `workflow: null` can mean a model, an inline or deleted Workflow, or a Workflow from another workspace. It does not erase the counted frames. A null `serviceName` or `deploymentId` means that attribution is unavailable in the report: self-hosted reports have nulls, but hosted reports with absent service or Dedicated Deployment metadata can also have nulls. Do not infer hosting or deployment status from null alone.

To open a saved Workflow from a grouped row, treat `workflow.url` as a **slug**, not a full URL: `https://app.roboflow.com/{workspace}/workflows/{slug}` redirects to `/{workspace}/solutions/chat?workflowUrl={slug}`. For a model row, resolve `resourceId` against the current model inventory before linking it. Reports can use `projectId/version`, `datasetUrl/version`, or a model `fullUrl`; match the actual project and version, using `models_list(project_id)` and paging if needed. The product model route is `/{workspace}/{datasetUrl}/models/{modelUrl}` and needs both the resolved dataset URL and model URL. If inventory access is refused, or the match is missing or ambiguous, report the ID as unresolved and offer the workspace Models page; do not present the raw ID or a guessed path as a working model link.

People and project metrics are **counts**, never identities. Distinct people or projects are counted once *per group*, so adding daily or monthly groups can repeat the same person or project. `projects.active` includes only eligible builder events that carry a project ID; upload and project-creation events do not carry one here, so an empty project result cannot establish that no upload or project creation occurred. Events attributed to the workspace identity by raw API-key activity have no known person and are excluded from people and project counts, unless that identity is or was a current or removed member of a personal workspace. Roboflow staff are excluded unless **all current members** are staff; then staff count. A deleted account cannot be proven staff and may count. An excluded event is not evidence of no activity.

These counts are delayed operational analytics. Inference reports with a publish time are included only when published from one day before through seven days after their inference day; reports without publish time may land later. Redelivered or overlapping inference reports are **not deduplicated**. Recent inference months cache for ten minutes and settled months for six hours. Building and training events arriving more than seven days after their month ends are omitted; a redelivery within the 30-day lookback counts on its first seen day. First visits have no seven-day arrival cutoff. Activity, first visits, and staff exclusions cache for one hour. Use the workspace's billing or usage records for billing questions, not these aggregate rows.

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
