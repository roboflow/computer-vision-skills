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

AI labeling jobs consume credits. Check `autolabel_models_list` for current image Auto Label pricing. An image `autolabel_preview` creates no batch job, but its inference can bill provider usage through Roboflow credits or directly to a workspace-owned provider key. Website video previews have separate costs. See `roboflow.com/credits` for other rates.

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

For a catalog foundation model on an image batch, call `autolabel_models_list()` first (`annotation-job:read`). Select an entry with `available=true`, the requested `outputFormat`, a matching `projectTypes` (null means all types except `excludedProjectTypes`), no match in `excludedProjectTypes`, the project's `multilabel` setting for classification, and a run-class count within `minClasses` and `maxClasses` when present. `labelType` describes the output; it is not another compatibility gate. For example, `sam3-rle` and `sam3-polygon` can serve object detection despite mask or polygon labels. Read `guidance`, `ontologyFormat`, `fixedConfidence`, `takesReferenceExamples`, pricing, and any `unavailableReason`. Honor an explicit supported model choice. `isDefault` identifies only the workspace's **object detection** default, not a segmentation or classification default. The public list may offer `workerOnly` models such as Gemini 4 Neon that can preview through its worker route; the in-app workflow agent excludes those models. A model absent from the offered list may still run when named directly; verify a user-named ID with the public preview and its response, and never silently replace it because it was absent. If no eligible model remains, say so and ask which constraint or model the user wants to revisit; do not start a substitute job.

When no model was chosen, object detection starts with GPT-6.1 Terra (`gpt-6-1-terra-boxes`) on free or trial workspaces and GPT-6.2 Sol (`gpt-6-2-sol-boxes`) on paid workspaces or when usage is unknown. Instance segmentation starts with the corresponding `gpt-6-1-terra-sam3-masks` or `gpt-6-2-sol-sam3-masks` when available; otherwise the API can fall back to `sam3-rle`. Single-label and multi-label classification start with `gpt-6-1-terra-classification` and `gpt-6-1-terra-multi-label-classification`, respectively. These are starting candidates: check the returned catalog and preview representative data before choosing.

For classification, GPT-6 Luna offers `gpt-6-luna-classification` for one class per image and `gpt-6-luna-multi-label-classification` for multiple classes. The single-label model requires 2 to 255 classes; the multi-label model permits up to 400. Both use class names or saved descriptions and report a probability per class. Set `confidence_thresholds` by output class when the acceptance threshold matters; `default_confidence` applies to all classes unless overridden. Compare previews with GPT-6.1 Terra when accuracy matters, particularly for fine-grained or similar classes. Check `available` and the catalog's limits before selecting Luna.

For a small comparison, choose a few representative images, including hard or rare cases, and use the same images and ontology for every candidate. Call `autolabel_preview(project_id, model, image, ontology, reference_examples=...)` on each selected image; `image` is an HTTPS URL or base64 string, and `reference_examples` is optional. Tell the user the small comparison scope and its possible charges before preview. The list needs `annotation-job:read`; preview needs `annotation-job:create` and may create a workspace inference key. Each preview can bill normal provider usage, even though it creates no batch job or saved annotations. The shared workspace limit is 200 previews per day; a 429 gives no exact retry time, so stop and try later rather than guessing a timestamp or switching to a paid job. Inspect `predictions`, `summary`, and `blockErrors` together: a failed call, block error, malformed result, or missing image is inconclusive, not an empty detection. Retry only failed previews when the response permits it, with the same small scope. Compare actual labels with the same images' known labels; if using quality scores, require finite scores for each compared model on the same images. MCP keeps only the first 100 predictions and drops polygon and mask geometry, so a dense or shape-sensitive result needs website review. Counts or confidence across providers alone do not establish correctness. If evidence is absent or inconclusive, report the limit and ask for representative labeled images or manual review instead of naming a winner.

For object detection, judge the hardest assessed image when choosing a strength tier. Consider Gemini 3.8 Flash only if **every** assessed image has successful Flash and GPT-6.1 Terra previews, a complete agreement value for each image, at least one nonempty comparison, and agreement of at least 0.9 on each nonempty one. Two genuinely empty successful predictions may have null agreement; a failed preview may not. Otherwise consider eligible Terra or Gemini 4 Carbon for the observed difficulty, then an eligible catalog default or current model. Check that fallback against the same eligibility filters: the in-app routing helper can return a fallback ID without checking it. If none qualifies, report no eligible option and do not start.

Map prompts to output classes in `ontology`, for example `{"a city bus": "bus"}`; a class-name list also works. For entries with `ontologyFormat="classes"`, only class names are used. Before `autolabel_start(project_id, batch_id, model, model_type="foundational", ontology=..., reference_examples=..., existing_annotations=...)`, confirm the exact project and batch, model and classes, image count (omitting `num_images_to_label` means the entire batch), any examples, reviewer, and the estimate. Starting creates a hosted Auto Label job and annotation job, charges for the selected batch, and changes the project's annotations; projects in the same annotation group share those annotations. On the website, starting after editing class descriptions also saves those descriptions to the project; confirm those shared edits. `size_filter` optionally sets inclusive pixel bounds such as `{"minWidth": 20, "maxHeight": 400}` on each label's box; classification ignores it. Starting is non-idempotent. For image jobs, omitted `existing_annotations` means `replace` and removes existing annotations; `preserve` keeps them and adds predictions, while `merge` keeps them and avoids same-class overlap. Get a separate user decision on this mode and the paid start.

Quote `creditsPerImage` as the workspace Auto Label job charge and `providerCreditsPerImage`, when present, as estimated additional Roboflow credits for provider usage. Their sum estimates Roboflow credits for a job, not total cost or a promise about preview charges. When the workspace uses its own provider account, that provider can bill it directly even when `providerCreditsPerImage` is zero; direct provider charges are excluded from these fields. Reference examples can add provider usage per image labeled, so use previews with the same examples when explaining a job estimate. Check `introductoryPrice` when present and use returned values rather than a fixed price. A trained Roboflow model uses `model_type="roboflow"` and its model ID, not a catalog foundation ID.

For keypoint projects, choose a catalog entry whose `projectTypes` includes `keypoint-detection` (such as `gemini-4-argon-keypoints`, when available), or use a trained keypoint model with `model_type="roboflow"`. The target classes need project skeletons. Preview retains each predicted keypoint's name, coordinates, and confidence. `keypoint_confidence_threshold` applies to trained keypoint models, not catalog keypoint models.

For Action Recognition, use a batch of uploaded videos and call `autolabel_start(project_id, batch_id, model="video-segment", model_type="foundational", ontology={"a person jumps": "jump"})`. Skip the image catalog and image preview. The ontology's values must be existing project classes; `model_options={"sampleFps": 4}` can set the sampling rate (0.5 to 12, default 8). A job labels every video in the batch, at most 50 videos of at most 30 minutes each. It replaces existing segments, while videos with frame annotations keep those annotations and receive no segments. Only `ontology`, `model_options`, `reviewer_email`, and `business_context` apply to video jobs.

For Label by Example, first check `takesReferenceExamples` in the catalog and respect a user's opt-out by omitting `reference_examples` on both calls. Only supported models accept examples on `autolabel_preview` and `autolabel_start`. Pass a list of at most ten **distinct image ID strings**; MCP forwards them as API `referenceExamples: [{"imageId": "..."}]`. Find candidates with `images_search(project_id, in_dataset=true, class_name=..., media_types=["image"])`, then inspect their saved geometry with `annotations_get(project_id, image_ids)` and check `annotation_valid`. Verify that each is visible to the caller, accepted into this same project's Dataset, and has 1–200 boxes of the classes in this run. Batch-only and review-only media do not qualify. With examples, use one prompt per class. Say which classes have no eligible boxes and will use their descriptions alone. Preview with exactly the same example IDs and ontology before a paid job; examples can add provider usage to every preview and every image labeled. `REFERENCE_EXAMPLE_NOT_FOUND` means an ID is missing, hidden, in another project, or not accepted image media; `INVALID_REFERENCE_EXAMPLES` covers unsupported models, invalid counts or boxes, and incompatible prompts. Correct the specific refusal and preview again. If no eligible examples remain, report that; ask the user before dropping requested examples and proceeding with a paid ordinary job.

After a successful `autolabel_start`, save its returned `jobId` and use `autolabel_job_get(autolabel_job_id=jobId)` to inspect progress; `annotationJobId` is a different identifier. If the start response is uncertain, look up that original job only when its `jobId` is known. Otherwise inspect available project job state or the website, report unresolved uncertainty, and get a separate decision before another potentially paid, annotation-replacing start. Do not treat a 429 or failed **preview** as a reason to repeat a confirmed start. The website batch page is `/{workspace}/{project}/annotate/batch/{batchId}/autoLabel`.

For a saved Workflow on an image batch, use `workflows_list` to get its URL slug and `workflows_get` to inspect its outputs. Call `autolabel_start` with that slug as `model`, `model_type="workflow"`, required `workflow_output` (the predictions output), and required `class_mapping={"workflow class": "project class"}`. Unmapped Workflow classes are dropped. Optional `workflow_inputs` supplies non-image inputs; `workflow_image_input` names the image input if it is not `image`. Do not put that image input in `workflow_inputs`: Auto Label supplies each batch image. Set `confidence_thresholds` for every mapped project class, or use `default_confidence` (0.5 when omitted). The job runs the published Workflow version. `autolabel_preview` accepts catalog models only; use `workflows_run` on a sample image to inspect Workflow predictions. Before approval, include possible Workflow block costs and effects along with the Auto Label charge. A folder-scoped OAuth connection cannot start Workflow or trained-model jobs; use a workspace API key connection when the API returns `FOLDER_SCOPED_TOKEN_REFERENCE`. Workflow Custom Python blocks can write to external services, so inspect the Workflow before starting it.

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
