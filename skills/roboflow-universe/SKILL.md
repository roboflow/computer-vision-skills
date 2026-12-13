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
| Selective clone | `universe.roboflow.com/{owner}/{project}/browse?clone=true` | Signed-in browser selection and Clone Images > Clone Selected |
| Full fork | `universe.roboflow.com/{owner}/{project}/fork` | Signed-in whole-dataset fork |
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

## Sampling a public dataset

The signed-in product Agent's `universe.images` and `universe.preview` support **object detection, classification, instance segmentation and keypoint detection** sources. Exclude other source types from sampling and selective-clone recommendations; a supported whole fork is a separate option. Resolve a user-supplied Universe URL directly with `universe.dataset({url})`, then use its canonical `dataset.source.projectId` (and `versionId` when supplied), returned `reference` and `contextId` for later calls. Do not replace an unavailable exact source with a search result. `universe.images({reference})` defaults to `startingIndex:0`, `pageSize:6` and `seenImageIds:[]`; use `expectedContextId` and `nextStartingIndex` on subsequent pages. An unknown annotation group, stale context, unavailable search, or unsupported filter establishes no usable selection; refresh the source and selection before proposing an import. An empty page can be a deduplicated page, so continue with `nextStartingIndex` when present; a page or search-index count is not proof of exhaustive coverage. Samples and clones use current raw source images, not a version export; version settings do not prove transforms in those pixels. Samples follow mutable search order, not random or representative sampling.

Classification saved labels are image-level `labels[group]` values. `annotated_class` filtering can match a present or absent saved class; `explicit_negative` is unavailable for classification. Missing labels or an absent class do not prove visual absence. `universe.preview({source,imageId})` returns `unavailable` for classification because there is no shape overlay: read classes from `universe.images` and inspect `thumbnailUrl` if visual relevance matters. For the other supported types, a saved-annotation preview may render boxes, polygons, masks or keypoints; unsupported shapes may be omitted. Inspect its `imageUrl` and report only the annotations actually rendered. An unavailable or empty preview is not a visual assessment.

## Choosing a copy path

**Browser selection:** In a signed-in Universe project, **Download Dataset > Train from a portion of this dataset** opens `https://universe.roboflow.com/{owner}/{project}/browse?clone=true`. Select images, then **Clone Images > Clone Selected**; the menu keeps Clone Selected disabled until images are selected. The **Train a model with this dataset** full-fork option goes to `/{owner}/{project}/fork`, but appears only when `canFork` accepts the dataset's `totalImages` (or `images`) under the user's plan source limit. When it does not appear, the dialog offers the partial-clone route; that route does not copy the full dataset.

**Signed-in product Agent:** `universe-clone.start` can copy an exact `selected` image list, `filtered` saved-annotation matches or `all` eligible images into an **existing** authorized project. It is a background import, distinct from browser Clone Selected. Use `selection:{mode,reference,contextId,...}`, `destinationProjectId` and `labelPolicy:'preserve_existing'`. `selected` requires the selected `imageIds`; `filtered` and `all` can use positive `maxImages`, which is an upper bound; if omitted, they cover all eligible matches. Reuse the research `reference` and `contextId`; `all` requires an unfiltered reference. Agree explicitly with the user on the source, scope or quantity, label preservation and destination before starting. Creating a destination project, changing its classes or other shared settings requires its own approval. The start and execution both recheck a public source, destination write access, and compatibility. The destination must have the same task type; classification also needs the same single-label, multi-label **or anomaly-detection** kind. This path preserves source labels, does not rename existing classes, and may make a new image record even if identical bytes already exist in the workspace. Do not infer browser deduplication here.

For keypoints, the agent clone adds missing class skeletons to the destination before copying images. An existing class must match active point IDs, names and lines; a conflict refuses before any images are copied. Choose a new compatible project or a distinct whole-dataset fork. A later failure or partial copy can still leave newly added skeleton metadata; inspect the destination before another operation. The agent excludes media invisible to the public clone context and previously excluded frozen selections before counting the requested quantity. A selected image that disappears or stops matching fails the frozen selection before image copy. Destination capacity is checked against the intended count before copying. If no eligible images remain, a completed task can still have `counts.intended=0` and `counts.copied=0`; report zero copied and seek a new scope before substituting images.

`start` returns `taskId`, `projectId` and `queued`, `existing` or `launch_unconfirmed`, never a copied-image count. On an uncertain launch, recover **the same** `taskId` with `universe-clone.getStatus({taskId})` and paged `universe-clone.getResults({taskId,after?})`; omit `after` for the first page and follow `nextCursor` to the end. Do not start another action. Read terminal `result.counts` (`intended`, `copied`, `already_present`, `conflict`, `failed`), `selectionFrozen`, `outcome` and per-image `sourceId`, `destinationId`, `labels`, `added` and `reason`. `completed` can be partial; `requestedMaxImages` is an upper bound, not the copied count. A failed or incomplete task may have side effects. Do not automatically rerun or proceed to merge/version preparation on a partial or uncertain result. For “more N images” in `all` or `filtered` mode, use `excludeTaskIds` for **all** prior frozen selections from this source in the same conversation, including failed or partial selections; excluded failures need a separately agreed retry. The input accepts at most 20 task IDs and selected mode accepts no exclusions. If more than 20 must be excluded, ask for a newly agreed exact selection or another safe scope instead of dropping older exclusions and repeating images.

**MCP whole fork:** `projects_fork(url="https://universe.roboflow.com/{owner}/{project}")` starts a whole-project fork into a new project; it has no selective-clone mode. `source_project` is an alternative slug when the full URL is unavailable. Its queued `taskId` and `url` (an async-task polling endpoint) are not a completed copy or destination page. Poll `async_tasks_get(task_id=taskId)` through `completed` or `failed`. Use the **terminal result's** destination `id` as `projects_get(project_id=...)` when available; if it gives a project `url`, open that URL and derive its workspace/project slugs for `projects_get`. Never turn the enqueue URL, source ID or task ID into a destination link. Compare destination image counts with the expected source count. Screening may delay the fork and exclude rejected, failed or unresolved images; even a failed fork may have copied some. A fork can carry annotations, while images without matching source labels remain raw. If the result lacks a usable destination reference or counts, report the copy as unverified. Do not repeat a successful or uncertain copy without checking the destination.

## Browser Clone Selected requirements and results

The browser requires a public source, an existing destination project with upload permission and a nonempty eligible selection. Its dialog initially selects **Import images and annotations**; the underlying endpoint defaults omitted `keepAnnotations` to `false`, so a direct caller must specify it to preserve labels. With annotation preservation, source and destination task types and classification single/multi-label settings must match. **Import raw images only** can cross those types, but carries no source labels; a reused destination image can retain its existing labels. An oriented-object-detection destination rejects either choice. If the user has no destination project, create one with their agreement first. Restricted source media is excluded from a cross-workspace all-images clone according to visibility; an explicitly selected invisible or nonmember image is refused. If nothing eligible remains, the endpoint returns **No Images Provided**, not a successful empty clone. Cross-workspace direct cloning into a destination with active upload screening is refused; choose an eligible destination or a separately approved agent clone or whole fork. When the requested count exceeds remaining destination image quota, preflight refuses with no images cloned.

An HTTP 200 can be partial. Read `success` (images added to the project), `duplicatesInWorkspace` (already in that workspace **and added** to the project), `duplicatesInProject` (already in the project and skipped), and `failed` (per-image failures). These lists contain **source image IDs**; a newly created destination image can have a different ID. `success` includes workspace duplicates, so do not add the first two counts together or claim each success made a new record. With annotation preservation, project membership does not prove source labels transferred: a workspace duplicate can retain existing destination-group labels, and a source image lacking type-specific labels can be added raw. Verify destination annotations before claiming a labeled copy. Use the **destination workspace and project URL slugs** from the selected project, not source slugs or document IDs, at `https://app.roboflow.com/{destination-workspace}/{destination-project}/browse` to inspect membership and labels. After a partial or uncertain browser response, inspect that page and the four result lists before a deliberate retry; some images may already have been added.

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
