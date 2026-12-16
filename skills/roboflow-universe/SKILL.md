---
name: roboflow-universe
description: Search Roboflow Universe for public computer vision datasets and pretrained models. Compare object detectors by class coverage, available model versions and license. Use public project links to inspect, fork or export datasets.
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
| Model version | `universe.roboflow.com/{owner}/{project}/model/{version}` | Can redirect to the project. Verify the model ID in the returned inventory. |

## Searching Universe

### MCP Tool

Keep the exact owner and project from `https://universe.roboflow.com/{owner}/{project}`, including numeric slugs. Read `projects_get(project_id="{owner}/{project}")` and verify the returned identity. For `/dataset/{version}` check `versions_get`. For `/model/{version}` also match a runnable entry in [the model inventory](#using-a-universe-model). If the link cannot be verified, ask before substituting a similar project or version.

Use `universe_search` to discover datasets/models when the user asks for alternatives or describes a topic without an exact project link. Pass a descriptive query (e.g. "hard hat detection construction site").

When someone must **choose a dataset after seeing it** (previews, classes, license, image counts), share the Universe links from the results so they can browse the listings before deciding.

For “find a pretrained detector for people and forklifts,” try `universe_search(query="warehouse object detection class:person,forklift", result_type="model")`. Check both labels in each candidate and verify a runnable `model_id` in `modelVersions`. Compare the returned project links, classes and license information, flagging missing terms. If only partial matches are available, say which class is missing. A comparison alone requires no fork, training or endpoint change.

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

For a subset, select images at `https://universe.roboflow.com/{owner}/{project}/browse?clone=true` and choose **Clone Images → Clone Selected**. Confirm the selection, license and an existing destination with upload permission and room for the images. Preserving annotations requires matching task types and classification modes. Raw import can keep existing destination labels. Oriented detection destinations and cross-workspace direct clones into screened destinations are unsupported.

Check the result by source ID. Workspace duplicates added to the project count as imports, project duplicates were skipped and failures may coexist with successes. Verify destination labels separately. For keypoints, check skeleton compatibility before an Agent clone. For classification, inspect saved image-level labels. Missing labels provide no evidence of visual absence. MCP `projects_fork` copies a whole project.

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

### Direct Inference via Workflows

1. Create a Workflow in Roboflow
2. Add a model block
3. Switch to **Public Models** tab
4. Paste the model ID from the Universe model page (copy icon at top)
5. Click **Use model ID**

Use `universe_search(query=..., result_type="model")` and copy the exact `modelVersions[].model_id` for the matching project and version. A registered model may use `workspace/model-slug` and a version model may use `project/version`. The latest dataset version can lack a model. Verify the owner, project, task and class list, especially for numeric slugs or truncated results. A model link can redirect to the project page. Keep the requested version and ask before substituting another.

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

Check the result URL, task, class count and license. If the class list is truncated, inspect the exact project. For model searches, inspect `modelVersions` and `latestModelVersion` independently of `latestVersion`.

## Related Skills

- `skill://roboflow/roboflow-data-management/SKILL.md` — managing datasets after import
- `skill://roboflow/roboflow-training-and-evaluation/SKILL.md` — training on forked data
