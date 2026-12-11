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

AI labeling jobs can consume credits. Check `autolabel_models_list` for current image Auto Label pricing. `autolabel_preview` creates no batch job or Auto Label charge, but its inference can bill provider usage through Roboflow or the workspace's provider account and can create a shared workspace inference key. Explain these effects and the sample count before previewing; ask before creating a shared key or incurring provider usage not yet authorized. Website video previews have separate costs. See `roboflow.com/credits` for other rates.

| Feature | Trigger | What It Does | Best For |
|---------|---------|--------------|----------|
| **Label Assist** | Magic wand in annotator | Runs a trained model (yours or public) on each image as you navigate | Labeling after you have a trained model |
| **Smart Polygon (SAM)** | `S` -> "Enhanced" | Segment Anything runs in-browser; hover for mask preview, click to apply | First dataset version, segmentation tasks |
| **Box Prompting** | Box Prompting tool in toolbar | Draw 1+ example boxes, model finds similar objects in image | Many identical objects per image (screws, cells) |
| **Auto Label** | Annotate batch -> "Auto Label" or `autolabel_start` | A catalog model, trained model, or saved Workflow labels a batch; Action Recognition can label video segments | Bulk labeling for the project's annotation type |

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

For an image batch, call `autolabel_models_list()` first. Filter `available` entries by the project's `projectTypes` or `excludedProjectTypes`, requested `outputFormat`, classification `multilabel`, and the model's class and prompt limits. `labelType` describes its labels but does not alone establish project compatibility. Read `guidance`, `ontologyFormat`, `fixedConfidence`, `takesReferenceExamples`, pricing and `unavailableReason`. `isDefault` identifies the workspace's **object detection** default; it does not identify the segmentation or classification default. Preserve an explicit eligible model choice and working branch. If the chosen model is ineligible, explain why and seek a supported choice; if no compatible available catalog model remains, stop before a foundation preview or paid start. A trained model or saved Workflow follows its separate path below.

When no model was chosen, object detection starts with GPT-6.1 Terra (`gpt-6-1-terra-boxes`) on free or trial workspaces and GPT-6.2 Sol (`gpt-6-2-sol-boxes`) on paid workspaces or when usage is unknown. Instance segmentation starts with the corresponding `gpt-6-1-terra-sam3-masks` or `gpt-6-2-sol-sam3-masks` when available; otherwise the API can fall back to `sam3-rle`. Single-label and multi-label classification start with `gpt-6-1-terra-classification` and `gpt-6-1-terra-multi-label-classification`, respectively. These are starting candidates: check the returned catalog and preview representative data before choosing.

For classification, GPT-6 Luna offers `gpt-6-luna-classification` for one class per image and `gpt-6-luna-multi-label-classification` for multiple classes. The single-label model requires 2 to 255 classes; the multi-label model permits up to 400. Both use class names or saved descriptions and report a probability per class. Set `confidence_thresholds` by output class when the acceptance threshold matters; `default_confidence` applies to all classes unless overridden. Compare previews with GPT-6.1 Terra when accuracy matters, particularly for fine-grained or similar classes. Check `available` and the catalog's limits before selecting Luna.

Preview a few representative images with `autolabel_preview(project_id, model, image, ontology=..., reference_examples=...)`, using the same eligible examples and target classes intended for the start. `image` is an HTTPS URL or base64 string, not a Source image ID; get `id` and `url` from `images_search(project_id, batch_id=..., fields=["id", "url"])` and use the URL for the preview. If `ontology` is omitted, the API derives the project's classes; inspect them and the model's limits before proceeding. Map one prompt to each output class, for example `{"a city bus": "bus"}`. For `ontologyFormat="classes"`, only class names are used. Inspect `summary`, `predictions`, and `blockErrors`. A provider failure, timeout or block error is unusable evidence, not an empty detection. A successful empty result may indicate missed known objects or a truly empty sample; check labeled ground truth. A successful preview is sample evidence, never proof of all batch predictions.

For a model recommendation, compare eligible candidates on the **same** representative images and check target-object correctness against saved labels where possible. The website's scored comparison excludes any image on which any candidate preview failed from **every** scored row and discards rows without a finite quality score; it names no scored winner with fewer than two remaining comparable models. A tied top score does not establish a unique winner. MCP `autolabel_preview` returns no quality score, so do not invent one. With only unlabeled samples, inspect the actual objects and predictions, report uncertainty, and do not rank models by detection counts or cross-provider confidence. Compare successful alternatives using observed labels and provider token cost, not the shared Auto Label charge. If the sample is inconclusive, request better labeled examples or a supported user choice; do not silently switch models. On `AUTO_LABEL_PREVIEW_RATE_LIMITED`, explain the workspace's 200-preview daily quota and wait for its reset or use later backoff. The 429 gives no exact retry time; do not immediately retry or start a paid job to bypass it.

Start an eligible chosen model with `autolabel_start(project_id, batch_id, model, model_type="foundational", ontology=..., reference_examples=..., size_filter=...)` using the checked ontology and examples. Omit `reference_examples` on a description-only run. `size_filter` optionally sets inclusive pixel bounds such as `{"minWidth": 20, "maxHeight": 400}` on each label's box; omission applies no bounds, and classification ignores it. Omitted `num_images_to_label` selects the whole batch; a partial count can split it. Omitted `existing_annotations` means `replace`; `preserve` keeps existing labels and adds predictions, while `merge` adds only predictions that do not overlap an existing same-class annotation. Omitted `reviewer_email` uses the workspace owner for an image job, omitted `run_nms` uses the server's true default, and omitted confidence settings use the model or API defaults; check effective thresholds before expecting preview labels to be saved. Before approval, identify the project and batch, effective classes and model, selected examples, reviewer, image count, cost uncertainty and every effect: a paid Auto Label job and linked annotation review job, new predictions, possible shared inference key, replacement of existing annotations by default, any batch split, and annotations shared through an annotation group. Ask before starting. A successful response's `jobId` goes to `autolabel_job_get(autolabel_job_id=...)`; `annotationJobId` identifies the review job at `/{workspace}/{project}/annotate/job/{annotationJobId}`. On 402 `INSUFFICIENT_CREDITS`, resolve the balance or plan. If the start outcome is ambiguous, inspect `annotation_jobs_list(project_id, show_empty=true)` and matching jobs with `annotation_jobs_get(project_id, job_id=...)` for `autoLabelJobId` before any retry; do not risk a duplicate paid job.

Quote `creditsPerImage` as the workspace Auto Label charge and `providerCreditsPerImage`, when present, as estimated additional Roboflow credits for provider usage. Their sum is a **base per-image estimate without selected examples**, not the full Label by Example cost. Examples are resent with every labeled image; image or crop count can add provider usage to each. A matching preview measurement may help, but exact added credits or direct provider charges can remain unknown. A workspace using its own provider account can be billed directly even when `providerCreditsPerImage` is zero. Check `introductoryPrice` and current catalog values rather than using a fixed price. A trained Roboflow model uses `model_type="roboflow"` and its model ID, not a catalog foundation ID.

For keypoint projects, choose a catalog entry whose `projectTypes` includes `keypoint-detection` (such as `gemini-4-argon-keypoints`, when available), or use a trained keypoint model with `model_type="roboflow"`. The target classes need project skeletons. Preview retains each predicted keypoint's name, coordinates, and confidence. `keypoint_confidence_threshold` defaults to 0.6 for trained keypoint models; catalog keypoint models ignore it.

For Action Recognition, use a batch of uploaded videos and call `autolabel_start(project_id, batch_id, model="video-segment", model_type="foundational", ontology={"a person jumps": "jump"})`. Skip the image catalog and image preview. The ontology's values must be existing project classes; `model_options={"sampleFps": 4}` can set the sampling rate (0.5 to 12, default 8). A job labels every video in the batch, at most 50 videos of at most 30 minutes each. It replaces existing segments, while videos with frame annotations keep those annotations and receive no segments. Only `ontology`, `model_options`, `reviewer_email`, and `business_context` apply to video jobs.

For Label by Example, require a compatible `available` catalog entry with `takesReferenceExamples=true` and the requested project and box or keypoint output. This applies to object and keypoint detection, not classification or segmentation. Search each target class with `images_search(project_id, in_dataset=true, class_name=..., media_types=["image"])`. Use returned Source `id` values only as candidates: read current boxes with `annotations_get(project_id, image_ids=[...])` because search annotations are summaries. Pick up to ten distinct, accessible images already accepted into the **same project's Dataset**, each with 1–200 valid boxes of the run's target classes. Keypoint examples also carry saved instance keypoints. Exclude inaccessible or undecodable annotations, images with no target-class box, over-limit images, and images only in a batch or review job. The API rechecks membership and boxes at preview and start. Report the number selected and every class without eligible boxes; those classes use their descriptions or names alone. Never invent boxes or claim all classes have examples. See `autoLabelReferenceExamples.ts` for the Dataset and box checks and `autoLabelWorkflowExamples.ts` for step-specific selection.

Pass the **same** IDs as `reference_examples=[...]` to both `autolabel_preview` and `autolabel_start`, with one prompt per class. MCP sends them as top-level API `referenceExamples: [{"imageId": "..."}]`; the API reads their annotations. Recheck and repreview if examples or classes change. `REFERENCE_EXAMPLE_NOT_FOUND` means an ID is missing, inaccessible or no longer in this project's Dataset; `INVALID_REFERENCE_EXAMPLES` covers unsupported model or project, malformed, duplicate or over-limit IDs, or missing or excessive target-class boxes. Correct the cause and preview again, never retry unchanged. If examples alone are absent, state the missing evidence and ask for eligible labeled Dataset images or offer a **separate** description-only choice with a compatible model. Do not silently drop requested examples. If no compatible available model remains, stop before preview or paid start. Do not pass public `reference_examples` to a trained model or saved Workflow; their contracts are separate.

The **in-app Auto Label agent** is a separate website workflow editor flow: the website's contextual agent chat supplies Auto Label context. Its `getAutoLabelContext.labeledExamples` reports automatically selected Dataset examples (up to ten), box counts and `classesWithoutExamples`; an `unavailable` result means coverage is unknown, not zero. `models[].takesLabeledExamples` marks detection models that can use them. Supported detection steps receive examples relevant to their classes; a class without a qualifying box is labeled from its description alone. The agent sets `reference_examples="label_by_example"` as a marker and the product fills the boxes; never fabricate them. For its `recommendAutoLabelModel`, sampled difficulty is a starting signal, not observed detection quality. A Flash recommendation requires **all** sampled difficulty assessments, both Flash and Terra available, successful comparison previews, at least one nonempty comparison and agreement on every checked sample. `terraSawLabeledExamples` indicates Terra saw labeled examples while Flash did not. If checks fail or are incomplete, inspect the returned stronger candidate; verify any returned fallback model ID against current catalog eligibility and observed results before calling it a quality winner. Keep explicit choices and working workflow branches. This contextual agent may edit the open workflow and shared project classes or descriptions; identify those effects before approval. MCP `agent_chat` has no Auto Label editor context, and MCP `autolabel_preview` does not open or edit that website session. See `autoLabelWorkflow.ts` and `modelRouting.ts` for the recommendation result.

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

For MCP review, page through `annotation_jobs_images_list(project_id, job_id, limit, after)` to get the job's item IDs; in an Action Recognition job these are video Source IDs despite the tool's image wording. Use `annotation_jobs_review_image(project_id, job_id, image_id=<video Source ID>, status="approved"|"rejected"|"annotated")` for an explicit decision or undo. Confirm the project, job, video and intended status with the user before changing a review decision. Do not use `annotation_editor_open` to open a video.

### Collaboration Features

| Feature | Description |
|---------|-------------|
| Job assignment | Divide work across team members |
| Labeling instructions | Per-batch guidance for labelers |
| Jobs board | At-a-glance view of all jobs and progress |
| Job details | Per-job image list, reassignment |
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
| `annotation_batches_list` | List all batches in a project |
| `annotation_batches_get` | Get details of a specific batch |
| `annotation_jobs_create` | Create a labeling job (assign batch to team members) |
| `annotation_jobs_images_list` | Page through job item IDs; Action Recognition job items are video Source IDs |
| `annotation_jobs_review_image` | Approve, reject or undo one job item by setting its review status |
