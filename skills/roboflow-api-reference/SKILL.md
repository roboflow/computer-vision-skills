---
name: roboflow-api-reference
description: Protocol-level facts for Roboflow REST and Inference APIs — URL patterns, auth, parameters, error codes, and SDK quick-start. For deployment strategy and Workflow execution patterns, see roboflow-inference.
---

> **For agents:** This skill is authored in [`roboflow/computer-vision-skills`](https://github.com/roboflow/computer-vision-skills). If your client already has it loaded as a skill (for example from a Roboflow plugin), use that copy. The `skill://roboflow/<name>/SKILL.md` MCP resources serve the same skills for clients that don't have them loaded.

> **Tip:** If you're connected to the [Roboflow MCP server](https://mcp.roboflow.com), prefer its tools (`projects_*`, `versions_*`, `models_*`, `workflows_*`, `images_*`, …) where available — they handle auth, pagination, and typed responses for you. The separate Organization API described in [rest-api.md](rest-api.md#organization-api) requires an Organization API bearer key; ordinary workspace MCP credentials do not authenticate it.

# Roboflow API Reference — Overview

## API Hosts

| Host | Base URL | Purpose |
|------|----------|---------|
| Platform API | `https://api.roboflow.com` | CRUD for projects, images, versions, training, upload |
| Serverless Inference | `https://serverless.roboflow.com` | Model inference + Workflow execution |
| Dedicated Deployment | `https://<name>.roboflow.cloud` | Private GPU inference (same API as serverless) |
| Self-hosted Inference | `http://localhost:9001` | Local inference server via `inference` package |

Use the `inference-sdk` Python package as the preferred client for all inference hosts. It handles auth, retries, and response parsing.

## Authentication

| Method | Where | Format |
|--------|-------|--------|
| Query parameter | Workspace Platform API and inference hosts | `?api_key=YOUR_KEY` |
| Request body | Platform API + Workflow inference | `"api_key": "YOUR_KEY"` in JSON body |
| Header | MCP server (`mcp.roboflow.com`) | `x-api-key: YOUR_KEY` (handled automatically by MCP) |
| Bearer header | Organization API (`api.roboflow.com/organizations`) | `Authorization: Bearer <Organization API key>`; workspace keys do not work |

Ordinary API keys are workspace-scoped. Get yours from **Workspace Settings > API Keys** in the Roboflow dashboard (`app.roboflow.com/{workspace}/settings/api`). Personal API keys are at `/settings/account` → API Keys tab. Organization admins create the separate Organization API key in the Organization dashboard when invitations are enabled.

## SDKs

| SDK | Install | Primary Use |
|-----|---------|-------------|
| Python (`inference-sdk`) | `pip install --upgrade "inference-sdk>=1.13.0"` | Inference via `InferenceHTTPClient`, live Cloud Streaming sessions via `CloudStreamingClient` |
| Python (`roboflow`) | `pip install --upgrade "roboflow>=1.8.0"` or `pip install --upgrade "roboflow-slim>=1.8.0"` | Upload, training, project management, camera and job management via `workspace.cloud_streaming` |
| JavaScript (`@roboflow/inference-sdk`) | `npm install @roboflow/inference-sdk@^0.5.0` | Browser previews with `cloudStreaming.useStream()` and a server proxy |
| JavaScript (`roboflow.js`) | Browser script tag | Real-time on-device web inference |
| iOS (Swift) | CocoaPods/SPM | On-device mobile inference |

### Python inference-sdk Quick Start

```python
from inference_sdk import InferenceHTTPClient

CLIENT = InferenceHTTPClient(
    api_url="https://serverless.roboflow.com",  # or dedicated URL, or localhost
    api_key="YOUR_KEY"
)
result = CLIENT.infer("image.jpg", model_id="your-project/1")
```

### Python roboflow SDK Quick Start

```python
import roboflow

rf = roboflow.Roboflow(api_key="YOUR_KEY")
project = rf.workspace("my-workspace").project("my-project")

# Upload
project.upload(image_path="image.jpg", split="train")

# Inference
model = project.version(1).model
result = model.predict("image.jpg", confidence=40).json()
```

## Host Selection Guide

| Task | Host to Use |
|------|-------------|
| Run model inference | `serverless.roboflow.com` |
| Run Workflows | `serverless.roboflow.com` |
| Upload images | `api.roboflow.com` |
| Manage projects/versions | `api.roboflow.com` |
| Start training | `api.roboflow.com` |
| High-throughput / SLA inference | Dedicated deployment URL |
| Air-gapped / on-prem inference | Self-hosted `localhost:9001` |
| Real-time video / webcam / RTSP | Use [Cloud Streaming](https://docs.roboflow.com/deployment/roboflow-cloud/cloud-streaming/quickstart.md) for cloud inference. Use WebRTC inference only for explicit self-hosted or edge targets. See [HTTP and SDK examples](skill://roboflow/roboflow-inference/cloud-streaming.md). |

## Rate Limits

- Serverless API: rate limits vary by plan
- Upload limits depend on the transfer method; see [Uploading Data](../roboflow-data-management/uploading-data.md).

## Related Pages

- `skill://roboflow/roboflow-api-reference/inference.md` — inference URL patterns, request/response formats
- `skill://roboflow/roboflow-api-reference/rest-api.md` — platform REST API endpoints (CRUD, upload, training, Cloud Streams stream groups and multi-camera jobs) and the separate Organization API (bearer authentication, workspace invitations, pagination)
- `skill://roboflow/roboflow-api-reference/api-key-management.md` — creating and managing API keys via REST, MCP tools, and Python CLI. **When creating a key, scope it to least privilege** if the workspace has Advanced API Keys; if not, tell the user scoped keys are an Enterprise feature.
