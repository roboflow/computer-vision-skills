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

AI labeling jobs consume credits. Check `autolabel_models_list` for current image Auto Label pricing. An MCP image preview creates no job and has no Roboflow preview-credit charge, but provider usage can still bill the workspace, including direct charges to its own provider key. Website video and Workflow previews have separate costs. Compare only a few representative images. See `roboflow.com/credits` for other rates.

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

For an image batch, call `autolabel_models_list()` (`annotation-job:read`) first. A returned entry is eligible only if `available=true`, its `projectTypes` includes the project type (or is null), `excludedProjectTypes` does not exclude it, its classification `multilabel` value matches, its `minClasses`/`maxClasses` admit the run's class count, and its `outputFormat` serves the requested labels. Read `guidance`, `ontologyFormat`, `fixedConfidence`, and prices. `labelType` describes output; do not use it as another compatibility gate: `sam3-rle` and `sam3-polygon` can serve object detection despite their mask and polygon labels. Honor a supported explicit model choice. `isDefault` is only the workspace's **object detection** default; check other project defaults separately. A `workerOnly` entry offered in the public catalog can preview through its worker route even though the in-app serverless agent excludes it. An unlisted model can run when named directly, but its absence from the offered list does not authorize replacing a requested model silently: verify that ID's current support or ask for a choice. If no eligible candidate remains, report the reason and seek a supported model or output format before preview or paid start.

When no model was chosen, object detection starts with GPT-6.1 Terra (`gpt-6-1-terra-boxes`) on free or trial workspaces and GPT-6.2 Sol (`gpt-6-2-sol-boxes`) on paid workspaces or when usage is unknown. Instance segmentation starts with the corresponding `gpt-6-1-terra-sam3-masks` or `gpt-6-2-sol-sam3-masks` when available; otherwise the API can fall back to `sam3-rle`. Single-label and multi-label classification start with `gpt-6-1-terra-classification` and `gpt-6-1-terra-multi-label-classification`, respectively. These are starting candidates: check the returned catalog and preview representative data before choosing.

For classification, GPT-6 Luna offers `gpt-6-luna-classification` for one class per image and `gpt-6-luna-multi-label-classification` for multiple classes. The single-label model requires 2 to 255 classes; the multi-label model permits up to 400. Both use class names or saved descriptions and report a probability per class. Set `confidence_thresholds` by output class when the acceptance threshold matters; `default_confidence` applies to all classes unless overridden. Compare previews with GPT-6.1 Terra when accuracy matters, particularly for fine-grained or similar classes. Check `available` and the catalog's limits before selecting Luna.

For eligible catalog foundation models, preview a few representative images with `autolabel_preview(project_id, model, image, ontology, reference_examples=None)`; `image` is an HTTPS URL or base64 string, and omitting `ontology` uses the project's classes. This needs `annotation-job:create` even though it creates no job, and can create a workspace inference key. It has no Roboflow preview-credit charge, but incurs normal provider usage, including direct billing on a workspace-owned key. Disclose that possible key creation and provider charge before the first preview; obtain authorization if they are not already approved. The app and MCP share a limit of 200 previews per workspace per day. A daily-limit 429 is not transient: stop previewing and wait for the next daily allowance or use existing evidence; the API does not promise an exact retry time. Retry only a transient failed call when appropriate, without rerunning successful comparisons. Failed or malformed output and `blockErrors` are inconclusive, not zero detections. MCP returns at most 100 predictions and omits mask and polygon geometry; counts alone cannot establish mask quality. Map prompts to output classes in `ontology`, for example `{"a city bus": "bus"}`; a class-name list also works. For `ontologyFormat="classes"`, only class names are used. Without comparable labeled-image scores, these previews support a qualitative shortlist, not a winner.

If the list or preview is refused for a missing scope, plan access, or model availability, explain that reason and seek authorized access or an eligible user-approved choice. An unchanged retry or silently substituted model cannot resolve that refusal.

For object detection routing, assess a few batch images and use the hardest **fully assessed** sample. The API's light-model ladder is Gemini 3.8 Flash, GPT-6.1 Terra, then Gemini 4 Carbon. Recommend Flash only if every sampled image was assessed, both Flash and Terra previews succeeded for each, the agreement vector covers every image, at least one pair is nonempty, and every nonempty box agreement is at least 0.9. A both-empty pair has null agreement and can stay in that complete vector; a failed preview cannot be treated as empty. Otherwise consider eligible Terra or Carbon, then separately verify that the catalog default or current `fallbackModelId` is eligible before recommending it. The routing function returns that fallback even when it is unavailable. If none qualifies, report no supported recommendation and obtain an eligible choice before a job.

Before `autolabel_start(project_id, batch_id, model, model_type="foundational", ontology=..., size_filter=...)`, use the same ontology and examples as a successful preview. `size_filter` optionally sets inclusive pixel bounds such as `{"minWidth": 20, "maxHeight": 400}` on each label's box; classification ignores it. Confirm batch scope, a fresh cost estimate, and `existing_annotations`: omission means `replace`, which removes existing labels; `preserve` or `merge` has different effects. Get authorization for the paid, potentially annotation-replacing job. A successful start returns `jobId` for `autolabel_job_get` and `annotationJobId` for `annotation_jobs_get(project_id, job_id)`. On a lost start response, inspect `annotation_batches_get(project_id, batch_id)` and `annotation_jobs_list(project_id)`; match the batch, model and timing before treating a job as confirmed. If still ambiguous, report it as unresolved and do not start a duplicate paid job.

Quote `creditsPerImage` as the workspace Auto Label charge and `providerCreditsPerImage`, when present, as estimated additional Roboflow credits for provider usage. Their sum estimates Roboflow credits, not total cost. GPT-6.2 and Gemini 4 Neon catalog rates are estimates; unmeasured registry rates, actual image and prompt usage, and direct provider charges limit cost comparisons. When the workspace uses its own provider account, that provider can bill it directly even when `providerCreditsPerImage` is zero; direct charges are excluded from these fields. Check `introductoryPrice` when present and use returned values rather than a fixed price. Label by Example adds provider use per job image. A trained Roboflow model uses `model_type="roboflow"` and its model ID, not a catalog foundation ID.

For keypoint projects, choose a catalog entry whose `projectTypes` includes `keypoint-detection` (such as `gemini-4-argon-keypoints`, when available), or use a trained keypoint model with `model_type="roboflow"`. The target classes need project skeletons. Preview retains each predicted keypoint's name, coordinates, and confidence. `keypoint_confidence_threshold` applies to trained keypoint models, not catalog keypoint models.

For Action Recognition, use a batch of uploaded videos and call `autolabel_start(project_id, batch_id, model="video-segment", model_type="foundational", ontology={"a person jumps": "jump"})`. Skip the image catalog and image preview. The ontology's values must be existing project classes; `model_options={"sampleFps": 4}` can set the sampling rate (0.5 to 12, default 8). A job labels every video in the batch, at most 50 videos of at most 30 minutes each. It replaces existing segments, while videos with frame annotations keep those annotations and receive no segments. Only `ontology`, `model_options`, `reviewer_email`, and `business_context` apply to video jobs.

For Label by Example, first check `takesReferenceExamples=true`; for GPT-6.2 Astra also verify the connected catalog and synced managed template before claiming it runs. Respect the user's opt-out. When requested and supported, pass up to ten **distinct** accessible IDs of accepted image media in this same project's Dataset, each with 1–200 stored boxes of this run's classes. Find candidates with `images_search(project_id, in_dataset=true, class_name=...)`, then verify acceptance, access, media type and boxes; batch-only and review-only images do not qualify. Name classes without eligible boxes: they use descriptions rather than examples. With examples, use one prompt per class and pass the same `reference_examples` IDs to MCP `autolabel_preview` and `autolabel_start`; MCP sends API top-level `referenceExamples`. The examples are sent for every job image and can increase provider cost. `REFERENCE_EXAMPLE_NOT_FOUND` means an ID is missing, inaccessible, or not an accepted same-project Dataset image; `INVALID_REFERENCE_EXAMPLES` means malformed or duplicate IDs, unsupported model/project, or invalid run-class boxes or prompts. Correct the cause and preview again. If no valid example remains, explain the limit and ask before dropping requested examples from a paid job.

For a saved Workflow on an image batch, verify the connected `autolabel_start` schema exposes Workflow fields. Use `workflows_list` to get its **URL slug** and `workflows_get` to inspect its published version and outputs. Call `autolabel_start` with that slug as `model`, `model_type="workflow"`, required `workflow_output` (the predictions output), and required `class_mapping={"workflow class": "project class"}`. Unmapped Workflow classes are dropped. Optional `workflow_inputs` supplies non-image inputs; `workflow_image_input` names the image input if it is not `image`. Do not put that image input in `workflow_inputs`: Auto Label supplies each batch image. Set `confidence_thresholds` for every mapped project class, or use `default_confidence` (0.5 when omitted). `autolabel_preview` accepts catalog models only; use `workflows_run` on a sample image to inspect Workflow predictions. Check Workflow block costs and effects, including possible external writes from Custom Python, batch scope, and folder access before authorization. A folder-scoped OAuth connection cannot start Workflow or trained-model jobs; `FOLDER_SCOPED_TOKEN_REFERENCE` requires an authorized workspace API key connection. If the connected MCP schema lacks Workflow fields, select the Workflow in the browser instead.

### Compare models in the browser

Open `/{workspace}/{project}/annotate/batch/{batchId}/autoLabel` and use **Compare models**. The page needs a loaded batch preview image, a detection, segmentation, classification, or keypoint project with classes, annotated Dataset images, permission to view Evals, and at least two compatible models. If the batch preview has not loaded, wait for its images before comparing. Action Recognition is outside this page comparison; the in-app agent's `compareModels` path currently handles object detection only.

The page offers enabled family variants in the project's output format (boxes: bbox then polygon; segmentation: polygon then RLE; classification and keypoints: their own formats), trained models with a resolvable source project, and Workflows with `isCompatible=true`. Exclude unavailable variants, incompatible trained models or Workflows, duplicate selections, and Workflows the user cannot access. Do not score a labeled image that the selected model received as a Label by Example reference. If fewer than two candidates or no independent annotated comparison images remain, explain why and request eligible models or labeled images.

Compare predictions with the **same human labels on the same successfully previewed images**. A failed preview removes that image from every row, not counts as a poor prediction. Ignore scoring failures and rows without a finite quality score; with fewer than two comparable scored rows, there is no supported winner. Report failed or omitted images, unevaluable checks, and coverage. The page ranks boxes by F1, masks by mIoU, classification by F1, and keypoints by Pose AP. A few similar labeled images can shortlist a model, not prove performance on untested conditions. MCP `autolabel_preview` lacks full mask/polygon geometry, so use the page's full comparison or visual/full-annotation evidence where its trimmed response cannot support a score.

The page retries transient preview failures; another successful comparison reruns inference. A Workflow candidate can spend credits and run blocks with external effects. `workflow_evals_test(spec, cases, binding_set=None)` scores outputs already obtained without saving or running inference; obtaining fresh outputs with `workflows_run` can still cost or have effects. Before a paid `autolabel_start`, refresh the estimate and obtain authorization. The comparison control is in the browser, not an MCP tool.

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
