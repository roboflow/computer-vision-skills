---
name: roboflow-labeling
description: Annotation tools, AI labeling features (Label Assist, Smart Polygon, Auto Label), annotation jobs, and labeling workflows in Roboflow.
---

# Labeling & Annotation on Roboflow

For manual image labeling or correction in a chat that supports MCP apps, use `annotation_editor_open` and read `skill://roboflow-apps/annotation-editor/SKILL.md`. It can open blank or already labeled images, including a batch or Auto Label selection, without moving them into an annotation job or Dataset. It opens an image editor, not the native video editor. The controls and team workflows below describe the full Roboflow website; they are not a claim that every feature is present in the chat editor.

## Annotation Tools

| Tool | Shortcut | Use Case |
|------|----------|----------|
| Drag & Select | `D` | Select, move, resize existing annotations |
| Bounding Box | `B` | Draw rectangular annotations |
| Polygon | `P` | Draw multi-point polygon outlines |
| Brush (Mask) | `U` | Paint pixel-precise mask regions (add/subtract modes) |
| Smart Polygon | `S` | SAM-powered single-click segmentation (green=include, red=exclude) |
| Label Assist | Magic wand icon | Model-assisted auto-labeling per image |
| Mark Null | `N` | Mark image as background / clear all annotations |

### Annotation Type Compatibility

| Project Type | Supported Annotations |
|--------------|----------------------|
| Object Detection | BBox, Polygon*, Mask* |
| Instance Segmentation | Polygon, Mask |
| Semantic Segmentation | Polygon, Mask |
| Keypoint Detection | Keypoints (skeleton) |
| Classification | Image-level labels only |

_*Polygons/masks auto-converted to bounding boxes for object detection._

### Multi-Select & Context Menu

Hold `Shift` + click or drag-select multiple annotations. Right-click for bulk actions:

| Action | Description |
|--------|-------------|
| Convert to Box / Polygon / Mask / Smart Mask | Change annotation type |
| Merge Masks | Combine selected masks into one (all must be masks) |
| Bring to Front / Send to Back | Reorder annotation layering |

### Other Controls

- **Undo / Redo** — standard undo/redo while in B, P, or S mode
- **Repeat Previous** — reapply last annotations in same positions
- **Zoom** — bottom-left zoom tool, supports zoom lock
- **Class Selector** — appears on annotation; type to filter/create classes

## AI Labeling Features

AI labeling jobs can consume credits. Check `autolabel_models_list` for current image Auto Label pricing. Image previews through `autolabel_preview` spend no credits; website video previews have separate costs. See `roboflow.com/credits` for other rates.

| Feature | Trigger | What It Does | Best For |
|---------|---------|--------------|----------|
| **Label Assist** | Magic wand in annotator | Runs a trained model (yours or public) on each image as you navigate | Labeling after you have a trained model |
| **Smart Polygon (SAM)** | `S` -> "Enhanced" | Segment Anything runs in-browser; hover for mask preview, click to apply | First dataset version, segmentation tasks |
| **Box Prompting** | Box Prompting tool in toolbar | Draw 1+ example boxes, model finds similar objects in image | Many identical objects per image (screws, cells) |
| **Auto Label** | Upload -> "Auto Label" or `autolabel_start` | A catalog model, trained model, or saved Workflow labels a batch; Action Recognition can label video segments | Bulk labeling for the project's annotation type |

### Label Assist Details

1. Open image in annotator -> click magic wand
2. Select model: "Your Models" tab or "Public Models" tab (star on Universe first)
3. Configure class mapping (remap model classes to project classes)
4. Predictions appear as you navigate images

### Smart Polygon (SAM) Details

1. Enable Smart Polygon (`S`) -> select "Enhanced"
2. Hover to preview mask, click to create
3. Refine: click outside mask to expand, inside to shrink
4. Toggle polygon complexity: Convex Hull / Smooth / Complex
5. Press `Enter` to accept

### Box Prompting Details

1. Draw at least one bbox example per class
2. Activate Box Prompting tool
3. Predictions appear as dotted lines; adjust confidence slider
4. Right-click false positives -> "Convert to Negative"
5. Click "Approve Predictions" to save
6. Model improves as you annotate more images in the session

**Limitation:** Best with images under 1000px; degrades on 2000px+ with small objects.

### Auto Label Details

For an image batch, call `autolabel_models_list()` first. Select an entry that is `available` and supports the project's `projectTypes`, `labelType`, and, for classification, `multilabel` setting. Read its `guidance`, `ontologyFormat`, `fixedConfidence`, class limits, and pricing. `isDefault` identifies the workspace's **object detection** default; it does not identify the segmentation or classification default. Catalog results and an explicit user choice take precedence over static examples. An unavailable entry can include `unavailableReason`; do not assume a model is usable just because its ID appears in a list.

When no model was chosen, object detection starts with GPT-6.1 Terra (`gpt-6-1-terra-boxes`) on free or trial workspaces and GPT-6.2 Sol (`gpt-6-2-sol-boxes`) on paid workspaces or when usage is unknown. Instance segmentation starts with the corresponding `gpt-6-1-terra-sam3-masks` or `gpt-6-2-sol-sam3-masks` when available; otherwise the API can fall back to `sam3-rle`. Single-label and multi-label classification start with `gpt-6-1-terra-classification` and `gpt-6-1-terra-multi-label-classification`, respectively. These are starting candidates: check the returned catalog and preview representative data before choosing.

For classification, GPT-6 Luna offers `gpt-6-luna-classification` for one class per image and `gpt-6-luna-multi-label-classification` for multiple classes. The single-label model requires 2 to 255 classes; the multi-label model permits up to 400. Both use class names or saved descriptions and report a probability per class. Set `confidence_thresholds` by output class when the acceptance threshold matters; `default_confidence` applies to all classes unless overridden. Compare previews with GPT-6.1 Terra when accuracy matters, particularly for fine-grained or similar classes. Check `available` and the catalog's limits before selecting Luna.

Preview a representative image with `autolabel_preview(project_id, model, image, ontology)` and inspect missing classes, detection counts, and block errors. The preview creates no job and spends no credits, but is rate limited. Map prompts to output classes in `ontology`, for example `{"a city bus": "bus"}`; a class-name list also works. For entries with `ontologyFormat="classes"`, only class names are used. Start the chosen model with `autolabel_start(project_id, batch_id, model, model_type="foundational", ontology=..., size_filter=...)` using the same ontology. `size_filter` optionally sets inclusive pixel bounds such as `{"minWidth": 20, "maxHeight": 400}` on each label's box; classification ignores it. Review the batch cost and ask before starting the paid job.

Quote `creditsPerImage` as the workspace Auto Label charge and `providerCreditsPerImage`, when present, as estimated additional Roboflow credits for provider usage. Their sum estimates Roboflow credits, not total cost. When the workspace uses its own provider account, that provider can bill it directly even when `providerCreditsPerImage` is zero; direct provider charges are excluded from these fields. Check `introductoryPrice` when present and use returned values rather than a fixed price. A trained Roboflow model uses `model_type="roboflow"` and its model ID, not a catalog foundation ID.

For keypoint projects, choose a catalog entry whose `projectTypes` includes `keypoint-detection` (such as `gemini-4-argon-keypoints`, when available), or use a trained keypoint model with `model_type="roboflow"`. The target classes need project skeletons. Preview retains each predicted keypoint's name, coordinates, and confidence. `keypoint_confidence_threshold` applies to trained keypoint models, not catalog keypoint models.

For Action Recognition, use a batch of uploaded videos and call `autolabel_start(project_id, batch_id, model="video-segment", model_type="foundational", ontology={"a person jumps": "jump"})`. Skip the image catalog and image preview. The ontology's values must be existing project classes; `model_options={"sampleFps": 4}` can set the sampling rate (0.5 to 12, default 8). A job labels every video in the batch, at most 50 videos of at most 30 minutes each. It replaces existing segments, while videos with frame annotations keep those annotations and receive no segments. Only `ontology`, `model_options`, `reviewer_email`, and `business_context` apply to video jobs.

For Label by Example, first check `takesReferenceExamples` in the catalog. Only supported models accept `reference_examples` on `autolabel_preview` and `autolabel_start`: supply up to 10 image IDs from the same project's Dataset, each already labeled with boxes for the target classes. Find candidates with `images_search(project_id, in_dataset=true, class_name=...)`. With examples, use one prompt per class. Preview with the same examples before starting. A batch or review image does not qualify; the API can return `REFERENCE_EXAMPLE_NOT_FOUND` or `INVALID_REFERENCE_EXAMPLES`.

For a saved Workflow on an image batch, use `workflows_list` to get its URL slug and `workflows_get` to inspect its outputs. Call `autolabel_start` with that slug as `model`, `model_type="workflow"`, required `workflow_output` (the predictions output), and required `class_mapping={"workflow class": "project class"}`. Unmapped Workflow classes are dropped. Optional `workflow_inputs` supplies non-image inputs; `workflow_image_input` names the image input if it is not `image`. Do not put that image input in `workflow_inputs`: Auto Label supplies each batch image. Set `confidence_thresholds` for every mapped project class, or use `default_confidence` (0.5 when omitted). The job runs the published Workflow version. `autolabel_preview` accepts catalog models only; use `workflows_run` on a sample image to inspect Workflow predictions. A folder-scoped OAuth connection cannot start Workflow or trained-model jobs; use a workspace API key connection when the API returns `FOLDER_SCOPED_TOKEN_REFERENCE`. Workflow Custom Python blocks can write to external services, so inspect the Workflow before starting it.

Poll `autolabel_job_get(autolabel_job_id)` using the returned `jobId`. For image jobs, inspect each settled subjob's `numImagesLabeled`, `numImagesFailed`, and `failedImageIds` when present. Report confirmed labeled and failed counts separately from unresolved work, which may still be pending, stopped, or undetermined. Missing counters remain unknown; do not infer them from subjob status. The failed ID list is capped at 100 across the job, so it may name fewer images than `numImagesFailed`; do not call it complete unless the counters establish that. Neither terminal job status nor `numImagesSentBack` proves that every requested image was labeled.

For video jobs, inspect each video's status, `windowsFailed`, `unanalysedIntervals`, `truncated`, and `preserved`; a job can finish while some videos fail or remain partly labeled.

For an uploaded OWLv2 model, use an object-detection project and call
`autolabel_start(project_id, batch_id, model=<uploaded ID>, model_type='roboflow', ontology={'a city bus': 'bus'})`.
The ontology maps each **text prompt to its output class**; supply a nonempty
prompt and class for each label. Unlike fixed-class trained models, uploaded
OWLv2 has no classes to fall back on, so omitting prompts fails. It produces
bounding boxes, not segmentation masks. The server detects the uploaded model
type; do not set a `textPrompted` flag in `model_options`.

For catalog foundation models, call `autolabel_models_list` before choosing a
model and read both pricing fields as described above. This list describes
catalog models, not uploaded models.

### Video Auto Label

For an Action Recognition project, select at least one action from its project classes. Each action has one optional description of what happens in the video. In the website, skipping an action removes it from this run without deleting the project class; a newly typed action becomes a project class when the preview runs, or when the job starts if no preview ran. Existing action names cannot be renamed in that selector. Edited descriptions are saved to the project when the job starts. Check with the user before adding project classes or changing shared descriptions.

The website's video preview runs on a selected interval of one video, up to 30 seconds, and shows predicted segments in action lanes on the timeline. It is a paid preview that saves no labels, so ask before running it. Select the actions and Sample FPS first; changing either makes the preview out of date. The site can start without a preview if no video has a known duration. MCP `autolabel_preview(project_id, model, image, ontology)` is image-only and cannot run this video preview; do not pass it a video or treat an image preview as evidence of segment quality.

For MCP, call `autolabel_start(project_id, batch_id, model="video-segment", model_type="foundational", ontology={"a person jumps": "jump"}, model_options={"sampleFps": 4})` with descriptions mapped to existing project classes. Omitting the ontology uses all project classes and their saved descriptions; include only the intended actions to limit this run. Sample FPS accepts 0.5 to 12 and defaults to 8. Higher FPS can catch faster actions, but samples more frames, takes longer, and costs more; the website applies the same rate to its preview and job. Sampling uses a grid from the start of each video, so overlapping preview intervals and the job select the same frame times. The job writes time segments for every video in the batch and replaces existing segments; videos with frame annotations retain those annotations and receive no segments. Inspect each video's result with `autolabel_job_get` before reporting completion.

## Annotation Workflow

```
Upload -> Batch (Unassigned) -> Assign Job -> Annotating -> Review -> Dataset
                                                  ^                    |
                                                  |--- Rejected -------|
```

### Batches

Each upload creates a batch. Batches track images through the pipeline.

| Column | Status |
|--------|--------|
| Unassigned | Uploaded, not yet assigned |
| Annotating | Assigned to labeler, in progress |
| Review | Submitted for review (paid plans) |
| Dataset | Approved and ready for version generation |

Batches can only be deleted from Unassigned. Move back first if needed.

### Jobs & Assignment

- Assign a batch (or subset) to one or more team members
- Unassigned images in a partially-assigned batch split into a new batch
- Add labeling instructions before assigning ("Add Instructions" -> "Edit")
- Labelers receive notifications when assigned

### Review Mode

For an Action Recognition job in Review, open its video in the Roboflow website's native video editor. The reviewer can approve or reject the video with the on-screen controls or `A` / `R`, and undo a decision with Undo or `U`. The editor waits for pending video annotation saves before applying a decision. A failed save prevents the decision; resolve it before retrying. The reviewer can continue to the next video after a decision.

Review changes the video's status within its job: `approved`, `rejected`, or `annotated` after Undo. It does not itself accept the video into the Dataset. Accepting reviewed work into the Dataset is a separate job action; rejection marks work for rework.

The signed-in website's `listJobSources` and `listBatchSources` admit a project member with `dataset.annotate`, or `update_label` for a classification project. They require read access to **every** folder named by the project's `group` and `projectGroupId`, when present. Assignment to the job is not required for this roster read. Their `sources[].id` values are caller-visible Source IDs in the known job or batch. These are website session routes, not MCP tools, and reading a roster does not grant editor or review access.

The external MCP job roster has a stricter gate. `annotation_jobs_images_list(project_id, job_id, limit=50, after=None)` requires `annotation-job:read` and workspace `view_all_jobs`; `annotation_jobs_get` needs the same external read gate and returns the job's current top-level `status`. The list accepts `limit` from 1 to 200 and returns `imageIds[]` and `nextPageToken`: pass each non-null token as `after` until it is null before calling the **visible** roster complete. A refused page, missing or unusable IDs, or unusable continuation leaves the roster unverified. The external batch Source roster, `annotation_batches_admin_images_list`, separately requires `batch:admin-read` and `list_sources`; ordinary MCP batch metadata tools do not replace it. `annotation_jobs_review_image` instead requires `annotation-job:review` and workspace `review_image`; review-only access grants neither exact MCP roster nor job read. Both website and external rosters omit media hidden by auth groups. Thus even a valid empty visible roster does not prove the job has no items, and a missing item can reflect folder or media access.

If external listing is refused, use a Source ID verified in a current authorized roster, or discover **candidates** with permitted `images_search(project_id, query="", annotation_job=true, annotation_job_id=job_id)`. Search defaults to `limit=50`, `offset=0`, and image media; add `media_types=["video"]` for Action Recognition, or both media types when the job type is unknown. Its `results[].id` is a lead, not proof of current membership. Paging, `total`, and an empty search do not make it an authoritative roster or prove the job empty. Treat a user-supplied ID as a lead until verified too. In Action Recognition jobs, website `sources[].id`, MCP `imageIds[]`, and search `results[].id` refer to **video Source IDs**, not segment IDs; pass a verified Source ID unchanged as `image_id`. Do not use `annotation_editor_open` for video.

The signed-in Jobs board is `/{workspace}/{project}/annotate` and requires `dataset.annotate`. It shows caller-visible job cards; without `view_all_jobs`, it shows only jobs assigned to the caller as **labeler**, so an assigned reviewer may not see the card. For a known job ID, an authorized direct page at `/{workspace}/{project}/annotate/job/{jobId}` may show its visible Sources and current stage even when the card is hidden. That page also requires `dataset.annotate`; its job details require the project's editor permission, folder-write access, and assignment as labeler or reviewer (or `view_all_jobs`). Some editor item navigation and summary reads require the labeler or `view_all_jobs`, so confirm that the needed view actually loaded. Classification `update_label` alone may permit `listJobSources` without opening either page. A hidden card, refused or cleared page, or missing Source is inconclusive under job, folder, or media restrictions. If no eligible current view can verify membership and stage, report them as **unverified** and do not review an unverified ID. Board card visibility itself is not a prerequisite for an otherwise authorized MCP review.

Before recommending `annotation_jobs_review_image(project_id, job_id, image_id, status)`, verify the Source's **current membership** in that job and that the job is currently in **Review** through an authorized view. A Source roster alone does not establish the stage; use `annotation_jobs_get` when permitted, the accessible direct job details, or an authorized member's verification. The external route checks membership again but passes no job ID to its status helper, so it can approve or reject an assigned job; that API allowance does not replace the Review-stage check for an agent decision. A complete job refuses approve/reject, while undo and unannotated have no stage guard through this route. Do not use those gaps to change work outside Review.

For a verified item in Review, `status` may be `approved`, `rejected`, `annotated` (undo), or `unannotated` (send back). Confirm the project, job, Source ID, intended status, and effects with the user first. The call changes the Source's project status tag and job counters when status changes. It can also record Auto Label review analytics, create or update the labeler's daily review statistics for approval or rejection, write an approval audit entry, and emit review events (including an extra event for `unannotated`). These later effects can recur even when a repeated status leaves the Source unchanged. It does not accept the job into the Dataset or change a shared setting. Report success only when the response's `status` matches the request. After a refusal, lost response, missing or mismatched status, inspect the current item status **and** job state through an authorized view before any retry. The status may have changed before the response was lost, while a repeat can record statistics, audit or events again. Report only confirmed state; if it cannot be checked, leave the outcome unverified and do not retry blindly.

### Collaboration Features

| Feature | Description |
|---------|-------------|
| Job assignment | Divide work across team members |
| Labeling instructions | Per-batch guidance for labelers |
| Jobs board | At-a-glance view of caller-visible jobs and progress; without `view_all_jobs`, cards show only the caller's labeler jobs |
| Job details | Per-job caller-visible items and reassignment controls, subject to job and editor permissions |
| Comments | Add comments to images, view history |
| Revert changes | Undo annotation edits |
| Notifications | Alerts when work is assigned |

## Annotation Groups

Projects sharing the same annotation group share classes and annotations. Useful for:
- Multiple detection tasks on the same images (e.g., "chess pieces" vs "board games")
- Shared images counted once toward usage
- Editing annotations in one project affects all linked projects

Enable at project creation: "Share image annotations with other projects". Look for the chain-link icon on shared images/projects.

Reusing a group name that another project already has, including a project in the Trash, shares annotations the same way. Uploads of images that project already annotated then fail with "Image was already annotated". Pick an unused name unless sharing is intended; `projects_list` and `trash_list` show each project's `annotation` group.

## Oriented boxes

For `oriented-object-detection`, use `annotations_get(project_id, image_ids)` on a server that supports this project type. Read at most 25 images per call and check `annotation_valid` before treating an empty result as unlabeled. Each `obb` is `[center_x, center_y, width, height, angle]` in image pixels; the angle is clockwise radians. Keep the ordered axes and full angle, even for squares. `class_heading` is the current per-class policy: true means the local +x edge represents a semantic front. A missing entry on an existing class defaults to front enabled; imported classes without declared heading start undirected. The policy is not a box field, and changing it does not rewrite geometry. A version freezes the policy for training and evaluation.

For imports, use native COCO OBB JSON. Ordinary COCO boxes and five-column YOLO TXT cannot preserve orientation. Copying annotations into an oriented project requires matching heading settings for every source class in the destination; raw image copies are allowed. Public clone rejects oriented destinations, including raw-image requests. An oriented annotation group cannot include another project type, even if that project is in the Trash. Oriented projects sharing a group keep separate heading policies.

When the connected MCP catalog includes `annotations_save_oriented(project_id, image_id, expected_group_version, boxes, is_null=false)`, use it for native edits. First read `annotation_group_version` and the complete box list with `annotations_get`; preserve every box to keep. The save replaces the entire annotation at that revision and rejects a stale revision. Each box needs `id`, `label`, `type="oriented-box"`, and a five-number `obb` with positive ordered sides. Do not add axis-aligned fields or a box-level heading. `is_null=true` requires an empty `boxes` list. This save does not change class heading, job status, or Dataset membership. After a timeout, read again before retrying. Never overwrite an invalid annotation read as if it were empty.

For a connected server whose `annotations_save` accepts COCO OBB, the file-based alternative is `annotations_save(project_id, image_id, annotation_content, annotation_name)` with a COCO OBB JSON document (`images`, `categories`, and `annotations` with `obb` arrays) and a `.json` name. Do not pass the native `annotations_get` envelope or axis-aligned YOLO TXT. Check the connected catalog before using either write path; the website editor's native save route is not an MCP tool.

## MCP Tools Available

| Tool | Purpose |
|------|---------|
| `annotations_get` | Read native boxes, class heading policy, validity, and annotation group revision |
| `annotations_save_oriented` | Where available, replace all native oriented boxes at the expected group version |
| `annotations_save` | Save a supported annotation file; COCO OBB JSON is the oriented file path where supported |
| `annotation_batches_list` | List upload batch metadata, not the signed-in Source roster |
| `annotation_batches_get` | Get one upload batch's metadata, not its Source roster |
| `annotation_jobs_create` | Create a labeling job (assign batch to team members) |
| `annotation_jobs_images_list` | Page through caller-visible Source IDs with external read and `view_all_jobs`; Action Recognition items are video Source IDs |
| `annotation_jobs_review_image` | Set one verified item's status with separate review permission after checking membership and the job's current Review stage |
