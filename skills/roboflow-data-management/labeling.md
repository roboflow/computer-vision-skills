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

AI labeling jobs can consume credits. Check `autolabel_models_list` for current image Auto Label pricing. An `autolabel_preview` starts no batch job, but its provider inference can incur Roboflow provider-usage credits or direct charges to a workspace-owned provider key. Website video previews have separate costs. Use only a few representative images for a comparison; see `roboflow.com/credits` for other rates.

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

For an image batch, read the project type and classes with `projects_get(project_id)`, and establish whether a classification project allows multiple labels from its settings or the user's task. Then call `autolabel_models_list()` (`annotation-job:read`); it takes no project argument. Keep entries with `available=true`, a matching `projectTypes` list or a null list without the project in `excludedProjectTypes`, the right classification `multilabel` mode, a project class count within `minClasses`/`maxClasses`, and the requested `outputFormat`. `labelType` describes the labels, not another compatibility gate: `sam3-rle` and `sam3-polygon` can serve object detection despite their mask and polygon labels. Read each remaining entry's `guidance`, `ontologyFormat`, `fixedConfidence`, price and `unavailableReason`. Honor a supported model the user named. If every candidate is excluded, explain which constraint ruled them out and offer a compatible trained model or a user-approved change of constraints; do not start a job. `isDefault` marks only the workspace's **object detection** default, not the segmentation or classification default.

The public catalog normally omits superseded `unlisted` entries, except OpenAI models for workspaces using their own Azure OpenAI resource. An older ID can still execute when named directly, but its absence from the catalog does not authorize replacing a user's choice or recommending it as current. Offered `workerOnly` models, including Gemini 4 Neon variants, can preview through the public worker route; the in-app workflow agent excludes them because its previews run on serverless. Check actual availability and compatibility before using either route.

When no model was chosen, object detection starts with GPT-6.1 Terra (`gpt-6-1-terra-boxes`) on free or trial workspaces and GPT-6.2 Sol (`gpt-6-2-sol-boxes`) on paid workspaces or when usage is unknown. Instance segmentation starts with the corresponding `gpt-6-1-terra-sam3-masks` or `gpt-6-2-sol-sam3-masks` when available; otherwise the API can fall back to `sam3-rle`. Single-label and multi-label classification start with `gpt-6-1-terra-classification` and `gpt-6-1-terra-multi-label-classification`, respectively. These are starting candidates: check the returned catalog and preview representative data before choosing.

For classification, GPT-6 Luna offers `gpt-6-luna-classification` for one class per image and `gpt-6-luna-multi-label-classification` for multiple classes. The single-label model requires 2 to 255 classes; the multi-label model permits up to 400. Both use class names or saved descriptions and report a probability per class. Set `confidence_thresholds` by output class when the acceptance threshold matters; `default_confidence` applies to all classes unless overridden. Compare previews with GPT-6.1 Terra when accuracy matters, particularly for fine-grained or similar classes. Check `available` and the catalog's limits before selecting Luna.

Compare a few representative labeled images with `autolabel_preview(project_id, model, image, ontology)` (`annotation-job:create`), using the same images and ontology for each candidate. Request `fields=["id", "url", "annotations"]` from `images_search`; pass a returned image `url` (or base64 image data) as preview `image`, not its ID. Keep its ID for matching ground truth and for reference examples. An omitted ontology uses the project's Dataset classes; a prompt map such as `{"a city bus": "bus"}` maps text prompts to output classes, and a class-name list also works. For `ontologyFormat="classes"`, only class names are used. A preview creates no batch job, but normal provider usage can bill and the first preview may create a shared workspace inference key. Disclose those possible effects and get authorization before a preview that may create the key. Inspect `summary`, actual `predictions` and `blockErrors`; a failed or malformed preview is inconclusive, not zero detections. MCP returns at most 100 prediction objects and trims mask and polygon geometry, so use the summary for total counts and the website or a suitable scoring path when full shape quality matters. Catalog price alone or a small sample cannot establish a reliable winner, especially for GPT-6.2 and Gemini 4 Neon rates that are not yet measured on Auto Label traffic. Report missing classes, failed images, and weak evidence. If no comparable successful evidence remains, request more labeled images or let the user choose an eligible model after explaining the uncertainty; do not claim a winner or start without the separate cost and effects authorization.

The app and MCP share a limit of 200 image previews per workspace per day. A transient network, timeout or provider failure can justify retrying the failed preview; a `preview limit reached` 429 is a daily limit, not a transient failure. Stop previewing, use existing results, or try after the daily allowance resets; the response gives no exact reset time. A new comparison reruns successful previews and may bill again. Previewing a Workflow with `workflows_run` can consume credits and run block effects; inspect its published blocks and get authorization for those costs and effects before including it in a comparison. `workflow_evals_test(spec, cases, binding_set=None)` scores supplied ground truth and outputs without saving an Eval; supply `binding_set` when the spec declares outputs. Obtaining fresh outputs through inference can cost money or have effects. This scoring tool is not the website's Compare models control.

For object detection, if difficulty scores exist, use the hardest assessed image to choose the routing level. Recommend Gemini 3.8 Flash (`gemini-3-8-flash-boxes`) for an easy batch only if **every** assessed image has a successful Flash and GPT-6.1 Terra preview, the agreement vector covers every image, at least one pair is nonempty, and each nonempty pair has box agreement of at least 0.9. A both-empty pair has null agreement and may stay in a complete vector; a failed preview cannot count as an empty pair. On an easy but unconfirmed or moderate batch, try eligible Terra (`gpt-6-1-terra-boxes`) then Carbon (`gemini-4-carbon-boxes`); on a hard batch, try eligible Carbon. If the level or comparison evidence is unavailable, consider eligible Terra or Carbon without claiming Flash is confirmed. Only then separately verify an eligible project default or current model. If none qualifies, report no supported choice. Explain the sampled predictions and evidence for the recommendation; do not silently substitute for an explicit supported choice.

For the website's **Compare models** control, open `/{workspace}/{project}/annotate/batch/{batchId}/autoLabel`. It needs a supported project type (detection, segmentation, classification or keypoints), classes, annotated Dataset images, permission to view Evals, and two compatible models. Its in-app agent `compareModels` path handles object detection only. If classes are missing, establish them with the user before changing that shared project setting; if Eval viewing is denied, request access. Wait for the batch preview image to load before comparing. Exclude unavailable catalog variants, incompatible trained models or Workflows, duplicate selections, Workflows the user cannot access, and any image already used as a Label by Example reference from the scored sample. If fewer than two eligible candidates or no annotated comparison images remain, state why and request eligible models or labeled images.

The page runs candidates on similar labeled images and scores only images **every** candidate previewed successfully. A failed preview removes that image from every scored row; it is not a low score. Exclude rows with scoring failure, null or nonfinite quality from a winner decision. With fewer than two comparable scored rows, report no supported winner. Boxes and classification rank by F1, masks by mIoU, and keypoints by Pose AP. Report omitted images, unevaluable checks and limited coverage. The result is a shortlist for similar images, not proof of performance on untested conditions. Selecting a row changes the browser's pending model selection; it does not start a batch job.

For the paid batch, use `autolabel_start(project_id, batch_id, model, model_type="foundational", ontology=..., size_filter=...)` with the previewed ontology and reference examples when applicable. `model_type` is required by MCP even for a foundation model. Omitted `num_images_to_label` selects the entire batch; `model_options={"outputFormat": ...}` can request a supported segmentation format when needed. `size_filter` optionally sets inclusive pixel bounds such as `{"minWidth": 20, "maxHeight": 400}` on each label's box; classification ignores it. Get a fresh per-image estimate for the intended batch and inspect existing labels: omitted `existing_annotations` means `replace`, which removes existing image annotations; `preserve` keeps and adds predictions; `merge` adds only nonoverlapping same-class predictions. Identify the project, batch, model, classes, count, expected charges, replacement mode and any Workflow block effects before asking for authorization to create the paid annotation job. A trained Roboflow model uses `model_type="roboflow"` and its model ID, not a catalog foundation ID.

Quote `creditsPerImage` as the workspace Auto Label charge and `providerCreditsPerImage`, when present, as estimated additional Roboflow credits for provider usage. Their sum estimates Roboflow credits, not total cost. When the workspace uses its own provider account, that provider can bill it directly even when `providerCreditsPerImage` is zero; direct charges are excluded. Reference examples add provider usage per example to **each** previewed or labeled image. Check `introductoryPrice` and current estimate rather than treating a catalog price as a final bill; a saved Workflow can also spend credits in its blocks.

In the website, the Ultrafast switch is offered only for a supported OpenAI model, a workspace with the feature, a supported region and no workspace-owned OpenAI key or key-enforcement policy. EU processing currently offers the tier only for GPT-6.1 Sol, not GPT-6.2 Sol or Astra. Its provider-credit multiplier depends on model and date: GPT-6.2 Sol and Astra are 3× before March 1, 2027 Pacific time, then 6×; other eligible models use 6×. Check the displayed current price. Ultrafast is for interactive previews, not batch jobs, and MCP `autolabel_preview` has no Ultrafast argument.

For keypoint projects, choose a catalog entry whose `projectTypes` includes `keypoint-detection` (such as `gemini-4-argon-keypoints`, when available), or use a trained keypoint model with `model_type="roboflow"`. The target classes need project skeletons. Preview retains each predicted keypoint's name, coordinates, and confidence. `keypoint_confidence_threshold` applies to trained keypoint models, not catalog keypoint models.

For Action Recognition, use a batch of uploaded videos and call `autolabel_start(project_id, batch_id, model="video-segment", model_type="foundational", ontology={"a person jumps": "jump"})`. Skip the image catalog and image preview. The ontology's values must be existing project classes; `model_options={"sampleFps": 4}` can set the sampling rate (0.5 to 12, default 8). A job labels every video in the batch, at most 50 videos of at most 30 minutes each. It replaces existing segments, while videos with frame annotations keep those annotations and receive no segments. Only `ontology`, `model_options`, `reviewer_email`, and `business_context` apply to video jobs.

For Label by Example, require `takesReferenceExamples=true` for the selected catalog entry; not every detection or keypoint model accepts examples. The public preview and start tools take `reference_examples` as a list of **up to ten distinct image ID strings** and forward them as top-level API `referenceExamples: [{"imageId": "..."}]`. Find candidates with `images_search(project_id, in_dataset=true, class_name=...)`, then check their actual boxes with `annotations_get(project_id, image_ids)`: each must be accessible image media accepted into this same project's Dataset, with 1–200 boxes of the run's classes. Search annotation summaries are not box geometry; if a returned annotation is invalid or unreadable, do not treat its empty fallback as eligible. Batch-only and review-only media do not qualify. Keypoint examples additionally need project skeletons; the in-app workflow agent's example picker is detection-only. Respect a user's opt-out: omit `reference_examples` in both calls. With examples, use one prompt per class and preview the intended image with exactly the examples intended for the job; do not score a reference image as evidence of model quality. State which classes have no example boxes and therefore use descriptions alone. If none qualifies, ask whether to proceed with descriptions or obtain eligible examples; never drop requested examples from a paid job without a new decision. `REFERENCE_EXAMPLE_NOT_FOUND` means an ID is absent, inaccessible or not accepted in this Dataset; `INVALID_REFERENCE_EXAMPLES` means malformed, duplicate, unsupported or box-invalid examples (including no run-class box or over 200). Correct the cause and re-preview before any start. GPT-6.2 Astra's source template is version 2 with a reference-example input, but MCP preview does not return its template version. Require a successful same-examples preview and confirm the connected template was synced before promising examples will run; otherwise report deployment support as unverified.

If a compatible published Workflow wins a browser comparison, the page's **Use this model** selects it for the pending browser job. Alternatively, when the connected MCP catalog exposes Workflow fields, use `workflows_list` to get its actual URL slug and `workflows_get` to inspect the published inputs, predictions output, blocks and access. `autolabel_start` then takes that slug as `model`, `model_type="workflow"`, required `workflow_output` (the predictions output) and `class_mapping={"workflow class": "project class"}`. Unmapped Workflow classes are dropped. Optional `workflow_inputs` supplies non-image inputs; `workflow_image_input` names the image input if it is not `image`. Do not put that image input in `workflow_inputs`: Auto Label supplies each batch image. Set `confidence_thresholds` for every mapped project class, or use `default_confidence` (0.5 when omitted). The job runs the published Workflow version. `autolabel_preview` accepts catalog models only; use `workflows_run` on a sample image to inspect Workflow predictions and account for its cost and effects. If the connected tool lacks Workflow fields, use the browser route. A folder-scoped OAuth connection cannot start Workflow or trained-model jobs; `FOLDER_SCOPED_TOKEN_REFERENCE` needs a workspace API key connection. Workflow Custom Python blocks can write to external services; inspect those effects and block costs before requesting job authorization.

After `autolabel_start` returns, use its `jobId` for `autolabel_job_get` and its `annotationJobId` as `job_id` for `annotation_jobs_get(project_id, job_id)` when inspecting the linked annotation job; do not interchange them. For `INSUFFICIENT_CREDITS`, report the fresh estimate and let the user resolve the workspace balance or choose a less costly eligible model before a new authorization. If a start response is lost or ambiguous, call `autolabel_job_get` only when the original `jobId` is known. Otherwise inspect available project annotation jobs or batch state and the website, report what remains uncertain, and seek a separate decision before another potentially paid, annotation-replacing start. Do not treat a preview 429 as evidence that a start succeeded or failed.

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
