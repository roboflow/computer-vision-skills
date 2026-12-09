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

## Organization API

The public Organization API at `https://api.roboflow.com/organizations` uses an **Organization API key** in `Authorization: Bearer <key>`. This key is separate from workspace and personal API keys, MCP credentials, and signed-in dashboard permissions. Do not send it as `?api_key=`, in a request body, or through the workspace MCP `api_keys_*` tools. A signed-in Organization admin creates it at `https://app.roboflow.com/organizations/{organizationId}/invitations` in the **API Keys** panel. The tab and panel require the Invitations feature and dashboard access: ordinary Organization admins need Organization Dashboard enabled; platform admins and employee sessions can bypass that Dashboard flag only with Organization admin access. The full `rf_org_...` value is shown only at creation. An Organization can have at most two active keys. The platform contracts are `organizationApiKeyService.ts` (one-time secret and key limit) and `organizationApiEndpoints.ts` (bearer authentication and Organization routes).

Before creating a key, confirm its name and which systems will use it. If its secret is lost, inspect the Organization key list in that panel; it shows `keyId`, name, status and timestamps, never the secret. Identify the lost key and its callers, explain that revocation immediately stops their requests and cannot be undone, then ask before revoking it and creating a replacement. If creation returned no usable result, inspect that list before another create: a new key may already be active even though its secret is unavailable. Match `keyId` if known, otherwise compare name and creation time; do not revoke a merely similar key. If its identity remains unclear, ask the Organization admin to investigate. If the new key is identified but its secret was not captured, use the same revoke-and-replace process. Check the two-active-key limit before retrying. A key-creation `503` caused by unavailable encryption needs service recovery, not workspace key rotation.

The public API requires both the **Organization Dashboard** and **Invitations** features. Unlike staff access to the web page, its feature check has no bypass: if either is off, every Organization API route returns `403`; ask a platform admin to check the features. A missing, invalid, or revoked bearer key returns `401`; ask the Organization admin to check the key. A key is bound to one Organization: a different `organizationId` in the path returns `404`; use the `id` from `GET /organizations`. The API limits each key to 60 requests per minute; on `429`, wait for `Retry-After` before retrying.

| Method | Endpoint | Request | Response |
|--------|----------|---------|----------|
| GET | `/organizations` | Bearer key only | `{ "id": "...", "name": "..." }` for the key's Organization; use `id` in the paths below |
| POST | `/organizations/{organizationId}/invitations` | JSON `{ "email": "person@example.com", "credits": 4 }` | `{ "invitation": { ... }, "created": true/false, "emailSent": true/false }`; `201` for a new invitation, `200` when a pending one is reused |
| GET | `/organizations/{organizationId}/invitations?status=pending&cursor=...` | Optional `status` (`pending`, `accepted`, or `expired`) and `cursor` | `{ "invitations": [ ... ], "nextCursor": "..." or null }` |
| GET | `/organizations/{organizationId}/workspaces` | Bearer key only | `{ "workspaces": [{ "id": "...", "name": "...", "url": "...", "credits": 4, "attachedAt": "..." }] }` |

Invitations are listed newest first, up to 100 per page. Omit `status` and `cursor` for the first page across all statuses. Follow `nextCursor` until it is `null`; pass each cursor back unchanged with the same status filter. An invitation summary includes `id`, `email`, monthly `credits`, `status`, `createdAt`, `createdByEmail`, `emailSentAt`, `expiresAt`, `acceptedAt`, and `workspaceId`. `expired` is determined at read time. The workspace list reports monthly included credits, including monthly equivalents for annual plans; fields may be `null` when unavailable.

An Organization invitation offers a **person** a new Organization-funded workspace, created on acceptance with the invitation's monthly credits. Before sending, confirm the email, credits, and that this creates a new Organization-funded workspace rather than attaching an existing one. The email is normalized to lowercase. `credits` is required and must be a positive integer within the Organization's `maxCreditsPerWorkspace` limit, which defaults to the free Core plan's included credits when unset. A new invitation expires after 14 days. Repeating a request for an email with an unexpired pending invitation returns that invitation rather than creating another; its **original credits** are retained even if the repeat specifies a different amount. If its email was already sent, the repeat sends no new email. If the handoff failed or was never completed, the repeat may send a new link for the same invitation. Confirm the existing credits and possible resend before repeating.

Interpret `created` and `emailSent` independently. `created=true` means a new invitation was stored; `created=false` means the pending invitation was reused. `emailSent=true` means **this request** successfully handed an email to Customer.io, not that it reached the recipient's inbox or was accepted. `emailSent=false` means this request did not complete that handoff: it may have failed, still be claimed by another request, or be unnecessary because an earlier email was sent. In a reused invitation, `emailSent=true` can mean a new link was sent while the original credits stayed fixed. The create response's `invitation.emailSentAt` can lag its `emailSent` flag; use a fresh list response for the recorded timestamp. Neither the create response nor the list exposes the acceptance token. If Customer.io accepted the email but the invitee cannot find it, check the recipient address and mail filters, then ask the Organization admin to investigate delivery with support. A repeat POST for an already emailed pending invitation will not send another link. Do not manufacture a link or report confirmed inbox delivery from either field.

If a create response is missing or unusable, **read before retrying**: call `GET /organizations/{organizationId}/invitations` with both optional arguments omitted, follow every `nextCursor`, and match the normalized email. Inspect each match's `id`, `status`, `createdAt`, `credits`, and `emailSentAt`. A pending invitation may have been created or emailed despite the lost response; its credits cannot be changed by repeating the POST, and another POST may resend if its email was not handed off. Recheck if a send may still be in progress. Accepted or expired records are history: another POST can make a new offer, so confirm that intent before sending it. If every page has no match, verify access and credits, then confirm whether to send the offer. If the list is unavailable or inconclusive, report the outcome as unknown and wait for a reliable read; do not automatically retry.

The invitee opens the email link at `https://app.roboflow.com/organizations/invitations/accept`, signs in with an account whose **verified** email matches the invitation, chooses a workspace name and URL, and accepts. If the email is unverified, they should open Roboflow's verification email, then reopen the invitation link. A mismatched account must sign out and use the invited email; an expired link needs a new invitation. An `accepted` status and `workspaceId` show that acceptance committed, but do not prove workspace setup finalized. If the acceptance page says setup did not finish, the same invitee should use **Finish Setup** on that page; it completes the existing workspace rather than creating another. Open the workspace only after setup succeeds.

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

## Workspace API Key Management

See [api-key-management.md](api-key-management.md) for creating and managing **workspace** API keys via REST, MCP tools, and the Python CLI — including scoped keys, key rotation, and the publishable key. Those tools do not create or rotate the Organization bearer key above.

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
