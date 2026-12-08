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

AI labeling jobs consume credits. Check `autolabel_models_list` for current image Auto Label pricing. An image preview creates no batch job or Auto Label job charge, but provider inference can bill Roboflow credits or charge the workspace's own provider account directly. Compare only a few representative images; website video previews have separate costs. See `roboflow.com/credits` for other rates.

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

For an image batch, call `autolabel_models_list()` (`annotation-job:read`) first. Its list is workspace scoped, not filtered for this project. Before choosing a hosted job, check the project-level gate: `autolabel_start` supports object detection, instance segmentation, classification, keypoint detection and oriented object detection. A model with `projectTypes:null` can be compatible with semantic segmentation for preview, but that does not permit a hosted job on that project. Keep entries with `available=true`; if `projectTypes` is an array, it must include this project type, while `projectTypes:null` allows any type not excluded. Always check `excludedProjectTypes`. For classification also match `multilabel`; check `minClasses`/`maxClasses` against the **normalized ontology prompt entries**, not merely the number of distinct output classes: multiple prompts mapped to one class still count separately for managed-model preview. When `ontology` is omitted, first derive and inspect the project's Dataset ontology. Check `outputFormat` against the requested shape (`bbox`, `polygon`, `rle`, `classification` or `keypoints`) or a supported project conversion. `labelType` describes the output; it is not a separate compatibility gate (SAM 3 mask or polygon variants can label an object-detection project after conversion to boxes). Read `guidance`, `ontologyFormat`, `fixedConfidence`, pricing and any `unavailableReason`. Honor an explicit supported model choice. `isDefault` identifies only the workspace's **object detection** default. Superseded GPT-6 Astra and GPT-6.1 Sol entries are normally absent from the catalog and picker even though a saved direct ID may still execute. A workspace using its own Azure OpenAI deployment may still see these older entries; their presence or continued execution alone is not a current recommendation. If a requested old ID is absent, verify its support or ask the user for an eligible alternative. If no candidate survives, explain which constraint or access blocked it and ask for a supported alternative, revised ontology/output or manual labeling; do not preview or start a job.

When no model was chosen, object detection starts with GPT-6.1 Terra (`gpt-6-1-terra-boxes`) on free or trial workspaces and GPT-6.2 Sol (`gpt-6-2-sol-boxes`) on paid workspaces or when usage is unknown. Instance segmentation starts with the corresponding `gpt-6-1-terra-sam3-masks` or `gpt-6-2-sol-sam3-masks` when available; otherwise the API can fall back to `sam3-rle`. Single-label and multi-label classification start with `gpt-6-1-terra-classification` and `gpt-6-1-terra-multi-label-classification`, respectively. These are starting candidates: check the returned catalog and preview representative data before choosing.

For detection, compare eligible GPT-6.2 Sol boxes with GPT-6.2 Astra boxes when niche classes, visible text or object relationships matter; Astra has a higher estimated token cost. Their SAM 3 mask and polygon variants segment their own detections, so inspect both missed objects and boundaries. Fixed-confidence detection and segmentation entries ignore confidence thresholds. For single-label and multi-label classification, GPT-6.2 Sol has separate catalog entries whose per-class thresholds decide which labels are kept. The registry's suitability descriptions and prices guide a shortlist; they do not establish accuracy on this project's images.

For classification, GPT-6 Luna offers `gpt-6-luna-classification` for one class per image and `gpt-6-luna-multi-label-classification` for multiple classes. With one prompt per class, the single-label model requires 2 to 255 classes and the multi-label model permits up to 400; the API enforces those limits on normalized prompt entries. Both use class names or saved descriptions and report a probability per class. Their catalog default confidence threshold is 0.95. Set `confidence_thresholds` by output class when the acceptance threshold matters; `default_confidence` applies to all classes unless overridden. In the website, switching from Terra moves classes whose threshold still equals Terra's old default to Luna's 0.95 default; values set to a different threshold remain unchanged. A manually selected value equal to the old default cannot be distinguished, so check **each effective threshold** before a paid start. The public preview drops zero-confidence entries and keeps only the top single-label prediction; it is not the full per-class probability vector. The job saves a prediction only when its confidence is **greater than** its effective class threshold, so even a preview at exactly 0.95 would fail a 0.95 threshold. If no candidate exceeds its threshold, report no supported saved-label outcome and seek a threshold or model choice before a paid batch. Compare eligible GPT-6.1 Terra previews when quality matters, particularly for fine-grained or similar classes; Luna's estimated lower price is not evidence of equivalent accuracy. Check `available` and the catalog's limits before selecting Luna.

Preview a few representative images with `autolabel_preview(project_id, model, image, ontology=...)` (`annotation-job:create`). `image` is an HTTPS URL or base64 string, not a Source ID; use `images_search(..., fields=["id", "url"])` when a project image needs a URL. If `ontology` is omitted, the API derives the project's Dataset classes; verify those classes and their count before choosing a model. Map prompts to output classes, for example `{"a city bus": "bus"}`; a class-name list also works. For `ontologyFormat="classes"`, only class names are used. Use the same target classes and each candidate's accepted ontology format. A preview can create a workspace inference key when none exists, uses provider inference, and can bill the workspace's Roboflow credits or its own provider key even though it creates no job or Auto Label charge. Disclose those effects before previewing and obtain authorization if a shared inference key would be created. Previewing a full batch one image at a time is not a replacement for a paid job.

Inspect `blockErrors`, timeouts and provider failures before predictions: these are missing or unreliable evidence, never a valid empty detection. A successful MCP preview returns `model`, `summary`, `predictions` and possible `blockErrors`; its summary counts and cross-provider confidence are qualitative shortlist evidence, not a quality score. MCP keeps at most 100 predictions and trims polygon/mask geometry, so it cannot reproduce the website's mask comparison. Compare a few successful previews on the same representative images. For a scored winner, use annotated Dataset images as ground truth and the page's **Compare models** control below; a single preview cannot establish one. Without comparable labeled evidence, report uncertainty and, if the user authorizes the provider usage, visually compare a small representative set without naming a paid-job winner. If no eligible usable result remains, report the missing evidence and ask for a different eligible model, access change, labeled images or manual labeling instead of starting a job.

A successful preview with an empty `predictions` list and no `blockErrors` says that model returned no labels on that image. Check the same image's saved target labels: known objects were missed on this sample, while a genuinely empty image cannot establish recall or a winning model. Tell the user which case is supported and seek more representative labeled images when the result is inconclusive. A failed preview with an empty list remains unusable evidence.

`autolabel_preview` shares the website's 200-previews-per-workspace daily budget. A 429 `AUTO_LABEL_PREVIEW_RATE_LIMITED` is a budget refusal, not a transient preview failure: stop comparison and defer it until the workspace budget becomes available; the API gives no exact reset time. For a transient timeout or retryable provider/network failure, retry only the failed preview with a small scope. A fresh run after a completed comparison repeats inference and may bill again.

When a catalog model wins the evidence check, resolve the actual project slug and batch ID with `projects_list` and `annotation_batches_list`/`annotation_batches_get`; use that catalog entry's `id` as `model` in `autolabel_start(project_id, batch_id, model, model_type="foundational", ontology=..., size_filter=...)` (`annotation-job:create`) with the reviewed ontology. `size_filter` optionally sets inclusive pixel bounds such as `{"minWidth": 20, "maxHeight": 400}` on each label's box; classification ignores it. Omitted `num_images_to_label` covers the entire batch; a partial count moves selected images into a new batch. Omitted `existing_annotations` means `replace`, which removes existing annotations. `preserve` keeps them and adds predictions; `merge` adds only predictions that do not overlap an existing same-class annotation. Before authorization, identify the exact project, batch/image count, classes, output, selected model and examples, existing-label mode, reviewer, Auto Label job and linked annotation review job to be created, any batch split, annotations shared through an annotation group, possible workspace inference-key creation, Workflow block effects when applicable, and the fresh Auto Label and provider cost estimate. Website class-description edits also change shared project settings when the job starts. Then get authorization for this paid, annotation-changing start.

Check omitted start settings as part of that review: without `reviewer_email`, an image job uses the workspace owner (a video job started with OAuth uses the signed-in user); without `run_nms`, image jobs use the server's non-max suppression default of true. An omitted `size_filter` applies no size bounds, and omitted `reference_examples` means no examples. Omitted confidence settings use the model or API defaults, so verify the effective thresholds against the preview before expecting saved labels. A trained keypoint model uses a server default `keypoint_confidence_threshold` of 0.6 when that field is omitted; catalog keypoint models ignore it.

Quote `creditsPerImage` as the workspace Auto Label charge and `providerCreditsPerImage`, when present, as estimated additional Roboflow credits for provider usage. Their sum estimates Roboflow credits, not total cost. When the workspace uses its own provider account, that provider can bill it directly even when `providerCreditsPerImage` is zero; direct provider charges are excluded. Reference examples add provider usage to **each** labeled image: Gemini prices example images, OpenAI prices crops; measured previews with the same examples are better evidence than registry averages. Check `introductoryPrice` when present. GPT-6.2, GPT-6 Luna and Gemini 4 Neon catalog provider rates include unmeasured estimates; actual image and prompt use or direct provider charges limit cost comparisons. A trained Roboflow model uses `model_type="roboflow"` and its model ID, not a catalog foundation ID; if its `ontology` is omitted, the trained model's classes are the fallback. Uploaded OWLv2 models instead require a nonempty prompt mapping.

The website at `/{workspace}/{project}/annotate/batch/{batchId}/autoLabel` may offer **Ultrafast** interactive preview only for an OpenAI managed-template model that OpenAI serves in the deployment region, when the workspace has the Ultrafast feature and uses a Roboflow-managed OpenAI key. It waits for workspace integration status; a workspace-owned OpenAI key or enforced workspace keys disables the offer. GPT-6.2 Sol and Astra qualify in the US, but neither is offered under EU data residency; the EU Ultrafast allowlist currently contains only GPT-6.1 Sol. For GPT-6.2 Sol and Astra, `openAiPricing.ts` prices Ultrafast provider usage at 3× standard before March 1, 2027 Pacific time and 6× from then on; other eligible models use 6×. Use the website's current displayed price and do not apply this interactive tier to batch jobs. The public `autolabel_preview` has no Ultrafast argument; do not add one to MCP calls.

Gemini 4 Neon boxes detect objects; the Neon + SAM 3 polygon and mask variants segment **only** Neon's detections, so SAM 3 cannot recover missed objects. These variants report fixed confidence, so thresholds do not tune them. Gemini 4 Neon and GPT-6.2 keypoint entries are worker-only for the in-app serverless Workflow agent, but a listed, available entry can preview through the public hosted worker route. Use the catalog ID with MCP `model_type="foundational"` for a batch job even though the registry's internal execution type is Workflow; `model_type="workflow"` is for a user's saved Workflow. Do not offer worker-only entries as website Agent Workflow choices, and do not treat worker-only as an MCP preview refusal.

For keypoint projects, choose a compatible catalog entry (such as `gemini-4-argon-keypoints`, when available), or use a trained keypoint model with `model_type="roboflow"`. The target classes need project skeletons. Preview retains each predicted keypoint's name, coordinates, and confidence. `keypoint_confidence_threshold` applies to trained keypoint models, not catalog keypoint models.

For oriented-object-detection, a hosted job also needs the native oriented Auto Label worker enabled and a trained oriented model with `model_type="roboflow"`; an ordinary catalog box model is not a substitute. Model and project class names must match, with no prompt-to-class remapping. The foundation-only MCP `autolabel_preview` cannot test this trained model. If the worker or trained model is unavailable, report the blocker and seek a supported labeling path instead of starting a different model.

For Action Recognition, use a batch of uploaded videos and call `autolabel_start(project_id, batch_id, model="video-segment", model_type="foundational", ontology={"a person jumps": "jump"})`. Skip the image catalog and image preview. The ontology's values must be existing project classes; `model_options={"sampleFps": 4}` can set the sampling rate (0.5 to 12, default 8). A job labels every video in the batch, at most 50 videos of at most 30 minutes each. It replaces existing segments, while videos with frame annotations keep those annotations and receive no segments. Only `ontology`, `model_options`, `reviewer_email`, and `business_context` apply to video jobs.

For Label by Example, first check `takesReferenceExamples=true` on the specific available, project-compatible catalog entry. Examples work only for object detection and keypoint detection, never classification or segmentation; GPT-6.2 Astra **boxes** supports them only when its managed template is synced and available, while its SAM 3 mask/polygon entries do not. Only supported models accept `reference_examples` on the current MCP `autolabel_preview` and `autolabel_start`; both take a list of up to ten **distinct Source image IDs**, which MCP sends as API `referenceExamples: [{"imageId": "..."}]`. The API, not the agent, reads current annotations from accessible image media accepted into the same project's Dataset. Each image needs 1–200 valid boxes of this run's classes; batch-only and review-only images do not qualify. Find candidates with `images_search(project_id, in_dataset=true, class_name=..., media_types=["image"], fields=["id", "url"])`, then use `annotations_get(project_id, image_ids=[...])` to verify current boxes and annotation validity; search summaries alone cannot verify box geometry. Use the search result's `id` in `reference_examples` and its `url` as `image` only when it is also a representative preview target. For keypoint examples, the stored run-class instance boxes may contain placed skeleton keypoints and occlusion state; the API derives these from each image ID. It refuses unsupported project types and corrected batch preview images for keypoint examples. With examples, use one prompt per class; identify classes without qualifying boxes, which use their descriptions or class names. Preserve the user's opt-out, and preview with the **same** examples before a paid start. Recheck and repreview if boxes or classes change. `REFERENCE_EXAMPLE_NOT_FOUND` also covers an existing image outside this Dataset, non-image media or an inaccessible ID: choose an eligible Dataset image. `INVALID_REFERENCE_EXAMPLES` covers unsupported models, wrong project type or box counts, and invalid example shape: correct the request or choose another model. If no example qualifies, explain the limitation and ask before dropping requested examples from a paid job.

For a scored website comparison, open the batch route above and use **Compare models**, not an MCP tool of that name. The page supports object detection, instance or semantic segmentation, classification and keypoint projects; its in-app agent `compareModels` path supports object detection only and saves a comparison artifact in the conversation. The page needs Evals viewing permission, at least one project class, annotated Dataset images and at least two compatible candidates. Wait for the batch preview image to load before comparing. The picker takes enabled catalog family variants by project kind and output format: boxes prefer `bbox` then `polygon`; segmentation prefers `polygon` then `rle`; classification and keypoints use their respective formats. Exclude disabled variants, trained models without a resolvable source project, Workflows without `isCompatible=true`, duplicate selections and Workflows the user cannot access. The page excludes images used as Label by Example references, keypoint projects without a scoring skeleton, unscorable images and, for object detection, images with over 200 boxes of the run's classes. For a refusal, name the actual condition: use a supported image project, request Evals view access, add classes, add a keypoint skeleton where needed, label scorable Dataset images or select two compatible models. If fewer than two candidates or no comparison images remain after filtering, say why and seek eligible models or labeled images instead of asserting a score. A semantic-segmentation page winner cannot be started as a hosted `autolabel_start` job on that project; seek a supported labeling path.

The page previews each candidate on the same similar annotated images. A failed preview removes that image from **every** scored row; it is not a low score. Discard rows with scoring failure or no finite aggregate quality score. At least two comparable finite rows are needed to name a winner; tied top scores do not establish a unique winner. Partial unevaluable checks can coexist with a finite row, so disclose them, failed/omitted images and the small-sample limit. The Auto Label page ranks boxes by **F1**, masks by **mIoU**, classification by **F1** and keypoints by **Pose AP**. The shared saved-Eval scoring configuration instead uses **mAP@50** for boxes; do not label the page's F1 result mAP@50. A small set of similar images supports shortlisting, not a general accuracy guarantee. Transient preview errors may retry; a new successful comparison reruns previews. Workflow previews can consume credits and execute Workflow blocks or write to external services: inspect their effects and get authorization before running such a comparison. `workflow_evals_test(spec, cases, binding_set=None)` scores **already obtained** outputs against ground truth without saving or running inference; fresh outputs from `workflows_run` or `models_infer` can still cost credits or have Workflow effects.

For a separate object-detection difficulty recommendation, use the hardest assessed sample. Gemini 3.8 Flash is justified only when **no sampled image is unassessed**, every assessed image had successful Flash **and** GPT-6.1 Terra previews, both models are eligible with enough preview budget, the agreement vector covers every assessed image, at least one comparison is nonempty and every nonempty comparison has agreement ≥0.9. Both-empty comparisons have null agreement and may remain. Otherwise consider eligible Terra or Gemini 4 Carbon, then validate the catalog default or current model before using it; if none is eligible, report no supported option. A failed preview is never an empty detection. This difficulty rule is distinct from the page's labeled-image quality ranking.

For a saved Workflow chosen by the comparison, first confirm the connected `autolabel_start` schema has Workflow fields; current MCP main does. Use `workflows_list` to get its **URL slug** (not its display name or internal ID), `workflows_get` to inspect the published Workflow's compatible prediction output, inputs, classes, folder scope and blocks, and `workflows_run` on a sample if needed. The latter can cost credits and run blocks. After checking the fresh estimate and getting authorization, call `autolabel_start` with that slug as `model`, `model_type="workflow"`, required `workflow_output` (the predictions output), and required `class_mapping={"workflow class": "project class"}`. Unmapped Workflow classes are dropped. Optional `workflow_inputs` supplies non-image inputs; `workflow_image_input` names the image input if it is not `image`. Do not put that image input in `workflow_inputs`: Auto Label supplies each batch image. Set `confidence_thresholds` for every mapped project class, or use `default_confidence` (0.5 when omitted). The job runs the **published** version. `autolabel_preview` accepts catalog models only. A folder-scoped OAuth connection cannot start Workflow or trained-model jobs; use a workspace API key connection if the API returns `FOLDER_SCOPED_TOKEN_REFERENCE`. Workflow Custom Python blocks can write to external services; inspect their effects before asking for job approval. If the connected schema lacks Workflow fields, select the Workflow in the browser's **Use this model** control and complete the start there.

If `autolabel_start` returns `jobId`, use exactly that ID in `autolabel_job_get(autolabel_job_id=...)`; `annotationJobId` identifies the review job, not the Auto Label polling ID. A 402 `INSUFFICIENT_CREDITS` refusal needs a plan or balance change, not an immediate retry. A lost or timed-out start response may still have created and charged a job. With no returned `jobId`, inspect `annotation_jobs_list(project_id=...)`, `annotation_batches_get(project_id=..., batch_id=...)` and the website for a matching new job; an annotation job ID alone is not the missing Auto Label `jobId`. Report unresolved uncertainty and do not repeat the start without a separate decision. This recovery is different from retrying a failed preview. The review job can be opened at `/{workspace}/{project}/annotate/job/{annotationJobId}` when its ID is known.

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
