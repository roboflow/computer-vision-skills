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

Preview a representative image with `autolabel_preview(project_id, model, image, ontology)` and inspect missing classes, detection counts, and block errors. The preview creates no job and spends no credits, but is rate limited. Map prompts to output classes in `ontology`, for example `{"a city bus": "bus"}`; a class-name list also works. For entries with `ontologyFormat="classes"`, only class names are used. SAM 3 entries send all of a run's prompts in one request and accept at most 16; with more, every image fails and the API answers 400 naming the limit. Split the classes across runs or pick another model. Start the chosen model with `autolabel_start(project_id, batch_id, model, model_type="foundational", ontology=..., size_filter=...)` using the same ontology. `size_filter` optionally sets inclusive pixel bounds such as `{"minWidth": 20, "maxHeight": 400}` on each label's box; classification ignores it. Review the batch cost and ask before starting the paid job. On instance segmentation, an entry labels in its own format unless `model_options={"outputFormat": "polygon"}` (or `"rle"` for masks) asks for the other one.

The website's Auto Label preview on object detection projects has **Compare models**: it previews each picked model on the project's labeled Dataset images and scores them against those labels. MCP has no matching tool, so send the user there for a scored comparison; one MCP preview per model is not a ranking.

Quote `creditsPerImage` as the workspace Auto Label charge and `providerCreditsPerImage`, when present, as estimated additional Roboflow credits for provider usage. Their sum estimates Roboflow credits, not total cost. When the workspace uses its own provider account, that provider can bill it directly even when `providerCreditsPerImage` is zero; direct provider charges are excluded from these fields. Check `introductoryPrice` when present and use returned values rather than a fixed price. A trained Roboflow model uses `model_type="roboflow"` and its model ID, not a catalog foundation ID.

For keypoint projects, choose a catalog entry whose `projectTypes` includes `keypoint-detection` (such as `gemini-4-argon-keypoints`, when available), or use a trained keypoint model with `model_type="roboflow"`. The target classes need project skeletons. Preview retains each predicted keypoint's name, coordinates, and confidence. `keypoint_confidence_threshold` applies to trained keypoint models, not catalog keypoint models.

For Action Recognition, use a batch of uploaded videos and `autolabel_start` with `model="video-segment"`, `model_type="foundational"` and either VLM `model_options.vlm` (Terra when omitted) or trained `model_options.modelId`, never both. The image catalog and MCP image preview do not compare video models. A job takes at most 50 videos of at most 30 minutes each. See [Video Auto Label](#video-auto-label) for the exact arguments, current choices, paid estimate and preview, refusals, and per-video outcomes.

For Label by Example, first check `takesReferenceExamples` in the catalog. Only supported models accept `reference_examples` on `autolabel_preview` and `autolabel_start`: supply up to 10 image IDs from the same project's Dataset, each already labeled with boxes for the target classes. Find candidates with `images_search(project_id, in_dataset=true, class_name=...)`. With examples, use one prompt per class. Preview with the same examples before starting. A batch or review image does not qualify; the API can return `REFERENCE_EXAMPLE_NOT_FOUND` or `INVALID_REFERENCE_EXAMPLES`.

For a saved Workflow on an image batch, use `workflows_list` to get its URL slug and `workflows_get` to inspect its outputs. Call `autolabel_start` with that slug as `model`, `model_type="workflow"`, required `workflow_output` (the predictions output), and required `class_mapping={"workflow class": "project class"}`. Unmapped Workflow classes are dropped. Optional `workflow_inputs` supplies non-image inputs; `workflow_image_input` names the image input if it is not `image`. Do not put that image input in `workflow_inputs`: Auto Label supplies each batch image. Set `confidence_thresholds` for every mapped project class, or use `default_confidence` (0.5 when omitted). The job runs the published Workflow version. `autolabel_preview` accepts catalog models only; use `workflows_run` on a sample image to inspect Workflow predictions. A folder-scoped OAuth connection cannot start Workflow or trained-model jobs; use a workspace API key connection when the API returns `FOLDER_SCOPED_TOKEN_REFERENCE`. Workflow Custom Python blocks can write to external services, so inspect the Workflow before starting it.

Poll `autolabel_job_get(autolabel_job_id)` using the returned `jobId`. For image jobs, inspect each settled subjob's `numImagesLabeled`, `numImagesFailed`, and `failedImageIds` when present. Report confirmed labeled and failed counts separately from unresolved work, which may still be pending, stopped, or undetermined. Missing counters remain unknown; do not infer them from subjob status. The failed ID list is capped at 100 across the job, so it may name fewer images than `numImagesFailed`; do not call it complete unless the counters establish that. Neither terminal job status nor `numImagesSentBack` proves that every requested image was labeled.

If a video segment save or delete is refused because the segment changed elsewhere (a class rename, the Agent or another annotator), nothing was written: reload the video's segments and redo the change on the current version.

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

For an Action Recognition project, select at least one action from its project classes. Each action has one optional description of what happens in the video. In the website, skipping an action removes it from this run without deleting the project class; a newly typed action becomes a project class when the preview runs, or when the job starts if no preview ran. Existing action names cannot be renamed in that selector. Edited descriptions are saved to the project when the job starts. Confirm the exact batch and videos, actions, any new project classes or shared description edits, selected model, Sample FPS, cost, reviewer, and replacement of existing segments with the user before a paid start. Explain that the start creates an annotation job and moves the videos from the batch into it. A paid preview needs separate approval; preview and start may also create the workspace's default billing API key if it is missing.

The video VLM IDs are `gpt-6-1-terra` (Terra), `gpt-6-2-sol` (Sol), `gpt-6-2-astra` (Astra), `gemini-4-neon` (Gemini 4 Neon), and `gemini-4-carbon` (Gemini 4 Carbon). `gemini-4-hydrogen` is not in the video request's offered set. An omitted `vlm` chooses Terra; an explicit user selection takes precedence. For MCP, call `autolabel_start(project_id, batch_id, model="video-segment", model_type="foundational", ontology={"a person jumps": "jump"}, model_options={"sampleFps": 4, "vlm": "gpt-6-2-sol"})`. Ontology maps each action description to one existing project class; omitting it selects all project classes with their saved descriptions, so supply it when only some actions are intended. Omit `vlm` for Terra. Sample FPS accepts 0.5 to 12 and defaults to 8. It changes sampled frames, provider cost and window planning; higher FPS can catch faster actions but usually costs more and takes longer. The image-only `autolabel_models_list` and `autolabel_preview(project_id, model, image, ontology)` cannot select or preview a video VLM.

Before recommending any VLM, use a **current website video estimate** for the selected project, video batch, actions, VLM and Sample FPS. Its quote checks the Action Recognition project, video batch and limits, provider-key policy, managed-key plan, usage billing, credit cap and paused folder; a refused candidate is ineligible. Check `sufficientCredits` and `folderPaused` as well as the estimated total. The estimate includes per-frame labeling credits and model-dependent provider credits; an own provider key can bill that account directly even when Roboflow provider credits are zero. Only OpenAI provider allowances receive regional uplift; Gemini's allowance is the same across regions. Do not rank quality from those constants. If no eligible VLM remains, say so rather than recommending one. The website's estimate calls the quote; MCP has no separate video quote or video preview tool, and MCP `autolabel_start` has no website preview prerequisite. If a current quote is unavailable to the agent, say eligibility and cost are unverified before proposing a paid MCP start.

A workspace enforcing its own OpenAI key allows only Terra for VLM video jobs. If the user explicitly chose Gemini, Sol or Astra and the quote refuses it with `WORKSPACE_LLM_KEYS_ENFORCED`, report that refusal without substituting Terra; offer Terra only after the user chooses it. Managed-provider VLMs require an eligible plan; `MANAGED_TEMPLATE_PLAN_REQUIRED` is a policy refusal. Repeating either denied request or changing credentials without an authorized policy change will not make it eligible. A trained model is evaluated separately from VLM provider-key eligibility, though its own model, batch and billing checks can still refuse it. If neither an accepted VLM nor an eligible trained model remains, report that no video job can start.

The website's video preview is a **paid**, single-video interval of up to 30 seconds; it saves no labels. On the video batch, open `/{workspace}/{project}/annotate/batch/{batchId}/autoLabelVideo` using the project's current slugs to get the model picker, estimate and interval preview. Select the VLM, actions and Sample FPS before estimating and previewing; changing any of them makes the earlier estimate and preview stale. For a video with known duration, the website requires a current preview and estimate before start. With no known duration, it waives the preview gate, but still requires sufficient credits and an unpaused folder. Compare only candidates the current quote permits, using representative intervals with the same settings. A single interval can show local segment quality, and a frame-credit quote estimates cost; neither proves full-batch quality or comparative completion time. An empty preview is inconclusive for other intervals. Ask before each paid preview; MCP `autolabel_preview` accepts images only.

For a trained Action Recognition model, use `models_list(project_id)` and page through `truncated` results, or use the website's trained-model picker. Copy the exact two-part `url`/`fullUrl` as `model_options.modelId`: `project_url/version` or `workspace_url/model_id`; a bare model slug is invalid. A listed row is only a candidate. Verify that it is a finished, deployable, non-edge-only Action Recognition model linked to this project with a class overlapping the project, and get a successful current video quote before recommending it. Call `autolabel_start(project_id, batch_id, model="video-segment", model_type="foundational", model_options={"modelId": "project_url/version"})` with **no** ontology, `sampleFps` or `vlm`; the model supplies its own classes and sampling rate. Generic `model_type="roboflow"` sends the image-model endpoint shape and is refused here. If the quote or start rejects the trained model, report no eligible fallback rather than suggesting a credential workaround.

The video start creates an annotation job, moves the batch videos into it, and starts pipelines before returning `jobId` and `annotationJobId`. It is paid and non-idempotent. If `autolabel_start` times out or its response is lost, inspect `annotation_batches_get(project_id, batch_id)` and page `annotation_jobs_list(project_id, limit, after)` for a new Auto Label job; inspect candidates with `annotation_jobs_get(project_id, job_id)` and `annotation_jobs_images_list(project_id, job_id, limit, after)` before any repeat. A matching annotation job suggests the start happened, but may not expose its Auto Label `jobId`. If `autoLabelJobId` is present, pass it to `autolabel_job_get(autolabel_job_id=...)`; use the distinct annotation job ID for the website's `/{workspace}/{project}/annotate/job/{annotationJobId}` review page and job tools. If the start is still ambiguous, tell the user a second call may create another paid job and require a fresh decision; do not claim a timeout means nothing started.

Every video segment import overwrites that video's existing segments, **even when it predicts none**. A video with frame annotations is preserved instead and receives no new segments. After a start, poll `autolabel_job_get(autolabel_job_id=jobId)` and inspect each `videos[videoId]` entry: `status`, `segments`, `preserved`, `truncated`, `windowsFailed`, and `unanalysedIntervals`. A job can be `done` with failed videos. A `done` video with failed windows, unanalyzed intervals or truncation is only partly labeled; `preserved` means it received no segments, and zero segments can mean existing segments were cleared. Report completed, partial, preserved, failed and still pending videos separately; review is a further step. Gemini selection keeps the exact chosen model, including the EU route on EU deployments, without model failover. The labeler disables hidden SDK retries; only transient window errors are retried within a bounded task budget. Exhausted windows and failed or partly labeled videos must not be called complete or silently restarted.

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
