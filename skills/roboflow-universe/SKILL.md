---
name: roboflow-universe
description: Use when searching for or using public datasets/models on Roboflow Universe (universe.roboflow.com), the open repository of 1M+ computer vision datasets and 50K+ pre-trained models.
---

> **For agents:** This skill is authored in [`roboflow/computer-vision-skills`](https://github.com/roboflow/computer-vision-skills). If your client already has it loaded as a skill (for example from a Roboflow plugin), use that copy. The `skill://roboflow/<name>/SKILL.md` MCP resources serve the same skills for clients that don't have them loaded.

# Roboflow Universe

Open repository of 1M+ computer vision datasets and 50K+ pre-trained models at `universe.roboflow.com`.

## URL Patterns

| Page | URL | Content |
|------|-----|---------|
| Home | `universe.roboflow.com` | Search, trending projects, categories |
| Project | `universe.roboflow.com/{owner}/{project}` | Overview, classes, metrics, license, fork |
| Images | `universe.roboflow.com/{owner}/{project}/browse` | Browse images with annotations |
| Dataset version | `universe.roboflow.com/{owner}/{project}/dataset/{version}` | Version details, splits, download |
| Model overview | `universe.roboflow.com/{owner}/{project}` | Select an available model/version, try it, or open Deploy Model. `/model` and `/model/{version}` redirect here; the numbered redirect does not retain the version selection. |

## Searching Universe

### MCP Tool

When the user supplies a Universe project link such as `https://universe.roboflow.com/{owner}/{project}`, keep that exact owner and project. If MCP is already connected, call `projects_get(project_id="{owner}/{project}")` to read the public project. For a link naming a version, such as `/dataset/{version}` or `/model/{version}`, also call `versions_get(project_id="{owner}/{project}", version_number={version})` and compare the returned version with the requested one. Before MCP connection, verify what is visible on the public Universe overview and its model picker; do not claim an MCP read occurred. The numbered model route redirects to the overview, so retain the version from the original URL and select it there. If the exact public project or version is unavailable, report that; if an MCP read is refused and the public page cannot verify it, report the access or verification gap and ask the user to check the link or access. Do not replace it with a similarly named result from search. A dataset version alone does not prove that a runnable model exists for it.

Use `universe_search` to discover datasets/models when the user asks for alternatives or describes a topic without an exact project link. Pass a descriptive query (e.g. "hard hat detection construction site").

When someone must **choose a dataset after seeing it** (previews, classes, license, image counts), share the Universe links from the results so they can browse the listings before deciding.

### Web Search

Search is **hybrid** — combines semantic similarity with keyword matching. Use specific, descriptive queries for best results.

### Query Operators

All operators can be mixed with free-text: `fire smoke class:fire,smoke images>200 model`

| Operator | Example | Effect |
|----------|---------|--------|
| `model` | `waste detection model` | Only datasets with a trained model |
| `object detection` | `helmet object detection` | Filter by project type (also: `classification`, `instance segmentation`, `keypoint detection`) |
| `class:X` | `class:helmet,person` | Must contain these classes |
| `tag:X` | `tag:safety` | Filter by Universe tag |
| `model:X` | `model:yolov8` | Filter by trained model architecture |
| `images>N` | `images>500` | Min image count (also `>=`, `<`, `<=`, `=`) |
| `stars>=N` | `stars>=5` | Min star count |
| `views>N` | `views>1000` | Min view count |
| `downloads>N` | `downloads>100` | Min download count |
| `updated:Nd` | `updated:30d` | Updated within N days (also `h`, `w`, `mo`, `y`) |
| `sort:X` | `sort:stars` | Sort by field (stars, images, updated, downloads, views) |
| `like:dataset-url` | `like:coco` | Find similar datasets |

### Tips for Effective Queries

- Combine free-text with operators: `pothole road damage class:pothole images>100 sort:stars`
- Add `model` to only get inference-ready datasets
- Include project type keywords to filter: `helmet instance segmentation`
- Use `class:` when you know exactly what classes you need
- Use specific object names, not generic terms ("forklift in warehouse" > "vehicle")

## Evaluating a Dataset

Before forking, check these signals:

| Criterion | Where to Look | Good Sign |
|-----------|---------------|-----------|
| Class coverage | Classes list on project page | All your target classes present |
| Image count | Project overview | 500+ images per class for detection |
| Annotation quality | Browse > click individual images | Tight bounding boxes, consistent labels |
| Class balance | Project overview / health | No extreme class imbalance |
| Image diversity | Browse images | Varied lighting, angles, backgrounds |
| License | "Cite this Project" section | Compatible with your use case (see below) |
| Model metrics | Model tab (if available) | mAP > 70% suggests decent annotations |

## Licenses

Found in the "Cite this Project" section on the project page. No license listed = all rights reserved.

| License | Commercial Use | Modify | Attribution Required |
|---------|---------------|--------|---------------------|
| Public Domain | Yes | Yes | No |
| CC BY 4.0 | Yes | Yes | Yes |
| MIT | Yes | Yes | Yes (in license copy) |
| BY-NC-SA 4.0 | No | Yes (share-alike) | Yes |
| ODbL v1.0 | Yes | Yes (share-alike for DB) | Yes |
| No license specified | Assume No | Assume No | N/A |

## Forking a Dataset

Fork = copy a Universe dataset into your workspace (no download/re-upload needed).

1. Open dataset on Universe
2. Click **Download Dataset** button
3. Choose **Train a model with this dataset** (full fork) or **Train from a portion of this dataset** (partial clone)
4. Wait for the fork to finish before using the dataset in your workspace

After forking you can: rename classes, add/remove images, generate versions, train models.

**Requires:** Logged-in Roboflow account.

For an MCP fork, call `projects_fork` with either the Universe project `url` or its
`source_project` slug. The response queues the copy and returns a `taskId`; it does
not confirm that any images were copied. Poll `async_tasks_get(task_id=taskId)`
until `status` is `completed` or `failed`. A destination with upload screening can
remain pending while each image receives a verdict. Rejected or failed images are
excluded, as are images still without a verdict after a day. A `completed` task
can leave a partial copy, and a `failed` task may also have copied some images.
Check the task result and use `projects_get` to compare the destination image
count with the expected source count before describing it as a full copy. If
the counts cannot be verified, report the copy as unverified.

## Downloading a Dataset

For local/notebook training instead of Roboflow cloud training.

| Method | When to Use |
|--------|-------------|
| Train a model with this dataset (fork) | Training on Roboflow, want full data in workspace |
| Train from a portion (clone) | Want a subset or to combine with other data |
| Download dataset | Local training via code snippet or ZIP file |

Supports all standard export formats (COCO, YOLO, VOC, CreateML, TFRecord, etc.).

Path: Project page > **Download Dataset** button > choose method.

With MCP, call `versions_export(project_id="<owner-workspace>/<public-project>", version_number=1, export_format="coco")` to check or request a public version's export without forking it. Use the owner workspace and project from its Universe URL, the actual version number, and the format the user wants. The public project must remain public; a private project in another workspace cannot be exported this way.

Except for the benchmark workspaces listed below, API exports from another workspace count against the calling workspace across all its API keys and OAuth tokens. Each distinct project/version/format counts once in a window; checking an already admitted target again does not use another slot. The default cap is 100 targets per day. During a workspace's first 30 days, a weekly cap also applies: 20 for free or trial workspaces, 100 for paid workspaces. A raised `foreignExportsPerDay` cap exempts a workspace from the weekly cap and raises its daily cap. Exports of the caller's own projects do not count. The daily and weekly windows start with the first admitted export in each window.

If the API returns `429` with `foreign_export_daily_limit_exceeded` or `foreign_export_weekly_limit_exceeded`, use its `Retry-After` value (seconds until that window resets) before trying a new target again. Do not repeatedly retry a rejected export. See `skill://roboflow/roboflow-api-reference/rest-api.md` for the REST response details.

When exporting a public version through `versions_export(project_id, version_number, export_format)` or the REST API, projects owned by the `roboflow-100`, `rf100-vl`, `rf100-vl-fsod`, `rf20-vl`, and `rf20-vl-fsod` workspaces consume neither the calling workspace's daily nor weekly foreign-export allowance. The exemption follows the owning workspace; other public projects can still count against those limits.

## Using a Universe Model

### Connect an MCP client from the model overview

On `https://universe.roboflow.com/{owner}/{project}`, use the model picker to select the **exact available version and model** the user named. Check the model ID displayed for that selection before opening **Deploy Model** > **MCP** > **Install the Roboflow MCP Server**. If that version has no selectable model, report it; if several models match and the user's choice is unclear, ask which model they mean. The dialog shows the selected model ID to try after connection. A `/model/{version}` link redirects to the overview and does not select that version for you.

Choose the tab for the user's actual client. Each tab renders that client's `AgentInstallSteps` from `AgentIntegration/agents.tsx::getAgent`; follow its current steps and destination rather than treating one client's link or commands as universal:

| Client tab | Current setup path |
|------------|--------------------|
| Claude | In Claude, Customize > Plugins > Roboflow > Add. |
| Claude Code | Register the `roboflow/computer-vision-skills` marketplace, install the `roboflow` plugin, then run `claude mcp login plugin:roboflow:roboflow` and check `claude mcp list`. The extra **Add Roboflow to Claude** connector link is shown on this tab only. |
| ChatGPT | In ChatGPT, Plugins > Roboflow > Install plugin; confirm the connected account in plugin settings. |
| Cursor | In the Cursor web app, Customize > Browse Marketplace > Roboflow > Add Plugin > Sign In; confirm Plugin Connected. |
| Codex | Follow the Codex tab's **Add to Codex** link. Its setup guide uses the ChatGPT plugin installation and connected-account check shared with Codex. |
| Microsoft | Use an eligible Microsoft 365 work account with a Copilot license and Cowork plugin admin access; Plugins > Cowork > Roboflow MCP > Connect. Confirm the connection. |

Before asking the user to connect, explain that the steps install or configure the Roboflow plugin in their chosen client and authorize access to the workspace they select. On first use, complete Roboflow sign-in, choose the intended workspace, review the requested access, and select **Allow**; then check that the client shows Roboflow as connected. Opening the dialog, selecting a tab, copying steps, or installing a plugin alone does not establish the connection. Connection setup does not deploy or run the selected model or change the MCP server API. If sign-in, workspace selection, or access approval fails or is declined, report the client as unconnected and use that client's setup or access recovery; do not report a deployment.

After connection, use the exact model ID shown in the dialog for a requested one-image check: `models_infer(model_id=<displayed model ID>, image=<HTTPS URL or base64 image>)`. The ID can be a legacy `{project}/{version}` or registered `{workspace}/{model-slug}` ID; do not fabricate an `{owner}/{project}/{version}` inference ID. `confidence` and `overlap` are optional and each defaults to `0.5`. Read the returned `model_id` and JSON `result` as inference output, not as a deployment confirmation. Empty predictions mean no predictions were returned for that image at the applied thresholds; they do not show that the version is unavailable. An empty or uninterpretable result does not establish a useful prediction. If inference is refused or the selected ID is unusable, report the failure for that exact ID and check its availability or access before retrying; do not silently switch versions.

### Direct Inference via Workflows

1. Create a Workflow in Roboflow
2. Add a model block
3. Switch to **Public Models** tab
4. Paste the selected model ID copied from the Universe overview or Deploy Model dialog
5. Click **Use model ID**

Use the selected model ID as shown. Legacy version models use `{project}/{version}`; registered models may use `{workspace}/{model-slug}`.

### Checkpoint Training

Fork the dataset, then train your own model using the forked data. Use a Universe model's architecture as a starting point via Roboflow Train.

### Inference Metrics (shown on model page)

| Project Type | Metrics Shown |
|--------------|---------------|
| Object Detection | mAP, precision, recall |
| Classification | Accuracy |
| Segmentation | mAP, precision, recall |

## MCP Tool Reference

`projects_get(project_id="{owner}/{project}")` — Read the exact public project from a Universe link.

`versions_get(project_id="{owner}/{project}", version_number={version})` — Read the exact version named in a dataset or model link.

`universe_search` — Search Universe for datasets/models.

| Param | Type | Default | Notes |
|-------|------|---------|-------|
| `query` | str (required) | — | Search query text |
| `result_type` | `"dataset"` \| `"model"` \| null | null | Filter by result type |
| `limit` | int | 12 | Max results per page |
| `page` | int | 1 | Page number (1-indexed) |

Returns: name, url, type, classes, classCount, images, description, tags, license, stars, views, downloads, modelCount, latestVersion.

## Related Skills

- `skill://roboflow/roboflow-data-management/SKILL.md` — managing datasets after import
- `skill://roboflow/roboflow-training-and-evaluation/SKILL.md` — training on forked data
