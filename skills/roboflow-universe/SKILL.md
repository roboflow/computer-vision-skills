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
| Model version reference | `{result.url}/model/{version}` | Derive only from a verified `modelVersions[].version`. The current Universe route redirects to the project page, so this URL does not keep a particular model selected. Use the entry's `model_id` for inference. |

## Searching Universe

### MCP Tool

When the user supplies a Universe project link such as `https://universe.roboflow.com/{owner}/{project}`, keep that exact owner and project. Call `projects_get(project_id="{owner}/{project}")` to read the public project and its full current class list; check that the returned project is public. For a link naming a version, such as `/dataset/{version}` or `/model/{version}`, also call `versions_get(project_id="{owner}/{project}", version_number={version})` to check that dataset version. When the user wants a model from an exact project or model link, call `universe_search(query="{owner}/{project}", result_type="model")`, require `result.url` to name that same owner and project, and, for a model link, match the requested number to `modelVersions[].version`. A numeric project slug needs a three-part query: `universe_search(query="{owner}/{numeric-project}/{requested-version}", result_type="model")` for a model link, or `query="{owner}/{numeric-project}/1"` for a project link. The final segment disambiguates the API lookup; it does **not** select or prove a model or dataset version. The two-part numeric query can resolve an unrelated public project as a legacy `{project}/{version}` ID. Discard any hit whose `url` differs from the exact project; for a numeric slug, use the three-part query. If a matching inventory still cannot be read, report the model inventory as **unverified**, even if `projects_get` found the project. `versions_get` proves a dataset version exists; it does not prove a model is deployable. If a read is refused, report the access problem. If the exact project or named dataset version is genuinely absent, say which lookup failed and ask the user to check the link. Never replace it with a similarly named search hit.

Use `universe_search(query="hard hat detection construction site", result_type="model")` to discover models when the user asks for alternatives or describes a topic without an exact project link. Use `result_type="dataset"` for dataset discovery. Omitting `result_type` searches projects without requesting the model-version inventory, so do not use that default to choose a runnable model. The tool's other defaults are `limit=12` and `page=1`; page through results when needed.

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
| Model metrics | `modelVersions[].metrics` when available | Evidence from that model's own validation images; test the model on the intended media before recommending it |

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

Fork = copy a Universe dataset into your workspace (no download/re-upload needed). It creates a workspace project and copies its images and annotations. Ask the user before starting that bulk copy or a paid training job; identify the destination workspace and source project first.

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

### Select a runnable version

For `universe_search(result_type="model")`, inspect each result's `modelVersions` before recommending it. These entries come from the public model inventory: deployable finished trainings or successful uploads (excluding NAS parent searches), a supported task type, and a positive dataset version. An empty `modelVersions` on the **matching** project means no eligible deployable model was found; a missing or unusable inventory means deployability could not be verified. An entry without a nonempty `model_id` is unusable. Neither `modelCount`, `latestModelVersion`, nor `latestVersion` proves a runnable model. `latestVersion` can be the newest **dataset** version with no model. Use the selected entry's **exact** `model_id` for inference or a Workflow; it can be `{project}/{version}` or `{workspace}/{model-slug}`, and several models can share one dataset version. Do not reconstruct an ID from the project URL or version number.

Check the task type, target classes, runnable version, license where relevant, and fit to the user's images or video (camera angle, lighting, scale, domain). Search `classes` contains at most 20 current project classes; compare its length with `classCount`. If fewer classes are shown, absence of a target class does not rule out the model: use `projects_get(project_id="{owner}/{project}")` for the full **current project** class list. Even a match there does not establish which classes a particular model version learned. Treat version-specific class coverage as unverified until version-specific evidence or a representative inference supports it; if the full current list lacks a target class, explain the mismatch without claiming proof about an older model. Compare each candidate's `modelType`, `modelFamily`, reported `trainedAt`, `datasetResize`, and available `metrics`. Missing metadata is unknown. `datasetResize` records dataset preprocessing, not a verified inference input shape or measured speed. A model's metrics come from **that version's validation images**; `result.images` is the project's current image total, not that version's training or validation count. Different datasets or validation splits do not give directly comparable scores.

The browser agent's `modelQuality` selects a task-appropriate headline metric for the selected version: 0.7 or higher is labeled strong, 0.5 to below 0.7 fair, and below 0.5 low. `rankByQuality` displays scored projects with at least 200 current images first (higher headline score first), then scored projects below 200 images, then unscored projects. A project below 200 images makes its validation score especially uncertain; an unscored model has unknown quality. This is display order, not proof that a high-ranked model suits the user's media. If task, classes, and version fit, offer a sample inference on representative media. For an image-compatible model, use `models_infer(model_id="<exact listed model_id>", image="<user-supplied HTTPS URL or base64>")` on an image or video frame; its default confidence and overlap are 0.5. This returns JSON predictions, not an annotated image or video result. Empty predictions mean none were returned for that sample and threshold, not that the model has no learned classes; an unreadable or refused sample proves nothing about quality. For action recognition or another task needing temporal context, a still frame cannot test the task: verify a compatible video Workflow and preview path in `skill://roboflow/roboflow-inference/workflows.md` before proposing a clip test. Report the predictions and limitations before recommending deployment or saving a Workflow. A sample inference reads the model and media; saving a Workflow can change its shared graph, and running it can invoke its sinks. Inspect that Workflow and get the user's agreement before editing it. A deployment may create resources or replace a project's shared serving model; inspect the target and get agreement before changing it. If the evidence cannot distinguish candidates, say so and propose a task-compatible sample test instead of ranking by raw scores across datasets. If no suitable result remains, say **no reliable candidate was found** and explain the mismatch or missing evidence.

For an exact model link, preserve its owner, project and requested version. If the **matching project's readable** `modelVersions` has no entry for that version, report **no deployable candidate for the requested version**; an existing dataset version or `modelCount` is insufficient. If the matching inventory was not returned, say it could not be verified instead. If several entries share the version, compare their exact IDs and metadata and ask which architecture or model ID the user means if they remain ambiguous. Form a version reference from the authoritative project `result.url` plus `/model/{verified version}` only after finding a matching entry. The current Universe route redirects that reference to the project page; describe it as a project link, not a model page that retains the selected version. Give the exact `model_id` separately for a sample inference.

The browser agent's `searchUniverseModels` returns `status: "not_found"` when its exact pasted project link misses, and `"no_trained_model"` with exact project details when it resolves the project but finds no trained model. For a numeric project slug, its link parser can lose exact lookup semantics and return broad-search results or `no_results`; neither resolves the named project. Verify it with `projects_get` and the three-part MCP query above. For a verified `not_found`, ask the user to check the link. For `no_trained_model`, explain that no deployable model was found for that project and offer to inspect its dataset or fork and train it if the user wants. `no_results` for a broad search means no matching model was found; offer a more specific task or class query if the user wants another search. `error` means search was unavailable and is not evidence that no model exists. The MCP `universe_search` returns raw API results rather than these browser-agent statuses: verify exact identity against `result.url` and use `projects_get` if a named project is absent from the model results. If an unfiltered search omits `modelVersions`, query again with `result_type="model"`; if a model-filtered response still omits the inventory, state that runnable versions could not be verified instead of repeating the same call. On an access or inference refusal, report the refusal and the required access or input; do not recast it as an empty search or blindly retry. Do not turn a similar broad-search hit into the named project.

### Direct Inference via Workflows

1. Create a Workflow in Roboflow
2. Add a model block
3. Switch to **Public Models** tab
4. Paste the selected `modelVersions[].model_id` from the search result
5. Click **Use model ID**

Use the exact listed model ID. A registered model may have `{workspace}/{model-slug}` form; a legacy version model may have `{project}/{version}` form.

### Checkpoint Training

Fork the dataset, then train your own model using the forked data. Use a Universe model's architecture as a starting point via Roboflow Train.

### Available Training Metrics

`modelVersions[].metrics` can contain `map`, `precision`, `recall`, `accuracy`, `val_mean_iou`, and `f1`, depending on the model. Detection and instance segmentation commonly lead with mAP, classification with accuracy, semantic segmentation with mean IoU, and action recognition with F1. Missing values are unknown, not zero. These are training validation results, not measured performance on the user's media.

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

Returns project information including `url`, `type`, `classes`, `images`, `modelCount`, and `latestVersion`. With `result_type="model"`, also inspect `modelVersions[]` (`version`, exact `model_id`, `modelType`, `modelFamily`, `trainedAt`, `datasetResize`, `metrics`) and `latestModelVersion`; do not select a model from `latestVersion` alone.

## Related Skills

- `skill://roboflow/roboflow-data-management/SKILL.md` — managing datasets after import
- `skill://roboflow/roboflow-training-and-evaluation/SKILL.md` — training on forked data
