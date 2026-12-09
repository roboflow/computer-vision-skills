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

AI labeling jobs can consume credits. Check `autolabel_models_list` for current image Auto Label pricing. Public image previews through `autolabel_preview` create no batch job or Auto Label batch charge, but run rate-limited inference with the workspace key (creating that key for a keyless workspace). Normal provider inference usage can bill Roboflow credits or the workspace's own provider account. Before preview, explain the sample count, possible provider charges and any shared inference-key creation; obtain authorization for effects the user has not already approved. The in-app agent's model comparisons also consume normal model usage. Website video previews have separate costs. See `roboflow.com/credits` for other rates.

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

For an image batch, call `autolabel_models_list()` first. Select an `available` entry compatible with the project's `projectTypes` or `excludedProjectTypes`, applicable `multilabel`, `outputFormat`, `ontologyFormat`, and model-specific class or prompt limits. `labelType` describes the labels; it is not by itself a compatibility check. Read `guidance`, `fixedConfidence`, pricing and `unavailableReason`. `isDefault` identifies the workspace's **object detection** default; it does not identify the segmentation or classification default. Preserve an explicit model choice if it is eligible; explain an ineligible choice and ask before substituting it. If no compatible available catalog model remains, report that no supported foundation-model candidate was found and stop that path before preview or start; a requested trained model or saved Workflow uses its separate path below.

When no model was chosen, object detection starts with GPT-6.1 Terra (`gpt-6-1-terra-boxes`) on free or trial workspaces and GPT-6.2 Sol (`gpt-6-2-sol-boxes`) on paid workspaces or when usage is unknown. Instance segmentation starts with the corresponding `gpt-6-1-terra-sam3-masks` or `gpt-6-2-sol-sam3-masks` when available; otherwise the API can fall back to `sam3-rle`. Single-label and multi-label classification start with `gpt-6-1-terra-classification` and `gpt-6-1-terra-multi-label-classification`, respectively. These are starting candidates: check the returned catalog and preview representative data before choosing.

For classification, GPT-6 Luna offers `gpt-6-luna-classification` for one class per image and `gpt-6-luna-multi-label-classification` for multiple classes. The single-label model requires 2 to 255 classes; the multi-label model permits up to 400. Both use class names or saved descriptions and report a probability per class. Set `confidence_thresholds` by output class when the acceptance threshold matters; `default_confidence` applies to all classes unless overridden. Compare previews with GPT-6.1 Terra when accuracy matters, particularly for fine-grained or similar classes. Check `available` and the catalog's limits before selecting Luna.

Preview eligible candidates on a few representative batch images with `autolabel_preview(project_id, model, image, ontology=..., reference_examples=...)`, using the same ontology and eligible example IDs intended for the start. `image` is an HTTPS URL or base64 image, not the ID used in `reference_examples`; request `fields=["id", "url"]` from `images_search(project_id, batch_id=batch_id, ...)` for each preview sample. Use its `url` for `image` and keep its `id` to identify the sample. Inspect `summary.byClass`, `summary.classesWithNoDetections`, `predictions`, and `blockErrors`; an error is not an empty detection result. Counts and confidence do not establish visual correctness. If previews fail, classes are missing, images cannot be compared, or correctness remains uncertain, say that no preview-backed winner was established and request better sample evidence or a supported choice. A 429 means stop comparison until the workspace preview budget is available; the API gives no exact reset time, so do not invent one or retry immediately. A successful sample does not prove every batch prediction. Map one prompt to each output class in `ontology`, for example `{"a city bus": "bus"}`; a class-name list also works. If `ontology` is omitted, the API uses the project's saved classes; check those classes before comparing or starting. For entries with `ontologyFormat="classes"`, only class names are used. Start the chosen model with `autolabel_start(project_id, batch_id, model, model_type="foundational", ontology=..., reference_examples=..., size_filter=...)` using the checked ontology and examples. `size_filter` optionally sets inclusive pixel bounds such as `{"minWidth": 20, "maxHeight": 400}` on each label's box; classification ignores it. Before approval, identify the target project and batch, the images to label (`num_images_to_label` defaults to the whole batch and a partial run can move images into a new batch), the new Auto Label run and annotation job with its reviewer, the predicted labels it will write, any existing annotations that default `existing_annotations="replace"` would remove, selected examples, classes, the base cost estimate and the additional provider-usage uncertainty from examples. Ask before starting the paid job. A successful start returns `jobId` and `annotationJobId`. Use `jobId` in `autolabel_job_get(autolabel_job_id=...)`; use `annotationJobId` to inspect the review job or link to `/{workspace}/{project}/annotate/job/{annotationJobId}`. If the start returns 402 `INSUFFICIENT_CREDITS`, resolve the balance or plan before another start. If the start outcome is ambiguous and no `jobId` was received, inspect `annotation_jobs_list(project_id, show_empty=true)` and `annotation_jobs_get(project_id, job_id)` for a matching batch and its `autoLabelJobId` before retrying. A review job ID alone is not the Auto Label polling ID. If still unclear, report uncertainty and do not repeat a potentially paid start without a separate decision.

Quote `creditsPerImage` as the workspace Auto Label charge and `providerCreditsPerImage`, when present, as estimated additional Roboflow credits for provider usage **without selected examples**. Their sum is a base per-image estimate, not the total Label by Example cost: selected examples are sent with every image labeled and add provider usage per image, which can depend on the number of images or crops. Use the current catalog and preview evidence, then disclose this additional usage before paid start. When the workspace uses its own provider account, that provider can bill it directly even when `providerCreditsPerImage` is zero; direct provider charges are excluded from these fields. Check `introductoryPrice` when present and use returned values rather than a fixed price. Compare successful alternatives using observed labels and provider token usage, not the Auto Label charge they share. A trained Roboflow model uses `model_type="roboflow"` and its model ID, not a catalog foundation ID. Test its model ID on a sample with `models_infer(model_id, image)` when supported; public `autolabel_preview` accepts catalog foundation entries only, and a sample inference is not batch evidence.

For keypoint projects, choose a catalog entry whose `projectTypes` includes `keypoint-detection` (such as `gemini-4-argon-keypoints`, when available), or use a trained keypoint model with `model_type="roboflow"`. The target classes need project skeletons. Preview retains each predicted keypoint's name, coordinates, and confidence. `keypoint_confidence_threshold` applies to trained keypoint models, not catalog keypoint models.

For Action Recognition, use a batch of uploaded videos and call `autolabel_start(project_id, batch_id, model="video-segment", model_type="foundational", ontology={"a person jumps": "jump"})`. Skip the image catalog and image preview. The ontology's values must be existing project classes; `model_options={"sampleFps": 4}` can set the sampling rate (0.5 to 12, default 8). A job labels every video in the batch, at most 50 videos of at most 30 minutes each. It replaces existing segments, while videos with frame annotations keep those annotations and receive no segments. Only `ontology`, `model_options`, `reviewer_email`, and `business_context` apply to video jobs.

For Label by Example, require both `available=true` and `takesReferenceExamples=true` on a compatible catalog entry. Gemini 3.8 Flash cannot use examples. Examples apply only to object-detection and keypoint-detection projects with a compatible model; keypoint examples use their saved instance boxes and keypoints. Do not offer them for classification or segmentation. Search each target class with `images_search(project_id, in_dataset=true, class_name=..., media_types=["image"])`; use each returned `id` as an example candidate, then call `annotations_get(project_id, image_ids=[...])` to inspect its current saved geometry and annotation validity. Search annotations are summaries, not box coordinates. Do not count unreadable geometry (`annotation_valid=false`) or an empty result with unknown validity as a verified labeled example. The search establishes Dataset membership at that moment; the API checks it again at preview and start. Pick at most ten **distinct, visible** images accepted into that same project's Dataset, each with 1–200 valid boxes of target classes. Exclude inaccessible or hidden images, unannotated images, images with only unrelated boxes, images still only in a batch or review job, and images with over 200 relevant boxes. Search results are candidates, not proof that an image still qualifies: the API reads current boxes at preview and start. Report the number selected and which target classes have no eligible boxes. Never invent boxes or claim every class had examples. The API's `autoLabelReferenceExamples.ts` enforces these gates and `autoLabelWorkflowExamples.ts` selects relevant boxes for supported detection steps; classes without boxes use their descriptions.

Pass the selected IDs as `reference_examples=[...]` to both `autolabel_preview` and `autolabel_start` with **one prompt per class**. The MCP adapter sends API `referenceExamples: [{"imageId": "..."}]`; the API reads the boxes, so the agent does not supply annotations. If a saved box or the run's classes change, recheck eligibility and preview again before start, even if the IDs did not change. `REFERENCE_EXAMPLE_NOT_FOUND` means an ID is missing, inaccessible or no longer in this project's Dataset; `INVALID_REFERENCE_EXAMPLES` can mean an unsupported model, malformed/duplicate/over-limit IDs, no relevant boxes or over 200 boxes. Correct the model, IDs or labels, then preview again; never retry unchanged. If no eligible example remains, say Label by Example was not used and request suitable labeled Dataset images. If examples were optional, compare compatible available models using descriptions and disclose the missing evidence. If the user requested examples, preserve that request until they choose a **separate** description-only run with the same compatible model or another eligible candidate. If the user opts out of examples, omit `reference_examples` from both preview and start. If no compatible available catalog model remains, stop the foundation-model path before preview or start. Do not pass this public `reference_examples` list to a trained/uploaded model or saved Workflow; those paths do not advertise catalog `takesReferenceExamples`. A saved Workflow can carry its own configured example-bearing steps, which are separate from the MCP start argument.

In the web Auto Label workflow editor, `getAutoLabelContext.labeledExamples` reports the automatically selected Dataset examples (up to ten) and classes without them; `models[].takesLabeledExamples` identifies detection steps that can use them. If this context is unavailable, example coverage is unknown. The workflow fills each supported step with examples relevant to its classes and labels classes without boxes from descriptions alone. Never fabricate example boxes. The in-app `recommendAutoLabelModel` assesses difficulty on up to three preview images; only when **all** sampled images were assessed and both Flash and Terra are available does it compare their detections. Terra may see labeled examples, exposed as `terraSawLabeledExamples`; Flash does not. Require successful comparisons, at least one nonempty result, agreement on every sample and visual review before claiming Flash matched Terra; an all-empty comparison proves no winner. Preserve an explicit model choice and working workflow branches. Do not turn an incomplete assessment, failed preview or unchecked fallback ID into a recommendation; if no compatible available candidate remains, report that no supported recommendation was established. The API's `autoLabelWorkflow.ts` and `modelRouting.ts` supply this evidence. The in-app agent may update the open workflow canvas and its class list, but it does not start the batch; the public MCP preview does not open or edit that canvas. Its scored comparison images also exclude images with over 200 relevant boxes; if none remain, there is no supported scored winner and suitable comparable images are needed.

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
