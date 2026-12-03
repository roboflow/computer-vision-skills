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

Image limits: max 20 MB, max 16400x10900 px. Duplicate images are skipped.

## Versions

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/{workspace}/{project}/{version}` | Get version details |
| POST | `/{workspace}/{project}/generate` | Generate a new dataset version |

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

| Status | Meaning |
|--------|---------|
| 401 | Missing or invalid `api_key` |
| 403 | Not authorized for this resource |
| 404 | Project/version not found |
| 409 | Duplicate image (skipped) |
| 413 | Image exceeds size limits |
| 422 | Validation error (missing/invalid required fields) |
| 423 | Folder usage paused |
