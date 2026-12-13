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
| Project Browse | `universe.roboflow.com/{owner}/{project}/browse` | Select images to clone; this is the registered project's Browse tab, not Universe's general `/browse` directory |
| Dataset version | `universe.roboflow.com/{owner}/{project}/dataset/{version}` | Version details, splits, download |
| Model | `universe.roboflow.com/{owner}/{project}/model/{version}` | Try model, metrics, deploy snippet |

## Searching Universe

### MCP Tool

When the user supplies a Universe project link such as `https://universe.roboflow.com/{owner}/{project}`, keep that exact owner and project. Call `projects_get(project_id="{owner}/{project}")` to read the public project. For a link naming a version, such as `/dataset/{version}` or `/model/{version}`, also call `versions_get(project_id="{owner}/{project}", version_number={version})`. If the exact project or version is unavailable, say that the supplied link could not be resolved and ask the user to check it. Do not replace it with a similarly named result from search.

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

For a full dataset copy, open the Universe project page and choose **Fork**. A fork creates a new project in the chosen workspace; it is separate from cloning selected images into an existing project. Use a logged-in account with access to the destination workspace. After the fork finishes, you can rename classes, change images, generate versions, and train models. Check the copied count before describing a fork as complete.

For an MCP fork, call `projects_fork` with either the Universe project `url` or its
`source_project` slug; use the exact URL when the user supplied one. The response
queues the copy and returns a `taskId`; it does
not confirm that any images were copied. Poll `async_tasks_get(task_id=taskId)`
until `status` is `completed` or `failed`. A destination with upload screening can
remain pending while each image receives a verdict. Rejected or failed images are
excluded, as are images still without a verdict after a day. A `completed` task
can leave a partial copy, and a `failed` task may also have copied some images.
Check the task result and use `projects_get` to compare the destination image
count with the expected source count before describing it as a full copy. If
the counts cannot be verified, report the copy as unverified. The fork enqueue
response's `url` is a task polling URL, not a destination project page. If the
completed task result gives a destination project URL, follow that URL. Otherwise
read the new project and use its destination URL slugs; do not build a project
link from the source or the polling URL.

## Cloning selected images into an existing project

Open the **registered Universe project's Browse tab** at `https://universe.roboflow.com/{owner}/{project}/browse`, select the desired images, then choose **Clone Images > Clone Selected**. In the dialog, choose a destination workspace and an **existing** project, then choose **Import images and annotations** or **Import raw images only**. The website starts with annotations selected; the underlying clone API defaults to raw images when `keepAnnotations` is omitted. There is no MCP selected-image clone tool; guide this website flow separately from `projects_fork`, which copies into a new project.

Before the user confirms, identify the public source project, selected images or count, destination project, and annotation choice. Cloning creates or reuses images in the destination workspace, adds project membership and tags, may copy annotations into the destination annotation group (which other projects can share), and changes the project's image, class and split counts. It creates a batch and may create an annotation job. The destination needs upload permission. Preserving annotations requires matching project types and, for classification projects, the same single-label or multilabel setting. If classification mode cannot be checked, let the website validate it before promising a labeled copy. If types or classification modes differ, offer **Import raw images only**. An oriented-object-detection destination rejects cloning even raw images. A destination workspace with active upload screening rejects a direct clone from another workspace; offer a fork instead, which screens copied images.

The all-images API request excludes restricted source images according to visibility: across workspaces, restricted images stay in their source workspace; within one workspace, only images visible to the caller are eligible. An explicitly selected invisible image, or an ID that is not a member of the public source project, is refused rather than silently skipped. If no eligible images remain, report **No Images Provided**; do not call that an empty success. If the requested count exceeds the destination's remaining image quota, no images are cloned. Check the response rather than promising the selected count will be copied.

If the clone API result is available, inspect all four result lists. `success`
contains source image IDs that were added, including IDs in
`duplicatesInWorkspace`; those images already existed in the destination
workspace and were added to this project. `duplicatesInProject` were already
in the project and were skipped. `failed` lists per-image failures. A 200
response can therefore be partial; report each count without adding
`duplicatesInWorkspace` to `success` again. The website dialog summarizes
these counts but does not give destination image IDs; if a result or count is
missing, verify in the destination rather than guessing it. An **Import raw
images only** request can retain annotations already on an image reused in the
destination workspace; do not promise to strip those annotations.

With **Import images and annotations**, `success` proves project membership,
not transfer of the source labels. A reused workspace image with annotations
in the destination annotation group keeps those labels instead of receiving
the source labels. An image without annotations or labels for the source
project's type and annotation group can be added as raw even when annotation
preservation was chosen. Check the destination image's actual annotations
before telling the user that its source labels were copied.

These source IDs are not new destination image IDs. The optional `batchId` and
`annotationJobId` identify destination records, and can open
`/{workspace}/{project}/annotate/batch/{batchId}` or
`/{workspace}/{project}/annotate/job/{annotationJobId}` respectively. Use the
destination workspace and project URL slugs from the selected destination, not
document IDs or source slugs. Open its registered project Browse page at
`https://app.roboflow.com/{workspaceUrl}/{projectUrl}/browse` (or the current
app origin) to verify membership and find the destination image IDs. Open a
resolved destination image from Browse to inspect its labels; never place a
source image ID into a destination image link. If an image cannot be matched
unambiguously, say its membership or labels are unverified. If the request
times out, returns an unusable response, or its outcome is otherwise uncertain,
inspect the destination before retrying: some images may already have been
added. If the destination cannot be checked, report the outcome as unverified.
If no images were added, explain the refusal, duplicates, or failures and let
the user choose a next step.

## Downloading a Dataset

Choose the import or export path that matches the user's destination:

| Method | When to Use |
|--------|-------------|
| Fork on the Universe project page | Training on Roboflow with a new project copied from the full dataset |
| Clone Images > Clone Selected on the project's Browse tab | Add selected images to an existing project |
| Download dataset | Local training via code snippet or ZIP file |

Supports all standard export formats (COCO, YOLO, VOC, CreateML, TFRecord, etc.).

Path for a local export: Project page > **Download Dataset**.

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

Model ID format: `{owner}/{project}/{version}` (shown on Universe model page).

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
