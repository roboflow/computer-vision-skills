---
name: roboflow-labeling
description: Annotation tools, AI labeling features (Label Assist, Smart Polygon, Auto Label), annotation jobs, and labeling workflows in Roboflow.
---

# Labeling & Annotation on Roboflow

For manual image labeling or correction in a chat that supports MCP apps, use `annotation_editor_open(workspace_id, project_id, image_id?, image_ids?)` with real image IDs and read `skill://roboflow-apps/annotation-editor/SKILL.md`. It can open blank or already labeled images, including a batch or Auto Label selection, without moving them into an annotation job or Dataset. It opens an image editor, not the native video editor. The controls and team workflows below describe the full Roboflow website; they are not a claim that every feature is present in the chat editor. `autolabel_start` starts a separate hosted batch job; opening the chat editor does not start one.

## Annotation Tools

| Tool | Shortcut | Use Case |
|------|----------|----------|
| Drag & Select | `D` | Select, move, resize existing annotations |
| Bounding Box | `B` | Draw rectangular annotations |
| Polygon | `P` | Draw multi-point polygon outlines |
| Brush (Mask) | `U` | Paint pixel-precise mask regions (add/subtract modes) |
| Smart Polygon | `S` | SAM-powered single-click segmentation (green=include, red=exclude) |
| Label Assist | Label with AI -> Label Assist when offered | Model-assisted labeling for This image; eligible projects can use All images |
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

On the Roboflow website, **Label with AI** is the editor entry point in both the current and legacy image editors. `Feature.AnnotationEditorAutoLabel` is on by default on every plan; an explicit workspace switch-off restores the previous controls. The available tools still depend on project type, image, permissions and model eligibility. The website's `CoreAppAnnotationEditor` and `aiLabelingFunnel` separate current-image generation and review from batch starts; neither implies the chat `annotation_editor_open` app exposes all website controls.

AI labeling jobs can consume credits. Check `autolabel_models_list` for current image Auto Label pricing. MCP `autolabel_preview` creates no batch job and spends no Auto Label credits, but its inference can bill provider usage through Roboflow credits or the workspace's own provider account. Website video previews have separate costs. See `roboflow.com/credits` for other rates.

| Feature | Trigger | What It Does | Best For |
|---------|---------|--------------|----------|
| **Label Assist** | Label with AI -> Label Assist | Use the Labeling Method selector for an eligible AI Model, My Models or Public Models, then review predictions on this image | Per-image model assistance, including before training a model when AI Model is offered |
| **Smart Polygon (SAM)** | `S` -> "Enhanced" | Segment Anything runs in-browser; hover for mask preview, click to apply | First dataset version, segmentation tasks |
| **Box Prompting** | Label with AI -> Box Prompting, where offered | Draw example boxes to find similar objects in This image; eligible projects can hand off to All images | Repeated objects (screws, cells) |
| **Text Prompting** | Label with AI -> Text Prompting, where offered | Describe objects for This image predictions; eligible projects can hand off to All images | Finding objects by description |
| **Auto Label** | Label with AI -> All images on an eligible website job/batch, Auto Label page, or MCP `autolabel_start` | A compatible catalog model, trained model, or saved Workflow labels a batch; Action Recognition can label video segments | Bulk labeling for a supported project type |

### Label Assist Details

1. Open a supported image in the website editor and choose **Label with AI** -> **Label Assist**.
2. In **Labeling Method**, choose **AI Model**, **My Models**, or **Public Models** when offered. AI Model does not require a trained project model. If AI Model is unavailable, the picker falls back to My Models; check that a compatible trained model exists before recommending it. Trained-model controls may remain available when AI batch labeling is unavailable. Do not promise an AI choice for every project.
3. Configure classes and model settings as offered. For a trained model, map its classes to project classes. Confirm any project class changes first, especially when the annotation group is shared. Run on **This image**, review the generated predictions, correct or discard them, and confirm the annotation save before counting saved labels.

**All images** is a separate paid path in the website editor. It is offered only when the workspace feature is enabled, the project is object detection, instance segmentation, classification, keypoint detection or oriented object detection (`AUTO_LABEL_PROJECT_TYPES`), and the selected model supports that project and its class settings. For oriented detection, the backend additionally needs its worker enabled and a trained oriented model. Open an annotation job or an unassigned batch, have both `create_job` and `dataset.annotate` permissions, and ensure no Auto Label run is active. Try the selected model on the current image and review a kept example before committing a batch start. The direct All images settings path can open without that trial; the single-image handoff itself requires a current-image run and at least one kept annotation. Opening settings or previewing is not a paid batch start. Review the model, batch, estimate and existing-annotation choice, then ask before starting. If no batch or model qualifies, explain the reason and offer a supported This image action, manual labeling, or navigation to an eligible job or unassigned batch. Do not suggest a batch start that the editor will refuse. Semantic segmentation and text-image-pair projects can retain supported current-image actions without All images; check the offered tools for the project. Box Prompting is hidden for semantic segmentation.

In **This image** mode, Label Assist, Box Prompting and Text Prompting generate predictions for the current image. Review and commit a save before calling those predictions saved annotations. Their eligible **All images** path starts a separate job, which may write annotations before human review. Neither a generated prediction nor a saved annotation is Dataset membership; accept into Dataset separately. A preview, failed save or cancelled held result establishes neither saved labels nor accepted Dataset images.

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
5. Apply "Approve Predictions" and verify the annotation save commits before counting saved labels
6. Model improves as you annotate more images in the session

**Limitation:** Best with images under 1000px; degrades on 2000px+ with small objects.

### Auto Label Details

For a catalog foundation model on an image batch, call `autolabel_models_list()` first. Select an entry with `available=true`, a compatible `outputFormat` or supported conversion, and support for the project type (`labelType` describes output rather than being an independent compatibility gate): `projectTypes` must contain it, or `null` permits it unless `excludedProjectTypes` names it. For classification, match `multilabel`; check `minClasses` and `maxClasses` against the actual classes selected for this run. Read `guidance`, `ontologyFormat`, `fixedConfidence`, and pricing. `isDefault` identifies the workspace's **object detection** default; it does not identify the segmentation or classification default. Honor an explicit supported model choice over static examples. An unavailable entry can include `unavailableReason`; do not assume a model is usable just because its ID appears in a list. The public list can include `workerOnly` models omitted by the in-app agent. If a user names a model absent from the list, explain that catalog eligibility is unverified and do not silently replace or start it; check whether it is instead a trained Roboflow model. If no eligible choice remains, explain the limit and offer supported manual or trained-model controls without starting a substitute job. Trained Roboflow models and saved Workflows have their own selection and sample-run paths below; they are not catalog entries.

When no model was chosen, object detection starts with GPT-6.1 Terra (`gpt-6-1-terra-boxes`) on free or trial workspaces and GPT-6.2 Sol (`gpt-6-2-sol-boxes`) on paid workspaces or when usage is unknown. Instance segmentation starts with the corresponding `gpt-6-1-terra-sam3-masks` or `gpt-6-2-sol-sam3-masks` when available; otherwise the API can fall back to `sam3-rle`. Single-label and multi-label classification start with `gpt-6-1-terra-classification` and `gpt-6-1-terra-multi-label-classification`, respectively. These are starting candidates: check the returned catalog and preview representative data before choosing.

For classification, GPT-6 Luna offers `gpt-6-luna-classification` for one class per image and `gpt-6-luna-multi-label-classification` for multiple classes. The single-label model requires 2 to 255 classes; the multi-label model permits up to 400. Both use class names or saved descriptions and report a probability per class. Set `confidence_thresholds` by output class when the acceptance threshold matters; `default_confidence` applies to all classes unless overridden. Compare previews with GPT-6.1 Terra when accuracy matters, particularly for fine-grained or similar classes. Check `available` and the catalog's limits before selecting Luna.

For a catalog model, preview a representative image with `autolabel_preview(project_id, model, image, ontology?)`: `image` must be an HTTPS URL or base64 image, not an image ID. Inspect `summary` missing classes and detection counts, plus `blockErrors`. When `ontology` is omitted, the project classes are used. It requires `annotation-job:create`, creates no batch job and spends no Auto Label credits, but inference may bill provider usage through Roboflow credits or the workspace's own provider account; it may also create a workspace API key if one does not exist. Tell the user about possible provider usage and workspace key creation before previewing, and get approval if a new shared key could be created. The shared workspace limit is 200 previews per day. On a permission, model or provider refusal, or a 429, say that no model quality comparison was established; explain the refusal or daily limit without inventing an exact retry time. A timed-out preview may already have run inference and incurred provider usage; report the comparison as unknown rather than assuming it failed free of charge. If a response has no detections, missing classes, or block errors, call the result inconclusive or unusable for those classes rather than declaring a winner. Resolve access or provider usage with the user, try an eligible alternative when appropriate, or use supported manual/trained-model labeling. Do not run a whole batch as repeated previews. MCP keeps at most 100 predictions, so use the summary for counts; its predictions omit polygon and mask geometry, so a segmentation preview cannot establish boundary quality. Use representative full visual evidence before claiming one model makes better masks or polygons. Map prompts to output classes in `ontology`, for example `{"a city bus": "bus"}`; a class-name list also works. For entries with `ontologyFormat="classes"`, only class names are used.

Start the chosen foundation model with `autolabel_start(project_id, batch_id, model, model_type="foundational", ontology=..., size_filter=..., existing_annotations=...)` using the same ontology. `model_type` is required; omitting `ontology` uses the project's classes for a compatible foundational model, and omitting `num_images_to_label` runs the entire batch. `size_filter` optionally sets inclusive pixel bounds such as `{"minWidth": 20, "maxHeight": 400}` on each label's box; classification ignores it. Before a paid start, identify the exact project, batch and size, model and classes, current annotations, estimated Auto Label and provider charges, and the effects on shared annotation groups or project classes where applicable. A start can create an annotation job, move batch images into it, write annotations and create a workspace API key if absent. Explain and select `existing_annotations`: omitted or `"replace"` removes existing image annotations; `"preserve"` keeps them and adds predictions; `"merge"` keeps them and adds only nonoverlapping same-class predictions. The website editor dialog defaults to preserve, but MCP defaults to replace. Confirm the chosen mode and ask before starting the paid job. MCP does not accept an `entryPoint` argument or record an annotation-editor opening. Only the separate agent-sourced backend path derives `agent` origin; an unattributed MCP job remains unknown.

Quote `creditsPerImage` as the workspace Auto Label charge and `providerCreditsPerImage`, when present, as estimated additional Roboflow credits for provider usage. Their sum estimates Roboflow credits, not total cost. When the workspace uses its own provider account, that provider can bill it directly even when `providerCreditsPerImage` is zero; direct provider charges are excluded from these fields. Check `introductoryPrice` when present and use returned values rather than a fixed price. A trained Roboflow model uses `model_type="roboflow"` and its model ID, not a catalog foundation ID.

For keypoint projects, choose a catalog entry whose `projectTypes` includes `keypoint-detection` (such as `gemini-4-argon-keypoints`, when available), or use a trained keypoint model with `model_type="roboflow"`. The target classes need project skeletons. Preview retains each predicted keypoint's name, coordinates, and confidence. `keypoint_confidence_threshold` applies to trained keypoint models, not catalog keypoint models.

The hosted start service refuses semantic-segmentation and text-image-pair projects. For oriented object detection, it additionally requires the native oriented worker and a trained oriented model with `model_type="roboflow"`; a catalog foundation model or Workflow cannot start that job. Explain these limits and use supported current-image or manual controls when the gate fails.

For Action Recognition, use a batch of uploaded videos and call `autolabel_start(project_id, batch_id, model="video-segment", model_type="foundational", ontology={"a person jumps": "jump"})`. Skip the image catalog and image preview. The ontology's values must be existing project classes; `model_options={"sampleFps": 4}` can set the sampling rate (0.5 to 12, default 8). A job labels every video in the batch, at most 50 videos of at most 30 minutes each. It replaces existing segments, while videos with frame annotations keep those annotations and receive no segments. Only `ontology`, `model_options`, `reviewer_email`, and `business_context` apply to video jobs.

For Label by Example, first check `takesReferenceExamples` in the catalog. Only supported models accept `reference_examples` on `autolabel_preview` and `autolabel_start`: supply up to 10 image IDs from the same project's Dataset, each already labeled with boxes for the target classes. Find candidates with `images_search(project_id, in_dataset=true, class_name=...)`. With examples, use one prompt per class. Preview with the same examples before starting. A batch or review image does not qualify; the API can return `REFERENCE_EXAMPLE_NOT_FOUND` or `INVALID_REFERENCE_EXAMPLES`.

For a saved Workflow on an image batch, use `workflows_list` to get its URL slug and `workflows_get` to inspect its outputs. Call `autolabel_start` with that slug as `model`, `model_type="workflow"`, required `workflow_output` (the predictions output), and required `class_mapping={"workflow class": "project class"}`. Unmapped Workflow classes are dropped. Optional `workflow_inputs` supplies non-image inputs; `workflow_image_input` names the image input if it is not `image`. Do not put that image input in `workflow_inputs`: Auto Label supplies each batch image. Set `confidence_thresholds` for every mapped project class, or use `default_confidence` (0.5 when omitted). The job runs the published Workflow version. `autolabel_preview` accepts catalog models only; use `workflows_run` on a sample image to inspect Workflow predictions. A folder-scoped OAuth connection cannot start Workflow or trained-model jobs; use a workspace API key connection when the API returns `FOLDER_SCOPED_TOKEN_REFERENCE`. Workflow Custom Python blocks can write to external services, so inspect the published Workflow and include its possible external effects and provider costs in the approval request before starting it.

On success, use the returned `jobId` with `autolabel_job_get(autolabel_job_id=jobId)`; `annotationJobId` identifies the resulting annotation job for `annotation_jobs_get(project_id, job_id=annotationJobId)` and review. Follow an authoritative response URL when supplied; otherwise use the verified website route `/{ws}/{proj}/annotate/job/{annotationJobId}` with the actual project and returned annotation job ID. Do not put the Auto Label `jobId` in the annotation job route. If `autolabel_start` fails, times out or returns an incomplete/ambiguous result, inspect `annotation_batches_get(project_id, batch_id)`, page through `annotation_jobs_list(project_id, show_empty=true)` with its `after` cursor, inspect matching jobs with `annotation_jobs_get`, and check any returned `jobId` with `autolabel_job_get`. The start POST has no client idempotency key and may create or charge a job before its response fails. Do not repeat a possibly successful paid start; if evidence cannot establish whether it started, report that uncertainty and reconcile with the workspace before considering another approved start.

For image jobs, inspect each settled subjob's `numImagesLabeled`, `numImagesFailed`, and `failedImageIds` when present. Report confirmed labeled and failed counts separately from unresolved work, which may still be pending, stopped, or undetermined. Missing counters remain unknown; do not infer them from subjob status. The failed ID list is capped at 100 across the job, so it may name fewer images than `numImagesFailed`; do not call it complete unless the counters establish that. Neither terminal job status nor `numImagesSentBack` proves that every requested image was labeled.

For Dataset acceptance, inspect the committed **Add to Dataset** result, not preview, job completion, an editor save, or approval alone. `annotation_jobs_accept_into_dataset(project_id, job_id, split_method, statuses_to_include, train_count, valid_count, test_count, image_ids?)` is a separate consequential action: choose approved and/or annotated (unreviewed) statuses, exact image subset and split assignment with the user, then explain that images enter the Dataset with the chosen splits and a partial add creates a completed child job while leaving other images in the original job. Confirm before calling it. Use returned `numImagesAdded`, `splits`, `remainingImageCount` and, on a partial add, `newJobId`, with refreshed job/Dataset state for actual membership. If that response is ambiguous, check the job and Dataset for the requested image IDs before considering another acceptance; a timeout alone proves nothing. Committed acceptance can include explicitly approved or unreviewed annotated images and can be partial. When using analytics, `Annotation Job Images Added To Dataset` records `numImagesAdded`, `approvedImagesAdded`, `unreviewedImagesAdded`, `acceptedJobId` and `partialAcceptance`; do not use original job counts as accepted counts. Review decisions use the latest approved/rejected snapshot per annotation job; edits are distinct `(autoLabelJobId, imageId)` and can later be approved or rejected, so do not sum edits and decisions. Deduplicate cancellation by run ID, and count distinct run IDs for starts. Per-image labeling lineage can mix methods and projects sharing an annotation group; absent or older attribution is unknown. Do not infer editor, page or agent origin from model choice or an unattributed job.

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
