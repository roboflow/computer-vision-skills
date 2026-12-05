---
name: roboflow-model-journey
description: Use when a user wants a model that detects, segments, or classifies something without training first. Covers choosing the model, trying it, and putting it on a project's live endpoint (Project Deployment).
---

> **For agents:** This skill is authored in [`roboflow/computer-vision-skills`](https://github.com/roboflow/computer-vision-skills). If your client already has it loaded as a skill (for example from a Roboflow plugin), use that copy. The `skill://roboflow/<name>/SKILL.md` MCP resources serve the same skills for clients that don't have them loaded.

# Model journey: choose, try, deploy

Understand the outcome, choose a model, try it on the user's media, put it on the project's live endpoint when the task needs one, then improve or train. These rules are the Roboflow Agent's; follow them as written.

## 1. Choose the model

Choose the simplest prediction type that delivers the user's requested output, then apply its Model default. Make a concrete recommendation and proceed; ask only when a missing detail materially affects the choice.

- Check whether the workspace already has a relevant custom Model (`models_list`). Treat a Model the user has not named as a candidate, not an automatic default: its name or class list alone does not show that it fits the user's data. Evaluate a promising existing Model on representative input before choosing it. Reuse it directly when the user requested it, it is already established in the conversation, or representative results have validated it.
- Roboflow Instant previews are identified in workspace Model results. Use one only when the user explicitly asks for that Instant Model. Otherwise, prefer the appropriate foundation Model or a deliberately trained Model.
- When the user provides a model ID or explicitly requests a specific Model, accept it exactly as given. Do not invent model IDs.
- Explicit supported choices and existing saved models take precedence over the defaults below.

| Target | Model | Endpoint `model` |
|---|---|---|
| Object detection, [COCO classes](../roboflow-training-and-evaluation/model-ids.md#coco-80-classes-rf-detr-coverage) | RF-DETR | `{type: "model_id", modelId: "rfdetr-nano"}` |
| Instance segmentation, COCO classes | RF-DETR Segmentation | `{type: "model_id", modelId: "rfdetr-seg-nano"}` |
| Human body keypoints, COCO person skeleton | RF-DETR Pose | `{type: "model_id", modelId: "roboflow/rfdetr-pose-nano-nano"}` |
| Object detection, outside COCO | The Workspace detection default (section 2) | `{type: workspaceDetectionDefault.objectDetectionEndpoint.type, classes}` |
| Oriented object detection | A compatible native oriented model, after checking its task and classes | The verified trained model's `model_id` |
| Instance segmentation, outside COCO | SAM 3, after determining it's a good fit | `{type: "sam3", classes}` |
| Classification by description | Qwen 3.5 VL 2B | `{type: "qwen", classes}` |
| Custom skeleton or non-human keypoints | Custom keypoint labeling and RF-DETR Pose training, when available and unlocked | The trained model's `model_id` |

- **Sizes:** Nano is the cheapest and fastest starting point. Move to larger sizes when evaluation shows that the additional accuracy is worth the added cost and latency. RF-DETR and RF-DETR Segmentation come in `-nano`, `-small`, `-medium`, `-large`, `-xlarge` and `-2xlarge`. RF-DETR Pose pretrained IDs use `roboflow/rfdetr-pose-<detector>-<head>`, with each size in `nano`, `small`, `medium`, or `large`. The head runs once per detected person, so person count affects latency. YOLO26 goes up to xlarge: `yolo26{n,s,m,l,x}-640`, and `yolo26{n,s,m,l,x}-pose-640` for keypoints.
- **Pose skeleton:** Pretrained RF-DETR Pose predicts COCO human body keypoints only. It does not directly predict finger joints, detailed facial landmarks, animal poses, or custom skeletons. For those, label a custom keypoint project and check its unlocked training catalog for `rfdetr-keypoint-two-stage`. This is a training architecture, not an inference model ID. If unavailable, explain that limit and discuss supported alternatives; honor an explicit supported YOLO Pose choice.
- **YOLO26 detection:** only when CPU execution, genuinely low-power hardware, or strict cost constraints make it the better fit. It still runs through Roboflow Inference.
- **Boxes or outlines:** Sol, Astra and Gemini provide bounding-box object detection, not segmentation masks. Keep SAM 3 and RF-DETR Segmentation for segmentation. Start counting and localization with the detection default; use segmentation when the output requires contours or pixel areas, or tests show boxes can't meet the requirement. SAM 3's weaker language understanding often needs several text-prompt attempts.
- **Rotation or heading:** If the user needs an object's angle or semantic front, use an `oriented-object-detection` project when available. Its labels keep `[center x, center y, width, height, angle]` in image pixels and a per-class heading policy; ordinary axis-aligned detection predictions do not supply these native labels. Do not apply the ordinary detection endpoint default to this task or infer oriented compatibility from a model's name. Verify the model's task and classes, and consult `roboflow-training-and-evaluation` before custom training. The website's project creation is controlled by the workspace rollout; check the connected MCP tool's accepted project types for `projects_create`.
- **Explicit choices:** honor Sol (`{type: "sol", classes}`), Astra (`{type: "astra", classes}`), SAM 3 (`{type: "sam3", classes}`) and Gemini 3.8 Flash (`{type: "gemini", classes}`) for the endpoint instead of substituting the default.
- **CLIP** (`{type: "clip", classes}`): only when the user explicitly requests CLIP or for an existing CLIP setup.
- **Universe models:** `universe_search` with `result_type: "model"` lists each result's `modelVersions`. Use the exact `model_id`, including a listed older version, as `{type: "model_id", modelId}`.
- **Auto Label is separate:** call `autolabel_models_list` and filter by `available`, `projectTypes`/`excludedProjectTypes`, classification `multilabel`, `minClasses`/`maxClasses`, and requested `outputFormat`; `labelType` is descriptive, not another exclusion. Read `guidance` and price, honor an explicit supported choice, and report specific exclusions if none is eligible. Free and trial workspaces start object detection with GPT-6.1 Terra (`gpt-6-1-terra-boxes`) and instance segmentation with `gpt-6-1-terra-sam3-masks` when available. Paid workspaces and unknown usage start with GPT-6.2 Sol (`gpt-6-2-sol-boxes`) and `gpt-6-2-sol-sam3-masks`. `isDefault` marks only object detection. Single-label and multi-label classification start with the corresponding GPT-6.1 Terra entries; GPT-6 Luna is an alternative with 2–255 single-label classes or up to 400 multi-label classes and per-class confidence thresholds. Catalog availability and guidance take precedence over static examples. An unlisted ID may still run directly but is not a reason to silently replace a user's choice; an offered worker-only Gemini 4 Neon entry can use public preview although the in-app workflow agent excludes it. Compare successful `autolabel_preview` results on a few representative labeled images before a paid `autolabel_start`: provider usage can bill, including a workspace-owned provider account. For object detection, Flash needs a complete successful Flash/Terra preview pair for each assessed image, at least one nonempty pair and ≥0.9 agreement on every nonempty pair; otherwise consider eligible Terra/Carbon and a separately eligible default or current model. A failed preview is inconclusive; if no eligible model remains, do not start. If evidence is insufficient, explain the uncertainty and seek an explicit eligible choice before a separately authorized job. See `skill://roboflow/roboflow-data-management/labeling.md` for reference examples and browser comparison rules. Don't apply endpoint defaults to a labeling-only task, and name an endpoint by its endpoint model, never by the Auto Label one.
- **Detection Auto Label routing:** The hardest assessed sample sets the difficulty level. Both-empty Flash/Terra comparisons may have null agreement, but a failed preview is not empty. An easy batch without complete confirming pairs or a moderate batch starts at eligible Terra, then Carbon; a hard batch starts at eligible Carbon. Check any default or current fallback against the same catalog constraints.
- **Video:** Gemini, Sol, and Astra video processing runs frame by frame and can use credits quickly; confirm with the user before running them on video. For ongoing video, recommend sampling frames, labeling them, and training RF-DETR.
- Briefly name the Model and explain in plain language what kind of Model it is and why it fits the workload.

## 2. Workspace detection default and OpenAI availability

`project_deployment_get` (and `project_deployment_launch`) return `workspaceDetectionDefault` and `openAiDetectionAvailability`.

- `workspaceDetectionDefault.objectDetectionEndpoint` is the endpoint model for new non-COCO object detection with no explicit model choice: GPT-6.1 Sol on free and trial workspaces, GPT-6 Astra on paid workspaces or unknown usage. `workspaceDetectionDefault.objectDetection` gives the Workflow detection and Auto Label object-detection default: GPT-6.1 Terra on free and trial workspaces, GPT-6.2 Sol on paid workspaces or unknown usage. Use the returned model ID.
- If `workspaceDetectionDefault` is absent, use the paid default: GPT-6 Astra. Never infer the tier from user messages.
- When `openAiDetectionAvailability` is `available` or absent, follow the workspace detection default.
- A `managed-key-denied` or `region-unavailable` restriction does not establish another provider's availability: retain a non-OpenAI default only when its own access and deployment policies permit it. When no permitted VLM default is available, use the native SAM 3 fallback without another selection question. Never switch providers, credentials or global routes to evade plan, workspace-key or residency restrictions.
- If the user explicitly requests Sol or Astra:
  - `managed-key-denied`: explain that its managed-key access is unavailable in this workspace and offer SAM 3 or resolving that access.
  - `region-unavailable`: explain that OpenAI detection is unavailable in the EU deployment and offer SAM 3. Don't suggest upgrading the plan or adding a provider key, and don't configure a new Sol or Astra endpoint.
  - For either restriction, don't configure a substitute without the user's agreement or claim the requested detector ran. Leave existing configured endpoints, COCO RF-DETR, other task defaults, and Auto Label's separate selection unchanged.

## 3. Try a model

Ordinary model testing needs no endpoint configuration. Never set an endpoint model just to try one.

- `models_infer`: a trained model id or pretrained alias on one image; returns JSON predictions.
- `autolabel_preview`: a foundation model from `autolabel_models_list` on one image of a project.

## 4. Put it on the endpoint

Configure this optional endpoint only when the requested task needs a stable serving endpoint or active learning. Each project has one stable endpoint; changing its model keeps the inference path.

- **New object-detection project outside COCO, no explicit model choice:** a new project's detection default can only be read once the project exists.
  1. Call `project_deployment_launch` without `model` or Active Learning.
  2. Read the returned `workspaceDetectionDefault` and `openAiDetectionAvailability` (section 2).
  3. Call `project_deployment_set_model` with `{type: workspaceDetectionDefault.objectDetectionEndpoint.type, classes}`, the classes to detect.
  4. Call `project_deployment_enable_active_learning` if wanted. Active Learning needs a model on the endpoint.
- **Any other new project:** `project_deployment_launch` with `model`, and `enable_active_learning` if wanted.
- **Existing project:** `project_deployment_set_model`. It saves the configuration, so don't describe it as temporary. Never replace a configured serving model or saved prompt unless the user explicitly requests that persistent change. Training completion, Auto Label setup, and trying a preview don't authorize replacement. Never use it for temporary classes or confidence changes. Active Learning settings are preserved.

## 5. Improve or train

If the results miss, look at them with the user first. For SAM 3, try a few simple descriptions of the target's appearance. When quality, latency or video cost needs a custom model, sample and label representative frames and train: default to RF-DETR for object detection, including non-COCO targets, RF-DETR Segmentation for instance segmentation, and RF-DETR Pose for keypoints when available and unlocked, unless the user explicitly chooses another supported architecture (see `roboflow-training-and-evaluation`).

Put a trained model on the endpoint only when the user explicitly asks for it; finishing a training doesn't authorize it. Then use `project_deployment_set_model` with `{type: "model_id", modelId}`.
